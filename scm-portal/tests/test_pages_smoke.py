import unittest

from streamlit.testing.v1 import AppTest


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
]


class PagesSmokeTest(unittest.TestCase):
    def test_main_pages_render_without_exceptions(self):
        for path in PAGE_PATHS:
            with self.subTest(path=path):
                app = AppTest.from_file(path)
                app.run(timeout=30)
                self.assertFalse(app.exception, list(app.exception))


if __name__ == "__main__":
    unittest.main()
