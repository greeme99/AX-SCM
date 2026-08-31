import streamlit as st

from src.components.charts import issue_owner_queue_chart, issue_type_level_chart, issue_week_trend_chart
from src.components.alerts import render_alert_list, render_alert_summary, render_alert_table
from src.components.layout import render_page_shell
from src.components.schema_report import render_schema_report
from src.components.supply_exceptions import (
    render_supply_exception_history_panel,
    render_supply_exception_list,
    render_supply_owner_queue,
    render_supply_exception_sla_summary,
    render_supply_exception_status_editor,
    render_supply_exception_summary,
    render_supply_exception_table,
)
from src.data.context import prepare_dashboard_context
from src.data.v2_source import load_v2_scm_data
from src.services.alert_service import filter_alerts, get_alerts
from src.services.settings_service import get_settings, get_supply_exception_sla_policy
from src.services.issue_risk_service import (
    enrich_issue_risk_board,
    filter_issue_risk_board,
    issue_detail_view,
    issue_filter_options,
    issue_owner_queue,
    summarize_issue_risk_board,
)
from src.services.supply_exception_service import (
    analyze_supply_exceptions,
    filter_supply_exceptions,
    filter_supply_exceptions_by_owner,
    get_supply_exception_owners,
)
from src.services.supply_exception_sla_service import (
    SLA_STATUS_OPTIONS,
    apply_supply_exception_sla,
    filter_supply_exception_sla,
)
from src.services.supply_exception_state_service import (
    apply_supply_exception_statuses,
    filter_supply_exception_status,
    get_supply_exception_history,
)
from src.services.supply_impact_service import build_supply_impact


st.set_page_config(page_title="예외 관리", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(include_severity=True, active_menu="예외 관리")
all_alerts = get_alerts(df)
v2_data = load_v2_scm_data()
v2_issues = enrich_issue_risk_board(v2_data.issues)

render_page_shell("SCM 이슈/리스크 보드", "수요·공급·재고·구매 이슈를 사건 단위로 추적하고 SLA와 담당자 조치를 관리합니다.", active="예외 관리")
render_schema_report(schema_report, len(df), filters)

if not v2_issues.empty:
    st.success(f"v2 통합 이슈/리스크 보드 연결: 원본 {len(v2_data.issues):,}행 | 분석 대상 {len(v2_issues):,}행")

    f1, f2, f3 = st.columns(3)
    issue_type = f1.selectbox("이슈유형", issue_filter_options(v2_issues, "이슈유형"))
    risk_level = f2.selectbox("리스크레벨", issue_filter_options(v2_issues, "리스크레벨"))
    action_status = f3.selectbox("조치상태", issue_filter_options(v2_issues, "조치상태"))
    f4, f5, f6 = st.columns(3)
    owner_dept = f4.selectbox("담당부서", issue_filter_options(v2_issues, "담당부서"))
    owner = f5.selectbox("담당자", issue_filter_options(v2_issues, "담당자"))
    sla_status = f6.selectbox("SLA 상태", issue_filter_options(v2_issues, "SLA상태"))

    board = filter_issue_risk_board(
        v2_issues,
        issue_type=issue_type,
        risk_level=risk_level,
        action_status=action_status,
        owner_dept=owner_dept,
        owner=owner,
        sla_status=sla_status,
    )
    summary = summarize_issue_risk_board(board)

    st.subheader("이슈/리스크 핵심 KPI")
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("전체 이슈", f"{summary['total']:,}건")
    c2.metric("Critical", f"{summary['critical']:,}건")
    c3.metric("SLA 초과", f"{summary['sla_breached']:,}건")
    c4.metric("평균 Aging", f"{summary['avg_aging']:.1f}일")
    c5.metric("고객 클레임 연계", f"{summary['claim_linked']:,}건")
    c6.metric("MES/QMS 연계", f"{summary['system_linked']:,}건")

    r1, r2 = st.columns(2)
    r1.metric("오픈 이슈", f"{summary['open']:,}건")
    r2.metric("영향금액", f"{summary['impact_amount']:,.0f}")

    left, right = st.columns([1, 1])
    with left:
        st.subheader("이슈유형별 리스크 분포")
        st.plotly_chart(issue_type_level_chart(board), width="stretch")
    with right:
        st.subheader("주차별 발생 및 SLA 추이")
        st.plotly_chart(issue_week_trend_chart(board), width="stretch")

    owner_queue = issue_owner_queue(board)
    queue_left, queue_right = st.columns([1, 1])
    with queue_left:
        st.subheader("담당자별 오픈 이슈 큐")
        if owner_queue.empty:
            st.info("현재 조건의 오픈 이슈가 없습니다.")
        else:
            st.plotly_chart(issue_owner_queue_chart(owner_queue), width="stretch")
    with queue_right:
        st.subheader("담당자 큐 상세")
        st.dataframe(owner_queue, width="stretch", hide_index=True)

    st.subheader("통합 이슈 상세")
    st.dataframe(issue_detail_view(board), width="stretch", hide_index=True)

    with st.expander("기존 MVP 예외 알림 보기"):
        alerts = filter_alerts(all_alerts, severity=filters["severity"], category="전체", status="전체")
        render_alert_summary(alerts)
        render_alert_table(alerts)
    st.stop()

st.subheader("예외 처리 큐")
c1, c2 = st.columns(2)
category = c1.selectbox("예외 분류", ["전체", "수요", "공급", "재고", "납기", "운영"])
status = c2.selectbox("조치 상태", ["전체", "미확인", "확인", "조치중", "완료"])

alerts = filter_alerts(all_alerts, severity=filters["severity"], category=category, status=status)
render_alert_summary(alerts)
render_alert_list(alerts)

st.subheader("예외 상세 테이블")
render_alert_table(alerts)

st.subheader("공급계획 예외")
st.caption("기본 시나리오: 수요 +10%, 수요 조정 반영률 60%, 계획 반영률 70% 기준입니다.")
if schema_report.is_valid:
    sla_status = st.selectbox("공급계획 SLA 상태", SLA_STATUS_OPTIONS)
    supply_impact = build_supply_impact(df, demand_change_pct=10, demand_adjust_rate_pct=60, plan_reflect_rate_pct=70)
    supply_exceptions = apply_supply_exception_statuses(analyze_supply_exceptions(supply_impact.impact_df))
    supply_exceptions = apply_supply_exception_sla(
        supply_exceptions,
        history=get_supply_exception_history(),
        sla_policy=get_supply_exception_sla_policy(get_settings()),
    )
    supply_exceptions = filter_supply_exceptions(supply_exceptions, severity=filters["severity"])
    supply_exceptions = filter_supply_exception_status(supply_exceptions, status=status)
    supply_exceptions = filter_supply_exception_sla(supply_exceptions, sla_status=sla_status)
    render_supply_exception_summary(supply_exceptions)
    render_supply_exception_sla_summary(supply_exceptions)
    render_supply_exception_list(supply_exceptions[:5])
    st.markdown("#### 담당자별 공급계획 예외 큐")
    owner_options = ["전체", *get_supply_exception_owners(supply_exceptions)]
    selected_owner = st.selectbox("담당자", owner_options)
    owner_queue = filter_supply_exceptions_by_owner(supply_exceptions, selected_owner)
    render_supply_owner_queue(owner_queue)
    st.markdown("#### 공급계획 예외 상태 변경")
    render_supply_exception_status_editor(supply_exceptions, key="supply_exception_status_editor")
    st.markdown("#### 공급계획 예외 조치 이력")
    render_supply_exception_history_panel()
    st.markdown("#### 공급계획 예외 상세")
    render_supply_exception_table(supply_exceptions)
else:
    st.info("데이터 스키마가 정상일 때 공급계획 예외 분석을 표시합니다.")
