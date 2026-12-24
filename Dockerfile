FROM python:3.12-slim-trixie

RUN pip install --no-cache-dir uv==0.12.15
RUN useradd --create-home app && mkdir /app && chown app /app
USER app
WORKDIR /app

ENV UV_LINK_MODE=copy HF_HOME=/app/models PATH="/app/.venv/bin:$PATH"

# packages change less often than the code, so they get their own layer
COPY --chown=app pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

# the embedding model is part of the image, so the app starts without a download
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-en-v1.5')"
ENV HF_HUB_OFFLINE=1

COPY --chown=app src ./src
COPY --chown=app data/sources.md ./data/
RUN uv sync --locked --no-dev --no-cache

EXPOSE 8000
CMD ["uvicorn", "rag.api:app", "--host", "0.0.0.0", "--port", "8000"]
