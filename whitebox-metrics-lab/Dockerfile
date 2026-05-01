# ---------- Stage 1 — dependency + wheel resolution ----------
FROM python:3.11-slim-bookworm AS deps

ENV PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml README.md ./

COPY src ./src

RUN python -m pip install --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir .


# ---------- Stage 2 — lean runtime ----------
FROM python:3.11-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WB_BIND_HOST=0.0.0.0 \
    WB_BIND_PORT=8080

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/reports \
    && chown -R appuser:appuser /app

COPY --from=deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages

COPY --from=deps /usr/local/bin /usr/local/bin

COPY --chown=appuser:appuser src ./src

COPY --chown=appuser:appuser pyproject.toml README.md ./

USER appuser

EXPOSE 8080

ENTRYPOINT ["uvicorn", "whitebox_lab.web.main:create_application", "--factory", "--host", "0.0.0.0", "--port", "8080"]
