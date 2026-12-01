"""pygame front end.

The pygame mirror of ``ui_tk``: same screens, same layout (both take their
geometry from ``ui_common``), same input rules (both go through ``Shell``).
Only the drawing primitives differ.
"""

from __future__ import annotations

import math

import pygame

import config
import levels
import shapes
import ui_common

BANDS = 40


def _ease(p: float) -> float:
    p = max(0.0, min(1.0, p))
    return 1.0 - (1.0 - p) ** 3


def _clamp01(p: float) -> float:
    return max(0.0, min(1.0, p))


def _clock_text(seconds: float) -> str:
    seconds = max(0.0, seconds)
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


class PygameApp:
    def __init__(self, shell):
        self.shell = shell
        self.width = ui_common.WIDTH
        self.height = ui_common.HEIGHT

        pygame.init()
        pygame.display.set_caption("Match-3")
        self.screen = pygame.display.set_mode((self.width, self.height))
        self.clock = pygame.time.Clock()

        self.fonts: dict[tuple[int, bool], pygame.font.Font] = {}
        self.background = self._make_background()
        self.overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self.overlay.fill((6, 8, 14, 170))

        self.running = True
        self._press_cell = None

    # ----------------------------------------------------------------- run --

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(config.FPS) / 1000.0
            self.handle_events()
            self.shell.update(dt)
            if self.shell.quit:
                self.running = False
                break
            self.draw()
            pygame.display.flip()
        pygame.quit()

    # -------------------------------------------------------------- events --

    def _board_cell(self, pos):
        x, y = pos
        col = int((x - ui_common.BOARD_X) // config.CELL)
        row = int((y - ui_common.BOARD_Y) // config.CELL)
        if 0 <= row < config.ROWS and 0 <= col < config.COLS:
            return (row, col)
        return None

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self._on_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                cell = self._board_cell(event.pos) if self.shell.screen == "play" else None
                if cell is not None:
                    self._press_cell = cell
                    self.shell.game.click(*cell)
                else:
                    self.shell.click(*event.pos)
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if self._press_cell is not None:
                    cell = self._board_cell(event.pos)
                    if cell is not None and cell != self._press_cell:
                        self.shell.game.click(*cell)
                    self._press_cell = None
            elif event.type == pygame.MOUSEMOTION:
                if self.shell.screen == "play" and self._board_cell(event.pos):
                    continue
                self.shell.hover(*event.pos)

    def _on_key(self, key: int) -> None:
        names = {
            pygame.K_UP: "up",
            pygame.K_DOWN: "down",
            pygame.K_LEFT: "left",
            pygame.K_RIGHT: "right",
            pygame.K_RETURN: "return",
            pygame.K_KP_ENTER: "return",
            pygame.K_SPACE: "space",
            pygame.K_ESCAPE: "escape",
            pygame.K_p: "p",
        }
        name = names.get(key)
        if name:
            self.shell.key(name)

    # ------------------------------------------------------------- drawing --

    def draw(self) -> None:
        self.screen.blit(self.background, (0, 0))
        screen = self.shell.screen
        if screen == "menu":
            self.draw_menu()
        elif screen == "levels":
            self.draw_levels()
        else:
            self.draw_play()

        if screen == "paused":
            self.screen.blit(self.overlay, (0, 0))
            self.draw_pause_panel()
        elif screen == "result":
            self.screen.blit(self.overlay, (0, 0))
            self.draw_result_panel()

        self.draw_buttons()

    def _make_background(self) -> pygame.Surface:
        surf = pygame.Surface((self.width, self.height))
        band = math.ceil(self.height / BANDS)
        for i in range(BANDS):
            color = config.mix(config.BG_TOP, config.BG_BOTTOM, i / (BANDS - 1))
            pygame.draw.rect(surf, color, (0, i * band, self.width, band))
        return surf

    def font(self, size: int, bold: bool = False) -> pygame.font.Font:
        key = (int(size), bold)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.SysFont("segoeui", int(size), bold=bold)
        return self.fonts[key]

    def text(self, x, y, text, size, color, anchor="nw", bold=False) -> None:
        surf = self.font(size, bold).render(str(text), True, color)
        rect = surf.get_rect()
        if anchor == "center":
            rect.center = (x, y)
        elif anchor == "n":
            rect.midtop = (x, y)
        elif anchor == "s":
            rect.midbottom = (x, y)
        elif anchor == "ne":
            rect.topright = (x, y)
        elif anchor == "e":
            rect.midright = (x, y)
        elif anchor == "w":
            rect.midleft = (x, y)
        else:
            rect.topleft = (x, y)
        self.screen.blit(surf, rect)

    def round_rect(self, x, y, w, h, r, fill, outline=None, width=1) -> None:
        rect = pygame.Rect(int(x), int(y), int(w), int(h))
        if fill is not None:
            pygame.draw.rect(self.screen, fill, rect, border_radius=int(r))
        if outline is not None:
            pygame.draw.rect(self.screen, outline, rect, width=width, border_radius=int(r))

    def bar(self, x, y, w, h, ratio, color, back=None) -> None:
        self.round_rect(x, y, w, h, h / 2, back or config.PANEL_LIGHT)
        fill_w = max(h, w * _clamp01(ratio)) if ratio > 0 else 0
        if fill_w >= h:
            self.round_rect(x, y, fill_w, h, h / 2, color)

    def star(self, cx, cy, r, filled, color=None) -> None:
        color = color or config.ACCENT
        pts = [(int(px), int(py)) for px, py in shapes.star_polygon(cx, cy, r)]
        if filled:
            pygame.draw.polygon(self.screen, color, pts)
        else:
            pygame.draw.polygon(self.screen, config.TEXT_FAINT, pts, 2)

    def tile(self, kind, cx, cy, scale) -> None:
        radius = config.CELL * 0.40 * scale
        if radius < 2:
            return
        color = config.tile_color(kind)
        pts = [(int(x), int(y)) for x, y in shapes.tile_polygon(kind, cx, cy, radius)]
        pygame.draw.polygon(self.screen, color, pts, 0)
        pygame.draw.polygon(self.screen, config.mix(color, (0, 0, 0), 0.35), pts, 2)
        gloss = [
            (int(x), int(y))
            for x, y in shapes.tile_polygon(kind, cx, cy - radius * 0.18, radius * 0.42)
        ]
        pygame.draw.polygon(self.screen, config.mix(color, (255, 255, 255), 0.45), gloss, 0)

    # --------------------------------------------------------------- screens --

    def draw_menu(self) -> None:
        t = self.shell.transition
        cx = self.width / 2

        self.text(cx + 2, 142, "MATCH 3", config.FONT_TITLE, config.BG_BOTTOM,
                  anchor="center", bold=True)
        self.text(cx, 140, "MATCH 3", config.FONT_TITLE, config.TEXT,
                  anchor="center", bold=True)
        self.round_rect(cx - 74, 172, 148, 5, 2.5, config.ACCENT)
        self.text(cx, 200, "swap  -  match  -  cascade", config.FONT_SMALL,
                  config.TEXT_DIM, anchor="center")

        for i in range(6):
            x = cx - 150 + i * 60
            y = 250 + math.sin(t * 2.2 + i * 0.7) * 4
            self.tile(i % config.KINDS, x, y, 0.62)

        progress = self.shell.progress
        self.text(cx, self.height - 58,
                  f"{progress.cleared()} / {levels.count()} levels cleared"
                  f"    {progress.total_stars()} / {levels.count() * 3} stars",
                  config.FONT_SMALL, config.TEXT_FAINT, anchor="center")
        self.text(cx, self.height - 30,
                  "arrow keys to select  -  Enter to confirm  -  Esc to go back",
                  config.FONT_TINY, config.TEXT_FAINT, anchor="center")

    def draw_levels(self) -> None:
        cx = self.width / 2
        progress = self.shell.progress
        self.text(cx, 92, "SELECT LEVEL", config.FONT_H1, config.TEXT,
                  anchor="center", bold=True)
        self.text(cx, 128,
                  f"{progress.cleared()} of {levels.count()} cleared"
                  f"   -   {progress.total_stars()} stars",
                  config.FONT_SMALL, config.TEXT_DIM, anchor="center")

    def draw_button(self, button, hot: bool) -> None:
        x, y, w, h = button.rect
        if button.kind == "level":
            self.draw_level_card(button, hot)
            return

        if button.kind == "primary":
            fill = config.mix(config.ACCENT, (255, 255, 255), 0.18 if hot else 0.0)
            self.round_rect(x, y, w, h, 12, fill)
            color = (22, 26, 36)
        elif button.kind == "icon":
            self.round_rect(x, y, w, h, 9,
                            config.PANEL_LIGHT if not hot else config.PANEL, config.BORDER)
            cx, cy = x + w / 2, y + h / 2
            bar = config.TEXT if hot else config.TEXT_DIM
            self.round_rect(cx - 6, cy - 7, 4, 14, 1.5, bar)
            self.round_rect(cx + 2, cy - 7, 4, 14, 1.5, bar)
            return
        else:
            fill = config.mix(config.PANEL_LIGHT, config.ACCENT, 0.16 if hot else 0.0)
            self.round_rect(x, y, w, h, 12, fill, config.ACCENT if hot else config.BORDER)
            color = config.TEXT

        self.text(x + w / 2, y + h / 2 + 1, button.label, config.FONT_BODY, color,
                  anchor="center", bold=True)

    def draw_level_card(self, button, hot: bool) -> None:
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

        self.round_rect(x, y, w, h, 14, fill, border, 2 if (is_next or hot) else 1)

        if button.locked:
            self.text(x + w / 2, y + 18, str(button.level), config.FONT_H2,
                      config.TEXT_FAINT, anchor="n")
            self.draw_lock(x + w / 2, y + h - 34)
            return

        self.text(x + w / 2, y + 12, str(button.level), config.FONT_H1,
                  config.ACCENT if is_next else config.TEXT, anchor="n", bold=True)
        for i in range(3):
            cx = x + w / 2 + (i - 1) * 18
            self.star(cx, y + h - 24, 7, i < button.stars)

    def draw_lock(self, cx, cy) -> None:
        self.round_rect(cx - 11, cy, 22, 17, 4, config.TEXT_FAINT)
        ring = [(int(px), int(py)) for px, py in shapes.arc_ring(cx, cy, 9, 6.5, 180, 360, 8)]
        pygame.draw.polygon(self.screen, config.TEXT_FAINT, ring)

    def draw_play(self) -> None:
        game = self.shell.game
        if game is None:
            return
        self.draw_hud(game)
        dx, dy = game.shake_offset()
        self.draw_board(dx, dy)
        self.draw_tiles(dx, dy)
        self.draw_popups(dx, dy)
        self.draw_banner(game)

    def draw_hud(self, game) -> None:
        pad = config.MARGIN + 2
        self.text(pad, 8, f"LEVEL {game.level.number}", config.FONT_TINY,
                  config.ACCENT, bold=True)
        self.text(pad, 26, game.score, config.FONT_H1, config.TEXT, bold=True)

        cx = self.width / 2
        self.text(cx, 8, "TARGET", config.FONT_TINY, config.TEXT_DIM, anchor="n")
        self.text(cx, 26, game.target, config.FONT_H1,
                  config.GOOD if game.target_reached else config.TEXT, anchor="n", bold=True)

        right = self.width - config.MARGIN - 58
        self.text(right, 8, "TIME", config.FONT_TINY, config.TEXT_DIM, anchor="ne")
        low = game.time_left <= 10.0
        self.text(right, 26, _clock_text(game.time_left), config.FONT_H1,
                  config.BAD if low else config.TEXT, anchor="ne", bold=True)

        self.bar(pad, 68, self.width - 2 * pad, 9, game.progress_ratio, config.ACCENT)

    def draw_board(self, dx, dy) -> None:
        x = ui_common.BOARD_X + dx
        y = ui_common.BOARD_Y + dy
        w = ui_common.BOARD_W
        h = ui_common.BOARD_H
        self.round_rect(x - 8, y - 8, w + 16, h + 16, 14, config.BOARD_BG, config.BORDER)
        for i in range(config.ROWS + 1):
            yy = y + i * config.CELL
            pygame.draw.line(self.screen, config.GRID_LINE, (x, yy), (x + w, yy))
        for i in range(config.COLS + 1):
            xx = x + i * config.CELL
            pygame.draw.line(self.screen, config.GRID_LINE, (xx, y), (xx, y + h))

        game = self.shell.game
        if game.selected is not None:
            r, c = game.selected
            self.round_rect(x + c * config.CELL + 3, y + r * config.CELL + 3,
                            config.CELL - 6, config.CELL - 6, 10, None, config.SELECT, 3)

    def draw_tiles(self, dx, dy) -> None:
        for view in self.shell.game.tiles():
            cx = ui_common.BOARD_X + (view.col + 0.5) * config.CELL + dx
            cy = ui_common.BOARD_Y + (view.row + 0.5) * config.CELL + dy
            self.tile(view.kind, cx, cy, view.scale)

    def draw_popups(self, dx, dy) -> None:
        for text, col, row, age in self.shell.game.popups:
            t = min(1.0, age / config.POPUP_TIME)
            x = ui_common.BOARD_X + (col + 0.5) * config.CELL + dx
            y = ui_common.BOARD_Y + (row + 0.5) * config.CELL + dy - 46 * t
            color = config.mix(config.BG, config.ACCENT, 1.0 - t ** 2)
            self.text(x, y, text, config.FONT_BODY, color, anchor="center", bold=True)

    def draw_banner(self, game) -> None:
        message = game.visible_message()
        if message and game.celebrate <= 0.0:
            cx = ui_common.BOARD_X + ui_common.BOARD_W / 2
            cy = ui_common.BOARD_Y + ui_common.BOARD_H - 34
            self.round_rect(cx - 128, cy - 13, 256, 26, 13, config.BOARD_BG, config.BORDER)
            self.text(cx, cy, message, config.FONT_SMALL, config.TEXT_DIM, anchor="center")
        if game.celebrate > 0.0:
            p = 1.0 - game.celebrate / config.CELEBRATE_TIME
            pulse = 1.0 + 0.12 * math.sin(p * 12.0)
            cx = ui_common.BOARD_X + ui_common.BOARD_W / 2
            cy = ui_common.BOARD_Y + ui_common.BOARD_H * 0.42
            size = int(config.FONT_TITLE * 0.7 * pulse)
            self.text(cx + 2, cy + 2, "TARGET REACHED!", size, config.BG_BOTTOM,
                      anchor="center", bold=True)
            self.text(cx, cy, "TARGET REACHED!", size, config.ACCENT,
                      anchor="center", bold=True)

    def draw_pause_panel(self) -> None:
        cx = self.width / 2
        inset = 10 * (1.0 - _ease(min(1.0, self.shell.transition / config.SCREEN_POP)))
        self.round_rect(cx - 170 + inset, 236 + inset, 340 - 2 * inset, 300 - 2 * inset,
                        18, config.PANEL, config.BORDER)
        self.text(cx, 262, "PAUSED", config.FONT_H1, config.TEXT, anchor="center", bold=True)
        self.text(cx, 290, "the clock is stopped", config.FONT_SMALL,
                  config.TEXT_DIM, anchor="center")

    def draw_result_panel(self) -> None:
        game = self.shell.game
        cleared = self.shell.outcome == "cleared"
        cx = self.width / 2
        t = self.shell.transition

        inset = 10 * (1.0 - _ease(min(1.0, t / config.SCREEN_POP)))
        self.round_rect(cx - 225 + inset, 118 + inset, 450 - 2 * inset, 440 - 2 * inset,
                        20, config.PANEL, config.BORDER)

        title = "LEVEL CLEARED" if cleared else "OUT OF TIME"
        self.text(cx, 150, title, config.FONT_H1,
                  config.ACCENT if cleared else config.BAD, anchor="center", bold=True)
        self.text(cx, 180, f"LEVEL {self.shell.level_no} - {game.level.name}",
                  config.FONT_SMALL, config.TEXT_DIM, anchor="center")

        earned = game.stars()
        for i in range(3):
            appear = 0.12 + i * 0.16
            if t < appear:
                continue
            scale = 1.0 + 0.8 * (1.0 - _ease((t - appear) / 0.26))
            self.star(cx + (i - 1) * ui_common.STAR_DX, ui_common.STAR_Y,
                      ui_common.STAR_R * scale, i < earned,
                      config.ACCENT if i < earned else config.TEXT_FAINT)

        shown = int(game.score * _ease(min(1.0, t / 0.5)))
        self.text(cx, 292, shown, 34, config.TEXT, anchor="center", bold=True)
        self.text(cx, 322,
                  f"target {game.target}   -   best {self.shell.progress.best_of(self.shell.level_no)}",
                  config.FONT_TINY, config.TEXT_FAINT, anchor="center")

    def draw_buttons(self) -> None:
        buttons = self.shell.buttons()
        index = -1
        for button in buttons:
            if button.enabled:
                index += 1
            hot = button.enabled and index == self.shell.selected
            self.draw_button(button, hot)

