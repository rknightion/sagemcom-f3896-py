from typing import cast
from unittest.mock import Mock

import pytest
from aiohttp.test_utils import TestClient, TestServer
from prometheus_client import REGISTRY, CollectorRegistry, Gauge

from sagemcom_f3896_client.client import SagemcomModemSessionClient
from sagemcom_f3896_client.exporter import Exporter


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
