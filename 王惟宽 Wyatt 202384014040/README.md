# Match-3 Puzzle Game

![The start screen](src/docs/menu.png)

A small match-3 puzzle game written in Python: an **8 × 8** board where you swap
adjacent tiles to line up three or more of the same kind. Cleared tiles make the rest
of the board fall down and refill, which can trigger chain combos. Every level asks for
a target score, hands out up to three stars, and unlocks the next one.

The game runs on **pygame** when it is installed and falls back to **tkinter**, which
ships with every standard Python, so it always starts. Progress is saved in a small
JSON file next to the code.

## 1. Screens

| | |
| --- | --- |
| ![Start screen](src/docs/menu.png) | ![Level select](src/docs/levels.png) |
| **Start screen** - continue, pick a level, quit | **Level select** - stars, locks, next level highlighted |
| ![Play screen](src/docs/play.png) | ![Result screen](src/docs/result.png) |
| **Playing** - score, target progress bar, countdown | **Result** - stars, score, next level |

## 2. Gameplay Rules

- The board is an **8 × 8** grid with **6 kinds** of tiles. Each kind has its own
  colour *and* its own shape, so the board stays readable for colour-blind players.
- Click two **adjacent** tiles (or press and drag one onto a neighbour) to swap them.
- After a swap, if **three or more matching tiles** line up horizontally or vertically,
  those tiles are cleared and scored.
- If a swap produces **no match**, the two tiles **snap back** and nothing is lost.
- After clearing, the tiles above **fall down** to fill the gaps, and **new random
  tiles** drop in at the top of the board.
- If the refill creates new matches, they are **cleared automatically in a chain**: the
  combo counter goes up and the score multiplier grows with it.
- If **no swap on the board** can produce a match, the board is **reshuffled
  automatically** (the number of tiles of each kind is preserved).
- Every level has a **target score** and a **time limit**. Reaching the target unlocks
  the next level straight away; the round keeps going until the clock hits zero so
  there is still time to earn more stars.
- At the end of the round, **score >= target** clears the level. Missing the target
  means you can simply try again.

## 3. Levels and Stars

Star thresholds are multiples of the level target, so a level can be cleared with one
star and mastered with three:

| Stars | Score needed |
| --- | --- |
| ★☆☆ | `target × 1.0` (target reached) |
| ★★☆ | `target × 1.4` |
| ★★★ | `target × 1.8` |

| Level | Name | Target | Time |
| --- | --- | --- | --- |
| 1 | Warm Up | 300 | 60 s |
| 2 | Getting Started | 450 | 60 s |
| 3 | Steady Hands | 650 | 55 s |
| 4 | Combo Time | 850 | 55 s |
| 5 | Pressure | 1100 | 50 s |
| 6 | Chain Reaction | 1400 | 50 s |
| 7 | Sharp Eyes | 1700 | 45 s |
| 8 | Grand Finale | 2100 | 45 s |

The next level unlocks as soon as its predecessor's target is reached. Stars and best
scores are stored per level, so replaying a level can always improve them.

## 4. Scoring

| Event | Points |
| --- | --- |
| Each cleared tile | 10 |
| A run of exactly 4 tiles | Extra +20 |
| A run of 5 or more tiles | Extra +50 |
| The n-th clear of one cascade | That clear's score × n (capped at ×8) |

## 5. Requirements

- Python **3.10 or newer** (tested on 3.12 and 3.13)
- **pygame 2.x** - optional, but the smoother of the two front ends
- **tkinter** - bundled with standard Python; used automatically when pygame is missing
- Windows / macOS / Linux

## 6. Installation and Running

**The easy way:** double-click **`run.bat`** in this folder. It finds a real Python
interpreter (Anaconda / Miniconda / python.org, while deliberately skipping the
Microsoft Store alias in `WindowsApps`), starts the game without a console window, and
shows a short instruction if no Python is installed at all.

The manual way:

```bash
# optional: install the nicer front end
pip install pygame

# start the game (pygame if available, otherwise tkinter)
python src/main.py

# force one front end
python src/main.py --ui tk
python src/main.py --ui pygame

# erase the saved stars and unlocked levels
python src/main.py --reset
```

If pygame is not installed, `main.py` prints a one-line notice and opens the tkinter
window instead of failing. The save file (`src/progress.json`) is created next to the
code on the first cleared level; deleting it has the same effect as `--reset`.

## 7. Controls

| Input | Action |
| --- | --- |
| Left-click a tile | Select / deselect it |
| Click an adjacent tile | Swap it with the selected tile |
| Press and drag towards a neighbour | Swap directly |
| Mouse over a button | Highlight it |
| Arrow keys + `Enter` | Menu navigation without the mouse |
| `P` / `Esc` | Pause (the clock stops) |
| `R` | Restart the current level |
| `Esc` | Back / quit, depending on the screen |

## 8. Project Structure

```
match3/
├── run.bat              # double-click launcher: finds Python and starts the game
├── README.md
└── src/
    ├── main.py          # entry point: arguments, progress file, picks a front end
    ├── config.py        # layout, colours, scoring, animation timing
    ├── levels.py        # the eight levels and the star thresholds
    ├── progress.py      # JSON save: unlocked levels, stars, best scores
    ├── board.py         # pure rules: matching, gravity, cascades, dead-board check
    ├── game.py          # one round: score, clock, target, animation phases
    ├── shell.py         # screen state machine: menu / levels / play / pause / result
    ├── ui_common.py     # button layout shared by both front ends
    ├── shapes.py        # tile, star, lock and rounded-rectangle geometry
    ├── ui_pygame.py     # pygame front end
    ├── ui_tk.py         # tkinter front end (works without installing anything)
    ├── progress.json    # created on the first cleared level (saved progress)
    ├── docs/            # screenshots used by this README
    └── tests/
        ├── support.py       # scratch folder helper
        ├── test_logic.py    # rules, levels, scoring
        ├── test_progress.py # save file
        ├── test_shell.py    # screen flow, unlocking, input routing
        └── test_tk_ui.py    # tkinter smoke test
```

The layers are deliberately separate:

- `board.py` imports **nothing but the standard library**, so the rules can be tested
  without opening a window.
- `game.py` knows about seconds, points and phases, but **nothing about pixels**.
- `shell.py` decides *which screen* is visible; `ui_common.py` decides *where the
  buttons are*.
- the two `ui_*.py` files only draw and forward input.

That is why the pygame and the tkinter version look and play the same.

## 9. How It Works

1. **Board generation.** The board is filled cell by cell, and a tile kind that would
   complete a run of three is refused, so a new level never starts with free points.
2. **Match detection.** Every row and every column is scanned once, and each run of
   three or more identical tiles is collected as a list of coordinates. Overlapping
   runs (an L or T shape) are merged by de-duplicating the coordinates.
3. **Swap validation.** `Board.try_swap` exchanges the two cells, looks for a match and
   swaps them back if there is none. The front end only animates what the board has
   already decided.
4. **Cascades as a generator.** `Board.resolve()` yields `Clear`, `Fall` and `Refill`
   steps. The board is consistent after every single step, so a front end can animate
   each phase and ask for the next step when the previous animation ends.
5. **Gravity.** Each column is compacted from the bottom up; the empty cells left at the
   top receive new tiles that enter from just above the board.
6. **Dead-board detection.** Every adjacent swap is tried; if none creates a match, the
   existing tiles are reshuffled until a move exists.
7. **Progression.** `Shell` watches the running `Game`: the moment the target is
   reached it unlocks the next level, and when the round ends it stores the stars and
   the best score through `Progress`, which writes `progress.json` atomically.

## 10. Tunable Parameters

`config.py` holds everything that is not per-level:

| Parameter | Default | Description |
| --- | --- | --- |
| `ROWS` / `COLS` | 8 / 8 | Number of board rows and columns |
| `KINDS` | 6 | Number of tile kinds |
| `CELL` | 64 | Cell size in pixels |
| `SCORE_PER_BLOCK` | 10 | Base score per cleared tile |
| `BONUS_4` / `BONUS_5` | 20 / 50 | Bonuses for runs of four / five or more |
| `COMBO_CAP` | 8 | Highest cascade multiplier |
| `SWAP_TIME`, `CLEAR_TIME`, `FALL_TIME`, `REFILL_TIME` | 0.12 - 0.20 | Animation lengths in seconds |
| `SCREEN_POP`, `CELEBRATE_TIME`, `SHAKE_MAX` | 0.22 / 2.2 / 7.0 | Interface juice |
| `FPS` | 60 | Frame rate |

Levels and star thresholds live in `levels.py`; adding a level is one line in the
`LEVELS` table.

## 11. Tests

```bash
python src/tests/test_logic.py -v      # 30 tests: rules, levels, scoring, timers
python src/tests/test_progress.py -v   # 12 tests: save file, unlocking, corrupt files
python src/tests/test_shell.py -v      # 18 tests: screen flow, input routing, unlocking
python src/tests/test_tk_ui.py -v      # 6 tests: drawing, clicks, keys (needs a display)
```

`test_logic.py` includes a random-play test that performs 120 random swaps and checks
after every one that the board is full, holds only valid tiles and contains no
left-over matches.

## 12. Roadmap

- [x] v0 Logic version: swap, clear, gravity and cascades playable from code
- [x] v1 Graphical version: window, 8 × 8 board, mouse swapping
- [x] v2 Polished version: animations, combo feedback, HUD, screen shake
- [x] v3 Game shell: start screen, level select, target scores, stars, saved progress
- [ ] v4 Complete version: sound effects, special tiles, packaged as an exe

## 13. Notes

- Author: 王惟宽 (Wyatt)
- Student ID: 202384014040
- Course: _(to be filled in)_
- Date: _(to be filled in)_
