"""Persistent progress: which levels are unlocked, best scores and stars.

The save file is a small JSON document next to this module, so the game stays
portable: copy the folder and the progress travels with it. A missing or
corrupted file is treated as "start from the beginning" instead of crashing.
"""

from __future__ import annotations

import json
from pathlib import Path

import levels

DEFAULT_PATH = Path(__file__).with_name("progress.json")
SAVE_VERSION = 1


class Progress:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else DEFAULT_PATH
        self.unlocked = 1
        self.stars: dict[int, int] = {}
        self.best: dict[int, int] = {}
        self.load()

    # ------------------------------------------------------------- storage --

    def load(self) -> None:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except OSError:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return
        if not isinstance(data, dict):
            return

        unlocked = data.get("unlocked", 1)
        if isinstance(unlocked, int):
            self.unlocked = max(1, min(levels.count(), unlocked))

        for key, value in (data.get("stars") or {}).items():
            number = _as_int(key)
            if number is not None and 1 <= number <= levels.count():
                self.stars[number] = max(0, min(3, _as_int(value) or 0))

        for key, value in (data.get("best") or {}).items():
            number = _as_int(key)
            if number is not None and 1 <= number <= levels.count():
                self.best[number] = max(0, _as_int(value) or 0)

    def save(self) -> None:
        data = {
            "version": SAVE_VERSION,
            "unlocked": self.unlocked,
            "stars": {str(k): v for k, v in sorted(self.stars.items())},
            "best": {str(k): v for k, v in sorted(self.best.items())},
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            tmp.replace(self.path)          # atomic on the same filesystem
        except OSError:
            pass                            # a read-only folder must not break the game

    # -------------------------------------------------------------- queries --

    def is_unlocked(self, number: int) -> bool:
        return 1 <= number <= self.unlocked

    def stars_of(self, number: int) -> int:
        return self.stars.get(number, 0)

    def best_of(self, number: int) -> int:
        return self.best.get(number, 0)

    def cleared(self) -> int:
        return sum(1 for n in range(1, levels.count() + 1) if self.stars_of(n) > 0)

    def total_stars(self) -> int:
        return sum(self.stars_of(n) for n in range(1, levels.count() + 1))

    def next_level(self) -> int:
        """The first level that still has no star, capped at the unlocked one."""
        for number in range(1, levels.count() + 1):
            if self.stars_of(number) == 0:
                return number
        return levels.count()

    # -------------------------------------------------------------- updates --

    def unlock(self, number: int) -> None:
        number = max(1, min(levels.count(), number))
        if number > self.unlocked:
            self.unlocked = number
            self.save()

    def record(self, number: int, score: int, stars: int) -> None:
        """Store the outcome of one finished attempt."""
        changed = False
        if score > self.best_of(number):
            self.best[number] = score
            changed = True
        if stars > self.stars_of(number):
            self.stars[number] = stars
            changed = True
        if stars > 0 and number < levels.count() and self.unlocked < number + 1:
            self.unlocked = number + 1
            changed = True
        if changed:
            self.save()

    def reset(self) -> None:
        self.unlocked = 1
        self.stars.clear()
        self.best.clear()
        self.save()


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
