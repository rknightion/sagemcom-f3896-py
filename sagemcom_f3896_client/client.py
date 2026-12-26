import asyncio
import logging
import ssl
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import Literal

import aiohttp

from sagemcom_f3896_client.exception import LoginFailedException, UnexpectedStatusException

from .models import (
    EventLogItem,
    ModemATDMAUpstreamChannelResult,
    ModemModeResult,
    ModemOFDMAUpstreamChannelResult,
    ModemOFDMDownstreamChannelResult,
    ModemQAMDownstreamChannelResult,
    ModemServiceFlowResult,
    ModemStateResult,
    RegistrationResult,
    SoftwareUpdateResult,
    SystemInfoResult,
    SystemProvisioningResponse,
    UserAuthorisationResult,
    UserTokenResult,
)

LOG = logging.getLogger(__name__)

UNAUTHORIZED_ENDPOINTS = {
    "rest/v1/user/login",
    "rest/v1/cablemodem/downstream/primary_",
    "rest/v1/cablemodem/state_",
    "rest/v1/cablemodem/downstream",
    "rest/v1/cablemodem/upstream",
    "rest/v1/cablemodem/eventlog",
    "rest/v1/cablemodem/serviceflows",
    "rest/v1/cablemodem/registration",
    "rest/v1/system/gateway/provisioning",
    "rest/v1/system/softwareupdate",
    "rest/v1/system/modemmode",
    "rest/v1/echo",
}

for endpoint in UNAUTHORIZED_ENDPOINTS:
    if endpoint.startswith("/"):
        raise ValueError("URLs should be relative")


def requires_auth(path: str) -> bool:
    return path not in UNAUTHORIZED_ENDPOINTS


class _TokenDeletionResponseError(aiohttp.ClientResponseError):
    """Render a session operation failure without request or response values."""

    def __str__(self) -> str:
        if self.status:
            return f"Delete session token failed with HTTP {self.status}"
        return "Delete session token failed before a final HTTP response"

    def __repr__(self) -> str:
        return f"{type(self).__name__}(status={self.status})"


class SagemcomModemSessionClient:
    __session: aiohttp.ClientSession
    base_url: str
    password: str
    authorization: UserAuthorisationResult | None = None

    __login_semaphore = asyncio.Semaphore(1)

    def __init__(self, session: aiohttp.ClientSession, base_url: str, password: str) -> None:
        """
        Initialize the session client.
        """
        self.__session = session
        self.base_url = base_url
        self.password = password

    def __headers(self) -> dict[str, str]:
        return {
            "Accept": "*/*",
            "Referer": self.base_url,
            "Origin": self.base_url,
        }

    async def _login(self) -> UserAuthorisationResult:
        if not self.password:
            raise LoginFailedException("Modem password is not configured")

        LOG.debug("Attempting modem login")

        payload = {"password": self.password}
        try:
            # We use the base_url we know works and strip any trailing slashes
            target_url = f"{self.base_url.rstrip('/')}/rest/v1/user/login"
            async with self.__session.post(target_url, json=payload) as res:
                LOG.debug("Modem login response status: %s", res.status)
                if res.status not in (200, 201, 204):
                    raise LoginFailedException(f"Login failed with HTTP status {res.status}")
                body = await res.json()
                authorization = UserAuthorisationResult.build(body)
                self.authorization = authorization
                LOG.debug("Login successful, token acquired.")
                return authorization
        except LoginFailedException:
            raise
        except TimeoutError:
            LOG.error("Modem login timed out")
            raise LoginFailedException("Modem login timed out") from TimeoutError()
        except Exception as error:  # noqa: BLE001 - keep the login failure contract
            outcome = type(error).__name__
            LOG.error("Modem login failed (%s)", outcome)
            raise LoginFailedException(f"Modem login failed ({outcome})") from None

    async def user_tokens(self, user_id, password) -> UserTokenResult:
        async with self.__request(
            "POST",
            f"/rest/v1/user/{user_id}/tokens",
            {"password": password},
            disable_auth=True,
            operation="Create session token",
        ) as res:
            if res.status != 201:
                raise UnexpectedStatusException(201, res.status)
            result = UserTokenResult.build(await res.json())
            if self.authorization and self.authorization.user_id == user_id:
                self.authorization.token = result.token
            return result

    async def delete_token(self, user_id, token) -> None:
        try:
            async with self.__request(
                "DELETE", f"/rest/v1/user/{user_id}/token/{token}", operation="Delete session token"
            ) as res:
                if res.status != 204:
                    raise UnexpectedStatusException(204, res.status)
        except aiohttp.ClientResponseError as error:
            raise _TokenDeletionResponseError(
                error.request_info, error.history, status=error.status, headers=error.headers
            ) from None
        except TimeoutError:
            raise TimeoutError("Delete session token timed out") from None
        except aiohttp.ClientConnectionError as error:
            raise aiohttp.ClientConnectionError(
                f"Delete session token failed ({type(error).__name__})"
            ) from None
        except aiohttp.ClientError as error:
            raise aiohttp.ClientError(
                f"Delete session token failed ({type(error).__name__})"
            ) from None

    async def _logout(self) -> None:
        async with self.__login_semaphore:
            if self.authorization:
                try:
                    LOG.debug("Logging out of modem session")
                    await self.delete_token(self.authorization.user_id, self.authorization.token)
                except (UnexpectedStatusException, _TokenDeletionResponseError) as error:
                    LOG.info("Logout failed: %s; local session cleared", error)
                except Exception as error:  # noqa: BLE001 - logout must remain best-effort
                    LOG.info("Logout failed (%s); local session cleared", type(error).__name__)
                finally:
                    self.authorization = None

    @asynccontextmanager
    async def __request(
        self,
        method: Literal["GET", "POST", "DELETE"],
        path: str,
        json: object | None = None,
        raise_for_status: bool = True,
        disable_auth: bool = False,
        operation: str | None = None,
    ) -> AsyncGenerator[aiohttp.ClientResponse]:
        path = path.removeprefix("/")
        url = f"{self.base_url.rstrip('/')}/{path}"
        operation = operation or path

        headers = self.__headers()
        if not disable_auth and requires_auth(path):
            authorization = self.authorization
            if authorization is None:
                if not self.password:
                    raise LoginFailedException("Modem password is not configured")
                async with self.__login_semaphore:
                    authorization = self.authorization
                    if authorization is None:
                        LOG.debug("Authenticating for %s", operation)
                        authorization = await self._login()
            headers["Authorization"] = f"Bearer {authorization.token}"

        if json:
            headers["Content-Type"] = "application/json"

        t0 = time.time()
        async with self.__session.request(
            method, url, headers=headers, json=json, raise_for_status=raise_for_status
        ) as resp:
            LOG.debug(
                "%s %s: HTTP %s (%.3fs)",
                method,
                operation,
                resp.status,
                time.time() - t0,
            )
            yield resp

    async def echo(self, body: object) -> object:
        async with self.__request("POST", "/rest/v1/echo", json=body) as resp:
            return await resp.json()

    async def modem_event_log(self) -> list[EventLogItem]:
        async with self.__request("GET", "/rest/v1/cablemodem/eventlog") as resp:
            res = await resp.json()
            return sorted((EventLogItem.build(e) for e in res["eventlog"]), reverse=True)

    async def modem_service_flows(self) -> list[ModemServiceFlowResult]:
        async with self.__request("GET", "/rest/v1/cablemodem/serviceflows") as resp:
            res = await resp.json()
            return [ModemServiceFlowResult.build(e) for e in res["serviceFlows"]]

    async def system_info(self) -> SystemInfoResult:
        async with self.__request("GET", "/rest/v1/system/info") as resp:
            return SystemInfoResult.build(await resp.json())

    async def modem_primary_downstream(self) -> ModemQAMDownstreamChannelResult:
        async with self.__request("GET", "/rest/v1/cablemodem/downstream/primary_") as resp:
            data = await resp.json()
            return ModemQAMDownstreamChannelResult.build(data["channel"])

    async def system_state(self) -> ModemStateResult:
        async with self.__request("GET", "/rest/v1/cablemodem/state_") as resp:
            return ModemStateResult.build(await resp.json())

    async def system_reboot(self) -> bool:
        async with self.__request(
            "POST", "/rest/v1/system/reboot", json={"reboot": {"enable": True}}
        ) as resp:
            body = await resp.json()
            if "accepted" in body:
                self.authorization = None
                return True
            return False

    async def modem_downstreams(
        self,
    ) -> list[ModemQAMDownstreamChannelResult | ModemOFDMDownstreamChannelResult]:
        async with self.__request("GET", "/rest/v1/cablemodem/downstream") as resp:
            return [
                (
                    ModemQAMDownstreamChannelResult.build(e)
                    if e["channelType"] == "sc_qam"
                    else ModemOFDMDownstreamChannelResult.build(e)
                )
                for e in (await resp.json())["downstream"]["channels"]
            ]

    async def modem_upstreams(
        self,
    ) -> list[ModemATDMAUpstreamChannelResult | ModemOFDMAUpstreamChannelResult]:
        async with self.__request("GET", "/rest/v1/cablemodem/upstream") as resp:
            return [
                (
                    ModemATDMAUpstreamChannelResult.build(e)
                    if e["channelType"] == "atdma"
                    else ModemOFDMAUpstreamChannelResult.build(e)
                )
                for e in (await resp.json())["upstream"]["channels"]
            ]

    async def system_provisioning(self) -> SystemProvisioningResponse:
        async with self.__request("GET", "/rest/v1/system/gateway/provisioning") as resp:
            return SystemProvisioningResponse.build(await resp.json())

    async def modem_registration(self) -> RegistrationResult:
        async with self.__request("GET", "/rest/v1/cablemodem/registration") as resp:
            return RegistrationResult.build(await resp.json())

    async def modem_software_update(self) -> SoftwareUpdateResult:
        async with self.__request("GET", "/rest/v1/system/softwareupdate") as resp:
            return SoftwareUpdateResult.build(await resp.json())

    async def modem_mode(self) -> ModemModeResult:
        async with self.__request("GET", "/rest/v1/system/modemmode") as resp:
            return ModemModeResult.build(await resp.json())


class SagemcomModemClient:
    base_url: str
    password: str
    timeout: float
    session: ContextVar[aiohttp.ClientSession] = ContextVar("session")
    client: ContextVar[SagemcomModemSessionClient] = ContextVar("client")

    def __init__(self, base_url: str, password: str, timeout: float = 15) -> None:
        self.base_url = base_url
        self.password = password
        self.timeout = timeout

    async def __aenter__(self) -> SagemcomModemSessionClient:
        # Create SSL context to bypass self-signed certificate verification
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE

        timeout_cfg = aiohttp.ClientTimeout(total=self.timeout)
        conn = aiohttp.TCPConnector(limit_per_host=30, force_close=True, ssl=ssl_ctx)

        new_session = aiohttp.ClientSession(timeout=timeout_cfg, connector=conn)
        self.session.set(new_session)

        new_client = SagemcomModemSessionClient(new_session, self.base_url, self.password)
        self.client.set(new_client)
        return new_client

    async def __aexit__(self, *args) -> None:
        try:
            client_inst = self.client.get()
            await client_inst._logout()
        except Exception as error:  # noqa: BLE001 - do not mask errors from the caller
            LOG.debug("Logout failed (%s)", type(error).__name__)
        finally:
            session_inst = self.session.get()
            await session_inst.close()
