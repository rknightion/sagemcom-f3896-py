import asyncio
import logging
import signal
import time
import warnings
from collections.abc import Sequence
from typing import Any, cast

# prometheus_async 25.1.0 has a 'return' in a 'finally' block in its Twisted
# module, a SyntaxWarning on Python 3.14+. 26.1, our minimum, compiles clean on
# 3.14 and 3.15, so this is only a guard. We only use the aiohttp side.
warnings.filterwarnings("ignore", message="'return' in a 'finally' block")

import aiohttp
import click
from aiohttp import web
from prometheus_async import aio
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    CollectorRegistry,
    Counter,
    Gauge,
    Info,
    Summary,
    generate_latest,
)

from sagemcom_f3896_client import templates
from sagemcom_f3896_client.client import SagemcomModemSessionClient
from sagemcom_f3896_client.exception import LoginFailedException
from sagemcom_f3896_client.log_parser import (
    CMStatusMessageOFDM,
    DownstreamProfileMessage,
    RebootMessage,
    UpstreamProfileMessage,
    is_login_message,
)
from sagemcom_f3896_client.models import (
    EventLogItem,
    ModemATDMAUpstreamChannelResult,
    ModemOFDMAUpstreamChannelResult,
    ModemOFDMDownstreamChannelResult,
    ModemQAMDownstreamChannelResult,
    SystemInfoResult,
)
from sagemcom_f3896_client.profile_messages import ProfileMessageStore
from sagemcom_f3896_client.util import build_client

LOG = logging.getLogger(__name__)
MODEM_LOG = logging.getLogger("modem.eventlog")

MODEM_METRICS_DURATION = Summary(
    "modem_metrics_processing_seconds", "Time spent processing modem metrics"
)
MODEM_UPDATE_COUNT = Counter(
    "modem_update",
    "Number of updates from the modem. A request where the exporter did not wait for results (timeout) can still result in success or failure.",
    ["status"],
)
MODEM_LAST_UPDATE = Gauge(
    "modem_last_update", "Timestamp of the last update from the modem.", ["status"]
)
MODEM_UP = Gauge("modem_up", "1 if the last modem metrics update succeeded, 0 otherwise.")


class MetricUpdateFailedException(Exception):
    pass


class Exporter:
    """Prometheus export for F3896"""

    client: SagemcomModemSessionClient
    app: web.Application
    port: int

    include_login_messages: bool = False
    metrics_timeout: float = 10.0
    shutdown_timeout: float = 5.0

    modem_downstreams: list[ModemQAMDownstreamChannelResult | ModemOFDMDownstreamChannelResult]
    modem_upstreams: list[ModemATDMAUpstreamChannelResult | ModemOFDMAUpstreamChannelResult]

    profile_messages: ProfileMessageStore
    previous_logs: set[EventLogItem]

    """The registry of metrics from the last fetch."""
    registry: CollectorRegistry = CollectorRegistry()

    """A collection of strong references to in-flight metric update tasks."""
    active_update_tasks: set[asyncio.Task[None]]

    """A collection of storng references to tasks that run in the background that we do not want to be cancelled."""
    background_tasks: set[asyncio.Task]

    __metrics_updating_lock: asyncio.Lock = asyncio.Lock()
    __last_boot_time: float = 0

    def __init__(
        self,
        client: SagemcomModemSessionClient,
        port: int,
        include_login_messages: bool = False,
        *,
        metrics_timeout: float = 10.0,
        shutdown_timeout: float = 5.0,
    ):
        self.client = client
        self.app = web.Application()
        self.port = port
        self.include_login_messages = include_login_messages
        self.metrics_timeout = metrics_timeout
        self.shutdown_timeout = shutdown_timeout

        self.profile_messages = ProfileMessageStore()
        self.modem_downstreams = []
        self.modem_upstreams = []
        self.previous_logs = set()
        self.active_update_tasks = set()
        self.background_tasks = set()

        self.app.add_routes(
            [
                web.get("/metrics", self.metrics),
                web.get("/-/healthy", self.healthy),
                web.get("/", self.index),
            ]
        )

    async def healthy(self, _request: web.Request) -> web.Response:
        """Return liveness status without contacting the modem."""
        return web.Response(text="ok")

    async def run(self) -> None:
        """Start the exporter."""
        LOG.info("Starting exporter on port %d", self.port)
        runner = web.AppRunner(self.app)
        await runner.setup()
        # could also bind to a specific IP
        site = web.TCPSite(runner, None, port=self.port)

        stop_event = asyncio.Event()
        loop = asyncio.get_running_loop()
        registered_signals: list[signal.Signals] = []
        for sig in (signal.SIGTERM, signal.SIGINT):
            try:
                loop.add_signal_handler(sig, stop_event.set)
                registered_signals.append(sig)
            except NotImplementedError, RuntimeError:
                pass

        try:
            await site.start()
            await stop_event.wait()
        finally:
            for sig in registered_signals:
                loop.remove_signal_handler(sig)
            await runner.cleanup()
            # Drain active updates before logouts so updates (and any logout they
            # schedule on completion or cancellation) finish before the session closes.
            await self._drain_tasks(self.active_update_tasks, timeout=self.shutdown_timeout)
            await self._drain_tasks(self.background_tasks, timeout=self.shutdown_timeout)

    @staticmethod
    async def _drain_tasks(tasks: set[asyncio.Task[Any]], timeout: float) -> None:
        """Wait up to timeout for tasks to finish, then cancel and await any remaining."""
        pending = [task for task in tasks if not task.done()]
        if not pending:
            return
        done, still_pending = await asyncio.wait(pending, timeout=timeout)
        for task in done:
            if not task.cancelled():
                task.exception()
        if still_pending:
            for task in still_pending:
                task.cancel()
            await asyncio.gather(*still_pending, return_exceptions=True)

    def _on_update_task_done(self, task: asyncio.Task[None]) -> None:
        self.active_update_tasks.discard(task)
        if not task.cancelled():
            task.exception()

    @staticmethod
    async def _gather_tasks(tasks: Sequence[asyncio.Task[Any]]) -> None:
        """Await tasks and cancel-and-await any unfinished siblings on failure or cancellation."""
        try:
            await asyncio.gather(*tasks)
        finally:
            pending = [task for task in tasks if not task.done()]
            for task in pending:
                task.cancel()
            if pending:
                await asyncio.gather(*pending, return_exceptions=True)
            for task in tasks:
                if task.done() and not task.cancelled():
                    task.exception()

    async def metrics(self, _request: web.Request) -> web.Response:
        """Gather metrics and return a built response"""
        update_task = asyncio.create_task(self.update_metrics())
        update_task.add_done_callback(self._on_update_task_done)
        self.active_update_tasks.add(update_task)
        try:
            # update metrics and wait max metrics_timeout seconds
            async with asyncio.timeout(self.metrics_timeout):
                await asyncio.shield(update_task)
        except TimeoutError:
            LOG.info("Timeout when updating metrics - using old values")
            MODEM_UPDATE_COUNT.labels(status="timeout").inc()
            MODEM_LAST_UPDATE.labels(status="timeout").set_to_current_time()
            # If the shielded update has already finished, keep its result.
            if not update_task.done():
                MODEM_UP.set(0)
        except MetricUpdateFailedException:
            pass

        registry = CollectorRegistry()
        registry.register(self.registry)
        registry.register(REGISTRY)
        return web.Response(
            body=generate_latest(registry), headers={"Content-Type": CONTENT_TYPE_LATEST}
        )

    @aio.time(MODEM_METRICS_DURATION)
    async def update_metrics(self) -> None:
        """Update the metrics and store them in the registry."""
        if self.__metrics_updating_lock.locked():
            MODEM_UPDATE_COUNT.labels(status="locked").inc()
            MODEM_LAST_UPDATE.labels(status="locked").set_to_current_time()
            raise MetricUpdateFailedException("Metrics are already being updated")

        async with self.__metrics_updating_lock:
            registry = CollectorRegistry()
            # create metrics
            # note: _info will be postfixed
            metric_modem_info = Info("modem", "Modem information", registry=registry)
            metric_modem_uptime = Gauge("modem_uptime", "Uptime", registry=registry)
            metric_node_boot_time = Gauge(
                "node_boot_time_seconds",
                "Node boot time, in unixtime (shifts when clocks between host and modem skew more than 10s).",
                registry=registry,
            )
            metric_service_flow_max_traffic_rate = Gauge(
                "modem_service_flow_max_traffic_rate",
                "Provisioned max traffic rate in bps",
                ["direction", "flow_id"],
                registry=registry,
            )
            metric_service_flow_max_traffic_burst = Gauge(
                "modem_service_flow_max_traffic_burst",
                "Max traffic burst in bytes",
                ["direction", "flow_id"],
                registry=registry,
            )
            metric_service_flow_min_reserved_rate = Gauge(
                "modem_service_flow_min_reserved_rate",
                "Min reserved rate in bps",
                ["direction", "flow_id"],
                registry=registry,
            )
            metric_service_flow_max_concatenated_burst = Gauge(
                "modem_service_flow_max_concatenated_burst",
                "Max concatenated burst in bytes",
                ["direction", "flow_id"],
                registry=registry,
            )
            metric_service_flow_info = Info(
                "modem_service_flow",
                "Service flow information",
                ["direction", "flow_id"],
                registry=registry,
            )
            metric_registration_complete = Gauge(
                "modem_registration_complete",
                "1 if DOCSIS registration complete",
                registry=registry,
            )
            metric_downstream_registration_locked = Gauge(
                "modem_downstream_registration_locked",
                "1 if downstream locked",
                registry=registry,
            )
            metric_software_update_info = Info(
                "modem_software_update",
                "Software update status",
                registry=registry,
            )
            metric_modem_mode_enabled = Gauge(
                "modem_mode_enabled",
                "1 if modem mode enabled",
                registry=registry,
            )

            # gather metrics in parallel
            try:
                # Retain the result type of each call beyond gather's fixed-arity overloads.
                system_info_task = asyncio.create_task(self.__fetch_system_info())
                state_task = asyncio.create_task(self.client.system_state())
                downstream_task = asyncio.create_task(
                    self.__update_downstream_channel_metrics(registry)
                )
                upstream_task = asyncio.create_task(
                    self.__update_upstream_channel_metrics(registry)
                )
                logs_task = asyncio.create_task(self.client.modem_event_log())
                flows_task = asyncio.create_task(self.client.modem_service_flows())
                registration_task = asyncio.create_task(self.client.modem_registration())
                update_task = asyncio.create_task(self.client.modem_software_update())
                mode_task = asyncio.create_task(self.client.modem_mode())
                provisioning_task = asyncio.create_task(self.client.system_provisioning())
                await self._gather_tasks(
                    (
                        system_info_task,
                        state_task,
                        downstream_task,
                        upstream_task,
                        logs_task,
                        flows_task,
                        registration_task,
                        update_task,
                        mode_task,
                        provisioning_task,
                    )
                )
                system_info = system_info_task.result()
                state = state_task.result()
                self.__log_based_metrics(registry, logs_task.result())
                service_flows = flows_task.result()
                registration = registration_task.result()
                software_update = update_task.result()
                modem_mode = mode_task.result()
                provisioning = provisioning_task.result()

                info_labels = {
                    "mac": state.mac_address,
                    "serial": state.serial_number,
                    "boot_file_name": state.boot_file_name,
                    "docsis_version": state.docsis_version,
                    "status": state.status,
                    "max_cpes": str(state.max_cpes),
                    "access_allowed": str(state.access_allowed).lower(),
                    "baseline_privacy_enabled": str(state.baseline_privacy_enabled).lower(),
                    "provisioning_mode": provisioning.provisioning_mode,
                    "ds_lite_enabled": str(provisioning.ds_lite_enabled).lower(),
                }
                if system_info:
                    info_labels["software_version"] = system_info.software_version
                    info_labels["hardware_version"] = system_info.hardware_version

                metric_modem_info.info(info_labels)

                metric_modem_uptime.set(state.up_time)

                # only update the boot time if it shifted more than 10s. This
                # stabilizes the value.
                boot_time = time.time() - state.up_time
                if abs(boot_time - self.__last_boot_time) > 10:
                    self.__last_boot_time = boot_time
                # the metrics in the registry get re-created every time => set
                # the value every time.
                metric_node_boot_time.set(self.__last_boot_time)

                for sf in service_flows:
                    labels = {
                        "direction": sf.direction,
                        "flow_id": str(sf.id),
                    }
                    metric_service_flow_max_traffic_rate.labels(**labels).set(sf.max_traffic_rate)
                    metric_service_flow_max_traffic_burst.labels(**labels).set(sf.max_traffic_burst)
                    metric_service_flow_min_reserved_rate.labels(**labels).set(sf.min_reserved_rate)
                    metric_service_flow_max_concatenated_burst.labels(**labels).set(
                        sf.max_concatenated_burst
                    )
                    metric_service_flow_info.labels(**labels).info(
                        {"schedule_type": sf.schedule_type}
                    )

                metric_registration_complete.set(1 if registration.registration_complete else 0)
                metric_downstream_registration_locked.set(
                    1 if registration.downstream_locked else 0
                )
                metric_software_update_info.info({"status": software_update.status})
                metric_modem_mode_enabled.set(1 if modem_mode.enabled else 0)

                MODEM_UPDATE_COUNT.labels(status="success").inc()
                MODEM_LAST_UPDATE.labels(status="success").set_to_current_time()

                self.registry = registry
                MODEM_UP.set(1)
            except (
                TimeoutError,
                aiohttp.ClientResponseError,
                aiohttp.ClientConnectorError,
            ) as e:
                LOG.exception("Failed to gather metrics")
                MODEM_UPDATE_COUNT.labels(status="failed").inc()
                MODEM_LAST_UPDATE.labels(status="failed").set_to_current_time()
                MODEM_UP.set(0)

                raise MetricUpdateFailedException() from e
            except LoginFailedException as e:
                MODEM_UPDATE_COUNT.labels(status="login_failed").inc()
                MODEM_LAST_UPDATE.labels(status="login_failed").set_to_current_time()
                MODEM_UP.set(0)

                raise MetricUpdateFailedException() from e
            finally:
                # async logout so we do not block the web interface
                # keep strong reference to task to prevent GC before it runs/finishes:
                task = asyncio.create_task(self.client._logout())
                task.add_done_callback(self.background_tasks.discard)
                self.background_tasks.add(task)

    async def __fetch_system_info(self) -> SystemInfoResult | None:
        # An unconfigured password is not a failed login attempt.
        try:
            return await self.client.system_info()
        except LoginFailedException:
            if self.client.password:
                raise
        except aiohttp.ClientResponseError, AssertionError:
            pass
        LOG.debug("system_info unavailable (requires auth), skipping")
        return None

    async def __update_upstream_channel_metrics(self, registry: CollectorRegistry):
        metric_upstream_frequency = Gauge(
            "modem_upstream_frequency",
            "Upstream frequency",
            ["channel", "channel_type"],
            registry=registry,
        )
        metric_upstream_locked = Gauge(
            "modem_upstream_locked",
            "Upstream locked",
            ["channel", "channel_type"],
            registry=registry,
        )
        metric_upstream_power = Gauge(
            "modem_upstream_power",
            "Upstream power",
            ["channel", "channel_type"],
            registry=registry,
        )

        # Technically a counter, but value of a counter can not be set
        metric_upstream_timeouts = Gauge(
            "modem_upstream_timeout_total",
            "Upstream timeouts by type",
            ["channel", "channel_type", "timeout_type"],
            registry=registry,
        )

        metric_upstream_atdma_info = Info(
            "modem_upstream_atdma",
            "Information on ATDMA channel",
            ["channel", "channel_type"],
            registry=registry,
        )
        metric_upstream_ofdma_info = Info(
            "modem_upstream_ofdma",
            "Information on OFDMA channel",
            ["channel", "channel_type"],
            registry=registry,
        )

        self.modem_upstreams = await self.client.modem_upstreams()
        for ch in self.modem_upstreams:
            metric_upstream_frequency.labels(
                channel=ch.channel_id, channel_type=ch.channel_type
            ).set(ch.frequency)
            metric_upstream_locked.labels(channel=ch.channel_id, channel_type=ch.channel_type).set(
                1 if ch.lock_status else 0
            )
            metric_upstream_power.labels(channel=ch.channel_id, channel_type=ch.channel_type).set(
                ch.power
            )

            metric_upstream_timeouts.labels(
                channel=ch.channel_id, channel_type=ch.channel_type, timeout_type="t3"
            ).set(ch.t3_timeouts)
            metric_upstream_timeouts.labels(
                channel=ch.channel_id, channel_type=ch.channel_type, timeout_type="t4"
            ).set(ch.t4_timeouts)

            # The client chooses the subtype from this wire tag. Keep tag dispatch
            # so unrecognised tags still raise instead of emitting subtype metrics.
            match ch.channel_type:
                case "atdma":
                    ch = cast(ModemATDMAUpstreamChannelResult, ch)
                    metric_upstream_atdma_info.labels(
                        channel=ch.channel_id, channel_type=ch.channel_type
                    ).info(
                        {
                            "modulation": ch.modulation,
                            "symbol_rate": str(ch.symbol_rate),
                        }
                    )
                    metric_upstream_timeouts.labels(
                        channel=ch.channel_id,
                        channel_type=ch.channel_type,
                        timeout_type="t1",
                    ).set(ch.t1_timeouts)
                    metric_upstream_timeouts.labels(
                        channel=ch.channel_id,
                        channel_type=ch.channel_type,
                        timeout_type="t2",
                    ).set(ch.t2_timeouts)
                case "ofdma":
                    ch = cast(ModemOFDMAUpstreamChannelResult, ch)
                    metric_upstream_ofdma_info.labels(
                        channel=ch.channel_id, channel_type=ch.channel_type
                    ).info(
                        {
                            "modulation": ch.modulation,
                            "channel_width_hz": str(ch.channel_width),
                            "fft_type": ch.fft_type,
                            "number_of_active_subcarriers": str(ch.number_of_active_subcarriers),
                        }
                    )
                case _:
                    raise ValueError(f"Unknown channel type: {ch.channel_type}")

    async def __update_downstream_channel_metrics(self, registry: CollectorRegistry) -> None:
        metric_downstream_frequency = Gauge(
            "modem_downstream_frequency",
            "Downstream frequency",
            ["channel", "channel_type"],
            registry=registry,
        )
        metric_downstream_rx_mer = Gauge(
            "modem_downstream_rx_mer",
            "Downstream RX MER",
            ["channel", "channel_type"],
            registry=registry,
        )
        metric_downstream_power = Gauge(
            "modem_downstream_power",
            "Downstream power",
            ["channel", "channel_type"],
            registry=registry,
        )
        metric_downstream_locked = Gauge(
            "modem_downstream_locked",
            "Downstream lock status",
            ["channel", "channel_type"],
            registry=registry,
        )

        # Technically a counter, but counter value can not be set
        metric_downstream_errors = Gauge(
            "modem_downstream_errors_total",
            "Downstream errors",
            ["channel", "channel_type", "error_type"],
            registry=registry,
        )

        metric_downstream_qam_snr = Gauge(
            "modem_downstream_qam_snr",
            "Downstream SNR",
            ["channel", "channel_type"],
            registry=registry,
        )
        metric_downstream_qam_info = Info(
            "modem_downstream_qam",
            "Downstream info",
            ["channel", "channel_type"],
            registry=registry,
        )

        metric_downstream_ofdm_info = Info(
            "modem_downstream_ofdm",
            "Downstream info",
            ["channel", "channel_type"],
            registry=registry,
        )

        downstreams_task = asyncio.create_task(self.client.modem_downstreams())
        primary_task = asyncio.create_task(self.client.modem_primary_downstream())
        await self._gather_tasks((downstreams_task, primary_task))
        self.modem_downstreams = downstreams_task.result()
        primary_downstream = primary_task.result()

        for ch in self.modem_downstreams:
            metric_downstream_frequency.labels(
                channel=ch.channel_id, channel_type=ch.channel_type
            ).set(ch.frequency)
            metric_downstream_rx_mer.labels(
                channel=ch.channel_id, channel_type=ch.channel_type
            ).set(ch.rx_mer)
            metric_downstream_power.labels(channel=ch.channel_id, channel_type=ch.channel_type).set(
                ch.power
            )
            metric_downstream_locked.labels(
                channel=ch.channel_id,
                channel_type=ch.channel_type,
            ).set(1 if ch.lock_status else 0)

            metric_downstream_errors.labels(
                channel=ch.channel_id,
                channel_type=ch.channel_type,
                error_type="corrected",
            ).set(ch.corrected_errors)
            metric_downstream_errors.labels(
                channel=ch.channel_id,
                channel_type=ch.channel_type,
                error_type="uncorrected",
            ).set(ch.uncorrected_errors)

            # Preserve wire-tag dispatch for the same reason as on upstream channels.
            match ch.channel_type:
                case "sc_qam":
                    ch = cast(ModemQAMDownstreamChannelResult, ch)
                    metric_downstream_qam_snr.labels(
                        channel=ch.channel_id, channel_type=ch.channel_type
                    ).set(ch.snr)
                    metric_downstream_qam_info.labels(
                        channel=ch.channel_id,
                        channel_type=ch.channel_type,
                    ).info(
                        {
                            "modulation": ch.modulation,
                            "primary": (
                                "true"
                                if ch.channel_id == primary_downstream.channel_id
                                else "false"
                            ),
                        }
                    )
                case "ofdm":
                    ch = cast(ModemOFDMDownstreamChannelResult, ch)
                    metric_downstream_ofdm_info.labels(
                        channel=ch.channel_id, channel_type=ch.channel_type
                    ).info(
                        {
                            "modulation": ch.modulation,
                            "channel_width_hz": str(ch.channel_width),
                            "fft_type": ch.fft_type,
                            "number_of_active_subcarriers": str(ch.number_of_active_subcarriers),
                        }
                    )
                case _:
                    raise ValueError(f"Unknown downstream type {ch.channel_type}")

    def __log_based_metrics(
        self, registry: CollectorRegistry, log_lines: list[EventLogItem]
    ) -> None:
        """
        Gather metrics from the logs.

        This goes through some pain to keep all profile messages for channels that are still present. There are two reasons:
          * The modem expires log entries after enough have been produced. The downstream message is rare in known setups, so that ends to be no longer be present otherwise.
          * We do not use the regular registry, and using that would mean explicitly deleting no longer present channels their profile
        """
        metric_channel_profile = Gauge(
            "modem_channel_profile",
            "Profile assigned to channel",
            ["direction", "channel_id", "slot"],
            registry=registry,
        )
        metric_ds_ofdm_profile_failure = Gauge(
            "modem_cmstatus_info",
            "FEC errors were over limit on one of the assigned downstream OFDM profiles of a channel",
            ["channel_id", "profile", "type"],
            registry=registry,
        )
        # Actually a Counter, but Counter would get a non-sensical (beccuse we recreate every request)
        # _created metric.
        metric_log_reboots = Gauge(
            "modem_reboot_count",
            "Number of reboots in modem log",
            registry=registry,
        )
        metric_log_by_priority = Gauge(
            "modem_log_count", "Number of log messages", ["priority"], registry=registry
        )

        log_lines = [
            line for line in log_lines if self.include_login_messages or not is_login_message(line)
        ]
        for line in log_lines:
            metric_log_by_priority.labels(priority=line.priority).inc()

        # print the new log message
        current_messages = set(log_lines)
        new_messages = current_messages - self.previous_logs
        for msg in sorted(new_messages):
            MODEM_LOG.info("%s [%s]: %s", msg.time.isoformat(), msg.priority, msg.message)
        self.previous_logs = current_messages

        # parse the log lines
        log_messages = [line.parse() for line in reversed(log_lines)]

        # count reboots and find the last, so we only parse messages
        # that apply to this power cycle.
        last_reboot_idx = 0
        for idx, message in enumerate(log_messages):
            match message:
                case RebootMessage(reason=_):
                    metric_log_reboots.inc()
                    last_reboot_idx = idx

        for message in log_messages[last_reboot_idx:]:
            # Process the first downstream and upstream messages
            match message:
                case CMStatusMessageOFDM(
                    channel_id=channel_id,
                    ds_id=_,
                    event_code=event_code,
                    profile=profile,
                ):
                    if event_code in (16, 24):
                        value = 1 if event_code == 16 else 0

                        metric_ds_ofdm_profile_failure.labels(
                            channel_id=channel_id,
                            profile=profile,
                            type="ofdm_profile_failure",
                        ).set(value)
                case DownstreamProfileMessage():
                    self.profile_messages.add(message)
                case UpstreamProfileMessage():
                    self.profile_messages.add(message)

        self.profile_messages.update_for_channels(self.modem_downstreams, self.modem_upstreams)

        for message in self.profile_messages:
            match message:
                case DownstreamProfileMessage(
                    channel_id=channel_id,
                    previous_profile=_,
                    profile=profile,
                ):
                    for idx, slot_profile in enumerate(profile):
                        metric_channel_profile.labels(
                            direction="downstream",
                            channel_id=channel_id,
                            slot=str(idx + 1),
                        ).set(slot_profile)
                case UpstreamProfileMessage(
                    channel_id=channel_id,
                    previous_profile=_,
                    profile=profile,
                ):
                    for idx, slot_profile in enumerate(profile):
                        metric_channel_profile.labels(
                            direction="upstream",
                            channel_id=channel_id,
                            slot=str(idx + 1),
                        ).set(slot_profile)

    async def index(self, _: web.Request) -> web.Response:
        """Serve an index page."""
        logs = [
            line
            for line in await self.client.modem_event_log()
            if self.include_login_messages or not is_login_message(line)
        ]

        return web.Response(
            text=templates.index_template(logs),
            content_type="text/html",
        )


@click.command()
@click.option("-v", "--verbose", count=True)
@click.option(
    "-u",
    "--base-url",
    envvar="MODEM_URL",
    default=None,
    help="URL to modem - default from MODEM_URL",
)
@click.option("--include-login-messages", is_flag=True, default=False)
@click.option("-p", "--port", default=8080, help="Port to listen on")
@click.option(
    "--password",
    envvar="MODEM_PASSWORD",
    default=None,
    help="Password - default from MODEM_PASSWORD",
)
def main(
    verbose, port: int, password: str | None, base_url: str | None, include_login_messages: bool
):
    asyncio.run(
        async_main(
            verbose,
            port,
            password,
            base_url,
            include_login_messages=include_login_messages,
        )
    )


async def async_main(
    verbose, port: int, password: str | None, base_url: str | None, include_login_messages: bool
):
    if verbose > 0:
        import logging

        logging.basicConfig(level=logging.DEBUG)

    async with build_client(base_url=base_url, password=password, require_password=False) as client:
        exporter = Exporter(client, port, include_login_messages=include_login_messages)
        await exporter.run()


if __name__ == "__main__":
    main()
