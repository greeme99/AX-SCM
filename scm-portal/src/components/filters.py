import streamlit as st

from src.data.source import build_integrated_template_csv
from src.utils.constants import PERIOD_OPTIONS


def render_data_source_selector():
    with st.sidebar:
        st.markdown(
            '<div class="side-brand">'
            '<div class="side-logo">SCM</div>'
            '<div>'
            '<div class="side-title">SCM Portal</div>'
            '<div class="side-subtitle">Control Tower MVP</div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.divider()
        st.markdown('<div class="side-section">Data Source</div>', unsafe_allow_html=True)
        uploaded_file = st.file_uploader("통합 CSV 업로드", type=["csv"], help="UTF-8 CSV 파일을 업로드하세요.")
        if uploaded_file:
            st.success(f"업로드 적용: {uploaded_file.name}")
        else:
            st.info("샘플 데이터 사용 중")
            st.caption("업로드가 없으면 sample data/통합업로드.csv를 자동 사용합니다.")
        st.download_button(
            "통합 CSV 템플릿 다운로드",
            data=build_integrated_template_csv(),
            file_name="scm_integrated_upload_template.csv",
            mime="text/csv; charset=utf-8-sig",
            width="stretch",
        )
        return uploaded_file


def render_sidebar_filters(
    product_options: list[str],
    customer_options: list[str],
    include_severity: bool = False,
    active_menu: str = "운영 개요",
) -> dict:
    with st.sidebar:
        st.markdown('<div class="side-section">Filters</div>', unsafe_allow_html=True)
        product = st.selectbox("제품", ["전체", *product_options])
        customer = st.selectbox("고객사", ["전체", *customer_options])
        period = st.selectbox("기간", PERIOD_OPTIONS)
        severity = "전체"
        if include_severity:
            severity = st.selectbox("심각도", ["전체", "Critical", "Warning", "Info"])

        st.divider()
        st.caption("Filters are connected to all KPI cards and charts.")

    return {
        "product": product,
        "customer": customer,
        "period": period,
        "severity": severity,
    }
