import unittest
from datetime import datetime, timedelta

from src.services.audit_log_service import (
    audit_log_download_frame,
    build_audit_log,
    filter_audit_log,
    summarize_audit_log,
)


class AuditLogServiceTest(unittest.TestCase):
    def test_builds_filters_and_summarizes_combined_audit_log(self):
        now = datetime(2026, 7, 11, 12, 0, 0)
        action_history = [
            {
                "action_id": "A-1",
                "issue_id": "I-1",
                "changed_at": (now - timedelta(hours=2)).isoformat(),
                "actor": "김운영",
                "previous_status": "Open",
                "next_status": "Blocked",
                "previous_progress": 20,
                "next_progress": 40,
                "next_next_action": "공급사 회신 확인",
                "owner": "박민재",
                "target_date": "2026-07-12",
                "memo": "회신 지연",
            }
        ]
        supply_history = [
            {
                "exception_id": "E-1",
                "changed_at": (now - timedelta(days=2)).isoformat(),
                "actor": "SCM 운영",
                "previous_status": "조치중",
                "next_status": "완료",
                "product_name": "Item A",
                "customer_name": "Alpha",
                "action": "MPS 상향 반영",
                "memo": "완료 확인",
            }
        ]

        audit_log = build_audit_log(action_history, supply_history)
        summary = summarize_audit_log(audit_log, now=now)
        filtered = filter_audit_log(audit_log, source_type="조치", actor="김운영", next_status="Blocked", keyword="공급사")
        download = audit_log_download_frame(filtered)

        self.assertEqual(len(audit_log), 2)
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["last_24h"], 1)
        self.assertEqual(summary["completed"], 1)
        self.assertEqual(summary["blocked"], 1)
        self.assertEqual(summary["action_changes"], 1)
        self.assertEqual(summary["exception_changes"], 1)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(download.iloc[0]["대상ID"], "A-1")

    def test_empty_audit_log_has_expected_columns_and_zero_summary(self):
        audit_log = build_audit_log([], [])
        summary = summarize_audit_log(audit_log)

        self.assertTrue(audit_log.empty)
        self.assertEqual(summary["total"], 0)
        self.assertIn("변경시각", audit_log.columns)


if __name__ == "__main__":
    unittest.main()
