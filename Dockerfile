# syntax=docker/dockerfile:1

FROM python:3.12-slim AS base

# Verhindert .pyc-Dateien und sorgt für ungepufferte Logausgabe (praktisch für `docker logs`).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir .

RUN useradd --create-home --uid 1000 vereinsflieger
USER vereinsflieger

# Standard: stdio-Transport (für MCP-Clients, die den Container per `docker run -i` starten).
# Für HTTP-Deployments: VF_MCP_TRANSPORT=streamable-http setzen und Port 8000 veröffentlichen.
ENV VF_MCP_TRANSPORT=stdio \
    VF_MCP_HOST=0.0.0.0 \
    VF_MCP_PORT=8000

EXPOSE 8000

ENTRYPOINT ["vereinsflieger-mcp"]
