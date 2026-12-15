# syntax=docker/dockerfile:1

FROM postgres:17-trixie AS database
ARG DEBIAN_SNAPSHOT

# Apply Debian security updates that have not reached the upstream image yet.
RUN --mount=type=bind,source=debian-security-upgrade.sh,target=/tmp/debian-security-upgrade.sh \
    sh /tmp/debian-security-upgrade.sh


FROM ghcr.io/astral-sh/uv:0.13.15 AS uv
FROM python:3.13-slim-trixie AS base
ARG DEBIAN_SNAPSHOT

RUN --mount=type=bind,source=debian-security-upgrade.sh,target=/tmp/debian-security-upgrade.sh \
    sh /tmp/debian-security-upgrade.sh

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

RUN groupadd --system app && useradd --system --gid app --no-create-home app

WORKDIR /app

# Install dependencies first so this layer is cached until the lockfile changes.
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=bind,from=uv,source=/uv,target=/usr/local/bin/uv \
    uv sync --locked --no-dev

COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app


FROM base AS runtime

USER app
EXPOSE 8000
# --no-access-log: the app writes its own request log (app/core/request_log.py).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]


FROM base AS test

RUN --mount=type=bind,from=uv,source=/uv,target=/usr/local/bin/uv \
    uv sync --locked
COPY tests ./tests
USER app
CMD ["pytest", "-p", "no:cacheprovider"]
