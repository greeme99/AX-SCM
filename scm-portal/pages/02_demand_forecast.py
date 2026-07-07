import streamlit as st

from src.components.charts import forecast_chart, forecast_error_chart, forecast_scenario_chart
from src.components.demand_upload import render_demand_schema_report, render_demand_uploaders
from src.components.filters import render_sidebar_filters
from src.components.layout import render_page_shell
from src.components.scenario_panel import render_demand_scenario_panel
from src.data.demand_source import load_demand_data
from src.data.filters import apply_filters
from src.services.kpi_service import get_kpi_summary


st.set_page_config(page_title="수요예측 분석", page_icon="SCM", layout="wide")

render_page_shell("수요예측 분석", "고객 구매예측, 영업 수요예측, 실제 주문의 차이를 비교합니다.", active="수요계획")

customer_file, sales_file, order_file = render_demand_uploaders()
source_df, demand_report = load_demand_data(customer_file, sales_file, order_file)

product_options = sorted(source_df["product"].dropna().astype(str).unique().tolist()) if not source_df.empty else []
customer_options = sorted(source_df["customer"].dropna().astype(str).unique().tolist()) if not source_df.empty else []
filters = render_sidebar_filters(
    product_options=product_options,
    customer_options=customer_options,
    active_menu="수요예측 분석",
)
df = apply_filters(source_df, filters) if demand_report.is_valid else source_df
kpis = get_kpi_summary(df)

render_demand_schema_report(demand_report, len(df))

c1, c2 = st.columns(2)
c1.metric("예측 정확도", kpis["forecast_accuracy"], kpis["forecast_delta"])
c2.metric("예측 편향", kpis["forecast_bias"], kpis["forecast_bias_delta"])

scenario_result = None
if demand_report.is_valid:
    scenario_result = render_demand_scenario_panel(df)

st.subheader("고객예측/영업예측/실제주문")
if scenario_result:
    st.plotly_chart(forecast_scenario_chart(df, scenario_result.scenario_df, scenario_result.adjusted_df), width="stretch")
else:
    st.plotly_chart(forecast_chart(df), width="stretch")

st.subheader("일별 예측 오차")
st.plotly_chart(forecast_error_chart(df), width="stretch")
