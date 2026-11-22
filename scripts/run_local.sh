#!/usr/bin/env bash
set -euo pipefail

# -------------------------------------------------
# 1. Resolve Project Root (works from root, scripts/, or not_to_stage/scrpits/)
# -------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"

while [[ "$PROJECT_ROOT" != "/" && ! -d "$PROJECT_ROOT/task_queue" ]]; do
    PROJECT_ROOT="$(dirname "$PROJECT_ROOT")"
done

if [[ ! -d "$PROJECT_ROOT/task_queue" ]]; then
    echo "[ERROR] Could not locate project root (missing 'task_queue' directory)."
    exit 1
fi

cd "$PROJECT_ROOT"
export PYTHONPATH="$PROJECT_ROOT:${PYTHONPATH:-}"

# -------------------------------------------------
# 2. Load Environment Variables
# -------------------------------------------------
if [[ -f "$PROJECT_ROOT/.env" ]]; then
    echo "[INFO] Loading environment variables from .env..."
    set -a
    # shellcheck disable=SC1091
    source "$PROJECT_ROOT/.env"
    set +a
else
    echo "[WARN] .env file not found at $PROJECT_ROOT/.env; using defaults."
fi

CONCURRENCY="${CELERY_WORKER_CONCURRENCY:-1}"
API_HOST="${API_HOST:-0.0.0.0}"
API_PORT="${API_PORT:-2000}"

# Auto-detect FastAPI module path (overrideable via APP_MODULE env var)
if [[ -n "${APP_MODULE:-}" ]]; then
    FASTAPI_APP="$APP_MODULE"
elif [[ -f "$PROJECT_ROOT/app.py" ]]; then
    FASTAPI_APP="app:app"
elif [[ -f "$PROJECT_ROOT/api/app.py" ]]; then
    FASTAPI_APP="api.app:app"
elif [[ -f "$PROJECT_ROOT/not_to_stage/app.py" ]]; then
    FASTAPI_APP="not_to_stage.app:app"
else
    echo "[ERROR] Could not find app.py (checked root, api/, and not_to_stage/)."
    exit 1
fi

# -------------------------------------------------
# 3. Pre-flight Checks & Graceful Cleanup
# -------------------------------------------------
if ! docker info >/dev/null 2>&1; then
    echo "[ERROR] Docker daemon is not running or not accessible."
    exit 1
fi

CELERY_PID=""
CLEANED_UP=0

cleanup() {
    if [[ "$CLEANED_UP" -eq 1 ]]; then
        return
    fi
    CLEANED_UP=1

    echo -e "\n[INFO] Shutting down services gracefully..."

    if [[ -n "$CELERY_PID" ]] && kill -0 "$CELERY_PID" 2>/dev/null; then
        echo "[INFO] Stopping Celery Worker (PID: $CELERY_PID)..."
        kill -TERM "$CELERY_PID" 2>/dev/null || true
        wait "$CELERY_PID" 2>/dev/null || true
    fi

    echo "[INFO] Stopping RabbitMQ and Redis containers..."
    docker stop rabbitmq_local redis_local >/dev/null 2>&1 || true

    echo "[INFO] All services stopped. Goodbye!"
}

trap cleanup SIGINT SIGTERM EXIT

wait_for_service() {
    local name="$1"
    local cmd="$2"
    local max_attempts="${3:-30}"
    local attempt=1

    echo "[INFO] Waiting for $name to become ready..."
    while ! eval "$cmd" >/dev/null 2>&1; do
        if (( attempt >= max_attempts )); then
            echo "[ERROR] $name did not become ready after ${max_attempts}s."
            exit 1
        fi
        sleep 1
        ((attempt++))
    done
    echo "[INFO] $name is ready."
}

# -------------------------------------------------
# 4. Start RabbitMQ & Redis
# -------------------------------------------------
echo "[INFO] Cleaning up any leftover containers..."
docker rm -f rabbitmq_local redis_local >/dev/null 2>&1 || true

echo "[INFO] Starting RabbitMQ..."
docker run -d --rm \
    -p 5672:5672 -p 15672:15672 \
    --name rabbitmq_local \
    rabbitmq:3-management >/dev/null

echo "[INFO] Starting Redis..."
docker run -d --rm \
    -p 6379:6379 \
    --name redis_local \
    redis:alpine >/dev/null

wait_for_service "Redis" "docker exec redis_local redis-cli ping" 20
wait_for_service "RabbitMQ" "docker exec rabbitmq_local rabbitmq-diagnostics -q ping" 45

# -------------------------------------------------
# 5. Start Celery Worker
# -------------------------------------------------
echo "[INFO] Starting Celery Worker (concurrency=$CONCURRENCY)..."
celery -A task_queue.worker.celery_app worker \
    --loglevel=info \
    --concurrency="$CONCURRENCY" &
CELERY_PID=$!

# Fail fast if worker crashes immediately on startup/import
sleep 2
if ! kill -0 "$CELERY_PID" 2>/dev/null; then
    echo "[ERROR] Celery Worker exited immediately. Check logs above."
    exit 1
fi

# -------------------------------------------------
# 6. Start FastAPI
# -------------------------------------------------
echo "[INFO] Starting FastAPI ($FASTAPI_APP) on http://$API_HOST:$API_PORT ..."
uvicorn "$FASTAPI_APP" \
    --host "$API_HOST" \
    --port "$API_PORT" \
    --reload \
    --reload-exclude "uploads/*" \
    --reload-exclude "logs/*" \
    --reload-exclude "audio_test_data/*" \
    --reload-exclude "asr_model/*"