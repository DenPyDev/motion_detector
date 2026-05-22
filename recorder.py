import argparse
import datetime
import os
import sys
import time

import numpy as np
import cv2
from cv2_enumerate_cameras import enumerate_cameras

RECORD_DIR = "record/"
MIN_FRAMES = 15
MOTION_THRESH = 0.02
ANALYSIS_WIDTH = 500


def resize_width(img, width):
    src_h, src_w = img.shape[:2]
    scale = width / float(src_w)
    return cv2.resize(img, (width, int(src_h * scale)), interpolation=cv2.INTER_AREA)


class Recorder:
    def __init__(self, height, width, fps=20):
        self.fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.width = width
        self.height = height
        self.fps = fps
        self.writer = None
        self.path = None

    def start(self, path):
        self.path = path
        self.writer = cv2.VideoWriter(path, self.fourcc, self.fps, (self.width, self.height))

    def stop(self):
        self.writer.release()

    def add(self, frame):
        self.writer.write(frame)


def list_devices():
    devnull = os.open(os.devnull, os.O_WRONLY)
    saved_stderr = os.dup(2)
    os.dup2(devnull, 2)
    found = []
    try:
        for cam in enumerate_cameras(cv2.CAP_V4L2):
            cap = cv2.VideoCapture(cam.index, cv2.CAP_V4L2)
            frame = None
            if cap.isOpened():
                for _ in range(10):
                    grabbed, img = cap.read()
                    if grabbed and img is not None:
                        frame = img
                        break
            cap.release()
            if frame is None:
                print(f"  [{cam.index}] skip - no frame ({cam.name})")
                continue
            cam_h, cam_w = frame.shape[:2]
            print(f"  [{cam.index}] OK  {cam.name} | {cam_w}x{cam_h}")
            found.append(cam.index)
    finally:
        os.dup2(saved_stderr, 2)
        os.close(devnull)
        os.close(saved_stderr)
    print(f"\nDevices: {found}" if found else "\nNo devices found.")
    return found


parser = argparse.ArgumentParser(description="Motion-triggered webcam recorder.")

parser.add_argument(
    "-l", "--list-devices",
    action="store_true",
    help="List available video devices and exit",
)
parser.add_argument(
    "-d", "--device",
    type=int,
    default=0,
    metavar="INDEX",
    help="Video device index to use",
)
parser.add_argument(
    "-o", "--output-dir",
    default=RECORD_DIR,
    metavar="DIR",
    help="Directory for recorded video files",
)
parser.add_argument(
    "-f", "--framerate",
    type=int,
    default=20,
    metavar="FPS",
    help="Recording frame rate",
)
parser.add_argument(
    "-t", "--threshold",
    type=float,
    default=MOTION_THRESH,
    metavar="RATIO",
    help="Changed-pixel ratio required to detect motion",
)
parser.add_argument(
    "-m", "--minimum-motion-frames",
    type=int,
    default=MIN_FRAMES,
    metavar="COUNT",
    help="Consecutive motion frames required before recording starts",
)
parser.add_argument(
    "-p", "--post-capture",
    type=float,
    default=0,
    metavar="SECONDS",
    help="Seconds to keep recording after motion stops",
)
parser.add_argument(
    "-s", "--setup",
    action="store_true",
    help="Show preview windows for setup and threshold tuning",
)
parser.add_argument(
    "-v", "--verbose",
    action="store_true",
    help="Print motion diagnostics for every frame",
)

args = parser.parse_args()

if args.list_devices:
    sys.exit(0 if list_devices() else 1)

thresh = args.threshold
min_frames = args.minimum_motion_frames
out_dir = args.output_dir
show_windows = args.setup

os.makedirs(out_dir, exist_ok=True)

cap = cv2.VideoCapture(args.device)
if not cap.isOpened():
    print(f"Cannot open device {args.device}.")
    sys.exit(1)

_, init_frame = cap.read()
if init_frame is None:
    print("Device opened but returned no frame.")
    cap.release()
    sys.exit(1)

grey = cv2.cvtColor(init_frame, cv2.COLOR_BGR2GRAY)
grey = resize_width(grey, ANALYSIS_WIDTH)
grey = cv2.GaussianBlur(grey, (5, 5), 0)
prev_grey = grey
pixel_count = grey.shape[0] * grey.shape[1]

cam_h, cam_w = init_frame.shape[:2]
rec = Recorder(height=cam_h, width=cam_w, fps=args.framerate)

recording = False
motion_count = 0
cooldown_until = 0
last_motion = 0.0

print(f"device={args.device} threshold={thresh} min-frames={min_frames} "
      f"post-capture={args.post_capture}s outdir={out_dir} setup={show_windows} verbose={args.verbose}")
print("Press 'h' to hide windows, ESC to quit." if show_windows
      else "Headless. Press Ctrl+C to quit.")

try:
    while True:
        grabbed, frame = cap.read()
        if not grabbed:
            continue

        grey = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        grey = resize_width(grey, ANALYSIS_WIDTH)
        grey = cv2.GaussianBlur(grey, (5, 5), 0)
        mask = cv2.absdiff(grey, prev_grey)
        prev_grey = grey

        mask = cv2.threshold(mask, 25, 255, cv2.THRESH_BINARY)[1]
        delta = (np.count_nonzero(mask) + 1) / (pixel_count + 1)
        motion_count = max(0, motion_count + (1 if delta > thresh else -5))

        now = time.time()
        if delta > thresh:
            last_motion = now

        if args.verbose:
            tail_left = max(0.0, last_motion + args.post_capture - now) if recording else 0.0
            print(f"delta={delta:.5f} count={motion_count} rec={recording} post={tail_left:.1f}s")

        if motion_count > min_frames:
            if not recording and now >= cooldown_until:
                out_path = os.path.join(out_dir, f"video_{datetime.datetime.now():%H_%M_%S}.mp4")
                rec.start(out_path)
                recording = True
                print("==START==")

        if recording:
            rec.add(frame)
            if motion_count == 0 and now >= last_motion + args.post_capture:
                print(f"==STOP== {rec.path}")
                rec.stop()
                recording = False
                cooldown_until = now + 3

        if show_windows:
            cv2.imshow('delta', mask)
            cv2.imshow('frame', frame)
            key = cv2.waitKey(30) & 0xff
            if key == 27:
                break
            if key == ord('h'):
                cv2.destroyAllWindows()
                show_windows = False
                print("(preview hidden, Ctrl+C to quit)")
except KeyboardInterrupt:
    pass
finally:
    if recording:
        rec.stop()
    cap.release()
    if show_windows:
        cv2.destroyAllWindows()
