import asyncio
from contextlib import asynccontextmanager

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from sagemcom_f3896_client.client import SagemcomModemClient
from sagemcom_f3896_client.exception import LoginFailedException
from sagemcom_f3896_client.util import build_client

LOGIN_RESULT = {"created": {"token": "fixture", "userLevel": "user", "userId": 1}}


@asynccontextmanager
async def silent_modem():
    received = []

    async def stall(request: web.Request) -> web.Response:
        received.append(request.path)
        return await asyncio.Future()

    app = web.Application()
    app.router.add_get("/rest/v1/cablemodem/downstream", stall)
    app.router.add_post("/rest/v1/user/login", stall)
    async with TestServer(app) as server:
        yield str(server.make_url("/")), received


@pytest.mark.asyncio
async def test_client_timeout():
    # The watchdog sits outside the exception check so it cannot satisfy it.
    async with (
        silent_modem() as (url, received),
        asyncio.timeout(5),
        SagemcomModemClient(url, "test", timeout=0.5) as client,
    ):
        with pytest.raises(TimeoutError):
            await client.modem_downstreams()
    assert received == ["/rest/v1/cablemodem/downstream"]


@pytest.mark.asyncio
async def test_client_timeout_during_login():
    async with (
        silent_modem() as (url, received),
        asyncio.timeout(5),
        SagemcomModemClient(url, "test", timeout=0.5) as client,
    ):
        with pytest.raises(
            LoginFailedException, check=lambda error: isinstance(error.__cause__, TimeoutError)
        ):
            await client.system_info()
    assert received == ["/rest/v1/user/login"]


@pytest.mark.asyncio
async def test_login_rejects_unsuccessful_status_even_with_valid_body():
    async def reject_login(_request):
        return web.json_response(LOGIN_RESULT, status=401)

    async def system_info(_request):
        return web.json_response(
            {"info": {"modelName": "test", "softwareVersion": "1", "hardwareVersion": "1"}}
        )

    app = web.Application()
    app.router.add_post("/rest/v1/user/login", reject_login)
    app.router.add_get("/rest/v1/system/info", system_info)
    async with (
        TestServer(app) as server,
        SagemcomModemClient(str(server.make_url("/")), "test") as client,
    ):
        with pytest.raises(LoginFailedException, match="Login failed with HTTP status 401"):
            await client.system_info()


@pytest.mark.asyncio
@pytest.mark.parametrize("expected_status", [201, 204], ids=["create", "delete"])
async def test_unexpected_token_status(expected_status):
    async def allow_login(_request):
        return web.json_response(LOGIN_RESULT)

    async def wrong_status(_request):
        return web.json_response(LOGIN_RESULT, status=200)

    async def logout(_request):
        return web.Response(status=204)

    app = web.Application()
    app.router.add_post("/rest/v1/user/login", allow_login)
    app.router.add_post("/rest/v1/user/1/tokens", wrong_status)
    app.router.add_delete("/rest/v1/user/1/token/old", wrong_status)
    app.router.add_delete("/rest/v1/user/1/token/fixture", logout)
    async with (
        TestServer(app) as server,
        SagemcomModemClient(str(server.make_url("/")), "test") as client,
    ):
        with pytest.raises(
            Exception,
            match=f"Expected HTTP status {expected_status}, got 200",
            check=lambda exc: type(exc).__name__ == "UnexpectedStatusException",
        ):
            if expected_status == 201:
                await client.user_tokens(1, "test")
            else:
                await client.delete_token(1, "old")


def test_build_client_requires_modem_password(monkeypatch):
    monkeypatch.delenv("MODEM_PASSWORD", raising=False)
    with pytest.raises(ValueError, match="MODEM_PASSWORD environment variable is not set"):
        build_client()
