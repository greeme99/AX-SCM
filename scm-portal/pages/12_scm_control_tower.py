from dataclasses import replace

import streamlit as st

from src.components.charts import forecast_chart, inventory_vs_safety_chart, kpi_trend_chart, mps_variance_chart
from src.components.layout import render_page_shell
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context
from src.data.v2_source import load_v2_scm_data
from src.services.alert_service import get_alerts
from src.services.action_tracking_service import apply_action_tracking_updates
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
from src.services.supply_exception_state_service import apply_supply_exception_statuses, get_supply_exception_history
from src.services.supply_impact_service import build_supply_impact


st.set_page_config(page_title="SCM 관제 종합", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="SCM 관제")
v2_data = load_v2_scm_data()
if not v2_data.actions.empty:
    v2_data = replace(v2_data, actions=apply_action_tracking_updates(v2_data.actions))
alerts = get_alerts(df)
kpis = get_kpi_summary(df)
settings = get_settings()
sla_policy = get_supply_exception_sla_policy(settings)
control = summarize_control_tower(df, alerts, v2_data=v2_data)
base_risk_rows = build_control_risk_rows(df, alerts, v2_data=v2_data)
supply_exception_rows = []
if schema_report.is_valid:
    supply_impact = build_supply_impact(df, demand_change_pct=10, demand_adjust_rate_pct=60, plan_reflect_rate_pct=70)
    supply_exceptions = apply_supply_exception_statuses(analyze_supply_exceptions(supply_impact.impact_df))
    supply_exceptions = apply_supply_exception_sla(
        supply_exceptions,
        history=get_supply_exception_history(),
        sla_policy=sla_policy,
    )
    supply_exception_rows = build_supply_exception_risk_rows(supply_exceptions)
risk_rows = merge_control_risk_rows(base_risk_rows, supply_exception_rows)
action_rows = build_control_action_rows(risk_rows, v2_data=v2_data)
eis_brief = build_eis_brief(control, kpis, risk_rows, action_rows)
decision_rows = build_eis_decision_rows(risk_rows, action_rows)

render_page_shell(
    "SCM 관제 종합",
    "수요·공급·재고·구매 리스크와 조치 현황을 하나의 흐름으로 확인합니다.",
    active="SCM 관제",
)
render_schema_report(schema_report, len(df), filters)
if v2_data.is_available:
    st.success(
        "v2 보완 데이터 연결: "
        f"관제 {len(v2_data.weekly):,}행 | 재고 KPI {len(v2_data.inventory):,}행 | "
        f"구매 PO {len(v2_data.purchase_po):,}행 | 이슈 {len(v2_data.issues):,}행 | 조치 {len(v2_data.actions):,}행"
    )

st.subheader("오늘의 관제 브리핑")
b1, b2, b3, b4, b5, b6 = st.columns(6)
b1.metric("종합 상태", eis_brief["health_label"], f"{eis_brief['health_score']:.1f}/100")
b2.metric("즉시 판단", f"{eis_brief['decision_count']:,}건")
b3.metric("Critical 리스크", f"{eis_brief['critical_risks']:,}건")
b4.metric("Blocked 조치", f"{eis_brief['blocked_actions']:,}건")
b5.metric("오픈 조치", f"{eis_brief['open_actions']:,}건")
b6.metric("구매 리스크", f"{eis_brief['purchase_risk_count']:,}건")

brief_left, brief_right = st.columns([0.9, 1.4])
with brief_left:
    st.subheader("우선 확인 대상")
    st.dataframe(
        [
            {"항목": "최우선 신호", "내용": eis_brief["top_focus"]},
            {"항목": "대상", "내용": eis_brief["top_target"]},
            {"항목": "담당", "내용": eis_brief["top_owner"]},
            {"항목": "예측 정확도", "내용": eis_brief["forecast_accuracy"]},
            {"항목": "MPS 준수율", "내용": eis_brief["mps_adherence"]},
            {"항목": "SLA 정책", "내용": f"Critical {sla_policy['Critical']:.0f}h / Warning {sla_policy['Warning']:.0f}h / 임박 {sla_policy['near_due_ratio'] * 100:.0f}%"},
        ],
        width="stretch",
        hide_index=True,
    )
with brief_right:
    st.subheader("의사결정 큐")
    st.dataframe(
        [
            {
                "긴급도": row["urgency"],
                "영역": row["area"],
                "담당": row["owner"],
                "대상": row["target"],
                "신호": row["signal"],
                "판단/조치": row["decision"],
                "상태": row["status"],
            }
            for row in decision_rows
        ],
        width="stretch",
        hide_index=True,
    )

st.subheader("핵심 관제 KPI")
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("예측 정확도", kpis["forecast_accuracy"], kpis["forecast_delta"])
c2.metric("MPS 준수율", kpis["mps_adherence"], kpis["mps_adherence_delta"])
c3.metric("재고 가용", f"{control['inventory']['available_inventory']:,.0f}", "안전재고 초과분")
c4.metric("안전재고 충족", f"{control['inventory']['safety_fulfillment_rate']:.1f}%")
c5.metric("구매 리스크", f"{control['purchase']['purchase_risk_count']:,}건")
c6.metric("오픈 이슈", f"{control['issues']['open_issues']:,}건", f"담당 {control['issues']['top_owner']}")

st.subheader("재고/구매 관제 요약")
i1, i2, i3, i4, p1, p2 = st.columns(6)
i1.metric("총재고수량", f"{control['inventory']['total_inventory']:,.0f}")
i2.metric("재고일수", f"{control['inventory']['dos']:.1f}일")
i3.metric("재고회전", f"{control['inventory']['turnover']:.1f}회")
i4.metric("부족위험", f"{control['inventory']['shortage_risk']:,.0f}")
p1.metric("자재부족 추정", f"{control['purchase']['material_shortage_qty']:,.0f}")
p2.metric("긴급구매 후보", f"{control['purchase']['urgent_purchase_qty']:,.0f}")

if v2_data.is_available:
    v1, v2, v3, v4 = st.columns(4)
    v1.metric("총재고금액", f"{control['inventory'].get('total_inventory_value', 0):,.0f}")
    v2.metric("SLOB 건수", f"{control['inventory'].get('slob_count', 0):,}건")
    v3.metric("미확정 PO", f"{control['purchase'].get('unconfirmed_po', 0):,}건")
    v4.metric("미납기 PO", f"{control['purchase'].get('overdue_po', 0):,}건")

left, right = st.columns([1.45, 1])
with left:
    st.subheader("수요/공급/재고 추세")
    tab1, tab2, tab3 = st.tabs(["수요", "MPS 변동", "재고"])
    with tab1:
        st.plotly_chart(forecast_chart(df), width="stretch")
    with tab2:
        st.plotly_chart(mps_variance_chart(df), width="stretch")
    with tab3:
        st.plotly_chart(inventory_vs_safety_chart(df), width="stretch")
with right:
    st.subheader("공급/구매/재고 위험 알림")
    st.dataframe(
        [
            {
                "우선순위": row["priority"],
                "레벨": row["level"],
                "영역": row["type"],
                "담당": row["owner"],
                "대상": row["target"],
                "이슈": row["issue"],
                "SLA": row.get("sla_status", "-"),
            }
            for row in risk_rows
        ],
        width="stretch",
        hide_index=True,
    )

bottom_left, bottom_right = st.columns([1.2, 1])
with bottom_left:
    st.subheader("상세 리스트")
    st.dataframe(
        [
            {
                "영역": row["type"],
                "상태": row["status"],
                "대상": row["target"],
                "이슈": row["issue"],
                "SLA": row.get("sla_status", "-"),
                "권장 조치": row["action"],
                "SLA": row.get("sla_status", "-"),
            }
            for row in risk_rows
        ],
        width="stretch",
        hide_index=True,
    )
with bottom_right:
    st.subheader("조치 현황과 담당자")
    st.dataframe(
        [
            {
                "담당": row["owner"],
                "우선순위": row["priority"],
                "출처": row["source"],
                "대상": row["target"],
                "조치": row["task"],
                "상태": row["status"],
            }
            for row in action_rows
        ],
        width="stretch",
        hide_index=True,
    )

with st.expander("SCM 관제 확장 메모"):
    st.markdown(
        """
        - 구매/조달 전용 데이터가 추가되면 발주 진행, 미확정 PO, 공급사 납기, PPV를 별도 메뉴로 확장합니다.
        - 재고금액, SLOB, 로케이션 편차는 금액/입고일/창고 컬럼이 추가되는 2차 스키마에서 활성화합니다.
        - 관제 브리핑은 조치 추적 화면에서 저장한 운영 상태 오버레이를 반영합니다.
        - 전략과제는 JSON 상태 기반 관리 화면으로 먼저 구현하고, 이후 DB/API 단계에서 영속 저장소로 전환합니다.
        """
    )

st.subheader("SCM 실행 KPI 추이")
st.plotly_chart(kpi_trend_chart(df), width="stretch")
