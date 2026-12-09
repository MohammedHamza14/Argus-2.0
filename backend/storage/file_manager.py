"""
Storage and file management utilities for CCTV processing system.
Maintains separated directories for originals, temp chunks, clips, and summaries.
"""
import os
import shutil
from pathlib import Path
from django.conf import settings

def get_media_dir(subfolder: str) -> Path:
    """Return Path to a subfolder inside MEDIA_ROOT and ensure it exists."""
    path = Path(settings.MEDIA_ROOT) / subfolder
    path.mkdir(parents=True, exist_ok=True)
    return path

def get_original_path(filename: str) -> Path:
    return get_media_dir('originals') / filename

def get_summary_path(filename: str) -> Path:
    return get_media_dir('summaries') / filename

def get_temp_dir_for_video(video_id: str) -> Path:
    """Creates a temporary workspace directory for a specific video processing job."""
    temp_dir = get_media_dir('temp') / str(video_id)
    temp_dir.mkdir(parents=True, exist_ok=True)
    return temp_dir

def get_clips_dir_for_video(video_id: str) -> Path:
    """Creates a directory for extracted clips for a specific video processing job."""
    clips_dir = get_media_dir('clips') / str(video_id)
    clips_dir.mkdir(parents=True, exist_ok=True)
    return clips_dir

def cleanup_job_storage(video_id: str):
    """Safely removes temporary files and intermediate clips for a completed or failed job."""
    temp_dir = Path(settings.MEDIA_ROOT) / 'temp' / str(video_id)
    clips_dir = Path(settings.MEDIA_ROOT) / 'clips' / str(video_id)

    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)
    if clips_dir.exists():
        shutil.rmtree(clips_dir, ignore_errors=True)

def check_disk_space(required_mb: int = 100) -> bool:
    """Checks if sufficient free disk space exists (default at least 100 MB)."""
    try:
        usage = shutil.disk_usage(settings.MEDIA_ROOT)
        free_mb = usage.free / (1024 * 1024)
        return free_mb >= required_mb
    except Exception:
        return True
