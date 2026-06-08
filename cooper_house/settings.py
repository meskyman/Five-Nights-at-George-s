"""Central tuning constants for the game.

Most gameplay values live here so new nights, characters, and rooms can be
balanced without digging through the rendering code.
"""

WIDTH = 1024
HEIGHT = 640
FPS = 60

TITLE = "Five Nights at The Cooper House"

# A full night is six in-game hours. Short real-time hours keep the game
# playable during testing while still creating pressure.
SECONDS_PER_HOUR = 45
NIGHT_SECONDS = SECONDS_PER_HOUR * 6

ROOMS = [
    "Living Room",
    "Kitchen",
    "Sheldon's Room",
    "Missy's Room",
    "Garage",
    "Backyard",
    "Hallway",
    "Front Door",
]

# George follows this graph while hunting. Branches make his route readable
# but not completely deterministic.
ROOM_GRAPH = {
    "Backyard": ["Garage", "Kitchen"],
    "Garage": ["Kitchen", "Hallway"],
    "Kitchen": ["Living Room", "Hallway"],
    "Living Room": ["Hallway", "Front Door"],
    "Sheldon's Room": ["Hallway"],
    "Missy's Room": ["Hallway"],
    "Hallway": ["Front Door", "Living Room"],
    "Front Door": ["Hallway"],
}

START_ROOMS = ["Backyard", "Garage", "Kitchen", "Sheldon's Room", "Missy's Room"]

NIGHT_AI = {
    1: 2,
    2: 4,
    3: 6,
    4: 8,
    5: 10,
}

POWER_START = 100.0

COLORS = {
    "black": (0, 0, 0),
    "white": (235, 235, 225),
    "red": (190, 22, 24),
    "deep_red": (80, 0, 0),
    "green": (58, 210, 112),
    "amber": (225, 178, 54),
    "gray": (55, 55, 55),
    "dark": (10, 12, 12),
    "panel": (22, 25, 24),
}
