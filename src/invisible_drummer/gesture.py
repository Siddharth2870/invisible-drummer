"""
gesture.py
Runs MediaPipe Hands on webcam frames captured via OpenCV.
Runs in a background thread; exposes latest landmark data via a shared state object.
"""

import threading
import cv2
import mediapipe as mp
from dataclasses import dataclass, field


@dataclass
class GestureState:
    """Shared state between the gesture thread and the main app."""
    landmarks: list[dict] = field(default_factory=list)   # latest hand landmarks
    frame_shape: tuple[int, int] = (480, 640)             # (height, width)
    running: bool = False
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def update(self, landmarks: list[dict]):
        with self._lock:
            self.landmarks = landmarks

    def read(self) -> list[dict]:
        with self._lock:
            return list(self.landmarks)


class GestureTracker:
    def __init__(self, state: GestureState, camera_index: int = 0):
        self.state = state
        self.camera_index = camera_index
        self._thread: threading.Thread | None = None

        self._mp_hands = mp.solutions.hands
        self._hands = self._mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6,
        )

    def start(self):
        self.state.running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self.state.running = False
        if self._thread:
            self._thread.join(timeout=2.0)

    def _run(self):
        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            print("[gesture] ERROR: Could not open camera.")
            self.state.running = False
            return

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        while self.state.running:
            ret, frame = cap.read()
            if not ret:
                continue

            # Flip horizontally for mirror view
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            self.state.frame_shape = (h, w)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self._hands.process(rgb)

            landmarks: list[dict] = []
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    for idx, lm in enumerate(hand_landmarks.landmark):
                        landmarks.append({
                            "index": idx,
                            "x": lm.x,   # normalized 0–1
                            "y": lm.y,   # normalized 0–1
                            "z": lm.z,
                        })
                    break  # only process first hand

            self.state.update(landmarks)

        cap.release()
        self._hands.close()
        print("[gesture] Camera released.")
