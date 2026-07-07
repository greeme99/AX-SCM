import unittest
from io import BytesIO

import pandas as pd

from src.data.demand_source import build_demand_template_csv


class DemandSourceTest(unittest.TestCase):
    def test_demand_templates_have_expected_quantity_columns(self):
        expectations = {
            "고객예측": "고객예측수량",
            "영업예측": "영업예측수량",
            "실제주문": "주문수량",
        }

        for name, quantity_column in expectations.items():
            with self.subTest(name=name):
                template_bytes = build_demand_template_csv(name)
                template = pd.read_csv(BytesIO(template_bytes), encoding="utf-8-sig")
                self.assertTrue(template_bytes.startswith(b"\xef\xbb\xbf"))
                self.assertIn(quantity_column, template.columns)
                self.assertEqual(template.loc[0, "고객코드"], "C001")


if __name__ == "__main__":
    unittest.main()
