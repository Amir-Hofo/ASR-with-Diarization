#!/usr/bin/env bash

## chmod +x scripts/deploy.sh && ./scripts/deploy.sh

set -Eeuo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

ENV_FILE="$PROJECT_ROOT/.env"
DOCKERFILE="$PROJECT_ROOT/Dockerfile"
COMPOSE_FILE="$PROJECT_ROOT/docker-compose.yml"
REQUIREMENTS_FILE="$PROJECT_ROOT/requirements.txt"

WHEELHOUSE_DIR="$PROJECT_ROOT/wheelhouse"
DEBIAN_PACKAGES_DIR="$PROJECT_ROOT/debian_packages"

REMOTE_HOST="tts-finetune"
REMOTE_DIR="/home/user1/asr-manualy-amirhofo/ASR-with-Diarization"

CURRENT_STAGE="Initialization"

PYTHON_OUTPUT_DIR=""
DEBIAN_OUTPUT_DIR=""
ARCHIVE=""

error_handler() {
    local exit_code="$1"
    local line_number="$2"

    trap - ERR

    echo ""
    echo "=========================================="
    echo " DEPLOYMENT FAILED!"
    echo "=========================================="
    echo "Stage     : $CURRENT_STAGE"
    echo "Exit Code : $exit_code"
    echo "Line      : $line_number"
    echo "=========================================="

    exit "$exit_code"
}

trap 'error_handler $? $LINENO' ERR

cleanup() {
    local exit_code=$?

    trap - EXIT

    if [[ -n "$ARCHIVE" ]]; then
        rm -f "$PROJECT_ROOT/$ARCHIVE"
    fi

    if [[ -n "$PYTHON_OUTPUT_DIR" ]]; then
        rm -rf "$PYTHON_OUTPUT_DIR"
    fi

    if [[ -n "$DEBIAN_OUTPUT_DIR" ]]; then
        rm -rf "$DEBIAN_OUTPUT_DIR"
    fi

    exit "$exit_code"
}

run_stage() {
    local stage_number="$1"
    local stage_name="$2"

    CURRENT_STAGE="$stage_name"

    echo ""
    echo "=========================================="
    echo "[$stage_number/8] $stage_name"
    echo "=========================================="
}

normalize_python_name() {
    printf '%s' "$1" |
        tr '[:upper:]_.' '[:lower:]--' |
        sed -E 's/-+/-/g'
}

python_package_exists() {
    local package_name
    local package_file
    local filename
    local normalized_filename

    package_name="$(normalize_python_name "$1")"

    for package_file in "$WHEELHOUSE_DIR"/*; do
        [[ -f "$package_file" ]] || continue

        filename="$(basename "$package_file")"

        case "$filename" in
            *.whl)
                filename="${filename%.whl}"
                ;;
            *.tar.gz)
                filename="${filename%.tar.gz}"
                ;;
            *.zip)
                filename="${filename%.zip}"
                ;;
            *)
                continue
                ;;
        esac

        normalized_filename="$(normalize_python_name "$filename")"

        if [[ "$normalized_filename" == "$package_name-"* ]]; then
            return 0
        fi
    done

    return 1
}

debian_package_exists() {
    local package_name="$1"
    local package_file

    for package_file in "$DEBIAN_PACKAGES_DIR/${package_name}_"*.deb; do
        [[ -f "$package_file" ]] && return 0
    done

    return 1
}

echo ""
echo "=========================================="
echo " ASR DEPLOYMENT"
echo "=========================================="
echo "Project    : $PROJECT_ROOT"
echo "Remote     : $REMOTE_HOST"
echo "Remote Path: $REMOTE_DIR"
echo "=========================================="

echo ""
echo "Validating project files..."

for file in "$ENV_FILE" "$DOCKERFILE" "$COMPOSE_FILE" "$REQUIREMENTS_FILE"; do
    if [[ ! -f "$file" ]]; then
        echo "ERROR: Required file not found: $file"
        exit 1
    fi
done

echo "Project files validated."

echo ""
echo "Reading deployment configuration..."

DOCKER_SERVICE_NAME="$(
    sed -nE 's/^[[:space:]]*DOCKER_SERVICE_NAME=(.*)$/\1/p' "$ENV_FILE" |
    tail -n 1 |
    tr -d "\"'[:space:]"
)"

DOCKER_SERVICE_VERSION="$(
    sed -nE 's/^[[:space:]]*DOCKER_SERVICE_VERSION=(.*)$/\1/p' "$ENV_FILE" |
    tail -n 1 |
    tr -d "\"'[:space:]"
)"

if [[ -z "$DOCKER_SERVICE_NAME" ]]; then
    echo "ERROR: DOCKER_SERVICE_NAME is missing in .env"
    exit 1
fi

if [[ -z "$DOCKER_SERVICE_VERSION" ]]; then
    echo "ERROR: DOCKER_SERVICE_VERSION is missing in .env"
    exit 1
fi

IMAGE="${DOCKER_SERVICE_NAME}:${DOCKER_SERVICE_VERSION}"
ARCHIVE="${DOCKER_SERVICE_NAME}.tar"

PYTHON_IMAGE="$(
    awk '$1 == "FROM" && $2 ~ /^python:/ {print $2; exit}' "$DOCKERFILE"
)"

if [[ -z "$PYTHON_IMAGE" ]]; then
    echo "ERROR: Python base image not found in Dockerfile!"
    exit 1
fi

echo "Image        : $IMAGE"
echo "Python Image : $PYTHON_IMAGE"

for command in docker ssh scp sed awk tail tr find sort mktemp; do
    if ! command -v "$command" >/dev/null 2>&1; then
        echo "ERROR: Required command not found: $command"
        exit 1
    fi
done

mkdir -p "$WHEELHOUSE_DIR" "$DEBIAN_PACKAGES_DIR"

PYTHON_OUTPUT_DIR="$(mktemp -d)"
DEBIAN_OUTPUT_DIR="$(mktemp -d)"

trap cleanup EXIT

cd "$PROJECT_ROOT"

run_stage 1 "Preparing Python Dependencies"

echo "Checking main Python packages..."

MISSING_PYTHON_PACKAGES=()

while IFS= read -r line || [[ -n "$line" ]]; do

    line="${line%%#*}"
    line="${line%%;*}"
    line="${line#"${line%%[![:space:]]*}"}"

    [[ -z "$line" ]] && continue
    [[ "$line" == -* ]] && continue

    if [[ "$line" =~ ^([A-Za-z0-9][A-Za-z0-9._-]*) ]]; then

        package_name="${BASH_REMATCH[1]}"

        if ! python_package_exists "$package_name"; then
            MISSING_PYTHON_PACKAGES+=("$package_name")
            echo "Missing: $package_name"
        fi

    else
        echo "WARNING: Cannot identify requirement: $line"
    fi

done < "$REQUIREMENTS_FILE"

if [[ "${#MISSING_PYTHON_PACKAGES[@]}" -eq 0 ]]; then

    echo "All main Python packages are already available."
    echo "Skipping Python downloads."

else

    echo ""
    echo "Missing Python packages: ${MISSING_PYTHON_PACKAGES[*]}"
    echo "Downloading requirements and dependencies..."

    docker run --rm \
        --mount "type=bind,source=$REQUIREMENTS_FILE,target=/requirements.txt,readonly" \
        --mount "type=bind,source=$WHEELHOUSE_DIR,target=/wheelhouse,readonly" \
        --mount "type=bind,source=$PYTHON_OUTPUT_DIR,target=/python_output" \
        "$PYTHON_IMAGE" \
        bash -c '
            set -e

            python -m pip download \
                --progress-bar off \
                -r /requirements.txt \
                --dest /python_output \
                --find-links=/wheelhouse \
                --extra-index-url https://download.pytorch.org/whl/cu126
        '

    PYTHON_NEW_COUNT=0

    for file in "$PYTHON_OUTPUT_DIR"/*; do
        [[ -f "$file" ]] || continue

        filename="$(basename "$file")"

        if [[ ! -e "$WHEELHOUSE_DIR/$filename" ]]; then
            cp "$file" "$WHEELHOUSE_DIR/"
            echo "Added: $filename"
            ((PYTHON_NEW_COUNT+=1))
        fi
    done

    echo "New Python packages: $PYTHON_NEW_COUNT"

fi

run_stage 2 "Preparing Debian Dependencies"

DEBIAN_REQUIREMENTS=(ffmpeg libgomp1 vim curl)
MISSING_DEBIAN_PACKAGES=()

echo "Checking main Debian packages..."

for package in "${DEBIAN_REQUIREMENTS[@]}"; do

    if debian_package_exists "$package"; then
        echo "Available: $package"
    else
        echo "Missing: $package"
        MISSING_DEBIAN_PACKAGES+=("$package")
    fi

done

if [[ "${#MISSING_DEBIAN_PACKAGES[@]}" -eq 0 ]]; then

    echo ""
    echo "All main Debian packages are already available."
    echo "Skipping Debian downloads."

else

    echo ""
    echo "Missing Debian packages: ${MISSING_DEBIAN_PACKAGES[*]}"
    echo "Downloading missing packages and dependencies..."

    docker run --rm \
        --mount "type=bind,source=$DEBIAN_PACKAGES_DIR,target=/debian_packages,readonly" \
        --mount "type=bind,source=$DEBIAN_OUTPUT_DIR,target=/debian_output" \
        "$PYTHON_IMAGE" \
        bash -c '
            set -e

            for file in /debian_packages/*.deb; do
                [ -f "$file" ] || continue
                cp -n "$file" /var/cache/apt/archives/
            done

            echo "Updating package indexes..."

            apt-get update

            echo "Downloading missing packages and dependencies..."

            apt-get install -y \
                --download-only \
                --no-install-recommends \
                "$@"

            echo "Collecting Debian packages..."

            for file in /var/cache/apt/archives/*.deb; do
                [ -f "$file" ] || continue
                cp -n "$file" /debian_output/
            done
        ' bash "${MISSING_DEBIAN_PACKAGES[@]}"

    DEBIAN_NEW_COUNT=0

    for file in "$DEBIAN_OUTPUT_DIR"/*.deb; do
        [[ -f "$file" ]] || continue

        filename="$(basename "$file")"

        if [[ ! -e "$DEBIAN_PACKAGES_DIR/$filename" ]]; then
            cp "$file" "$DEBIAN_PACKAGES_DIR/"
            echo "Added: $filename"
            ((DEBIAN_NEW_COUNT+=1))
        fi
    done

    echo "New Debian packages: $DEBIAN_NEW_COUNT"

fi

run_stage 3 "Building Docker Image"

echo "Building $IMAGE..."

docker build \
    --progress=plain \
    -t "$IMAGE" \
    "$PROJECT_ROOT"

echo "Docker image built successfully."

run_stage 4 "Exporting Docker Image"

echo "Saving image to $ARCHIVE..."

docker save -o "$ARCHIVE" "$IMAGE"

echo "Docker image exported successfully."

run_stage 5 "Transferring Files to Remote Server"

echo "Transferring Docker image, .env and docker-compose.yml..."

scp \
    "$ARCHIVE" \
    "$ENV_FILE" \
    "$COMPOSE_FILE" \
    "${REMOTE_HOST}:${REMOTE_DIR}/"

echo "File transfer completed."

run_stage 6 "Deploying on Remote Server"

ssh "$REMOTE_HOST" \
    "IMAGE='$IMAGE' ARCHIVE='$ARCHIVE' REMOTE_DIR='$REMOTE_DIR' bash -s" <<'REMOTE_SCRIPT'

set -Eeuo pipefail

cd "$REMOTE_DIR"

docker load -i "$ARCHIVE"

docker compose up -d \
    --no-deps \
    --force-recreate \
    --wait \
    api worker

echo "Remote deployment completed successfully."

REMOTE_SCRIPT

run_stage 7 "Running Smoke Tests"

ssh "$REMOTE_HOST" \
    "cd '$REMOTE_DIR' && docker compose exec -T worker python -m pytest tests/smoke -v"

echo "All Smoke Tests passed."

run_stage 8 "Cleaning Up"

echo "Removing local and remote TAR archives..."

rm -f "$ARCHIVE"

ssh "$REMOTE_HOST" "rm -f '$REMOTE_DIR/$ARCHIVE'"

rm -rf "$PYTHON_OUTPUT_DIR" "$DEBIAN_OUTPUT_DIR"

PYTHON_OUTPUT_DIR=""
DEBIAN_OUTPUT_DIR=""

trap - EXIT

echo "Temporary files removed."

echo ""
echo "=========================================="
echo " DEPLOYMENT SUCCESSFUL!"
echo "=========================================="
echo "Image   : $IMAGE"
echo "Version : $DOCKER_SERVICE_VERSION"
echo "=========================================="
