"""
Automated End-to-End Verification Test Suite for CCTV Summarization.
Executes the full AI pipeline on test surveillance videos and verifies all requirements.
"""
import os
import sys
import shutil
from pathlib import Path

# Setup Django environment
BASE_DIR = Path(__file__).resolve().parent.parent / 'backend'
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ.setdefault('YOLO_CONFIG_DIR', str(BASE_DIR.parent / '.ultralytics'))

import django
django.setup()

from django.core.files import File
from videos.models import Video, MovementEvent
from processing.orchestrator import VideoProcessingOrchestrator
from summarization.video_generator import probe_video_metadata

def run_suite():
    print("=" * 70)
    print("RUNNING CCTV SURVEILLANCE END-TO-END VERIFICATION SUITE")
    print("=" * 70)

    tests_dir = Path(__file__).resolve().parent

    # Test 1: Movement & Stationary Discrimination
    print("\n[TEST 1] Testing Human Movement Detection & Stationary Filtering...")
    v1_path = tests_dir / "cctv_movement_and_stationary.mp4"
    assert v1_path.exists(), f"Missing {v1_path}"

    with open(v1_path, 'rb') as f:
        v1 = Video.objects.create(
            original_filename="cctv_movement_and_stationary.mp4",
            original_file=File(f, name="cctv_movement_and_stationary.mp4"),
            file_size=v1_path.stat().st_size,
            status='UPLOADED'
        )

    orch1 = VideoProcessingOrchestrator(str(v1.id))
    success1 = orch1.run()
    v1.refresh_from_db()

    print(f"Status: {v1.status}")
    print(f"Original Duration: {v1.original_duration}s")
    print(f"Summary Duration: {v1.summary_duration}s")
    print(f"Reduction Percentage: {v1.reduction_percentage}%")
    print(f"Movement Events Count: {v1.movement_events_count}")
    print(f"Current Stage: {v1.current_stage}")

    assert success1, "Test 1 Orchestrator returned False"
    assert v1.status == 'COMPLETED', f"Expected COMPLETED, got {v1.status}"
    assert v1.movement_events_count >= 1, "Expected at least 1 movement event"
    assert v1.summary_file and Path(v1.summary_file.path).exists(), "Summary file missing"
    assert v1.summary_duration < v1.original_duration, "Summary must be shorter than original"
    assert v1.reduction_percentage > 0, "Reduction percentage must be > 0"

    events = list(MovementEvent.objects.filter(video=v1))
    for ev in events:
        print(f"  Event #{ev.event_number}: {ev.start_timestamp_str} -> {ev.end_timestamp_str} (Duration: {ev.duration}s)")

    print("[TEST 1 PASSED] Human movement detected, stationary periods excluded, summary MP4 generated.")

    # Test 2: No Human Activity Video
    print("\n[TEST 2] Testing Video With No Humans (Stationary/Vehicle Only)...")
    v2_path = tests_dir / "cctv_no_human_activity.mp4"
    assert v2_path.exists(), f"Missing {v2_path}"

    with open(v2_path, 'rb') as f:
        v2 = Video.objects.create(
            original_filename="cctv_no_human_activity.mp4",
            original_file=File(f, name="cctv_no_human_activity.mp4"),
            file_size=v2_path.stat().st_size,
            status='UPLOADED'
        )

    orch2 = VideoProcessingOrchestrator(str(v2.id))
    success2 = orch2.run()
    v2.refresh_from_db()

    print(f"Status: {v2.status}")
    print(f"Movement Events: {v2.movement_events_count}")
    print(f"Current Stage: {v2.current_stage}")

    assert success2, "Test 2 Orchestrator returned False"
    assert v2.status == 'NO_MOVEMENT', f"Expected NO_MOVEMENT, got {v2.status}"
    assert v2.movement_events_count == 0, "Expected 0 events for non-human video"
    assert not v2.summary_file, "Must not generate fake summary for no movement video"
    assert Path(v2.original_file.path).exists(), "Original video must remain available"

    print("[TEST 2 PASSED] Correctly handled zero human movement without fake summary.")

    # Test 3: Close Events Merging (<= 3s gap)
    print("\n[TEST 3] Testing Nearby Event Merging (Gap <= 3s)...")
    v3_path = tests_dir / "cctv_close_events_merge.mp4"
    assert v3_path.exists(), f"Missing {v3_path}"

    with open(v3_path, 'rb') as f:
        v3 = Video.objects.create(
            original_filename="cctv_close_events_merge.mp4",
            original_file=File(f, name="cctv_close_events_merge.mp4"),
            file_size=v3_path.stat().st_size,
            status='UPLOADED'
        )

    orch3 = VideoProcessingOrchestrator(str(v3.id))
    success3 = orch3.run()
    v3.refresh_from_db()

    print(f"Status: {v3.status}")
    print(f"Movement Events: {v3.movement_events_count}")
    print(f"Summary Duration: {v3.summary_duration}s")

    assert success3, "Test 3 Orchestrator returned False"
    assert v3.status == 'COMPLETED', f"Expected COMPLETED, got {v3.status}"
    assert v3.movement_events_count == 1, f"Expected 1 merged event, got {v3.movement_events_count}"

    merged_ev = MovementEvent.objects.filter(video=v3).first()
    print(f"  Merged Event: {merged_ev.start_timestamp_str} -> {merged_ev.end_timestamp_str} ({merged_ev.duration}s)")
    print("[TEST 3 PASSED] Nearby events separated by <= 3s merged into single continuous event with buffers.")

    print("\n" + "=" * 70)
    print("ALL 3 SURVEILLANCE END-TO-END VERIFICATION TESTS PASSED SUCCESSFULLY!")
    print("=" * 70)

if __name__ == '__main__':
    run_suite()
