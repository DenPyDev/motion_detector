Made in 2021 updated in 2026 Motion-triggered webcam recorder

## Install

```bash
pip install -r requirements.txt
```

On Debian/Ubuntu/Pi: `sudo apt install libgl1 libglib2.0-0`

## Flags

| Short | Long | Metavar | Default | Description |
|-------|------|---------|---------|-------------|
| `-l` | `--list-devices` | | | List available video devices and exit |
| `-d` | `--device` | `INDEX` | `0` | Video device index |
| `-o` | `--output-dir` | `DIR` | `record/` | Directory for recorded video files |
| `-f` | `--framerate` | `FPS` | `20` | Recording frame rate |
| `-t` | `--threshold` | `RATIO` | `0.02` | Changed-pixel ratio to detect motion |
| `-m` | `--minimum-motion-frames` | `COUNT` | `15` | Consecutive motion frames before recording starts |
| `-p` | `--post-capture` | `SECONDS` | `0` | Keep recording N seconds after motion stops |
| `-s` | `--setup` | | | Show preview windows for tuning |
| `-v` | `--verbose` | | | Print motion diagnostics every frame |

## Quick start

```bash
# list devices
python3 recorder.py -l

# run with defaults (headless)
python3 recorder.py

# tune threshold: watch delta= output while moving in front of the camera
python3 recorder.py -s -v

# typical config
python3 recorder.py -d 0 -t 0.02 -m 15 -p 30 -o record/

# long form
python3 recorder.py \
  --device 0 \
  --threshold 0.02 \
  --minimum-motion-frames 15 \
  --post-capture 30 \
  --output-dir record/
```

## Tuning

Run `-v` and watch `delta=` while moving in front of the camera:

```bash
python3 recorder.py -v
```

```
device=0 threshold=0.02 min-frames=15 post-capture=0.0s outdir=record/ setup=False verbose=True
Headless. Press Ctrl+C to quit.
delta=0.00041 count=0 rec=False post=0.0s
delta=0.00039 count=0 rec=False post=0.0s
delta=0.02341 count=1 rec=False post=0.0s
...
==START==
delta=0.04203 count=16 rec=True post=0.0s
...
==STOP== record/video_12_34_56.mp4
```

Pick `-t` between your noise floor (nothing moving) and your signal (motion you care about). Too many false triggers from shadows: raise `-t` or `-m`. Missing short motion: lower `-m`.

`-p` keeps recording after motion stops and resets the timer on each new detection - useful to avoid clipping the end of an event.

## `run.sh`

Creates `.venv`, installs deps on first run, forwards all flags:

```bash
./run.sh -l
./run.sh -d 0 -t 0.01 -v
./run.sh -d 0 -t 0.01 -m 10 -p 30
```

## Setup / preview windows

Pass `-s` to open `frame` (live camera) and `delta` (motion mask) windows. Useful for pointing the camera and picking a threshold.

- `h` - hide windows (recording keeps running)
- `Esc` - quit
