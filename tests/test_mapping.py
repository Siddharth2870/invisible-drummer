"""
Tests for GestureMapper trigger logic.
Run with: uv run pytest
"""

import time
from invisible_drummer.mapping import GestureMapper, VELOCITY_THRESHOLD, COOLDOWN_SECONDS


def make_landmark(index: int, y: float) -> dict:
    return {"index": index, "x": 0.5, "y": y, "z": 0.0}


def landmarks_at(y: float) -> list[dict]:
    return [make_landmark(i, y) for i in [4, 8, 12, 16, 20]]


def test_no_trigger_on_upward_motion():
    mapper = GestureMapper()
    mapper.process(landmarks_at(0.5))
    result = mapper.process(landmarks_at(0.3))  # moving up (y decreases)
    assert result == []


def test_trigger_on_downward_tap():
    mapper = GestureMapper()
    mapper.process(landmarks_at(0.4))
    result = mapper.process(landmarks_at(0.4 + VELOCITY_THRESHOLD + 0.01))
    assert len(result) > 0


def test_cooldown_prevents_retrigger():
    mapper = GestureMapper()
    mapper.process(landmarks_at(0.4))
    mapper.process(landmarks_at(0.4 + VELOCITY_THRESHOLD + 0.01))  # triggers
    result = mapper.process(landmarks_at(0.4 + VELOCITY_THRESHOLD * 2))  # still moving down
    assert result == []  # cooldown active


def test_retrigger_after_cooldown():
    mapper = GestureMapper()
    mapper.process(landmarks_at(0.4))
    mapper.process(landmarks_at(0.4 + VELOCITY_THRESHOLD + 0.01))  # first trigger
    mapper.process(landmarks_at(0.3))  # lift back up (resets triggered flag)

    time.sleep(COOLDOWN_SECONDS + 0.05)

    result = mapper.process(landmarks_at(0.3 + VELOCITY_THRESHOLD + 0.01))  # second tap
    assert len(result) > 0


def test_specific_drum_mapping():
    mapper = GestureMapper()
    # Only move index finger tip (landmark 8 → hihat)
    base = [make_landmark(i, 0.4) for i in [4, 8, 12, 16, 20]]
    mapper.process(base)

    moved = [make_landmark(i, 0.4) for i in [4, 12, 16, 20]]
    moved.append(make_landmark(8, 0.4 + VELOCITY_THRESHOLD + 0.01))
    result = mapper.process(moved)

    assert "hihat" in result
