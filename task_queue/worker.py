# task_queue/worker.py

from library.packages import *
from asr_model.asr_inference import ASRModel

env_path= os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(env_path)
RABBITMQ_URL= os.getenv("CELERY_BROKER_URL")
REDIS_URL= os.getenv("CELERY_RESULT_BACKEND")
logger= logging.getLogger(__name__)

celery_app= Celery(
    "asr_worker",
    broker= RABBITMQ_URL,
    backend= REDIS_URL
)

# Lazy Initialization
recognizer= None
def get_recognizer():
    global recognizer
    if recognizer is None:
        logger.info("Initializing ASR Engine inside the worker process...", 
                    extra= {"service": "asr_worker"})
        recognizer= ASRModel()
    return recognizer


@celery_app.task(name= "process_audio_task", bind= True)
def process_audio_task(self, audio_path: str):
    try:
        start_time= time.perf_counter()
        logger.info(f"Task started | ID: {self.request.id} | "
                    f"Audio: {os.path.basename(audio_path)}",
                    extra= {"service": "asr_worker"})

        # Step 1: Notify API that the task has started and model is loading
        self.update_state(state= 'PROGRESS', 
                          meta= {'step': 'Initializing and loading ASR model...'})
        engine= get_recognizer()
        
        # Step 2: Notify API that inference (heavy processing) has started
        self.update_state(state= 'PROGRESS', 
                          meta= {'step': 'Processing audio signal and transcribing...'})
        text= engine.transcribe(audio_path)

        elapsed= time.perf_counter() - start_time
        logger.info(f"Task completed | ID: {self.request.id} | "
                    f"Duration: {elapsed:.2f}s",
                    extra= {"service": "asr_worker"}
        )

        return {"status": "success", "text": text}


    except Exception:
        logger.exception(f"Error processing audio: {audio_path}",
                         extra= {"service": "asr_worker"} )
        raise


    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)
            logger.info(f"Temporary audio file removed: {audio_path}", 
                        extra= {"service": "asr_worker"})