# ASR with Diarization

An asynchronous Persian automatic speech recognition (ASR) service built
with FastAPI, Celery, RabbitMQ, Redis, PyTorch, and Transformers.

The project currently provides end-to-end audio transcription. Speaker
diarization is named in the repository title, but no speaker-separation
or speaker-labeling implementation is present yet.

## Features

-   Upload WAV, MP3, or M4A audio through a REST API.
-   Process audio asynchronously using Celery workers.
-   Use RabbitMQ as the task broker and Redis as the result backend.
-   Run a local fine-tuned Wav2Vec2-BERT CTC model without downloading
    model weights at runtime.
-   Automatically resample audio to 16 kHz and convert stereo audio to
    mono.
-   Track task progress and retrieve transcription results through API
    endpoints.
-   Run the application and its dependencies as separate Docker
    containers.
-   Optionally use CUDA when a compatible NVIDIA GPU environment is
    available.

## Architecture

``` text
                         Client
                            |
                            | POST /transcribe/
                            v
                       FastAPI API
                            |
                            | Submit task
                            v
                         RabbitMQ
                            |
                            v
                      Celery Worker
                            |
                            v
                   Local ASR Model Inference
                            |
                            v
                     Redis Result Backend
                            ^
                            |
                            | GET /result/{task_id}
                            |
                          Client
```

### Docker Services

The application consists of four independent services managed by Docker
Compose:

  -----------------------------------------------------------------------
  Service                             Purpose
  ----------------------------------- -----------------------------------
  `api`                               FastAPI application for upload
                                      handling and task management

  `worker`                            Celery worker responsible for audio
                                      processing and ASR inference

  `rabbitmq`                          Message broker for asynchronous
                                      task distribution

  `redis`                             Result backend for storing task
                                      states and results
  -----------------------------------------------------------------------

The API and Worker run in separate containers using the same Docker
image. This separation allows the API to continue accepting requests
while long-running transcription tasks are processed by the Worker. A
Worker failure does not necessarily make the API unavailable.

### Main Components

  -----------------------------------------------------------------------
  Path                                Purpose
  ----------------------------------- -----------------------------------
  `app.py`                            FastAPI application, upload
                                      validation, and task-status
                                      endpoints

  `main.py`                           Local batch runner for files in
                                      `audio_test_data/`

  `task_queue/manager.py`             Celery task submission and
                                      status/result retrieval

  `task_queue/worker.py`              Celery worker and lazy ASR model
                                      initialization

  `asr_model/asr_inference.py`        Audio preprocessing and CTC
                                      inference

  `asr_model/model_files/`            Local fine-tuned Wav2Vec2-BERT
                                      model configuration and files

  `docker-compose.yml`                Docker service orchestration and
                                      runtime configuration

  `Dockerfile`                        Application image definition

  `documents/`                        Additional technical documentation
                                      and deployment instructions

  `logs/`                             Application logs
  -----------------------------------------------------------------------

## Model

The bundled model is based on Facebook Wav2Vec2-BERT 2.0 and uses
`AutoModelForCTC` for Persian speech recognition.

The following files are required in `ASR_MODEL_DIR`:

  -----------------------------------------------------------------------
  File                                Description
  ----------------------------------- -----------------------------------
  `model.safetensors`                 Fine-tuned model weights

  `config.json`                       Model architecture configuration

  `preprocessor_config.json`          Audio feature and 16 kHz sampling
                                      configuration

  `vocab.json`                        Persian CTC vocabulary mapping
  -----------------------------------------------------------------------

The model is loaded with `local_files_only=True`, so all required model
files must already exist on disk.

The large `model.safetensors` file is excluded from the Docker image and
mounted into the Worker container as a read-only volume at runtime.

## Requirements

-   Linux environment
-   Docker Engine
-   Docker Compose
-   Approximately 2.3 GB of disk space for model weights
-   Additional disk space for Docker images, dependencies, and uploaded
    audio
-   Optional: NVIDIA GPU and compatible NVIDIA Container Toolkit
    configuration for GPU inference

Python dependencies are listed in `requirements.txt` and installed
during the Docker image build.

The project also uses local Debian packages and Python wheels to support
offline image builds. See the `documents/` directory for additional
information about the Wheelhouse and deployment process.

## Installation and Setup

### 1. Clone the repository

``` bash
git clone https://github.com/Amir-Hofo/ASR-with-Diarization.git
cd ASR-with-Diarization
```

### 2. Prepare model weights

Make sure the required model files are available in:

``` text
asr_model/model_files/
```

In particular, `model.safetensors` must exist at:

``` text
asr_model/model_files/model.safetensors
```

This file is mounted into the Worker container when the application
starts.

### 3. Configure environment variables

Create a `.env` file in the repository root and configure the required
application and service settings.

The configuration includes:

-   API port
-   RabbitMQ credentials and host port
-   Redis host port and database
-   Celery worker concurrency

The default internal service addresses are configured through Docker
Compose. The API and Worker communicate with RabbitMQ and Redis using
their Compose service names.

### 4. Build the Docker image

Build the application image:

``` bash
docker build -t asr-amirhofo-service:0.3.0 .
```

The build uses the local `wheelhouse/` and `debian_packages/`
directories to install dependencies without requiring internet access.

### 5. Start the services

``` bash
docker compose up -d
```

Check the running containers:

``` bash
docker compose ps
```

View service logs:

``` bash
docker compose logs -f
```

Stop and remove the containers:

``` bash
docker compose down
```

## API

The API is available on port `2000` by default.

### API Documentation

-   Swagger UI: `http://localhost:2000/docs`
-   ReDoc: `http://localhost:2000/redoc`

### Check Service Health

``` bash
curl http://localhost:2000/health
```

Response:

``` json
{
  "status": "ok"
}
```

### Submit Audio

``` bash
curl -X POST \
  -F "file=@/path/to/audio.wav" \
  http://localhost:2000/transcribe/
```

Response:

``` json
{
  "task_id": "<celery-task-id>",
  "filename": "audio.wav",
  "status": "queued",
  "message": "Transcription task submitted successfully"
}
```

Supported extensions are `.wav`, `.mp3`, and `.m4a`. The default upload
limit is 100 MB and can be changed using `MAX_UPLOAD_SIZE_MB`.

### Retrieve Task Status

``` bash
curl http://localhost:2000/result/<celery-task-id>
```

Possible states include:

-   `PENDING`: The task is waiting to be processed.
-   `PROGRESS`: The model is loading or audio transcription is in
    progress.
-   `SUCCESS`: Transcription completed; the response contains `result`.
-   `FAILURE`: Processing failed; the response contains a generic error.
-   `REVOKED`: The task was revoked.

Example success response:

``` json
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

## Logs

Application logs are stored in:

``` text
logs/app.log
```

Logs are also available through Docker Compose:

``` bash
docker compose logs -f api
docker compose logs -f worker
```

Both API and Worker activity are logged, including task IDs and worker
progress.

## Current Limitations

-   No actual speaker diarization or speaker-attribution model is
    implemented.
-   The inference path returns plain CTC text with no timestamps or
    word-level output.
-   Audio longer than the model's practical context may require
    additional chunking.
-   Uploaded files are retained on disk because periodic cleanup is not
    currently implemented.

## Additional Documentation

The `documents/` directory contains supplementary technical
documentation, including:

-   Wheelhouse structure and offline dependency installation.
-   Docker image preparation and deployment handoff instructions.

For version history and project changes, see [changes.md](changes.md).
