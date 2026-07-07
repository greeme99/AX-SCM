import streamlit as st

from src.data.source import SchemaReport


def render_maturity_banner() -> None:
    st.markdown(
        """
        <div class="maturity-banner">
            <div>
                <div class="maturity-eyebrow">확장 단계</div>
                <div class="maturity-title">중급 운영형 단일 앱</div>
                <div class="maturity-desc">CSV/Excel 업로드, 필터 연동 KPI, 예외 임계값 설정, 운영 드릴다운 화면을 갖춘 단계입니다.</div>
            </div>
            <div class="maturity-steps">
                <span class="done">초급 MVP</span>
                <span class="active">중급</span>
                <span>중상급 API/DB</span>
                <span>상급 Control Tower</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_operations_snapshot(kpis: dict[str, str], alerts: list[dict], report: SchemaReport, row_count: int) -> None:
    critical_count = sum(1 for alert in alerts if alert["level"] == "Critical")
    warning_count = sum(1 for alert in alerts if alert["level"] == "Warning")
    top_alert = alerts[0]["message"] if alerts else "예외 없음"
    schema_tone = "정상" if report.is_valid else "확인 필요"

    items = [
        ("데이터 상태", schema_tone, f"{row_count:,}행 분석"),
        ("예외 우선순위", f"C {critical_count} / W {warning_count}", top_alert),
        ("수요 정확도", kpis["forecast_accuracy"], kpis["forecast_delta"]),
        ("공급 안정성", kpis["mps_adherence"], kpis["mps_adherence_delta"]),
    ]

    html = ['<div class="ops-snapshot-grid">']
    for label, value, desc in items:
        html.append(
            '<div class="ops-snapshot-card">'
            f'<div class="ops-snapshot-label">{label}</div>'
            f'<div class="ops-snapshot-value">{value}</div>'
            f'<div class="ops-snapshot-desc">{desc}</div>'
            '</div>'
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def render_exception_priority_table(alerts: list[dict]) -> None:
    rows = sorted(alerts, key=lambda item: item.get("priority_score", 0), reverse=True)
    st.dataframe(
        [
            {
                "우선순위": alert.get("priority_score", 0),
                "레벨": alert["level"],
                "분류": alert.get("category", "-"),
                "상태": alert.get("status", "-"),
                "담당": alert.get("owner", "-"),
                "대상": alert["product"],
                "이슈": alert["message"],
                "권장 조치": alert["action"],
                "추천 화면": alert.get("recommended_page", "-"),
            }
            for alert in rows
        ],
        width="stretch",
        hide_index=True,
    )
