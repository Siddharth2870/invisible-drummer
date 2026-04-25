"""
mapping.py
Translates raw MediaPipe landmark coordinates into drum trigger events.

Each drum is mapped to a specific fingertip landmark. A trigger fires when:
  - The fingertip's y-coordinate drops below a threshold (downward tap motion)
  - The velocity of that landmark exceeds a minimum threshold
  - A cooldown has elapsed since the last trigger (prevents re-triggering on hold)

Landmark indices (MediaPipe Hands):
  4  = thumb tip
  8  = index finger tip
  12 = middle finger tip
  16 = ring finger tip
  20 = pinky tip
  0  = wrist
"""

import time
from dataclasses import dataclass, field

# MediaPipe landmark indices
WRIST = 0
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_TIP = 12
RING_TIP = 16
PINKY_TIP = 20

# Drum mapping: landmark index → drum name
LANDMARK_TO_DRUM: dict[int, str] = {
    INDEX_TIP: "hihat",
    MIDDLE_TIP: "snare",
    RING_TIP: "kick",
    PINKY_TIP: "tom",
    THUMB_TIP: "clap",
}

VELOCITY_THRESHOLD = 0.015   # minimum y-delta to count as a tap (normalized coords)
COOLDOWN_SECONDS = 0.18       # min time between triggers per finger


@dataclass
class FingerState:
    prev_y: float = 0.0
    last_trigger_time: float = 0.0
    triggered: bool = False


@dataclass
class GestureMapper:
    _states: dict[int, FingerState] = field(default_factory=dict)

    def __post_init__(self):
        for lm_idx in LANDMARK_TO_DRUM:
            self._states[lm_idx] = FingerState()

    def process(self, landmarks: list[dict]) -> list[str]:
        """
        Given a list of landmark dicts with keys 'index', 'x', 'y', 'z',
        return a list of drum names that were triggered this frame.
        """
        now = time.monotonic()
        lm_by_index = {lm["index"]: lm for lm in landmarks}
        triggered_drums: list[str] = []

        for lm_idx, drum in LANDMARK_TO_DRUM.items():
            if lm_idx not in lm_by_index:
                continue

            current_y = lm_by_index[lm_idx]["y"]
            state = self._states[lm_idx]
            velocity = current_y - state.prev_y  # positive = moving downward

            cooldown_elapsed = (now - state.last_trigger_time) >= COOLDOWN_SECONDS

            if velocity > VELOCITY_THRESHOLD and cooldown_elapsed and not state.triggered:
                triggered_drums.append(drum)
                state.last_trigger_time = now
                state.triggered = True
            elif velocity <= 0:
                state.triggered = False  # reset on upward motion

            state.prev_y = current_y

        return triggered_drums
