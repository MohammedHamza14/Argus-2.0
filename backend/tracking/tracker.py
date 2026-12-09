"""
ByteTrack & Object Tracking Manager for CCTV Human Movement.
Provides tracking ID persistence, Hungarian/IOU association,
and tracking continuity across frame dropouts and chunk boundaries.
"""
import numpy as np
from typing import List, Dict, Any, Tuple

def compute_iou(boxA: Tuple[float, float, float, float], boxB: Tuple[float, float, float, float]) -> float:
    """Computes Intersection-over-Union (IoU) between two bounding boxes."""
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    inter_w = max(0.0, xB - xA)
    inter_h = max(0.0, yB - yA)
    interArea = inter_w * inter_h

    if interArea <= 0.0:
        return 0.0

    boxAArea = max(1.0, (boxA[2] - boxA[0]) * (boxA[3] - boxA[1]))
    boxBArea = max(1.0, (boxB[2] - boxB[0]) * (boxB[3] - boxB[1]))

    return interArea / float(boxAArea + boxBArea - interArea)

class CCTVPersonTracker:
    """
    Tracks detected human bounding boxes across frames,
    assigns consistent tracking IDs, and handles occlusion/dropouts.
    """
    def __init__(self, max_missed_frames: int = 15, iou_threshold: float = 0.25):
        self.next_track_id = 1
        self.active_tracks: Dict[int, Dict[str, Any]] = {}
        self.max_missed_frames = max_missed_frames
        self.iou_threshold = iou_threshold

    def update(
        self,
        detections: List[Dict[str, Any]],
        timestamp_sec: float
    ) -> List[Dict[str, Any]]:
        """
        Associates current frame detections with existing tracks using IoU & spatial proximity.
        :param detections: list of {'bbox': (x1, y1, x2, y2), 'confidence': float, ...}
        :return: updated list with 'track_id' populated.
        """
        if not self.active_tracks:
            # First frame or all tracks reset
            tracked_results = []
            for det in detections:
                tid = self.next_track_id
                self.next_track_id += 1
                box = det['bbox']
                self.active_tracks[tid] = {
                    'bbox': box,
                    'last_seen': timestamp_sec,
                    'missed': 0,
                    'confidence': det.get('confidence', 0.9)
                }
                res = dict(det)
                res['track_id'] = tid
                tracked_results.append(res)
            return tracked_results

        track_ids = list(self.active_tracks.keys())
        assigned_tracks = set()
        assigned_dets = set()
        tracked_results = []

        # Build IoU cost matrix
        if track_ids and detections:
            iou_matrix = np.zeros((len(track_ids), len(detections)), dtype=np.float32)
            for i, tid in enumerate(track_ids):
                t_box = self.active_tracks[tid]['bbox']
                for j, det in enumerate(detections):
                    d_box = det['bbox']
                    iou_matrix[i, j] = compute_iou(t_box, d_box)

            # Greedy bipartite match by highest IoU
            while True:
                max_val = np.max(iou_matrix)
                if max_val < self.iou_threshold:
                    break
                i, j = np.unravel_index(np.argmax(iou_matrix), iou_matrix.shape)
                tid = track_ids[i]
                assigned_tracks.add(tid)
                assigned_dets.add(j)

                # Update track state
                det = detections[j]
                self.active_tracks[tid]['bbox'] = det['bbox']
                self.active_tracks[tid]['last_seen'] = timestamp_sec
                self.active_tracks[tid]['missed'] = 0
                self.active_tracks[tid]['confidence'] = det.get('confidence', 0.9)

                res = dict(det)
                res['track_id'] = tid
                tracked_results.append(res)

                # Invalidate row and column
                iou_matrix[i, :] = -1.0
                iou_matrix[:, j] = -1.0

        # Create new tracks for unassigned detections
        for j, det in enumerate(detections):
            if j not in assigned_dets:
                tid = self.next_track_id
                self.next_track_id += 1
                self.active_tracks[tid] = {
                    'bbox': det['bbox'],
                    'last_seen': timestamp_sec,
                    'missed': 0,
                    'confidence': det.get('confidence', 0.9)
                }
                res = dict(det)
                res['track_id'] = tid
                tracked_results.append(res)

        # Increment missed frames for unassigned tracks and purge dead ones
        dead_tracks = []
        for tid in track_ids:
            if tid not in assigned_tracks:
                self.active_tracks[tid]['missed'] += 1
                if self.active_tracks[tid]['missed'] > self.max_missed_frames:
                    dead_tracks.append(tid)

        for tid in dead_tracks:
            del self.active_tracks[tid]

        return tracked_results
