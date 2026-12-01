"""Game state machine for one level.

The ``Game`` owns the board, the score, the clock and all animation
bookkeeping. A front end only has to

* forward clicks to :meth:`Game.click`,
* call :meth:`Game.update` once per frame, and
* draw whatever :meth:`Game.tiles` returns.

Because neither front end contains any rule, the pygame and the tkinter
versions behave identically.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import config
import levels
from board import Board, Clear, Fall, Refill

READY = "ready"
SWAP = "swap"
BOUNCE = "bounce"
CLEAR = "clear"
FALL = "fall"
REFILL = "refill"

CLEARED = "cleared"
TIMEOUT = "timeout"


@dataclass
class TileView:
    """One tile as the front end should draw it.

    ``row`` and ``col`` are floating point so that a tile can sit between two
    grid cells while it slides.
    """

    kind: int
    row: float
    col: float
    scale: float = 1.0


def _ease_out(p: float) -> float:
    """Fast start, soft landing."""
    return 1.0 - (1.0 - p) ** 3


class Game:
    def __init__(self, level: levels.Level, rng=None):
        self.level = level
        self.rng = rng if rng is not None else random.Random()
        self.board = Board(rng=self.rng)
        self.popups: list[list] = []       # [text, col, row, age]
        self.message = ""
        self._message_age = 0.0
        self.restart()

    # ------------------------------------------------------------ lifecycle --

    def restart(self) -> None:
        """Start the level again from a fresh board."""
        self.board.reset()
        self.score = 0
        self.combo = 0
        self.best_combo = 0
        self.time_left = self.level.time_limit
        self.selected: tuple[int, int] | None = None
        self.state = READY
        self.target_reached = False
        self.celebrate = 0.0
        self.shake = 0.0
        self.outcome: str | None = None
        self.popups.clear()
        self.message = ""
        self._message_age = 0.0
        self._clock = 0.0
        self._ending = False
        self._t = 0.0
        self._dur = 0.0
        self._anim: dict = {}
        self._steps = None

    @property
    def finished(self) -> bool:
        return self.outcome is not None

    @property
    def target(self) -> int:
        return self.level.target

    @property
    def progress_ratio(self) -> float:
        return min(1.0, self.score / self.target) if self.target else 1.0

    def stars(self) -> int:
        return levels.stars_for(self.level, self.score)

    def finish_early(self) -> None:
        """End the round now, keeping whatever has been scored so far."""
        if self.finished or self._ending:
            return
        self._ending = True
        if self.state == READY:
            self._settle()

    # ---------------------------------------------------------------- input --

    def click(self, row: int, col: int) -> None:
        """Handle a click (or a drag release) on one board cell."""
        if self.finished or self._ending or self.state != READY:
            return
        if not self.board.in_bounds((row, col)):
            return

        cell = (row, col)
        if self.selected is None:
            self.selected = cell
            return
        if self.selected == cell:
            self.selected = None
            return

        first = self.selected
        if not Board.are_adjacent(first, cell):
            self.selected = cell          # re-target instead of swapping
            return

        self.selected = None
        self._begin_swap(first, cell)

    def _begin_swap(self, a, b) -> None:
        if self.board.try_swap(a, b):
            self.state = SWAP
            self._start_anim(config.SWAP_TIME, a=a, b=b)
        else:
            self.state = BOUNCE
            self._start_anim(config.BOUNCE_TIME, a=a, b=b)

    # ------------------------------------------------------------- update --

    def update(self, dt: float) -> None:
        """Advance the clock and the current animation by ``dt`` seconds."""
        dt = min(max(dt, 0.0), 0.05)      # clamp after a window stall
        self._clock += dt
        self._update_popups(dt)
        if self._message_age > 0.0:
            self._message_age = max(0.0, self._message_age - dt)
        if self.celebrate > 0.0:
            self.celebrate = max(0.0, self.celebrate - dt)
        if self.shake > 0.0:
            self.shake = max(0.0, self.shake - dt * 3.0)
        if self.finished:
            return

        if not self._ending:
            self.time_left = max(0.0, self.time_left - dt)
            if self.time_left <= 0.0:
                self._ending = True
                if self.state == READY:
                    self._settle()

        if self._dur > 0.0:
            self._t += dt
            if self._t >= self._dur:
                self._finish_anim()

    def _start_anim(self, duration: float, **data) -> None:
        self._t = 0.0
        self._dur = duration
        self._anim = data

    def _progress(self) -> float:
        if self._dur <= 0.0:
            return 1.0
        return min(1.0, self._t / self._dur)

    def _finish_anim(self) -> None:
        state = self.state
        self._t = 0.0
        self._dur = 0.0
        self._anim = {}

        if state == SWAP:
            self._steps = self.board.resolve()
            self._next_step()
        elif state == BOUNCE:
            self.state = READY
            if self._ending:
                self._settle()
        elif state in (CLEAR, FALL, REFILL):
            self._next_step()

    # ------------------------------------------------------------ cascade --

    def _next_step(self) -> None:
        try:
            step = next(self._steps)
        except StopIteration:
            self._steps = None
            self._after_resolve()
            return

        if isinstance(step, Clear):
            self._apply_clear(step)
        elif isinstance(step, Fall):
            self._apply_fall(step)
        elif isinstance(step, Refill):
            self._apply_refill(step)

    def _after_resolve(self) -> None:
        self.combo = 0
        if not self.board.has_valid_move():
            self.board.shuffle()
            self._say("No moves - board reshuffled")
        if self._ending or self.time_left <= 0.0:
            self._settle()
            return
        self.state = READY

    def _settle(self) -> None:
        """Finish the round and decide the outcome."""
        self.state = READY
        self.selected = None
        self._steps = None
        self._anim = {}
        self._t = 0.0
        self._dur = 0.0
        self.outcome = CLEARED if self.score >= self.target else TIMEOUT

    def _apply_clear(self, step: Clear) -> None:
        points = self._score_of(step.runs, step.combo)
        self.score += points
        self.combo = step.combo
        self.best_combo = max(self.best_combo, step.combo)

        avg_row = sum(r for r, _c, _k in step.tiles) / len(step.tiles)
        avg_col = sum(c for _r, c, _k in step.tiles) / len(step.tiles)
        label = f"+{points}"
        if step.combo > 1:
            label += f"  x{step.combo}"
        self.popups.append([label, avg_col, avg_row, 0.0])

        self.shake = min(
            1.0,
            self.shake + 0.30 + 0.05 * min(len(step.tiles), 9) + 0.16 * (step.combo - 1),
        )

        if not self.target_reached and self.score >= self.target:
            self.target_reached = True
            self.celebrate = config.CELEBRATE_TIME
            self._say("TARGET REACHED!")

        self.state = CLEAR
        self._start_anim(config.CLEAR_TIME, tiles=step.tiles)

    def _apply_fall(self, step: Fall) -> None:
        self.state = FALL
        self._start_anim(config.FALL_TIME, moves=step.moves)

    def _apply_refill(self, step: Refill) -> None:
        self.state = REFILL
        self._start_anim(config.REFILL_TIME, spawns=step.spawns)

    def _score_of(self, runs, combo: int) -> int:
        points = 0
        for run in runs:
            n = len(run)
            points += n * config.SCORE_PER_BLOCK
            if n == 4:
                points += config.BONUS_4
            elif n >= 5:
                points += config.BONUS_5
        return points * min(combo, config.COMBO_CAP)

    def _say(self, text: str) -> None:
        self.message = text
        self._message_age = config.POPUP_TIME * 1.6

    def visible_message(self) -> str:
        """The transient message, but only while it is still fresh."""
        return self.message if self._message_age > 0.0 else ""

    def _update_popups(self, dt: float) -> None:
        for popup in self.popups:
            popup[3] += dt
        self.popups = [p for p in self.popups if p[3] < config.POPUP_TIME]

    # --------------------------------------------------------------- view --

    def shake_offset(self) -> tuple[float, float]:
        """Small oscillation used while the board is shaking."""
        if self.shake <= 0.0:
            return (0.0, 0.0)
        amp = config.SHAKE_MAX * self.shake
        return (
            math.sin(self._clock * 61.0) * amp,
            math.cos(self._clock * 47.0) * amp * 0.6,
        )

    def tiles(self) -> list[TileView]:
        """Every tile that should be visible on this frame."""
        if self.state == CLEAR:
            # cleared tiles are already gone from the board: draw the shrinking
            # copies straight from the animation payload
            p = self._progress()
            fade = max(0.05, 1.0 - p)
            return [
                TileView(kind, float(r), float(c), scale=fade)
                for r, c, kind in self._anim.get("tiles", ())
            ]

        p = self._progress()
        e = _ease_out(p)
        override: dict[tuple[int, int], tuple[float, float]] = {}

        if self.state == SWAP:
            a, b = self._anim["a"], self._anim["b"]
            q = 1.0 - e
            override[b] = (b[0] + (a[0] - b[0]) * q, b[1] + (a[1] - b[1]) * q)
            override[a] = (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
        elif self.state == BOUNCE:
            a, b = self._anim["a"], self._anim["b"]
            k = math.sin(math.pi * p) * 0.3
            override[a] = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            override[b] = (b[0] + (a[0] - b[0]) * k, b[1] + (a[1] - b[1]) * k)
        elif self.state == FALL:
            for col, src, dst in self._anim.get("moves", ()):
                override[(dst, col)] = (src + (dst - src) * e, float(col))
        elif self.state == REFILL:
            for col, dst, _kind, src in self._anim.get("spawns", ()):
                override[(dst, col)] = (src + (dst - src) * e, float(col))

        views: list[TileView] = []
        grid = self.board.grid
        for r in range(self.board.rows):
            for c in range(self.board.cols):
                kind = grid[r][c]
                if kind is None:
                    continue
                pos = override.get((r, c))
                if pos is None:
                    views.append(TileView(kind, float(r), float(c)))
                else:
                    views.append(TileView(kind, pos[0], pos[1]))
        return views
