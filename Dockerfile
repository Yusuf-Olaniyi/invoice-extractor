FROM python:3.15-slim

# Tesseract for OCR; git because ai-sprint-core is installed from GitHub
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr git \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src/ ./src/
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "invoice_extractor.api:app", "--host", "0.0.0.0", "--port", "8000"]