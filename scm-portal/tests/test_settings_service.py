import tempfile
import unittest
from pathlib import Path

from src.services import settings_service


class SettingsServiceTest(unittest.TestCase):
    def test_settings_save_and_load_round_trip(self):
        original_path = settings_service.SETTINGS_PATH
        with tempfile.TemporaryDirectory() as temp_dir:
            settings_service.SETTINGS_PATH = Path(temp_dir) / "admin_settings.json"
            values = settings_service.DEFAULT_SETTINGS.copy()
            values["forecast_accuracy_warning"] = 87.0

            settings_service._save_settings(values)
            loaded = settings_service._load_settings()

            self.assertEqual(loaded["forecast_accuracy_warning"], 87.0)
            self.assertEqual(loaded["mps_variance_danger"], settings_service.DEFAULT_SETTINGS["mps_variance_danger"])
        settings_service.SETTINGS_PATH = original_path


    def test_supply_exception_sla_policy_uses_admin_settings(self):
        policy = settings_service.get_supply_exception_sla_policy(
            {
                "supply_sla_critical_hours": 12,
                "supply_sla_warning_hours": 48,
                "supply_sla_info_hours": 96,
                "supply_sla_near_due_pct": 75,
            }
        )

        self.assertEqual(policy["Critical"], 12.0)
        self.assertEqual(policy["Warning"], 48.0)
        self.assertEqual(policy["Info"], 96.0)
        self.assertEqual(policy["near_due_ratio"], 0.75)

    def test_invalid_settings_file_falls_back_to_defaults(self):
        original_path = settings_service.SETTINGS_PATH
        with tempfile.TemporaryDirectory() as temp_dir:
            settings_service.SETTINGS_PATH = Path(temp_dir) / "admin_settings.json"
            settings_service.SETTINGS_PATH.write_text("{broken", encoding="utf-8")

            loaded = settings_service._load_settings()

            self.assertEqual(loaded, settings_service.DEFAULT_SETTINGS)
        settings_service.SETTINGS_PATH = original_path


if __name__ == "__main__":
    unittest.main()
