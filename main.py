from library.packages import *
from logs.logging_config import setup_logging

from asr_model.asr_inference import ASRModel

setup_logging()
logger= logging.getLogger(__name__)

env_path= os.path.join(os.path.dirname(__file__), '.', '.env')
load_dotenv(env_path)
ASR_MODEL_DIR= os.getenv("ASR_MODEL_DIR")


if __name__ == "__main__":
    AUDIO_TEST_PATH= "./audio_test_data/voice2.m4a"
    recognizer= ASRModel(ASR_MODEL_DIR)
    text= recognizer.transcribe(AUDIO_TEST_PATH)
    logger.info(f"\n[Transcription]: {text}", extra= {"service": "main_service"})