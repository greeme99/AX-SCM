import streamlit as st

from src.components.charts import customer_forecast_by_product_chart, customer_forecast_change_chart
from src.components.demand_upload import render_demand_schema_report, render_demand_uploaders
from src.components.filters import render_sidebar_filters
from src.components.layout import render_page_shell
from src.data.demand_source import load_demand_data
from src.data.filters import apply_filters


st.set_page_config(page_title="고객예측 변동", page_icon="SCM", layout="wide")

render_page_shell("고객예측 변동", "고객 구매예측의 주차별 변동과 제품별 예측 물량을 확인합니다.", active="수요계획")

customer_file, sales_file, order_file = render_demand_uploaders()
source_df, demand_report = load_demand_data(customer_file, sales_file, order_file)

product_options = sorted(source_df["product"].dropna().astype(str).unique().tolist()) if not source_df.empty else []
customer_options = sorted(source_df["customer"].dropna().astype(str).unique().tolist()) if not source_df.empty else []
filters = render_sidebar_filters(
    product_options=product_options,
    customer_options=customer_options,
    active_menu="고객예측 변동",
)
df = apply_filters(source_df, filters) if demand_report.is_valid else source_df
render_demand_schema_report(demand_report, len(df))

daily = df.groupby("date", as_index=False)["customer_forecast"].sum().sort_values("date")
total_forecast = int(df["customer_forecast"].sum()) if not df.empty else 0
avg_weekly_change = daily["customer_forecast"].pct_change().abs().dropna().mean() * 100 if len(daily) > 1 else 0
max_product = (
    df.groupby("product_name")["customer_forecast"].sum().sort_values(ascending=False).index[0]
    if not df.empty
    else "-"
)

c1, c2, c3 = st.columns(3)
c1.metric("고객예측 총량", f"{total_forecast:,}")
c2.metric("평균 주차 변동율", f"{avg_weekly_change:.1f}%")
c3.metric("최대 예측 제품", max_product)

left, right = st.columns([1.15, 1])
with left:
    st.subheader("주차별 고객예측 변동")
    st.plotly_chart(customer_forecast_change_chart(df), width="stretch")
with right:
    st.subheader("제품별 고객예측 Top 10")
    st.plotly_chart(customer_forecast_by_product_chart(df), width="stretch")

st.subheader("고객예측 상세 데이터")
st.dataframe(
    df[["date", "customer", "customer_name", "product", "product_name", "customer_forecast"]].sort_values(
        ["date", "customer", "product"]
    ),
    width="stretch",
    hide_index=True,
)
