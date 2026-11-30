"""Non-transferable ceilings for the two-slot measurement proposal; grants no release."""
RESOURCES = ("reset", "physics", "capture", "render")
CEILINGS = {
    "reset": (1, 0, 1, 3),
    "settle": (0, 120, 240, 720),
    "bootstrap": (0, 0, 16, 48),
    "move_above": (0, 960, 2056, 6168),
    "approach": (0, 1920, 4096, 12288),
    "window": (0, 8, 18, 54),
    "exit": (0, 0, 0, 0),
}


class TrainingStageBudget:
    def __init__(self, limits, total, wall_seconds):
        if set(limits) != set(CEILINGS) or type(wall_seconds) is not int or not 0 < wall_seconds <= 120:
            raise ValueError("incomplete training stages or invalid wall deadline")
        for name, ceiling in CEILINGS.items():
            row = limits[name]
            if set(row) != set(RESOURCES) or any(
                type(row[k]) is not int or not 0 <= row[k] <= cap for k,cap in zip(RESOURCES,ceiling)
            ):
                raise ValueError("training stage exceeds proposal")
        if limits["window"]["physics"] != 8 or any(
            sum(row[k] for row in limits.values()) != total[k] for k in RESOURCES
        ):
            raise ValueError("missing eight-step reserve or inconsistent total")
        self.limits = {name: limits[name].copy() for name in CEILINGS}
        self.used = {name: dict.fromkeys(RESOURCES, 0) for name in CEILINGS}
        self.wall_seconds = wall_seconds
        self.phase = "reset"

    def advance(self, phase):
        order = tuple(CEILINGS)
        if phase != "exit" and order.index(phase) != order.index(self.phase) + 1:
            raise ValueError("training stage order changed")
        self.phase = phase

    def available(self, kind):
        return self.used[self.phase][kind] < self.limits[self.phase][kind]
