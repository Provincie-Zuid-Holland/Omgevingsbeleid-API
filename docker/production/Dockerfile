# VOORBEELD voor een productie-image. Controleer en pas dit zelf aan voor je eigen omgeving
# (beveiliging, netwerk, resources, updates) voordat je het in productie gebruikt.
# Uitleg: docs/docker-productie.md
#
# Bouwen vanuit de root van de repository:
#   docker build -f docker/production/Dockerfile -t omgevingsbeleid-api .

ARG PYTHON_VERSION=3.13
ARG UV_VERSION=0.13.12


# Stap 1: dependencies installeren in een virtualenv.
# De volledige python-image bevat git, nodig voor de git-dependency `dso`.
FROM python:${PYTHON_VERSION}-trixie AS builder

COPY --from=ghcr.io/astral-sh/uv:${UV_VERSION} /uv /uvx /bin/

ENV UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=.python-version,target=.python-version \
    uv sync --locked --no-install-project --no-dev


# Stap 2: kleine runtime-image zonder uv en build-tools.
FROM python:${PYTHON_VERSION}-slim-trixie

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app --no-create-home app

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

# De code blijft eigendom van root, zodat de app-gebruiker hem niet kan aanpassen.
# `tests/` is nodig omdat `python -m app.cmds` de fixtures-module importeert.
COPY alembic.ini ./
COPY alembic ./alembic
COPY config ./config
COPY app ./app
COPY tests ./tests
# Leesbaar maken voor de app-gebruiker, ook als de lokale checkout strengere rechten heeft.
RUN chmod -R a+rX /app/alembic.ini /app/alembic /app/config /app/app /app/tests

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

# Het aantal workers stel je in met WEB_CONCURRENCY (gelezen door uvicorn).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
