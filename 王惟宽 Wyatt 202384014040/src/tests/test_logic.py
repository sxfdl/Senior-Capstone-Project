"""Tests for the game rules.

Run them with:

    python tests/test_logic.py -v
"""

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config                              # noqa: E402
import levels                              # noqa: E402
from board import Board, Clear, Fall, Refill   # noqa: E402
from game import Game                       # noqa: E402

SWAP_FIXTURE = [
    [0, 2, 1],
    [1, 0, 2],
    [0, 2, 1],
]


def run_until_ready(game, limit=5000):
    """Advance frames until the game can accept input again."""
    for _ in range(limit):
        game.update(0.02)
        if game.state == "ready" or game.finished:
            return
    raise AssertionError("the game did not settle")


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.board = Board(rng=random.Random(1234))

    def test_new_board_has_no_ready_made_matches(self):
        self.assertEqual(self.board.find_runs(), [])

    def test_new_board_has_at_least_one_move(self):
        self.assertTrue(self.board.has_valid_move())

    def test_new_board_only_contains_valid_kinds(self):
        for row in self.board.grid:
            for kind in row:
                self.assertIn(kind, range(config.KINDS))

    def test_horizontal_run_is_found(self):
        self.board.load([
            [0, 0, 0],
            [1, 2, 3],
        ])
        runs = self.board.find_runs()
        self.assertEqual(len(runs), 1)
        self.assertEqual(sorted(runs[0]), [(0, 0), (0, 1), (0, 2)])

    def test_vertical_run_is_found(self):
        self.board.load([
            [4, 1],
            [4, 2],
            [4, 3],
        ])
        runs = self.board.find_runs()
        self.assertEqual(len(runs), 1)
        self.assertEqual(sorted(runs[0]), [(0, 0), (1, 0), (2, 0)])

    def test_two_in_a_row_is_not_a_match(self):
        self.board.load([
            [0, 0, 1],
            [1, 2, 3],
        ])
        self.assertEqual(self.board.find_runs(), [])

    def test_long_run_is_reported_once(self):
        self.board.load([
            [1, 1, 1, 1],
            [0, 2, 3, 4],
        ])
        runs = self.board.find_runs()
        self.assertEqual(len(runs), 1)
        self.assertEqual(len(runs[0]), 4)

    def test_swap_between_non_neighbours_is_rejected(self):
        self.assertFalse(self.board.try_swap((0, 0), (2, 2)))

    def test_pointless_swap_is_undone(self):
        self.board.load(SWAP_FIXTURE)
        before = [row[:] for row in self.board.grid]
        self.assertFalse(self.board.try_swap((0, 0), (0, 1)))
        self.assertEqual(self.board.grid, before)

    def test_swap_that_makes_a_run_is_kept(self):
        self.board.load(SWAP_FIXTURE)
        self.assertTrue(self.board.try_swap((1, 0), (1, 1)))
        self.assertEqual([self.board.grid[r][0] for r in range(3)], [0, 0, 0])

    def test_gravity_compacts_each_column(self):
        self.board.load([
            [0, None, 1],
            [None, 2, None],
            [3, None, 4],
        ])
        self.board._collapse()
        self.assertEqual(self.board.grid[2], [3, 2, 4])
        self.assertEqual(self.board.grid[1], [0, None, 1])
        self.assertIsNone(self.board.grid[0][0])

    def test_refill_fills_every_empty_cell(self):
        self.board.load([
            [0, None, 1],
            [None, 2, None],
            [3, None, 4],
        ])
        self.board._collapse()
        self.board._refill()
        for row in self.board.grid:
            for kind in row:
                self.assertIsNotNone(kind)

    def test_cascade_leaves_a_stable_full_board(self):
        self.board.load(SWAP_FIXTURE)
        self.assertTrue(self.board.try_swap((1, 0), (1, 1)))
        steps = list(self.board.resolve())

        self.assertIsInstance(steps[0], Clear)
        self.assertEqual(len(steps[0].tiles), 3)
        self.assertEqual(steps[0].combo, 1)
        for step in steps:
            self.assertIsInstance(step, (Clear, Fall, Refill))

        self.assertEqual(self.board.find_runs(), [])
        for row in self.board.grid:
            for kind in row:
                self.assertIsNotNone(kind)

    def test_shuffle_keeps_tile_counts_and_avoids_runs(self):
        before = sorted(k for row in self.board.grid for k in row)
        self.board.shuffle()
        after = sorted(k for row in self.board.grid for k in row)
        self.assertEqual(before, after)
        self.assertEqual(self.board.find_runs(), [])
        self.assertTrue(self.board.has_valid_move())

    def test_resolve_on_a_stable_board_yields_nothing(self):
        self.board.load([
            [0, 1, 0],
            [1, 0, 1],
        ])
        self.assertEqual(list(self.board.resolve()), [])


class LevelTests(unittest.TestCase):
    def test_levels_are_well_formed(self):
        self.assertGreater(levels.count(), 0)
        for number in range(1, levels.count() + 1):
            level = levels.get(number)
            self.assertIsNotNone(level)
            self.assertEqual(level.number, number)
            self.assertGreater(level.target, 0)
            self.assertGreater(level.time_limit, 0)

    def test_targets_increase(self):
        targets = [levels.get(n).target for n in range(1, levels.count() + 1)]
        self.assertEqual(targets, sorted(targets))

    def test_star_thresholds(self):
        level = levels.get(1)
        self.assertEqual(levels.stars_for(level, 0), 0)
        self.assertEqual(levels.stars_for(level, level.target - 1), 0)
        self.assertEqual(levels.stars_for(level, level.target), 1)
        self.assertEqual(levels.stars_for(level, int(level.target * 1.4)), 2)
        self.assertEqual(levels.stars_for(level, int(level.target * 1.8)), 3)
        self.assertEqual(levels.get(0), None)
        self.assertEqual(levels.get(levels.count() + 1), None)


class GameTests(unittest.TestCase):
    def setUp(self):
        self.level = levels.get(1)
        self.game = Game(self.level, rng=random.Random(7))

    def test_starts_at_zero_with_the_level_clock(self):
        self.assertEqual(self.game.score, 0)
        self.assertEqual(self.game.time_left, self.level.time_limit)
        self.assertEqual(self.game.target, self.level.target)
        self.assertFalse(self.game.finished)
        self.assertEqual(self.game.progress_ratio, 0.0)

    def test_score_goes_up_after_a_real_move(self):
        self.game.board.load(SWAP_FIXTURE)
        self.game.click(1, 0)
        self.game.click(1, 1)
        run_until_ready(self.game)
        self.assertGreaterEqual(self.game.score, 3 * config.SCORE_PER_BLOCK)
        self.assertEqual(self.game.score % config.SCORE_PER_BLOCK, 0)

    def test_selection_flow(self):
        self.game.click(0, 0)
        self.assertEqual(self.game.selected, (0, 0))
        self.game.click(0, 0)
        self.assertIsNone(self.game.selected)
        self.game.click(0, 0)
        self.game.click(7, 7)
        self.assertEqual(self.game.selected, (7, 7))

    def test_invalid_swap_costs_nothing(self):
        self.game.board.load(SWAP_FIXTURE)
        self.game.click(0, 0)
        self.game.click(0, 1)
        run_until_ready(self.game)
        self.assertEqual(self.game.score, 0)

    def test_timeout_when_target_is_missed(self):
        self.game.time_left = 0.01
        run_until_ready(self.game)
        self.assertTrue(self.game.finished)
        self.assertEqual(self.game.outcome, "timeout")
        self.assertEqual(self.game.stars(), 0)

    def test_cleared_when_target_is_met(self):
        self.game.score = self.game.target
        self.game.time_left = 0.01
        run_until_ready(self.game)
        self.assertEqual(self.game.outcome, "cleared")
        self.assertEqual(self.game.stars(), 1)

    def test_target_reached_sets_the_celebration(self):
        self.game.board.load(SWAP_FIXTURE)
        self.game.score = self.game.target - 1
        self.game.click(1, 0)
        self.game.click(1, 1)
        run_until_ready(self.game)
        self.assertTrue(self.game.target_reached)
        self.assertGreater(self.game.celebrate, 0.0)
        self.assertEqual(self.game.progress_ratio, 1.0)

    def test_finish_early_keeps_the_score(self):
        self.game.score = self.game.target + 50
        self.game.finish_early()
        self.assertTrue(self.game.finished)
        self.assertEqual(self.game.outcome, "cleared")
        self.assertEqual(self.game.score, self.game.target + 50)
        self.assertEqual(self.game.stars(), 1)

    def test_clicking_is_ignored_after_the_end(self):
        self.game.time_left = 0.01
        run_until_ready(self.game)
        self.game.click(0, 0)
        self.assertIsNone(self.game.selected)

    def test_restart_resets_the_round(self):
        self.game.score = 12345
        self.game.restart()
        self.assertEqual(self.game.score, 0)
        self.assertEqual(self.game.time_left, self.level.time_limit)
        self.assertFalse(self.game.finished)
        self.assertEqual(self.game.board.find_runs(), [])

    def test_random_play_keeps_the_board_consistent(self):
        rng = random.Random(99)
        game = Game(levels.get(8), rng=random.Random(11))
        game.time_left = 10 ** 6           # never run out during the test

        for _ in range(120):
            r, c = rng.randrange(config.ROWS), rng.randrange(config.COLS)
            dr, dc = rng.choice([(0, 1), (1, 0), (0, -1), (-1, 0)])
            r2, c2 = r + dr, c + dc
            if not game.board.in_bounds((r2, c2)):
                continue
            score_before = game.score
            game.click(r, c)
            game.click(r2, c2)
            run_until_ready(game)

            self.assertEqual(game.board.find_runs(), [])
            for row in game.board.grid:
                for kind in row:
                    self.assertIn(kind, range(config.KINDS))
            self.assertGreaterEqual(game.score, score_before)

    def test_popups_expire(self):
        self.game.board.load(SWAP_FIXTURE)
        self.game.click(1, 0)
        self.game.click(1, 1)
        run_until_ready(self.game)
        for _ in range(120):
            self.game.update(0.02)
        self.assertEqual(self.game.popups, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
