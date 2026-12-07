# AICall bridge — FastAPI + Vobiz ↔ Gemini Live
# Build from repo root: docker build -t aicall-bridge .

FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/backend \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

# miniaudio: manylinux wheels on x86_64; on arm64 or edge cases pip builds from source (needs g++).
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl ca-certificates \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN apt-get update -qq && apt-get install -y -qq ffmpeg libpango-1.0-0 libharfbuzz0b libpangoft2-1.0-0 libgdk-pixbuf-2.0-0 fonts-noto-core && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY frontend /app/frontend
# Tests live outside backend/ because backend/ is bind mounted at runtime.
COPY tests /app/tests

WORKDIR /app/backend

# Run as an unprivileged user (report T9). Writable data dirs stay owned by it.
RUN useradd --system --uid 10001 --home /app aicall \
    && mkdir -p /app/backend/data \
    && chown -R aicall:aicall /app
USER aicall

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/health >/dev/null || exit 1

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]

