set shell := ["bash", "-euo", "pipefail", "-c"]

# show the task surface
default:
    @just --list

# install dependencies into .venv (idempotent)
setup:
    uv sync --locked --all-groups

# prepare the locked development environment for Cursor Cloud
[group('dev')]
cloud-bootstrap:
    uv sync --all-groups --locked --managed-python --python 3.15 --compile-bytecode

# format source in place
[group('check')]
fmt:
    uv run --locked ruff format .

# verify formatting (source + justfile), never mutates
[group('check')]
fmt-check:
    uv run --locked ruff format --check .
    just --fmt --check

# lint with ruff
[group('check')]
[no-exit-message]
lint output_format="":
    uv run --locked ruff check {{ if output_format == "" { "" } else { "--output-format=" + output_format } }} .

# check types with ty
[group('check')]
typecheck:
    uv run --locked ty check

# run the test suite (integration tests skip without MODEM_PASSWORD)
[group('check')]
[no-exit-message]
test filter="":
    uv run --locked pytest --cov sagemcom_f3896_client --cov-report html --cov-report xml -qq -o console_output_style=count -p no:sugar {{ if filter == "" { "" } else { "-k " + filter } }} tests

# run every gate that only needs the language toolchain
[group('check')]
check: fmt-check lint typecheck test build

# build the sdist+wheel into dist/
[group('build')]
build:
    uv build

# build the runtime container image locally
[group('build')]
image tag="sagemcom-f3896-client:dev":
    docker build -t {{ tag }} .

# GitHub issues and the rknightion Project; maintainers only (needs the tracker tools and credentials)
[group('tracker')]
[positional-arguments]
tracker *args:
    #!/usr/bin/env bash
    set -euo pipefail
    export TRACKER_REPO=rknightion/sagemcom-f3896-py TRACKER_PROJECT_OWNER=rknightion TRACKER_PROJECT=7
    export TRACKER_ISSUE_IDENTITY=app TRACKER_PROJECT_IDENTITY=user
    exec tracker-with-token "$@"

# print the issue a legacy board id (FSG-0001) became
[group('tracker')]
issue id:
    TRACKER_REPO=rknightion/sagemcom-f3896-py tracker legacy {{ quote(id) }}

# remove build/test artifacts and the local venv
[confirm('remove .venv, dist/, htmlcov/, .pytest_cache, .ruff_cache — proceed?')]
[group('dev')]
clean:
    rm -rf .venv dist htmlcov .pytest_cache .ruff_cache
