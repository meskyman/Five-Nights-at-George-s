"""Jumpscare rendering and timing."""

from __future__ import annotations

import random

import pygame

from .audio import play, play_random
from .settings import COLORS, HEIGHT, WIDTH


class JumpscareManager:
    """Runs a short animated jumpscare before the game over screen."""

    def __init__(self, font: pygame.font.Font, small_font: pygame.font.Font, sounds, george_image: pygame.Surface | None = None):
        self.font = font
        self.small_font = small_font
        self.sounds = sounds
        self.george_image = george_image
        self.active = False
        self.timer = 0.0
        self.duration = 2.2
        self.variant = "door"

    def start(self) -> None:
        if not self.active:
            self.active = True
            self.timer = 0.0
            self.variant = random.choice(["door", "power", "broadcast"])
            if self.sounds.death_mp3s:
                play_random(self.sounds.death_mp3s, volume=1.0)
            else:
                play(self.sounds.scream)

    def reset(self) -> None:
        self.active = False
        self.timer = 0.0

    def update(self, dt: float) -> bool:
        if not self.active:
            return False
        self.timer += dt
        return self.timer >= self.duration

    def draw(self, surface: pygame.Surface) -> None:
        progress = min(1.0, self.timer / self.duration)
        shake = int(28 * (1.0 - progress)) + random.randint(-8, 8)
        surface.fill(COLORS["black"])

        # Distorted close-up face built from primitives. The variants share the
        # same structure but alter scale, color, captions, and noise density.
        cx = WIDTH // 2 + random.randint(-shake, shake)
        cy = HEIGHT // 2 + random.randint(-shake, shake)
        variant_scale = {"door": 1.0, "power": 1.16, "broadcast": 0.9}[self.variant]
        scale = (1.0 + progress * 1.2) * variant_scale
        if self.george_image:
            height = int(390 * scale)
            width = max(1, int(height * self.george_image.get_width() / self.george_image.get_height()))
            image = pygame.transform.smoothscale(self.george_image, (width, height))
            image = self._heavy_glitch(image)
            surface.blit(image, image.get_rect(center=(cx, cy)))
        else:
            face = pygame.Rect(0, 0, int(260 * scale), int(330 * scale))
            face.center = (cx, cy)
            face_color = (18, 16, 14) if self.variant != "broadcast" else (30, 30, 26)
            pygame.draw.ellipse(surface, face_color, face)
            pygame.draw.ellipse(surface, (40, 34, 30), face, 6)

            eye_y = cy - int(62 * scale)
            eye_dx = int(62 * scale)
            for ex in (cx - eye_dx, cx + eye_dx):
                pygame.draw.circle(surface, COLORS["white"], (ex, eye_y), int(20 * scale))
                pygame.draw.circle(surface, COLORS["red"], (ex + random.randint(-3, 3), eye_y), int(8 * scale))

            mouth = pygame.Rect(0, 0, int(132 * scale), int(48 * scale))
            mouth.center = (cx, cy + int(78 * scale))
            pygame.draw.rect(surface, COLORS["black"], mouth)
            pygame.draw.rect(surface, COLORS["red"], mouth, 3)

        if random.random() < 0.7:
            captions = {
                "door": "GEORGE IS HOME",
                "power": "NO POWER / NO DOOR",
                "broadcast": "THIS IS NOT A TEST",
            }
            text = self.font.render(captions[self.variant], True, COLORS["red"])
            surface.blit(text, text.get_rect(center=(WIDTH // 2 + shake, 74)))

        noise = 180 if self.variant != "broadcast" else 260
        for _ in range(noise):
            y = random.randrange(0, HEIGHT)
            x = random.randrange(0, WIDTH)
            color = random.choice([COLORS["red"], COLORS["white"], (0, 0, 0)])
            pygame.draw.line(surface, color, (x, y), (x + random.randrange(8, 90), y), 1)

    def _heavy_glitch(self, image: pygame.Surface) -> pygame.Surface:
        glitched = image.copy()
        for _ in range(12):
            y = random.randrange(0, max(1, glitched.get_height() - 6))
            h = min(random.randint(4, 18), glitched.get_height() - y)
            band = glitched.subsurface((0, y, glitched.get_width(), h)).copy()
            glitched.blit(band, (random.randint(-36, 36), y))
        if self.variant == "broadcast":
            glitched.set_alpha(220)
        return glitched
