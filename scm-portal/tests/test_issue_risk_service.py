import unittest

import pandas as pd

from src.services.issue_risk_service import (
    enrich_issue_risk_board,
    filter_issue_risk_board,
    issue_owner_queue,
    summarize_issue_risk_board,
)


class IssueRiskServiceTest(unittest.TestCase):
    def test_enriches_and_summarizes_v2_issue_board(self):
        issues = pd.DataFrame(
            {
                "이슈ID": ["I-1", "I-2", "I-3"],
                "기준주": ["2026-W01", "2026-W01", "2026-W02"],
                "이슈유형": ["공급지연", "재고과잉", "수요급변"],
                "리스크레벨": ["Critical", "Warning", "Normal"],
                "조치상태": ["Open", "In Progress", "Resolved"],
                "SLA기한": ["24h", "72h", "24h"],
                "Aging일수": [2, 1, 5],
                "영향수량": [10, 20, 30],
                "영향금액": [1000, 2000, 3000],
                "담당부서": ["구매", "SCM", "영업"],
                "담당자": ["박민재", "김민준", "오지훈"],
                "고객클레임연계": ["Y", "N", "N"],
                "QMS연계여부": ["N", "Y", "N"],
                "MES연계여부": ["N", "N", "Y"],
            }
        )

        enriched = enrich_issue_risk_board(issues)
        summary = summarize_issue_risk_board(enriched)
        filtered = filter_issue_risk_board(enriched, issue_type="공급지연", risk_level="Critical")
        owner_queue = issue_owner_queue(enriched)

        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["critical"], 1)
        self.assertEqual(summary["sla_breached"], 1)
        self.assertEqual(summary["claim_linked"], 1)
        self.assertEqual(summary["system_linked"], 2)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(owner_queue.iloc[0]["담당자"], "박민재")

    def test_empty_issue_board_summary_returns_zeroes(self):
        summary = summarize_issue_risk_board(pd.DataFrame())

        self.assertEqual(summary["total"], 0)
        self.assertEqual(summary["impact_amount"], 0.0)


if __name__ == "__main__":
    unittest.main()
