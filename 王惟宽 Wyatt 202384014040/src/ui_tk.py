"""tkinter front end - the zero-installation one.

It renders all five screens (menu, level select, play, pause, result) with plain
canvas items, which is fast enough to redraw the whole window every frame
(measured at ~150 fps for a full board on the target laptop).
"""

from __future__ import annotations

import math
import time
import tkinter as tk

import config
import levels
import shapes
import ui_common

BANDS = 24


def _ease(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 1.0 - (1.0 - p) ** 3


def _clamp01(p: float) -> float:
    return max(0.0, min(1.0, p))


class TkApp:
    FRAME_MS = 16

    def __init__(self, shell):
        self.shell = shell
        self.width = ui_common.WIDTH
        self.height = ui_common.HEIGHT

        self.root = tk.Tk()
        self.root.title("Match-3")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(
            self.root,
            width=self.width,
            height=self.height,
            bg=config.hex_color(config.BG_BOTTOM),
            highlightthickness=0,
        )
        self.canvas.pack()
        self.canvas.focus_set()

        self._running = True
        self._press_cell = None
        self._cursor = ""
        self._last = time.perf_counter()
        self._bands = [
            config.hex_color(
                config.mix(config.BG_TOP, config.BG_BOTTOM, i / (BANDS - 1))
            )
            for i in range(BANDS)
        ]

        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Motion>", self._on_motion)
        self.root.bind("<Key>", self._on_key)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    # ----------------------------------------------------------------- run --

    def run(self) -> None:
        self._last = time.perf_counter()
        self.root.after(self.FRAME_MS, self._tick)
        self.root.mainloop()

    def close(self) -> None:
        self._running = False
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def _tick(self) -> None:
        if not self._running:
            return
        now = time.perf_counter()
        dt = min(now - self._last, 0.1)
        self._last = now
        self.shell.update(dt)
        if self.shell.quit:
            self.close()
            return
        self.draw()
        self.root.after(self.FRAME_MS, self._tick)

    # -------------------------------------------------------------- events --

    def _board_cell(self, x, y):
        col = int((x - ui_common.BOARD_X) // config.CELL)
        row = int((y - ui_common.BOARD_Y) // config.CELL)
        if 0 <= row < config.ROWS and 0 <= col < config.COLS:
            return (row, col)
        return None

    def _on_press(self, event) -> None:
        if self.shell.screen == "play":
            cell = self._board_cell(event.x, event.y)
            if cell is not None:
                self._press_cell = cell
                self.shell.game.click(*cell)
                return
        self.shell.click(event.x, event.y)

    def _on_release(self, event) -> None:
        if self._press_cell is not None:
            cell = self._board_cell(event.x, event.y)
            if cell is not None and cell != self._press_cell:
                self.shell.game.click(*cell)
            self._press_cell = None

    def _on_motion(self, event) -> None:
        if self.shell.screen == "play" and self._board_cell(event.x, event.y):
            self._set_cursor("hand2")
            return
        button = self.shell.hover(event.x, event.y)
        self._set_cursor("hand2" if button is not None else "")

    def _set_cursor(self, name: str) -> None:
        if name != self._cursor:
            self._cursor = name
            try:
                self.canvas.config(cursor=name)
            except tk.TclError:
                pass

    def _on_key(self, event) -> None:
        self.shell.key(event.keysym)

    # ------------------------------------------------------------- painting --

    def draw(self) -> None:
        cv = self.canvas
        cv.delete("all")
        self._gradient()

        screen = self.shell.screen
        if screen == "menu":
            self._draw_menu()
        elif screen == "levels":
            self._draw_levels()
        else:
            self._draw_play()

        if screen == "paused":
            self._dim()
            self._draw_pause_panel()
        elif screen == "result":
            self._dim()
            self._draw_result_panel()

        self._draw_buttons()

    def _gradient(self) -> None:
        band = math.ceil(self.height / BANDS)
        for i, color in enumerate(self._bands):
            y = i * band
            self.canvas.create_rectangle(0, y, self.width, y + band, fill=color, outline="")

    def _text(self, x, y, text, size, color, anchor="nw", bold=False):
        font = ("Segoe UI", -int(size), "bold") if bold else ("Segoe UI", -int(size))
        self.canvas.create_text(x, y, text=text, fill=config.hex_color(color),
                                font=font, anchor=anchor)

    def _round(self, x, y, w, h, r, fill, outline=None, width=1):
        pts = shapes.rounded_rect(x, y, w, h, r)
        self.canvas.create_polygon(
            [c for p in pts for c in p],
            fill=config.hex_color(fill) if fill else "",
            outline=config.hex_color(outline) if outline else "",
            width=width,
        )

    def _bar(self, x, y, w, h, ratio, color, back=None):
        self._round(x, y, w, h, h / 2, back or config.PANEL_LIGHT)
        fill_w = max(h, w * _clamp01(ratio)) if ratio > 0 else 0
        if fill_w >= h:
            self._round(x, y, fill_w, h, h / 2, color)

    def _star(self, cx, cy, r, filled, color=None):
        color = color or config.ACCENT
        pts = shapes.star_polygon(cx, cy, r)
        self.canvas.create_polygon(
            [c for p in pts for c in p],
            fill=config.hex_color(color) if filled else "",
            outline=config.hex_color(color if filled else config.TEXT_FAINT),
            width=2,
        )

    def _tile(self, kind, cx, cy, scale):
        radius = config.CELL * 0.40 * scale
        if radius < 2:
            return
        color = config.tile_color(kind)
        cv = self.canvas
        pts = shapes.tile_polygon(kind, cx, cy, radius)
        cv.create_polygon(
            [c for p in pts for c in p],
            fill=config.hex_color(color),
            outline=config.hex_color(config.mix(color, (0, 0, 0), 0.35)),
            width=2,
        )
        gloss = shapes.tile_polygon(kind, cx, cy - radius * 0.18, radius * 0.42)
        cv.create_polygon(
            [c for p in gloss for c in p],
            fill=config.hex_color(config.mix(color, (255, 255, 255), 0.45)),
            outline="",
        )

    def _dim(self) -> None:
        self.canvas.create_rectangle(
            0, 0, self.width, self.height,
            fill=config.hex_color((6, 8, 14)), stipple="gray50", outline="",
        )

    # --------------------------------------------------------------- screens --

    def _draw_menu(self) -> None:
        t = self.shell.transition
        cx = self.width / 2

        # title, with a hard shadow so it reads like a logo
        self._text(cx + 2, 142, "MATCH 3", config.FONT_TITLE, config.BG_BOTTOM,
                   anchor="center", bold=True)
        self._text(cx, 140, "MATCH 3", config.FONT_TITLE, config.TEXT,
                   anchor="center", bold=True)
        self._round(cx - 74, 172, 148, 5, 2.5, config.ACCENT)
        self._text(cx, 200, "swap  -  match  -  cascade", config.FONT_SMALL,
                   config.TEXT_DIM, anchor="center")

        # a little parade of tiles, gently bobbing
        for i in range(6):
            x = cx - 150 + i * 60
            y = 250 + math.sin(t * 2.2 + i * 0.7) * 4
            self._tile(i % config.KINDS, x, y, 0.62)

        progress = self.shell.progress
        self._text(cx, self.height - 58,
                   f"{progress.cleared()} / {levels.count()} levels cleared"
                   f"    {progress.total_stars()} / {levels.count() * 3} stars",
                   config.FONT_SMALL, config.TEXT_FAINT, anchor="center")
        self._text(cx, self.height - 30,
                   "arrow keys to select  -  Enter to confirm  -  Esc to go back",
                   config.FONT_TINY, config.TEXT_FAINT, anchor="center")

    def _draw_levels(self) -> None:
        cx = self.width / 2
        progress = self.shell.progress
        self._text(cx, 92, "SELECT LEVEL", config.FONT_H1, config.TEXT,
                   anchor="center", bold=True)
        self._text(cx, 128,
                   f"{progress.cleared()} of {levels.count()} cleared"
                   f"   -   {progress.total_stars()} stars",
                   config.FONT_SMALL, config.TEXT_DIM, anchor="center")

    def _draw_button(self, button, hot: bool) -> None:
        x, y, w, h = button.rect
        if button.kind == "level":
            self._draw_level_card(button, hot)
            return

        if button.kind == "primary":
            fill = config.mix(config.ACCENT, (255, 255, 255), 0.18 if hot else 0.0)
            self._round(x, y, w, h, 12, fill, config.mix(fill, config.BG_BOTTOM, 0.45))
            color = (22, 26, 36)
        elif button.kind == "icon":
            fill = config.PANEL_LIGHT if not hot else config.PANEL
            self._round(x, y, w, h, 9, fill, config.BORDER)
            cx, cy = x + w / 2, y + h / 2
            bar = config.TEXT if hot else config.TEXT_DIM
            self._round(cx - 6, cy - 7, 4, 14, 1.5, bar)
            self._round(cx + 2, cy - 7, 4, 14, 1.5, bar)
            return
        else:  # ghost
            fill = config.mix(config.PANEL_LIGHT, config.ACCENT, 0.16 if hot else 0.0)
            self._round(x, y, w, h, 12, fill, config.ACCENT if hot else config.BORDER)
            color = config.TEXT

        self._text(x + w / 2, y + h / 2 + 1, button.label, config.FONT_BODY, color,
                   anchor="center", bold=True)

    def _draw_level_card(self, button, hot: bool) -> None:
        x, y, w, h = button.rect
        progress = self.shell.progress
        is_next = button.level == progress.next_level() and not button.locked

        fill = config.PANEL if not button.locked else (24, 29, 42)
        border = config.BORDER
        if is_next:
            border = config.ACCENT
        elif hot:
            border = config.mix(config.BORDER, config.ACCENT, 0.55)
        if hot:
            fill = config.mix(fill, config.BORDER, 0.35)

        self._round(x, y, w, h, 14, fill, border, 2 if (is_next or hot) else 1)

        if button.locked:
            self._text(x + w / 2, y + 18, str(button.level), config.FONT_H2,
                       config.TEXT_FAINT, anchor="n")
            self._draw_lock(x + w / 2, y + h - 34)
            return

        self._text(x + w / 2, y + 12, str(button.level), config.FONT_H1,
                   config.ACCENT if is_next else config.TEXT, anchor="n", bold=True)
        for i in range(3):
            cx = x + w / 2 + (i - 1) * 18
            self._star(cx, y + h - 24, 7, i < button.stars)

    def _draw_lock(self, cx, cy) -> None:
        self._round(cx - 11, cy, 22, 17, 4, config.TEXT_FAINT)
        ring = shapes.arc_ring(cx, cy, 9, 6.5, 180, 360, 8)
        self.canvas.create_polygon(
            [c for p in ring for c in p], fill=config.hex_color(config.TEXT_FAINT),
            outline="",
        )

    def _draw_play(self) -> None:
        game = self.shell.game
        if game is None:
            return
        self._draw_hud(game)
        dx, dy = game.shake_offset()
        self._draw_board(dx, dy)
        self._draw_tiles(dx, dy)
        self._draw_popups(dx, dy)
        self._draw_banner(game)

    def _draw_hud(self, game) -> None:
        pad = config.MARGIN + 2
        self._text(pad, 8, "LEVEL %d" % game.level.number, config.FONT_TINY,
                   config.ACCENT, bold=True)
        self._text(pad, 26, str(game.score), config.FONT_H1, config.TEXT, bold=True)

        cx = self.width / 2
        self._text(cx, 8, "TARGET", config.FONT_TINY, config.TEXT_DIM, anchor="n")
        self._text(cx, 26, str(game.target), config.FONT_H1,
                   config.GOOD if game.target_reached else config.TEXT,
                   anchor="n", bold=True)

        right = self.width - config.MARGIN - 58
        self._text(right, 8, "TIME", config.FONT_TINY, config.TEXT_DIM, anchor="ne")
        low = game.time_left <= 10.0
        self._text(right, 26, _clock_text(game.time_left), config.FONT_H1,
                   config.BAD if low else config.TEXT, anchor="ne", bold=True)

        self._bar(pad, 68, self.width - 2 * pad, 9, game.progress_ratio, config.ACCENT)

    def _draw_board(self, dx, dy) -> None:
        x = ui_common.BOARD_X + dx
        y = ui_common.BOARD_Y + dy
        w = ui_common.BOARD_W
        h = ui_common.BOARD_H
        self._round(x - 8, y - 8, w + 16, h + 16, 14, config.BOARD_BG, config.BORDER, 1)
        for i in range(config.ROWS + 1):
            yy = y + i * config.CELL
            self.canvas.create_line(x, yy, x + w, yy, fill=config.hex_color(config.GRID_LINE))
        for i in range(config.COLS + 1):
            xx = x + i * config.CELL
            self.canvas.create_line(xx, y, xx, y + h, fill=config.hex_color(config.GRID_LINE))

        game = self.shell.game
        if game.selected is not None:
            r, c = game.selected
            self._round(
                x + c * config.CELL + 3, y + r * config.CELL + 3,
                config.CELL - 6, config.CELL - 6, 10, None, config.SELECT, 3,
            )

    def _draw_tiles(self, dx, dy) -> None:
        for view in self.shell.game.tiles():
            cx = ui_common.BOARD_X + (view.col + 0.5) * config.CELL + dx
            cy = ui_common.BOARD_Y + (view.row + 0.5) * config.CELL + dy
            self._tile(view.kind, cx, cy, view.scale)

    def _draw_popups(self, dx, dy) -> None:
        for text, col, row, age in self.shell.game.popups:
            t = min(1.0, age / config.POPUP_TIME)
            x = ui_common.BOARD_X + (col + 0.5) * config.CELL + dx
            y = ui_common.BOARD_Y + (row + 0.5) * config.CELL + dy - 46 * t
            color = config.mix(config.BG, config.ACCENT, 1.0 - t ** 2)
            self._text(x, y, text, config.FONT_BODY, color, anchor="center", bold=True)

    def _draw_banner(self, game) -> None:
        message = game.visible_message()
        if message and game.celebrate <= 0.0:
            cx = ui_common.BOARD_X + ui_common.BOARD_W / 2
            cy = ui_common.BOARD_Y + ui_common.BOARD_H - 34
            self._round(cx - 128, cy - 13, 256, 26, 13, config.BOARD_BG, config.BORDER)
            self._text(cx, cy, message, config.FONT_SMALL, config.TEXT_DIM, anchor="center")
        if game.celebrate > 0.0:
            p = 1.0 - game.celebrate / config.CELEBRATE_TIME
            pulse = 1.0 + 0.12 * math.sin(p * 12.0)
            cx = ui_common.BOARD_X + ui_common.BOARD_W / 2
            cy = ui_common.BOARD_Y + ui_common.BOARD_H * 0.42
            size = int(config.FONT_TITLE * 0.7 * pulse)
            self._text(cx + 2, cy + 2, "TARGET REACHED!", size, config.BG_BOTTOM,
                       anchor="center", bold=True)
            self._text(cx, cy, "TARGET REACHED!", size, config.ACCENT,
                       anchor="center", bold=True)

    def _draw_pause_panel(self) -> None:
        cx = self.width / 2
        inset = 10 * (1.0 - _ease(min(1.0, self.shell.transition / config.SCREEN_POP)))
        self._round(cx - 170 + inset, 236 + inset, 340 - 2 * inset, 300 - 2 * inset,
                    18, config.PANEL, config.BORDER)
        self._text(cx, 262, "PAUSED", config.FONT_H1, config.TEXT, anchor="center", bold=True)
        self._text(cx, 290, "the clock is stopped", config.FONT_SMALL,
                   config.TEXT_DIM, anchor="center")

    def _draw_result_panel(self) -> None:
        game = self.shell.game
        cleared = self.shell.outcome == "cleared"
        cx = self.width / 2
        t = self.shell.transition

        inset = 10 * (1.0 - _ease(min(1.0, t / config.SCREEN_POP)))
        self._round(cx - 225 + inset, 118 + inset, 450 - 2 * inset, 440 - 2 * inset,
                    20, config.PANEL, config.BORDER)

        title = "LEVEL CLEARED" if cleared else "OUT OF TIME"
        self._text(cx, 150, title, config.FONT_H1,
                   config.ACCENT if cleared else config.BAD, anchor="center", bold=True)
        self._text(cx, 180, f"LEVEL {self.shell.level_no} - {game.level.name}",
                   config.FONT_SMALL, config.TEXT_DIM, anchor="center")

        earned = game.stars()
        for i in range(3):
            appear = 0.12 + i * 0.16
            if t < appear:
                continue
            scale = 1.0 + 0.8 * (1.0 - _ease((t - appear) / 0.26))
            filled = i < earned
            self._star(cx + (i - 1) * ui_common.STAR_DX, ui_common.STAR_Y,
                       ui_common.STAR_R * scale, filled,
                       config.ACCENT if filled else config.TEXT_FAINT)

        shown = int(game.score * _ease(min(1.0, t / 0.5)))
        self._text(cx, 292, str(shown), 34, config.TEXT, anchor="center", bold=True)
        self._text(cx, 322, f"target {game.target}   -   best {self.shell.progress.best_of(self.shell.level_no)}",
                   config.FONT_TINY, config.TEXT_FAINT, anchor="center")

    def _draw_buttons(self) -> None:
        buttons = self.shell.buttons()
        index = -1
        for button in buttons:
            if button.enabled:
                index += 1
            hot = button.enabled and index == self.shell.selected
            self._draw_button(button, hot)


def _clock_text(seconds: float) -> str:
    seconds = max(0.0, seconds)
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"

