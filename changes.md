# ASR with Diarization — changelog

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
