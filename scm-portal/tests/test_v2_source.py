import unittest

from src.data.v2_source import load_v2_scm_data


class V2SourceTest(unittest.TestCase):
    def test_loads_v2_scm_sample_workbook(self):
        data = load_v2_scm_data()

        self.assertTrue(data.is_available)
        self.assertGreater(len(data.inventory), 0)
        self.assertGreater(len(data.purchase_po), 0)
        self.assertGreater(len(data.issues), 0)
        self.assertIn("가용재고", data.inventory.columns)
        self.assertIn("PO번호", data.purchase_po.columns)
        self.assertIn("이슈ID", data.issues.columns)


if __name__ == "__main__":
    unittest.main()
