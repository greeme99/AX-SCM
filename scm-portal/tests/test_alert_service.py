import unittest

from src.services.alert_service import filter_alerts, summarize_alerts


ALERTS = [
    {
        "level": "Critical",
        "category": "수요",
        "status": "미확인",
        "priority_score": 120,
        "product": "전체",
        "message": "A",
        "action": "확인",
        "owner": "수요계획",
        "recommended_page": "수요예측 분석",
    },
    {
        "level": "Warning",
        "category": "납기",
        "status": "조치중",
        "priority_score": 72,
        "product": "전체",
        "message": "B",
        "action": "확인",
        "owner": "SCM 운영",
        "recommended_page": "납기 준수율",
    },
    {
        "level": "Info",
        "category": "운영",
        "status": "완료",
        "priority_score": 11,
        "product": "전체",
        "message": "C",
        "action": "모니터링",
        "owner": "SCM 운영",
        "recommended_page": "운영 개요",
    },
]


class AlertServiceTest(unittest.TestCase):
    def test_filter_alerts_by_severity_category_and_status(self):
        filtered = filter_alerts(ALERTS, severity="Warning", category="납기", status="조치중")

        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["message"], "B")

    def test_summarize_alerts_counts_open_items(self):
        summary = summarize_alerts(ALERTS)

        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["critical"], 1)
        self.assertEqual(summary["warning"], 1)
        self.assertEqual(summary["open"], 2)


if __name__ == "__main__":
    unittest.main()
