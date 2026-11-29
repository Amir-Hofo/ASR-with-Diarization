# tests/smoke/test_asr_smoke.py

import os
from pathlib import Path
from asr_model.asr_inference import ASRModel


BASE_DIR= Path(__file__).resolve().parents[2]
AUDIO_PATH= BASE_DIR / "tests" / "data" / "salam.m4a"
MODEL_DIR= Path(os.getenv("ASR_MODEL_DIR", "asr_model/model_files"))

if not MODEL_DIR.is_absolute():
    MODEL_DIR= BASE_DIR / MODEL_DIR

MODEL_FILE= MODEL_DIR / "model.safetensors"


def test_model_file_exists():
    assert MODEL_FILE.is_file(), f"Model file not found: {MODEL_FILE}"


def test_model_loading():
    model= ASRModel()
    assert model is not None


def test_audio_transcription():
    assert AUDIO_PATH.is_file(), f"Test audio not found: {AUDIO_PATH}"

    model= ASRModel()
    result= model.transcribe(str(AUDIO_PATH))

    assert isinstance(result, str)
    assert result.strip() != ""
