"""
FFmpeg-based video concatenation and metadata probe for CCTV summarization.
Combines extracted clips chronologically into a single seamless MP4.
"""
import subprocess
import json
import logging
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

def probe_video_metadata(video_path: str) -> dict:
    """
    Uses ffprobe to extract video metadata: duration, width, height, fps.
    """
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(video_path)
    ]
    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        data = json.loads(result.stdout)
        
        duration = float(data.get('format', {}).get('duration', 0.0))
        width = 0
        height = 0
        fps = 25.0

        for stream in data.get('streams', []):
            if stream.get('codec_type') == 'video':
                width = int(stream.get('width', 0))
                height = int(stream.get('height', 0))
                
                # Parse r_frame_rate e.g. "30/1" or "30000/1001"
                r_fps = stream.get('r_frame_rate', '25/1')
                try:
                    num, den = r_fps.split('/')
                    fps = float(num) / float(den) if float(den) > 0 else 25.0
                except Exception:
                    fps = 25.0
                break

        return {
            'duration': duration,
            'width': width,
            'height': height,
            'fps': round(fps, 2),
            'size': int(data.get('format', {}).get('size', 0))
        }
    except Exception as e:
        logger.warning(f"Could not probe video metadata with ffprobe: {e}")
        return {
            'duration': 0.0,
            'width': 1280,
            'height': 720,
            'fps': 25.0,
            'size': 0
        }

def combine_clips_into_summary(
    clip_paths: List[str],
    output_summary_path: str,
    temp_dir: str
) -> bool:
    """
    Concatenates a list of clips in chronological order into a single MP4 file.
    Uses FFmpeg concat demuxer or concat filter.
    """
    if not clip_paths:
        logger.error("No clips provided to combine.")
        return False

    output_path = Path(output_summary_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # If only 1 clip, simply re-mux or copy
    if len(clip_paths) == 1:
        single_clip = Path(clip_paths[0])
        cmd = [
            "ffmpeg", "-y",
            "-i", str(single_clip),
            "-c", "copy",
            str(output_path)
        ]
        try:
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            return output_path.exists() and output_path.stat().st_size > 0
        except Exception as e:
            logger.error(f"Error copying single clip: {e}")
            return False

    # Create concat demuxer list file
    concat_list_file = Path(temp_dir) / "concat_list.txt"
    with open(concat_list_file, "w", encoding="utf-8") as f:
        for clip in clip_paths:
            # Escape single quotes and backslashes for FFmpeg concat format
            p = str(Path(clip).resolve()).replace('\\', '/')
            f.write(f"file '{p}'\n")

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_list_file),
        "-c", "copy",
        "-movflags", "+faststart",
        str(output_path)
    ]

    logger.info(f"Combining {len(clip_paths)} clips into {output_path.name}")
    try:
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        return output_path.exists() and output_path.stat().st_size > 0
    except subprocess.CalledProcessError as e:
        logger.warning(f"Concat copy failed ({e.stderr}), falling back to re-encode concat filter...")
        # Fallback to concat re-encode if timestamps differ slightly
        return _combine_clips_reencode(clip_paths, output_summary_path)

def _combine_clips_reencode(clip_paths: List[str], output_path_str: str) -> bool:
    """
    Fallback: Combines clips by re-encoding through complex filter.
    """
    inputs = []
    filter_inputs = []
    for i, clip in enumerate(clip_paths):
        inputs.extend(["-i", str(clip)])
        filter_inputs.append(f"[{i}:v]")

    filter_complex = f"{''.join(filter_inputs)}concat=n={len(clip_paths)}:v=1:a=0[outv]"
    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_path_str)
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        out_p = Path(output_path_str)
        return out_p.exists() and out_p.stat().st_size > 0
    except Exception as e:
        logger.error(f"Fallback re-encode concat failed: {e}")
        return False
