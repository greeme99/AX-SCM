import unittest
from io import BytesIO

import pandas as pd

from src.data.source import TEMPLATE_COLUMNS, build_integrated_template_csv, normalize_integrated_data, validate_integrated_schema


REQUIRED_ROW = {
    "기준주": "2026-01-05",
    "고객코드": "C001",
    "고객사": "Alpha",
    "제품코드": "P001",
    "제품명": "Widget",
    "고객예측수량": "100",
    "영업예측수량": "95",
    "실제주문수량": "90",
    "MPS계획수량": "92",
    "MPS실적수량": "91",
    "출고수량": "89",
    "기말재고수량": "300",
    "안전재고수량": "250",
    "출고달성율": "0.98",
    "예외레벨": "정상",
    "예외메시지": "",
}


class SourceSchemaTest(unittest.TestCase):
    def test_valid_schema_normalizes_to_app_columns(self):
        raw = pd.DataFrame([REQUIRED_ROW])
        report = validate_integrated_schema(raw, "unit.csv")
        normalized = normalize_integrated_data(raw)

        self.assertTrue(report.is_valid)
        self.assertEqual(report.status_text, "정상")
        self.assertEqual(len(normalized), 1)
        self.assertEqual(normalized.loc[0, "customer"], "C001")
        self.assertEqual(normalized.loc[0, "product_name"], "Widget")
        self.assertEqual(normalized.loc[0, "mps_plan"], 92)
        self.assertEqual(normalized.loc[0, "on_time"], 0.98)

    def test_missing_required_columns_marks_report_invalid(self):
        raw = pd.DataFrame([{key: value for key, value in REQUIRED_ROW.items() if key != "제품코드"}])
        report = validate_integrated_schema(raw, "missing.csv")

        self.assertFalse(report.is_valid)
        self.assertIn("제품코드", report.missing_required)

    def test_invalid_numeric_column_is_reported(self):
        row = REQUIRED_ROW.copy()
        row["실제주문수량"] = "not-a-number"
        report = validate_integrated_schema(pd.DataFrame([row]), "invalid.csv")

        self.assertFalse(report.is_valid)
        self.assertIn("실제주문수량", report.invalid_numeric)

    def test_integrated_template_contains_expected_columns(self):
        template_bytes = build_integrated_template_csv()
        template = pd.read_csv(BytesIO(template_bytes), encoding="utf-8-sig")

        self.assertTrue(template_bytes.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(list(template.columns), TEMPLATE_COLUMNS)
        self.assertEqual(template.loc[0, "고객코드"], "C001")


if __name__ == "__main__":
    unittest.main()
