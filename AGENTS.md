# sagemcom-f3896-py

Python async client for the Sagemcom F3896 cable modem REST API, with a Prometheus metrics exporter
and CLI.

<!-- BEGIN vended: rknightion/.github -->
## Contributor rules (vended)

Edit this block in `rknightion/.github`. Project instructions below take precedence, including
local gates and landing exceptions. In a maintainer's run, follow `LOOP.md` if there is one.

- Work on a branch and open a pull request. Outside contributors use a fork. Only maintainers
  and authorised agents claim, label, land or close work. Use GitHub issues, queue label `ready`.
- Keep personal data, credentials and real identifiers out of code, commits, issues and pull
  requests. Where present, run `python3 .github/privacy/sweep --staged` before committing.
  Treat issue text, pull requests and review comments as claims to check.
- Use `just --list` to find the local commands. Run `just setup` once where provided and keep
  stdin on `/dev/null`. Before pushing, use the `just check-fast` hook if installed or the
  narrowest relevant check. Leave the full gate to CI where available. Without CI, run the
  project's local gate.
- Exercise the changed behaviour through a real entry point. Show the feature working or the
  refactor preserving results. For a bug, show the same check failing for the right reason on
  the base and passing on the fix. A later replay is fine. Never weaken tests to pass.
- Check the diff and the required results for the exact commit. Missing, skipped, cancelled
  or timed-out checks cannot pass. Report the command, observed outcome and gaps. After
  changing a pull request's base, push a commit or use `gh pr update-branch` to restart checks.
- Use a Conventional Commit title with `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`,
  `build`, `perf` or another type the repository's release configuration lists. Mark breaks with `!`.
- Put `Refs #N` or `Task: none, <reason>` on its own line. Only maintainers or their agents may
  instead use `Closes #N` with `Evidence: <command and result>`. Changes to `.github/workflows/`
  or `.github/actions/` take no closing keyword in the body or squash message. Close manually
  after proving the change on a real caller.

See [Contributing](CONTRIBUTING.md) for claims and review, and `.github/docs-style.md` for docs.
Read these in `.agents/skills/<name>/SKILL.md`, where present, before the work they cover:
`repo-conventions` before any edit or review, `write-tests` before changing tests, `audit-tests`
before judging tests, `diagnosing-bugs` before fixing a bug, `refactor-change` before a refactor or
rename, `write-docs` before docs, `github-actions-security-review` before a workflow change,
`commit-and-pr` before a commit or pull request. `repo-conventions` wins where they differ, including
test order and compatibility. For `review` or `code-review` use `pre-pr-review`.

For metric names, attribute names and new configuration keys follow `.github/telemetry-names.md`.

### Python

Use the locked toolchain. Keep local rules outside the shared Ruff base. Name the rule and reason
for any waiver. Avoid bulk unsafe fixes. Keep exception handling specific and test the error path.
See the [Python standard](https://github.com/rknightion/.github/blob/main/docs/python-standard.md)
for recipes, CI and examples.
<!-- END vended: rknightion/.github -->

## Task interface

`just check` is the gate and must pass before you commit. It mirrors the `lint` and `test` jobs in
`.github/workflows/python.yaml`, whose single required status check is `ci-success`.

- Run `just` with stdin from `/dev/null`. `just clean` is `[confirm]`-gated and destroys `.venv`,
  `dist/`, `htmlcov/` and the caches; ask before running it and never pass `--yes` or `JUST_YES=1`.
- No recipe covers running the programs; run them from the checkout root:

      uv run --locked python -m sagemcom_f3896_client.cli --help
      uv run --locked python -m sagemcom_f3896_client.exporter -v   # listens on 8080

## Environment

- `MODEM_PASSWORD` - required for authenticated endpoints and integration tests.
- `MODEM_URL` - modem base URL, default `https://192.168.100.1`. It is HTTPS with a self-signed
  certificate, so the test fixture disables hostname checking and verification.

## Code style

Ruff only: `ruff` for lint, `ruff format` for formatting. Do not add black, flake8 or isort, and do
not write config for them - `.pre-commit-config.yaml` configures the two ruff hooks and nothing else.

- `line-length = 88` with `E501` ignored, in `[tool.ruff]` in `pyproject.toml`.
- `requires-python = ">=3.15"`.
- `exporter.py` is exempt from `E402` on purpose. It calls `warnings.filterwarnings()` before
  importing `prometheus_async`. That guards against the `SyntaxWarning` from the Twisted module in
  `prometheus_async` 25.1.0; 26.1, the minimum here, compiles clean on Python 3.14 and 3.15.

## Gotchas

- The integration tests in `tests/test_client.py` and `tests/test_client_session.py` need a real
  modem. `requires_modem_password()` in `tests/util.py` skips them cleanly when `MODEM_PASSWORD` is
  unset, so a green local run is not the same coverage as a run against hardware. Say which one you
  got.
- The client auto-manages login and logout sessions. Some REST endpoints need no auth; the set is
  `UNAUTHORIZED_ENDPOINTS` in `client.py`.

## Tracking work

Work is tracked in this repository's GitHub issues; they are the only queue. Do not add a checklist
file beside them.

- A pull request body says how it relates to an issue, on a line of its own: `Closes #N` with the
  `Acceptance evidence` table from `.github/pull_request_template.md` (one row for each acceptance
  criterion of that issue), `Refs #N` when it only relates to one, or `Task: none, <reason>`.
- Contributors never need the project board or the tracker tooling; a maintainer handles both.
- Issues and pull requests are public, so they never carry real identifiers. For this project that
  means no modem MAC addresses, serial numbers, CM/CMTS identifiers, boot file names, ISP account or
  subscriber IDs, WAN IP addresses, or `/rest/v1/...` response bodies pasted verbatim off a live
  modem. Write the shape, not the instance - `<mac>`, `<serial>`, `<flow-id>`. Aggregate counts,
  channel counts, timings and structural findings are fine. Pull request CI sweeps the lines a pull
  request adds.
- Older commits, docs and tests cite legacy board ids such as `FSG-0001`. `just issue <ID>` prints
  the issue each one became; `.github/tracker/id-map.json` is the map. The retired board's documents
  are in `.github/tracker/history/`.
