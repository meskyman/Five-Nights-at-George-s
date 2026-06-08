"""Power management model."""

from __future__ import annotations

from dataclasses import dataclass

from .settings import POWER_START


@dataclass
class PowerManager:
    """Tracks remaining power and drains it based on active systems."""

    power: float = POWER_START
    usage: float = 1.0

    def reset(self) -> None:
        self.power = POWER_START
        self.usage = 1.0

    def update(self, dt: float, *, cameras: bool, door: bool, light: bool, monitor_noise: bool) -> None:
        # Base drain represents the office equipment that is always on.
        self.usage = 1.0
        if cameras:
            self.usage += 0.8
        if door:
            self.usage += 1.0
        if light:
            self.usage += 0.6
        if monitor_noise:
            self.usage += 0.35

        # The divisor is tuned around a 4.5 minute night. Wasteful play can
        # still empty the power before 6 AM.
        self.power = max(0.0, self.power - dt * self.usage * 0.075)

    @property
    def depleted(self) -> bool:
        return self.power <= 0.0
