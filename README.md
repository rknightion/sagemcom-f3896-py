# sagemcom-f3896-py - Prometheus exporter and Python client for the Sagemcom F3896

[![CI](https://github.com/rknightion/sagemcom-f3896-py/actions/workflows/python.yaml/badge.svg)](https://github.com/rknightion/sagemcom-f3896-py/actions/workflows/python.yaml)
[![Release](https://img.shields.io/github/v/release/rknightion/sagemcom-f3896-py)](https://github.com/rknightion/sagemcom-f3896-py/releases)
[![Container image](https://img.shields.io/badge/ghcr.io-sagemcom--f3896--py-003f40)](https://github.com/rknightion/sagemcom-f3896-py/pkgs/container/sagemcom-f3896-py)
[![Python 3.15+](https://img.shields.io/badge/python-%3E%3D3.15-3776ab)](https://www.python.org/downloads/)
[![Licence: AGPL-3.0](https://img.shields.io/github/license/rknightion/sagemcom-f3896-py)](LICENSE)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/rknightion/sagemcom-f3896-py/badge)](https://scorecard.dev/viewer/?uri=github.com/rknightion/sagemcom-f3896-py)

Async Python client, Prometheus metrics exporter and CLI for the Sagemcom F3896 DOCSIS 3.1 cable modem (supplied by Ziggo as the black SmartWifi modem). Supports current HTTPS-only modem firmware, manages login sessions automatically and publishes signed multi-arch (`amd64`, `arm64`) container images.

Originally created by [@ties](https://github.com/ties/sagemcom-f3896-py). This fork adds HTTPS support for current Ziggo firmware, automated container builds and ongoing maintenance.

![Grafana dashboard showing Ziggo Sagemcom F3896 DOCSIS 3.1 uptime, upstream transmit power and downstream RxMER metrics](docs/grafana_ziggo_screenshot.png)

Grafana dashboard [20072](https://grafana.com/grafana/dashboards/20072-samemcom-docsis/) visualises the exported DOCSIS metrics directly.

## Architecture

```mermaid
flowchart LR
    M["Sagemcom F3896 modem (HTTPS REST API)"] --> C["sagemcom-f3896-py (async client)"]
    C --> E["Prometheus exporter (:8080/metrics, /)"]
    C --> CLI["CLI (f3896-cli)"]
    E --> P["Prometheus"]
    P --> G["Grafana (dashboard 20072)"]
```

The client queries unauthenticated endpoints directly and opens a short-lived authenticated session only when an endpoint requires login (see `UNAUTHORIZED_ENDPOINTS` in [client.py](sagemcom_f3896_client/client.py)). Because the modem serves HTTPS with a self-signed certificate, TLS certificate verification is disabled for modem connections.

## Compatibility

| Router model | Provider(s) | Notes |
| --- | --- | --- |
| SmartWifi modem (black, F3896-LG) | Ziggo (NL) | Primary development and testing target |

Other ISP deployments of the Sagemcom F3896 DOCSIS 3.1 platform exposing the same `/rest/v1/` API may also work.

## Quick start

### Docker Compose

Use the container to monitor the modem with Prometheus and Grafana. Run it on a host that
can reach the modem's web interface. Set `MODEM_URL` to that interface and use its login
password for metrics that require authentication.

```yaml
services:
  sagemcom_exporter:
    image: ghcr.io/rknightion/sagemcom-f3896-py:latest
    restart: unless-stopped
    ports:
      - "8080:8080"
    environment:
      MODEM_URL: https://192.168.100.1
      MODEM_PASSWORD: "<modem-password>"
    deploy:
      resources:
        limits:
          cpus: "0.1"
          memory: 128M
```

Scrape `http://<exporter-host>:8080/metrics` from Prometheus, open `http://<exporter-host>:8080/` in a browser for the modem event log view, or probe `http://<exporter-host>:8080/-/healthy` for a liveness check that does not contact the modem.

### Local checkout with uv

Use the Python package or run the CLI from a local checkout to inspect modem status and signal
levels on demand. Requires Python `>=3.15` and [uv](https://docs.astral.sh/uv/):

```sh
uv sync --locked
export MODEM_URL="https://192.168.100.1"
export MODEM_PASSWORD="<modem-password>"

# Start the Prometheus exporter on port 8080
uv run --locked python -m sagemcom_f3896_client.exporter -v

# Or run the CLI
uv run --locked f3896-cli status
```

## Configuration

`-u`, `--base-url`, `--password` and `-v`, `--verbose` apply to both the exporter and `f3896-cli`; `-p`, `--port` and `--include-login-messages` apply to the exporter only.

| Setting | Environment variable | Default | Purpose |
| --- | --- | --- | --- |
| `-u`, `--base-url` | `MODEM_URL` | `https://192.168.100.1` | Modem base URL (self-signed HTTPS accepted) |
| `--password` | `MODEM_PASSWORD` | `""` | Modem web interface password for authenticated endpoints |
| `-p`, `--port` | - | `8080` | HTTP listen port for `/metrics`, `/` and `/-/healthy` |
| `--include-login-messages` | - | `false` | Include modem login entries in the HTML event log page |
| `-v`, `--verbose` | - | `0` | Enable debug logging for requests and scrapes |

## Exported metrics

The exporter updates metrics on each Prometheus scrape (with a 10-second scrape timeout falling back to the last good registry). Full metric definitions live in [exporter.py](sagemcom_f3896_client/exporter.py).

- **System and lifecycle:** modem info, uptime, boot time, DOCSIS registration status, modem mode, software update state, reboot counter and scrape duration/outcome metrics.
- **Downstream channels (SC-QAM and OFDM):** frequency, power, RxMER, QAM SNR, lock state, corrected errors and uncorrected errors.
- **Upstream channels (ATDMA and OFDMA):** frequency, transmit power, lock state and T1 to T4 timeouts.
- **Event log and channel profiles:** active downstream and upstream profile slots, OFDM profile failures and event counts grouped by priority.
- **Service flows:** max traffic rate, max traffic burst, min reserved rate and max concatenated burst per flow.

## CLI commands

Run via `uv run --locked f3896-cli [OPTIONS] <command>` or `uv run --locked python -m sagemcom_f3896_client.cli [OPTIONS] <command>`. Read-only commands run without a password (`status` displays authenticated-only fields as `unavailable`), while `reboot` requires `--password` or `MODEM_PASSWORD`.

| Command | What it does |
| --- | --- |
| `status` | Prints modem model, hardware and software versions, uptime, DOCSIS version and operational status |
| `downstreams` | Lists SC-QAM and OFDM downstream channels with signal and error counters |
| `upstreams` | Lists ATDMA and OFDMA upstream channels with power and timeout counters |
| `service-flows` | Displays configured downstream and upstream DOCSIS service flows |
| `logs` | Prints recent event log entries (`--limit`, `--dump-json`, `--dump-bbcode`, `--remove-mac` / `--print-mac`) |
| `reboot` | Reboots the modem and polls `/rest/v1/echo` until it responds again (drops internet connectivity until the modem reconnects) |

## Additional modem endpoints

Implemented endpoints live in [client.py](sagemcom_f3896_client/client.py). Other `/rest/v1/` endpoints observed on the F3896 firmware that are not yet wrapped by the client:

- `GET /rest/v1/system/languages` - supported web UI languages
- `GET /rest/v1/system/firstinstall` and `PUT /rest/v1/system/firstinstall` - first-install completion state and initial password setup
- `GET /rest/v1/system/ui/defaults` - default UI credentials
- `POST /rest/v1/system/factoryreset` - trigger factory reset (`{"factoryReset": {"enable": true}}`)
- `GET /rest/v1/mta/lines` - voice line enablement and operational state
- `GET /rest/v1/wifi/band2g/defaults` - default 2.4 GHz SSID configuration
- `PATCH /rest/v1/user/<id>/password` - user password change

## Contributing and licence

Report bugs or request changes in [GitHub issues](https://github.com/rknightion/sagemcom-f3896-py/issues). See [CONTRIBUTING.md](CONTRIBUTING.md) for local development and review guidelines.

Licensed under the [GNU Affero General Public License v3.0](LICENSE).
