"""Main game loop and state machine."""

from __future__ import annotations

import random
import sys

import pygame

from .audio import load_sounds, play, play_random
from .assets import load_george_image
from .camera_system import CameraSystem
from .george_ai import GeorgeAI
from .jumpscare import JumpscareManager
from .player import Player
from .power import PowerManager
from .settings import COLORS, FPS, HEIGHT, NIGHT_AI, NIGHT_SECONDS, ROOMS, TITLE, WIDTH


class Game:
    """Top-level application coordinator.

    The Game object owns the pygame window, state transitions, and all manager
    objects. CameraSystem, GeorgeAI, Player, PowerManager, and JumpscareManager
    are intentionally independent so the project can grow without becoming one
    giant loop.
    """

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("couriernew", 34, bold=True)
        self.small_font = pygame.font.SysFont("couriernew", 18, bold=True)
        self.tiny_font = pygame.font.SysFont("couriernew", 14, bold=True)

        self.sounds = load_sounds()
        self.george_image = load_george_image()
        self.player = Player()
        self.power = PowerManager()
        self.george = GeorgeAI()
        self.camera_system = CameraSystem(self.font, self.small_font, self.george_image)
        self.jumpscare = JumpscareManager(self.font, self.small_font, self.sounds, self.george_image)

        self.state = "title"
        self.running = True
        self.current_night = 1
        self.custom_ai = 8
        self.night_timer = 0.0
        self.transition_timer = 0.0
        self.event_timer = 0.0
        self.event_text: str | None = None
        self.event_display_timer = 0.0
        self.random_sound_timer = random.uniform(8, 18)
        self.warning_flash = 0.0
        self.victory_message = ""
        self.game_over_reason = ""

    def run(self) -> None:
        """Run until the window closes."""

        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.handle_events()
            self.update(dt)
            self.draw()
            pygame.display.flip()

        pygame.quit()
        sys.exit()

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self.handle_keydown(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.handle_click(event.pos)

    def handle_keydown(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            if self.state == "playing":
                self.state = "title"
            else:
                self.running = False
            return

        if self.state == "title":
            if key in (pygame.K_1, pygame.K_RETURN):
                self.start_night(1)
            elif key == pygame.K_2:
                self.state = "custom"
            elif key == pygame.K_3:
                self.running = False
        elif self.state == "custom":
            if key in (pygame.K_LEFT, pygame.K_a):
                self.custom_ai = max(1, self.custom_ai - 1)
            elif key in (pygame.K_RIGHT, pygame.K_d):
                self.custom_ai = min(20, self.custom_ai + 1)
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                self.start_night("Custom", self.custom_ai)
            elif key == pygame.K_BACKSPACE:
                self.state = "title"
        elif self.state == "playing":
            if key in (pygame.K_c, pygame.K_SPACE):
                self.player.camera_open = not self.player.camera_open
                play(self.sounds.click)
            elif key == pygame.K_d and not self.power.depleted:
                self.player.front_door_closed = not self.player.front_door_closed
                play(self.sounds.thump)
            elif key == pygame.K_l and not self.power.depleted:
                self.player.hall_light_on = not self.player.hall_light_on
                play(self.sounds.click)
            elif pygame.K_1 <= key <= pygame.K_8:
                self.camera_system.select(key - pygame.K_1)
                play(self.sounds.static)
        elif self.state in ("victory", "game_over"):
            if key == pygame.K_RETURN:
                self.state = "title"

    def handle_click(self, pos: tuple[int, int]) -> None:
        if self.state == "playing":
            x, y = pos
            if 26 <= x <= 184 and 570 <= y <= 620:
                self.player.camera_open = not self.player.camera_open
                play(self.sounds.click)
            elif 210 <= x <= 368 and 570 <= y <= 620 and not self.power.depleted:
                self.player.front_door_closed = not self.player.front_door_closed
                play(self.sounds.thump)
            elif 394 <= x <= 552 and 570 <= y <= 620 and not self.power.depleted:
                self.player.hall_light_on = not self.player.hall_light_on
                play(self.sounds.click)

    def start_night(self, night: int | str, custom_ai: int | None = None) -> None:
        """Reset managers and enter the pre-night transition."""

        self.current_night = night
        difficulty = custom_ai if custom_ai is not None else NIGHT_AI[int(night)]
        self.player.reset()
        self.power.reset()
        self.george.reset(difficulty)
        self.jumpscare.reset()
        self.night_timer = 0.0
        self.transition_timer = 3.0
        self.event_timer = random.uniform(16, 32)
        self.event_text = None
        self.event_display_timer = 0.0
        self.random_sound_timer = random.uniform(8, 18)
        self.warning_flash = 0.0
        self.state = "transition"
        play(self.sounds.buzz)

    def update(self, dt: float) -> None:
        if self.state == "transition":
            self.transition_timer -= dt
            if self.transition_timer <= 0:
                self.state = "playing"
        elif self.state == "playing":
            self.update_playing(dt)
        elif self.state == "jumpscare":
            if self.jumpscare.update(dt):
                self.state = "game_over"
                self.game_over_reason = "The tape ends before morning."

    def update_playing(self, dt: float) -> None:
        self.night_timer += dt
        self.george.update_visual_timers(dt)
        self.camera_system.update(dt)

        if self.power.depleted:
            self.player.force_power_outage()

        self.power.update(
            dt,
            cameras=self.player.camera_open,
            door=self.player.front_door_closed,
            light=self.player.hall_light_on,
            monitor_noise=self.event_display_timer > 0,
        )

        result = self.george.update(
            dt,
            door_closed=self.player.front_door_closed,
            power_out=self.power.depleted,
        )
        if result == "attack":
            self.start_jumpscare("George reached the office.")
            return

        if self.george.current_room == "Front Door" and not self.player.front_door_closed:
            self.warning_flash = max(self.warning_flash, 0.4)
        self.warning_flash = max(0.0, self.warning_flash - dt)

        self.update_analog_events(dt)
        self.update_random_sounds(dt)

        if self.night_timer >= NIGHT_SECONDS:
            self.complete_night()

    def update_random_sounds(self, dt: float) -> None:
        """Scatter imported MP3 stingers unpredictably through the night."""

        self.random_sound_timer -= dt
        if self.random_sound_timer > 0:
            return

        if self.sounds.ambient_mp3s:
            # More aggressive nights trigger the imported sounds a little more
            # often, but a random roll keeps them from feeling scheduled.
            chance = min(0.82, 0.38 + self.george.difficulty * 0.035)
            if random.random() < chance:
                play_random(self.sounds.ambient_mp3s, volume=random.uniform(0.45, 0.9))
                self.warning_flash = max(self.warning_flash, 0.18)

        self.random_sound_timer = random.uniform(10, max(13, 28 - self.george.difficulty))

    def update_analog_events(self, dt: float) -> None:
        """Trigger random analog horror interruptions."""

        self.event_timer -= dt
        self.event_display_timer = max(0.0, self.event_display_timer - dt)
        if self.event_display_timer <= 0:
            self.event_text = None

        if self.event_timer <= 0:
            self.event_text = random.choice(
                [
                    "EMERGENCY ALERT: REMAIN INSIDE THE COOPER RESIDENCE",
                    "VHS TAPE INTERRUPTION - FAMILY RECORDING 07",
                    "LOCAL NEWS: FATHER SEEN IN BACKYARD AFTER MIDNIGHT",
                    "STATIC MESSAGE: HE KNOWS WHICH ROOM YOU WATCH",
                    "PHOTO CORRUPTION: DINNER TABLE IMAGE RESTORED",
                    "BROADCAST FAILURE: FRONT DOOR SENSOR UNSAFE",
                ]
            )
            self.event_display_timer = random.uniform(2.3, 4.2)
            self.event_timer = random.uniform(18, 42)
            if self.sounds.ambient_mp3s and random.random() < 0.45:
                play_random(self.sounds.ambient_mp3s, volume=0.7)
            else:
                play(random.choice([self.sounds.static, self.sounds.alert, self.sounds.buzz]))

    def start_jumpscare(self, reason: str) -> None:
        self.game_over_reason = reason
        self.jumpscare.start()
        self.state = "jumpscare"

    def complete_night(self) -> None:
        if self.current_night == "Custom":
            self.victory_message = "CUSTOM NIGHT COMPLETE"
            self.state = "victory"
            play(self.sounds.alert)
            return

        night = int(self.current_night)
        if night >= 5:
            self.victory_message = "YOU SURVIVED THE COOPER HOUSE"
            self.state = "victory"
        else:
            self.victory_message = f"6 AM - NIGHT {night} COMPLETE"
            self.start_night(night + 1)

    def draw(self) -> None:
        if self.state == "title":
            self.draw_title()
        elif self.state == "custom":
            self.draw_custom_menu()
        elif self.state == "transition":
            self.draw_transition()
        elif self.state == "playing":
            self.draw_playing()
        elif self.state == "jumpscare":
            self.jumpscare.draw(self.screen)
        elif self.state == "victory":
            self.draw_end_screen(self.victory_message, "PRESS ENTER TO RETURN")
        elif self.state == "game_over":
            self.draw_end_screen("GAME OVER", self.game_over_reason + "  /  PRESS ENTER")

    def draw_title(self) -> None:
        self.screen.fill(COLORS["black"])
        self.draw_vhs_noise(55)
        title = self.font.render("FIVE NIGHTS AT", True, COLORS["white"])
        name = self.font.render("THE COOPER HOUSE", True, COLORS["red"])
        subtitle = self.small_font.render("A fan-made analog horror survival game", True, (160, 160, 148))
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 150)))
        self.screen.blit(name, name.get_rect(center=(WIDTH // 2, 198)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, 238)))

        self.draw_menu_line("1 / ENTER  START NIGHT 1", 334)
        self.draw_menu_line("2          CUSTOM NIGHT", 374)
        self.draw_menu_line("3          QUIT", 414)
        self.draw_menu_line("Controls: C/SPACE cameras, D door, L light, 1-8 cameras, ESC back", 540, tiny=True)

        self.draw_george_portrait(WIDTH // 2, 470, 0.65)
        self.draw_scanlines()

    def draw_custom_menu(self) -> None:
        self.screen.fill((8, 10, 9))
        self.draw_vhs_noise(35)
        title = self.font.render("CUSTOM NIGHT", True, COLORS["white"])
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, 112)))

        label = self.font.render(f"GEORGE AI: {self.custom_ai:02d}", True, COLORS["red"])
        self.screen.blit(label, label.get_rect(center=(WIDTH // 2, 265)))
        hint = self.small_font.render("LEFT/RIGHT adjusts aggression. ENTER starts. BACKSPACE returns.", True, COLORS["white"])
        self.screen.blit(hint, hint.get_rect(center=(WIDTH // 2, 346)))
        self.draw_george_portrait(WIDTH // 2, 486, 0.75)
        self.draw_scanlines()

    def draw_transition(self) -> None:
        self.screen.fill(COLORS["black"])
        text = f"NIGHT {self.current_night}" if self.current_night != "Custom" else "CUSTOM NIGHT"
        night = self.font.render(text, True, COLORS["white"])
        time = self.font.render("12 AM", True, COLORS["white"])
        self.screen.blit(night, night.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30)))
        self.screen.blit(time, time.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20)))
        self.draw_vhs_noise(18)

    def draw_playing(self) -> None:
        if self.player.camera_open:
            self.camera_system.draw(self.screen, self.george.current_room, self.event_text)
        else:
            self.draw_office()

        self.draw_hud()
        self.draw_scanlines()
        if self.event_display_timer > 0 and not self.player.camera_open:
            self.draw_event_office_overlay()

    def draw_office(self) -> None:
        self.screen.fill((13, 14, 13))
        pygame.draw.rect(self.screen, (31, 29, 25), (0, 378, WIDTH, 262))
        pygame.draw.rect(self.screen, (22, 25, 22), (96, 72, 340, 320))
        pygame.draw.rect(self.screen, (70, 72, 66), (96, 72, 340, 320), 4)
        pygame.draw.rect(self.screen, (18, 18, 16), (615, 92, 260, 362))
        pygame.draw.rect(self.screen, (78, 65, 58), (615, 92, 260, 362), 5)

        # The front door is the main defense. It visibly closes and opens.
        if self.player.front_door_closed:
            pygame.draw.rect(self.screen, (72, 30, 29), (614, 92, 262, 362))
            door_text = self.font.render("LOCKED", True, COLORS["white"])
            self.screen.blit(door_text, door_text.get_rect(center=(746, 274)))
        elif self.player.hall_light_on or self.warning_flash > 0:
            pygame.draw.rect(self.screen, (90, 82, 58), (630, 112, 228, 322))
            if self.george.current_room == "Front Door":
                self.draw_george_portrait(746, 278, 0.72)

        desk = pygame.Rect(250, 426, 524, 118)
        pygame.draw.rect(self.screen, (42, 38, 34), desk, border_radius=4)
        pygame.draw.rect(self.screen, (78, 70, 62), desk, 3, border_radius=4)
        pygame.draw.rect(self.screen, (18, 22, 21), (424, 375, 178, 74), border_radius=3)
        monitor = self.small_font.render("MONITOR READY", True, COLORS["green"])
        self.screen.blit(monitor, monitor.get_rect(center=(513, 412)))

        self.draw_family_photo(146, 134)
        self.draw_vhs_noise(22)

    def draw_family_photo(self, x: int, y: int) -> None:
        photo = pygame.Rect(x, y, 210, 142)
        pygame.draw.rect(self.screen, (84, 75, 58), photo)
        pygame.draw.rect(self.screen, (28, 20, 18), photo, 4)
        for i in range(4):
            px = x + 38 + i * 42
            pygame.draw.circle(self.screen, (25, 20, 18), (px, y + 58), 16)
            pygame.draw.rect(self.screen, (36, 30, 27), (px - 13, y + 74, 26, 36))
        if random.random() < 0.08:
            corrupt = self.tiny_font.render("THE PHOTO MOVED", True, COLORS["red"])
            self.screen.blit(corrupt, (x + 28, y + 106))

    def draw_hud(self) -> None:
        hour = min(6, int(self.night_timer // (NIGHT_SECONDS / 6)))
        display_hour = 12 if hour == 0 else hour
        time = self.font.render(f"{display_hour} AM", True, COLORS["white"])
        self.screen.blit(time, (32, 20))

        night_label = f"NIGHT {self.current_night}" if self.current_night != "Custom" else "CUSTOM"
        night = self.small_font.render(night_label, True, COLORS["white"])
        self.screen.blit(night, (32, 62))

        pcolor = COLORS["green"] if self.power.power > 35 else COLORS["amber"] if self.power.power > 15 else COLORS["red"]
        power = self.small_font.render(f"POWER {self.power.power:05.1f}%  USAGE {self.power.usage:.1f}", True, pcolor)
        self.screen.blit(power, (WIDTH - power.get_width() - 26, 22))

        if self.power.depleted:
            out = self.font.render("POWER OUT", True, COLORS["red"])
            self.screen.blit(out, out.get_rect(center=(WIDTH // 2, 44)))

        self.draw_button("CAM", 26, self.player.camera_open)
        self.draw_button("DOOR", 210, self.player.front_door_closed)
        self.draw_button("LIGHT", 394, self.player.hall_light_on)

        debug = self.tiny_font.render(f"signal: {self.george.current_room}", True, (86, 90, 82))
        self.screen.blit(debug, (WIDTH - debug.get_width() - 26, HEIGHT - 28))

    def draw_button(self, text: str, x: int, active: bool) -> None:
        rect = pygame.Rect(x, 570, 158, 50)
        color = (47, 80, 58) if active else (28, 30, 29)
        pygame.draw.rect(self.screen, color, rect, border_radius=4)
        pygame.draw.rect(self.screen, COLORS["green"] if active else (86, 88, 82), rect, 2, border_radius=4)
        label = self.small_font.render(text, True, COLORS["white"])
        self.screen.blit(label, label.get_rect(center=rect.center))

    def draw_event_office_overlay(self) -> None:
        rect = pygame.Rect(70, 250, WIDTH - 140, 88)
        pygame.draw.rect(self.screen, (18, 0, 0), rect)
        pygame.draw.rect(self.screen, COLORS["red"], rect, 3)
        text = self.small_font.render((self.event_text or "")[:72], True, COLORS["white"])
        self.screen.blit(text, text.get_rect(center=rect.center))

    def draw_end_screen(self, title: str, subtitle: str) -> None:
        self.screen.fill(COLORS["black"])
        self.draw_vhs_noise(45)
        big = self.font.render(title, True, COLORS["red"] if title == "GAME OVER" else COLORS["white"])
        small = self.small_font.render(subtitle, True, COLORS["white"])
        self.screen.blit(big, big.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30)))
        self.screen.blit(small, small.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 28)))
        self.draw_scanlines()

    def draw_menu_line(self, text: str, y: int, tiny: bool = False) -> None:
        font = self.tiny_font if tiny else self.small_font
        surf = font.render(text, True, COLORS["white"])
        self.screen.blit(surf, surf.get_rect(center=(WIDTH // 2, y)))

    def draw_george_portrait(self, cx: int, cy: int, scale: float) -> None:
        if self.george_image:
            height = int(220 * scale)
            width = max(1, int(height * self.george_image.get_width() / self.george_image.get_height()))
            image = pygame.transform.smoothscale(self.george_image, (width, height))
            if random.random() < 0.2:
                image = self.glitch_image(image)
            self.screen.blit(image, image.get_rect(center=(cx, cy)))
            return

        w = int(150 * scale)
        h = int(220 * scale)
        pygame.draw.ellipse(self.screen, (13, 12, 11), (cx - w // 2, cy - h // 2, w, h))
        pygame.draw.circle(self.screen, (22, 20, 18), (cx, cy - int(80 * scale)), int(42 * scale))
        pygame.draw.circle(self.screen, COLORS["white"], (cx - int(16 * scale), cy - int(88 * scale)), max(2, int(5 * scale)))
        pygame.draw.circle(self.screen, COLORS["white"], (cx + int(16 * scale), cy - int(88 * scale)), max(2, int(5 * scale)))
        pygame.draw.line(self.screen, COLORS["red"], (cx - int(22 * scale), cy - int(63 * scale)), (cx + int(22 * scale), cy - int(61 * scale)), 2)

    def glitch_image(self, image: pygame.Surface) -> pygame.Surface:
        """Return a lightly corrupted copy of an image for VHS-style flashes."""

        glitched = image.copy()
        for _ in range(4):
            y = random.randrange(0, max(1, glitched.get_height() - 6))
            band = glitched.subsurface((0, y, glitched.get_width(), min(8, glitched.get_height() - y))).copy()
            x_offset = random.randint(-14, 14)
            glitched.blit(band, (x_offset, y))
        return glitched

    def draw_vhs_noise(self, amount: int) -> None:
        for _ in range(amount):
            y = random.randrange(0, HEIGHT)
            x = random.randrange(0, WIDTH)
            shade = random.randrange(24, 185)
            pygame.draw.line(self.screen, (shade, shade, shade), (x, y), (x + random.randrange(12, 140), y), 1)

    def draw_scanlines(self) -> None:
        for y in range(0, HEIGHT, 4):
            pygame.draw.line(self.screen, (0, 0, 0), (0, y), (WIDTH, y), 1)
