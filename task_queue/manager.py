# task_queue/manager.py

from library.packages import *
from task_queue.worker import celery_app


class TaskManager:

    def submit_task(self, audio_path: str):
        task= celery_app.send_task(
            "process_audio_task",
            args=[audio_path]
        )
        return task.id


    def get_task_status(self, task_id: str) -> dict:
        result= AsyncResult(task_id, app=celery_app)
        state= result.state
        info= result.info

        status= {
            "task_id": task_id,
            "state": state,
            "step": None,
            "result": None,
            "error": None,
        }

        if state == "PROGRESS" and isinstance(info, dict):
            status["step"] = info.get("step", "Processing...")
        elif state == "SUCCESS":
            status["result"] = info
        elif state == "FAILURE":
            status["error"] = str(info)

        return status


    def get_task_result(self, task_id: str):
        result= AsyncResult(task_id, app= celery_app)

        if result.state == "SUCCESS":
            return result.result

        elif result.state == "FAILURE":
            return result.result

        return None
