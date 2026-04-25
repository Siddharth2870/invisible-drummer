# Invisible Drummer

Real-time hand gesture drumming using MediaPipe hand landmark tracking, FastAPI, and pygame audio synthesis. Point your camera at your hand and tap your fingers to trigger drum sounds — no hardware required.

---

## How it works

1. **MediaPipe Hands** tracks 21 hand landmarks from your webcam at ~60fps
2. **Gesture mapper** detects downward tap velocity per fingertip and fires trigger events
3. **pygame mixer** plays pre-loaded `.wav` samples with low latency (~256 sample buffer)
4. **FastAPI + WebSocket** streams landmark positions and trigger events to the browser
5. **Canvas overlay** renders the hand skeleton and highlights active fingers in real time

### Finger → drum mapping

| Finger | Drum   |
|--------|--------|
| Index  | Hi-hat |
| Middle | Snare  |
| Ring   | Kick   |
| Pinky  | Tom    |
| Thumb  | Clap   |

---

## Setup

### 1. Install dependencies

Requires Python 3.11+ and [uv](https://github.com/astral-sh/uv).

```bash
git clone https://github.com/yourname/invisible-drummer
cd invisible-drummer
uv sync
```

### 2. Add drum samples

Download free `.wav` samples from [freesound.org](https://freesound.org) and place them in `assets/sounds/`:

```
assets/sounds/
├── kick.wav
├── snare.wav
├── hihat.wav
├── tom.wav
└── clap.wav
```

Recommended search terms on Freesound: `"kick drum one shot"`, `"snare hit dry"`, `"closed hihat"`.

### 3. Run

```bash
uv run drummer
```

Open [http://localhost:8000](http://localhost:8000) in your browser. Allow camera access when prompted.

---

## Project structure

```
invisible-drummer/
├── src/invisible_drummer/
│   ├── main.py        # FastAPI app, WebSocket, gesture loop
│   ├── gesture.py     # MediaPipe tracking in background thread
│   ├── mapping.py     # Landmark → drum trigger logic
│   └── sound.py       # pygame audio engine
├── static/
│   ├── css/style.css
│   └── js/app.js      # Webcam, WebSocket, canvas overlay, visualizer
├── templates/
│   └── index.html
├── assets/sounds/     # Place your .wav files here
└── pyproject.toml
```

---

## Tuning

Two constants in `mapping.py` control sensitivity:

| Constant | Default | Effect |
|----------|---------|--------|
| `VELOCITY_THRESHOLD` | `0.015` | Lower = more sensitive (triggers on lighter taps) |
| `COOLDOWN_SECONDS` | `0.18` | Lower = faster re-trigger, higher = fewer accidentals |

---

## Tech stack

- [MediaPipe Hands](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker) — hand landmark detection
- [FastAPI](https://fastapi.tiangolo.com) + [uvicorn](https://www.uvicorn.org) — async backend + WebSocket
- [pygame](https://www.pygame.org) — low-latency audio playback
- [OpenCV](https://opencv.org) — webcam capture
- Web Audio / Canvas API — browser-side rendering
