FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Create non-root runtime user
RUN groupadd --gid 1001 netops && \
    useradd --uid 1001 --gid netops --shell /bin/bash --create-home netops

COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && \
    pip install --prefer-binary torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --prefer-binary -r /app/requirements.txt

COPY app /app/app
COPY sample_data /app/sample_data
COPY pytest.ini /app/pytest.ini

RUN mkdir -p /app/uploads /app/chroma_data /app/ml_models && \
    chown -R netops:netops /app

USER netops

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "20"]
