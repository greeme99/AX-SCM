import streamlit as st

from src.components.layout import render_page_shell
from src.services.action_tracking_service import get_action_tracking_history
from src.services.audit_log_service import (
    audit_filter_options,
    audit_log_download_frame,
    build_audit_log,
    filter_audit_log,
    summarize_audit_log,
)
from src.services.supply_exception_state_service import get_supply_exception_history


st.set_page_config(page_title="운영 감사 로그", page_icon="SCM", layout="wide")


action_history = get_action_tracking_history()
supply_history = get_supply_exception_history()
audit_log = build_audit_log(action_history, supply_history)

render_page_shell(
    "운영 감사 로그",
    "예외와 조치 상태 변경 이력을 통합해 누가, 언제, 무엇을 변경했는지 추적합니다.",
    active="SCM 관제",
)

summary = summarize_audit_log(audit_log)
st.subheader("감사 로그 요약")
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("전체 변경", f"{summary['total']:,}건")
c2.metric("최근 24시간", f"{summary['last_24h']:,}건")
c3.metric("완료 전환", f"{summary['completed']:,}건")
c4.metric("Blocked 전환", f"{summary['blocked']:,}건")
c5.metric("변경자", f"{summary['actors']:,}명")
c6.metric("조치/예외", f"{summary['action_changes']:,}/{summary['exception_changes']:,}")

st.subheader("감사 로그 필터")
f1, f2, f3, f4 = st.columns([1, 1, 1, 1.4])
source_type = f1.selectbox("구분", audit_filter_options(audit_log, "구분"))
actor = f2.selectbox("변경자", audit_filter_options(audit_log, "변경자"))
next_status = f3.selectbox("변경상태", audit_filter_options(audit_log, "변경상태"))
keyword = f4.text_input("검색", placeholder="대상, 메모, 조치, 이슈ID 검색")

filtered = filter_audit_log(
    audit_log,
    source_type=source_type,
    actor=actor,
    next_status=next_status,
    keyword=keyword,
)
filtered_download = audit_log_download_frame(filtered)

left, right = st.columns([1, 1])
with left:
    st.metric("필터 결과", f"{len(filtered):,}건")
with right:
    st.download_button(
        "감사 로그 CSV 다운로드",
        data=filtered_download.to_csv(index=False).encode("utf-8-sig"),
        file_name="scm_operational_audit_log.csv",
        mime="text/csv",
        disabled=filtered_download.empty,
        type="primary",
    )

st.subheader("감사 로그 상세")
if filtered.empty:
    st.info("현재 조건에 해당하는 감사 로그가 없습니다.")
else:
    st.dataframe(filtered_download, width="stretch", hide_index=True)

with st.expander("운영 기준"):
    st.markdown(
        """
        - `조치` 이력은 조치 추적 화면에서 저장한 조치상태, 진척률, 다음조치 변경을 기록합니다.
        - `공급계획 예외` 이력은 예외 관리 화면에서 저장한 예외 상태 변경을 기록합니다.
        - CSV 파일은 운영 회의, SLA 리뷰, 변경 감사 자료로 사용할 수 있습니다.
        """
    )
