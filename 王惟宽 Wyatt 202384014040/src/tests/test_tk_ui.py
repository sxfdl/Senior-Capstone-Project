"""Smoke test for the tkinter front end.

It builds the window, draws every screen once and clicks through menu -> play ->
result, then closes everything again. No human interaction is needed.

    python tests/test_tk_ui.py -v
"""

import os
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import config                 # noqa: E402
import ui_common              # noqa: E402
from progress import Progress  # noqa: E402
from shell import Shell        # noqa: E402
from support import cleanup, tmp_dir  # noqa: E402

try:
    from ui_tk import TkApp
except Exception as exc:                      # no tkinter, or no display
    raise unittest.SkipTest(f"tkinter unavailable: {exc}")


class FakeEvent:
    def __init__(self, x=0, y=0, keysym=""):
        self.x = x
        self.y = y
        self.keysym = keysym


class TkUiTests(unittest.TestCase):
    def setUp(self):
        self.folder = tmp_dir(self._testMethodName)
        self.progress = Progress(self.folder / "progress.json")
        self.shell = Shell(progress=self.progress, seed=3)
        self.app = TkApp(self.shell)

    def tearDown(self):
        self.app.close()
        cleanup()

    # ------------------------------------------------------------ helpers --

    def pump(self, frames=10, dt=0.02):
        for _ in range(frames):
            self.shell.update(dt)
            self.app.draw()
            self.app.root.update()

    def click_button(self, action):
        for button in self.shell.buttons():
            if button.action == action:
                x, y, w, h = button.rect
                self.app._on_press(FakeEvent(int(x + w / 2), int(y + h / 2)))
                self.app._on_release(FakeEvent(int(x + w / 2), int(y + h / 2)))
                return
        raise AssertionError(f"no button {action!r} on {self.shell.screen}")

    def click_cell(self, row, col):
        x = ui_common.BOARD_X + col * config.CELL + config.CELL // 2
        y = ui_common.BOARD_Y + row * config.CELL + config.CELL // 2
        self.app._on_press(FakeEvent(x, y))
        self.app._on_release(FakeEvent(x, y))

    # -------------------------------------------------------------- tests --

    def test_window_matches_the_shared_layout(self):
        self.assertEqual(self.app.width, ui_common.WIDTH)
        self.assertEqual(self.app.height, ui_common.HEIGHT)

    def test_draws_every_screen(self):
        self.app.draw()                          # menu
        self.assertGreater(len(self.app.canvas.find_all()), 10)

        self.click_button("levels")
        self.app.draw()                          # level select
        self.assertEqual(self.shell.screen, "levels")

        self.click_button("level:1")
        self.pump(3)
        self.assertEqual(self.shell.screen, "play")

        self.click_button("pause")
        self.pump(3)
        self.assertEqual(self.shell.screen, "paused")
        self.click_button("resume")

        self.shell.game.score = self.shell.game.target
        self.shell.game.finish_early()
        self.pump(20)
        self.assertEqual(self.shell.screen, "result")
        self.app.draw()                          # result panel + stars

    def test_board_clicks_swap_two_tiles(self):
        self.click_button("play")
        game = self.shell.game

        def first_move(board):
            for r in range(board.rows):
                for c in range(board.cols):
                    for dr, dc in ((0, 1), (1, 0)):
                        a, b = (r, c), (r + dr, c + dc)
                        if not board.in_bounds(b):
                            continue
                        board._swap_raw(a, b)
                        found = bool(board.find_runs())
                        board._swap_raw(a, b)
                        if found:
                            return a, b
            return None

        move = first_move(game.board)
        self.assertIsNotNone(move)
        (r1, c1), (r2, c2) = move
        self.click_cell(r1, c1)
        self.click_cell(r2, c2)

        for _ in range(200):
            self.shell.update(0.02)
            self.app.draw()
            self.app.root.update()
            if game.state == "ready":
                break
        self.assertGreater(game.score, 0)

    def test_mouse_position_maps_to_cells(self):
        self.click_button("play")
        self.assertEqual(
            self.app._board_cell(ui_common.BOARD_X + 5, ui_common.BOARD_Y + 5), (0, 0)
        )
        self.assertIsNone(self.app._board_cell(2, 2))

    def test_keyboard_pauses_and_quits(self):
        self.click_button("play")
        self.app._on_key(FakeEvent(keysym="Escape"))
        self.assertEqual(self.shell.screen, "paused")
        self.app._on_key(FakeEvent(keysym="Escape"))
        self.assertEqual(self.shell.screen, "menu")

    def test_quit_flag_stops_the_loop(self):
        self.shell.quit = True
        self.app._tick()                          # must not raise, must close
        self.assertFalse(self.app._running)


if __name__ == "__main__":
    unittest.main(verbosity=2)


