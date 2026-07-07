import streamlit as st

import pandas as pd

from src.services.mps_adjustment_state_service import (
    RELEASE_STATUS_OPTIONS,
    apply_mps_adjustment_history,
    build_mps_adjustment_release_export,
    get_mps_adjustment_history,
    get_mps_adjustment_release_history,
    save_mps_adjustment_decisions,
    summarize_mps_adjustment_history,
    update_mps_adjustment_release_statuses,
)
from src.services.kpi_service import calculate_mps_adherence
from src.services.supply_impact_service import (
    MPS_ADJUSTMENT_DECISIONS,
    build_mps_adjustment_decision_export,
    build_mps_adjustment_decision_rows,
    build_mps_adjustment_recommendations,
    normalize_mps_adjustment_decisions,
    summarize_mps_adjustment_decisions,
)


def render_mps_adjustment_recommendations(impact_df) -> list[dict]:
    recommendations = build_mps_adjustment_recommendations(impact_df)
    st.subheader("MPS 조정안")

    if not recommendations:
        st.success("현재 조건에서 추가 MPS 조정안이 없습니다.")
        return []

    total_adjustment = sum(item["recommended_adjustment"] for item in recommendations)
    total_reflected_shortage = sum(item["reflected_shortage"] for item in recommendations)
    review_count = sum(1 for item in recommendations if item["status"] == "추가 검토")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("조정 대상", f"{len(recommendations):,}건")
    c2.metric("권장 조정 수량", f"{total_adjustment:,.0f}")
    c3.metric("반영 후 부족", f"{total_reflected_shortage:,.0f}")
    c4.metric("추가 검토", f"{review_count:,}건")

    st.markdown("#### MPS 조정안 검토/확정")
    decision_rows = build_mps_adjustment_decision_rows(recommendations)
    edited_rows = _render_decision_editor(decision_rows)
    summary = summarize_mps_adjustment_decisions(edited_rows)

    a1, a2, a3, a4 = st.columns(4)
    a1.metric("선택 건수", f"{summary['selected_count']:,}건")
    a2.metric("승인 건수", f"{summary['approved_count']:,}건")
    a3.metric("승인 조정 수량", f"{summary['approved_adjustment']:,.0f}")
    a4.metric("확정 후 MPS", f"{summary['projected_mps_total']:,.0f}")

    b1, b2, b3 = st.columns([1, 1, 2])
    b1.metric("보류", f"{summary['hold_count']:,}건")
    b2.metric("반려", f"{summary['rejected_count']:,}건")
    b3.download_button(
        "MPS 조정안 다운로드",
        data=build_mps_adjustment_decision_export(edited_rows),
        file_name="mps_adjustment_decisions.csv",
        mime="text/csv",
        width="stretch",
    )
    _render_decision_save_controls(edited_rows)
    _render_approved_preview(edited_rows)
    _render_decision_history(impact_df)
    return recommendations


def _render_decision_editor(rows: list[dict]) -> list[dict]:
    frame = pd.DataFrame(rows)
    edited = st.data_editor(
        frame,
        width="stretch",
        hide_index=True,
        key="mps_adjustment_decision_editor",
        column_order=[
            "selected",
            "decision",
            "date",
            "customer_name",
            "product_name",
            "status",
            "priority_score",
            "current_mps",
            "required_mps",
            "recommended_adjustment",
            "projected_mps",
            "reflected_shortage",
            "shipment_shortage",
            "memo",
        ],
        column_config={
            "selected": st.column_config.CheckboxColumn("선택"),
            "decision": st.column_config.SelectboxColumn("의사결정", options=MPS_ADJUSTMENT_DECISIONS, required=True),
            "date": st.column_config.TextColumn("기준주", disabled=True),
            "customer_name": st.column_config.TextColumn("고객사", disabled=True),
            "product_name": st.column_config.TextColumn("제품", disabled=True),
            "status": st.column_config.TextColumn("추천상태", disabled=True),
            "priority_score": st.column_config.NumberColumn("우선순위", format="%.1f", disabled=True),
            "current_mps": st.column_config.NumberColumn("현재 MPS", format="%.0f", disabled=True),
            "required_mps": st.column_config.NumberColumn("조정 필요 MPS", format="%.0f", disabled=True),
            "recommended_adjustment": st.column_config.NumberColumn("권장 조정", format="%.0f", disabled=True),
            "projected_mps": st.column_config.NumberColumn("확정 후 MPS", format="%.0f", disabled=True),
            "reflected_shortage": st.column_config.NumberColumn("반영 후 부족", format="%.0f", disabled=True),
            "shipment_shortage": st.column_config.NumberColumn("출고 부족", format="%.0f", disabled=True),
            "memo": st.column_config.TextColumn("메모"),
        },
    )
    return normalize_mps_adjustment_decisions(edited.to_dict("records"))


def _render_approved_preview(rows: list[dict]) -> None:
    approved = [row for row in normalize_mps_adjustment_decisions(rows) if row["selected"] and row["decision"] == "승인"]
    if not approved:
        st.info("승인된 MPS 조정안이 없습니다. 조정안을 선택하고 의사결정을 승인으로 변경하세요.")
        return

    st.caption("승인 대상 미리보기")
    st.dataframe(
        [
            {
                "기준주": row["date"],
                "고객사": row["customer_name"],
                "제품": row["product_name"],
                "현재 MPS": f"{row['current_mps']:,.0f}",
                "승인 조정": f"{row['approved_adjustment']:,.0f}",
                "확정 후 MPS": f"{row['projected_mps']:,.0f}",
                "메모": row.get("memo", ""),
            }
            for row in approved
        ],
        width="stretch",
        hide_index=True,
    )


def _render_decision_save_controls(rows: list[dict]) -> None:
    with st.container(border=True):
        st.caption("확정 저장")
        c1, c2, c3 = st.columns([1, 2, 1])
        actor = c1.text_input("담당자", value="SCM 운영", key="mps_adjustment_actor")
        memo = c2.text_input("확정 메모", placeholder="예: 주간 생산회의 승인", key="mps_adjustment_save_memo")
        if c3.button("선택 조정안 확정 저장", type="primary", width="stretch"):
            entries = save_mps_adjustment_decisions(rows, actor=actor, memo=memo)
            if entries:
                st.success(f"MPS 조정안 {len(entries):,}건을 확정 이력에 저장했습니다.")
            else:
                st.warning("저장할 선택 조정안이 없습니다.")


def _render_decision_history(impact_df) -> None:
    history = get_mps_adjustment_history(limit=20)
    if not history:
        return

    summary = summarize_mps_adjustment_history(history)
    with st.expander("최근 MPS 조정 확정 이력", expanded=False):
        h1, h2, h3, h4 = st.columns(4)
        h1.metric("최근 저장", f"{summary['saved_count']:,}건")
        h2.metric("승인", f"{summary['approved_count']:,}건")
        h3.metric("승인 조정 수량", f"{summary['approved_adjustment']:,.0f}")
        h4.metric("반영완료", f"{summary['applied']:,}건", f"배포대기 {summary['release_ready']:,}건")
        projected_df, apply_summary = apply_mps_adjustment_history(impact_df, history=history)
        before_adherence = calculate_mps_adherence(impact_df)
        after_adherence = calculate_mps_adherence(projected_df)
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("데이터 매칭", f"{apply_summary['applied_count']:,}건", f"승인 이력 {apply_summary['approved_history_count']:,}건")
        s2.metric("MPS 반영 증감", f"{apply_summary['mps_plan_delta']:,.0f}")
        s3.metric("MPS 계획 합계", f"{apply_summary['mps_plan_total_after']:,.0f}", f"기존 {apply_summary['mps_plan_total_before']:,.0f}")
        s4.metric("MPS 준수율 변화", f"{after_adherence:.1f}%", f"{after_adherence - before_adherence:+.1f}%p")
        st.download_button(
            "확정 MPS 반영 파일 다운로드",
            data=build_mps_adjustment_release_export(history),
            file_name="mps_release_for_execution.csv",
            mime="text/csv",
            width="stretch",
        )
        _render_release_status_editor(history)
        _render_release_history()


def _render_release_status_editor(history: list[dict]) -> None:
    rows = [
        {
            "key": f"{item.get('batch_id', '')}|{item.get('adjustment_id', '')}",
            "saved_at": item.get("saved_at", ""),
            "actor": item.get("actor", ""),
            "decision": item.get("decision", ""),
            "release_status": item.get("release_status", "배포대기"),
            "date": item.get("date", ""),
            "customer_name": item.get("customer_name", ""),
            "product_name": item.get("product_name", ""),
            "approved_adjustment": float(item.get("approved_adjustment", 0)),
            "projected_mps": float(item.get("projected_mps", 0)),
            "memo": item.get("memo", ""),
        }
        for item in history
    ]
    edited = st.data_editor(
        pd.DataFrame(rows),
        width="stretch",
        hide_index=True,
        key="mps_release_status_editor",
        column_order=[
            "release_status",
            "saved_at",
            "actor",
            "decision",
            "date",
            "customer_name",
            "product_name",
            "approved_adjustment",
            "projected_mps",
            "memo",
        ],
        column_config={
            "release_status": st.column_config.SelectboxColumn("반영상태", options=RELEASE_STATUS_OPTIONS, required=True),
            "saved_at": st.column_config.TextColumn("저장시각", disabled=True),
            "actor": st.column_config.TextColumn("담당자", disabled=True),
            "decision": st.column_config.TextColumn("의사결정", disabled=True),
            "date": st.column_config.TextColumn("기준주", disabled=True),
            "customer_name": st.column_config.TextColumn("고객사", disabled=True),
            "product_name": st.column_config.TextColumn("제품", disabled=True),
            "approved_adjustment": st.column_config.NumberColumn("승인 조정", format="%.0f", disabled=True),
            "projected_mps": st.column_config.NumberColumn("확정 후 MPS", format="%.0f", disabled=True),
            "memo": st.column_config.TextColumn("메모", disabled=True),
        },
    )
    c1, c2, c3 = st.columns([1, 2, 1])
    actor = c1.text_input("반영상태 담당자", value="SCM 운영", key="mps_release_actor")
    memo = c2.text_input("반영상태 메모", placeholder="예: SAP 업로드 완료", key="mps_release_memo")
    if c3.button("반영상태 저장", width="stretch"):
        records = edited.to_dict("records")
        updates = {row["key"]: row["release_status"] for row in records if row.get("key")}
        changed = update_mps_adjustment_release_statuses(updates, actor=actor, memo=memo)
        if changed:
            st.success(f"반영상태 {len(changed):,}건을 저장했습니다.")
            st.rerun()
        else:
            st.info("변경된 반영상태가 없습니다.")


def _render_release_history() -> None:
    release_history = get_mps_adjustment_release_history(limit=20)
    if not release_history:
        return

    with st.expander("반영상태 변경 이력", expanded=False):
        st.dataframe(
            [
                {
                    "변경시각": item.get("changed_at", ""),
                    "담당자": item.get("actor", ""),
                    "변경": f"{item.get('previous_status', '')} → {item.get('next_status', '')}",
                    "기준주": item.get("date", ""),
                    "고객사": item.get("customer_name", ""),
                    "제품": item.get("product_name", ""),
                    "승인 조정": f"{float(item.get('approved_adjustment', 0)):,.0f}",
                    "메모": item.get("memo", ""),
                }
                for item in release_history
            ],
            width="stretch",
            hide_index=True,
        )
