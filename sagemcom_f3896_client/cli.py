import asyncio
import datetime
import json
import re
import time
from dataclasses import dataclass
from typing import cast

import aiohttp
import click

from sagemcom_f3896_client.models import EventLogItem
from sagemcom_f3896_client.util import build_client

RE_MAC_ADDRESS: re.Pattern = re.compile(
    r"(?P<prefix>([0-9A-Fa-f]{2}[:-]){3})([0-9A-Fa-f]{2}[:-]){2}([0-9A-Fa-f]{2})",
    re.IGNORECASE,
)


@dataclass
class _CliConfig:
    base_url: str | None = None
    password: str | None = None


def _get_config(ctx: click.Context) -> _CliConfig:
    if isinstance(ctx.obj, _CliConfig):
        return ctx.obj
    return _CliConfig()


async def print_downstreams(
    base_url: str | None = None,
    password: str | None = None,
) -> None:
    """Print the downstream channels of the modem."""
    async with build_client(base_url=base_url, password=password, require_password=False) as client:
        primary = await client.modem_primary_downstream()

        for ch in await client.modem_downstreams():
            lock_status = "locked" if ch.lock_status else "unlocked"
            match ch.channel_type:
                case "sc_qam":
                    click.echo(
                        click.style(
                            f"{ch.channel_type:<6} {ch.channel_id:>3} {ch.frequency:>8} {ch.power:>4} {ch.snr:>9} {ch.modulation:>8} {ch.rx_mer / 1.0:>4} {lock_status:>8} {ch.corrected_errors:>10} {ch.uncorrected_errors:>3}",
                            bold=ch.channel_id == primary.channel_id,
                        )
                    )
                case "ofdm":
                    click.echo(
                        click.style(f"{ch.channel_type:<6}", fg="green")
                        + f" {ch.channel_id:>3} {ch.frequency:>8} {ch.power:>4} {ch.channel_width:>9} {ch.modulation:>8} {ch.rx_mer:>4} {lock_status:>8} {ch.fft_type:>3} {ch.number_of_active_subcarriers:>4} {ch.corrected_errors:>10} {ch.uncorrected_errors:>3}"
                    )


async def print_upstreams(
    base_url: str | None = None,
    password: str | None = None,
) -> None:
    async with build_client(base_url=base_url, password=password, require_password=False) as client:
        for ch in await client.modem_upstreams():
            lock_status = "locked" if ch.lock_status else "unlocked"
            match ch.channel_type:
                case "atdma":
                    click.echo(
                        f"{ch.channel_type:<6} {ch.channel_id:>2} {ch.frequency:>8} {round(ch.power, 1):>4} {ch.symbol_rate:>5} {ch.modulation:>6} {lock_status:>8} {ch.t1_timeouts:>2} {ch.t2_timeouts:>2} {ch.t3_timeouts:>2} {ch.t4_timeouts:>2}"
                    )
                case "ofdma":
                    click.echo(
                        click.style(f"{ch.channel_type:<6}", fg="green")
                        + f" {ch.channel_id:>2} {ch.frequency:>8} {round(ch.power, 1):>4} {ch.channel_width:>5} {ch.modulation:>6} {lock_status:>8} {ch.number_of_active_subcarriers:>4} {ch.fft_type:>4} {ch.t3_timeouts:>2} {ch.t4_timeouts:>2}"
                    )


async def print_log(
    dump_json: bool = False,
    dump_bbcode: bool = False,
    limit: int = 10,
    remove_mac: bool = False,
    base_url: str | None = None,
    password: str | None = None,
) -> None:
    """(pretty) print the modem log."""
    if dump_json and dump_bbcode:
        raise click.UsageError("Cannot combine --dump-json and --dump-bbcode.")

    async with build_client(base_url=base_url, password=password, require_password=False) as client:
        entries = await client.modem_event_log()

        def clean_message(entry: EventLogItem) -> str:
            return (
                RE_MAC_ADDRESS.sub(r"\g<prefix>xx:xx:xx", entry.message)
                if remove_mac
                else entry.message
            )

        if limit > 0:
            entries = entries[:limit]

        if dump_bbcode:
            click.echo("[table border=1 width=800 cellpadding=2 bordercolor=#000000]")
            click.echo(
                "  [tr][td][b]Time[/b][/td][td][b]Priority[/b][/td][td][b]Message[/b][/td][/tr]"
            )
            for entry in entries:
                priority_cell = (
                    f"[b]{entry.priority}[/b]" if entry.priority == "critical" else entry.priority
                )
                click.echo(
                    f"  [tr][td]{entry.time.ctime()}[/td][td]{priority_cell}[/td][td]{clean_message(entry)}[/td][/tr]"
                )
            click.echo("[/table]")
        elif dump_json:
            click.echo(
                json.dumps(
                    [
                        {
                            "time": entry.time.isoformat(),
                            "priority": entry.priority,
                            "message": clean_message(entry),
                        }
                        for entry in entries
                    ]
                )
            )
        else:
            for entry in entries:
                match entry.priority:
                    case "critical":
                        priority = click.style(f"{entry.priority:<9}", fg="red", bold=True)
                    case "error":
                        priority = click.style(f"{entry.priority:<9}", fg="red")
                    case "notice":
                        priority = click.style(f"{entry.priority:<9}", fg="green")
                    case _:
                        priority = entry.priority

                click.echo(f"{entry.time.ctime()} {priority} {clean_message(entry)}")


async def print_status(
    base_url: str | None = None,
    password: str | None = None,
) -> None:
    async with build_client(base_url=base_url, password=password, require_password=False) as client:
        system_state = await client.system_state()
        system_info = await client.system_info() if client.password else None
        model_name = system_info.model_name if system_info else "unavailable"
        hardware_version = system_info.hardware_version if system_info else "unavailable"
        software_version = system_info.software_version if system_info else "unavailable"
        click.echo("| ---------------- | ---------------------------- |")
        click.echo(f"| Model            | {model_name:>28} |")
        click.echo(f"| MAC address      | {system_state.mac_address:>28} |")
        click.echo(f"| Serial number    | {system_state.serial_number:>28} |")
        click.echo(f"| Hardware version | {hardware_version:>28} |")
        click.echo(f"| Software version | {software_version:>28} |")
        uptime = datetime.timedelta(seconds=system_state.up_time)
        click.echo(f"| Uptime           | {uptime!s:>28} |")
        click.echo(f"| Boot file        | {system_state.boot_file_name:>28} |")
        click.echo(f"| DOCSIS version   | {system_state.docsis_version:>28} |")
        click.echo(f"| Status           | {system_state.status:>28} |")
        click.echo(f"| Max CPEs         | {system_state.max_cpes:>28} |")
        click.echo(f"| Access allowed   | {system_state.access_allowed:>28} |")
        click.echo("| ---------------- | ---------------------------- |")


async def print_service_flows(
    base_url: str | None = None,
    password: str | None = None,
) -> None:
    async with build_client(base_url=base_url, password=password, require_password=False) as client:
        service_flows = await client.modem_service_flows()
        click.echo(
            "| ------ | ---------- | ---------------- | ------ | ---- | ------- | ------------- |"
        )
        click.echo(
            f"| {'ID':>6} | {'direction':>10} | {'max rate':>16} | {'burst':>6} | {'res':>4} | {'concat':>7} | {'schedule type':>13} |"
        )
        click.echo(
            "| ------ | ---------- | ---------------- | ------ | ---- | ------- | ------------- |"
        )
        # id=216806, direction='downstream', max_traffic_rate=1070000000, max_traffic_burst=96000, min_reserved_rate=0, max_concatenated_burst=0, schedule_type='undefined')
        for sf in service_flows:
            click.echo(
                f"| {sf.id:>6} | {sf.direction:>10} | {sf.max_traffic_rate:>16} | {sf.max_traffic_burst:>6} | {sf.min_reserved_rate:>4} | {sf.max_concatenated_burst:>7} | {sf.schedule_type:>13} |"
            )
        click.echo(
            "| ------ | ---------- | ---------------- | ------ | ---- | ------- | ------------- |"
        )


async def do_reboot(
    base_url: str | None = None,
    password: str | None = None,
) -> None:
    t0 = time.time()
    async with build_client(
        base_url=base_url,
        password=password,
        require_password=True,
        timeout=30,
    ) as client:
        click.echo("Rebooting modem...")
        await client.system_reboot()
    click.echo(f"Modem rebooted in {time.time() - t0:.2f}s")
    async with build_client(
        base_url=base_url,
        password=password,
        require_password=True,
        timeout=1,
    ) as client:
        had_failure = False

        width = 0
        while True:
            width += 1
            try:
                # The echo endpoint sends the same JSON object back (or null).
                res = cast(dict[str, object] | None, await client.echo({"ping": True}))
                click.echo(".", nl=width % 80 == 0)
                if (res is not None and res["ping"]) and had_failure:
                    break
            except (
                TimeoutError,
                aiohttp.ClientConnectorError,
            ):
                click.echo("x", nl=False)
                had_failure = True

            await asyncio.sleep(1)
        # ensure there is a newline.
        click.echo()
        click.echo(f"Modem is back online after {time.time() - t0:.2f}s")


@click.group()
@click.option("-v", "--verbose", count=True)
@click.option(
    "-u",
    "--base-url",
    envvar="MODEM_URL",
    default=None,
    help="URL to modem - default from MODEM_URL",
)
@click.option(
    "--password",
    envvar="MODEM_PASSWORD",
    default=None,
    help="Password - default from MODEM_PASSWORD",
)
@click.pass_context
def cli(
    ctx: click.Context,
    verbose: int,
    base_url: str | None,
    password: str | None,
) -> None:
    if verbose > 0:
        import logging

        logging.basicConfig(level=logging.DEBUG)
    ctx.obj = _CliConfig(base_url=base_url, password=password)


@click.option("--dump-json/--no-dump-json", default=False)
@click.option("--dump-bbcode/--no-dump-bbcode", default=False)
@click.option("--limit", default=999)
@click.option("--remove-mac/--print-mac", default=True)
@cli.command()
@click.pass_context
def logs(
    ctx: click.Context,
    dump_json: bool = False,
    dump_bbcode: bool = False,
    limit: int = 10,
    remove_mac: bool = False,
) -> None:
    if dump_json and dump_bbcode:
        raise click.UsageError("Cannot combine --dump-json and --dump-bbcode.")

    cfg = _get_config(ctx)
    asyncio.run(
        print_log(
            dump_json=dump_json,
            dump_bbcode=dump_bbcode,
            limit=limit,
            remove_mac=remove_mac,
            base_url=cfg.base_url,
            password=cfg.password,
        )
    )


@cli.command()
@click.pass_context
def downstreams(ctx: click.Context) -> None:
    cfg = _get_config(ctx)
    asyncio.run(print_downstreams(base_url=cfg.base_url, password=cfg.password))


@cli.command()
@click.pass_context
def upstreams(ctx: click.Context) -> None:
    cfg = _get_config(ctx)
    asyncio.run(print_upstreams(base_url=cfg.base_url, password=cfg.password))


@cli.command()
@click.pass_context
def status(ctx: click.Context) -> None:
    cfg = _get_config(ctx)
    asyncio.run(print_status(base_url=cfg.base_url, password=cfg.password))


@cli.command()
@click.pass_context
def service_flows(ctx: click.Context) -> None:
    cfg = _get_config(ctx)
    asyncio.run(print_service_flows(base_url=cfg.base_url, password=cfg.password))


@cli.command()
@click.pass_context
def reboot(ctx: click.Context) -> None:
    cfg = _get_config(ctx)
    try:
        asyncio.run(do_reboot(base_url=cfg.base_url, password=cfg.password))
    except ValueError as error:
        raise click.ClickException(
            "Password is required for reboot. Pass --password or set MODEM_PASSWORD."
        ) from error


if __name__ == "__main__":
    cli()
