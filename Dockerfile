FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000 \
    ENVIRONMENT=production \
    DEBUG=false

# Minimal native libraries required by opencv-python-headless and PyTorch CPU
RUN apt-get update \
    && apt-get install -y --no-install-recommends libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install CPU-only PyTorch & Torchvision in an isolated step so pip never pulls CUDA wheels from PyPI
RUN pip install --upgrade pip \
    && pip install --index-url https://download.pytorch.org/whl/cpu "torch>=2.6.0" "torchvision>=0.21.0"

# Install remaining production backend dependencies
COPY requirements-backend.txt ./
RUN pip install -r requirements-backend.txt

# Copy only runtime backend code and the active MobileNetV3-Large checkpoint
COPY backend/ ./backend/
COPY chatbot/ ./chatbot/
COPY database/ ./database/
COPY recommendation/ ./recommendation/
COPY utils/ ./utils/
COPY ml/__init__.py ./ml/__init__.py
COPY ml/inference/ ./ml/inference/
COPY ml/models/__init__.py ./ml/models/__init__.py
COPY ml/models/architectures.py ./ml/models/architectures.py
COPY ml/saved_models/best_model_config.json ./ml/saved_models/best_model_config.json
COPY ml/saved_models/mobilenet_v3_large_best.pt ./ml/saved_models/mobilenet_v3_large_best.pt

RUN useradd --create-home --shell /bin/bash dermaai \
    && mkdir -p /app/uploads \
    && chown -R dermaai:dermaai /app

USER dermaai

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import os, urllib.request; port = os.getenv('PORT', '8000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=5)"

CMD ["sh", "-c", "exec uvicorn backend.app:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
