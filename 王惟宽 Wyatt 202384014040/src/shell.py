"""Screen state machine.

``Shell`` is the piece both front ends share above the game itself: which
screen is visible (menu, level select, play, pause, result), which button is
selected, and how buttons and keys change that state. The front ends only draw
and forward input.
"""

from __future__ import annotations

import random

import levels
import ui_common
from game import Game
from progress import Progress

MENU = "menu"
LEVELS = "levels"
PLAY = "play"
PAUSED = "paused"
RESULT = "result"


class Shell:
    def __init__(self, progress: Progress | None = None, seed=None):
        self.progress = progress if progress is not None else Progress()
        self.seed = seed
        self.screen = MENU
        self.level_no = 1
        self.game: Game | None = None
        self.outcome: str | None = None
        self.selected = 0
        self.quit = False
        self.transition = 0.0          # seconds since the current screen opened
        self._unlock_reported = False

    # ------------------------------------------------------------- buttons --

    def buttons(self):
        return ui_common.screen_buttons(self)

    def enabled(self):
        return ui_common.enabled_buttons(self)

    def current(self):
        items = self.enabled()
        if not items:
            return None
        return items[min(self.selected, len(items) - 1)]

    def goto(self, screen: str) -> None:
        self.screen = screen
        self.transition = 0.0
        items = self.enabled()
        self.selected = min(self.selected, len(items) - 1) if items else 0
        if screen in (MENU, LEVELS, PAUSED, RESULT):
            self.selected = 0

    # -------------------------------------------------------------- input --

    def move(self, delta: int) -> None:
        items = self.enabled()
        if not items:
            return
        self.selected = (self.selected + delta) % len(items)

    def move_vertical(self, delta: int) -> None:
        self.move(delta * (ui_common.GRID_COLS if self.screen == LEVELS else 1))

    def confirm(self) -> None:
        button = self.current()
        if button is not None:
            self.activate(button.action)

    def click(self, x: float, y: float) -> bool:
        button = ui_common.button_at(self, x, y)
        if button is None:
            return False
        self.selected = ui_common.index_of(self, button.action)
        self.activate(button.action)
        return True

    def hover(self, x: float, y: float):
        button = ui_common.button_at(self, x, y)
        if button is not None:
            self.selected = ui_common.index_of(self, button.action)
        return button

    def key(self, name: str) -> None:
        name = name.lower()
        if name in ("escape", "esc"):
            if self.screen == PLAY:
                self.activate("pause")
            elif self.screen in (PAUSED, LEVELS, RESULT):
                self.activate("menu")
            else:
                self.quit = True
            return
        if self.screen == PLAY:
            if name == "p":
                self.activate("pause")
            elif name == "r":
                self.activate("restart")
            return
        if name == "up":
            self.move_vertical(-1)
        elif name == "down":
            self.move_vertical(1)
        elif name == "left":
            self.move(-1)
        elif name == "right":
            self.move(1)
        elif name in ("return", "enter", "space"):
            self.confirm()

    # ------------------------------------------------------------ commands --

    def activate(self, action: str) -> None:
        if action == "play":
            self.start_level(self.progress.next_level())
        elif action == "levels":
            self.goto(LEVELS)
        elif action == "quit":
            self.quit = True
        elif action.startswith("level:"):
            self.start_level(int(action.split(":", 1)[1]))
        elif action == "next":
            self.start_level(min(self.level_no + 1, levels.count()))
        elif action in ("retry", "restart"):
            self.start_level(self.level_no)
        elif action == "resume":
            self.goto(PLAY)
        elif action == "pause":
            if self.game is not None and not self.game.finished:
                self.goto(PAUSED)
        elif action == "finish":
            if self.game is not None:
                self.goto(PLAY)
                self.game.finish_early()
        elif action == "menu":
            self.goto(MENU)

    def start_level(self, number: int) -> None:
        level = levels.get(number)
        if level is None or not self.progress.is_unlocked(number):
            return
        self.level_no = number
        rng = random.Random(self.seed) if self.seed is not None else None
        self.game = Game(level, rng=rng)
        self.outcome = None
        self._unlock_reported = False
        self.goto(PLAY)

    # ------------------------------------------------------------- update --

    def update(self, dt: float) -> None:
        self.transition += dt
        if self.screen != PLAY or self.game is None:
            return

        self.game.update(dt)

        if self.game.target_reached and not self._unlock_reported:
            self._unlock_reported = True
            if self.level_no < levels.count():
                self.progress.unlock(self.level_no + 1)

        if self.game.finished:
            self.outcome = self.game.outcome
            self.progress.record(self.level_no, self.game.score, self.game.stars())
            self.goto(RESULT)
