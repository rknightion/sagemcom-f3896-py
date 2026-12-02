import pytest
import pytest_asyncio
from aiohttp import web
from aiohttp.test_utils import TestServer

from sagemcom_f3896_client.client import SagemcomModemSessionClient


@pytest_asyncio.fixture(autouse=True)
async def loopback_modem(monkeypatch: pytest.MonkeyPatch):
    async def echo(request: web.Request) -> web.Response:
        return web.json_response(await request.json())

    app = web.Application()
    app.router.add_post("/rest/v1/echo", echo)
    async with TestServer(app) as server:
        monkeypatch.setenv("MODEM_URL", str(server.make_url("/")))
        monkeypatch.setenv("MODEM_PASSWORD", "fixture-only")
        yield


@pytest.mark.asyncio
async def test_client_fixture_uses_running_event_loop(client: SagemcomModemSessionClient):
    assert await client.echo({"value": 1}) == {"value": 1}
