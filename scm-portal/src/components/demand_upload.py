import streamlit as st

from src.data.demand_source import (
    ACTUAL_ORDER_REQUIRED,
    CUSTOMER_FORECAST_REQUIRED,
    SALES_FORECAST_REQUIRED,
    build_demand_template_csv,
)


def render_demand_uploaders() -> tuple[object | None, object | None, object | None]:
    st.markdown("#### 수요예측 데이터 업로드")
    st.caption("파일을 올리지 않으면 제공된 sample data의 고객예측/영업예측/실제주문 CSV를 자동 사용합니다.")
    c1, c2, c3 = st.columns(3)
    with c1:
        customer_file = st.file_uploader("고객예측 CSV", type=["csv"], key="customer_forecast_upload")
        _render_template_download("고객예측", CUSTOMER_FORECAST_REQUIRED)
    with c2:
        sales_file = st.file_uploader("영업예측 CSV", type=["csv"], key="sales_forecast_upload")
        _render_template_download("영업예측", SALES_FORECAST_REQUIRED)
    with c3:
        order_file = st.file_uploader("실제주문 CSV", type=["csv"], key="actual_order_upload")
        _render_template_download("실제주문", ACTUAL_ORDER_REQUIRED)
    return customer_file, sales_file, order_file


def render_demand_schema_report(report, row_count_after_filter: int) -> None:
    status_fn = st.success if report.is_valid else st.error
    status_fn(
        f"수요예측 스키마 점검: {report.status_text} | "
        f"병합 {report.merged_rows:,}행 | 미매칭 {report.unmatched_rows:,}행 | "
        f"필터 후 {row_count_after_filter:,}행"
    )
    _render_demand_health_cards(report, row_count_after_filter)

    with st.expander("수요예측 스키마 점검 상세"):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("고객예측", f"{report.source_rows.get('고객예측', 0):,}행")
        c2.metric("영업예측", f"{report.source_rows.get('영업예측', 0):,}행")
        c3.metric("실제주문", f"{report.source_rows.get('실제주문', 0):,}행")
        c4.metric("미매칭", f"{report.unmatched_rows:,}행")

        for name in ["고객예측", "영업예측", "실제주문"]:
            st.markdown(f"**{name}**: `{report.source_names.get(name, '-')}`")
            if report.missing_required.get(name):
                st.error(f"필수 컬럼 누락: {', '.join(report.missing_required[name])}")
            if report.invalid_numeric.get(name):
                st.error(f"숫자 변환 오류: {', '.join(report.invalid_numeric[name])}")
            if report.invalid_dates.get(name):
                st.error(f"날짜 오류 행 수: {report.invalid_dates[name]}")


def _render_template_download(name: str, required_columns: set[str]) -> None:
    st.download_button(
        f"{name} 템플릿",
        data=build_demand_template_csv(name),
        file_name=f"{name}_template.csv",
        mime="text/csv; charset=utf-8-sig",
        width="stretch",
    )
    st.caption(f"필수: {', '.join(sorted(required_columns))}")


def _render_demand_health_cards(report, row_count_after_filter: int) -> None:
    status_class = "ok" if report.is_valid else "bad"
    error_count = (
        sum(len(items) for items in report.missing_required.values())
        + sum(len(items) for items in report.invalid_numeric.values())
        + sum(report.invalid_dates.values())
    )
    cards = [
        ("스키마 상태", report.status_text, "3개 파일 병합 가능 여부", status_class),
        ("병합 데이터", f"{report.merged_rows:,}행", "고객/제품/주차 기준", ""),
        ("미매칭", f"{report.unmatched_rows:,}행", "한쪽 파일에만 존재하는 행", "bad" if report.unmatched_rows else "ok"),
        ("필터 적용 후", f"{row_count_after_filter:,}행", f"검증 오류 {error_count}건", status_class),
    ]
    html = ['<div class="data-health-grid">']
    for label, value, desc, class_name in cards:
        html.append(
            f'<div class="data-health-card {class_name}">'
            f'<div class="data-health-label">{label}</div>'
            f'<div class="data-health-value">{value}</div>'
            f'<div class="data-health-desc">{desc}</div>'
            "</div>"
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)
