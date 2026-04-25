"""
Tests for gesture state thread safety and landmark parsing.
Run with: uv run pytest
"""

import threading
import time
from invisible_drummer.gesture import GestureState


def test_gesture_state_thread_safety():
    state = GestureState()
    errors = []

    def writer():
        for i in range(100):
            state.update([{"index": i % 21, "x": 0.5, "y": float(i) / 100, "z": 0.0}])
            time.sleep(0.001)

    def reader():
        for _ in range(100):
            try:
                data = state.read()
                assert isinstance(data, list)
            except Exception as e:
                errors.append(e)
            time.sleep(0.001)

    t1 = threading.Thread(target=writer)
    t2 = threading.Thread(target=reader)
    t1.start(); t2.start()
    t1.join(); t2.join()

    assert not errors, f"Thread safety errors: {errors}"


def test_gesture_state_initial():
    state = GestureState()
    assert state.read() == []
    assert state.running is False
