import streamlit as st

from src.services.alert_service import summarize_alerts


def render_alert_list(alerts: list[dict]) -> None:
    if not alerts:
        st.success("현재 조건에서 표시할 예외가 없습니다.")
        return

    for alert in alerts:
        message = (
            f"{alert['level']} | {alert['category']} | 우선순위 {alert['priority_score']} | "
            f"{alert['message']} | 담당: {alert['owner']} | 권장 조치: {alert['action']}"
        )
        if alert["level"] == "Critical":
            st.error(message)
        elif alert["level"] == "Warning":
            st.warning(message)
        else:
            st.info(message)


def render_alert_summary(alerts: list[dict]) -> None:
    summary = summarize_alerts(alerts)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("전체 예외", f"{summary['total']}건")
    c2.metric("Critical", f"{summary['critical']}건")
    c3.metric("Warning", f"{summary['warning']}건")
    c4.metric("미완료", f"{summary['open']}건")


def render_alert_table(alerts: list[dict]) -> None:
    st.dataframe(
        [
            {
                "우선순위": alert["priority_score"],
                "레벨": alert["level"],
                "분류": alert["category"],
                "상태": alert["status"],
                "담당": alert["owner"],
                "대상": alert["product"],
                "이슈": alert["message"],
                "권장 조치": alert["action"],
                "추천 화면": alert["recommended_page"],
            }
            for alert in alerts
        ],
        width="stretch",
        hide_index=True,
    )
