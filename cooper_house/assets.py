"""Asset loading helpers with PyInstaller support."""

from __future__ import annotations

import sys
from pathlib import Path

import pygame


def resource_path(relative_path: str) -> Path:
    """Return a resource path for source runs and PyInstaller builds."""

    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base / relative_path


def load_george_image() -> pygame.Surface | None:
    """Load the George image if it exists, otherwise let the game use fallbacks."""

    path = resource_path("assets/george.jpg")
    if not path.exists():
        return None
    try:
        return pygame.image.load(str(path)).convert_alpha()
    except pygame.error:
        return None
