import streamlit as st


def render_scm_menu_groups() -> None:
    groups = [
        {
            "title": "SCM 관제",
            "badge": "Control",
            "desc": "수요, 공급, 재고, 구매 리스크와 조치 현황을 하나의 흐름으로 확인합니다.",
            "items": ["관제 종합", "SCM 이슈/리스크", "조치 추적", "운영 감사 로그"],
        },
        {
            "title": "수요계획",
            "badge": "Demand",
            "desc": "고객예측, 영업예측, 실제 주문의 차이와 예측 품질을 분석합니다.",
            "items": ["수요예측 분석", "고객예측 변동", "예측오차/편향"],
        },
        {
            "title": "공급계획",
            "badge": "Supply",
            "desc": "MPS 계획 안정성, 계획 대비 실적, 변경 이력을 추적합니다.",
            "items": ["MPS 계획 모니터링", "MPS 변동 이력", "적기 생산/출고"],
        },
        {
            "title": "재고/출고",
            "badge": "Fulfillment",
            "desc": "가용재고, 안전재고 충족, 부족위험, 출고 지연 현황을 운영 관점에서 봅니다.",
            "items": ["재고 KPI 요약", "납기 준수율", "출고 지연 현황"],
        },
        {
            "title": "구매/전략 확장",
            "badge": "Next",
            "desc": "구매 관제, 공급사 성과, 전략과제 포트폴리오를 다음 단계에서 확장합니다.",
            "items": ["구매 관제", "전략과제 현황", "공급/자재 리스크"],
        },
        {
            "title": "연계 포털",
            "badge": "Linked",
            "desc": "MES 생산 실행과 QMS 품질 이슈를 SCM 의사결정에 연결합니다.",
            "items": ["MES 생산 실행 현황", "QMS 품질 이슈 현황", "관리자 설정"],
        },
    ]

    html = ['<div class="menu-group-grid">']
    for group in groups:
        links = "".join(f'<div class="menu-link"><span>{item}</span><span>→</span></div>' for item in group["items"])
        html.append(
            f'<div class="menu-group-card">'
            f'<div class="menu-group-head">'
            f'<div class="menu-group-title">{group["title"]}</div>'
            f'<div class="menu-group-badge">{group["badge"]}</div>'
            f"</div>"
            f'<div class="menu-group-desc">{group["desc"]}</div>'
            f"{links}"
            f"</div>"
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)
