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
async def test_downstream_check_accepts_wide_locked_ofdm(caplog: pytest.LogCaptureFixture):
    await check_modem_downstreams(downstream_client(190_000_000), caplog)
