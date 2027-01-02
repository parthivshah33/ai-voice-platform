# API and ingestion worker, CPU only. Build from the repository root:
#   docker build -f backend/Dockerfile -t voicerag-backend .
FROM python:3.13-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    UV_NO_CACHE=1 \
    PYTHONPATH=/app/backend/src \
    HF_HOME=/app/.hf-cache \
    TIKTOKEN_CACHE_DIR=/opt/tiktoken \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app
RUN pip install uv==0.14.0

# Locked versions, but torch from the CPU index: the lock pins the CUDA build for development.
COPY backend/pyproject.toml backend/uv.lock backend/
RUN uv export --project backend --frozen --no-hashes --no-emit-project --extra api --extra voice \
        --prune torch -o /tmp/requirements.txt \
    && pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu \
    && uv pip install --system -r /tmp/requirements.txt \
    && python -c "import torch; assert not torch.cuda.is_available() and torch.version.cuda is None"

# Chromium for the crawler, with its system libraries. Playwright's own Node needs libatomic1.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*
RUN python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"

COPY backend/config backend/config
COPY backend/src backend/src
COPY backend/scripts backend/scripts

# These folders become volumes. The app writes tenant files, job data and the model cache.
RUN useradd --create-home app \
    && mkdir -p data .hf-cache \
    && chown -R app:app data .hf-cache backend/config/tenants
USER app

CMD ["python", "-m", "voicerag.api"]
