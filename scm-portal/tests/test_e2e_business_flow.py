import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from streamlit.testing.v1 import AppTest

import src.services.action_tracking_service as action_service
import src.services.supply_exception_state_service as supply_state_service
from src.data.context import prepare_dashboard_context
from src.data.v2_source import load_v2_scm_data
from src.services.action_tracking_service import apply_action_tracking_updates, update_action_tracking_records
from src.services.alert_service import get_alerts
from src.services.audit_log_service import build_audit_log, summarize_audit_log
from src.services.control_tower_service import (
    build_control_action_rows,
    build_control_risk_rows,
    build_eis_brief,
    build_eis_decision_rows,
    build_supply_exception_risk_rows,
    merge_control_risk_rows,
    summarize_control_tower,
)
from src.services.kpi_service import get_kpi_summary
from src.services.settings_service import get_settings, get_supply_exception_sla_policy
from src.services.supply_exception_service import analyze_supply_exceptions
from src.services.supply_exception_sla_service import apply_supply_exception_sla
from src.services.supply_exception_state_service import apply_supply_exception_statuses
from src.services.supply_impact_service import build_supply_impact


class E2EBusinessFlowTest(unittest.TestCase):
    def test_screen_navigation_action_save_and_control_tower_briefing(self):
        original_action_state_path = action_service.STATE_PATH
        original_action_history_path = action_service.HISTORY_PATH
        original_supply_state_path = supply_state_service.STATE_PATH
        original_supply_history_path = supply_state_service.HISTORY_PATH
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            action_service.STATE_PATH = temp_path / "action_tracking_state.json"
            action_service.HISTORY_PATH = temp_path / "action_tracking_history.json"
            supply_state_service.STATE_PATH = temp_path / "supply_exception_status.json"
            supply_state_service.HISTORY_PATH = temp_path / "supply_exception_history.json"
            try:
                # 2. Streamlit 주요 화면 자동 탐색: 조치 추적 -> 관제 홈 -> 감사 로그.
                for page in [
                    "pages/15_action_tracking.py",
                    "pages/12_scm_control_tower.py",
                    "pages/16_operational_audit_log.py",
                ]:
                    with self.subTest(page=page):
                        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / page))
                        app.run(timeout=30)
                        self.assertFalse(app.exception, list(app.exception))

                # 3. 대표 조치 상태 저장: 첫 번째 v2 조치를 Blocked로 변경한다.
                v2_data = load_v2_scm_data()
                self.assertFalse(v2_data.actions.empty)
                action = v2_data.actions.iloc[0].to_dict()
                action_id = str(action["조치ID"])
                history_entries = update_action_tracking_records(
                    [
                        {
                            "조치ID": action_id,
                            "조치상태": "Blocked",
                            "진척률": 45,
                            "다음조치": "E2E 공급사 회신 확인",
                        }
                    ],
                    actor="E2E 테스트",
                    memo="대표 업무 시나리오",
                    action_lookup={action_id: action},
                )
                self.assertEqual(len(history_entries), 1)
                updated_actions = apply_action_tracking_updates(v2_data.actions)
                updated_action = updated_actions[updated_actions["조치ID"].astype(str) == action_id].iloc[0]
                self.assertEqual(updated_action["조치상태"], "Blocked")
                self.assertEqual(int(updated_action["진척률"]), 45)

                # 4. 관제 홈 브리핑 변화 확인: 저장된 Blocked 조치와 SLA 기반 공급계획 리스크가 브리핑에 반영된다.
                v2_data = replace(v2_data, actions=updated_actions)
                df, _filters, schema_report = prepare_dashboard_context(active_menu="SCM 관제")
                self.assertTrue(schema_report.is_valid)
                alerts = get_alerts(df)
                kpis = get_kpi_summary(df)
                settings = get_settings()
                sla_policy = get_supply_exception_sla_policy(settings)
                control = summarize_control_tower(df, alerts, v2_data=v2_data)
                base_risk_rows = build_control_risk_rows(df, alerts, v2_data=v2_data)
                supply_impact = build_supply_impact(df, demand_change_pct=10, demand_adjust_rate_pct=60, plan_reflect_rate_pct=70)
                supply_exceptions = apply_supply_exception_statuses(analyze_supply_exceptions(supply_impact.impact_df))
                supply_exceptions = apply_supply_exception_sla(
                    supply_exceptions,
                    history=supply_state_service.get_supply_exception_history(),
                    sla_policy=sla_policy,
                )
                risk_rows = merge_control_risk_rows(base_risk_rows, build_supply_exception_risk_rows(supply_exceptions))
                action_rows = build_control_action_rows(risk_rows, v2_data=v2_data)
                brief = build_eis_brief(control, kpis, risk_rows, action_rows)
                decisions = build_eis_decision_rows(risk_rows, action_rows)
                audit_log = build_audit_log(action_service.get_action_tracking_history(), supply_state_service.get_supply_exception_history())
                audit_summary = summarize_audit_log(audit_log)

                self.assertGreaterEqual(brief["blocked_actions"], 1)
                self.assertGreaterEqual(brief["open_actions"], 1)
                self.assertTrue(any(row["urgency"] == "즉시 판단" for row in decisions))
                self.assertEqual(audit_summary["action_changes"], 1)
                self.assertIn("E2E 공급사", audit_log.iloc[0]["권장/다음조치"])
            finally:
                action_service.STATE_PATH = original_action_state_path
                action_service.HISTORY_PATH = original_action_history_path
                supply_state_service.STATE_PATH = original_supply_state_path
                supply_state_service.HISTORY_PATH = original_supply_history_path


if __name__ == "__main__":
    unittest.main()
