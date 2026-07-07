import unittest

import pandas as pd

from src.services.purchase_service import build_purchase_risk_rows, summarize_purchase_control


class PurchaseServiceTest(unittest.TestCase):
    def test_purchase_summary_from_v2_like_data(self):
        purchase_po = pd.DataFrame(
            {
                "PO상태": ["Confirmed", "Draft", "Received"],
                "미확정여부": ["N", "Y", "N"],
                "미납기일수": [0, 2, 0],
                "구매리스크레벨": ["Normal", "Warning", "Critical"],
                "납기준수여부": ["Y", "N", "Y"],
                "구매계획수량": [100, 200, 300],
                "발주수량": [110, 180, 300],
                "입고실적수량": [100, 0, 290],
                "구매계획금액": [1000, 2000, 3000],
                "발주금액": [1100, 1800, 3300],
                "공급사명": ["A", "B", "A"],
                "담당자": ["박민재", "박민재", "이서연"],
            }
        )
        alerts = pd.DataFrame({"조치상태": ["Open", "Closed", "In Progress"]})

        summary = summarize_purchase_control(purchase_po, pd.DataFrame(), alerts)

        self.assertEqual(summary["total_po"], 3)
        self.assertEqual(summary["unconfirmed_po"], 1)
        self.assertEqual(summary["overdue_po"], 1)
        self.assertEqual(summary["risk_count"], 2)
        self.assertEqual(summary["critical_risk"], 1)
        self.assertAlmostEqual(summary["plan_vs_order_rate"], 590 / 600 * 100)
        self.assertEqual(summary["open_alerts"], 2)

    def test_purchase_risk_rows_prefers_alerts(self):
        alerts = pd.DataFrame(
            {
                "리스크레벨": ["Warning", "Critical"],
                "기준일": pd.to_datetime(["2026-01-05", "2026-01-12"]),
                "주차": ["2026-W01", "2026-W02"],
                "공급사명": ["A", "B"],
                "자재명": ["Part A", "Part B"],
                "감지조건": ["단가 급등", "미납기"],
                "영향수량": [10, 20],
                "영향금액": [100, 200],
                "담당자": ["박민재", "이서연"],
                "조치상태": ["Open", "In Progress"],
                "권장조치": ["확인", "대체"],
            }
        )

        rows = build_purchase_risk_rows(alerts, pd.DataFrame())

        self.assertEqual(rows[0]["level"], "Critical")
        self.assertEqual(rows[0]["supplier"], "B")


if __name__ == "__main__":
    unittest.main()
