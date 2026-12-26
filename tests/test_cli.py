import asyncio
import json
from dataclasses import dataclass, field

import pytest
import pytest_asyncio
from aiohttp import web
from aiohttp.test_utils import TestServer
from click.testing import CliRunner

from sagemcom_f3896_client.cli import cli


@dataclass
class FakeModemState:
    expected_password: str = "secret-pass"
    calls: list[str] = field(default_factory=list)
    login_passwords: list[str] = field(default_factory=list)
    echo_calls: int = 0


@pytest_asyncio.fixture
async def fake_modem(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("MODEM_URL", raising=False)
    monkeypatch.delenv("MODEM_PASSWORD", raising=False)
    state = FakeModemState()

    async def handle_login(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        body = await request.json()
        password = body.get("password", "")
        state.login_passwords.append(password)
        if password != state.expected_password:
            return web.Response(status=401)
        return web.json_response(
            {"created": {"token": "tok-123", "userLevel": "admin", "userId": 3}},
            status=201,
        )

    async def handle_logout(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        return web.Response(status=204)

    async def handle_system_info(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        if request.headers.get("Authorization") != "Bearer tok-123":
            return web.Response(status=401)
        return web.json_response(
            {
                "info": {
                    "modelName": "F3896-TEST",
                    "softwareVersion": "1.2.3-test",
                    "hardwareVersion": "1.0",
                }
            }
        )

    async def handle_system_state(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        return web.json_response(
            {
                "cablemodem": {
                    "bootFilename": "boot.bin",
                    "docsisVersion": "3.1",
                    "macAddress": "00:11:22:33:44:55",
                    "serialNumber": "SN000001",
                    "upTime": 3661,
                    "accessAllowed": True,
                    "status": "operational",
                    "maxCPEs": 2,
                    "baselinePrivacyEnabled": True,
                }
            }
        )

    async def handle_primary_downstream(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        return web.json_response(
            {
                "channel": {
                    "channelType": "sc_qam",
                    "channelId": 1,
                    "frequency": 300000000,
                    "power": 5.0,
                    "modulation": "qam_256",
                    "snr": 40,
                    "rxMer": 40,
                    "correctedErrors": 10,
                    "uncorrectedErrors": 0,
                    "lockStatus": "locked",
                }
            }
        )

    async def handle_downstreams(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        return web.json_response(
            {
                "downstream": {
                    "channels": [
                        {
                            "channelType": "sc_qam",
                            "channelId": 1,
                            "frequency": 300000000,
                            "power": 5.0,
                            "modulation": "qam_256",
                            "snr": 40,
                            "rxMer": 40,
                            "correctedErrors": 10,
                            "uncorrectedErrors": 0,
                            "lockStatus": "locked",
                        },
                        {
                            "channelType": "ofdm",
                            "channelId": 33,
                            "channelWidth": 190000000,
                            "fftType": "4K",
                            "numberOfActiveSubCarriers": 3800,
                            "modulation": "qam_4096",
                            "firstActiveSubcarrier": 400,
                            "lockStatus": True,
                            "rxMer": 380,
                            "power": 45,
                            "correctedErrors": 100,
                            "uncorrectedErrors": 1,
                        },
                    ]
                }
            }
        )

    async def handle_upstreams(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        return web.json_response(
            {
                "upstream": {
                    "channels": [
                        {
                            "channelType": "atdma",
                            "channelId": 1,
                            "lockStatus": True,
                            "power": 45.0,
                            "modulation": "qam_64",
                            "frequency": 30000000,
                            "symbolRate": 5120,
                            "t1Timeout": 0,
                            "t2Timeout": 0,
                            "t3Timeout": 1,
                            "t4Timeout": 0,
                        },
                        {
                            "channelType": "ofdma",
                            "channelId": 9,
                            "firstActiveSubcarrier": 20,
                            "lockStatus": True,
                            "power": 420,
                            "modulation": "qam_256",
                            "channelWidth": 30000000,
                            "fftType": "2K",
                            "numberOfActiveSubCarriers": 1200,
                            "t3Timeout": 0,
                            "t4Timeout": 0,
                        },
                    ]
                }
            }
        )

    async def handle_eventlog(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        return web.json_response(
            {
                "eventlog": [
                    {
                        "time": "2026-01-01T12:00:00+00:00",
                        "priority": "critical",
                        "message": "SYNC Timing failure;CM-MAC=aa:bb:cc:dd:ee:ff",
                    },
                    {
                        "time": "2026-01-01T11:00:00+00:00",
                        "priority": "notice",
                        "message": "Event notice;CM-MAC=11:22:33:44:55:66",
                    },
                    {
                        "time": "2026-01-01T10:00:00+00:00",
                        "priority": "error",
                        "message": "Event error without mac",
                    },
                ]
            }
        )

    async def handle_service_flows(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        return web.json_response(
            {
                "serviceFlows": [
                    {
                        "serviceFlow": {
                            "serviceFlowId": 1001,
                            "direction": "downstream",
                            "maxTrafficRate": 1000000000,
                            "maxTrafficBurst": 96000,
                            "minReservedRate": 0,
                            "maxConcatenatedBurst": 0,
                            "scheduleType": "bestEffort",
                        }
                    }
                ]
            }
        )

    async def handle_reboot(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        if request.headers.get("Authorization") != "Bearer tok-123":
            return web.Response(status=401)
        return web.json_response({"accepted": True})

    async def handle_echo(request: web.Request) -> web.Response:
        state.calls.append(request.path)
        state.echo_calls += 1
        if state.echo_calls == 1:
            await asyncio.sleep(1.5)
        return web.json_response(await request.json())

    app = web.Application()
    app.router.add_post("/rest/v1/user/login", handle_login)
    app.router.add_delete("/rest/v1/user/3/token/tok-123", handle_logout)
    app.router.add_get("/rest/v1/system/info", handle_system_info)
    app.router.add_get("/rest/v1/cablemodem/state_", handle_system_state)
    app.router.add_get("/rest/v1/cablemodem/downstream/primary_", handle_primary_downstream)
    app.router.add_get("/rest/v1/cablemodem/downstream", handle_downstreams)
    app.router.add_get("/rest/v1/cablemodem/upstream", handle_upstreams)
    app.router.add_get("/rest/v1/cablemodem/eventlog", handle_eventlog)
    app.router.add_get("/rest/v1/cablemodem/serviceflows", handle_service_flows)
    app.router.add_post("/rest/v1/system/reboot", handle_reboot)
    app.router.add_post("/rest/v1/echo", handle_echo)

    async with TestServer(app) as server:
        yield str(server.make_url("/")).rstrip("/"), state


async def _invoke(args: list[str], env: dict[str, str] | None = None):
    runner = CliRunner()
    return await asyncio.to_thread(runner.invoke, cli, args, env=env)


@pytest.mark.asyncio
async def test_logs_dump_json_prints_only_json_with_metadata_and_redaction(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, state = fake_modem
    result = await _invoke(
        ["logs", "--dump-json"],
        env={"MODEM_URL": base_url, "MODEM_PASSWORD": "secret-pass"},
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload == [
        {
            "time": "2026-01-01T12:00:00+00:00",
            "priority": "critical",
            "message": "SYNC Timing failure;CM-MAC=aa:bb:cc:xx:xx:xx",
        },
        {
            "time": "2026-01-01T11:00:00+00:00",
            "priority": "notice",
            "message": "Event notice;CM-MAC=11:22:33:xx:xx:xx",
        },
        {
            "time": "2026-01-01T10:00:00+00:00",
            "priority": "error",
            "message": "Event error without mac",
        },
    ]
    assert "/rest/v1/user/login" not in state.calls


@pytest.mark.asyncio
async def test_logs_dump_json_print_mac_keeps_full_mac(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, _ = fake_modem
    result = await _invoke(
        ["logs", "--dump-json", "--print-mac"],
        env={"MODEM_URL": base_url, "MODEM_PASSWORD": "secret-pass"},
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload[0]["message"] == "SYNC Timing failure;CM-MAC=aa:bb:cc:dd:ee:ff"
    assert payload[1]["message"] == "Event notice;CM-MAC=11:22:33:44:55:66"


@pytest.mark.asyncio
async def test_logs_dump_bbcode_prints_only_bbcode_with_real_priorities(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, state = fake_modem
    result = await _invoke(
        ["logs", "--dump-bbcode"],
        env={"MODEM_URL": base_url, "MODEM_PASSWORD": "secret-pass"},
    )

    assert result.exit_code == 0, result.output
    lines = result.output.strip().splitlines()
    assert lines[0] == "[table border=1 width=800 cellpadding=2 bordercolor=#000000]"
    assert lines[-1] == "[/table]"
    assert len(lines) == 6
    assert "[td][b]critical[/b][/td]" in lines[2]
    assert "aa:bb:cc:xx:xx:xx" in lines[2]
    assert "dd:ee:ff" not in result.output
    assert "[td]notice[/td]" in lines[3]
    assert "[td]error[/td]" in lines[4]
    assert "\x1b[" not in result.output
    assert "/rest/v1/user/login" not in state.calls


@pytest.mark.asyncio
async def test_logs_rejects_combining_json_and_bbcode(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, _ = fake_modem
    result = await _invoke(
        ["logs", "--dump-json", "--dump-bbcode"],
        env={"MODEM_URL": base_url, "MODEM_PASSWORD": "secret-pass"},
    )

    assert result.exit_code != 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("command", "expected_snippet"),
    [
        ("downstreams", "sc_qam"),
        ("upstreams", "atdma"),
        ("service-flows", "bestEffort"),
        ("logs", "SYNC Timing failure;CM-MAC=aa:bb:cc:xx:xx:xx"),
    ],
)
async def test_readonly_commands_run_without_password(
    fake_modem: tuple[str, FakeModemState],
    command: str,
    expected_snippet: str,
):
    base_url, state = fake_modem
    result = await _invoke([command], env={"MODEM_URL": base_url})

    assert result.exit_code == 0, result.output
    assert expected_snippet in result.output
    assert "/rest/v1/user/login" not in state.calls


@pytest.mark.asyncio
async def test_status_degrades_gracefully_without_password(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, state = fake_modem
    result = await _invoke(["status"], env={"MODEM_URL": base_url})

    assert result.exit_code == 0, result.output
    assert "00:11:22:33:44:55" in result.output
    assert "SN000001" in result.output
    assert "operational" in result.output
    assert result.output.count("unavailable") == 3
    assert "/rest/v1/user/login" not in state.calls
    assert "/rest/v1/system/info" not in state.calls


@pytest.mark.asyncio
async def test_base_url_and_password_flags_override_env(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, state = fake_modem
    result = await _invoke(
        ["--base-url", base_url, "--password", "secret-pass", "status"],
        env={"MODEM_URL": "http://127.0.0.1:1", "MODEM_PASSWORD": "wrong-password"},
    )

    assert result.exit_code == 0, result.output
    assert "F3896-TEST" in result.output
    assert "1.2.3-test" in result.output
    assert "unavailable" not in result.output
    assert state.login_passwords == ["secret-pass"]


@pytest.mark.asyncio
async def test_short_base_url_flag_works_for_readonly_command(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, _ = fake_modem
    result = await _invoke(["-u", base_url, "downstreams"])

    assert result.exit_code == 0, result.output
    assert "sc_qam" in result.output
    assert "ofdm" in result.output


@pytest.mark.asyncio
async def test_reboot_requires_password_with_clear_error(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, state = fake_modem
    result = await _invoke(["reboot"], env={"MODEM_URL": base_url})

    assert result.exit_code != 0
    assert "Rebooting modem..." not in result.output
    assert "password" in result.output.lower()
    assert "/rest/v1/system/reboot" not in state.calls
    assert "/rest/v1/user/login" not in state.calls


@pytest.mark.asyncio
async def test_reboot_uses_base_url_and_password_flags(
    fake_modem: tuple[str, FakeModemState],
):
    base_url, state = fake_modem
    result = await _invoke(["--base-url", base_url, "--password", "secret-pass", "reboot"])

    assert result.exit_code == 0, result.output
    assert "Rebooting modem..." in result.output
    assert "Modem is back online" in result.output
    assert "/rest/v1/system/reboot" in state.calls
    assert "/rest/v1/echo" in state.calls
    assert state.login_passwords == ["secret-pass"]
