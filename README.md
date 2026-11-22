# ASR with Diarization

An asynchronous Persian automatic speech recognition (ASR) service built with FastAPI, Celery, RabbitMQ, Redis, PyTorch, and Transformers.

The project currently provides end-to-end audio transcription. Speaker diarization is named in the repository title, but no speaker-separation or speaker-labeling implementation is present yet.

## Features

- Upload WAV, MP3, or M4A audio through a REST API
- Process uploads asynchronously with Celery
- Use RabbitMQ as the task broker and Redis as the result backend
- Run a local Wav2Vec2-BERT CTC model without downloading model weights at runtime
- Automatically resample audio to 16 kHz and convert stereo audio to mono
- Report task progress and retrieve transcription results through API endpoints
- Run locally with a shell script that starts Redis, RabbitMQ, Celery, and FastAPI
- Optionally use CUDA when an NVIDIA GPU is available

## Architecture

```text
Client
  |
  | POST /transcribe/
  v
FastAPI -> Save upload -> Celery task -> RabbitMQ
                            |
                            v
                      Celery worker
                            |
                            v
                 Local ASR model inference
                            |
                            v
                     Redis result backend
                            ^
                            |
Client <--- GET /result/{task_id}
```

### Main components

| Path | Purpose |
| --- | --- |
| `app.py` | FastAPI application, upload validation, and task-status endpoints |
| `main.py` | Local batch runner for files in `audio_test_data/` |
| `task_queue/manager.py` | Celery task submission and status/result retrieval |
| `task_queue/worker.py` | Celery worker and lazy ASR model initialization |
| `asr_model/asr_inference.py` | Audio preprocessing and CTC inference |
| `asr_model/model_files/` | Local fine-tuned Wav2Vec2-BERT model files |
| `scripts/run_local.sh` | Starts the required Docker services, worker, and API |
| `logs/logging_config.py` | Console and file logging configuration |

## Model

The bundled model is based on Facebook Wav2Vec2-BERT 2.0 and uses `AutoModelForCTC` for Persian speech recognition.

The following files are required in `ASR_MODEL_DIR`:

| File | Description |
| --- | --- |
| `model.safetensors` | Fine-tuned model weights |
| `config.json` | Model architecture configuration |
| `preprocessor_config.json` | Audio feature and 16 kHz sampling configuration |
| `vocab.json` | Persian CTC vocabulary mapping |

The model directory is loaded with `local_files_only=True`, so the model weights must already exist on disk.

## Requirements

- Linux or another environment capable of running Bash and Docker
- Python 3.10 or newer
- Docker and Docker Compose-compatible Docker engine
- RabbitMQ and Redis (provided by the local run script)
- Approximately 2.3 GB of disk space for the model plus free space for audio uploads
- Optional: NVIDIA GPU with a PyTorch-compatible CUDA installation

Python dependencies are listed in `requirements.txt`:

```text
celery
fastapi
python-dotenv
python-multipart
redis
torch
torchaudio
transformers
uvicorn
```

## Installation

### 1. Clone and enter the repository

```bash
git clone https://github.com/Amir-Hofo/ASR-with-Diarization.git
cd ASR-with-Diarization
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the repository root:

```dotenv
ASR_MODEL_DIR=/absolute/path/to/ASR-with-Diarization/asr_model/model_files
CELERY_BROKER_URL=amqp://guest:guest@localhost:5672//
CELERY_RESULT_BACKEND=redis://localhost:6379/0
UPLOAD_DIR=/absolute/path/to/ASR-with-Diarization/uploads
MAX_UPLOAD_SIZE_MB=100
API_HOST=0.0.0.0
API_PORT=2000
CELERY_WORKER_CONCURRENCY=1
```

`ASR_MODEL_DIR` and the Celery URLs must be set. `UPLOAD_DIR` and `MAX_UPLOAD_SIZE_MB` have application defaults, while `API_HOST`, `API_PORT`, and `CELERY_WORKER_CONCURRENCY` are read by the local run script.

The repository includes its model files under `asr_model/model_files/`, including the 2.3 GB `model.safetensors` file.

## Run the Service

Make the script executable and start all services:

```bash
chmod +x scripts/run_local.sh
./scripts/run_local.sh
```

The script:

1. Removes any existing containers named `rabbitmq_local` or `redis_local`
2. Starts RabbitMQ with the management interface
3. Starts Redis
4. Starts a Celery worker
5. Starts the FastAPI server on `http://localhost:2000` by default
6. Stops the containers and worker when it receives a termination signal

Open the API documentation at:

- Swagger UI: <http://localhost:2000/docs>
- ReDoc: <http://localhost:2000/redoc>

RabbitMQ management is available at <http://localhost:15672> by default.

Press `Ctrl+C` to stop the stack.

## API

### Check service health

```bash
curl http://localhost:2000/health
```

Response:

```json
{
  "status": "ok"
}
```

### Submit audio

```bash
curl -X POST \
  -F "file=@/path/to/audio.wav" \
  http://localhost:2000/transcribe/
```

Response:

```json
{
  "task_id": "<celery-task-id>",
  "filename": "audio.wav",
  "status": "queued",
  "message": "Transcription task submitted successfully"
}
```

Supported extensions are `.wav`, `.mp3`, and `.m4a`. The default upload limit is 100 MB and can be changed with `MAX_UPLOAD_SIZE_MB`.

### Retrieve task status

```bash
curl http://localhost:2000/result/<celery-task-id>
```

Possible states include:

- `PENDING`: The task is waiting to be processed
- `PROGRESS`: The model is loading or audio transcription is in progress
- `SUCCESS`: Transcription completed; the response contains `result`
- `FAILURE`: Processing failed; the response contains a generic error
- `REVOKED`: The task was revoked

Example success response:

```json
{
  "task_id": "<celery-task-id>",
  "state": "SUCCESS",
  "message": "Transcription completed successfully",
  "result": {
    "status": "success",
    "text": "متن تشخیص داده شده"
  }
}
```

## Batch Processing

Place `.wav`, `.mp3`, or `.m4a` files in `audio_test_data/`, then run:

```bash
source .venv/bin/activate
python main.py
```

The script submits every supported file to Celery and polls Redis until all tasks finish.

## Logs

Logs are written to:

- Standard output
- `logs/app.log`

Both API and worker activity are logged, including task IDs and worker progress.

## Current Limitations

- No actual speaker diarization or speaker-attribution model is implemented
- The inference path returns plain CTC text with no timestamps or word-level output
- Audio longer than the model's practical context may require additional chunking
- Uploaded files are retained on disk because task cleanup code is currently commented out
- The local script removes Docker containers with the fixed names `rabbitmq_local` and `redis_local`
- The API exposes Redis/RabbitMQ only locally in the default configuration

## Development

Run the API without the helper script if RabbitMQ and Redis are already available:

```bash
celery -A task_queue.worker.celery_app worker --loglevel=info --concurrency=1
uvicorn app:app --reload --host 0.0.0.0 --port 2000
```

For a small set of local project changes and version history, see [changes.md](changes.md).
