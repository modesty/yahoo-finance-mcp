FROM ghcr.io/astral-sh/uv:python3.15-trixie-slim AS base

WORKDIR /app

FROM base AS builder
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

FROM base
COPY --from=builder /app/.venv /app/.venv
COPY server.py .

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

CMD ["uv", "run", "server.py"]
