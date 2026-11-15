from library.packages import *
from logs.logging_config import setup_logging
from task_queue.manager import TaskManager

setup_logging()
logger= logging.getLogger(__name__)

AUDIO_DIR= Path(__file__).resolve().parent / "audio_test_data"
AUDIO_FILES= [
    file
    for file in AUDIO_DIR.iterdir()
    if file.is_file() and file.suffix.lower() in {".m4a", ".wav", ".mp3"}
]


manager= TaskManager()


def submit_tasks():
    tasks = {}

    logger.info("========== SUBMITTING TASKS ==========")

    for audio_path in AUDIO_FILES:

        if not audio_path.is_file():
            logger.warning(f"File not found: {audio_path}")
            continue

        task_id = manager.submit_task(str(audio_path.resolve()))

        tasks[task_id] = {
            "file": audio_path.name,
            "last_state": None
        }

        logger.info(
            f"Task submitted: {audio_path.name} | Task ID: {task_id}"
        )

    return tasks


def monitor_tasks(tasks):
    logger.info("========== MONITORING TASKS ==========")

    completed = set()

    while len(completed) < len(tasks):

        for task_id, task_info in tasks.items():

            if task_id in completed:
                continue

            task_status = manager.get_task_status(task_id)

            state = task_status["state"]

            if state != task_info["last_state"]:
                logger.info(
                    f"[{task_info['file']}] State: {state}"
                )

                task_info["last_state"] = state

            if state == "PROGRESS":
                progress = task_status["info"] or {}
                logger.info(
                    f"Progress: {progress.get('step', 'Processing...')}"
                )

            elif state == "SUCCESS":
                result = manager.get_task_result(task_id)

                logger.info(
                    f"[SUCCESS] {task_info['file']} | Result: {result}"
                )

                completed.add(task_id)

            elif state == "FAILURE":
                error = manager.get_task_result(task_id)

                logger.error(
                    f"[FAILED] {task_info['file']} | Error: {error}"
                )

                completed.add(task_id)

            elif state == "REVOKED":
                logger.warning(
                    f"[REVOKED] {task_info['file']}"
                )

                completed.add(task_id)

        if len(completed) < len(tasks):
            time.sleep(1)

    logger.info("========== ALL TASKS COMPLETED ==========")


if __name__ == "__main__":

    start_time = time.time()

    tasks = submit_tasks()

    if not tasks:
        logger.warning("No valid audio files found.")
        raise SystemExit(1)

    monitor_tasks(tasks)

    elapsed = time.time() - start_time

    logger.info(f"Total elapsed time: {elapsed:.2f} seconds")
