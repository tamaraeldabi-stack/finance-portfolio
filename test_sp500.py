from pathlib import Path
import runpy
import unittest
import pandas as pd

model = runpy.run_path(str(Path(__file__).with_name("sp500-analysis.py")))


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.data = model["demo"]()

    def test_unavailable_outcomes_do_not_change_prediction(self):
        predict = model["predict"]
        row = self.data.iloc[-1]
        before = predict(self.data, row)
        self.data.loc[self.data.target_available_at > row.origin, "actual"] *= 2
        self.assertEqual(before, predict(self.data, row))

    def test_late_factor_rejected(self):
        self.data.loc[0, model["READY"]] += pd.Timedelta(days=1)
        with self.assertRaises(ValueError):
            model["evaluate"](self.data)

    def test_duplicate_dates_rejected(self):
        with self.assertRaises(ValueError):
            model["evaluate"](pd.concat([self.data, self.data]))

    def test_scores_bounded(self):
        result = model["evaluate"](self.data)
        self.assertEqual(len(result), 37)
        for col in ["forecast_score", "baseline_score"]:
            self.assertTrue(result[col].between(0, 50).all())
