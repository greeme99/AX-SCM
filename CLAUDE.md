# CLAUDE.md (AX-SCM)

이 프로젝트의 스택별 규칙. 상위 워크스페이스 CLAUDE.md와 하위 Agent CLAUDE.md가 자동 병합됨.

## 스택
- Python 3 + Streamlit
- SCM Control Tower 기능을 위한 데이터 분석/대시보드

## 폴더 규칙
- Streamlit 앱 루트: `./`
- 도메인/비즈니스 로직: 도메인별 모듈 분리
- 데이터 및 문서: `sample data/`, `Docs/`

## 코딩 규칙
- Python: 가상환경(`.venv`) 사용 필수.
- Streamlit: UI 변경 시 재시작하지 않고 rerun 활용 가능토록 상태(state) 관리 고려.
- 환경변수 관리 시 Streamlit secrets 또는 `.env` 활용.

## 도메인 목록
- demand-planning → domains/demand-planning/context.md
- supply-planning → domains/supply-planning/context.md
- kpi-tracking → domains/kpi-tracking/context.md
- purchase-control → domains/purchase-control/context.md

---
편집 가이드. 이 파일은 프로젝트 소유. Agent 지침은 `agents/`에, 도메인 정의는 `domains/`에 위치.
