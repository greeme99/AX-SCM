import unittest

import pandas as pd

from src.services.control_tower_service import (
    build_control_action_rows,
    build_control_risk_rows,
    summarize_control_tower,
    summarize_inventory_kpis,
)


class ControlTowerServiceTest(unittest.TestCase):
    def test_inventory_and_risk_summary_from_operational_data(self):
        df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2026-01-05", "2026-01-12"]),
                "customer": ["C001", "C001"],
                "customer_name": ["A", "A"],
                "product": ["P001", "P002"],
                "product_name": ["Item A", "Item B"],
                "customer_forecast": [100, 200],
                "sales_forecast": [120, 220],
                "actual_order": [110, 230],
                "mps_plan": [100, 210],
                "mps_actual": [90, 190],
                "shipments": [80, 180],
                "inventory": [50, 260],
                "safety_inventory": [70, 120],
                "on_time": [1.0, 0.9],
                "exception_level": ["주의", "정상"],
                "exception_message": ["", ""],
            }
        )
        alerts = [
            {
                "level": "Warning",
                "category": "공급",
                "owner": "생산계획",
                "product": "전체",
                "message": "MPS 변동율 상승",
                "action": "계획 변경 사유 확인",
                "priority_score": 72,
                "status": "미확인",
            }
        ]

        inventory = summarize_inventory_kpis(df)
        control = summarize_control_tower(df, alerts)
        risks = build_control_risk_rows(df, alerts)
        actions = build_control_action_rows(risks)

        self.assertEqual(inventory["risk_item_count"], 1)
        self.assertEqual(inventory["shortage_risk"], 20)
        self.assertGreater(control["purchase"]["purchase_risk_count"], 0)
        self.assertGreaterEqual(control["issues"]["open_issues"], 1)
        self.assertEqual(risks[0]["level"], "Critical")
        self.assertEqual(actions[0]["owner"], risks[0]["owner"])

    def test_empty_data_returns_zero_summary(self):
        inventory = summarize_inventory_kpis(pd.DataFrame())

        self.assertEqual(inventory["total_inventory"], 0)
        self.assertEqual(inventory["risk_item_count"], 0)


if __name__ == "__main__":
    unittest.main()
