import asyncio
from contextlib import asynccontextmanager
from traceback import format_exception
from unittest import TestCase

import aiohttp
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


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [204, 403], ids=["success", "failure"])
async def test_session_diagnostics(status):
    user_id = 314159
    session_value = "session-fixture-value"
    response_detail = "response-fixture-value"
    received = []
    exception_output = ""

    async def login(_request):
        return web.json_response(
            {"created": {"token": session_value, "userLevel": "user", "userId": user_id}}
        )

    async def delete(request):
        received.append((request.path, request.headers.get("Authorization")))
        return web.Response(status=status, reason=response_detail)

    app = web.Application()
    app.router.add_post("/rest/v1/user/login", login)
    app.router.add_delete("/rest/v1/user/{user}/token/{token}", delete)
    async with TestServer(app) as server:
        url = str(server.make_url("/"))
        with TestCase().assertLogs("sagemcom_f3896_client.client", "DEBUG") as logs:
            async with SagemcomModemClient(url, "test") as client:
                if status == 204:
                    await client.delete_token(user_id, session_value)
                else:
                    with pytest.raises(aiohttp.ClientResponseError) as failure:
                        await client.delete_token(user_id, session_value)
                    assert failure.value.status == status
                    exception_output = repr(failure.value) + "".join(
                        format_exception(failure.value)
                    )

    assert (
        received
        == [(f"/rest/v1/user/{user_id}/token/{session_value}", f"Bearer {session_value}")] * 2
    )
    output = "\n".join(logs.output) + exception_output
    assert not any(
        value in output for value in (url.rstrip("/"), session_value, response_detail, str(user_id))
    ), "Session diagnostics must omit request values"
    assert "delete session token" in output.lower()
    assert f"HTTP {status}" in output


@pytest.mark.asyncio
async def test_login_diagnostics():
    async def invalid_reply(_request):
        return web.Response(text="response-fixture-value")

    app = web.Application()
    app.router.add_post("/rest/v1/user/login", invalid_reply)
    async with TestServer(app) as server:
        url = str(server.make_url("/"))
        with TestCase().assertLogs("sagemcom_f3896_client.client", "DEBUG") as logs:
            async with SagemcomModemClient(url, "test") as client:
                with pytest.raises(LoginFailedException) as failure:
                    await client.system_info()

    output = "\n".join(logs.output) + "".join(format_exception(failure.value))
    assert url.rstrip("/") not in output, "Login diagnostics must omit request values"
    assert "response-fixture-value" not in output
    assert "login" in str(failure.value).lower()
    assert "ContentTypeError" in str(failure.value)


def test_build_client_requires_modem_password(monkeypatch):
    monkeypatch.delenv("MODEM_PASSWORD", raising=False)
    with pytest.raises(ValueError, match="MODEM_PASSWORD environment variable is not set"):
        build_client()


@pytest.mark.asyncio
async def test_empty_password_skips_login_and_raises():
    received: list[str] = []

    async def record_and_reject(request: web.Request) -> web.Response:
        received.append(request.path)
        return web.Response(status=401)

    async def state(request: web.Request) -> web.Response:
        received.append(request.path)
        return web.json_response(
            {
                "cablemodem": {
                    "bootFilename": "boot.bin",
                    "docsisVersion": "3.1",
                    "macAddress": "00:00:00:00:00:01",
                    "serialNumber": "SERIAL0001",
                    "upTime": 60,
                    "accessAllowed": True,
                    "status": "operational",
                    "maxCPEs": 4,
                    "baselinePrivacyEnabled": True,
                }
            }
        )

    app = web.Application()
    app.router.add_post("/rest/v1/user/login", record_and_reject)
    app.router.add_get("/rest/v1/system/info", record_and_reject)
    app.router.add_get("/rest/v1/cablemodem/state_", state)
    async with (
        TestServer(app) as server,
        SagemcomModemClient(str(server.make_url("/")), "") as client,
    ):
        with pytest.raises(LoginFailedException):
            await client.system_info()
        result = await client.system_state()
        assert result.status == "operational"

    assert received == ["/rest/v1/cablemodem/state_"]
