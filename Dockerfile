FROM python:3.15-alpine@sha256:13776e2caf0d34b5e76aedb7cec8682d4912b694e2cfda15ec7391124c1d211b AS builder

WORKDIR /usr/src/app

COPY pyproject.toml README.md uv.lock ./
COPY sagemcom_f3896_client/ sagemcom_f3896_client/

COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /usr/local/bin/uv

RUN uv sync --frozen --no-dev --no-editable --no-managed-python --python 3.15

FROM python:3.15-alpine@sha256:13776e2caf0d34b5e76aedb7cec8682d4912b694e2cfda15ec7391124c1d211b

WORKDIR /usr/src/app

# Refresh the runtime packages while keeping the existing minimum versions.
RUN apk upgrade --no-cache \
    && apk add --no-cache \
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

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/-/healthy"]

USER app

CMD ["python", "-m", "sagemcom_f3896_client.exporter", "-v"]
