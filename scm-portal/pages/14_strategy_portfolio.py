import streamlit as st

from src.components.charts import strategy_impact_chart, strategy_progress_chart
from src.components.layout import render_page_shell
from src.data.v2_source import load_v2_scm_data
from src.services.strategy_service import build_strategy_portfolio, strategy_milestone_rows, summarize_strategy_portfolio


st.set_page_config(page_title="전략과제 현황", page_icon="SCM", layout="wide")

v2_data = load_v2_scm_data()
portfolio = build_strategy_portfolio(v2_data)
summary = summarize_strategy_portfolio(portfolio)

render_page_shell(
    "전략과제 현황",
    "수요·공급·재고·구매·실행관리 이슈를 전략과제 포트폴리오로 묶어 진행률과 효과를 추적합니다.",
    active="전략과제",
)

if portfolio.empty:
    st.warning("전략과제 산출에 사용할 v2 이슈/조치 데이터가 없습니다.")
    st.stop()

st.success(
    "전략과제 포트폴리오 자동 구성: "
    f"과제 {summary['total']:,}건 | 오픈 조치 {summary['open_actions']:,}건 | 총 영향금액 {summary['impact_amount']:,.0f}"
)

st.subheader("전략과제 핵심 현황")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("전략과제", f"{summary['total']:,}건")
c2.metric("지연/위험", f"{summary['delayed']:,}건")
c3.metric("Critical 연계", f"{summary['at_risk']:,}건")
c4.metric("평균 진척률", f"{summary['avg_progress']:.1f}%")
c5.metric("영향금액", f"{summary['impact_amount']:,.0f}")

left, right = st.columns([1, 1])
with left:
    st.subheader("과제별 진행률")
    st.plotly_chart(strategy_progress_chart(portfolio), width="stretch")
with right:
    st.subheader("영향금액 및 우선순위")
    st.plotly_chart(strategy_impact_chart(portfolio), width="stretch")

st.subheader("전략과제 포트폴리오")
portfolio_view = portfolio[
    [
        "과제ID",
        "전략과제",
        "영역",
        "담당부서",
        "상태",
        "목표지표",
        "관련이슈",
        "Critical이슈",
        "오픈조치",
        "진척률",
        "효과실현률",
        "영향금액",
        "기대효과",
        "우선순위점수",
    ]
]
st.dataframe(portfolio_view, width="stretch", hide_index=True)

milestone_col, decision_col = st.columns([1.2, 1])
with milestone_col:
    st.subheader("일정/마일스톤")
    st.dataframe(strategy_milestone_rows(portfolio), width="stretch", hide_index=True)
with decision_col:
    st.subheader("의사결정 필요사항")
    decision_rows = portfolio[portfolio["상태"].isin(["위험", "지연"])][
        ["과제ID", "전략과제", "담당부서", "상태", "목표지표", "우선순위점수"]
    ].copy()
    decision_rows["필요 의사결정"] = decision_rows["상태"].map(
        {
            "위험": "임원 에스컬레이션 및 자원 재배정",
            "지연": "담당부서 실행계획 재확인",
        }
    )
    st.dataframe(decision_rows, width="stretch", hide_index=True)

with st.expander("구성 기준"):
    st.markdown(
        """
        - 현재 워크북에 전략과제 전용 시트가 없으므로, v2 이슈/조치/재고/구매 데이터를 기반으로 과제를 자동 산출합니다.
        - 실제 운영 단계에서는 전략과제 마스터 시트를 추가해 목표, 예산, 책임자, 일정, 효과를 직접 관리할 수 있습니다.
        - 이번 화면은 그 마스터 데이터가 들어와도 유지 가능한 포트폴리오/마일스톤 구조로 설계했습니다.
        """
    )
