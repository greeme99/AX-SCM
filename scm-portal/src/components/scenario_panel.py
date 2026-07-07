import plotly.graph_objects as go
import streamlit as st

from src.services.scenario_service import DemandScenarioResult, build_demand_scenario
from src.utils.constants import COLORS


def render_demand_scenario_panel(df) -> DemandScenarioResult:
    st.subheader("시나리오 분석")
    with st.container(border=True):
        st.markdown(
            "수요 증감률을 조정하면 영업예측과 MPS 계획을 재계산하고, 현재 생산·출고·재고 역량 기준의 영향을 비교합니다."
        )
        control, summary = st.columns([1, 2])
        with control:
            demand_change_pct = st.slider(
                "수요 증감률",
                min_value=-30,
                max_value=50,
                value=10,
                step=5,
                format="%d%%",
                help="선택된 제품/고객사/기간 필터에 적용되는 임시 분석 값입니다.",
            )
            gap_close_rate_pct = st.slider(
                "차이 보정률",
                min_value=0,
                max_value=100,
                value=60,
                step=10,
                format="%d%%",
                help="기준 예측과 시나리오 수요의 차이를 조정 예측에 얼마나 반영할지 결정합니다.",
            )
        result = build_demand_scenario(df, demand_change_pct, gap_close_rate_pct)
        with summary:
            st.plotly_chart(_scenario_comparison_chart(result), width="stretch")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("조정 추가 수요", f"{result.adjusted_additional_demand:,.0f}", f"시나리오 {result.additional_demand:,.0f}")
        c2.metric("줄어든 차이", f"{result.reduced_gap:,.0f}", f"남은 차이 {result.remaining_gap:,.0f}")
        c3.metric("조정 출고 부족", f"{result.adjusted_shortage_qty:,.0f}", f"시나리오 {result.shortage_qty:,.0f}")
        c4.metric("조정 예외", f"{result.adjusted_exception_count:,}건", f"시나리오 {result.exception_count:,}건")

        st.caption("시나리오 결과는 저장되지 않으며 현재 화면 분석에만 사용됩니다.")
    return result


def _scenario_comparison_chart(result: DemandScenarioResult) -> go.Figure:
    labels = ["예측 정확도", "주문 편차율", "MPS 준수율"]
    baseline = [
        result.baseline_kpis["forecast_accuracy_value"],
        result.baseline_kpis["order_gap_rate_value"],
        result.baseline_kpis["mps_adherence_value"],
    ]
    scenario = [
        result.scenario_kpis["forecast_accuracy_value"],
        result.scenario_kpis["order_gap_rate_value"],
        result.scenario_kpis["mps_adherence_value"],
    ]
    adjusted = [
        result.adjusted_kpis["forecast_accuracy_value"],
        result.adjusted_kpis["order_gap_rate_value"],
        result.adjusted_kpis["mps_adherence_value"],
    ]

    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=baseline, name="기준", marker_color="#94a3b8"))
    fig.add_trace(go.Bar(x=labels, y=adjusted, name="조정", marker_color=COLORS["success"]))
    fig.add_trace(go.Bar(x=labels, y=scenario, name="시나리오", marker_color=COLORS["info"]))
    fig.update_layout(
        height=260,
        barmode="group",
        margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation="h", y=1.12, x=0),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        yaxis=dict(range=[0, 110], ticksuffix="%", gridcolor="#e2e8f0"),
        xaxis=dict(showgrid=False),
        hovermode="x unified",
    )
    return fig


def _delta_text(value: float) -> str:
    if abs(value) < 0.5:
        return "변동 없음"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:,.0f} vs 기준"
