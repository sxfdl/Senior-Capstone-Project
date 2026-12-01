"""Layout and buttons shared by the pygame and the tkinter front end.

Keeping the geometry here means the two front ends cannot drift apart: both ask
this module where a button is, and both draw it with their own primitives.

All coordinates are in pixels inside a window of ``WIDTH`` x ``HEIGHT``.
"""

from __future__ import annotations

from dataclasses import dataclass

import config
import levels

WIDTH = config.WIDTH
HEIGHT = config.HEIGHT

# the playfield
BOARD_X = config.MARGIN
BOARD_Y = config.HUD_H
BOARD_W = config.COLS * config.CELL
BOARD_H = config.ROWS * config.CELL

# the star row on the result screen
STAR_Y = 236
STAR_R = 25
STAR_DX = 64

# level select grid
GRID_X = 46
GRID_Y = 196
GRID_W = 104
GRID_H = 94
GRID_GAP_X = 12
GRID_GAP_Y = 14
GRID_COLS = 4


@dataclass(frozen=True)
class Button:
    action: str
    label: str
    rect: tuple[float, float, float, float]      # x, y, width, height
    kind: str = "primary"                         # primary | ghost | level | icon
    enabled: bool = True
    level: int = 0
    stars: int = 0
    locked: bool = False

    def contains(self, x: float, y: float) -> bool:
        bx, by, bw, bh = self.rect
        return bx <= x <= bx + bw and by <= y <= by + bh


def center_box(width: float, height: float, y: float) -> tuple[float, float, float, float]:
    return ((WIDTH - width) / 2, y, width, height)


# ------------------------------------------------------------------ screens --

def menu_buttons(shell) -> list[Button]:
    progress = shell.progress
    label = "PLAY"
    if progress.cleared() > 0:
        label = "CONTINUE"
    return [
        Button("play", label, center_box(240, 58, 296), "primary"),
        Button("levels", "LEVELS", center_box(240, 50, 364), "ghost"),
        Button("quit", "QUIT", center_box(240, 50, 422), "ghost"),
    ]


def level_buttons(shell) -> list[Button]:
    progress = shell.progress
    out = []
    for number in range(1, levels.count() + 1):
        index = number - 1
        col = index % GRID_COLS
        row = index // GRID_COLS
        x = GRID_X + col * (GRID_W + GRID_GAP_X)
        y = GRID_Y + row * (GRID_H + GRID_GAP_Y)
        unlocked = progress.is_unlocked(number)
        out.append(
            Button(
                f"level:{number}",
                str(number),
                (x, y, GRID_W, GRID_H),
                "level",
                enabled=unlocked,
                level=number,
                stars=progress.stars_of(number),
                locked=not unlocked,
            )
        )
    out.append(Button("menu", "BACK", center_box(200, 46, HEIGHT - 84), "ghost"))
    return out


def play_buttons() -> list[Button]:
    return [Button("pause", "II", (WIDTH - config.MARGIN - 42, 26, 42, 30), "icon")]


def pause_buttons() -> list[Button]:
    return [
        Button("resume", "RESUME", center_box(220, 52, 312), "primary"),
        Button("finish", "FINISH LEVEL", center_box(220, 46, 372), "ghost"),
        Button("restart", "RESTART", center_box(220, 42, 426), "ghost"),
        Button("menu", "QUIT TO MENU", center_box(220, 42, 476), "ghost"),
    ]


def result_buttons(shell) -> list[Button]:
    out = []
    if shell.outcome == "cleared":
        if levels.is_last(shell.level_no):
            out.append(Button("levels", "ALL LEVELS", center_box(240, 56, 386), "primary"))
        else:
            out.append(Button("next", "NEXT LEVEL", center_box(240, 56, 386), "primary"))
        out.append(Button("retry", "PLAY AGAIN", center_box(240, 44, 452), "ghost"))
        out.append(Button("menu", "MENU", center_box(200, 40, 506), "ghost"))
    else:
        out.append(Button("retry", "TRY AGAIN", center_box(240, 56, 404), "primary"))
        out.append(Button("menu", "MENU", center_box(200, 44, 472), "ghost"))
    return out


def screen_buttons(shell) -> list[Button]:
    screen = shell.screen
    if screen == "menu":
        return menu_buttons(shell)
    if screen == "levels":
        return level_buttons(shell)
    if screen == "play":
        return play_buttons()
    if screen == "paused":
        return pause_buttons()
    if screen == "result":
        return result_buttons(shell)
    return []


def enabled_buttons(shell) -> list[Button]:
    return [b for b in screen_buttons(shell) if b.enabled]


def button_at(shell, x: float, y: float):
    """The enabled button under a point, or ``None``."""
    for button in screen_buttons(shell):
        if button.enabled and button.contains(x, y):
            return button
    return None


def index_of(shell, action: str) -> int:
    for index, button in enumerate(enabled_buttons(shell)):
        if button.action == action:
            return index
    return 0

