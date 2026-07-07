import unittest

import pandas as pd

from src.services.scenario_service import build_demand_scenario


class ScenarioServiceTest(unittest.TestCase):
    def test_demand_increase_recalculates_scenario_outputs(self):
        df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2026-01-05", "2026-01-12"]),
                "customer": ["C001", "C001"],
                "customer_name": ["A", "A"],
                "product": ["P001", "P001"],
                "product_name": ["Item", "Item"],
                "customer_forecast": [100, 100],
                "sales_forecast": [100, 100],
                "actual_order": [95, 95],
                "mps_plan": [100, 100],
                "mps_actual": [95, 95],
                "shipments": [90, 90],
                "inventory": [60, 60],
                "safety_inventory": [30, 30],
                "on_time": [1.0, 1.0],
                "exception_level": ["정상", "정상"],
                "exception_message": ["", ""],
            }
        )

        result = build_demand_scenario(df, 20, 50)

        self.assertEqual(result.baseline_demand, 200)
        self.assertEqual(result.scenario_demand, 240)
        self.assertEqual(result.adjusted_demand, 220)
        self.assertEqual(result.additional_demand, 40)
        self.assertEqual(result.adjusted_additional_demand, 20)
        self.assertEqual(result.reduced_gap, 20)
        self.assertEqual(result.remaining_gap, 20)
        self.assertEqual(result.scenario_inventory, 80)
        self.assertEqual(result.adjusted_inventory, 100)
        self.assertEqual(result.shortage_qty, 60)
        self.assertEqual(result.adjusted_shortage_qty, 40)
        self.assertGreaterEqual(result.exception_count, 1)
        self.assertEqual(result.scenario_df["sales_forecast"].sum(), 240)
        self.assertEqual(result.scenario_df["mps_plan"].sum(), 240)
        self.assertEqual(result.adjusted_df["sales_forecast"].sum(), 220)
        self.assertEqual(result.adjusted_df["mps_plan"].sum(), 220)

    def test_empty_data_returns_zero_scenario(self):
        result = build_demand_scenario(pd.DataFrame(), 10)

        self.assertEqual(result.baseline_demand, 0)
        self.assertEqual(result.scenario_demand, 0)
        self.assertEqual(result.adjusted_demand, 0)
        self.assertEqual(result.shortage_qty, 0)
        self.assertEqual(result.adjusted_shortage_qty, 0)
        self.assertEqual(result.exception_count, 0)
        self.assertEqual(result.adjusted_exception_count, 0)


if __name__ == "__main__":
    unittest.main()
