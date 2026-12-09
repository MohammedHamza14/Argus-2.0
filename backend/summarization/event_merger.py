"""
Movement event merging and buffer expansion logic.
Implements the exact requirements:
- Include ~2 seconds before movement begins
- Include ~2 seconds after movement ends
- Merge events separated by <= 3 seconds
- Preserve chronological ordering
"""
from dataclasses import dataclass, asdict
from typing import List, Dict, Any
from .timestamp_generator import format_seconds_to_timestamp

@dataclass
class MovementInterval:
    start_time: float
    end_time: float
    confidence_avg: float = 0.85
    peak_moving_people: int = 1

    @property
    def duration(self) -> float:
        return max(0.0, self.end_time - self.start_time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'start_time': round(self.start_time, 2),
            'end_time': round(self.end_time, 2),
            'duration': round(self.duration, 2),
            'start_timestamp_str': format_seconds_to_timestamp(self.start_time),
            'end_timestamp_str': format_seconds_to_timestamp(self.end_time),
            'confidence_avg': round(self.confidence_avg, 3),
            'peak_moving_people': self.peak_moving_people,
        }

def expand_and_merge_events(
    raw_intervals: List[MovementInterval],
    video_duration: float,
    buffer_before: float = 2.0,
    buffer_after: float = 2.0,
    merge_gap_threshold: float = 3.0
) -> List[MovementInterval]:
    """
    Expands each movement interval by buffer_before and buffer_after,
    clamps to [0, video_duration], and merges intervals that overlap
    or are separated by <= merge_gap_threshold seconds.
    """
    if not raw_intervals:
        return []

    # Step 1: Expand with buffers and clamp within video bounds
    expanded: List[MovementInterval] = []
    for item in raw_intervals:
        start_t = max(0.0, item.start_time - buffer_before)
        end_t = min(video_duration, item.end_time + buffer_after)
        if end_t > start_t:
            expanded.append(
                MovementInterval(
                    start_time=start_t,
                    end_time=end_t,
                    confidence_avg=item.confidence_avg,
                    peak_moving_people=item.peak_moving_people
                )
            )

    if not expanded:
        return []

    # Step 2: Sort chronologically by start time
    expanded.sort(key=lambda x: x.start_time)

    # Step 3: Merge adjacent or close events
    merged: List[MovementInterval] = [expanded[0]]

    for current in expanded[1:]:
        prev = merged[-1]
        # Check gap between previous end and current start
        gap = current.start_time - prev.end_time
        if gap <= merge_gap_threshold:
            # Merge into previous event
            new_end = max(prev.end_time, current.end_time)
            # Combine stats
            new_conf = (prev.confidence_avg + current.confidence_avg) / 2.0
            new_peak = max(prev.peak_moving_people, current.peak_moving_people)
            merged[-1] = MovementInterval(
                start_time=prev.start_time,
                end_time=new_end,
                confidence_avg=new_conf,
                peak_moving_people=new_peak
            )
        else:
            merged.append(current)

    return merged
