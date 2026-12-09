"""
Verification of REST API Endpoints using Django REST Framework TestClient.
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent / 'backend'
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
os.environ.setdefault('YOLO_CONFIG_DIR', str(BASE_DIR.parent / '.ultralytics'))

import django
django.setup()

from rest_framework.test import APIClient
from videos.models import Video

def test_api():
    client = APIClient()
    print("Testing REST API Endpoints...")

    # 1. Dashboard Stats
    res = client.get('/api/dashboard/stats/')
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    stats = res.json()
    print(f"[API TEST] Dashboard Stats: {stats}")
    assert 'total_videos' in stats
    assert 'completed_count' in stats
    assert 'overall_reduction_percentage' in stats

    # 2. Video List
    res = client.get('/api/videos/')
    assert res.status_code == 200
    videos = res.json()
    print(f"[API TEST] Video List Count: {len(videos)}")
    assert len(videos) > 0

    first_video = videos[0]
    vid_id = first_video['id']

    # 3. Video Details
    res = client.get(f'/api/videos/{vid_id}/')
    assert res.status_code == 200
    details = res.json()
    print(f"[API TEST] Video Details: {details['original_filename']} -> {details['status']}")

    # 4. Video Events
    res = client.get(f'/api/videos/{vid_id}/events/')
    assert res.status_code == 200
    events_data = res.json()
    print(f"[API TEST] Video Events Count: {events_data['total_events']}")

    # 5. Access Original
    res = client.get(f'/api/videos/{vid_id}/original/')
    assert res.status_code == 200
    print(f"[API TEST] Original video stream accessible (Status 200)")

    # 6. Test SPA Serving (Frontend)
    res = client.get('/')
    assert res.status_code == 200
    assert 'Sentinel CCTV' in res.content.decode('utf-8') or 'index' in res.content.decode('utf-8') or 'doctype html' in res.content.decode('utf-8').lower()
    print("[API TEST] Single Page App (SPA) served successfully at '/'")

    print("\nALL REST API ENDPOINTS VERIFIED AND PASSING!")

if __name__ == '__main__':
    test_api()
