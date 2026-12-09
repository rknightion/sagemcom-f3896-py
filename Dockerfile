FROM python:3.15-alpine@sha256:054632d15e82d6f4a4e032f48dae000b34c13c813c2b21aae99ec9238301b709 AS builder

WORKDIR /usr/src/app

COPY pyproject.toml README.md uv.lock ./
COPY sagemcom_f3896_client/ sagemcom_f3896_client/

COPY --from=ghcr.io/astral-sh/uv:0.13.13@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af /uv /usr/local/bin/uv

RUN uv sync --frozen --no-dev --no-editable --no-managed-python --python 3.15

FROM python:3.15-alpine@sha256:054632d15e82d6f4a4e032f48dae000b34c13c813c2b21aae99ec9238301b709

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
