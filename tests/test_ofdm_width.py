from unittest.mock import create_autospec

import pytest

from sagemcom_f3896_client import SagemcomModemSessionClient
from sagemcom_f3896_client.models import ModemOFDMDownstreamChannelResult
from tests.test_client import test_modem_downstreams as check_modem_downstreams


def downstream_client(width_hz: float):
    client = create_autospec(SagemcomModemSessionClient, instance=True)
    client.modem_downstreams.return_value = [
        ModemOFDMDownstreamChannelResult(
            channel_id=1,
            frequency=424_000_000,
            rx_mer=32,
            power=0,
            lock_status=True,
            corrected_errors=0,
            uncorrected_errors=0,
            channel_width=width_hz,
            fft_type="8K",
            number_of_active_subcarriers=3_700,
            modulation="qam_1024",
        )
    ]
    return client


@pytest.mark.asyncio
@pytest.mark.parametrize("width_hz", (22_000_000, 190_000_000, 192_000_000))
async def test_downstream_check_accepts_locked_ofdm(
    width_hz: float, caplog: pytest.LogCaptureFixture
):
    await check_modem_downstreams(downstream_client(width_hz), caplog)


@pytest.mark.asyncio
@pytest.mark.parametrize("width_hz", (190, 21_999_999, 192_000_001, float("nan")))
async def test_downstream_check_rejects_invalid_width(
    width_hz: float, caplog: pytest.LogCaptureFixture
):
    with pytest.raises(AssertionError, match="OFDM downstream width"):
        await check_modem_downstreams(downstream_client(width_hz), caplog)
