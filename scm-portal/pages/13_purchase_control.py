import streamlit as st

from src.components.charts import purchase_plan_execution_chart, purchase_status_risk_chart, supplier_delivery_chart
from src.components.layout import render_page_shell
from src.data.v2_source import load_v2_scm_data
from src.services.purchase_service import (
    build_purchase_risk_rows,
    purchase_po_detail,
    supplier_scoreboard,
    summarize_purchase_control,
)


st.set_page_config(page_title="구매/조달 관제", page_icon="SCM", layout="wide")

v2_data = load_v2_scm_data()
purchase_po = v2_data.purchase_po
supplier_kpi = v2_data.supplier_kpi
purchase_alerts = v2_data.purchase_alerts
summary = summarize_purchase_control(purchase_po, supplier_kpi, purchase_alerts)
risk_rows = build_purchase_risk_rows(purchase_alerts, purchase_po)

render_page_shell(
    "구매/조달 관제",
    "구매 계획 대비 실행, PO 진행, 공급사 납기, 구매 리스크 알림을 한 화면에서 확인합니다.",
    active="구매/조달",
)

if purchase_po.empty:
    st.warning("구매/조달 v2 샘플 데이터가 없습니다. SCM_Portal_v2_기능보완.xlsx의 구매_PO 시트를 확인하세요.")
    st.stop()

st.success(
    "v2 구매/조달 데이터 연결: "
    f"구매 PO {len(purchase_po):,}행 | 공급사 KPI {len(supplier_kpi):,}행 | 구매 리스크 알림 {len(purchase_alerts):,}행"
)

st.subheader("구매 실행 핵심 KPI")
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("총 PO", f"{summary['total_po']:,}건", f"확정 {summary['confirmed_po']:,}건")
c2.metric("계획 대비 발주", f"{summary['plan_vs_order_rate']:.1f}%")
c3.metric("발주 대비 입고", f"{summary['receipt_rate']:.1f}%")
c4.metric("납기 준수율", f"{summary['on_time_rate']:.1f}%")
c5.metric("미확정 PO", f"{summary['unconfirmed_po']:,}건")
c6.metric("미납기 PO", f"{summary['overdue_po']:,}건")

r1, r2, r3, r4, r5 = st.columns(5)
r1.metric("구매계획금액", f"{summary['plan_amount']:,.0f}")
r2.metric("발주금액", f"{summary['order_amount']:,.0f}", f"PPV {summary['ppv_amount']:,.0f}")
r3.metric("구매 리스크", f"{summary['risk_count']:,}건", f"Critical {summary['critical_risk']:,}건")
r4.metric("오픈 알림", f"{summary['open_alerts']:,}건")
r5.metric("주요 공급사", summary["top_supplier"], f"담당 {summary['top_owner']}")

left, right = st.columns([1.45, 1])
with left:
    st.subheader("구매 계획 대비 발주/입고")
    st.plotly_chart(purchase_plan_execution_chart(purchase_po), width="stretch")
with right:
    st.subheader("PO 상태 및 리스크")
    st.plotly_chart(purchase_status_risk_chart(purchase_po), width="stretch")

st.subheader("공급사별 납기/리스크")
chart_col, table_col = st.columns([1.05, 1])
with chart_col:
    if supplier_kpi.empty:
        st.info("공급사 KPI 데이터가 없습니다.")
    else:
        st.plotly_chart(supplier_delivery_chart(supplier_kpi), width="stretch")
with table_col:
    st.dataframe(supplier_scoreboard(supplier_kpi), width="stretch", hide_index=True)

st.subheader("구매 리스크 알림 및 권장 조치")
st.dataframe(
    [
        {
            "레벨": row["level"],
            "주차": row["week"],
            "공급사": row["supplier"],
            "자재": row["material"],
            "감지조건": row["condition"],
            "영향수량": row["impact_qty"],
            "영향금액": row["impact_amount"],
            "담당": row["owner"],
            "상태": row["status"],
            "권장 조치": row["action"],
        }
        for row in risk_rows
    ],
    width="stretch",
    hide_index=True,
)

with st.expander("PO 진행 상세"):
    st.dataframe(purchase_po_detail(purchase_po), width="stretch", hide_index=True)
