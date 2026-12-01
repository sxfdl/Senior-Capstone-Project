"""Level definitions.

A level is just a target score plus a time limit; the number of tile kinds and
the board size stay the same so that the difficulty curve is easy to read.

Star thresholds are multiples of the target score, so a level can be cleared
with one star by simply reaching the target and with three stars by playing on
and scoring much more before the clock runs out.
"""

from __future__ import annotations

from dataclasses import dataclass

STAR_THRESHOLDS = (1.0, 1.4, 1.8)


@dataclass(frozen=True)
class Level:
    number: int
    name: str
    target: int
    time_limit: float

    @property
    def title(self) -> str:
        return f"LEVEL {self.number} - {self.name}"


LEVELS: tuple[Level, ...] = (
    Level(1, "Warm Up", 300, 60.0),
    Level(2, "Getting Started", 450, 60.0),
    Level(3, "Steady Hands", 650, 55.0),
    Level(4, "Combo Time", 850, 55.0),
    Level(5, "Pressure", 1100, 50.0),
    Level(6, "Chain Reaction", 1400, 50.0),
    Level(7, "Sharp Eyes", 1700, 45.0),
    Level(8, "Grand Finale", 2100, 45.0),
)


def count() -> int:
    return len(LEVELS)


def get(number: int) -> Level | None:
    """Level by its one-based number, or ``None`` if it does not exist."""
    if 1 <= number <= len(LEVELS):
        return LEVELS[number - 1]
    return None


def is_last(number: int) -> bool:
    return number >= len(LEVELS)


def stars_for(level: Level, score: int) -> int:
    """How many stars a final score is worth (0 when the target was missed)."""
    stars = 0
    for multiplier in STAR_THRESHOLDS:
        if score >= level.target * multiplier:
            stars += 1
    return stars


def next_threshold(level: Level, score: int) -> int | None:
    """Score needed for the next star, or ``None`` when three stars are reached."""
    for multiplier in STAR_THRESHOLDS:
        need = int(level.target * multiplier)
        if score < need:
            return need
    return None
