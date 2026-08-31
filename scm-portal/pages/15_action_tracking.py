import streamlit as st

from src.components.charts import action_owner_workload_chart, action_progress_timeline_chart, action_status_chart
from src.components.layout import render_page_shell
from src.data.v2_source import load_v2_scm_data
from src.services.action_tracking_service import (
    ACTION_STATUS_OPTIONS,
    action_detail_view,
    action_filter_options,
    action_owner_queue,
    action_update_view,
    apply_action_tracking_updates,
    enrich_action_tracking,
    filter_action_tracking,
    get_action_tracking_history,
    summarize_action_tracking,
    summarize_action_tracking_history,
    update_action_tracking_records,
)


st.set_page_config(page_title="조치 추적", page_icon="SCM", layout="wide")

v2_data = load_v2_scm_data()
updated_actions = apply_action_tracking_updates(v2_data.actions)
actions = enrich_action_tracking(updated_actions, v2_data.issues)

render_page_shell(
    "조치 추적",
    "이슈별 조치 담당자, SLA 준수, 에스컬레이션, 회의 필요 여부와 다음 조치를 추적합니다.",
    active="예외 관리",
)

if actions.empty:
    st.warning("조치 추적에 사용할 v2 조치 데이터가 없습니다.")
    st.stop()

st.success(f"v2 조치 추적 데이터 연결: 조치 {len(v2_data.actions):,}행 | 이슈 연결 {len(v2_data.issues):,}행")

f1, f2, f3 = st.columns(3)
owner_dept = f1.selectbox("담당부서", action_filter_options(actions, "담당부서"))
owner = f2.selectbox("담당자", action_filter_options(actions, "담당자"))
action_type = f3.selectbox("조치유형", action_filter_options(actions, "조치유형"))
f4, f5, f6, f7 = st.columns(4)
action_status = f4.selectbox("조치상태", action_filter_options(actions, "조치상태"))
sla_status = f5.selectbox("SLA 상태", action_filter_options(actions, "SLA상태"))
escalation = f6.selectbox("에스컬레이션", ["전체", "Y", "N"])
meeting = f7.selectbox("회의 필요", ["전체", "Y", "N"])

filtered = filter_action_tracking(
    actions,
    owner_dept=owner_dept,
    owner=owner,
    action_type=action_type,
    action_status=action_status,
    sla_status=sla_status,
    escalation=escalation,
    meeting=meeting,
)
summary = summarize_action_tracking(filtered)

st.subheader("조치 추적 핵심 KPI")
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("전체 조치", f"{summary['total']:,}건")
c2.metric("오픈 조치", f"{summary['open']:,}건")
c3.metric("SLA 미준수", f"{summary['sla_miss']:,}건")
c4.metric("에스컬레이션", f"{summary['escalation']:,}건")
c5.metric("회의 필요", f"{summary['meeting']:,}건")
c6.metric("평균 진척률", f"{summary['avg_progress']:.1f}%")
st.metric("연계 영향금액", f"{summary['impact_amount']:,.0f}")

left, right = st.columns([1, 1])
with left:
    st.subheader("조치상태 및 SLA 분포")
    st.plotly_chart(action_status_chart(filtered), width="stretch")
with right:
    st.subheader("시작주별 조치 및 진척률")
    st.plotly_chart(action_progress_timeline_chart(filtered), width="stretch")

owner_queue = action_owner_queue(filtered)
queue_left, queue_right = st.columns([1, 1])
with queue_left:
    st.subheader("담당자별 조치 큐")
    if owner_queue.empty:
        st.info("현재 조건의 오픈 조치가 없습니다.")
    else:
        st.plotly_chart(action_owner_workload_chart(owner_queue), width="stretch")
with queue_right:
    st.subheader("담당자 큐 상세")
    st.dataframe(owner_queue, width="stretch", hide_index=True)

st.subheader("조치 상세 및 다음 액션")
st.dataframe(action_detail_view(filtered), width="stretch", hide_index=True)

st.subheader("운영 상태 변경")
st.caption("필터링된 조치의 상태, 진척률, 다음조치를 저장합니다. 저장값은 v2 원본 위에 운영 오버레이로 반영됩니다.")
update_rows = action_update_view(filtered)
if update_rows.empty:
    st.info("현재 조건에서 변경할 조치가 없습니다.")
else:
    edited_updates = st.data_editor(
        update_rows,
        key="action_tracking_state_editor",
        width="stretch",
        hide_index=True,
        disabled=["조치ID", "이슈ID", "담당부서", "담당자", "조치유형", "SLA상태", "목표일", "우선순위점수"],
        column_config={
            "조치ID": st.column_config.TextColumn("조치 ID", width="small"),
            "조치상태": st.column_config.SelectboxColumn("조치상태", options=ACTION_STATUS_OPTIONS, required=True),
            "진척률": st.column_config.NumberColumn("진척률", min_value=0, max_value=100, step=5, format="%d%%"),
            "다음조치": st.column_config.TextColumn("다음조치", width="large"),
        },
    )
    editor_left, editor_right = st.columns([1, 2])
    actor = editor_left.text_input("변경자", value="SCM 운영", key="action_tracking_actor")
    memo = editor_right.text_input("변경 메모", placeholder="상태 변경 사유 또는 후속 확인 사항", key="action_tracking_memo")
    if st.button("조치 상태 저장", key="action_tracking_save", type="primary"):
        lookup = {str(row.get("조치ID", "")): row for row in actions.to_dict("records")}
        history_entries = update_action_tracking_records(
            edited_updates.to_dict("records"),
            actor=actor,
            memo=memo,
            action_lookup=lookup,
        )
        if history_entries:
            st.success(f"조치 상태를 저장하고 이력 {len(history_entries):,}건을 남겼습니다.")
        else:
            st.info("변경된 조치가 없어 새 이력은 남기지 않았습니다.")
        st.rerun()

st.subheader("조치 변경 이력")
history = get_action_tracking_history()
history_summary = summarize_action_tracking_history(history)
h1, h2, h3, h4 = st.columns(4)
h1.metric("상태 변경 이력", f"{history_summary['changes']:,}건")
h2.metric("완료 처리", f"{history_summary['completed']:,}건")
h3.metric("Blocked 전환", f"{history_summary['blocked']:,}건")
h4.metric("진척률 변경", f"{history_summary['progress_updates']:,}건")
if history:
    st.dataframe(
        [
            {
                "변경시각": item.get("changed_at", ""),
                "조치 ID": item.get("action_id", ""),
                "이슈 ID": item.get("issue_id", ""),
                "담당": item.get("owner", ""),
                "조치유형": item.get("action_type", ""),
                "상태": f"{item.get('previous_status', '')} → {item.get('next_status', '')}",
                "진척률": f"{item.get('previous_progress', '')} → {item.get('next_progress', '')}",
                "다음조치": item.get("next_next_action", ""),
                "변경자": item.get("actor", ""),
                "메모": item.get("memo", ""),
            }
            for item in history[:30]
        ],
        width="stretch",
        hide_index=True,
    )
else:
    st.info("아직 저장된 조치 변경 이력이 없습니다.")

with st.expander("운영 기준"):
    st.markdown(
        """
        - `SLA 미준수`는 오픈 상태이면서 `SLA준수여부 = N`인 조치를 우선 표시합니다.
        - `에스컬레이션`과 `회의 필요`는 담당자 큐의 우선순위를 높이는 실행관리 신호로 사용합니다.
        - 저장된 조치 상태, 진척률, 다음조치는 원본 v2 데이터 위에 운영 오버레이로 적용됩니다.
        - 이 화면은 이슈 보드의 사건 단위 분석 이후, 실제 담당자 follow-up을 관리하는 보조 화면입니다.
        """
    )
