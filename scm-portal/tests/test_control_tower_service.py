import unittest

import pandas as pd

from src.services.control_tower_service import (
    build_control_action_rows,
    build_control_risk_rows,
    build_eis_brief,
    build_eis_decision_rows,
    build_supply_exception_risk_rows,
    merge_control_risk_rows,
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


    def test_eis_brief_prioritizes_critical_risks_and_open_actions(self):
        control = {
            "inventory": {"shortage_risk": 20.0},
            "issues": {"open_issues": 3, "top_owner": "생산계획"},
            "purchase": {"purchase_risk_count": 2},
        }
        kpis = {"forecast_accuracy": "82.0%", "mps_adherence": "91.0%"}
        risk_rows = [
            {
                "type": "공급",
                "level": "Critical",
                "owner": "생산계획",
                "target": "Item A",
                "issue": "MPS 계획 미반영",
                "action": "계획 조정 승인",
                "priority": 120,
                "status": "미확인",
            }
        ]
        action_rows = [
            {"owner": "박민재", "task": "공급사 회신 확인", "source": "구매", "target": "I-1", "status": "Blocked", "priority": 20},
            {"owner": "오지훈", "task": "수요 재검토", "source": "수요", "target": "I-2", "status": "완료", "priority": 100},
        ]

        brief = build_eis_brief(control, kpis, risk_rows, action_rows)
        decisions = build_eis_decision_rows(risk_rows, action_rows)

        self.assertEqual(brief["critical_risks"], 1)
        self.assertEqual(brief["blocked_actions"], 1)
        self.assertEqual(brief["open_actions"], 1)
        self.assertEqual(brief["top_focus"], "MPS 계획 미반영")
        self.assertLess(brief["health_score"], 100)
        self.assertEqual(decisions[0]["urgency"], "즉시 판단")
        self.assertIn("계획 조정", decisions[0]["decision"])


    def test_supply_exception_sla_rows_merge_into_eis_risk_queue(self):
        base_rows = [
            {
                "type": "구매",
                "level": "Warning",
                "owner": "구매",
                "target": "Material A",
                "issue": "미확정 PO",
                "action": "납기 확약",
                "priority": 70,
                "status": "미확인",
            }
        ]
        exceptions = [
            {
                "level": "Warning",
                "owner": "생산계획",
                "product_name": "Item A",
                "cause": "MPS 계획 미반영",
                "action": "계획 상향 승인",
                "priority_score": 130,
                "status": "조치중",
                "sla_status": "SLA 초과",
                "age_hours": 30,
                "sla_hours": 24,
            }
        ]

        supply_rows = build_supply_exception_risk_rows(exceptions)
        merged = merge_control_risk_rows(base_rows, supply_rows)
        decisions = build_eis_decision_rows(merged, [])

        self.assertEqual(merged[0]["type"], "공급계획")
        self.assertEqual(merged[0]["level"], "Critical")
        self.assertEqual(merged[0]["sla_status"], "SLA 초과")
        self.assertEqual(decisions[0]["urgency"], "즉시 판단")
        self.assertIn("계획 상향", decisions[0]["decision"])

    def test_empty_data_returns_zero_summary(self):
        inventory = summarize_inventory_kpis(pd.DataFrame())

        self.assertEqual(inventory["total_inventory"], 0)
        self.assertEqual(inventory["risk_item_count"], 0)


if __name__ == "__main__":
    unittest.main()
