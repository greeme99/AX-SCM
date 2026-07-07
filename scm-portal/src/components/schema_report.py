import streamlit as st

from src.data.source import OPTIONAL_COLUMNS, REQUIRED_COLUMNS, SchemaReport


def render_schema_report(report: SchemaReport, row_count_after_filter: int, filters: dict | None = None) -> None:
    status_fn = st.success if report.is_valid else st.error
    status_fn(
        f"데이터 스키마 점검: {report.status_text} | "
        f"소스: {report.source_name} | 원본 {report.row_count:,}행/{report.column_count}열 | "
        f"필터 후 {row_count_after_filter:,}행"
    )
    _render_data_health_cards(report, row_count_after_filter)

    with st.expander("스키마 점검 상세"):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("필수 컬럼 누락", len(report.missing_required))
        c2.metric("선택 컬럼 누락", len(report.missing_optional))
        c3.metric("숫자 변환 오류", len(report.invalid_numeric))
        c4.metric("날짜 오류", report.invalid_dates)

        if report.missing_required:
            st.error(f"필수 컬럼 누락: {', '.join(report.missing_required)}")
        if report.missing_optional:
            st.warning(f"선택 컬럼 누락: {', '.join(report.missing_optional)}")
        if report.invalid_numeric:
            st.error(f"숫자 변환 오류 컬럼: {', '.join(report.invalid_numeric)}")
        if report.invalid_dates:
            st.error(f"날짜 변환 오류 행 수: {report.invalid_dates}")
        if filters:
            st.markdown("**적용 필터**")
            st.json(filters)
        st.markdown("**필수 컬럼**")
        st.caption(", ".join(sorted(REQUIRED_COLUMNS)))
        st.markdown("**선택 컬럼**")
        st.caption(", ".join(sorted(OPTIONAL_COLUMNS)))


def _render_data_health_cards(report: SchemaReport, row_count_after_filter: int) -> None:
    status_class = "ok" if report.is_valid else "bad"
    status_desc = "업로드 데이터를 KPI 계산에 사용할 수 있습니다." if report.is_valid else "상세 오류를 확인해 파일을 수정하세요."
    cards = [
        ("스키마 상태", report.status_text, status_desc, status_class),
        ("원본 데이터", f"{report.row_count:,}행", f"{report.column_count}개 컬럼", ""),
        ("필터 적용 후", f"{row_count_after_filter:,}행", "현재 화면 계산 기준", ""),
        ("검증 오류", f"{len(report.missing_required) + len(report.invalid_numeric) + report.invalid_dates}건", "필수/숫자/날짜 오류 합계", status_class),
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
