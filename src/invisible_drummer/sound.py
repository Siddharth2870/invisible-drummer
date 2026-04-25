"""
sound.py
Loads drum samples and plays them via pygame mixer.
Each drum sound is pre-loaded into a pygame.Sound object for low-latency playback.
"""

import pygame
from pathlib import Path

SAMPLE_DIR = Path(__file__).parent.parent.parent / "assets" / "sounds"

# Map drum name → wav filename
DRUM_SAMPLES: dict[str, str] = {
    "kick":  "kick.wav",
    "snare": "snare.wav",
    "hihat": "hihat.wav",
    "tom":   "tom.wav",
    "clap":  "clap.wav",
}


class SoundEngine:
    def __init__(self):
        pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=256)
        pygame.mixer.init()
        self._sounds: dict[str, pygame.mixer.Sound] = {}

    def load(self):
        missing = []
        for drum, filename in DRUM_SAMPLES.items():
            path = SAMPLE_DIR / filename
            if path.exists():
                self._sounds[drum] = pygame.mixer.Sound(str(path))
                self._sounds[drum].set_volume(0.85)
            else:
                missing.append(str(path))

        if missing:
            print(f"[sound] WARNING: Missing samples:\n  " + "\n  ".join(missing))
            print("[sound] Download free samples from freesound.org and place them in assets/sounds/")

    def play(self, drum: str):
        sound = self._sounds.get(drum)
        if sound:
            sound.play()
        else:
            print(f"[sound] No sample loaded for: {drum}")

    def shutdown(self):
        pygame.mixer.quit()
