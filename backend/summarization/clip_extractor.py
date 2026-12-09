"""
FFmpeg-based clip extraction with burned-in original CCTV timestamp overlays.
"""
import subprocess
import logging
from pathlib import Path
from typing import Optional
from datetime import datetime
from .timestamp_generator import build_ffmpeg_filter_chain

logger = logging.getLogger(__name__)

def extract_clip_with_timestamp(
    input_video_path: str,
    output_clip_path: str,
    start_seconds: float,
    duration_seconds: float,
    wall_clock_base: Optional[datetime] = None,
    font_size: int = 24
) -> bool:
    """
    Extracts a sub-clip from input_video_path using FFmpeg and burns in the
    original CCTV recording timestamp at the top-left corner.
    Preserves aspect ratio and high visual fidelity (CRF 21, libx264).
    """
    input_path = Path(input_video_path)
    output_path = Path(output_clip_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    filter_chain = build_ffmpeg_filter_chain(
        clip_start_seconds=start_seconds,
        wall_clock_base=wall_clock_base,
        font_size=font_size
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-ss", f"{start_seconds:.3f}",
        "-t", f"{duration_seconds:.3f}",
        "-i", str(input_path),
        "-vf", filter_chain,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "21",
        "-pix_fmt", "yuv420p",
        "-avoid_negative_ts", "make_zero",
        str(output_path)
    ]

    logger.info(f"Extracting clip: {start_seconds:.2f}s to {start_seconds + duration_seconds:.2f}s -> {output_path.name}")
    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        return output_path.exists() and output_path.stat().st_size > 0
    except subprocess.CalledProcessError as e:
        logger.error(f"FFmpeg error extracting clip: {e.stderr}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error extracting clip: {e}")
        return False
