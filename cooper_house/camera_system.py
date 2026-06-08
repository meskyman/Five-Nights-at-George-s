"""Security camera UI and room rendering."""

from __future__ import annotations

import random

import pygame

from .settings import COLORS, HEIGHT, ROOMS, WIDTH


class CameraSystem:
    """Draws the monitor and tracks the selected camera."""

    def __init__(self, font: pygame.font.Font, small_font: pygame.font.Font, george_image: pygame.Surface | None = None):
        self.font = font
        self.small_font = small_font
        self.george_image = george_image
        self.rooms = ROOMS
        self.selected_index = 0
        self.static_timer = 0.0
        self.glitch_offset = 0

    @property
    def selected_room(self) -> str:
        return self.rooms[self.selected_index]

    def select(self, index: int) -> None:
        self.selected_index = max(0, min(len(self.rooms) - 1, index))
        self.static_timer = 0.25

    def update(self, dt: float) -> None:
        self.static_timer = max(0.0, self.static_timer - dt)
        if random.random() < 0.08:
            self.glitch_offset = random.randint(-8, 8)
        else:
            self.glitch_offset = 0

    def draw(self, surface: pygame.Surface, george_room: str, event_text: str | None) -> None:
        """Render monitor view, map buttons, VHS noise, and room contents."""

        surface.fill((7, 9, 8))
        room = self.selected_room
        feed = pygame.Rect(38, 42, 694, 470)
        pygame.draw.rect(surface, (16, 22, 18), feed)
        pygame.draw.rect(surface, (85, 110, 95), feed, 2)

        self._draw_room_feed(surface, feed, room, george_room)
        self._draw_camera_buttons(surface)
        self._draw_overlay(surface, room)

        if event_text:
            self._draw_event_banner(surface, event_text)

        if self.static_timer > 0:
            self._draw_static(surface, intensity=140)
        else:
            self._draw_static(surface, intensity=34)

    def _draw_room_feed(self, surface: pygame.Surface, feed: pygame.Rect, room: str, george_room: str) -> None:
        # Each room has a slightly different arrangement of placeholder shapes.
        pygame.draw.rect(surface, (23, 25, 22), feed.inflate(-18, -18))
        pygame.draw.line(surface, (60, 65, 58), (feed.left + 10, feed.bottom - 80), (feed.right - 10, feed.bottom - 80), 3)

        label = self.font.render(room.upper(), True, COLORS["white"])
        surface.blit(label, (feed.left + 18 + self.glitch_offset, feed.top + 16))

        seed = self.rooms.index(room) * 41
        rng = random.Random(seed)
        for _ in range(7):
            x = rng.randint(feed.left + 55, feed.right - 110)
            y = rng.randint(feed.top + 105, feed.bottom - 110)
            w = rng.randint(42, 105)
            h = rng.randint(24, 70)
            color = rng.choice([(45, 46, 41), (64, 55, 47), (36, 48, 54), (72, 71, 63)])
            pygame.draw.rect(surface, color, (x, y, w, h), border_radius=2)

        if room == george_room:
            self._draw_george_shadow(surface, feed)

        if room in ("Sheldon's Room", "Missy's Room") and random.random() < 0.3:
            msg = self.small_font.render("FAMILY TAPE DAMAGED", True, COLORS["red"])
            surface.blit(msg, (feed.left + 30, feed.bottom - 42))

    def _draw_george_shadow(self, surface: pygame.Surface, feed: pygame.Rect) -> None:
        x = feed.centerx + random.randint(-8, 8)
        y = feed.centery + random.randint(-6, 6)
        if self.george_image:
            height = 230 + random.randint(-8, 12)
            width = max(1, int(height * self.george_image.get_width() / self.george_image.get_height()))
            image = pygame.transform.smoothscale(self.george_image, (width, height))
            if random.random() < 0.35:
                image = self._glitch_image(image)
            image.set_alpha(205)
            surface.blit(image, image.get_rect(center=(x, y - 8)))
            return

        pygame.draw.ellipse(surface, (8, 8, 8), (x - 50, y - 72, 100, 158))
        pygame.draw.circle(surface, (18, 18, 16), (x, y - 92), 36)
        pygame.draw.circle(surface, (235, 235, 210), (x - 13, y - 98), 4)
        pygame.draw.circle(surface, (235, 235, 210), (x + 13, y - 98), 4)
        pygame.draw.line(surface, COLORS["red"], (x - 20, y - 72), (x + 20, y - 70), 2)

    def _glitch_image(self, image: pygame.Surface) -> pygame.Surface:
        glitched = image.copy()
        for _ in range(5):
            y = random.randrange(0, max(1, glitched.get_height() - 5))
            h = min(random.randint(3, 10), glitched.get_height() - y)
            band = glitched.subsurface((0, y, glitched.get_width(), h)).copy()
            glitched.blit(band, (random.randint(-18, 18), y))
        return glitched

    def _draw_camera_buttons(self, surface: pygame.Surface) -> None:
        panel = pygame.Rect(760, 56, 224, 470)
        pygame.draw.rect(surface, COLORS["panel"], panel)
        pygame.draw.rect(surface, (90, 92, 84), panel, 2)

        title = self.small_font.render("CAMERA ROUTER", True, COLORS["green"])
        surface.blit(title, (panel.left + 18, panel.top + 16))

        for i, room in enumerate(self.rooms):
            y = panel.top + 56 + i * 46
            rect = pygame.Rect(panel.left + 18, y, 188, 34)
            selected = i == self.selected_index
            pygame.draw.rect(surface, (42, 70, 52) if selected else (28, 32, 30), rect, border_radius=3)
            pygame.draw.rect(surface, COLORS["green"] if selected else (74, 76, 70), rect, 1, border_radius=3)
            text = self.small_font.render(f"{i + 1}. {room}", True, COLORS["white"] if selected else (165, 170, 158))
            surface.blit(text, (rect.left + 10, rect.top + 8))

    def _draw_overlay(self, surface: pygame.Surface, room: str) -> None:
        rec = self.small_font.render("REC  SP", True, COLORS["red"])
        timestamp = self.small_font.render(f"COOPER HOUSE / {room}", True, COLORS["white"])
        surface.blit(rec, (48, 536))
        surface.blit(timestamp, (WIDTH - timestamp.get_width() - 44, 536))

        for y in range(0, HEIGHT, 5):
            pygame.draw.line(surface, (0, 0, 0), (0, y), (WIDTH, y), 1)

    def _draw_event_banner(self, surface: pygame.Surface, text: str) -> None:
        rect = pygame.Rect(0, 252, WIDTH, 92)
        pygame.draw.rect(surface, (15, 0, 0), rect)
        pygame.draw.rect(surface, COLORS["red"], rect, 3)
        msg = self.font.render(text[:58], True, COLORS["white"])
        surface.blit(msg, msg.get_rect(center=rect.center))

    def _draw_static(self, surface: pygame.Surface, intensity: int) -> None:
        for _ in range(intensity):
            x = random.randrange(0, WIDTH)
            y = random.randrange(0, HEIGHT)
            length = random.randrange(8, 80)
            shade = random.randrange(35, 220)
            pygame.draw.line(surface, (shade, shade, shade), (x, y), (x + length, y), 1)
