import unittest
import tempfile
from pathlib import Path

import pandas as pd

from src.services import mps_adjustment_state_service
from src.services.supply_impact_service import (
    build_mps_adjustment_decision_export,
    build_mps_adjustment_decision_rows,
    build_mps_adjustment_recommendations,
    build_supply_impact,
    summarize_mps_adjustment_decisions,
)


class SupplyImpactServiceTest(unittest.TestCase):
    def test_supply_impact_calculates_shortage_and_reflected_plan(self):
        df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2026-01-05", "2026-01-12"]),
                "customer": ["C001", "C001"],
                "customer_name": ["A", "A"],
                "product": ["P001", "P001"],
                "product_name": ["Item", "Item"],
                "customer_forecast": [100, 100],
                "sales_forecast": [100, 100],
                "actual_order": [100, 100],
                "mps_plan": [90, 90],
                "mps_actual": [85, 85],
                "shipments": [80, 80],
                "inventory": [50, 50],
                "safety_inventory": [20, 20],
                "on_time": [1.0, 1.0],
                "exception_level": ["정상", "정상"],
                "exception_message": ["", ""],
            }
        )

        result = build_supply_impact(df, demand_change_pct=20, demand_adjust_rate_pct=50, plan_reflect_rate_pct=50)

        self.assertEqual(result.required_mps_total, 220)
        self.assertEqual(result.reflected_mps_total, 200)
        self.assertEqual(result.mps_plan_shortage, 40)
        self.assertEqual(result.reflected_shortage, 20)
        self.assertEqual(result.shipment_shortage, 60)
        self.assertEqual(result.inventory_risk_count, 0)
        self.assertEqual(result.impact_df["required_mps"].sum(), 220)
        self.assertEqual(result.impact_df["reflected_mps"].sum(), 200)

        recommendations = build_mps_adjustment_recommendations(result.impact_df)
        self.assertEqual(len(recommendations), 2)
        self.assertEqual(sum(item["recommended_adjustment"] for item in recommendations), 40)
        self.assertEqual(sum(item["reflected_shortage"] for item in recommendations), 20)
        self.assertEqual(recommendations[0]["status"], "추가 검토")

    def test_mps_adjustment_decisions_summarize_and_export(self):
        recommendations = [
            {
                "date": "2026-01-05",
                "customer": "C001",
                "customer_name": "A",
                "product": "P001",
                "product_name": "Item",
                "status": "반영 가능",
                "priority_score": 2.0,
                "current_mps": 90,
                "required_mps": 110,
                "reflected_mps": 110,
                "recommended_adjustment": 20,
                "reflected_shortage": 0,
                "shipment_shortage": 30,
            },
            {
                "date": "2026-01-12",
                "customer": "C001",
                "customer_name": "A",
                "product": "P001",
                "product_name": "Item",
                "status": "추가 검토",
                "priority_score": 3.0,
                "current_mps": 90,
                "required_mps": 120,
                "reflected_mps": 105,
                "recommended_adjustment": 30,
                "reflected_shortage": 15,
                "shipment_shortage": 40,
            },
        ]

        rows = build_mps_adjustment_decision_rows(recommendations)
        summary = summarize_mps_adjustment_decisions(rows)

        self.assertEqual(summary["selected_count"], 1)
        self.assertEqual(summary["approved_count"], 1)
        self.assertEqual(summary["approved_adjustment"], 20)
        self.assertEqual(summary["projected_mps_total"], 200)
        self.assertIn("조정안ID", build_mps_adjustment_decision_export(rows).decode("utf-8-sig"))

    def test_mps_adjustment_decisions_are_saved_to_history(self):
        original_path = mps_adjustment_state_service.HISTORY_PATH
        with tempfile.TemporaryDirectory() as temp_dir:
            mps_adjustment_state_service.HISTORY_PATH = Path(temp_dir) / "mps_adjustment_history.json"
            rows = [
                {
                    "id": "MPS-001",
                    "selected": True,
                    "decision": "승인",
                    "date": "2026-01-05",
                    "customer_name": "A",
                    "product_name": "Item",
                    "status": "반영 가능",
                    "priority_score": 2.0,
                    "current_mps": 90,
                    "required_mps": 110,
                    "reflected_mps": 110,
                    "recommended_adjustment": 20,
                    "reflected_shortage": 0,
                    "shipment_shortage": 30,
                    "memo": "라인 증산",
                }
            ]

            entries = mps_adjustment_state_service.save_mps_adjustment_decisions(
                rows,
                actor="Planner",
                memo="주간 확정",
            )
            history = mps_adjustment_state_service.get_mps_adjustment_history()
            summary = mps_adjustment_state_service.summarize_mps_adjustment_history(history)
            df = pd.DataFrame(
                {
                    "date": pd.to_datetime(["2026-01-05"]),
                    "customer": ["C001"],
                    "customer_name": ["A"],
                    "product": ["P001"],
                    "product_name": ["Item"],
                    "customer_forecast": [100],
                    "sales_forecast": [100],
                    "actual_order": [100],
                    "mps_plan": [90],
                    "mps_actual": [90],
                    "shipments": [80],
                    "inventory": [50],
                    "safety_inventory": [20],
                    "on_time": [1.0],
                    "exception_level": ["정상"],
                    "exception_message": [""],
                }
            )
            projected_df, apply_summary = mps_adjustment_state_service.apply_mps_adjustment_history(df, history)
            release_csv = mps_adjustment_state_service.build_mps_adjustment_release_export(history).decode("utf-8-sig")
            release_key = f"{history[0]['batch_id']}|{history[0]['adjustment_id']}"
            changed = mps_adjustment_state_service.update_mps_adjustment_release_statuses(
                {release_key: "반영완료"},
                actor="Executor",
                memo="SAP 업로드 완료",
            )
            updated_history = mps_adjustment_state_service.get_mps_adjustment_history()
            release_history = mps_adjustment_state_service.get_mps_adjustment_release_history()
            updated_summary = mps_adjustment_state_service.summarize_mps_adjustment_history(updated_history)
            updated_release_csv = mps_adjustment_state_service.build_mps_adjustment_release_export(updated_history).decode("utf-8-sig")

            self.assertEqual(len(entries), 1)
            self.assertEqual(history[0]["actor"], "Planner")
            self.assertEqual(history[0]["memo"], "주간 확정")
            self.assertEqual(history[0]["row_memo"], "라인 증산")
            self.assertEqual(summary["saved_count"], 1)
            self.assertEqual(summary["approved_count"], 1)
            self.assertEqual(summary["approved_adjustment"], 20)
            self.assertEqual(projected_df["mps_plan"].sum(), 110)
            self.assertEqual(apply_summary["applied_count"], 1)
            self.assertEqual(apply_summary["mps_plan_delta"], 20)
            self.assertIn("확정MPS", release_csv)
            self.assertIn("배포대기", release_csv)
            self.assertEqual(len(changed), 1)
            self.assertEqual(updated_history[0]["release_status"], "반영완료")
            self.assertEqual(updated_history[0]["release_actor"], "Executor")
            self.assertEqual(len(release_history), 1)
            self.assertEqual(release_history[0]["previous_status"], "배포대기")
            self.assertEqual(release_history[0]["next_status"], "반영완료")
            self.assertEqual(release_history[0]["memo"], "SAP 업로드 완료")
            self.assertEqual(updated_summary["applied"], 1)
            self.assertIn("반영완료", updated_release_csv)
        mps_adjustment_state_service.HISTORY_PATH = original_path

    def test_empty_data_returns_zero_impact(self):
        result = build_supply_impact(pd.DataFrame(), 10, 50, 70)

        self.assertEqual(result.required_mps_total, 0)
        self.assertEqual(result.reflected_mps_total, 0)
        self.assertEqual(result.mps_plan_shortage, 0)
        self.assertEqual(result.inventory_risk_count, 0)
        self.assertEqual(build_mps_adjustment_recommendations(result.impact_df), [])


if __name__ == "__main__":
    unittest.main()
