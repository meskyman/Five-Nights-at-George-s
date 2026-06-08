"""George Cooper AI state machine."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .settings import ROOM_GRAPH, START_ROOMS


@dataclass
class GeorgeAI:
    """Controls George's movement and attack timing.

    The class intentionally knows very little about rendering or player input.
    That makes it straightforward to add another antagonist later with its own
    pathing rules while the main Game class treats it as a similar threat.
    """

    difficulty: int = 1
    current_room: str = "Backyard"
    movement_timer: float = 0.0
    attack_timer: float = 0.0
    last_move_flash: float = 0.0
    is_power_outage_hunt: bool = False

    def reset(self, difficulty: int) -> None:
        self.difficulty = difficulty
        self.current_room = random.choice(START_ROOMS)
        self.movement_timer = self._next_move_time()
        self.attack_timer = 0.0
        self.last_move_flash = 0.0
        self.is_power_outage_hunt = False

    def _next_move_time(self) -> float:
        # Higher difficulty shortens the movement window and increases pressure.
        base = max(4.5, 13.0 - self.difficulty * 0.65)
        jitter = random.uniform(-1.7, 2.0)
        return max(2.2, base + jitter)

    def update(self, dt: float, *, door_closed: bool, power_out: bool) -> str | None:
        """Advance George and return 'attack' when a jumpscare should start."""

        if power_out:
            self.is_power_outage_hunt = True
            self.current_room = "Front Door"
            self.attack_timer += dt
            if self.attack_timer > max(4.0, 12.0 - self.difficulty * 0.55):
                return "attack"
            return None

        if self.current_room == "Front Door":
            if door_closed:
                # A shut door sends him away, but not always to the same place.
                self.current_room = random.choice(["Hallway", "Living Room", "Garage"])
                self.attack_timer = 0.0
                self.movement_timer = self._next_move_time()
            else:
                self.attack_timer += dt
                if self.attack_timer > max(1.5, 5.8 - self.difficulty * 0.28):
                    return "attack"
            return None

        self.movement_timer -= dt
        if self.movement_timer <= 0:
            self.move()
        return None

    def move(self) -> None:
        """Move George to an adjacent room, biased toward the player."""

        neighbors = ROOM_GRAPH[self.current_room]
        if len(neighbors) == 1:
            self.current_room = neighbors[0]
        else:
            # Aggressive nights are more likely to pick the route toward danger.
            pressure = min(0.82, 0.35 + self.difficulty * 0.045)
            self.current_room = neighbors[-1] if random.random() < pressure else neighbors[0]

        self.last_move_flash = 0.35
        self.movement_timer = self._next_move_time()
        self.attack_timer = 0.0

    def update_visual_timers(self, dt: float) -> None:
        self.last_move_flash = max(0.0, self.last_move_flash - dt)
