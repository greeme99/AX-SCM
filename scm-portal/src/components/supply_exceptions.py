import streamlit as st

from src.services.supply_exception_state_service import (
    STATUS_OPTIONS,
    get_supply_exception_history,
    summarize_supply_exception_history,
    update_supply_exception_statuses,
)
from src.services.supply_exception_sla_service import summarize_supply_exception_sla
from src.services.supply_exception_service import summarize_supply_exception_owner_queue, summarize_supply_exceptions


def render_supply_exception_summary(exceptions: list[dict]) -> None:
    summary = summarize_supply_exceptions(exceptions)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("공급계획 예외", f"{summary['total']:,}건")
    c2.metric("Critical", f"{summary['critical']:,}건")
    c3.metric("Warning", f"{summary['warning']:,}건")
    c4.metric("미완료", f"{summary['open']:,}건")
    c5.metric("완료", f"{summary['done']:,}건")


def render_supply_exception_sla_summary(exceptions: list[dict]) -> None:
    summary = summarize_supply_exception_sla(exceptions)
    c1, c2, c3 = st.columns(3)
    c1.metric("SLA 초과", f"{summary['breached']:,}건")
    c2.metric("SLA 임박", f"{summary['near_due']:,}건")
    c3.metric("평균 미완료 경과", _lead_time_text(summary["avg_open_age_hours"]))


def render_supply_exception_table(exceptions: list[dict]) -> None:
    if not exceptions:
        st.success("현재 조건에서 공급계획 예외가 없습니다.")
        return

    st.dataframe(
        [
            {
                "우선순위": item["priority_score"],
                "레벨": item["level"],
                "상태": item.get("status", "미확인"),
                "SLA": item.get("sla_status", "-"),
                "경과": _lead_time_text(item.get("age_hours")),
                "기준주": item["date"],
                "고객사": item["customer_name"],
                "제품": item["product_name"],
                "원인": item["cause"],
                "영향 수량": f"{item['impact_qty']:,.0f}",
                "계획 부족": f"{item['plan_shortage']:,.0f}",
                "반영 후 부족": f"{item['reflected_shortage']:,.0f}",
                "출고 부족": f"{item['shipment_gap']:,.0f}",
                "재고 위험": "Y" if item["inventory_risk"] else "",
                "추천 조치": item["action"],
                "담당": item["owner"],
            }
            for item in exceptions
        ],
        width="stretch",
        hide_index=True,
    )


def render_supply_exception_list(exceptions: list[dict]) -> None:
    if not exceptions:
        st.success("현재 조건에서 표시할 공급계획 예외가 없습니다.")
        return

    for item in exceptions:
        message = (
            f"{item.get('status', '미확인')} | {item.get('sla_status', '-')} | "
            f"{item['date']} | {item['product_name']} | {item['cause']} | "
            f"영향 {item['impact_qty']:,.0f} | 권장 조치: {item['action']}"
        )
        if item.get("sla_status") == "SLA 초과" or item["level"] == "Critical":
            st.error(message)
        elif item.get("sla_status") == "SLA 임박":
            st.warning(message)
        else:
            st.warning(message)


def render_supply_exception_status_editor(exceptions: list[dict], key: str) -> None:
    if not exceptions:
        st.success("상태를 변경할 공급계획 예외가 없습니다.")
        return

    rows = [
        {
            "id": item["id"],
            "상태": item.get("status", "미확인"),
            "SLA": item.get("sla_status", "-"),
            "레벨": item["level"],
            "기준주": item["date"],
            "제품": item["product_name"],
            "원인": item["cause"],
            "영향 수량": item["impact_qty"],
            "추천 조치": item["action"],
            "담당": item["owner"],
        }
        for item in exceptions
    ]
    edited = st.data_editor(
        rows,
        key=key,
        width="stretch",
        hide_index=True,
        disabled=["id", "SLA", "레벨", "기준주", "제품", "원인", "영향 수량", "추천 조치", "담당"],
        column_config={
            "id": st.column_config.TextColumn("예외 ID", width="small"),
            "상태": st.column_config.SelectboxColumn("상태", options=STATUS_OPTIONS, required=True),
        },
    )
    actor_col, memo_col = st.columns([1, 2])
    actor = actor_col.text_input("조치자", value="SCM 운영", key=f"{key}_actor")
    memo = memo_col.text_input("조치 메모", placeholder="상태 변경 사유 또는 후속 조치 메모", key=f"{key}_memo")
    if st.button("공급계획 예외 상태 저장", key=f"{key}_save", type="primary"):
        updates = {str(row["id"]): row["상태"] for row in edited}
        context = {item["id"]: item for item in exceptions}
        history_entries = update_supply_exception_statuses(updates, actor=actor, memo=memo, exception_lookup=context)
        if history_entries:
            st.success(f"공급계획 예외 상태를 저장하고 이력 {len(history_entries):,}건을 남겼습니다.")
        else:
            st.info("변경된 상태가 없어 새 이력은 남기지 않았습니다.")
        st.rerun()


def render_supply_exception_history_panel(limit: int = 20) -> None:
    history = get_supply_exception_history()
    summary = summarize_supply_exception_history(history)
    c1, c2, c3 = st.columns(3)
    c1.metric("상태 변경 이력", f"{summary['changes']:,}건")
    c2.metric("완료 처리", f"{summary['completed']:,}건")
    c3.metric("평균 완료 리드타임", _lead_time_text(summary["avg_completion_lead_time_hours"]))

    if not history:
        st.info("아직 공급계획 예외 조치 이력이 없습니다.")
        return

    st.dataframe(
        [
            {
                "변경시각": item.get("changed_at", ""),
                "예외 ID": item.get("exception_id", ""),
                "기준주": item.get("date", ""),
                "제품": item.get("product_name", ""),
                "원인": item.get("cause", ""),
                "변경": f"{item.get('previous_status', '')} → {item.get('next_status', '')}",
                "조치자": item.get("actor", ""),
                "메모": item.get("memo", ""),
                "추천 조치": item.get("action", ""),
            }
            for item in history[:limit]
        ],
        width="stretch",
        hide_index=True,
    )


def render_supply_owner_queue(exceptions: list[dict]) -> None:
    summary = summarize_supply_exception_owner_queue(exceptions)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("담당 큐 전체", f"{summary['total']:,}건")
    c2.metric("미완료", f"{summary['open']:,}건")
    c3.metric("SLA 초과", f"{summary['sla_breached']:,}건")
    c4.metric("SLA 임박", f"{summary['sla_near_due']:,}건")

    if not exceptions:
        st.success("선택한 담당자의 공급계획 예외가 없습니다.")
        return

    st.dataframe(
        [
            {
                "우선순위": item["priority_score"],
                "상태": item.get("status", "미확인"),
                "SLA": item.get("sla_status", "-"),
                "경과": _lead_time_text(item.get("age_hours")),
                "기준주": item["date"],
                "제품": item["product_name"],
                "고객사": item["customer_name"],
                "원인": item["cause"],
                "영향 수량": f"{item['impact_qty']:,.0f}",
                "추천 조치": item["action"],
                "담당": item["owner"],
            }
            for item in sorted(exceptions, key=lambda item: item["priority_score"], reverse=True)
        ],
        width="stretch",
        hide_index=True,
    )


def _lead_time_text(value: float | int | None) -> str:
    if value is None:
        return "-"
    if value < 1:
        return f"{value * 60:.0f}분"
    return f"{value:.1f}시간"
