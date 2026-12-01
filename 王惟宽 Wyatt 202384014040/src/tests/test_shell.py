"""Tests for the screen state machine.

    python tests/test_shell.py -v
"""

import os
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import levels                 # noqa: E402
import ui_common              # noqa: E402
from progress import Progress  # noqa: E402
from shell import Shell        # noqa: E402
from support import cleanup, tmp_dir  # noqa: E402


def pump(shell, frames=40, dt=0.02):
    for _ in range(frames):
        shell.update(dt)


class ShellTests(unittest.TestCase):
    def setUp(self):
        self.folder = tmp_dir(self._testMethodName)
        self.progress = Progress(self.folder / "progress.json")
        self.shell = Shell(progress=self.progress, seed=1)

    def tearDown(self):
        cleanup()

    def click_button(self, action):
        for button in self.shell.buttons():
            if button.action == action:
                x, y, w, h = button.rect
                return self.shell.click(x + w / 2, y + h / 2)
        raise AssertionError(f"no button with action {action!r} on {self.shell.screen}")

    def test_starts_on_the_menu(self):
        self.assertEqual(self.shell.screen, "menu")
        self.assertEqual(len(self.shell.buttons()), 3)
        self.assertIsNone(self.shell.game)

    def test_play_starts_the_first_level(self):
        self.click_button("play")
        self.assertEqual(self.shell.screen, "play")
        self.assertEqual(self.shell.level_no, 1)
        self.assertEqual(self.shell.game.level.number, 1)

    def test_escape_pauses_and_resumes(self):
        self.click_button("play")
        self.shell.key("escape")
        self.assertEqual(self.shell.screen, "paused")
        self.click_button("resume")
        self.assertEqual(self.shell.screen, "play")

    def test_escape_from_menu_quits(self):
        self.shell.key("escape")
        self.assertTrue(self.shell.quit)

    def test_arrow_keys_move_the_selection(self):
        self.assertEqual(self.shell.selected, 0)
        self.shell.key("down")
        self.assertEqual(self.shell.selected, 1)
        self.shell.key("down")
        self.shell.key("down")           # wraps around to the first button
        self.assertEqual(self.shell.selected, 0)

    def test_enter_activates_the_selected_button(self):
        self.shell.key("down")           # LEVELS
        self.shell.key("return")
        self.assertEqual(self.shell.screen, "levels")

    def test_level_screen_has_one_button_per_level_plus_back(self):
        self.click_button("levels")
        buttons = self.shell.buttons()
        self.assertEqual(len(buttons), levels.count() + 1)

    def test_locked_levels_cannot_be_started(self):
        self.click_button("levels")
        self.click_button("level:5")
        self.assertEqual(self.shell.screen, "levels")
        self.assertIsNone(self.shell.game)

    def test_unlocked_levels_can_be_started(self):
        self.progress.unlock(4)
        self.click_button("levels")
        self.click_button("level:3")
        self.assertEqual(self.shell.screen, "play")
        self.assertEqual(self.shell.level_no, 3)

    def test_reaching_the_target_unlocks_the_next_level(self):
        self.click_button("play")
        self.shell.game.target_reached = True
        self.shell.update(0.02)
        self.assertTrue(self.progress.is_unlocked(2))

    def test_finishing_records_the_result_and_shows_the_result_screen(self):
        self.click_button("play")
        self.shell.game.score = self.shell.game.target + 10
        self.shell.game.finish_early()
        pump(self.shell, 10)
        self.assertEqual(self.shell.screen, "result")
        self.assertEqual(self.shell.outcome, "cleared")
        self.assertGreaterEqual(self.progress.stars_of(1), 1)

    def test_next_button_advances_to_the_next_level(self):
        self.click_button("play")
        self.shell.game.score = self.shell.game.target
        self.shell.game.finish_early()
        pump(self.shell, 10)
        self.click_button("next")
        self.assertEqual(self.shell.screen, "play")
        self.assertEqual(self.shell.level_no, 2)

    def test_a_failed_level_shows_the_timeout_result(self):
        self.click_button("play")
        self.shell.game.time_left = 0.01
        pump(self.shell, 10)
        self.assertEqual(self.shell.screen, "result")
        self.assertEqual(self.shell.outcome, "timeout")
        self.assertEqual(self.progress.stars_of(1), 0)

    def test_retry_restarts_the_same_level(self):
        self.click_button("play")
        self.shell.game.time_left = 0.01
        pump(self.shell, 10)
        self.click_button("retry")
        self.assertEqual(self.shell.screen, "play")
        self.assertEqual(self.shell.level_no, 1)
        self.assertEqual(self.shell.game.score, 0)

    def test_finish_button_ends_the_level(self):
        self.click_button("play")
        self.shell.game.score = self.shell.game.target
        self.click_button("pause")
        self.click_button("finish")
        pump(self.shell, 10)
        self.assertEqual(self.shell.screen, "result")
        self.assertEqual(self.shell.outcome, "cleared")

    def test_pause_stops_the_clock(self):
        self.click_button("play")
        self.click_button("pause")
        before = self.shell.game.time_left
        pump(self.shell, 50)
        self.assertEqual(self.shell.game.time_left, before)

    def test_board_clicks_are_ignored_outside_the_play_screen(self):
        self.assertFalse(self.shell.click(ui_common.BOARD_X + 5, ui_common.BOARD_Y + 5))

    def test_button_hit_testing(self):
        button = ui_common.button_at(self.shell, 5, 5)
        self.assertIsNone(button)
        play = self.shell.buttons()[0]
        x, y, w, h = play.rect
        self.assertEqual(ui_common.button_at(self.shell, x + 1, y + 1), play)


if __name__ == "__main__":
    unittest.main(verbosity=2)


