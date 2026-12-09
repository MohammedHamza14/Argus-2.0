"""
Timestamp formatting and overlay expression generator for CCTV summarization.
Ensures the original CCTV recording timestamp is preserved and displayed accurately.
"""
import os
from typing import Optional
from pathlib import Path
from datetime import datetime, timedelta

def get_system_font_arg() -> str:
    """Returns the fontfile argument for FFmpeg drawtext based on OS."""
    candidates = [
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibri.ttf"),
        Path("C:/Windows/Fonts/segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/System/Library/Fonts/Helvetica.ttc"),
    ]
    for p in candidates:
        if p.exists():
            # FFmpeg requires colon escaped as \: on Windows
            clean_path = str(p.resolve()).replace('\\', '/').replace(':', '\\:')
            return f"fontfile='{clean_path}':"
    return ""

def format_seconds_to_timestamp(seconds: float, include_millis: bool = False) -> str:
    """
    Formats seconds float (e.g. 2723.45) into standard 'HH:MM:SS' or 'HH:MM:SS.mmm'.
    """
    total_sec = max(0.0, float(seconds))
    hours = int(total_sec // 3600)
    minutes = int((total_sec % 3600) // 60)
    secs = int(total_sec % 60)
    millis = int((total_sec - int(total_sec)) * 1000)

    if include_millis:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"

def timestamp_to_seconds(ts_str: str) -> float:
    """Parses 'HH:MM:SS' into float seconds."""
    parts = ts_str.strip().split(':')
    if len(parts) == 3:
        return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
    elif len(parts) == 2:
        return float(parts[0]) * 60 + float(parts[1])
    return float(parts[0])

def build_ffmpeg_filter_chain(
    clip_start_seconds: float,
    wall_clock_base: Optional[datetime] = None,
    font_size: int = 24,
    x: int = 30,
    y: int = 30
) -> str:
    """
    Builds the full FFmpeg video filter chain:
    1. Offsets PTS by clip_start_seconds
    2. Burns in the original CCTV timestamp OSD
    3. Resets PTS to 0 for smooth concat demuxing
    """
    font_arg = get_system_font_arg()
    offset_sec = max(0.0, float(clip_start_seconds))

    if wall_clock_base:
        start_dt = wall_clock_base + timedelta(seconds=offset_sec)
        base_epoch = int(start_dt.timestamp())
        # gmtime / localtime displays 'YYYY-MM-DD HH:MM:SS'
        drawtext = (
            f"drawtext={font_arg}text='ORIGINAL CCTV TIME\\: %{{pts\\:gmtime\\:{base_epoch}}}':"
            f"x={x}:y={y}:fontsize={font_size}:fontcolor=yellow:box=1:boxcolor=black@0.75:boxborderw=6"
        )
        return drawtext
    else:
        # Offsets PTS, draws %{pts:hms}, then resets PTS
        filter_chain = (
            f"setpts=PTS+{offset_sec:.3f}/TB,"
            f"drawtext={font_arg}text='ORIGINAL CCTV TIME\\: %{{pts\\:hms}}':"
            f"x={x}:y={y}:fontsize={font_size}:fontcolor=yellow:box=1:boxcolor=black@0.75:boxborderw=6,"
            f"setpts=PTS-STARTPTS"
        )
        return filter_chain
