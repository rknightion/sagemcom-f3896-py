FROM python:3.15-alpine@sha256:93eab76ffab2e66f6de1d23462282416ab6f0d99938f18d5f2d2ba4fc3845b23 AS builder

WORKDIR /usr/src/app

COPY pyproject.toml README.md uv.lock ./
COPY sagemcom_f3896_client/ sagemcom_f3896_client/

COPY --from=ghcr.io/astral-sh/uv:0.13.17@sha256:8378047194bd6f361220fb1a9af9cebb3f348ae967f2c7d5997d47fc3dd64fe9 /uv /usr/local/bin/uv

RUN uv sync --frozen --no-dev --no-editable --no-managed-python --python 3.15

FROM python:3.15-alpine@sha256:93eab76ffab2e66f6de1d23462282416ab6f0d99938f18d5f2d2ba4fc3845b23

WORKDIR /usr/src/app

# The pinned base predates the Alpine BusyBox and OpenSSL fixes.
RUN apk add --no-cache \
    'busybox>=1.37.0-r32' \
    'busybox-binsh>=1.37.0-r32' \
    'ssl_client>=1.37.0-r32' \
    'libcrypto3>=3.5.10-r0' \
    'libssl3>=3.5.10-r0'

# The builder supplies the installed virtual environment. Keep pip out of the runtime.
RUN python -m pip uninstall --yes pip \
    && addgroup -S app \
    && adduser -S app -G app

COPY --from=builder /usr/src/app/.venv /usr/src/app/.venv

ENV PATH="/usr/src/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

EXPOSE 8080

USER app

CMD ["python", "-m", "sagemcom_f3896_client.exporter", "-v"]
