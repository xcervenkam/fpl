"""Offline starter tests; forecasts are not implemented."""

import unittest

from fpl_lab.squad.horizon import select_horizon


class HorizonTests(unittest.TestCase):
    def test_select_uninterrupted_gameweek_sequence(self):
        self.assertEqual(select_horizon([18, 19, 20, 21, 22], 19, 3), (19, 20, 21))

    def test_select_unavailable_start(self):
        with self.assertRaises(ValueError):
            select_horizon([18, 19], 20, 1)

    def test_reject_horizon_past_available_schedule(self):
        with self.assertRaises(ValueError):
            select_horizon([37, 38], 37, 3)

    def test_reject_invalid_or_duplicate_input(self):
        with self.assertRaises(ValueError):
            select_horizon([18], 18, 0)
        with self.assertRaises(ValueError):
            select_horizon([18, 18], 18, 1)
