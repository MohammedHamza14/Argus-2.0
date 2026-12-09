"""
Motion analysis engine for CCTV surveillance.
Distinguishes genuine human movement from stationary persons, bounding-box jitter,
and camera noise using scale-invariant centroid tracking, velocity, and temporal hysteresis.
"""
import math
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional

@dataclass
class TrackHistory:
    track_id: int
    positions: deque = field(default_factory=lambda: deque(maxlen=45)) # stores (timestamp, cx, cy, w, h)
    last_seen_sec: float = 0.0
    active_until_sec: float = 0.0 # Hysteresis timer for smooth event maintenance
    is_moving: bool = False
    consecutive_moving_frames: int = 0
    consecutive_stationary_frames: int = 0

class MotionAnalyzer:
    def __init__(
        self,
        pixel_movement_threshold: float = 12.0,
        scale_invariant_threshold: float = 0.04,
        history_window_sec: float = 1.5,
        hysteresis_sec: float = 1.2
    ):
        """
        :param pixel_movement_threshold: Minimum absolute pixel displacement over window to consider movement.
        :param scale_invariant_threshold: Minimum displacement relative to person height (e.g. 4% of person height).
        :param history_window_sec: Temporal window over which to compute velocity and net displacement.
        :param hysteresis_sec: Time to maintain 'moving' status after movement stops, preventing event fragmentation.
        """
        self.pixel_movement_threshold = pixel_movement_threshold
        self.scale_invariant_threshold = scale_invariant_threshold
        self.history_window_sec = history_window_sec
        self.hysteresis_sec = hysteresis_sec
        self.tracks: Dict[int, TrackHistory] = {}

    def update_track(
        self,
        track_id: int,
        timestamp_sec: float,
        bbox: Tuple[float, float, float, float]
    ) -> bool:
        """
        Updates tracking history for a single detected person and determines whether they are moving.
        :param bbox: (x1, y1, x2, y2)
        :return: True if person is actively moving, False if stationary
        """
        x1, y1, x2, y2 = bbox
        cx = (x1 + x2) / 2.0
        cy = (y1 + y2) / 2.0
        w = max(1.0, x2 - x1)
        h = max(1.0, y2 - y1)

        if track_id not in self.tracks:
            self.tracks[track_id] = TrackHistory(track_id=track_id)

        track = self.tracks[track_id]
        track.last_seen_sec = timestamp_sec
        track.positions.append((timestamp_sec, cx, cy, w, h))

        # Need at least a few samples to compute displacement
        if len(track.positions) < 3:
            track.is_moving = False
            return False

        # Look back up to history_window_sec
        earliest_idx = 0
        for i, (t, _, _, _, _) in enumerate(track.positions):
            if timestamp_sec - t <= self.history_window_sec:
                earliest_idx = i
                break

        t0, cx0, cy0, w0, h0 = track.positions[earliest_idx]
        dt = timestamp_sec - t0

        if dt < 0.15:
            # Too short interval to judge movement vs noise
            return track.is_moving or (timestamp_sec < track.active_until_sec)

        # Net displacement vector (from t0 to current)
        dx = cx - cx0
        dy = cy - cy0
        net_dist = math.sqrt(dx * dx + dy * dy)

        # Average bounding box height for scale normalization
        avg_h = (h + h0) / 2.0
        norm_dist = net_dist / max(avg_h, 30.0)

        # Also check aspect ratio and area change (person sitting, kneeling, bending, gesturing)
        area_now = w * h
        area_0 = w0 * h0
        area_ratio_change = abs(area_now - area_0) / max(area_0, 1.0)
        aspect_now = w / h
        aspect_0 = w0 / h0
        aspect_change = abs(aspect_now - aspect_0)

        # Criteria for genuine human movement:
        # 1. Scale-invariant displacement exceeds threshold (e.g. walked 4%+ of their height)
        # 2. OR absolute pixel displacement exceeds threshold (for clear camera views)
        # 3. OR significant posture/body change (bending down, falling, sitting up)
        has_displacement = (norm_dist >= self.scale_invariant_threshold) and (net_dist >= 4.0)
        has_pixel_shift = net_dist >= self.pixel_movement_threshold
        has_posture_shift = (aspect_change >= 0.20 or area_ratio_change >= 0.25) and (net_dist >= 3.0)

        instant_moving = has_displacement or has_pixel_shift or has_posture_shift

        if instant_moving:
            track.consecutive_moving_frames += 1
            track.consecutive_stationary_frames = 0
            # Set hysteresis extension
            track.active_until_sec = timestamp_sec + self.hysteresis_sec
            track.is_moving = True
        else:
            track.consecutive_stationary_frames += 1
            # Check if still within hysteresis buffer
            if timestamp_sec < track.active_until_sec:
                track.is_moving = True
            else:
                track.is_moving = False
                track.consecutive_moving_frames = 0

        return track.is_moving

    def purge_stale_tracks(self, current_time_sec: float, timeout_sec: float = 5.0):
        """Removes tracks that haven't been observed for more than timeout_sec."""
        stale_ids = [
            tid for tid, trk in self.tracks.items()
            if (current_time_sec - trk.last_seen_sec) > timeout_sec
        ]
        for tid in stale_ids:
            del self.tracks[tid]
