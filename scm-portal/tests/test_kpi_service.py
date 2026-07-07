import unittest

import pandas as pd

from src.services.kpi_service import (
    calculate_bullwhip,
    calculate_forecast_accuracy,
    calculate_forecast_bias,
    calculate_inventory_turnover,
    calculate_mps_adherence,
    calculate_mps_variance,
    calculate_on_time_rate,
    calculate_order_gap_rate,
)


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-01-05", "2026-01-12"]),
            "customer_forecast": [100, 110],
            "sales_forecast": [90, 220],
            "actual_order": [100, 200],
            "mps_plan": [100, 120],
            "mps_actual": [90, 120],
            "shipments": [80, 190],
            "inventory": [50, 70],
            "on_time": [0.90, 0.95],
        }
    )


class KpiServiceTest(unittest.TestCase):
    def test_calculates_core_kpis_from_operational_data(self):
        df = _sample_df()

        self.assertAlmostEqual(calculate_forecast_accuracy(df), 90.0)
        self.assertAlmostEqual(calculate_forecast_bias(df), 10 / 300 * 100)
        self.assertAlmostEqual(calculate_mps_variance(df), 20.0)
        self.assertAlmostEqual(calculate_order_gap_rate(df), 10 / 300 * 100)
        self.assertAlmostEqual(calculate_mps_adherence(df), (1 - 10 / 220) * 100)
        self.assertAlmostEqual(calculate_on_time_rate(df), 92.5)
        self.assertAlmostEqual(calculate_inventory_turnover(df), 67.5)

    def test_empty_data_returns_zero_for_scalar_kpis(self):
        empty = _sample_df().iloc[0:0]

        self.assertEqual(calculate_forecast_accuracy(empty), 0.0)
        self.assertEqual(calculate_forecast_bias(empty), 0.0)
        self.assertEqual(calculate_mps_variance(empty), 0.0)
        self.assertEqual(calculate_order_gap_rate(empty), 0.0)
        self.assertEqual(calculate_mps_adherence(empty), 0.0)
        self.assertEqual(calculate_on_time_rate(empty), 0.0)
        self.assertEqual(calculate_inventory_turnover(empty), 0.0)
        self.assertEqual(calculate_bullwhip(empty), 0.0)


if __name__ == "__main__":
    unittest.main()
