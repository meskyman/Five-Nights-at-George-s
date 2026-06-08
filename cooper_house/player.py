"""Player state for the office."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Player:
    """Stores office controls and vulnerability state."""

    camera_open: bool = False
    front_door_closed: bool = False
    hall_light_on: bool = False

    def reset(self) -> None:
        self.camera_open = False
        self.front_door_closed = False
        self.hall_light_on = False

    def force_power_outage(self) -> None:
        """Disable active defenses when power is gone."""

        self.camera_open = False
        self.front_door_closed = False
        self.hall_light_on = False
