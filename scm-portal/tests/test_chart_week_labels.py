import unittest

import pandas as pd

from src.components.charts import _sap_week_label


class ChartWeekLabelTest(unittest.TestCase):
    def test_sap_week_label_uses_calendar_week(self):
        labels = _sap_week_label(pd.Series(pd.to_datetime(["2026-01-01", "2026-01-05"]))).tolist()

        self.assertEqual(labels, ["W01", "W02"])


if __name__ == "__main__":
    unittest.main()
