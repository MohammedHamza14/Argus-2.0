"""
Asynchronous and background task execution for CCTV video processing.
Integrates with Celery & Redis, with intelligent fallback to a background thread
if Celery worker / Redis broker is not currently running.
"""
import os
import threading
import logging
from celery import shared_task
from .orchestrator import VideoProcessingOrchestrator

logger = logging.getLogger(__name__)

@shared_task(bind=True, name="process_cctv_video")
def process_cctv_video_task(self, video_id: str):
    """
    Celery task that executes video processing pipeline.
    """
    logger.info(f"Celery worker received video processing task for: {video_id}")
    orchestrator = VideoProcessingOrchestrator(video_id=video_id)
    return orchestrator.run()

def execute_in_thread(video_id: str):
    """
    Direct background thread runner used when Celery / Redis is not active.
    """
    logger.info(f"Starting background processing thread for video: {video_id}")
    try:
        orchestrator = VideoProcessingOrchestrator(video_id=video_id)
        orchestrator.run()
    except Exception as e:
        logger.error(f"Error in background processing thread for {video_id}: {e}")

def trigger_video_processing(video_id: str) -> str:
    """
    Dispatches video processing to Celery if available, or falls back to background thread.
    Returns: 'celery' or 'thread'
    """
    # Check if Celery is usable
    try:
        from celery import current_app
        # Attempt to queue task via Celery
        res = process_cctv_video_task.delay(str(video_id))
        logger.info(f"Dispatched video {video_id} to Celery worker (Task ID: {res.id})")
        return 'celery'
    except Exception as e:
        logger.warning(f"Could not dispatch via Celery ({e}). Executing in dedicated background thread.")
        th = threading.Thread(target=execute_in_thread, args=(str(video_id),), daemon=True)
        th.start()
        return 'thread'
