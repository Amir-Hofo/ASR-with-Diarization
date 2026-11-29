# tests/smoke/test_api_smoke.py

import os
import time
from pathlib import Path
import requests
import pytest
from dotenv import load_dotenv


BASE_DIR= Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

AUDIO_PATH= BASE_DIR / "tests" / "data" / "salam.m4a"
API_PORT= int(os.getenv("DOCKER_API_PORT", "2000"))
DOCKER_SERVICE_TITLE= os.getenv("DOCKER_SERVICE_TITLE", "ASR API")
API_URL= f"http://localhost:{API_PORT}"
TASK_TIMEOUT= int(os.getenv("TEST_TASK_TIMEOUT", "300"))


def test_root_endpoint():
    response= requests.get(f"{API_URL}/")

    assert response.status_code == 200
    data= response.json()

    assert data["service"] == DOCKER_SERVICE_TITLE
    assert data["status"] == "running"


def test_health_endpoint():
    response= requests.get(f"{API_URL}/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.fixture(scope= "module")
def submitted_task():
    assert AUDIO_PATH.is_file(), f"Test audio not found: {AUDIO_PATH}"

    with AUDIO_PATH.open("rb") as audio_file:
        response = requests.post(
            f"{API_URL}/transcribe/",
            files={"file": (AUDIO_PATH.name, audio_file, "audio/mp4")},
        )

    assert response.status_code == 202

    data= response.json()
    assert data["task_id"]
    assert data["filename"] == AUDIO_PATH.name
    assert data["status"] == "queued"

    return data["task_id"]


def test_transcribe_endpoint(submitted_task):
    assert submitted_task


def test_result_endpoint():
    task_id= submitted_task
    deadline= time.monotonic() + TASK_TIMEOUT

    while time.monotonic() < deadline:
        response= requests.get(f"{API_URL}/result/{task_id}")
        assert response.status_code == 200

        data= response.json()

        if data["state"] == "SUCCESS":
            result= data["result"]
            assert result["status"] == "success"
            assert isinstance(result["text"], str)
            assert result["text"].strip() != ""
            return

        assert data["state"] != "FAILURE", f"Task failed: {data}"
        time.sleep(2)

    raise AssertionError(f"Task timed out: {task_id}")