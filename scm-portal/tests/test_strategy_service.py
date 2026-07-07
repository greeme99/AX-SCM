import unittest
from types import SimpleNamespace

import pandas as pd

from src.services.strategy_service import build_strategy_portfolio, summarize_strategy_portfolio


class StrategyServiceTest(unittest.TestCase):
    def test_builds_strategy_portfolio_from_issue_and_action_data(self):
        issues = pd.DataFrame(
            {
                "이슈ID": ["I-1", "I-2", "I-3"],
                "이슈유형": ["수요급변", "공급지연", "재고과잉"],
                "리스크레벨": ["Critical", "Warning", "Normal"],
                "조치상태": ["Open", "In Progress", "Resolved"],
                "영향금액": [1000, 2000, 3000],
                "QMS연계여부": ["N", "N", "Y"],
                "MES연계여부": ["N", "Y", "N"],
            }
        )
        actions = pd.DataFrame(
            {
                "이슈ID": ["I-1", "I-2", "I-3"],
                "조치상태": ["Open", "In Progress", "Resolved"],
                "진척률": [10, 50, 100],
                "Escalation여부": ["Y", "N", "N"],
            }
        )
        inventory = pd.DataFrame({"부족위험수량": [0, 5], "과잉재고수량": [0, 0], "SLOB구분": ["정상", "Slow"]})
        purchase_po = pd.DataFrame({"미납기일수": [0, 3], "구매리스크레벨": ["Normal", "Critical"]})
        data = SimpleNamespace(issues=issues, actions=actions, inventory=inventory, purchase_po=purchase_po)

        portfolio = build_strategy_portfolio(data)
        summary = summarize_strategy_portfolio(portfolio)

        self.assertEqual(len(portfolio), 6)
        self.assertGreater(summary["open_actions"], 0)
        self.assertGreater(summary["impact_amount"], 0)
        self.assertIn("전략과제", portfolio.columns)

    def test_empty_portfolio_summary_returns_zeroes(self):
        summary = summarize_strategy_portfolio(pd.DataFrame())

        self.assertEqual(summary["total"], 0)
        self.assertEqual(summary["avg_progress"], 0.0)


if __name__ == "__main__":
    unittest.main()
