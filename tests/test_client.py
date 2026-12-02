import collections
import datetime
import logging
import random
from typing import cast

import pytest
from pytest import LogCaptureFixture

from sagemcom_f3896_client import SagemcomModemSessionClient
from sagemcom_f3896_client.models import (
    ModemATDMAUpstreamChannelResult,
    ModemOFDMAUpstreamChannelResult,
    ModemOFDMDownstreamChannelResult,
    ModemQAMDownstreamChannelResult,
)
from tests.util import requires_modem_password

logging.basicConfig(level=logging.DEBUG)
LOG = logging.getLogger(__name__)


@requires_modem_password()
@pytest.mark.asyncio
async def test_echo(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    randint = random.randint(0, 1_000_000)

    echoed = cast(dict[str, object], await client.echo({"value": randint}))
    assert echoed["value"] == randint


@requires_modem_password()
@pytest.mark.asyncio
async def test_modem_state(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    state = await client.system_state()
    assert state.up_time > 0
    assert state.status == "operational"


@requires_modem_password()
@pytest.mark.asyncio
async def test_event_log(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    log_elements = await client.modem_event_log()

    cnt = collections.Counter([elem.priority for elem in log_elements])
    assert cnt["alert"] + cnt["notice"] + cnt["error"] + cnt["warning"] + cnt["critical"] == len(
        log_elements
    )

    now = datetime.datetime.now(tz=datetime.UTC)

    for elem in log_elements:
        # assume all log elements are less than a year old
        assert (now - elem.time) < datetime.timedelta(days=365)


@requires_modem_password()
@pytest.mark.asyncio
async def test_modem_service_flows(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    flows = await client.modem_service_flows()

    for flow in flows:
        assert flow.id > 0
        assert flow.direction is not None
        assert flow.max_traffic_rate > 0
        assert flow.max_traffic_burst >= 0
        assert flow.max_concatenated_burst >= 0
        assert flow.min_reserved_rate >= 0
        assert flow.schedule_type is not None


@requires_modem_password()
@pytest.mark.asyncio
async def test_modem_downstreams(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    downstreams = await client.modem_downstreams()

    for ds in downstreams:
        assert ds.rx_mer >= 0 and ds.rx_mer < 100
        assert ds.power >= -5
        assert ds.lock_status is not None
        assert ds.corrected_errors >= 0
        assert ds.uncorrected_errors >= 0
        assert ds.channel_id > 0

        match ds.channel_type:
            case "sc_qam":
                assert isinstance(ds, ModemQAMDownstreamChannelResult)
                assert ds.frequency > 10_000_000 and ds.frequency < 1_000_000_000
                assert ds.snr > 0
                assert ds.modulation in ("qam_256",)
            case "ofdm":
                assert isinstance(ds, ModemOFDMDownstreamChannelResult)
                # DOCSIS 3.1 PHY: at least 22 MHz modulated,
                # up to a 192 MHz nominal channel. The modem reports width in Hz.
                assert 22_000_000 <= ds.channel_width <= 192_000_000, (
                    "OFDM downstream width is outside the supported Hz range"
                )
                assert ds.fft_type in ("2K", "4K", "8K", "16K")
                assert ds.number_of_active_subcarriers > 0
                assert ds.modulation in (
                    "qam_4096",
                    "qam_2048",
                    "qam_1024",
                    "qam_512",
                    "qam_256",
                )
            case _:
                raise ValueError(f"unknown channel_type: {ds.channel_type}")


@requires_modem_password()
@pytest.mark.asyncio
async def test_modem_upstreams(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    upstreams = await client.modem_upstreams()

    for us in upstreams:
        assert us.channel_id > 0
        assert us.frequency > 10_000_000 and us.frequency < 1_000_000_000
        assert us.lock_status is not None
        assert us.power > -50 and us.power < 50
        assert us.modulation in ("qam_64", "qam_256")

        assert us.t3_timeouts >= 0
        assert us.t4_timeouts >= 0

        match us.channel_type:
            case "atdma":
                assert isinstance(us, ModemATDMAUpstreamChannelResult)
                assert us.symbol_rate > 0 and us.symbol_rate <= 10240
                assert us.t1_timeouts >= 0
                assert us.t2_timeouts >= 0
            case "ofdma":
                assert isinstance(us, ModemOFDMAUpstreamChannelResult)
                assert us.channel_width > 2_000_000 and us.channel_width < 200_000_000
                assert us.fft_type in ("4K", "2K")
                assert us.number_of_active_subcarriers > 0
            case _:
                raise ValueError(f"unknown channel_type: {us.channel_type}")


@requires_modem_password()
@pytest.mark.asyncio
async def test_primary_downstream(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    downstream = await client.modem_primary_downstream()
    assert downstream.channel_id > 0

    all_downstreams = await client.modem_downstreams()
    assert downstream in all_downstreams


@requires_modem_password()
@pytest.mark.asyncio
async def test_system_info(client: SagemcomModemSessionClient, caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    info = await client.system_info()
    assert "F3896" in info.model_name


@requires_modem_password()
@pytest.mark.asyncio
async def test_system_provisioning(
    client: SagemcomModemSessionClient, caplog: pytest.LogCaptureFixture
):
    caplog.set_level(logging.DEBUG)

    provision_status = await client.system_provisioning()
    assert provision_status.provisioning_mode == "disable"
    assert len(list(filter(":".__eq__, provision_status.mac_address))) == 5


@requires_modem_password()
@pytest.mark.asyncio
async def test_modem_registration(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    registration = await client.modem_registration()
    assert isinstance(registration.registration_complete, bool)
    assert isinstance(registration.downstream_locked, bool)


@requires_modem_password()
@pytest.mark.asyncio
async def test_modem_software_update(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    software_update = await client.modem_software_update()
    assert isinstance(software_update.status, str)
    assert len(software_update.status) > 0


@requires_modem_password()
@pytest.mark.asyncio
async def test_modem_mode(client: SagemcomModemSessionClient, caplog: LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    modem_mode = await client.modem_mode()
    assert isinstance(modem_mode.enabled, bool)
