"""Configuration for the match-3 game.

Every number a player or a teacher may want to tweak lives here: board size,
colours, scoring rules and animation durations. Level targets and time limits
live in ``levels.py`` instead, because they change from level to level.
"""

from __future__ import annotations

# ------------------------------------------------------------------ board --
ROWS = 8          # number of rows on the board
COLS = 8          # number of columns on the board
KINDS = 6         # how many different tile kinds exist

# ----------------------------------------------------------------- layout --
CELL = 64         # size of one square in pixels
MARGIN = 16       # border around the board
HUD_H = 92        # height of the score bar above the board
BOTTOM = 20       # space under the board

WIDTH = COLS * CELL + 2 * MARGIN
HEIGHT = HUD_H + ROWS * CELL + BOTTOM

# ---------------------------------------------------------------- colours --
BG_TOP = (27, 33, 54)
BG_BOTTOM = (10, 13, 21)
BG = (18, 22, 32)
BOARD_BG = (26, 32, 47)
GRID_LINE = (40, 48, 68)
PANEL = (32, 39, 56)
PANEL_LIGHT = (43, 52, 74)
BORDER = (60, 71, 100)

TEXT = (236, 240, 248)
TEXT_DIM = (138, 148, 168)
TEXT_FAINT = (92, 102, 124)
ACCENT = (255, 201, 77)
ACCENT_DARK = (126, 96, 30)
SELECT = (255, 255, 255)
GOOD = (108, 210, 140)
BAD = (236, 110, 104)

TILE_COLORS = [
    (232, 86, 79),     # 0 red
    (240, 161, 58),    # 1 orange
    (242, 214, 70),    # 2 yellow
    (95, 194, 106),    # 3 green
    (74, 157, 240),    # 4 blue
    (168, 110, 240),   # 5 purple
]

# --------------------------------------------------------- font sizes (px) --
FONT_TITLE = 46
FONT_H1 = 26
FONT_H2 = 19
FONT_BODY = 16
FONT_SMALL = 13
FONT_TINY = 11

# ------------------------------------------------------------------ rules --
SCORE_PER_BLOCK = 10     # points for one cleared tile
BONUS_4 = 20             # extra points for a run of exactly four tiles
BONUS_5 = 50             # extra points for a run of five or more tiles
COMBO_CAP = 8            # highest cascade multiplier

# -------------------------------------------------------------- animation --
SWAP_TIME = 0.12         # two tiles slide past each other
BOUNCE_TIME = 0.22       # illegal swap: the tiles nudge and snap back
CLEAR_TIME = 0.20        # cleared tiles shrink away
FALL_TIME = 0.18         # tiles slide down after a clear
REFILL_TIME = 0.20       # new tiles drop in from above the board
POPUP_TIME = 1.0         # floating "+40 x2" labels
SCREEN_POP = 0.22        # panels grow into place when a screen opens
CELEBRATE_TIME = 2.2     # "target reached" banner
SHAKE_MAX = 7.0          # strongest screen shake in pixels

FPS = 60


def tile_color(kind: int):
    """Colour of a tile kind, wrapping around if KINDS is enlarged."""
    return TILE_COLORS[kind % len(TILE_COLORS)]


def mix(a, b, t: float):
    """Blend two RGB colours: t=0 gives *a*, t=1 gives *b*."""
    t = max(0.0, min(1.0, t))
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def hex_color(rgb):
    """Convert an (r, g, b) tuple into a Tk colour string."""
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in rgb)
