# SCM Portal

Streamlit 기반 SCM Control Tower입니다. 현재 단계는 중급 운영형 단일 앱으로, 샘플 CSV/업로드 데이터 기반으로 수요계획, 공급계획, 재고/출고, KPI, 예외 경보, 관리자 기준값 설정을 확인합니다.

## 실행 방법

```bash
cd scm-portal
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py --server.port 8502
```

## 테스트 방법

```bash
cd scm-portal
source .venv/bin/activate
python -m unittest discover -s tests -v
```

현단계 화면 활용 방법과 수동 테스트 시나리오는
`../Docs/12_scm-control-tower-user-guide-and-test-scenarios.md`를 참고합니다.

## 데이터 업로드

- 사이드바의 `통합 CSV 업로드`에서 운영 통합 데이터를 올립니다.
- 업로드 파일이 없으면 `sample data/통합업로드.csv`가 자동 적용됩니다.
- `통합 CSV 템플릿 다운로드`로 필수/선택 컬럼 예시 파일을 받을 수 있습니다.
- `수요예측 분석` 화면에서는 고객예측, 영업예측, 실제주문 CSV를 각각 업로드하거나 템플릿을 받을 수 있습니다.
- 업로드 후 스키마 상태, 원본 행 수, 필터 후 행 수, 검증 오류가 카드로 표시됩니다.

## 포함 화면

- 운영 개요
- 수요예측 분석
- 고객예측 변동
- 예측오차/편향
- MPS 계획 모니터링
- MPS 변동 이력
- 적기 생산/출고
- 재고 회전율
- 납기 준수율
- 출고 지연 현황
- KPI 추적
- 예외 관리
- 관리자 설정

## 중급 범위

- 샘플 CSV 및 업로드 데이터 기반
- 제품/고객사/기간 필터
- Plotly 차트
- KPI 카드
- 예외 경보
- 관리자 임계값 설정 및 JSON 저장
- 업로드 템플릿 다운로드 및 스키마 상태 카드
- 예외 분류/우선순위/조치 상태 기반 처리 큐
- 핵심 계산/스키마/설정/페이지 smoke test

MES/QMS 실시간 연계, 로그인, DB/API 분리, AI 예측 모델, 알림 워크플로우는 다음 단계에서 확장합니다.
