# ASR with Diarization — changelog

## Deploy
### 2026-12-03 — feat(deploy): add automated Docker deployment script(v0.5.0)

- **Deployment Automation:** Added scripts/deploy.sh to automate the complete deployment workflow, including dependency preparation, Docker image building, exporting, and transferring the image to the remote server.
- **Deployment Validation & Cleanup:** Added deployment stage tracking, error handling, remote service recreation, smoke test execution, and automatic cleanup of temporary files and image archives.


## Testing
### 2026-12-01 — fix(docker): complete smoke test image configuration(v0.4.1)

- **Docker Configuration:** Fixed several minor oversights and missing details in the Docker and deployment configuration that affected the completeness and reliability of the smoke testing setup.
- **Versioning:** Corrected the image version in .env, which had not been updated from 0.3.0 to 0.4.0 in the previous release.

### 2026-11-29 — test(smoke): add ASR, task queue, and API smoke tests (v0.4.0)

- **Smoke Tests:** Added automated smoke tests for ASR model loading and transcription, RabbitMQ and Redis connectivity, Celery task execution, and FastAPI endpoints.
- **Documentation:** Added test documentation covering the testing structure, execution instructions, and configuration.


## Dockerize Service
### 2026-11-28 — feat(docker): containerize ASR service (v0.3.0)

- **Docker:** Containerized the application and its dependencies using Docker. Added Docker Compose to orchestrate the API, Worker, RabbitMQ, and Redis services.
- **Documentation:** Updated the main README and introduced a `documents/` directory for more detailed technical documentation, including Wheelhouse information and deployment handoff instructions.
- **Cleanup:** Removed the automation scripts previously used to set up and run the application, as Docker Compose now handles these tasks.


## Implement FastAPI REST API and Local Automation
### 2026-11-22 — feat(api): add FastAPI service and automation scripts (v0.2.0)

- **REST API Development:** Implemented FastAPI service with `/transcribe/` and `/result/{task_id}` endpoints, secure UUID-based file upload handling, and integration with the existing Celery task queue.
- **Automation Scripts:** Added a scripts directory to simplify and automate project setup and execution. The scripts provide a convenient way to launch the application and its dependencies with minimal manual intervention.
- **Documentation:** Added project README for company handoff (setup, API, known issues)


## Implement Asynchronous Task Processing with Celery
### 2026-11-15 — feat(task-queue): add asynchronous task processing (v0.1.0)

- **Task Queue:** Integrated Celery with RabbitMQ and Redis for asynchronous task queuing and parallel audio processing.  
- **Task Management:** Added worker and manager components for audio processing, task submission, progress tracking, and result retrieval.


## Build Base ASR Inference Pipeline
### 2026-10-21 — feat(asr): add base ASRModel inference class (v0.0.1)

- **Model Initialization:** Base `ASRModel` via `transformers` (`AutoModelForCTC`, `AutoProcessor`)
- **Automated Preprocessing:** `torchaudio` mono + resample to model sample rate
- **Inference:** `torch.no_grad()` + CTC greedy decode to text
