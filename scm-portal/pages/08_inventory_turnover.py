import pandas as pd
import streamlit as st

from src.components.charts import (
    inventory_turnover_chart,
    inventory_vs_safety_chart,
    v2_inventory_dos_chart,
    v2_inventory_location_chart,
    v2_inventory_stock_chart,
)
from src.components.layout import render_page_shell
from src.components.schema_report import render_schema_report
from src.data.context import prepare_dashboard_context
from src.data.v2_source import load_v2_scm_data
from src.services.control_tower_service import summarize_inventory_kpis
from src.services.kpi_service import get_kpi_summary


st.set_page_config(page_title="재고 회전율", page_icon="SCM", layout="wide")

df, filters, schema_report = prepare_dashboard_context(active_menu="재고 회전율")
v2_data = load_v2_scm_data()
inventory_ext = v2_data.inventory
kpis = get_kpi_summary(df)

render_page_shell("재고 KPI 대시보드", "가용재고, 안전재고 충족, DOS, SLOB, 과잉/부족 재고를 확인합니다.", active="재고/출고")
render_schema_report(schema_report, len(df), filters)

if not inventory_ext.empty:
    st.success(f"v2 재고 KPI 확장 데이터 연결: {len(inventory_ext):,}행 | 로케이션 {inventory_ext['로케이션'].nunique():,}개")
    inventory_summary = summarize_inventory_kpis(df, inventory_ext=inventory_ext)

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("총재고금액", f"{inventory_summary.get('total_inventory_value', 0):,.0f}")
    c2.metric("가용재고", f"{inventory_summary['available_inventory']:,.0f}")
    c3.metric("안전재고 충족", f"{inventory_summary['safety_fulfillment_rate']:.1f}%")
    c4.metric("재고일수", f"{inventory_summary['dos']:.1f}일")
    c5.metric("SLOB", f"{inventory_summary.get('slob_count', 0):,}건")
    c6.metric("부족위험", f"{inventory_summary['shortage_risk']:,.0f}")

    r1, r2, r3, r4 = st.columns(4)
    r1.metric("과잉재고", f"{inventory_summary['excess_inventory']:,.0f}")
    r2.metric("입출고 차이", f"{inventory_summary['inbound_outbound_gap']:,.0f}")
    r3.metric("리스크 품목", f"{inventory_summary['risk_item_count']:,}건")
    r4.metric("로케이션", f"{inventory_summary.get('location_count', 0):,}개")

    left, right = st.columns([1.4, 1])
    with left:
        st.subheader("재고/가용/안전재고 추세")
        st.plotly_chart(v2_inventory_stock_chart(inventory_ext), width="stretch")
    with right:
        st.subheader("재고일수 및 안전재고 충족률")
        st.plotly_chart(v2_inventory_dos_chart(inventory_ext), width="stretch")

    c_left, c_right = st.columns([1, 1])
    with c_left:
        st.subheader("로케이션별 재고금액/부족위험")
        st.plotly_chart(v2_inventory_location_chart(inventory_ext), width="stretch")
    with c_right:
        st.subheader("SLOB 및 재고상태")
        status_summary = (
            inventory_ext.groupby(["SLOB구분", "재고상태", "리스크레벨"], as_index=False)
            .agg({"제품코드": "count", "총재고금액": "sum", "부족위험수량": "sum", "과잉재고수량": "sum"})
            .rename(columns={"제품코드": "건수"})
            .sort_values(["리스크레벨", "총재고금액"], ascending=[True, False])
        )
        st.dataframe(status_summary, width="stretch", hide_index=True)

    st.subheader("재고 KPI 상세")
    detail_columns = [
        "기준일",
        "주차",
        "제품코드",
        "제품명",
        "로케이션",
        "기말재고",
        "가용재고",
        "안전재고",
        "안전재고충족률",
        "재고일수_DOS",
        "총재고금액",
        "과잉재고수량",
        "부족위험수량",
        "SLOB구분",
        "재고상태",
        "리스크레벨",
    ]
    st.dataframe(inventory_ext[[column for column in detail_columns if column in inventory_ext.columns]], width="stretch", hide_index=True)

    with st.expander("현재 필터 상태"):
        st.json(filters)
    st.stop()

daily = (
    df.groupby("date", as_index=False)
    .agg({"inventory": "sum", "safety_inventory": "sum", "shipments": "sum"})
    .sort_values("date")
)
daily["turnover"] = (daily["shipments"] / daily["inventory"].replace(0, pd.NA) * 4).fillna(0)
daily["below_safety"] = daily["inventory"] < daily["safety_inventory"]
below_safety_count = int(daily["below_safety"].sum())
avg_inventory = float(daily["inventory"].mean()) if not daily.empty else 0.0

c1, c2, c3 = st.columns(3)
c1.metric("재고 회전율", kpis["inventory_turnover"], kpis["inventory_delta"])
c2.metric("평균 재고", f"{avg_inventory:,.0f}", "기말재고 평균")
c3.metric("안전재고 미달 주차", f"{below_safety_count}건", "기말재고 < 안전재고")

left, right = st.columns(2)
with left:
    st.subheader("출고 대비 재고 회전율")
    st.plotly_chart(inventory_turnover_chart(df), width="stretch")
with right:
    st.subheader("기말재고 vs 안전재고")
    st.plotly_chart(inventory_vs_safety_chart(df), width="stretch")

st.subheader("주차별 재고 상세")
detail = daily.assign(
    기준주=daily["date"].dt.strftime("%Y-%m-%d"),
    기말재고수량=daily["inventory"].round(0).astype(int),
    안전재고수량=daily["safety_inventory"].round(0).astype(int),
    출고수량=daily["shipments"].round(0).astype(int),
    재고회전율=daily["turnover"].map(lambda value: f"{value:.2f}회"),
    재고상태=daily["below_safety"].map(lambda value: "안전재고 미달" if value else "정상"),
)
st.dataframe(
    detail[["기준주", "기말재고수량", "안전재고수량", "출고수량", "재고회전율", "재고상태"]],
    width="stretch",
    hide_index=True,
)

with st.expander("현재 필터 상태"):
    st.json(filters)
