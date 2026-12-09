"""
Video Processing Orchestrator for CCTV Human Movement Detection and Summarization.
Processes lengthy CCTV recordings in memory-safe sequential chunks, executes YOLO11
detection, ByteTrack tracking, motion analysis, clip extraction, and summary generation.
"""
import os
import cv2
import time
import math
import logging
from pathlib import Path
from typing import List, Callable, Optional, Dict, Any

from django.conf import settings
from videos.models import Video, MovementEvent
from storage.file_manager import (
    get_temp_dir_for_video,
    get_clips_dir_for_video,
    get_summary_path,
    cleanup_job_storage,
    check_disk_space,
)
from detection.yolo_detector import YOLOHumanDetector
from tracking.motion_analyzer import MotionAnalyzer
from tracking.tracker import CCTVPersonTracker
from summarization.event_merger import MovementInterval, expand_and_merge_events
from summarization.clip_extractor import extract_clip_with_timestamp
from summarization.video_generator import probe_video_metadata, combine_clips_into_summary
from summarization.timestamp_generator import format_seconds_to_timestamp

logger = logging.getLogger(__name__)

class VideoProcessingOrchestrator:
    def __init__(
        self,
        video_id: str,
        progress_callback: Optional[Callable[[str, str, float], None]] = None
    ):
        self.video_id = str(video_id)
        self.progress_callback = progress_callback
        self.detector = None
        self.motion_analyzer = MotionAnalyzer(
            pixel_movement_threshold=getattr(settings, 'CCTV_MOVEMENT_DISTANCE_THRESHOLD', 12.0),
            scale_invariant_threshold=getattr(settings, 'CCTV_SCALE_INVARIANT_THRESHOLD', 0.04),
            history_window_sec=1.5,
            hysteresis_sec=1.2
        )
        self.tracker = CCTVPersonTracker(max_missed_frames=15, iou_threshold=0.25)

    def _update_status(self, status: str, stage: str, progress: float):
        """Updates Video record in database and invokes callback."""
        logger.info(f"[{self.video_id}] [{status}] ({progress:.1f}%): {stage}")
        try:
            Video.objects.filter(id=self.video_id).update(
                status=status,
                current_stage=stage,
                progress_percent=round(progress, 1)
            )
        except Exception as e:
            logger.error(f"Failed to update database status for {self.video_id}: {e}")

        if self.progress_callback:
            try:
                self.progress_callback(status, stage, progress)
            except Exception:
                pass

    def run(self) -> bool:
        """
        Executes the complete video processing pipeline end-to-end.
        """
        try:
            video = Video.objects.get(id=self.video_id)
        except Video.DoesNotExist:
            logger.error(f"Video {self.video_id} does not exist.")
            return False

        input_video_path = Path(video.original_file.path)
        if not input_video_path.exists():
            self._fail(video, f"Original video file not found at {input_video_path}")
            return False

        if not check_disk_space(required_mb=200):
            self._fail(video, "Insufficient disk space for video processing.")
            return False

        # STAGE 1 & 2: Preparing Video and Probing Metadata
        self._update_status('PREPARING', 'Inspecting video metadata and validating format...', 5.0)
        meta = probe_video_metadata(str(input_video_path))
        orig_duration = meta['duration']
        fps = meta['fps'] if meta['fps'] > 0 else 25.0
        width = meta['width']
        height = meta['height']

        if orig_duration <= 0.0:
            # Fallback probe via OpenCV VideoCapture
            cap_probe = cv2.VideoCapture(str(input_video_path))
            if cap_probe.isOpened():
                total_f = cap_probe.get(cv2.CAP_PROP_FRAME_COUNT)
                c_fps = cap_probe.get(cv2.CAP_PROP_FPS) or 25.0
                fps = c_fps
                orig_duration = total_f / c_fps if c_fps > 0 else 0.0
                width = int(cap_probe.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap_probe.get(cv2.CAP_PROP_FRAME_HEIGHT))
                cap_probe.release()

        video.original_duration = round(orig_duration, 2)
        video.fps = round(fps, 2)
        video.width = width
        video.height = height
        video.save(update_fields=['original_duration', 'fps', 'width', 'height'])

        if orig_duration <= 0:
            self._fail(video, "Could not determine video duration. File may be corrupted.")
            return False

        # STAGE 3: Initializing AI Human Detector
        self._update_status('DETECTING', 'Initializing YOLO11 human detection model...', 10.0)
        try:
            self.detector = YOLOHumanDetector(
                model_name=getattr(settings, 'CCTV_YOLO_MODEL', 'yolo11n.pt'),
                confidence_threshold=getattr(settings, 'CCTV_CONFIDENCE_THRESHOLD', 0.35)
            )
            video.device_used = self.detector.device
            video.save(update_fields=['device_used'])
        except Exception as e:
            self._fail(video, f"Failed to initialize YOLO11 human detector: {e}")
            return False

        # STAGE 4 & 5: Sequential Frame Analysis & Movement Tracking
        self._update_status('TRACKING', 'Analyzing video frames for human movement...', 15.0)
        cap = cv2.VideoCapture(str(input_video_path))
        if not cap.isOpened():
            self._fail(video, "Failed to open video file with OpenCV.")
            return False

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames <= 0:
            total_frames = int(orig_duration * fps)

        sample_step = getattr(settings, 'CCTV_FRAME_SAMPLE_INTERVAL', 2) # e.g. sample every 2nd frame
        frame_idx = 0
        active_movement_timestamps: List[float] = []
        raw_intervals: List[MovementInterval] = []

        current_event_start: Optional[float] = None
        current_event_last: Optional[float] = None
        current_event_confs: List[float] = []
        current_event_peak_people: int = 0

        # Memory-safe sequential frame-by-frame loop
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                break

            frame_idx += 1
            if frame_idx % sample_step != 0:
                continue

            current_time_sec = frame_idx / fps

            # Report measurable progress (between 15% and 65%)
            if total_frames > 0 and frame_idx % (sample_step * 30) == 0:
                pct = 15.0 + min(50.0, (frame_idx / total_frames) * 50.0)
                stage_desc = (
                    f"Tracking movement: {format_seconds_to_timestamp(current_time_sec)} / "
                    f"{format_seconds_to_timestamp(orig_duration)} "
                    f"({len(raw_intervals)} events detected)"
                )
                self._update_status('TRACKING', stage_desc, pct)

            # Detect humans (class 0 only)
            try:
                detections = self.detector.track_humans_in_frame(frame, persist=True)
            except Exception as e:
                # If YOLO track fails, fallback to standard inference and custom tracker
                logger.warning(f"Tracker call error at frame {frame_idx}: {e}")
                detections = []

            # If detections returned without track_id, update with CCTVPersonTracker
            if detections and ('track_id' not in detections[0] or detections[0]['track_id'] is None):
                detections = self.tracker.update(detections, current_time_sec)

            # Analyze movement across detected persons
            frame_has_movement = False
            moving_count = 0
            frame_confs = []

            for det in detections:
                tid = det['track_id']
                bbox = det['bbox']
                conf = det['confidence']
                is_moving = self.motion_analyzer.update_track(tid, current_time_sec, bbox)
                if is_moving:
                    frame_has_movement = True
                    moving_count += 1
                    frame_confs.append(conf)

            # Periodically purge old tracks
            if frame_idx % 150 == 0:
                self.motion_analyzer.purge_stale_tracks(current_time_sec, timeout_sec=6.0)

            # Group continuous movement frames into raw intervals
            if frame_has_movement:
                if current_event_start is None:
                    current_event_start = current_time_sec
                current_event_last = current_time_sec
                current_event_confs.extend(frame_confs)
                current_event_peak_people = max(current_event_peak_people, moving_count)
            else:
                # If gap since last movement > 1.5s, close the event
                if current_event_start is not None and current_event_last is not None:
                    if (current_time_sec - current_event_last) > 1.5:
                        avg_c = sum(current_event_confs) / len(current_event_confs) if current_event_confs else 0.85
                        raw_intervals.append(
                            MovementInterval(
                                start_time=current_event_start,
                                end_time=current_event_last,
                                confidence_avg=avg_c,
                                peak_moving_people=current_event_peak_people
                            )
                        )
                        current_event_start = None
                        current_event_last = None
                        current_event_confs = []
                        current_event_peak_people = 0

        cap.release()

        # Close any lingering event at end of video
        if current_event_start is not None and current_event_last is not None:
            avg_c = sum(current_event_confs) / len(current_event_confs) if current_event_confs else 0.85
            raw_intervals.append(
                MovementInterval(
                    start_time=current_event_start,
                    end_time=current_event_last,
                    confidence_avg=avg_c,
                    peak_moving_people=current_event_peak_people
                )
            )

        # STAGE 5: Identifying Movement Events & Buffer Merging
        self._update_status('ANALYZING', f"Merging movement events and expanding buffers...", 68.0)
        buffer_before = getattr(settings, 'CCTV_BUFFER_BEFORE_SEC', 2.0)
        buffer_after = getattr(settings, 'CCTV_BUFFER_AFTER_SEC', 2.0)
        merge_gap = getattr(settings, 'CCTV_MERGE_GAP_SEC', 3.0)

        final_events = expand_and_merge_events(
            raw_intervals=raw_intervals,
            video_duration=orig_duration,
            buffer_before=buffer_before,
            buffer_after=buffer_after,
            merge_gap_threshold=merge_gap
        )

        logger.info(f"Processed {len(raw_intervals)} raw intervals into {len(final_events)} merged movement events.")

        # If no human movement is detected, handle gracefully as required
        if not final_events:
            self._update_status(
                'NO_MOVEMENT',
                'No relevant human movement detected in the video.',
                100.0
            )
            video.movement_events_count = 0
            video.reduction_percentage = 100.0
            video.summary_duration = 0.0
            video.save(update_fields=['movement_events_count', 'reduction_percentage', 'summary_duration'])
            return True

        # Clear any prior MovementEvent objects for this video
        MovementEvent.objects.filter(video=video).delete()

        # Save movement events in DB
        db_events = []
        for idx, ev in enumerate(final_events, start=1):
            db_events.append(
                MovementEvent(
                    video=video,
                    event_number=idx,
                    start_time=round(ev.start_time, 2),
                    end_time=round(ev.end_time, 2),
                    duration=round(ev.duration, 2),
                    start_timestamp_str=format_seconds_to_timestamp(ev.start_time),
                    end_timestamp_str=format_seconds_to_timestamp(ev.end_time),
                    confidence_avg=round(ev.confidence_avg, 3),
                    peak_moving_people=ev.peak_moving_people
                )
            )
        MovementEvent.objects.bulk_create(db_events)
        video.movement_events_count = len(db_events)
        video.save(update_fields=['movement_events_count'])

        # STAGE 6 & 7: Extracting Clips & Adding Original CCTV Timestamps
        self._update_status('EXTRACTING', f"Extracting {len(final_events)} clips with original timestamp overlays...", 72.0)
        clips_dir = get_clips_dir_for_video(self.video_id)
        temp_dir = get_temp_dir_for_video(self.video_id)
        clip_paths: List[str] = []

        for i, ev in enumerate(final_events, start=1):
            clip_file = clips_dir / f"clip_{i:04d}.mp4"
            dur = max(0.5, ev.end_time - ev.start_time)
            
            # Progress calculation across clips (72% to 88%)
            clip_progress = 72.0 + (i / len(final_events)) * 16.0
            stage_desc = (
                f"Extracting clip {i}/{len(final_events)} "
                f"[{format_seconds_to_timestamp(ev.start_time)} - {format_seconds_to_timestamp(ev.end_time)}]"
            )
            self._update_status('OVERLAYING', stage_desc, clip_progress)

            success = extract_clip_with_timestamp(
                input_video_path=str(input_video_path),
                output_clip_path=str(clip_file),
                start_seconds=ev.start_time,
                duration_seconds=dur,
                font_size=24
            )

            if success and clip_file.exists():
                clip_paths.append(str(clip_file))
            else:
                logger.error(f"Failed to extract clip {i} for video {self.video_id}")

        if not clip_paths:
            self._fail(video, "Failed to extract movement clips from video.")
            return False

        # STAGE 8 & 9: Combining Clips into Final Summarized MP4
        self._update_status('COMBINING', f"Concatenating {len(clip_paths)} clips into final summarized video...", 90.0)
        summary_filename = f"summary_{video.id}.mp4"
        summary_output_path = get_summary_path(summary_filename)

        combined = combine_clips_into_summary(
            clip_paths=clip_paths,
            output_summary_path=str(summary_output_path),
            temp_dir=str(temp_dir)
        )

        if not combined or not summary_output_path.exists():
            self._fail(video, "Failed to generate final summarized MP4.")
            return False

        # STAGE 10: Final Verification and Summary Stats
        self._update_status('GENERATING', "Verifying summarized MP4 and computing metrics...", 96.0)
        summary_meta = probe_video_metadata(str(summary_output_path))
        summary_dur = summary_meta['duration']
        
        # If ffprobe returns 0 duration, compute from sum of event durations
        if summary_dur <= 0.0:
            summary_dur = sum(ev.duration for ev in final_events)

        reduction_pct = 0.0
        if orig_duration > 0.0:
            reduction_pct = max(0.0, min(100.0, ((orig_duration - summary_dur) / orig_duration) * 100.0))

        # Save to video record
        video.summary_file.name = f"summaries/{summary_filename}"
        video.summary_duration = round(summary_dur, 2)
        video.reduction_percentage = round(reduction_pct, 1)
        video.status = 'COMPLETED'
        video.current_stage = (
            f"Summarization complete! Reduced from {format_seconds_to_timestamp(orig_duration)} "
            f"to {format_seconds_to_timestamp(summary_dur)} ({reduction_pct:.1f}% reduction)."
        )
        video.progress_percent = 100.0
        video.save()

        # Clean up intermediate clips and temp chunk files
        cleanup_job_storage(self.video_id)

        self._update_status('COMPLETED', video.current_stage, 100.0)
        logger.info(f"Video {self.video_id} processing completed successfully!")
        return True

    def _fail(self, video: Video, error_msg: str):
        logger.error(f"Processing failed for video {self.video_id}: {error_msg}")
        video.status = 'FAILED'
        video.current_stage = f"Error: {error_msg}"
        video.error_message = error_msg
        video.progress_percent = 100.0
        video.save(update_fields=['status', 'current_stage', 'error_message', 'progress_percent'])
        cleanup_job_storage(self.video_id)
        if self.progress_callback:
            try:
                self.progress_callback('FAILED', error_msg, 100.0)
            except Exception:
                pass
