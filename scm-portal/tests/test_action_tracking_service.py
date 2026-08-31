import tempfile
import unittest
from pathlib import Path

import pandas as pd

import src.services.action_tracking_service as action_service
from src.services.action_tracking_service import (
    action_owner_queue,
    apply_action_tracking_updates,
    enrich_action_tracking,
    filter_action_tracking,
    get_action_tracking_history,
    summarize_action_tracking,
    summarize_action_tracking_history,
    update_action_tracking_records,
)


class ActionTrackingServiceTest(unittest.TestCase):
    def test_enriches_actions_with_issue_and_sla_context(self):
        actions = pd.DataFrame(
            {
                "조치ID": ["A-1", "A-2", "A-3"],
                "이슈ID": ["I-1", "I-2", "I-3"],
                "담당부서": ["구매", "구매", "영업"],
                "담당자": ["박민재", "박민재", "오지훈"],
                "조치유형": ["납기 독촉", "대체 조달", "수요 재검토"],
                "조치상태": ["Open", "In Progress", "Resolved"],
                "SLA준수여부": ["N", "Y", "Y"],
                "진척률": [20, 80, 100],
                "Escalation여부": ["Y", "N", "N"],
                "회의필요여부": ["Y", "N", "N"],
            }
        )
        issues = pd.DataFrame(
            {
                "이슈ID": ["I-1", "I-2", "I-3"],
                "이슈유형": ["공급지연", "자재부족", "수요급변"],
                "리스크레벨": ["Critical", "Warning", "Normal"],
                "영향금액": [1000, 2000, 3000],
            }
        )

        enriched = enrich_action_tracking(actions, issues)
        summary = summarize_action_tracking(enriched)
        filtered = filter_action_tracking(enriched, owner="박민재", sla_status="SLA 미준수")
        queue = action_owner_queue(enriched)

        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["open"], 2)
        self.assertEqual(summary["sla_miss"], 1)
        self.assertEqual(summary["escalation"], 1)
        self.assertEqual(summary["meeting"], 1)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(queue.iloc[0]["담당자"], "박민재")


    def test_action_updates_are_saved_applied_and_summarized(self):
        original_state_path = action_service.STATE_PATH
        original_history_path = action_service.HISTORY_PATH
        with tempfile.TemporaryDirectory() as temp_dir:
            action_service.STATE_PATH = Path(temp_dir) / "action_state.json"
            action_service.HISTORY_PATH = Path(temp_dir) / "action_history.json"
            try:
                actions = pd.DataFrame(
                    {
                        "조치ID": ["A-1"],
                        "이슈ID": ["I-1"],
                        "담당부서": ["구매"],
                        "담당자": ["박민재"],
                        "조치유형": ["납기 독촉"],
                        "조치상태": ["Open"],
                        "SLA준수여부": ["N"],
                        "진척률": [20],
                        "다음조치": ["공급사 회신 확인"],
                        "완료일": [""],
                    }
                )
                updates = [
                    {
                        "조치ID": "A-1",
                        "조치상태": "완료",
                        "진척률": 100,
                        "다음조치": "입고 확인 완료",
                    }
                ]

                history_entries = update_action_tracking_records(
                    updates,
                    actor="김운영",
                    memo="완료 확인",
                    action_lookup={"A-1": actions.iloc[0].to_dict()},
                )
                applied = apply_action_tracking_updates(actions)
                history = get_action_tracking_history()
                summary = summarize_action_tracking_history(history)

                self.assertEqual(len(history_entries), 1)
                self.assertEqual(applied.iloc[0]["조치상태"], "완료")
                self.assertEqual(applied.iloc[0]["진척률"], 100)
                self.assertEqual(applied.iloc[0]["다음조치"], "입고 확인 완료")
                self.assertEqual(summary["changes"], 1)
                self.assertEqual(summary["completed"], 1)
                self.assertEqual(history[0]["actor"], "김운영")
            finally:
                action_service.STATE_PATH = original_state_path
                action_service.HISTORY_PATH = original_history_path

    def test_empty_action_summary_returns_zeroes(self):
        summary = summarize_action_tracking(pd.DataFrame())

        self.assertEqual(summary["total"], 0)
        self.assertEqual(summary["avg_progress"], 0.0)


if __name__ == "__main__":
    unittest.main()
