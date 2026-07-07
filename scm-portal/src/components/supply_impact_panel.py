import streamlit as st

from src.services.supply_impact_service import SupplyImpactResult, build_supply_impact


def render_supply_impact_panel(df) -> SupplyImpactResult:
    st.subheader("공급 영향 분석")
    with st.container(border=True):
        st.markdown(
            "수요 시나리오가 MPS 계획에 주는 영향을 계산하고, 계획 반영률에 따른 생산/출고/재고 리스크를 비교합니다."
        )

        c1, c2, c3 = st.columns(3)
        with c1:
            demand_change_pct = st.slider(
                "수요 증감률",
                min_value=-30,
                max_value=50,
                value=10,
                step=5,
                format="%d%%",
                key="supply_demand_change_pct",
            )
        with c2:
            demand_adjust_rate_pct = st.slider(
                "수요 조정 반영률",
                min_value=0,
                max_value=100,
                value=60,
                step=10,
                format="%d%%",
                key="supply_demand_adjust_rate_pct",
            )
        with c3:
            plan_reflect_rate_pct = st.slider(
                "계획 반영률",
                min_value=0,
                max_value=100,
                value=70,
                step=10,
                format="%d%%",
                help="현재 MPS 계획에서 조정 필요 MPS로 얼마나 이동할지 결정합니다.",
                key="supply_plan_reflect_rate_pct",
            )

        result = build_supply_impact(df, demand_change_pct, demand_adjust_rate_pct, plan_reflect_rate_pct)

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("MPS 계획 부족", f"{result.mps_plan_shortage:,.0f}", "조정 필요 MPS - 현재 계획")
        k2.metric("생산 반영 후 부족", f"{result.reflected_shortage:,.0f}", f"반영률 {result.plan_reflect_rate_pct:.0f}%")
        k3.metric("MPS 준수율 변화", f"{result.projected_mps_adherence:.1f}%", _delta_text(result.adherence_delta, "%p"))
        k4.metric("출고 부족 예상", f"{result.shipment_shortage:,.0f}", "조정 필요 MPS - 출고")
        k5.metric("재고 소진 위험", f"{result.inventory_risk_count:,}건", "안전재고 미달 예상")

        st.caption(
            f"조정 필요 MPS {result.required_mps_total:,.0f} / 생산 반영 MPS {result.reflected_mps_total:,.0f}"
        )
    return result


def _delta_text(value: float, unit: str) -> str:
    if abs(value) < 0.05:
        return "변동 없음"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.1f}{unit} vs 기준"
