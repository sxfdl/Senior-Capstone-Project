"""Pure match-3 logic: matching, clearing, gravity and cascades.

This module imports nothing but the standard library, so the rules can be
unit-tested without any graphics toolkit. A front end drives it in two steps:

1. call :meth:`Board.try_swap` to check whether a swap is legal;
2. consume the generator returned by :meth:`Board.resolve`.

That generator yields small description objects (``Clear``, ``Fall``, ``Refill``)
instead of hiding the work in one long loop, which lets the front end animate
each phase separately while the board itself is always in a consistent state.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import config

Cell = tuple[int, int]


@dataclass(frozen=True)
class Clear:
    """Some tiles disappear from the board."""

    tiles: list[tuple[int, int, int]]  # (row, col, kind) before removal
    runs: list[list[Cell]]             # the straight runs that caused the clear
    combo: int                         # 1 for the first clear of a cascade


@dataclass(frozen=True)
class Fall:
    """Tiles slide down inside their own column."""

    moves: list[tuple[int, int, int]]  # (col, from_row, to_row)


@dataclass(frozen=True)
class Refill:
    """Fresh random tiles drop in from above the board."""

    spawns: list[tuple[int, int, int, int]]  # (col, to_row, kind, from_row)


class Board:
    """The grid of tiles plus all the rules that operate on it."""

    def __init__(self, rows=None, cols=None, kinds=None, rng=None):
        self.rows = config.ROWS if rows is None else rows
        self.cols = config.COLS if cols is None else cols
        self.kinds = config.KINDS if kinds is None else kinds
        self.rng = rng if rng is not None else random.Random()
        self.grid: list[list] = []
        self.reset()

    # ------------------------------------------------------------ setup --

    def reset(self) -> None:
        """Build a fresh board with no ready-made match and at least one move."""
        for _ in range(100):
            self._generate()
            if not self.find_runs() and self.has_valid_move():
                return
        self._generate()  # practically unreachable, but never leave a bad board

    def _generate(self) -> None:
        self.grid = [[0] * self.cols for _ in range(self.rows)]
        for r in range(self.rows):
            for c in range(self.cols):
                self.grid[r][c] = self._safe_kind(r, c)

    def _safe_kind(self, r: int, c: int) -> int:
        """Random kind that cannot complete a run of three with earlier cells."""
        banned = set()
        if c >= 2 and self.grid[r][c - 1] == self.grid[r][c - 2]:
            banned.add(self.grid[r][c - 1])
        if r >= 2 and self.grid[r - 1][c] == self.grid[r - 2][c]:
            banned.add(self.grid[r - 1][c])
        choices = [k for k in range(self.kinds) if k not in banned]
        return self.rng.choice(choices)

    def load(self, rows) -> None:
        """Replace the grid with a fixed layout (handy for tests)."""
        self.grid = [list(row) for row in rows]
        self.rows = len(self.grid)
        self.cols = len(self.grid[0]) if self.rows else 0

    # ----------------------------------------------------------- helpers --

    def in_bounds(self, cell: Cell) -> bool:
        r, c = cell
        return 0 <= r < self.rows and 0 <= c < self.cols

    @staticmethod
    def are_adjacent(a: Cell, b: Cell) -> bool:
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1

    def _swap_raw(self, a: Cell, b: Cell) -> None:
        self.grid[a[0]][a[1]], self.grid[b[0]][b[1]] = (
            self.grid[b[0]][b[1]],
            self.grid[a[0]][a[1]],
        )

    # ---------------------------------------------------------- matching --

    def find_runs(self) -> list[list[Cell]]:
        """Every horizontal or vertical run of three or more equal tiles."""
        runs: list[list[Cell]] = []
        g = self.grid

        for r in range(self.rows):
            c = 0
            while c < self.cols:
                kind = g[r][c]
                if kind is None:
                    c += 1
                    continue
                end = c
                while end + 1 < self.cols and g[r][end + 1] == kind:
                    end += 1
                if end - c + 1 >= 3:
                    runs.append([(r, i) for i in range(c, end + 1)])
                c = end + 1

        for c in range(self.cols):
            r = 0
            while r < self.rows:
                kind = g[r][c]
                if kind is None:
                    r += 1
                    continue
                end = r
                while end + 1 < self.rows and g[end + 1][c] == kind:
                    end += 1
                if end - r + 1 >= 3:
                    runs.append([(i, c) for i in range(r, end + 1)])
                r = end + 1

        return runs

    def find_matches(self) -> set[Cell]:
        """All cells that belong to at least one run."""
        cells: set[Cell] = set()
        for run in self.find_runs():
            cells.update(run)
        return cells

    # ------------------------------------------------------------ moving --

    def try_swap(self, a: Cell, b: Cell) -> bool:
        """Swap two neighbours, keeping the swap only if it creates a match."""
        if not (self.in_bounds(a) and self.in_bounds(b)) or not self.are_adjacent(a, b):
            return False
        self._swap_raw(a, b)
        if self.find_runs():
            return True
        self._swap_raw(a, b)
        return False

    def resolve(self):
        """Yield the phases of one cascade until the board is stable again."""
        combo = 0
        while True:
            runs = self.find_runs()
            if not runs:
                return

            combo += 1
            cells: list[Cell] = []
            seen: set[Cell] = set()
            for run in runs:
                for cell in run:
                    if cell not in seen:
                        seen.add(cell)
                        cells.append(cell)

            tiles = [(r, c, self.grid[r][c]) for r, c in cells]
            for r, c in cells:
                self.grid[r][c] = None
            yield Clear(tiles=tiles, runs=runs, combo=combo)

            fall = self._collapse()
            if fall.moves:
                yield fall

            refill = self._refill()
            if refill.spawns:
                yield refill

    def _collapse(self) -> Fall:
        """Let every column fall down so that no empty cell sits under a tile."""
        moves: list[tuple[int, int, int]] = []
        for c in range(self.cols):
            write = self.rows - 1
            for r in range(self.rows - 1, -1, -1):
                kind = self.grid[r][c]
                if kind is None:
                    continue
                if write != r:
                    self.grid[write][c] = kind
                    self.grid[r][c] = None
                    moves.append((c, r, write))
                write -= 1
        return Fall(moves=moves)

    def _refill(self) -> Refill:
        """Put a new tile in every empty cell, entering from above the board."""
        spawns: list[tuple[int, int, int, int]] = []
        for c in range(self.cols):
            empty = [r for r in range(self.rows) if self.grid[r][c] is None]
            count = len(empty)
            for i, r in enumerate(empty):
                kind = self.rng.randrange(self.kinds)
                self.grid[r][c] = kind
                spawns.append((c, r, kind, -(count - i)))
        return Refill(spawns=spawns)

    # --------------------------------------------------------- dead board --

    def has_valid_move(self) -> bool:
        """True if at least one adjacent swap would create a match."""
        for r in range(self.rows):
            for c in range(self.cols):
                for dr, dc in ((0, 1), (1, 0)):
                    r2, c2 = r + dr, c + dc
                    if r2 >= self.rows or c2 >= self.cols:
                        continue
                    a, b = (r, c), (r2, c2)
                    self._swap_raw(a, b)
                    found = bool(self.find_runs())
                    self._swap_raw(a, b)
                    if found:
                        return True
        return False

    def shuffle(self) -> bool:
        """Reorder the existing tiles until a move exists again.

        The number of tiles of each kind is preserved, so the board keeps its
        overall balance and nothing is lost.
        """
        tiles = [self.grid[r][c] for r in range(self.rows) for c in range(self.cols)]
        for _ in range(200):
            self.rng.shuffle(tiles)
            it = iter(tiles)
            self.grid = [[next(it) for _ in range(self.cols)] for _ in range(self.rows)]
            if not self.find_runs() and self.has_valid_move():
                return True
        self.reset()
        return False
