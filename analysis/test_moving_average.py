import unittest

import numpy as np
import pandas as pd

from analysis.moving_average import (
    calculate_moving_average,
    parse_timestamps,
    summarize_series,
)


class MovingAverageTests(unittest.TestCase):
    def test_ma_requires_full_window_and_uses_trailing_values(self):
        values = pd.Series([1.0, 2.0, 3.0, 4.0])

        result = calculate_moving_average(values, 3)

        self.assertTrue(result.iloc[:2].isna().all())
        self.assertEqual(result.iloc[2], 2.0)
        self.assertEqual(result.iloc[3], 3.0)

    def test_n_one_preserves_raw_data(self):
        values = pd.Series([1.0, 2.0, 3.0])

        pd.testing.assert_series_equal(
            calculate_moving_average(values, 1),
            values,
        )

    def test_metrics_distinguish_noise_from_reference_error(self):
        result = summarize_series(pd.Series([9.0, 11.0]), nominal_mass=10.0)

        self.assertEqual(result["bias_g"], 0.0)
        self.assertEqual(result["MAE_g"], 1.0)
        self.assertEqual(result["RMSE_g"], 1.0)
        self.assertAlmostEqual(result["rms_noise_g"], 1.0)
        self.assertAlmostEqual(result["std_g"], np.sqrt(2.0))

    def test_clock_only_timestamps_handle_midnight_rollover(self):
        timestamps = pd.Series(["23:59:59.500", "00:00:00.000"])

        seconds, clock_only = parse_timestamps(timestamps)

        self.assertTrue(clock_only)
        self.assertEqual(seconds.iloc[1] - seconds.iloc[0], 0.5)


if __name__ == "__main__":
    unittest.main()
