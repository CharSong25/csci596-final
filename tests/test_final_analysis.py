"""Known-answer checks for reconstruction, sampling metrics and physical schedules."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("final_analysis", ROOT / "scripts/final_analysis.py")
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


def score(values, steps, start=0, end=None):
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    steps = np.array(steps, dtype=np.int64)
    return analysis.evaluate_condition(values, steps, values[steps], start,
                                       len(values) - 1 if end is None else end)


class ReconstructionTests(unittest.TestCase):
    def test_constant_signal_zero_error_and_zero_std(self):
        result = score(np.full((9, 2), 3.0), [0, 4, 8])
        self.assertEqual(result["sample_mean_relative_error"], 0)
        self.assertEqual(result["peak_shortfall_p90"], 0)
        for metrics in result["reconstruction"].values():
            self.assertEqual(metrics["rmse_LJ"], 0)
            self.assertEqual(metrics["nrmse_reference_std"], 0)

    def test_linear_signal_exact_interpolation_known_hold_error(self):
        result = score([1, 2, 3, 4, 5], [0, 2, 4])
        self.assertEqual(result["reconstruction"]["linear_energy_interpolation"]["rmse_LJ"], 0)
        hold = result["reconstruction"]["previous_value_hold"]
        self.assertAlmostEqual(hold["rmse_LJ"], np.sqrt(2 / 5))
        self.assertAlmostEqual(hold["nrmse_reference_std"], np.sqrt(1 / 5))
        self.assertEqual(result["sample_mean_relative_error"], 0)

    def test_unsaved_pulse_cannot_be_recovered(self):
        result = score([1, 5, 1, 1, 1], [0, 2, 4])
        self.assertAlmostEqual(result["peak_shortfall_median"], 0.8)
        self.assertAlmostEqual(result["sample_mean_relative_error"], 4 / 9)
        self.assertEqual(result["reconstruction"][analysis.METHODS[0]],
                         result["reconstruction"][analysis.METHODS[1]])
        for metrics in result["reconstruction"].values():
            self.assertAlmostEqual(metrics["rmse_LJ"], np.sqrt(16 / 5))

    def test_interpolation_not_assumed_to_win(self):
        result = score([5, 5, 5, 5, 1], [0, 4])
        hold, linear = (result["reconstruction"][m]["rmse_LJ"] for m in analysis.METHODS)
        self.assertEqual(hold, 0)
        self.assertAlmostEqual(linear, np.sqrt(14 / 5))

    def test_shifted_schedule_uses_common_window_and_excludes_support_peaks(self):
        result = score(np.arange(1, 9), [1, 4, 7], start=2, end=6)
        self.assertEqual(result["window_reference_frames"], 5)
        self.assertEqual(result["window_saved_frames"], 1)
        self.assertEqual(result["saved_frames"], 3)
        self.assertEqual(result["sample_mean_energy_LJ"], 5)
        self.assertAlmostEqual(result["peak_shortfall_p90"], 2 / 7)
        self.assertEqual(result["reconstruction"][analysis.METHODS[1]]["rmse_LJ"], 0)

    def test_multicolumn_interpolation_matches_independent_numpy_oracle(self):
        steps = np.array([1, 3, 8], dtype=int)
        values = np.array([[0.5, 3], [4, 1], [2, 7]], dtype=float)
        targets = np.arange(1, 9)
        actual = analysis.reconstruct(steps, values, targets, analysis.METHODS[1])
        expected = np.column_stack([np.interp(targets, steps, col) for col in values.T])
        np.testing.assert_allclose(actual, expected, rtol=1e-14, atol=1e-14)
        np.testing.assert_array_equal(actual[[0, 2, 7]], values)
        self.assertTrue(np.all(actual >= values.min(axis=0)))
        self.assertTrue(np.all(actual <= values.max(axis=0)))

    def test_single_saved_time_can_be_evaluated_exactly(self):
        for method in analysis.METHODS:
            np.testing.assert_array_equal(
                analysis.reconstruct([2], [[3, 4]], [2], method), [[3, 4]])

    def test_both_methods_reject_missing_left_or_right_bracket(self):
        for method in analysis.METHODS:
            for targets in ([0, 1, 2], [1, 2, 3]):
                with self.subTest(method=method, targets=targets):
                    with self.assertRaisesRegex(ValueError, "bracketing"):
                        analysis.reconstruct([1, 2], [[1], [2]], targets, method)

    def test_saved_values_must_match_reference(self):
        with self.assertRaisesRegex(ValueError, "differ"):
            analysis.evaluate_condition(np.ones((5, 1)), [0, 4], [[2], [1]], 0, 4)

    def test_empty_sample_window_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "No saved samples"):
            score(np.ones((5, 1)), [0, 4], start=1, end=3)

    def test_zero_std_nonzero_error_has_undefined_nrmse(self):
        result = score([1, 2, 2, 2, 1], [0, 2, 4], start=1, end=3)
        for metrics in result["reconstruction"].values():
            self.assertGreater(metrics["rmse_LJ"], 0)
            self.assertIsNone(metrics["nrmse_reference_std"])
        json.dumps(result, allow_nan=False)

    def test_peak_percentile_is_across_atoms(self):
        # Atomic peak losses: 0%, 50%, 80%; linear P90 is 74%.
        values = [[2, 1, 1], [2, 2, 5], [2, 1, 1]]
        result = score(values, [0, 2])
        self.assertAlmostEqual(result["peak_shortfall_median"], 0.5)
        self.assertAlmostEqual(result["peak_shortfall_p90"], 0.74)

    def test_invalid_energy_and_steps_are_rejected(self):
        invalid = [([[float("nan")]], [0]), ([[-1]], [0]), ([[1]], [0.0]),
                   ([[1], [2]], [1, 1]), ([[1], [2]], [2, 1])]
        for values, steps in invalid:
            with self.subTest(values=values, steps=steps):
                with self.assertRaises(ValueError):
                    analysis.reconstruct(steps, values, [1], analysis.METHODS[1])
        with self.assertRaisesRegex(ValueError, "positive reference peaks"):
            score([0, 0, 0], [0, 2])


class StudyDesignTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "configs/final_study.json").read_text(encoding="utf-8"))

    def test_matrix_and_physical_schedules_are_matched(self):
        cases = analysis.study_cases(self.config)
        self.assertEqual(len(cases), 96)
        self.assertEqual(len({(c["seed"], c["dt"]) for c in cases}), 6)
        grouped = {}
        for case in cases:
            key = (case["seed"], case["interval_time"], case["offset_time"])
            grouped.setdefault(key, []).append(case)
            self.assertLessEqual(case["saved_steps"][0], case["start_step"])
            self.assertGreaterEqual(case["saved_steps"][-1], case["end_step"])
            self.assertLessEqual(case["saved_steps"][-1], case["steps"])
        for main, fine in grouped.values():
            np.testing.assert_allclose(main["saved_steps"] * main["dt"],
                                       fine["saved_steps"] * fine["dt"], atol=1e-12, rtol=0)

    def test_misaligned_time_not_silently_rounded(self):
        with self.assertRaisesRegex(ValueError, "not aligned"):
            analysis.schedule_indices(0.005, 5200, 0.025, 0.001)

    def test_missing_recording_tail_detected_before_md(self):
        self.config["trajectory_end_time"] = 25.0
        for run in self.config["reference_runs"]:
            run["steps"] = round(25 / run["dt"])
        with self.assertRaisesRegex(ValueError, "bracketing"):
            analysis.study_cases(self.config)

    def test_duplicate_schedule_and_acceptance_threshold_rejected(self):
        bad = copy.deepcopy(self.config)
        bad["sampling_schedules"][0]["offset_times"].append(0.0)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            analysis.study_cases(bad)
        self.config["metrics"]["scientific_acceptance_thresholds"] = {"mean": 0.01}
        with self.assertRaisesRegex(ValueError, "pass/fail"):
            analysis.study_cases(self.config)

    def test_storage_uses_actual_total_file_bytes(self):
        result = analysis.storage_metrics(1000, 280, 5)
        self.assertEqual(result["storage_saved_fraction"], 0.72)
        self.assertEqual(result["sampled_bytes"], 280)
        self.assertEqual(result["saved_frames"], 5)
        # Header overhead can make a tiny sparse file larger; do not clip it.
        self.assertAlmostEqual(analysis.storage_metrics(100, 110, 1)["storage_saved_fraction"], -0.1)
        with self.assertRaises(ValueError):
            analysis.storage_metrics(0, 10, 1)


if __name__ == "__main__":
    unittest.main()
