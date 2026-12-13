import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

PORTAL_ROOT = Path(__file__).resolve().parents[1]


PAGE_PATHS = [
    "app.py",
    "pages/12_scm_control_tower.py",
    "pages/02_demand_forecast.py",
    "pages/03_mps_monitoring.py",
    "pages/04_mps_change_history.py",
    "pages/05_on_time_production_shipment.py",
    "pages/06_kpi_tracking.py",
    "pages/07_exceptions.py",
    "pages/08_inventory_turnover.py",
    "pages/09_delivery_adherence.py",
    "pages/10_shipment_delay_status.py",
    "pages/11_admin_settings.py",
    "pages/13_purchase_control.py",
    "pages/14_strategy_portfolio.py",
    "pages/15_action_tracking.py",
    "pages/16_operational_audit_log.py",
]


class PagesSmokeTest(unittest.TestCase):
    def test_main_pages_render_without_exceptions(self):
        for path in PAGE_PATHS:
            with self.subTest(path=path):
                app = AppTest.from_file(str(PORTAL_ROOT / path))
                app.run(timeout=30)
                self.assertFalse(app.exception, list(app.exception))

    def test_shared_top_brand_bar_is_not_rendered(self):
        app = AppTest.from_file(str(PORTAL_ROOT / "pages/02_demand_forecast.py"))
        app.run(timeout=30)
        self.assertFalse(app.exception, list(app.exception))
        body = str(app)
        self.assertNotIn("Intermediate SCM Operations", body)
        self.assertNotIn("Search product, customer, KPI, exception", body)
        self.assertNotIn("app-topbar", body)


    def test_sidebar_brand_uses_ax_scm_portal_name(self):
        filters_source = Path("src/components/filters.py").read_text(encoding="utf-8")
        layout_source = Path("src/components/layout.py").read_text(encoding="utf-8")
        self.assertIn("AX-SCM Portal", filters_source)
        self.assertIn('<div class="side-logo">AX</div>', filters_source)
        self.assertIn("margin-top: -3.15rem", layout_source)
        self.assertIn("min-height: 2.15rem", layout_source)
        self.assertNotIn("Control Tower MVP", filters_source)
        self.assertNotIn("side-subtitle", filters_source)



if __name__ == "__main__":
    unittest.main()
