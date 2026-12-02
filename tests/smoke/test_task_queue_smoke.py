# test/smoke/test_task_queue_smoke.py

import os
import shutil
import time
import uuid
from pathlib import Path
from dotenv import load_dotenv
from celery import states
from celery.result import AsyncResult
from task_queue.manager import TaskManager
from task_queue.worker import celery_app


BASE_DIR= Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")
AUDIO_PATH= BASE_DIR / "tests" / "data" / "salam.m4a"
UPLOAD_DIR= Path("/app/uploads")
TASK_TIMEOUT= int(os.getenv("TEST_TASK_TIMEOUT", "300"))


def test_rabbitmq_connection():
    with celery_app.connection_for_write() as connection:
        connection.ensure_connection(max_retries= 3)

def test_redis_connection():
    with celery_app.backend.client as client:
        assert client.ping() is True

def test_celery_connection():
    assert celery_app.backend is not None
    
    with celery_app.connection_for_read() as connection:
        connection.ensure_connection(max_retries=3)
        assert connection.connected

def test_task_submission_and_execution():
    assert AUDIO_PATH.is_file(), f"Test audio not found: {AUDIO_PATH}"
    assert UPLOAD_DIR.is_dir(), f"Upload directory not found: {UPLOAD_DIR}"

    audio_copy= UPLOAD_DIR / f"smoke_{uuid.uuid4().hex}.m4a"
    shutil.copy2(AUDIO_PATH, audio_copy)

    manager= TaskManager()

    try:
        task_id= manager.submit_task(str(audio_copy))
        assert task_id

        result= AsyncResult(task_id, app= celery_app)
        deadline= time.monotonic() + TASK_TIMEOUT

        while not result.ready() and time.monotonic() < deadline:
            time.sleep(2)

        assert result.ready(), f"Task timed out: {task_id}"
        assert result.state == states.SUCCESS, (
            f"Task failed: {result.result}"
        )

        task_result= manager.get_task_result(task_id)

        assert isinstance(task_result, dict)
        assert task_result.get("status") == "success"
        assert isinstance(task_result.get("text"), str)
        assert task_result["text"].strip() != ""

    finally:
        if audio_copy.exists():
            audio_copy.unlink()