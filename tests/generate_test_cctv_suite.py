"""
Generates realistic CCTV surveillance test videos using high-fidelity human crops:
1. cctv_movement_and_stationary.mp4: Has empty periods, walking human, stationary human with slight jitter, walking human, and exit.
2. cctv_no_human_activity.mp4: Empty scene with only moving vehicle/shapes.
3. cctv_close_events_merge.mp4: Two movement bursts separated by 2 seconds (<= 3s gap) to test merging.
"""
import os
from pathlib import Path

WORKSPACE_DIR = Path(__file__).resolve().parent.parent
os.environ['YOLO_CONFIG_DIR'] = str(WORKSPACE_DIR / '.ultralytics')

import cv2
import numpy as np
from ultralytics.utils import ASSETS

TESTS_DIR = WORKSPACE_DIR / 'tests'
TESTS_DIR.mkdir(parents=True, exist_ok=True)

def extract_human_sprite():
    """Extracts a real person crop from ASSETS/zidane.jpg at 180x360."""
    zidane_path = str(ASSETS / 'zidane.jpg')
    img = cv2.imread(zidane_path)
    crop = img[40:710, 740:1150]
    sprite = cv2.resize(crop, (180, 360))
    return sprite

def create_surveillance_background(width=1280, height=720):
    """Creates a surveillance CCTV background."""
    bg = np.zeros((height, width, 3), dtype=np.uint8)
    bg[0:int(height*0.4), :] = [45, 50, 55]
    bg[int(height*0.4):, :] = [75, 80, 85]
    for y in range(int(height*0.4), height, 70):
        cv2.line(bg, (0, y), (width, y), (65, 70, 75), 1)
    for x in range(0, width, 140):
        cv2.line(bg, (x, int(height*0.4)), (x, height), (65, 70, 75), 1)
    cv2.putText(bg, "CAM-04 CORRIDOR NORTH", (40, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (180, 180, 180), 2)
    return bg

def generate_video_1(sprite):
    out_path = TESTS_DIR / "cctv_movement_and_stationary.mp4"
    fps = 25
    width, height = 1280, 720
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(str(out_path), fourcc, fps, (width, height))

    bg = create_surveillance_background(width, height)
    sp_h, sp_w = sprite.shape[:2] # 360, 180
    base_y = 180

    print(f"Generating {out_path.name} (30s)...")
    for f in range(750):
        frame = bg.copy()
        time_sec = f / fps
        wall_str = f"2026-11-24 14:00:{int(time_sec%60):02d}"
        cv2.putText(frame, wall_str, (40, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (220, 220, 220), 2)

        if 150 <= f < 350:
            # Active movement 1: x from 50 to 450
            prog = (f - 150) / 200.0
            x = int(50 + prog * 400)
            frame[base_y:base_y+sp_h, x:x+sp_w] = sprite
        elif 350 <= f < 550:
            # Stationary at x=450 with subtle pixel jitter (-2 to +2 px)
            jitter_x = int(np.random.randint(-2, 3))
            jitter_y = int(np.random.randint(-1, 2))
            x = 450 + jitter_x
            y = base_y + jitter_y
            frame[y:y+sp_h, x:x+sp_w] = sprite
        elif 550 <= f < 700:
            # Active movement 2: x from 450 to 950
            prog = (f - 550) / 150.0
            x = int(450 + prog * 500)
            frame[base_y:base_y+sp_h, x:x+sp_w] = sprite

        writer.write(frame)

    writer.release()
    print(f"Generated {out_path.name} successfully.")

def generate_video_2():
    out_path = TESTS_DIR / "cctv_no_human_activity.mp4"
    fps = 25
    width, height = 1280, 720
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(str(out_path), fourcc, fps, (width, height))

    bg = create_surveillance_background(width, height)

    print(f"Generating {out_path.name} (15s)...")
    for f in range(375):
        frame = bg.copy()
        time_sec = f / fps
        wall_str = f"2026-11-24 02:15:{int(time_sec%60):02d}"
        cv2.putText(frame, wall_str, (40, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (220, 220, 220), 2)

        # Draw a moving cart/equipment box (non-human)
        progress = f / 375.0
        vx = int(100 + progress * 800)
        cv2.rectangle(frame, (vx, 420), (vx + 200, 560), (30, 80, 160), -1)
        cv2.putText(frame, "EQUIPMENT", (vx + 15, 490), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        writer.write(frame)

    writer.release()
    print(f"Generated {out_path.name} successfully.")

def generate_video_3(sprite):
    out_path = TESTS_DIR / "cctv_close_events_merge.mp4"
    fps = 25
    width, height = 1280, 720
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(str(out_path), fourcc, fps, (width, height))

    bg = create_surveillance_background(width, height)
    sp_h, sp_w = sprite.shape[:2]
    base_y = 180

    print(f"Generating {out_path.name} (20s)...")
    for f in range(500):
        frame = bg.copy()
        time_sec = f / fps
        wall_str = f"2026-11-24 05:30:{int(time_sec%60):02d}"
        cv2.putText(frame, wall_str, (40, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (220, 220, 220), 2)

        if 100 <= f < 200:
            # Movement 1: 4s to 8s
            prog = (f - 100) / 100.0
            x = int(100 + prog * 300)
            frame[base_y:base_y+sp_h, x:x+sp_w] = sprite
        elif 200 <= f < 250:
            # 2s Pause at x=400 (8s to 10s, gap <= 3s)
            frame[base_y:base_y+sp_h, 400:400+sp_w] = sprite
        elif 250 <= f < 350:
            # Movement 2: 10s to 14s
            prog = (f - 250) / 100.0
            x = int(400 + prog * 350)
            frame[base_y:base_y+sp_h, x:x+sp_w] = sprite

        writer.write(frame)

    writer.release()
    print(f"Generated {out_path.name} successfully.")

if __name__ == '__main__':
    sprite = extract_human_sprite()
    generate_video_1(sprite)
    generate_video_2()
    generate_video_3(sprite)
    print("All test videos generated in tests/ directory.")
