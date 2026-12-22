"""Numerical reference regressions for the scheduler's bounded CPU fixture."""

import json
import math
import unittest
from unittest.mock import patch

import scheduler_numerical as numerical


class SchedulerNumericalTests(unittest.TestCase):
    def test_receipt_is_repeatable_and_json_serializable(self):
        result = numerical.run()
        self.assertEqual(result, numerical.run())
        self.assertEqual(result["state"], "passed")
        self.assertEqual(result["suite"], numerical.SUITE_ID)
        self.assertEqual(result["cases"], 18)
        self.assertEqual(result["failed"], 0)
        self.assertTrue(math.isfinite(result["max_error"]))
        self.assertLess(result["max_error"], 2e-7)
        self.assertEqual(result, json.loads(json.dumps(result, allow_nan=False)))

    def test_rc_closed_form_half_charge(self):
        t = math.log(2)
        self.assertAlmostEqual(numerical.rc_rk4(t, 256), 0.5, places=11)

    def test_sagitta_of_three_four_five_triangle(self):
        self.assertAlmostEqual(numerical.sagitta_ratio(5, 3), 0.2, places=15)

    def test_report_flags_bad_solver_output(self):
        with patch.object(numerical, "rc_rk4", return_value=0.0):
            result = numerical.run()
        self.assertEqual(result["state"], "failed")
        self.assertEqual(result["failed"], 9)

    def test_report_flags_nonfinite_solver_output(self):
        with patch.object(numerical, "rc_rk4", return_value=float("nan")):
            result = numerical.run()
        self.assertEqual(result["state"], "failed")
        self.assertEqual(result["failed"], 9)
        self.assertTrue(math.isfinite(result["max_error"]))


if __name__ == "__main__":
    unittest.main()
