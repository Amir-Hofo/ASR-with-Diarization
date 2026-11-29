# Tests

This directory contains automated tests for validating the ASR service and its components.

The testing strategy currently consists of two main phases:

1. Smoke Tests
2. End-to-End (E2E) Tests

## Directory Structure

```text
tests/
├── data/
│   └── salam.m4a
├── smoke/
│   ├── test_asr_smoke.py
│   ├── test_task_queue_smoke.py
│   └── test_api_smoke.py
├── e2e/
└── README.md
```

## 1. Smoke Tests

Smoke tests verify that the essential components of the application are operational and that their core functionalities work correctly.

### ASR Smoke Test

`smoke/test_asr_smoke.py`

Checks the ASR model's basic functionality:

- Verifies that the model file exists.
- Verifies that the model can be loaded.
- Verifies that audio transcription produces a non-empty result.

### Task Queue Smoke Test

`smoke/test_task_queue_smoke.py`

Checks the task processing infrastructure:

- Verifies RabbitMQ connectivity.
- Verifies Redis connectivity.
- Submits an actual transcription task to Celery.
- Waits for task completion and verifies the returned transcription result.

### API Smoke Test

`smoke/test_api_smoke.py`

Checks the running FastAPI service through actual HTTP requests:

- Verifies the root endpoint (`GET /`).
- Verifies the health endpoint (`GET /health`).
- Uploads an audio file through the transcription endpoint (`POST /transcribe/`).
- Retrieves and verifies the transcription result (`GET /result/{task_id}`).

The audio upload and task submission are performed only once per test module. The same task ID is reused to verify the transcription result.

## 2. End-to-End Tests

`e2e/`

End-to-End tests are intended to verify the complete application workflow, from submitting an audio file to receiving the final transcription result.

This phase will be implemented separately after completing the Smoke Tests.

## Running Tests

Tests are executed from inside the API container after all services have been started.

Start the services:

```bash
docker compose up -d
```

Run all Smoke Tests:

```bash
docker compose exec api python -m pytest tests/smoke -v
```

Run an individual Smoke Test:

```bash
docker compose exec api python -m pytest tests/smoke/test_asr_smoke.py -v
```

Replace the test filename with the desired test module.

## Configuration

Test-related settings are managed through the project's `.env` file.

| Variable | Description | Default |
|---|---|---|
| `DOCKER_API_PORT` | API port used by the tests | `2000` |
| `TEST_TASK_TIMEOUT` | Maximum waiting time for task completion (seconds) | `300` |

## Requirements

- All Docker Compose services must be running.
- The ASR model files must be available at the configured model directory.
- The test audio file must exist in `tests/data/`.
- Required Python testing dependencies must be installed in the API container.