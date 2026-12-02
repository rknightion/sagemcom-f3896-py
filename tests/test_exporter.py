from typing import cast
from unittest.mock import Mock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from prometheus_client import REGISTRY, CollectorRegistry, Gauge

from sagemcom_f3896_client.client import SagemcomModemSessionClient
from sagemcom_f3896_client.exporter import Exporter


@pytest.mark.asyncio
async def test_metrics_keep_previous_values_when_modem_request_times_out():
    modem = Mock(spec=SagemcomModemSessionClient)
    modem.system_state.side_effect = TimeoutError
    modem.modem_downstreams.return_value = []
    modem.modem_upstreams.return_value = []
    modem.modem_event_log.return_value = []
    exporter = Exporter(cast(SagemcomModemSessionClient, modem), port=0)
    exporter.registry = CollectorRegistry()
    Gauge("modem_uptime", "Uptime", registry=exporter.registry).set(42)
    failed_before = REGISTRY.get_sample_value("modem_update_total", {"status": "failed"}) or 0.0

    async with TestClient(TestServer(exporter.app)) as client:
        response = await client.get("/metrics")
        assert response.status == 200
        metrics = await response.text()
        assert "modem_uptime 42.0" in metrics.splitlines()
        assert f'modem_update_total{{status="failed"}} {failed_before + 1}' in metrics.splitlines()
