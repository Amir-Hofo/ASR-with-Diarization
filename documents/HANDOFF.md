# Project Handoff: ASR with Diarization

This document describes the repository as it exists in the current checkout. It is intended to let a new maintainer understand the code, assets, runtime requirements, configuration, and operational caveats without having to infer the architecture from the directory names.

## 1. Project at a glance

This is a Python service for asynchronous Persian speech-to-text transcription:

1. A client submits an audio file to a FastAPI endpoint.
2. The API validates the filename extension, streams the upload to local disk, and submits its path to Celery.
3. RabbitMQ transports the task to a Celery worker.
4. The worker loads the local Transformers CTC model on first use, preprocesses the audio, and transcribes it.
5. Celery stores task state and the result in Redis. The client polls the API for progress and the final text.

Despite the repository name, the current implementation does **not** perform speaker diarization. It returns plain transcription text; it does not identify speakers, produce timestamps, or provide word-level alignment.

The project is a single-process-per-worker style prototype rather than a production deployment package. It has no authentication, database, container image for the application, automated test suite, or deployment manifests in the checked-in source inventory.

## 2. Repository map

Paths below are relative to the repository root.

```text
.
├── .env
├── .gitignore
├── README.md
├── HANDOFF.md
├── app.py
├── main.py
├── requirements.txt
├── changes.md
├── asr_model/
│   ├── __init__.py
│   ├── ReadMe.md
│   ├── asr_inference.py
│   └── model_files/
│       ├── config.json
│       ├── model.safetensors
│       ├── preprocessor_config.json
│       └── vocab.json
├── audio_test_data/
│   ├── voice.WAV
│   └── voice2.m4a
├── library/
│   ├── __init__.py
│   └── packages.py
├── logs/
│   ├── __init__.py
│   └── logging_config.py
├── scripts/
│   ├── README.md
│   └── run_local.sh
├── task_queue/
│   ├── __init__.py
│   ├── manager.py
│   └── worker.py
├── wheelhouse/
│   └── README.md
├── not_to_stage/             # currently empty and ignored by Git
└── library/__pycache__/      # generated Python bytecode; not source
```

`.git/` is Git's local repository metadata and is intentionally not listed as project source. Runtime directories such as `uploads/` and `logs/app.log` are created/used during execution and may not exist in a clean checkout.

### Root files

| Path | Role and important behavior |
| --- | --- |
| `.env` | Local runtime settings loaded by the API/worker and sourced by `scripts/run_local.sh`. It is currently tracked in Git. **Do not copy its contents into handoff materials or distribute it.** Replace it with a secrets-free `.env.example` for external sharing and remove real credentials/configuration from version control as appropriate. |
| `.gitignore` | Ignores Python caches, editor/test artifacts, virtual environments, local audio test data, model weight files matching `*model.safetensors`, the `wheelhouse/` directory, local secrets variants, temporary audio, and `not_to_stage/`. Ignore rules do not untrack files that are already committed. |
| `README.md` | User-facing overview, installation, service startup, API examples, model requirements, batch-processing instructions, and known limitations. This handoff supplements it with source-level details and checkout-specific notes. |
| `HANDOFF.md` | This architecture and maintainer handoff. |
| `app.py` | FastAPI application. Creates the upload directory at import time, implements health/root routes, validates and stores uploaded audio, submits Celery work, and exposes task status/results. |
| `main.py` | Command-line batch driver. Finds supported files in `audio_test_data/`, submits each path to Celery, polls task states, and logs elapsed time and results. |
| `requirements.txt` | Python dependency pins. In the inspected working tree it has pre-existing local changes: all nine dependencies are pinned. Preserve those changes when making unrelated edits. |
| `changes.md` | Short project history for the ASR inference, Celery task queue, and FastAPI/local automation milestones. |

### `asr_model/`

| Path | Role and important behavior |
| --- | --- |
| `asr_model/__init__.py` | Re-exports the inference module with a wildcard import. |
| `asr_model/ReadMe.md` | Documents the Wav2Vec2-BERT 2.0 base architecture and expected local model files. |
| `asr_model/asr_inference.py` | Defines `ASRModel`: selects CUDA when available, loads the processor and CTC model from the configured local directory, resamples audio to the processor's sample rate, downmixes multi-channel audio to mono, runs inference without gradients, and greedily decodes text. The model is loaded with `local_files_only=True`, so inference does not fetch model files from the network. |
| `asr_model/model_files/config.json` | Transformers model architecture/configuration for the bundled Wav2Vec2-BERT CTC model. |
| `asr_model/model_files/model.safetensors` | Fine-tuned model weights; approximately 2.3 GB in this checkout. This is the main disk-space and model-loading requirement. |
| `asr_model/model_files/preprocessor_config.json` | Processor/feature-extractor configuration. The configured target sample rate is 16 kHz. |
| `asr_model/model_files/vocab.json` | CTC token-to-ID vocabulary used to decode model output. |

All four model files are needed for local loading. `ASR_MODEL_DIR` must point to `asr_model/model_files` (or another compatible local directory containing the same artifacts).

### `task_queue/`

| Path | Role and important behavior |
| --- | --- |
| `task_queue/__init__.py` | Re-exports the worker and manager with wildcard imports. |
| `task_queue/manager.py` | `TaskManager` publishes the named Celery task `process_audio_task` and converts Celery `AsyncResult` data to a status dictionary. It returns the Celery task ID for submissions and retrieves successful/failed results. |
| `task_queue/worker.py` | Configures Celery from broker/backend environment variables, loads `.env`, lazily constructs one `ASRModel` per worker process, reports `PROGRESS` updates, and returns `{"status": "success", "text": ...}` on success. Exceptions are logged and re-raised so Celery records task failure. Uploaded-file deletion is present only as commented-out code, so completed API uploads remain on disk. |

### `library/`

| Path | Role and important behavior |
| --- | --- |
| `library/__init__.py` | Re-exports `library.packages`. |
| `library/packages.py` | Central import aggregator for standard-library modules, dotenv, PyTorch/torchaudio, Transformers, Celery, and FastAPI symbols used elsewhere. The project relies on `from library.packages import *`; when changing imports, check this module as well as direct call sites. |
| `library/__pycache__/` | Present generated `.pyc` bytecode for multiple Python versions in this checkout. It is disposable runtime/editor output, not source. It is ignored by `.gitignore`. |

### `logs/`

| Path | Role and important behavior |
| --- | --- |
| `logs/__init__.py` | Re-exports `logging_config`. |
| `logs/logging_config.py` | Installs a root logger with stdout and `./logs/app.log` handlers, INFO level, and an emoji-prefixed level formatter. The log file path is relative to the process working directory; the local runner changes to the repository root first. `logs/*.log` is ignored by Git. |

### `scripts/`

| Path | Role and important behavior |
| --- | --- |
| `scripts/README.md` | Minimal local-run command reference. |
| `scripts/run_local.sh` | Starts RabbitMQ and Redis using Docker, waits for readiness, launches a Celery worker and a reload-enabled Uvicorn API, and stops its worker/containers on exit or termination. It resolves the repository root, sources `.env`, and allows overrides for `APP_MODULE`, API host/port, and worker concurrency. **Before starting, it force-removes existing Docker containers named `rabbitmq_local` and `redis_local`; those fixed names may belong to another local process.** |

### Data and utility directories

| Path | Role and current checkout state |
| --- | --- |
| `audio_test_data/` | Local batch input directory. Currently contains `voice.WAV` and `voice2.m4a` (about 92 KB and 948 KB). The directory is ignored by Git, so these samples are not guaranteed to be present in a fresh clone. Treat the recordings as user data and do not redistribute them without approval. |
| `wheelhouse/` | Optional destination for pre-downloaded Python wheels. Its README contains a `pip download` example that uses the PyTorch CUDA 12.6 extra index. It currently contains only that README in this checkout; the directory is ignored by Git, so downloaded wheels are local artifacts, not a checked-in dependency source. |
| `not_to_stage/` | Currently empty and ignored. `run_local.sh` contains legacy module-path detection for files under this directory, but the active application is root-level `app.py`. |
| `uploads/` | Not present in the inspected tree. `app.py` creates the configured upload directory (default: repository-root `uploads/`) when imported. Uploaded files are named with UUIDs and are retained after task completion. |
| `logs/app.log` | Not present in the inspected tree. It is created/appended when logging is initialized, assuming the process working directory has a `logs/` directory. |

## 3. Application and task flow

### API process

`app.py` resolves the project root and loads `.env` before constructing `TaskManager`. At import time it resolves/creates `UPLOAD_DIR`, configures logging, creates the FastAPI application, and creates a manager instance.

Routes:

| Method and path | Behavior |
| --- | --- |
| `GET /` | Returns a small service/status document and the advertised endpoint paths. |
| `GET /health` | Returns `{"status": "ok"}`. This is a process-level health response; it does not check RabbitMQ, Redis, or model readiness. |
| `POST /transcribe/` | Accepts a multipart field named `file`; allows `.wav`, `.mp3`, and `.m4a` extensions (case-insensitive); streams the body to disk in 1 MiB chunks; rejects empty files and files above `MAX_UPLOAD_SIZE_MB`; submits the saved path and returns HTTP 202 with task ID and queued status. Validation is based on the filename extension, not content inspection. |
| `GET /result/{task_id}` | Returns the Celery state and a state message. `PROGRESS` includes a step, `SUCCESS` includes the task result, and `FAILURE` returns a generic public error while logging the task error. |

Uploads that fail validation or fail during task submission are deleted by the API. After successful submission, there is no active cleanup path. If API and worker run on different machines/containers in a future deployment, they must share the same upload storage path or the worker will not be able to open the submitted path.

### Celery worker

The worker's Celery app uses `CELERY_BROKER_URL` for RabbitMQ and `CELERY_RESULT_BACKEND` for Redis. When the first audio task runs in a worker process, `get_recognizer()` loads and caches the model in that process. Each task publishes an initialization progress message, an inference progress message, then returns plain decoded text. This means model weights are loaded once per worker process, not once per audio file.

The worker task name is explicitly `process_audio_task`; `TaskManager.submit_task()` submits that exact task name by string. Keep the name consistent if either side is changed.

### Audio preprocessing and inference

`ASRModel.transcribe()` reads audio with torchaudio, resamples when the source sample rate differs from the processor's configured rate, averages channels to mono when there is more than one, and passes the waveform to the Transformers processor. The model runs on CUDA if PyTorch reports CUDA availability and otherwise on CPU. Decoding uses `argmax` over logits and the processor's batch decoder, so output is one text string with no time alignment or speaker metadata.

## 4. Configuration reference

The actual `.env` file is tracked in this checkout. This table describes variable names and behavior only; it deliberately does not reproduce local values.

| Variable | Required? | Used by | Purpose/default |
| --- | --- | --- | --- |
| `ASR_MODEL_DIR` | Yes for model initialization | `asr_model/asr_inference.py` | Filesystem path to the local Transformers model directory. There is no useful fallback if it is missing or invalid. |
| `CELERY_BROKER_URL` | Yes for task transport | `task_queue/worker.py` | RabbitMQ connection URL. |
| `CELERY_RESULT_BACKEND` | Yes for status/results | `task_queue/worker.py` | Redis connection URL. |
| `UPLOAD_DIR` | No | `app.py` | Upload destination; defaults to `<project-root>/uploads`. Created on API import. |
| `MAX_UPLOAD_SIZE_MB` | No | `app.py` | Maximum accepted upload size in MiB; defaults to `100`. |
| `API_HOST` | No | `scripts/run_local.sh` | Uvicorn bind host; defaults to `0.0.0.0`. |
| `API_PORT` | No | `scripts/run_local.sh` | Uvicorn port; defaults to `2000`. |
| `CELERY_WORKER_CONCURRENCY` | No | `scripts/run_local.sh` | Celery worker concurrency; defaults to `1`. |
| `APP_MODULE` | No | `scripts/run_local.sh` | Optional Uvicorn import target override. Otherwise the script detects root `app.py` first. |

The API and worker load `.env` themselves, while the shell runner also sources it so API host/port and concurrency are available to the script. `main.py` relies on the imported worker module to load `.env`.

## 5. Setup and running

### Prerequisites

- Linux/Bash environment (the helper is a Bash script).
- Python 3.10+ and pip; create and activate a virtual environment.
- Docker engine running and accessible to the current user.
- Ports `5672`, `15672`, and `6379` available for RabbitMQ/management UI/Redis, and the selected API port (default `2000`) available.
- The local model files, approximately 2.3 GB for `model.safetensors`.
- Enough additional disk space for dependencies, logs, and retained uploaded audio.

Install the requirements from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create/configure `.env` in the root. Do not use the tracked local `.env` as a template for an external handoff. The required model and broker/backend settings are described above; use values appropriate for the receiving environment.

### Start the complete local stack

```bash
chmod +x scripts/run_local.sh
./scripts/run_local.sh
```

The script starts disposable Docker containers named `rabbitmq_local` and `redis_local`, then the worker and API. It uses `--reload` for Uvicorn, so this is a development convenience, not a production process manager. Stop it with Ctrl+C. Be aware it removes any existing containers with those exact names before launching replacements.

Default local URLs:

- API: `http://localhost:2000`
- Swagger UI: `http://localhost:2000/docs`
- ReDoc: `http://localhost:2000/redoc`
- RabbitMQ management UI: `http://localhost:15672`

### Start processes manually

When RabbitMQ and Redis are already running and environment variables are configured:

```bash
celery -A task_queue.worker.celery_app worker --loglevel=info --concurrency=1
```

In another terminal:

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 2000
```

Run from the repository root so Python imports resolve and the relative log path points to the existing `logs/` directory.

### Batch test driver

Put supported audio files into `audio_test_data/` and run:

```bash
python main.py
```

This does not start the broker, backend, worker, or API. Those services must already be running. It submits every top-level `.wav`, `.mp3`, and `.m4a` file it finds and polls each task until success, failure, or revocation. It exits with status 1 if it finds no supported files.

## 6. API usage

Submit an audio file:

```bash
curl -X POST \
  -F "file=@/path/to/audio.wav" \
  http://localhost:2000/transcribe/
```

The response contains a `task_id`; use it to poll:

```bash
curl http://localhost:2000/result/<task_id>
```

A successful result has a `result` object containing `status` and the decoded `text`. During processing, the result endpoint exposes a `step`. Failures are reported as a generic API error; the detailed exception is available in worker logs. The API has no task ownership/authentication check, so do not expose it to untrusted networks in its current form.

## 7. Dependencies and model notes

`requirements.txt` currently pins:

- `celery==5.6.3`
- `fastapi==0.136.3`
- `python-dotenv==1.1.0`
- `python-multipart==0.0.20`
- `redis==8.1.0`
- `torch==2.9.1`
- `torchaudio==2.9.1`
- `transformers==5.12.0`
- `uvicorn==0.34.2`

These are the contents observed in the working tree, and the file was already modified before this handoff was created. Confirm platform/Python compatibility, especially PyTorch and torchaudio wheel availability, before setting up a new machine. The optional `wheelhouse/README.md` command downloads packages using the CUDA 12.6 PyTorch index; it is not automatically used by the normal install command.

The model configuration identifies a Wav2Vec2-BERT CTC architecture. The processor configuration targets 16 kHz audio, and the model is loaded exclusively from the local directory. CUDA is opportunistic: the code checks whether CUDA is available but does not install or configure a CUDA-enabled PyTorch build for the host.

## 8. Logging, state, and operational caveats

- The root logger writes INFO-and-higher events to stdout and `logs/app.log`; records include the service/logger name, source line, and timestamp.
- API task errors are intentionally returned generically to clients; detailed errors are in logs.
- Successful uploads remain on disk. Add a carefully designed retention/cleanup policy before sustained use; do not delete files while tasks may still be processing them.
- RabbitMQ and Redis in the helper use ephemeral containers (`--rm`) and default container settings. They are for local development, not durable production infrastructure.
- The helper exposes RabbitMQ, RabbitMQ management, and Redis ports on the host. Review network exposure and credentials before use outside a trusted local machine.
- `GET /health` only confirms that the API handler responds; it does not prove that the broker, backend, model, or worker is ready.
- CPU inference can be slow. The helper uses worker concurrency 1 by default; increasing concurrency may multiply model memory usage because each worker process loads its own model.
- The model path must be accessible to every worker process. If the task queue is moved to separate hosts, local absolute paths and uploads must be replaced with shared storage or another transfer mechanism.
- There is no audio duration/chunking strategy in the inference code. Long recordings may use substantial memory or exceed practical model context limits.
- Extension validation is not file-content validation. Consider hardened upload handling, authentication, rate limiting, storage quotas, and cleanup before production use.
- Speaker diarization, speaker labels, timestamps, word segmentation, and confidence reporting are not implemented.

## 9. Git and handoff hygiene

The inspected checkout already had `requirements.txt` modified before this documentation change. Do not discard or overwrite that change without coordinating with its owner.

Several local/runtime items are ignored or may be absent from a fresh clone:

- `audio_test_data/` recordings
- generated `__pycache__` bytecode
- virtual environments and temporary upload data
- `wheelhouse/` downloaded package artifacts
- log files
- `not_to_stage/`

The model weights and `.env` are currently tracked despite matching ignore rules (`*model.safetensors` and local-secret guidance in `.gitignore`). Ignore patterns only prevent new untracked files from being added; they do not remove files already in Git. Before sharing this repository, review its history and distribution policy for the large model and tracked environment file. Do not put secret values, private recordings, or access tokens in this handoff.

## 10. Suggested next steps for maintainers

1. Remove the real `.env` from version control/history as appropriate, rotate any credentials it contains, and add a placeholder-only `.env.example`.
2. Decide whether the large fine-tuned model should be stored in Git, Git LFS, or an artifact/model registry; document a reproducible retrieval process if it is removed.
3. Add focused tests for upload validation/size limits, task-state response mapping, and preprocessing behavior.
4. Add upload retention and error handling policies, plus API authentication before non-local exposure.
5. Decide whether the product requires diarization. If yes, design and integrate a diarization pipeline and response schema; the current CTC transcription path alone cannot provide speaker identity.
6. Confirm dependency pins against the target Python and operating system, and document supported installation variants (CPU/CUDA).
