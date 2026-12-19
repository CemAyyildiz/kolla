FROM python:3.12-slim AS base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgl1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /usr/local/bin/uv
WORKDIR /app

# Set WITH_YOLO=1 to add the YOLO-World pre-filter (large image, CPU PyTorch).
ARG WITH_YOLO=0
COPY pyproject.toml uv.lock ./
RUN if [ "$WITH_YOLO" = "1" ]; then \
      apt-get update && apt-get install -y --no-install-recommends git \
      && rm -rf /var/lib/apt/lists/* && uv sync --frozen --no-dev --extra yolo; \
    else uv sync --frozen --no-dev; fi
COPY app ./app

RUN useradd --create-home --uid 10001 nobetci && mkdir -p /app/data && chown -R nobetci /app
USER nobetci
ENV PATH="/app/.venv/bin:$PATH" YOLO_CONFIG_DIR=/app/data/.ultralytics
# Fetch detector weights at build time so the first frame is not delayed by a download.
RUN if [ "$WITH_YOLO" = "1" ]; then \
      python -c "from app.vision.prefilter import ObjectDetector as D; assert D(True).model"; fi
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --retries=5 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health').status==200 else 1)"
# One worker on purpose: the frame buffers and the live event bus are in-process state.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips", "*"]
