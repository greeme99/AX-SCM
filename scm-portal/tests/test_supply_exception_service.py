import unittest
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from src.services.supply_exception_service import (
    analyze_supply_exceptions,
    filter_supply_exceptions,
    filter_supply_exceptions_by_owner,
    get_supply_exception_owners,
    summarize_supply_exception_owner_queue,
    summarize_supply_exceptions,
)
from src.services.supply_exception_sla_service import (
    apply_supply_exception_sla,
    filter_supply_exception_sla,
    summarize_supply_exception_sla,
)
from src.services import supply_exception_state_service


class SupplyExceptionServiceTest(unittest.TestCase):
    def test_analyze_supply_exceptions_classifies_cause_and_action(self):
        impact_df = pd.DataFrame(
            {
                "date": pd.to_datetime(["2026-01-05", "2026-01-12"]),
                "customer": ["C001", "C002"],
                "customer_name": ["Alpha", "Beta"],
                "product": ["P001", "P002"],
                "product_name": ["Item A", "Item B"],
                "sales_forecast": [100, 100],
                "mps_plan": [90, 120],
                "mps_actual": [85, 120],
                "shipments": [80, 120],
                "inventory": [100, 5],
                "safety_inventory": [20, 30],
                "required_mps": [120, 120],
                "reflected_mps": [105, 120],
            }
        )

        exceptions = analyze_supply_exceptions(impact_df)

        self.assertEqual(len(exceptions), 2)
        self.assertIn("id", exceptions[0])
        self.assertEqual(exceptions[0]["level"], "Critical")
        self.assertEqual(exceptions[0]["cause"], "재고 안전선 미달")
        self.assertIn("안전재고", exceptions[0]["action"])
        self.assertEqual(exceptions[1]["cause"], "MPS 계획 미반영")
        self.assertGreater(exceptions[0]["priority_score"], exceptions[1]["priority_score"])

    def test_filter_and_summary_supply_exceptions(self):
        exceptions = [
            {"level": "Critical", "inventory_risk": True, "status": "미확인"},
            {"level": "Warning", "inventory_risk": False, "status": "완료"},
        ]

        summary = summarize_supply_exceptions(exceptions)
        filtered = filter_supply_exceptions(exceptions, "Critical")

        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["critical"], 1)
        self.assertEqual(summary["inventory_risk"], 1)
        self.assertEqual(summary["open"], 1)
        self.assertEqual(summary["done"], 1)
        self.assertEqual(len(filtered), 1)

    def test_owner_queue_filters_and_summarizes_exceptions(self):
        exceptions = [
            {"owner": "생산계획", "status": "미확인", "sla_status": "SLA 초과"},
            {"owner": "생산계획", "status": "조치중", "sla_status": "SLA 임박"},
            {"owner": "물류/출고", "status": "완료", "sla_status": "완료"},
        ]

        owners = get_supply_exception_owners(exceptions)
        queue = filter_supply_exceptions_by_owner(exceptions, "생산계획")
        summary = summarize_supply_exception_owner_queue(queue)

        self.assertEqual(owners, ["물류/출고", "생산계획"])
        self.assertEqual(len(queue), 2)
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["open"], 2)
        self.assertEqual(summary["sla_breached"], 1)
        self.assertEqual(summary["sla_near_due"], 1)

    def test_supply_exception_statuses_are_saved_and_applied(self):
        original_path = supply_exception_state_service.STATE_PATH
        original_history_path = supply_exception_state_service.HISTORY_PATH
        with tempfile.TemporaryDirectory() as temp_dir:
            supply_exception_state_service.STATE_PATH = Path(temp_dir) / "supply_exception_status.json"
            supply_exception_state_service.HISTORY_PATH = Path(temp_dir) / "supply_exception_history.json"
            exceptions = [
                {
                    "id": "E001",
                    "level": "Warning",
                    "inventory_risk": False,
                    "priority_score": 80.0,
                    "product_name": "Item A",
                    "customer_name": "Alpha",
                    "date": "2026-01-05",
                    "cause": "MPS 계획 미반영",
                    "action": "MPS 계획 상향",
                }
            ]

            supply_exception_state_service.update_supply_exception_statuses(
                {"E001": "완료"},
                actor="Planner",
                memo="생산계획 반영 완료",
                exception_lookup={"E001": exceptions[0]},
            )
            enriched = supply_exception_state_service.apply_supply_exception_statuses(exceptions)
            history = supply_exception_state_service.get_supply_exception_history()
            history_summary = supply_exception_state_service.summarize_supply_exception_history(history)

            self.assertEqual(enriched[0]["status"], "완료")
            self.assertEqual(enriched[0]["priority_score"], 0.0)
            self.assertEqual(supply_exception_state_service.filter_supply_exception_status(enriched, "완료"), enriched)
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]["actor"], "Planner")
            self.assertEqual(history[0]["memo"], "생산계획 반영 완료")
            self.assertEqual(history[0]["next_status"], "완료")
            self.assertEqual(history_summary["changes"], 1)
            self.assertEqual(history_summary["completed"], 1)
        supply_exception_state_service.STATE_PATH = original_path
        supply_exception_state_service.HISTORY_PATH = original_history_path


    def test_supply_exception_sla_uses_custom_admin_policy(self):
        now = datetime(2026, 6, 23, 12, 0, 0)
        exceptions = [
            {
                "id": "C001",
                "level": "Critical",
                "date": (now - timedelta(hours=13)).isoformat(),
                "status": "미확인",
                "priority_score": 100.0,
            },
            {
                "id": "W001",
                "level": "Warning",
                "date": (now - timedelta(hours=37)).isoformat(),
                "status": "조치중",
                "priority_score": 60.0,
            },
        ]
        policy = {"Critical": 12, "Warning": 48, "Info": 96, "near_due_ratio": 0.75}

        enriched = apply_supply_exception_sla(exceptions, now=now, sla_policy=policy)
        by_id = {item["id"]: item for item in enriched}

        self.assertEqual(by_id["C001"]["sla_hours"], 12.0)
        self.assertEqual(by_id["C001"]["sla_status"], "SLA 초과")
        self.assertEqual(by_id["W001"]["sla_hours"], 48.0)
        self.assertEqual(by_id["W001"]["sla_status"], "SLA 임박")

    def test_supply_exception_sla_marks_near_due_and_breached(self):
        now = datetime(2026, 6, 23, 12, 0, 0)
        exceptions = [
            {
                "id": "C001",
                "level": "Critical",
                "date": (now - timedelta(hours=25)).isoformat(),
                "status": "미확인",
                "priority_score": 100.0,
            },
            {
                "id": "W001",
                "level": "Warning",
                "date": (now - timedelta(hours=60)).isoformat(),
                "status": "조치중",
                "priority_score": 60.0,
            },
            {
                "id": "W002",
                "level": "Warning",
                "date": (now - timedelta(hours=100)).isoformat(),
                "status": "완료",
                "priority_score": 0.0,
            },
        ]

        enriched = apply_supply_exception_sla(exceptions, now=now)
        summary = summarize_supply_exception_sla(enriched)

        by_id = {item["id"]: item for item in enriched}
        self.assertEqual(by_id["C001"]["sla_status"], "SLA 초과")
        self.assertEqual(by_id["W001"]["sla_status"], "SLA 임박")
        self.assertEqual(by_id["W002"]["sla_status"], "완료")
        self.assertEqual(summary["breached"], 1)
        self.assertEqual(summary["near_due"], 1)
        self.assertEqual(len(filter_supply_exception_sla(enriched, "SLA 초과")), 1)


if __name__ == "__main__":
    unittest.main()
