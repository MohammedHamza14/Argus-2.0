"""
YOLO11 Human Detection Engine for CCTV Footage.
Detects only person class (class ID 0) with CUDA acceleration when available.
"""
import os
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np

# Ensure workspace-safe ultralytics config
workspace_root = Path(__file__).resolve().parent.parent.parent
os.environ.setdefault('YOLO_CONFIG_DIR', str(workspace_root / '.ultralytics'))

logger = logging.getLogger(__name__)

class YOLOHumanDetector:
    def __init__(
        self,
        model_name: str = "yolo11n.pt",
        confidence_threshold: float = 0.35,
        device: Optional[str] = None
    ):
        """
        Initializes YOLO11 person detection model.
        Falls back cleanly from CUDA to CPU if CUDA is unavailable.
        """
        self.model_name = model_name
        self.confidence_threshold = confidence_threshold

        # Detect compute device
        if device is None:
            try:
                import torch
                if torch.cuda.is_available():
                    self.device = "cuda:0"
                    logger.info(f"Using NVIDIA GPU acceleration: {torch.cuda.get_device_name(0)}")
                else:
                    self.device = "cpu"
                    logger.info("CUDA not available. Using CPU for YOLO11 inference.")
            except Exception:
                self.device = "cpu"
        else:
            self.device = device

        self.model = None
        self._load_model()

    def _load_model(self):
        """Loads or downloads the YOLO11 model weights."""
        from ultralytics import YOLO
        logger.info(f"Loading YOLO11 model: {self.model_name} on device: {self.device}")
        try:
            self.model = YOLO(self.model_name)
        except Exception as e:
            logger.error(f"Failed to load YOLO model {self.model_name}: {e}")
            raise e

    def track_humans_in_frame(
        self,
        frame: np.ndarray,
        persist: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Runs YOLO11 with ByteTrack on the frame, strictly filtering for person class (ID 0).
        Returns a list of dicts:
        [{
            'track_id': int,
            'bbox': (x1, y1, x2, y2),
            'confidence': float,
            'class_id': 0
        }]
        """
        if self.model is None:
            self._load_model()

        # Run model.track with ByteTrack tracker and person class (0)
        results = self.model.track(
            source=frame,
            persist=persist,
            tracker="bytetrack.yaml",
            classes=[0], # Class 0 is Person only
            conf=self.confidence_threshold,
            device=self.device,
            verbose=False
        )

        detections = []
        if not results or len(results) == 0:
            return detections

        r = results[0]
        boxes = r.boxes

        if boxes is None or len(boxes) == 0:
            return detections

        xyxy = boxes.xyxy.cpu().numpy()
        confs = boxes.conf.cpu().numpy()
        cls_ids = boxes.cls.cpu().numpy()
        
        # Track IDs assigned by ByteTrack (may be None on very first frame if not yet confirmed)
        track_ids = None
        if boxes.id is not None:
            track_ids = boxes.id.int().cpu().numpy()

        for i in range(len(xyxy)):
            c_id = int(cls_ids[i])
            # Strict safety check: class 0 ONLY (avoids vehicles, animals, etc.)
            if c_id != 0:
                continue

            conf = float(confs[i])
            if conf < self.confidence_threshold:
                continue

            tid = int(track_ids[i]) if (track_ids is not None and i < len(track_ids)) else (i + 1)
            box = tuple(map(float, xyxy[i])) # x1, y1, x2, y2

            detections.append({
                'track_id': tid,
                'bbox': box,
                'confidence': conf,
                'class_id': 0
            })

        return detections
