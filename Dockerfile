FROM python:3.10-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_INDEX=1

WORKDIR /app

RUN --mount=type=bind,source=debian_packages,target=/debian_packages,readonly \
    apt-get install -y --no-install-recommends /debian_packages/*.deb \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# COPY wheelhouse/ ./wheelhouse/
# RUN pip install --no-cache-dir -r requirements.txt
RUN --mount=type=bind,source=wheelhouse,target=/wheelhouse,readonly \
    pip install --no-cache-dir --no-index --find-links=/wheelhouse -r requirements.txt

COPY app.py .
COPY asr_model/ ./asr_model/
COPY library/ ./library/
COPY logs/ ./logs/
COPY task_queue/ ./task_queue/
COPY tests/ ./tests/

ENV ASR_MODEL_DIR=/app/asr_model/model_files \
    UPLOAD_DIR=/app/uploads

EXPOSE 2000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "2000"]