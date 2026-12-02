# app.py

from library.packages import *
from logs.logging_config import setup_logging
from task_queue.manager import TaskManager


def _resolve_project_root() -> Path:
    """Resolve repository root whether app.py is at root or one level deeper."""
    current_dir = Path(__file__).resolve().parent
    if (current_dir / "task_queue").is_dir():
        return current_dir
    return current_dir.parent


# -------------------------------------------------
# Path & Environment Setup (before importing Celery/TaskManager)
# -------------------------------------------------
BASE_DIR= _resolve_project_root()
load_dotenv(BASE_DIR / ".env")

UPLOAD_DIR= Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads"))).resolve()
UPLOAD_DIR.mkdir(parents= True, exist_ok= True)

DOCKER_SERVICE_TITLE= os.getenv("DOCKER_SERVICE_TITLE", "ASR API")
DOCKER_SERVICE_VERSION= os.getenv("DOCKER_SERVICE_VERSION")
ALLOWED_EXTENSIONS= {".wav", ".mp3", ".m4a"}
MAX_UPLOAD_SIZE_MB= int(os.getenv("MAX_UPLOAD_SIZE_MB", "100"))
MAX_UPLOAD_SIZE_BYTES= MAX_UPLOAD_SIZE_MB * 1024 * 1024
CHUNK_SIZE= 1024 * 1024  # 1 MB

setup_logging()
logger= logging.getLogger(__name__)

# -------------------------------------------------
# FastAPI App
# -------------------------------------------------
app= FastAPI(
    title= DOCKER_SERVICE_TITLE,
    description= "Persian Automatic Speech Recognition with async task processing",
    version= DOCKER_SERVICE_VERSION,
)

manager= TaskManager()


@app.get("/")
def root():
    return {
        "service": DOCKER_SERVICE_TITLE,
        "status": "running",
        "endpoints": {
            "transcribe": "POST /transcribe/",
            "result": "GET /result/{task_id}",
            "health": "GET /health",
        },
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/transcribe/", status_code= 202)
def transcribe(file: UploadFile = File(...)):
    save_path: Path | None = None

    try:
        if not file.filename:
            raise HTTPException(
                status_code= 400,
                detail= "Filename is missing.",
            )

        file_ext= Path(file.filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code= 400,
                detail= (
                    "Unsupported file type. "
                    f"Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
                ),
            )

        unique_name= f"{uuid.uuid4().hex}{file_ext}"
        save_path= UPLOAD_DIR / unique_name

        # Stream upload to disk in chunks to avoid loading the full file into RAM
        total_bytes= 0
        with open(save_path, "wb") as out_file:
            while chunk := file.file.read(CHUNK_SIZE):
                total_bytes += len(chunk)
                if total_bytes > MAX_UPLOAD_SIZE_BYTES:
                    raise HTTPException(
                        status_code= 413,
                        detail= f"File exceeds maximum allowed size of {MAX_UPLOAD_SIZE_MB} MB.",
                    )
                out_file.write(chunk)

        if total_bytes == 0:
            raise HTTPException(
                status_code= 400,
                detail= "Uploaded file is empty.",
            )

        logger.info(
            "File saved: %s | Original: %s | Size: %.2f MB",
            unique_name,
            file.filename,
            total_bytes / (1024 * 1024),
        )

        # Submit task to Celery
        task_id= manager.submit_task(str(save_path))
        logger.info("Task submitted | Task ID: %s | File: %s", task_id, unique_name)

        return {
            "task_id": task_id,
            "filename": file.filename,
            "status": "queued",
            "message": "Transcription task submitted successfully",
        }

    except HTTPException:
        if save_path and save_path.exists():
            save_path.unlink(missing_ok= True)
        raise

    except Exception:
        if save_path and save_path.exists():
            save_path.unlink(missing_ok= True)

        logger.exception("Failed to process upload: %s", file.filename)
        raise HTTPException(
            status_code= 500,
            detail= "Failed to submit transcription task",
        )

    finally:
        file.file.close()


STATE_MESSAGES= {
    "PENDING": "Task is waiting to be processed",
    "PROGRESS": "Task is in progress",
    "SUCCESS": "Transcription completed successfully",
    "FAILURE": "Transcription task failed",
    "REVOKED": "Task was revoked",
}

@app.get("/result/{task_id}")
def get_result(task_id: str):
    try:
        task_status= manager.get_task_status(task_id)
        state= task_status["state"]

        response= {
            "task_id": task_id,
            "state": state,
            "message": STATE_MESSAGES.get(state, f"Unknown state: {state}"),
        }

        if state == "PROGRESS":
            response["step"] = task_status["step"]
        elif state == "SUCCESS":
            response["result"] = task_status["result"]
        elif state == "FAILURE":
            logger.error("Task %s failed: %s", task_id, task_status["error"])
            response["error"] = "Processing error"

        return response

    except Exception:
        logger.exception("Error fetching result for task %s", task_id)
        raise HTTPException(
            status_code= 500,
            detail= "Failed to retrieve task status",
        )