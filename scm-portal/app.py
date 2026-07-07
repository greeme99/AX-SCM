import streamlit as st

from src.components.alerts import render_alert_list
from src.components.charts import forecast_chart, kpi_trend_chart, mps_chart
from src.components.kpi_card import render_kpi_cards
from src.components.layout import render_page_shell
from src.components.menu_groups import render_scm_menu_groups
from src.components.ops_summary import render_exception_priority_table, render_maturity_banner, render_operations_snapshot
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context
from src.services.alert_service import get_alerts
from src.services.kpi_service import get_kpi_summary
from src.utils.constants import APP_TITLE


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="SCM",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    df, filters, schema_report = prepare_dashboard_context(active_menu="운영 개요")
    kpis = get_kpi_summary(df)
    alerts = get_alerts(df)

    render_page_shell("운영 개요", "전자제품 제조/OEM/ODM 수요·공급계획 실행 대시보드 중급", active="운영 개요")
    render_maturity_banner()
    render_schema_report(schema_report, len(df), filters)
    render_operations_snapshot(kpis, alerts, schema_report, len(df))

    render_kpi_cards(kpis)

    st.subheader("SCM 메뉴 그룹")
    render_scm_menu_groups()

    left, right = st.columns([2, 1])
    with left:
        st.subheader("수요예측 vs 실제 주문")
        st.plotly_chart(forecast_chart(df), width="stretch")
    with right:
        st.subheader("주요 예외")
        render_alert_list(alerts[:3])
        with st.expander("예외 우선순위 상세", expanded=True):
            render_exception_priority_table(alerts)
        st.caption("MES/QMS 연계는 대상 시스템 개발 완료 후 활성화 예정입니다.")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("MPS 계획 vs 실적")
        st.plotly_chart(mps_chart(df), width="stretch")
    with c2:
        st.subheader("KPI 실행 추이")
        st.plotly_chart(kpi_trend_chart(df), width="stretch")

    with st.expander("현재 MVP 필터 상태"):
        st.json(filters)
        st.caption(f"필터 적용 후 데이터 행 수: {len(df):,}")


if __name__ == "__main__":
    main()
