import asyncio
import datetime
import json
import os
import signal
import subprocess
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path
from textwrap import dedent
from typing import cast
from unittest.mock import AsyncMock, Mock

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer, unused_port
from prometheus_client import REGISTRY, CollectorRegistry, Gauge

from sagemcom_f3896_client.client import SagemcomModemClient, SagemcomModemSessionClient
from sagemcom_f3896_client.exporter import Exporter, MetricUpdateFailedException
from sagemcom_f3896_client.models import (
    EventLogItem,
    ModemATDMAUpstreamChannelResult,
    ModemModeResult,
    ModemQAMDownstreamChannelResult,
    ModemServiceFlowResult,
    ModemStateResult,
    RegistrationResult,
    SoftwareUpdateResult,
    SystemInfoResult,
    SystemProvisioningResponse,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _sample_state() -> ModemStateResult:
    return ModemStateResult(
        boot_file_name="boot.bin",
        docsis_version="3.1",
        mac_address="00:00:00:00:00:01",
        serial_number="SERIAL0001",
        up_time=1200,
        access_allowed=True,
        status="operational",
        max_cpes=4,
        baseline_privacy_enabled=True,
    )


def _sample_ds_channel(channel_id: int = 32) -> ModemQAMDownstreamChannelResult:
    return ModemQAMDownstreamChannelResult(
        channel_type="sc_qam",
        channel_id=channel_id,
        frequency=402_000_000,
        rx_mer=38.0,
        power=2.0,
        lock_status=True,
        corrected_errors=0,
        uncorrected_errors=0,
        snr=38,
        modulation="qam_256",
    )


def _sample_us_channel(channel_id: int = 27) -> ModemATDMAUpstreamChannelResult:
    return ModemATDMAUpstreamChannelResult(
        channel_type="atdma",
        channel_id=channel_id,
        frequency=36_000_000,
        lock_status=True,
        power=42.0,
        modulation="qam_64",
        symbol_rate=5120,
        t1_timeouts=0,
        t2_timeouts=0,
        t3_timeouts=0,
        t4_timeouts=0,
    )


def _ds_profile_log(channel_id: int, profile: str = "1 2 3") -> EventLogItem:
    return EventLogItem(
        time=datetime.datetime(2026, 1, 1, 0, 0, tzinfo=datetime.UTC),
        priority="notice",
        message=(
            f"DS profile assignment change. DS Chan ID: {channel_id}; "
            f"Previous Profile: ; New Profile: {profile}.;"
        ),
    )


def _us_profile_log(channel_id: int, profile: str = "1 2") -> EventLogItem:
    return EventLogItem(
        time=datetime.datetime(2026, 1, 1, 0, 1, tzinfo=datetime.UTC),
        priority="notice",
        message=(
            f"US profile assignment change. US Chan ID: {channel_id}; "
            f"Previous Profile: ; New Profile: {profile}.;"
        ),
    )


def _make_fake_modem() -> Mock:
    modem = Mock(spec=SagemcomModemSessionClient)
    modem.system_info = AsyncMock(
        return_value=SystemInfoResult(
            model_name="F3896-LG",
            software_version="1.0.0",
            hardware_version="1.0",
        )
    )
    modem.system_state = AsyncMock(return_value=_sample_state())
    modem.modem_downstreams = AsyncMock(return_value=[_sample_ds_channel(32)])
    modem.modem_primary_downstream = AsyncMock(return_value=_sample_ds_channel(32))
    modem.modem_upstreams = AsyncMock(return_value=[_sample_us_channel(27)])
    modem.modem_event_log = AsyncMock(return_value=[])
    modem.modem_service_flows = AsyncMock(
        return_value=[
            ModemServiceFlowResult(
                id=1,
                direction="downstream",
                max_traffic_rate=100_000_000,
                max_traffic_burst=64_000,
                min_reserved_rate=0,
                max_concatenated_burst=0,
                schedule_type="bestEffort",
            )
        ]
    )
    modem.modem_registration = AsyncMock(
        return_value=RegistrationResult(registration_complete=True, downstream_locked=True)
    )
    modem.modem_software_update = AsyncMock(
        return_value=SoftwareUpdateResult(status="complete_from_management")
    )
    modem.modem_mode = AsyncMock(return_value=ModemModeResult(enabled=True))
    modem.system_provisioning = AsyncMock(
        return_value=SystemProvisioningResponse(
            provisioning_mode="disable",
            mac_address="00:00:00:00:00:01",
            ds_lite_enabled=False,
        )
    )
    modem._logout = AsyncMock(return_value=None)
    return modem


def _modem_test_app(
    request_log: list[str],
    *,
    on_state: Callable[[], Awaitable[None]] | None = None,
    on_logout: Callable[[], Awaitable[None]] | None = None,
) -> web.Application:
    async def login(request: web.Request) -> web.Response:
        request_log.append(request.path)
        body = await request.json()
        if body.get("password") != "test-password":
            return web.Response(status=401)
        return web.json_response(
            {"created": {"token": "fixture-token", "userLevel": "user", "userId": 1}}
        )

    async def logout(request: web.Request) -> web.Response:
        request_log.append(request.path)
        if on_logout is not None:
            await on_logout()
        return web.Response(status=204)

    async def system_info(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response(
            {
                "info": {
                    "modelName": "F3896-LG",
                    "softwareVersion": "1.0.0",
                    "hardwareVersion": "1.0",
                }
            }
        )

    async def state(request: web.Request) -> web.Response:
        request_log.append(request.path)
        if on_state is not None:
            await on_state()
        return web.json_response(
            {
                "cablemodem": {
                    "bootFilename": "boot.bin",
                    "docsisVersion": "3.1",
                    "macAddress": "00:00:00:00:00:01",
                    "serialNumber": "SERIAL0001",
                    "upTime": 1200,
                    "accessAllowed": True,
                    "status": "operational",
                    "maxCPEs": 4,
                    "baselinePrivacyEnabled": True,
                }
            }
        )

    async def downstreams(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response(
            {
                "downstream": {
                    "channels": [
                        {
                            "channelType": "sc_qam",
                            "channelId": 32,
                            "frequency": 402_000_000,
                            "power": 2.0,
                            "modulation": "qam_256",
                            "snr": 38,
                            "rxMer": 38.0,
                            "correctedErrors": 0,
                            "uncorrectedErrors": 0,
                            "lockStatus": "locked",
                        }
                    ]
                }
            }
        )

    async def primary_downstream(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response(
            {
                "channel": {
                    "channelType": "sc_qam",
                    "channelId": 32,
                    "frequency": 402_000_000,
                    "power": 2.0,
                    "modulation": "qam_256",
                    "snr": 38,
                    "rxMer": 38.0,
                    "correctedErrors": 0,
                    "uncorrectedErrors": 0,
                    "lockStatus": "locked",
                }
            }
        )

    async def upstreams(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response({"upstream": {"channels": []}})

    async def eventlog(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response({"eventlog": []})

    async def serviceflows(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response({"serviceFlows": []})

    async def registration(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response(
            {"registration": {"registrationComplete": True, "downstreamLocked": True}}
        )

    async def softwareupdate(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response({"softwareUpdate": {"status": "complete_from_management"}})

    async def modemmode(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response({"modemmode": {"enable": True}})

    async def provisioning(request: web.Request) -> web.Response:
        request_log.append(request.path)
        return web.json_response(
            {
                "provisioning": {
                    "mode": "disable",
                    "macAddress": "00:00:00:00:00:01",
                    "dsLite": {"enable": False},
                }
            }
        )

    app = web.Application()
    app.router.add_post("/rest/v1/user/login", login)
    app.router.add_delete("/rest/v1/user/{user}/token/{token}", logout)
    app.router.add_get("/rest/v1/system/info", system_info)
    app.router.add_get("/rest/v1/cablemodem/state_", state)
    app.router.add_get("/rest/v1/cablemodem/downstream", downstreams)
    app.router.add_get("/rest/v1/cablemodem/downstream/primary_", primary_downstream)
    app.router.add_get("/rest/v1/cablemodem/upstream", upstreams)
    app.router.add_get("/rest/v1/cablemodem/eventlog", eventlog)
    app.router.add_get("/rest/v1/cablemodem/serviceflows", serviceflows)
    app.router.add_get("/rest/v1/cablemodem/registration", registration)
    app.router.add_get("/rest/v1/system/softwareupdate", softwareupdate)
    app.router.add_get("/rest/v1/system/modemmode", modemmode)
    app.router.add_get("/rest/v1/system/gateway/provisioning", provisioning)
    return app


@pytest.mark.asyncio
@pytest.mark.parametrize("has_previous_scrape", [True, False], ids=["cached", "empty"])
async def test_metrics_keep_previous_values_when_modem_request_times_out(has_previous_scrape):
    modem = Mock(spec=SagemcomModemSessionClient)
    modem.system_state.side_effect = TimeoutError
    modem.modem_downstreams.return_value = []
    modem.modem_upstreams.return_value = []
    modem.modem_event_log.return_value = []
    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=0)
    exporter.registry = CollectorRegistry()
    if has_previous_scrape:
        Gauge("modem_uptime", "Uptime", registry=exporter.registry).set(42)
    failed_before = REGISTRY.get_sample_value("modem_update_total", {"status": "failed"}) or 0.0

    async with TestClient(TestServer(exporter.app)) as client:
        response = await client.get("/metrics", headers={"Accept": "application/openmetrics-text"})
        assert response.status == 200
        assert response.headers["Content-Type"] == "text/plain; version=1.0.0; charset=utf-8", (
            "Metrics must declare the Prometheus text format"
        )
        metrics = await response.text()
        assert metrics.startswith("# HELP "), "Metrics must start with a HELP line"
        lines = metrics.splitlines()
        assert "# EOF" not in lines
        assert "modem_up 0.0" in lines
        if has_previous_scrape:
            assert "# HELP modem_uptime Uptime" in lines
            assert "# TYPE modem_uptime gauge" in lines
            assert "modem_uptime 42.0" in lines
        assert (
            "# HELP modem_update_total Number of updates from the modem. A request where the exporter "
            "did not wait for results (timeout) can still result in success or failure."
        ) in lines
        assert "# TYPE modem_update_total counter" in lines
        assert f'modem_update_total{{status="failed"}} {failed_before + 1}' in lines


@pytest.mark.asyncio
async def test_modem_up_for_busy_and_timed_out_scrapes():
    modem = _make_fake_modem()
    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=0)
    state_started = asyncio.Event()
    release_state = asyncio.Event()

    async def slow_state():
        state_started.set()
        await release_state.wait()
        return _sample_state()

    async with TestClient(TestServer(exporter.app)) as client:
        response = await client.get("/metrics")
        assert response.status == 200
        assert "modem_up 1.0" in (await response.text()).splitlines()

        modem.system_state.side_effect = slow_state
        update = asyncio.create_task(exporter.update_metrics())
        try:
            await asyncio.wait_for(state_started.wait(), timeout=2)
            response = await client.get("/metrics")
            assert response.status == 200
            assert "modem_up 1.0" in (await response.text()).splitlines()
        finally:
            release_state.set()
            await asyncio.wait_for(update, timeout=2)

        release_state.clear()
        exporter.metrics_timeout = 0
        try:
            response = await client.get("/metrics")
            assert response.status == 200
            lines = (await response.text()).splitlines()
            assert "modem_up 0.0" in lines
            assert "modem_uptime 1200.0" in lines
        finally:
            release_state.set()
            await asyncio.wait_for(asyncio.gather(*exporter.active_update_tasks), timeout=2)

    assert REGISTRY.get_sample_value("modem_up") == 1


@pytest.mark.asyncio
async def test_first_scrape_retains_profiles_when_event_log_returns_first(caplog):
    caplog.set_level("INFO")
    event_log_returned = asyncio.Event()
    modem = _make_fake_modem()

    async def fast_event_log():
        event_log_returned.set()
        return [_us_profile_log(27, "1 2"), _ds_profile_log(32, "1 2 3")]

    async def delayed_downstreams():
        await asyncio.wait_for(event_log_returned.wait(), timeout=2)
        return [_sample_ds_channel(32)]

    async def delayed_upstreams():
        await asyncio.wait_for(event_log_returned.wait(), timeout=2)
        return [_sample_us_channel(27)]

    modem.modem_event_log = AsyncMock(side_effect=fast_event_log)
    modem.modem_downstreams = AsyncMock(side_effect=delayed_downstreams)
    modem.modem_upstreams = AsyncMock(side_effect=delayed_upstreams)

    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=0)
    exporter.registry = CollectorRegistry()

    async with TestClient(TestServer(exporter.app)) as client:
        response = await client.get("/metrics")
        assert response.status == 200
        text = await response.text()

    assert "Dropping profile message for no longer present channel" not in caplog.text
    for slot, profile in enumerate(["1.0", "2.0", "3.0"], start=1):
        assert (
            f'modem_channel_profile{{channel_id="32",direction="downstream",slot="{slot}"}} {profile}'
            in text
        )
    for slot, profile in enumerate(["1.0", "2.0"], start=1):
        assert (
            f'modem_channel_profile{{channel_id="27",direction="upstream",slot="{slot}"}} {profile}'
            in text
        )

    # Subsequent scrape where upstream channel 27 disappears should prune it on that scrape.
    event_log_returned.clear()

    async def empty_upstreams():
        await asyncio.wait_for(event_log_returned.wait(), timeout=2)
        return []

    modem.modem_upstreams = AsyncMock(side_effect=empty_upstreams)
    async with TestClient(TestServer(exporter.app)) as client:
        response = await client.get("/metrics")
        assert response.status == 200
        text2 = await response.text()

    assert 'channel_id="32",direction="downstream"' in text2
    assert 'channel_id="27",direction="upstream"' not in text2


@pytest.mark.asyncio
async def test_failed_scrape_keeps_profile_messages_and_previous_logs_intact():
    modem = _make_fake_modem()
    initial_log = _ds_profile_log(32, "1 2 3")
    modem.modem_event_log = AsyncMock(return_value=[initial_log])
    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=0)
    exporter.registry = CollectorRegistry()

    await exporter.update_metrics()
    assert REGISTRY.get_sample_value("modem_up") == 1
    assert len(exporter.profile_messages) == 1
    assert exporter.previous_logs == {initial_log}

    event_log_returned = asyncio.Event()
    new_log = _us_profile_log(27, "1 2")

    async def second_event_log():
        event_log_returned.set()
        return [new_log, initial_log]

    async def failing_downstreams():
        await asyncio.wait_for(event_log_returned.wait(), timeout=2)
        raise TimeoutError

    modem.modem_event_log = AsyncMock(side_effect=second_event_log)
    modem.modem_downstreams = AsyncMock(side_effect=failing_downstreams)

    with pytest.raises(MetricUpdateFailedException):
        await exporter.update_metrics()

    assert REGISTRY.get_sample_value("modem_up") == 0
    assert len(exporter.profile_messages) == 1
    assert exporter.previous_logs == {initial_log}


@pytest.mark.asyncio
async def test_health_route_returns_200_without_calling_modem():
    modem = Mock(spec=SagemcomModemSessionClient)
    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=0)

    async with TestClient(TestServer(exporter.app)) as client:
        response = await client.get("/-/healthy")
        assert response.status == 200
        assert (await response.text()).strip().lower() == "ok"

    assert modem.mock_calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGINT], ids=["sigterm", "sigint"])
async def test_exporter_run_handles_signal_and_drains_background_tasks(sig: signal.Signals):
    port = unused_port()
    modem = _make_fake_modem()
    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=port)

    task_started = asyncio.Event()
    task_finished = False

    async def pending_logout() -> None:
        nonlocal task_finished
        task_started.set()
        await asyncio.sleep(0.05)
        task_finished = True

    bg_task = asyncio.create_task(pending_logout())
    bg_task.add_done_callback(exporter.background_tasks.discard)
    exporter.background_tasks.add(bg_task)
    await task_started.wait()

    run_task = asyncio.create_task(exporter.run())
    try:
        async with aiohttp.ClientSession() as session:
            for _ in range(50):
                try:
                    async with session.get(f"http://127.0.0.1:{port}/-/healthy") as resp:
                        assert resp.status == 200
                        break
                except aiohttp.ClientConnectorError:
                    await asyncio.sleep(0.02)
            else:
                pytest.fail("Exporter did not start listening on /-/healthy")

        assert signal.getsignal(sig) != signal.SIG_DFL, (
            f"No signal handler registered for {sig.name}"
        )
        os.kill(os.getpid(), sig)
        await asyncio.wait_for(run_task, timeout=2.0)

        assert task_finished is True
        async with aiohttp.ClientSession() as session:
            with pytest.raises(aiohttp.ClientConnectorError):
                await session.get(f"http://127.0.0.1:{port}/-/healthy")
    finally:
        if not run_task.done():
            run_task.cancel()
            await asyncio.gather(run_task, return_exceptions=True)
        if not bg_task.done():
            bg_task.cancel()
            await asyncio.gather(bg_task, return_exceptions=True)


@pytest.mark.asyncio
async def test_exporter_process_serves_healthy_and_exits_zero_on_sigterm():
    request_log: list[str] = []
    port = unused_port()

    async with TestServer(_modem_test_app(request_log)) as modem_server:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "sagemcom_f3896_client.exporter",
            "-p",
            str(port),
            "-u",
            str(modem_server.make_url("/")),
            "--password",
            "test-password",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            async with aiohttp.ClientSession() as session:
                for _ in range(100):
                    if proc.returncode is not None:
                        _, stderr = await proc.communicate()
                        pytest.fail(f"Exporter exited early ({proc.returncode}): {stderr.decode()}")
                    try:
                        async with session.get(f"http://127.0.0.1:{port}/-/healthy") as resp:
                            assert resp.status == 200
                            break
                    except aiohttp.ClientConnectorError:
                        await asyncio.sleep(0.05)
                else:
                    pytest.fail("Exporter subprocess never responded on /-/healthy")

                assert request_log == []
                async with session.get(f"http://127.0.0.1:{port}/metrics") as resp:
                    assert resp.status == 200

            proc.terminate()
            await asyncio.wait_for(proc.wait(), timeout=5.0)
            assert proc.returncode == 0
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()


@pytest.mark.parametrize(
    ("import_env", "invoke_env", "expected_url", "expected_password"),
    [
        ({"MODEM_URL": ""}, {}, "https://192.168.100.1", ""),
        (
            {},
            {"MODEM_URL": "https://modem.example", "MODEM_PASSWORD": "test-password"},
            "https://modem.example",
            "test-password",
        ),
    ],
    ids=["empty-url", "late-env"],
)
def test_exporter_command_resolves_modem_environment(
    import_env, invoke_env, expected_url, expected_password
):
    # Use a fresh process for import-time configuration without re-registering metrics.
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            dedent("""\
                import json
                import sys
                from unittest.mock import AsyncMock, Mock, patch

                from click.testing import CliRunner

                client = Mock(return_value=AsyncMock())
                with (
                    patch("sagemcom_f3896_client.SagemcomModemClient", client),
                    patch("sagemcom_f3896_client.client.SagemcomModemClient", client),
                ):
                    from sagemcom_f3896_client import exporter

                    with patch.object(exporter.Exporter, "run", new_callable=AsyncMock):
                        result = CliRunner().invoke(
                            exporter.main, env=json.loads(sys.argv[1]), catch_exceptions=False
                        )
                    assert result.exit_code == 0, result.output
                    client.assert_called_once_with(*sys.argv[2:])
                """),
            json.dumps(invoke_env),
            expected_url,
            expected_password,
        ],
        cwd=REPO_ROOT,
        env=import_env,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_dockerfile_defines_healthcheck():
    dockerfile = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    healthcheck_lines = [
        line for line in dockerfile.splitlines() if line.startswith("HEALTHCHECK ")
    ]
    assert healthcheck_lines, "Dockerfile must define a HEALTHCHECK instruction"
    assert "/-/healthy" in dockerfile
    assert "wget" in dockerfile


@pytest.mark.asyncio
async def test_scrape_starts_unauthenticated_telemetry_without_waiting_for_system_info():
    unauthenticated_started = asyncio.Event()
    modem = _make_fake_modem()

    async def slow_system_info():
        await asyncio.wait_for(unauthenticated_started.wait(), timeout=1.0)
        return SystemInfoResult(
            model_name="F3896-LG",
            software_version="1.0.0",
            hardware_version="1.0",
        )

    async def fast_state():
        unauthenticated_started.set()
        return _sample_state()

    modem.system_info = AsyncMock(side_effect=slow_system_info)
    modem.system_state = AsyncMock(side_effect=fast_state)

    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=0)
    exporter.registry = CollectorRegistry()

    async with asyncio.timeout(1.0):
        await exporter.update_metrics()

    samples = {
        sample.name: sample.labels
        for metric in exporter.registry.collect()
        for sample in metric.samples
        if sample.name == "modem_info"
    }
    assert samples["modem_info"]["software_version"] == "1.0.0"
    assert samples["modem_info"]["hardware_version"] == "1.0"


@pytest.mark.asyncio
async def test_exporter_scrape_with_empty_password_skips_login_attempt():
    request_log: list[str] = []
    async with (
        TestServer(_modem_test_app(request_log)) as modem_server,
        SagemcomModemClient(str(modem_server.make_url("/")), "") as client,
    ):
        exporter = Exporter(client, port=0)
        exporter.registry = CollectorRegistry()
        async with TestClient(TestServer(exporter.app)) as http_client:
            response = await http_client.get("/metrics")
            assert response.status == 200
            text = await response.text()

    assert "/rest/v1/user/login" not in request_log
    assert "/rest/v1/system/info" not in request_log
    assert "/rest/v1/cablemodem/state_" in request_log
    assert "modem_up 1.0" in text.splitlines()
    assert "modem_info{" in text
    assert "software_version" not in text
    assert "hardware_version" not in text


@pytest.mark.asyncio
async def test_modem_up_is_zero_after_login_rejection_and_cached_metrics_remain():
    request_log: list[str] = []
    async with (
        TestServer(_modem_test_app(request_log)) as modem_server,
        SagemcomModemClient(str(modem_server.make_url("/")), "test-password") as client,
    ):
        exporter = Exporter(client, port=0)
        async with TestClient(TestServer(exporter.app)) as http_client:
            response = await http_client.get("/metrics")
            assert response.status == 200
            assert "modem_up 1.0" in (await response.text()).splitlines()
            await asyncio.gather(*exporter.background_tasks)

            client.password = "rejected-password"
            response = await http_client.get("/metrics")
            assert response.status == 200
            text = await response.text()
            await asyncio.gather(*exporter.background_tasks)

    assert request_log.count("/rest/v1/user/login") == 2
    assert "modem_up 0.0" in text.splitlines()
    assert 'software_version="1.0.0"' in text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "update_completes_within_drain", [True, False], ids=["completes", "cancelled"]
)
async def test_exporter_run_drains_shielded_update_and_logout_on_sigterm(
    update_completes_within_drain: bool,
    caplog: pytest.LogCaptureFixture,
):
    caplog.set_level("INFO")
    request_log: list[str] = []
    state_started = asyncio.Event()
    release_state = asyncio.Event()
    logout_completed = asyncio.Event()
    port = unused_port()

    async def slow_state() -> None:
        state_started.set()
        await release_state.wait()

    async def slow_logout() -> None:
        await asyncio.sleep(0.05)
        logout_completed.set()

    app = _modem_test_app(request_log, on_state=slow_state, on_logout=slow_logout)
    async with (
        TestServer(app) as modem_server,
        SagemcomModemClient(str(modem_server.make_url("/")), "test-password") as client,
    ):
        exporter = Exporter(
            client,
            port=port,
            metrics_timeout=0.05,
            shutdown_timeout=0.5 if update_completes_within_drain else 0.1,
        )
        run_task = asyncio.create_task(exporter.run())
        try:
            async with aiohttp.ClientSession() as session:
                for _ in range(50):
                    try:
                        async with session.get(f"http://127.0.0.1:{port}/-/healthy") as resp:
                            assert resp.status == 200
                            break
                    except aiohttp.ClientConnectorError:
                        await asyncio.sleep(0.02)
                else:
                    pytest.fail("Exporter did not start listening on /-/healthy")

                async with session.get(f"http://127.0.0.1:{port}/metrics") as resp:
                    assert resp.status == 200

            await asyncio.wait_for(state_started.wait(), timeout=1.0)
            assert not logout_completed.is_set()

            os.kill(os.getpid(), signal.SIGTERM)

            if update_completes_within_drain:
                await asyncio.sleep(0.05)
                assert not run_task.done()
                assert not logout_completed.is_set()
                release_state.set()

            await asyncio.wait_for(run_task, timeout=2.0)

            assert logout_completed.is_set()
            assert "/rest/v1/user/1/token/fixture-token" in request_log
            assert not exporter.active_update_tasks
            assert not exporter.background_tasks
            assert "Logout failed" not in caplog.text
        finally:
            release_state.set()
            if not run_task.done():
                run_task.cancel()
                await asyncio.gather(run_task, return_exceptions=True)
