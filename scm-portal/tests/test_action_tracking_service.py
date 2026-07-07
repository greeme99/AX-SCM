import unittest

import pandas as pd

from src.services.action_tracking_service import (
    action_owner_queue,
    enrich_action_tracking,
    filter_action_tracking,
    summarize_action_tracking,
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

    def test_empty_action_summary_returns_zeroes(self):
        summary = summarize_action_tracking(pd.DataFrame())

        self.assertEqual(summary["total"], 0)
        self.assertEqual(summary["avg_progress"], 0.0)


if __name__ == "__main__":
    unittest.main()
