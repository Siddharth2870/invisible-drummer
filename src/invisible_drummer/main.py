"""
main.py
FastAPI application entry point.

Architecture:
  - GestureTracker runs in a background daemon thread, writing landmarks to GestureState
  - A FastAPI background task polls GestureState, runs GestureMapper, triggers SoundEngine
  - A WebSocket endpoint streams trigger events to the browser for visual feedback
  - Static files and the index.html template are served by FastAPI
"""

import asyncio
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pathlib import Path

from invisible_drummer.gesture import GestureTracker, GestureState
from invisible_drummer.mapping import GestureMapper
from invisible_drummer.sound import SoundEngine

# ── Shared state ──────────────────────────────────────────────────────────────

gesture_state = GestureState()
gesture_tracker = GestureTracker(gesture_state)
gesture_mapper = GestureMapper()
sound_engine = SoundEngine()

# Connected WebSocket clients
clients: list[WebSocket] = []


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    sound_engine.load()
    gesture_tracker.start()
    task = asyncio.create_task(gesture_loop())
    yield
    gesture_tracker.stop()
    task.cancel()
    sound_engine.shutdown()


# ── FastAPI app ───────────────────────────────────────────────────────────────

app = FastAPI(lifespan=lifespan)

BASE_DIR = Path(__file__).parent.parent.parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    return (BASE_DIR / "templates" / "index.html").read_text()


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    clients.append(websocket)
    try:
        while True:
            await websocket.receive_text()  # keep alive
    except WebSocketDisconnect:
        clients.remove(websocket)


# ── Gesture loop ──────────────────────────────────────────────────────────────

async def gesture_loop():
    """
    Polls gesture state at ~60fps, maps landmarks to drum triggers,
    plays audio, and broadcasts events to WebSocket clients.
    """
    while True:
        landmarks = gesture_state.read()
        if landmarks:
            triggered = gesture_mapper.process(landmarks)
            for drum in triggered:
                sound_engine.play(drum)
                await broadcast({"type": "trigger", "drum": drum})

            # Always broadcast landmark positions for visual feedback
            await broadcast({
                "type": "landmarks",
                "data": landmarks,
                "frame": {
                    "width": gesture_state.frame_shape[1],
                    "height": gesture_state.frame_shape[0],
                }
            })

        await asyncio.sleep(1 / 60)


async def broadcast(message: dict):
    import json
    dead = []
    for client in clients:
        try:
            await client.send_text(json.dumps(message))
        except Exception:
            dead.append(client)
    for d in dead:
        clients.remove(d)


# ── Entry point ───────────────────────────────────────────────────────────────

def start():
    uvicorn.run("invisible_drummer.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    start()
