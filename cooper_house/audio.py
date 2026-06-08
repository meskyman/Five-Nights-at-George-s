"""Procedural audio helpers.

The game is required to run without external assets, so all effects are built
from generated wave data. If the mixer is unavailable, the game simply runs
silently instead of crashing.
"""

from __future__ import annotations

import math
import random
import struct
from dataclasses import dataclass

import pygame

from .assets import resource_path


@dataclass
class SoundBank:
    """Small collection of reusable procedural sounds."""

    enabled: bool
    static: pygame.mixer.Sound | None = None
    buzz: pygame.mixer.Sound | None = None
    thump: pygame.mixer.Sound | None = None
    scream: pygame.mixer.Sound | None = None
    click: pygame.mixer.Sound | None = None
    alert: pygame.mixer.Sound | None = None
    ambient_mp3s: list[pygame.mixer.Sound] | None = None
    death_mp3s: list[pygame.mixer.Sound] | None = None


def _make_sound(samples: list[int], volume: float = 1.0) -> pygame.mixer.Sound:
    raw = bytearray()
    for sample in samples:
        sample = max(-32767, min(32767, int(sample * volume)))
        raw.extend(struct.pack("<h", sample))
    return pygame.mixer.Sound(buffer=bytes(raw))


def _tone(freq: float, seconds: float, sample_rate: int = 44100, volume: float = 0.4) -> pygame.mixer.Sound:
    samples = []
    for i in range(int(seconds * sample_rate)):
        t = i / sample_rate
        wave = math.sin(2 * math.pi * freq * t)
        samples.append(int(wave * 32767))
    return _make_sound(samples, volume)


def _noise(seconds: float, sample_rate: int = 44100, volume: float = 0.35) -> pygame.mixer.Sound:
    samples = [random.randint(-32767, 32767) for _ in range(int(seconds * sample_rate))]
    return _make_sound(samples, volume)


def _scream(seconds: float = 1.1, sample_rate: int = 44100) -> pygame.mixer.Sound:
    samples = []
    for i in range(int(seconds * sample_rate)):
        t = i / sample_rate
        freq = 720 + 260 * math.sin(t * 28) + 180 * random.random()
        envelope = max(0.0, 1.0 - t / seconds)
        wave = math.sin(2 * math.pi * freq * t) + random.uniform(-0.6, 0.6)
        samples.append(int(wave * 32767 * envelope))
    return _make_sound(samples, 0.55)


def load_sounds() -> SoundBank:
    """Initialize pygame audio and return generated sound effects."""

    try:
        pygame.mixer.pre_init(44100, -16, 1, 512)
        pygame.mixer.init()
    except pygame.error:
        return SoundBank(enabled=False)

    bank = SoundBank(enabled=True)
    bank.static = _noise(1.0, volume=0.22)
    bank.buzz = _tone(58, 0.9, volume=0.25)
    bank.thump = _tone(82, 0.18, volume=0.65)
    bank.scream = _scream()
    bank.click = _tone(880, 0.04, volume=0.25)
    bank.alert = _tone(440, 0.35, volume=0.45)
    bank.ambient_mp3s = _load_mp3_folder("assets/sounds")
    bank.death_mp3s = list(bank.ambient_mp3s)
    return bank


def play(sound: pygame.mixer.Sound | None) -> None:
    """Play a sound only when it exists."""

    if sound:
        sound.play()


def play_random(sounds: list[pygame.mixer.Sound] | None, volume: float = 0.8) -> None:
    """Play a random sound from a loaded list."""

    if not sounds:
        return
    sound = random.choice(sounds)
    sound.set_volume(volume)
    sound.play()


def _load_mp3_folder(relative_folder: str) -> list[pygame.mixer.Sound]:
    """Load all MP3 files in a resource folder, skipping unreadable files."""

    folder = resource_path(relative_folder)
    loaded: list[pygame.mixer.Sound] = []
    if not folder.exists():
        return loaded

    for path in sorted(folder.glob("*.mp3")):
        try:
            sound = pygame.mixer.Sound(str(path))
            sound.set_volume(0.8)
            loaded.append(sound)
        except pygame.error:
            continue
    return loaded
