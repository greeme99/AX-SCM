# SCM Portal 단계별 개발 가이드

이 문서는 `●코덱스로 Scm Portal 웹페이지를 개발 가이드.md`를 출발점으로, 제공된 기획/화면/구조/MVP/수준별 가이드 문서를 통합해 만든 실행 가이드다. 전역 `/Users/greeme/Codex/AGENTS.md`의 방향에 맞춰 작게 시작하고, 검증하고, 재사용 가능한 구조를 남기는 방식으로 SCM Portal을 단계적으로 확장한다.

## 1. 개발 목표

SCM Portal은 전자제품 제조/OEM/ODM 환경에서 고객 구매예측, 영업 수요예측, 실제 주문, MPS 계획, 생산/출고 실적의 차이를 한 화면에서 판단할 수 있게 하는 의사결정 지원 웹앱이다.

핵심 목표는 다음 4가지다.

- 고객 구매예측과 영업 수요예측의 변동을 빠르게 파악한다.
- 실제 주문이 예측 대비 얼마나 벗어났는지 확인한다.
- MPS 계획과 실제 생산/출고의 차이 및 변동율을 추적한다.
- 예측 정확도, MPS 변동율, 적기 출고율, 재고 회전율, Bullwhip 계수를 예외 중심으로 관리한다.

운영 원칙은 모든 단계에서 유지한다.

- 5초 안에 핵심 상태를 파악할 수 있어야 한다.
- 3클릭 안에 상세 원인으로 내려갈 수 있어야 한다.
- 예외와 경보를 정상 데이터보다 먼저 노출한다.
- 경영진, 수요계획자, 생산계획자, SCM 운영자의 화면 목적을 분리한다.

## 2. 문서 분석 요약

제공 문서는 크게 6개 묶음으로 정리된다.

| 문서 묶음 | 반영 내용 |
| --- | --- |
| 프로젝트/역할/KPI 문서 | 목적, 사용자 역할, KPI, 임계값, 화면 우선순위 |
| Streamlit/MVP 문서 | 멀티페이지 구조, 더미 데이터, Plotly 차트, 예외 목록 |
| 화면 설계 문서 | 운영 개요, 수요예측, MPS, KPI, 예외 관리, 관리자 화면 |
| 차트 선택 문서 | KPI별 차트 매핑, 색상 규칙, 피해야 할 차트 |
| 수준별 개발 가이드 | 초급, 중급, 중상급, 상급으로 확장되는 개발 범위 |
| 운영/고급 설계 문서 | API, 데이터 플로우, Kafka, FastAPI, MLOps, 모니터링, 보안 |

PDF 파일은 동일 이름의 Markdown 문서와 내용이 중복되는 설계 자료로 보고, Markdown 원본을 우선 기준으로 삼는다. `package.json`의 Firebase 의존성은 당장 MVP의 필수 요소가 아니므로 상급 단계의 인증/호스팅 후보로만 보류한다. `Docker Basic 설정.terminal`은 개발 산출물이 아니라 터미널 프로필 설정 파일로 분류한다.

## 3. AGENTS.md 기준 개발 방식

전역 `AGENTS.md`의 핵심은 Codex를 일회성 코드 생성기가 아니라 개선되는 엔지니어링 에이전트로 운용하는 것이다. SCM Portal 개발에서는 다음 규칙을 적용한다.

1. Orient: 작업 시작 전 관련 문서, 기존 코드, 메모리, 스킬을 확인한다.
2. Act: 한 번에 큰 시스템을 만들지 않고, 가장 작은 실행 가능한 단위부터 구현한다.
3. Verify: 실행, 테스트, 화면 확인, 데이터 검증 중 해당 단계에 맞는 검증을 반드시 한다.
4. Reflect: 재사용 가능한 규칙, 프로젝트 사실, 반복 절차가 생기면 메모리나 스킬로 남긴다.
5. Curate: 임시 메모가 아니라 다음 작업에 실제로 도움이 되는 내용만 보존한다.

이 가이드의 각 단계는 `산출물`, `구현 범위`, `검증 기준`, `다음 확장 포인트`를 함께 가진다.

## 4. 확장 가능한 기본 구조

처음부터 상급 아키텍처를 모두 만들지는 않는다. 하지만 파일 구조는 중급 이상으로 확장될 수 있게 잡는다.

```text
scm-portal/
├── app.py
├── pages/
│   ├── 01_home.py
│   ├── 02_demand_forecast.py
│   ├── 03_mps_monitoring.py
│   ├── 04_mes_monitoring.py
│   ├── 05_qms_monitoring.py
│   ├── 06_kpi_tracking.py
│   ├── 07_exceptions.py
│   └── 99_admin.py
├── src/
│   ├── components/
│   │   ├── kpi_card.py
│   │   ├── charts.py
│   │   ├── filters.py
│   │   └── alerts.py
│   ├── data/
│   │   ├── mock_data.py
│   │   ├── loaders.py
│   │   ├── transforms.py
│   │   └── schemas.py
│   ├── services/
│   │   ├── kpi_service.py
│   │   ├── alert_service.py
│   │   └── api_client.py
│   ├── domain/
│   │   ├── demand.py
│   │   ├── mps.py
│   │   └── exceptions.py
│   └── utils/
│       ├── constants.py
│       └── cache.py
├── tests/
├── docs/
├── .streamlit/
│   └── config.toml
├── requirements.txt
└── README.md
```

MVP에서는 `domain/`, `tests/`, `services/api_client.py` 일부가 비어 있어도 된다. 중요한 것은 나중에 실제 API, DB, 모델, 권한을 추가할 때 기존 화면 코드를 크게 뜯어고치지 않도록 경계를 미리 나누는 것이다.

## 5. 단계별 개발 로드맵

### 5.1 초급 단계: 실행 가능한 Streamlit MVP

목표는 `실행 가능한 최소 버전(MVP) 코드.md` 수준의 앱을 실제로 실행하는 것이다. 더미 데이터 기반으로 운영 개요, 수요예측, MPS, KPI, 예외 관리 화면을 만든다.

구현 범위:

- `app.py` 진입점
- `pages/01_home.py`
- `pages/02_demand_forecast.py`
- `pages/03_mps_monitoring.py`
- `pages/06_kpi_tracking.py`
- `pages/07_exceptions.py`
- 더미 데이터 생성 함수
- KPI 카드 4개
- Plotly 기반 수요예측 차트, MPS 차트, KPI 추이 차트
- MES Portal, QMS Portal 링크 자리
- 예외 목록 표시

제외 범위:

- 로그인/권한
- 실제 ERP/MES/QMS/SCM 데이터 연동
- DB 저장
- AI 예측 모델
- 알림 워크플로우
- Docker/Kubernetes

검증 기준:

- `streamlit run app.py`로 앱이 실행된다.
- 모든 페이지가 사이드바 또는 Streamlit pages 메뉴에서 열린다.
- 더미 데이터가 매번 생성되어도 차트가 깨지지 않는다.
- KPI 카드와 예외 목록이 5초 안에 이해된다.

권장 작업 순서:

1. 프로젝트 폴더와 `requirements.txt`를 만든다.
2. `src/data/mock_data.py`에서 더미 데이터를 만든다.
3. `src/services/kpi_service.py`에서 KPI 요약값을 계산하거나 반환한다.
4. `src/components/charts.py`에 Plotly 차트 함수를 둔다.
5. 홈 화면에 KPI 카드와 핵심 차트를 배치한다.
6. 수요예측, MPS, KPI, 예외 페이지를 분리한다.
7. 실행 후 화면과 오류를 확인한다.

### 5.2 중급 단계: 운영형 단일 앱

목표는 더미 데이터 앱을 실제 운영 데이터에 가까운 구조로 바꾸는 것이다. 아직 마이크로서비스는 필요 없고, Streamlit 앱 내부에서 데이터 로딩, 변환, 캐시, 테스트를 정리한다.

구현 범위:

- CSV/Excel 업로드 또는 로컬 샘플 데이터 로딩
- 제품, 고객사, 기간 필터
- KPI 계산식 모듈화
- `@st.cache_data` 기반 데이터 캐시
- 예외 임계값 설정
- 관리자 화면 `99_admin.py`
- 기본 테스트 추가
- Dockerfile 또는 Docker Compose 선택 적용

핵심 KPI 계산:

| KPI | 초급 표현 | 중급 계산 방향 |
| --- | --- | --- |
| 예측 정확도 | 고정 값 | `1 - abs(actual - forecast) / actual` |
| 예측 편향 | 차트만 표시 | `sum(forecast - actual) / sum(actual)` |
| MPS 변동율 | 고정 값 | `abs(current_mps - previous_mps) / previous_mps` |
| 적기 출고율 | 고정 값 | `on_time_shipments / total_shipments` |
| 재고 회전율 | 고정 값 | `COGS / average_inventory` |
| Bullwhip 계수 | 예외 메시지 | `var(order) / var(demand)` |

검증 기준:

- 샘플 파일을 바꿔도 화면이 유지된다.
- KPI 계산식이 테스트로 검증된다.
- 필터 변경 시 모든 차트와 KPI가 일관되게 갱신된다.
- 예외 임계값을 바꾸면 경보 결과가 바뀐다.

### 5.3 중상급 단계: API/DB/실시간 구조

목표는 Streamlit 화면과 데이터/비즈니스 로직을 분리하는 것이다. FastAPI, PostgreSQL 또는 TimescaleDB, Redis, 백그라운드 ETL을 도입할 수 있다.

구현 범위:

- FastAPI API 레이어
- `/api/v1/kpi/summary`
- `/api/v1/demand/forecast-vs-actual`
- `/api/v1/mps/recent-changes`
- `/api/v1/alerts/unread`
- PostgreSQL/TimescaleDB 스키마
- ETL 또는 스케줄러
- API 클라이언트 모듈
- 구조화 로깅
- CI 테스트

권장 데이터 플로우:

```text
ERP/MES/QMS/Excel
→ ETL/검증
→ PostgreSQL 또는 TimescaleDB
→ FastAPI
→ Streamlit Dashboard
→ 사용자 필터/드릴다운
```

검증 기준:

- Streamlit은 API를 통해 데이터를 읽는다.
- API 응답 스키마가 문서화되어 있다.
- DB 장애 또는 API 장애 시 사용자에게 오류 메시지를 표시한다.
- 최소 단위 테스트와 API 테스트가 CI에서 실행된다.

### 5.4 상급 단계: 이벤트 기반 Control Tower

목표는 SCM Portal을 리포트 앱이 아니라 실시간 의사결정 도구로 확장하는 것이다. 이벤트, 모델 운영, 권한, 감사 로그, 알림, 관찰 가능성을 포함한다.

구현 범위:

- 도메인 이벤트 정의: `ForecastRevised`, `OrderPlaced`, `MPSChanged`, `ShipmentDelayed`, `InventoryLow`, `BullwhipDetected`
- Kafka 또는 메시지 큐 기반 이벤트 처리
- 실시간 예외 탐지
- 예측 모델 학습/서빙 분리
- MLflow 또는 모델 레지스트리
- 모델 성능 및 드리프트 모니터링
- RBAC 권한 관리
- 감사 로그
- Slack/Email/SMS 알림
- Grafana/ELK/분산 추적

상급 단계의 판단 규칙:

- 예측 정확도 80% 미만이면 Warning.
- MPS 변동율 15% 초과면 Warning.
- 적기 출고율 95% 미만이면 Warning.
- Bullwhip 계수 2.0 초과면 Critical 후보.
- 주요 고객/ABC A등급 제품의 예외는 우선순위를 높인다.

검증 기준:

- 이벤트 발생부터 화면 경보까지 지연 시간이 측정된다.
- 모델 버전별 예측 정확도를 추적한다.
- 권한 없는 사용자는 민감 화면에 접근할 수 없다.
- 장애 발생 시 롤백 또는 우회 절차가 있다.

## 6. 화면 설계 기준

MVP 화면은 운영 대시보드 한 장을 중심으로 시작하고, 단계가 올라갈수록 화면을 분리한다.

| 화면 | 목적 | 주요 요소 |
| --- | --- | --- |
| 운영 개요 | 전체 상태 파악 | KPI 카드, 예외 요약, 수요/MPS 핵심 차트 |
| 수요예측 분석 | 예측 품질 분석 | 고객예측, 영업예측, 실제주문, 정확도, 편향 |
| MPS 모니터링 | 계획 안정성 확인 | MPS 계획/실적, 변동율, 변경 이력 |
| MES 모니터링 | 생산 실행 연결 | 외부 MES 링크, 생산/지연 요약 |
| QMS 모니터링 | 품질 영향 연결 | 외부 QMS 링크, 품질 이슈 요약 |
| KPI 추적 | 전략 지표 추이 | KPI 트렌드, 목표선, 기간 비교 |
| 예외 관리 | 조치 중심 운영 | Critical/Warning 목록, 원인, 권장 조치 |
| 관리자 | 기준정보 관리 | 임계값, 링크, 데이터 소스, 사용자 설정 |

색상은 문서에서 제안한 팔레트를 유지한다.

| 의미 | 색상 |
| --- | --- |
| 성공/양호 | `#10B981` |
| 경고/주의 | `#F59E0B` |
| 위험/경보 | `#EF4444` |
| 정보 | `#3B82F6` |
| 중립 | `#6B7280` |

## 7. 차트 선택 기준

| KPI/분석 | 권장 차트 | MVP 적용 |
| --- | --- | --- |
| 예측 vs 실제 | 선 그래프 | 고객예측, 영업예측, 실제주문 |
| 예측 정확도 | 선 그래프, 히트맵 | 선 그래프 먼저 |
| 예측 편향 | 면적 그래프 | 중급부터 |
| MPS 계획 vs 실제 | 막대 + 선 또는 그룹 막대 | 그룹 막대 먼저 |
| MPS 변동율 | 막대 + 추세선 | 중급부터 |
| Bullwhip 계수 | 다중 선, 경보 카드 | MVP는 예외 카드 |
| 적기 출고율 | 게이지, 추세선 | KPI 카드 먼저 |
| 재고 회전율 | 선 그래프, 막대 | KPI 카드 먼저 |

피해야 할 방식:

- KPI가 많은데 파이 차트를 남발하지 않는다.
- 빨강/노랑/초록의 의미를 화면마다 바꾸지 않는다.
- 장식용 차트보다 의사결정에 필요한 차트를 우선한다.
- 필터가 화면마다 다른 위치에 흩어지지 않게 한다.

## 8. MVP 구현 계획

첫 프로토타입은 다음 범위로 고정한다.

### 8.1 1차 산출물

```text
scm-portal/
├── app.py
├── pages/
│   ├── 01_home.py
│   ├── 02_demand_forecast.py
│   ├── 03_mps_monitoring.py
│   ├── 06_kpi_tracking.py
│   └── 07_exceptions.py
├── src/
│   ├── data/
│   │   └── mock_data.py
│   ├── components/
│   │   └── charts.py
│   ├── services/
│   │   ├── kpi_service.py
│   │   └── alert_service.py
│   └── utils/
│       └── constants.py
└── requirements.txt
```

### 8.2 1차 requirements

```txt
streamlit
streamlit-autorefresh
pandas
numpy
plotly
```

### 8.3 1차 화면 순서

1. 홈: KPI 카드 4개, 주요 예외 3개, 핵심 설명
2. 수요예측: 고객예측/영업예측/실제주문 선 그래프
3. MPS: MPS 계획/실제 그룹 막대 그래프
4. KPI: 실제주문/MPS 실적 추이
5. 예외: Critical/Warning 목록

### 8.4 1차 완료 조건

- 모든 파일이 실행 가능한 Python 코드다.
- 더미 데이터만으로 앱을 시연할 수 있다.
- 차트와 KPI가 같은 데이터 기준을 사용한다.
- 예외 메시지가 KPI 임계값과 연결될 준비가 되어 있다.
- README에 실행 방법이 있다.

## 9. Codex 작업 프롬프트 순서

Codex에 한 번에 모든 것을 요청하지 말고 아래 순서로 진행한다.

1. "제공 문서를 기준으로 SCM Portal Streamlit MVP 폴더 구조를 만들어줘."
2. "`실행 가능한 최소 버전(MVP) 코드.md` 수준으로 더미 데이터 기반 앱을 구현해줘."
3. "KPI 카드, 차트, 예외 목록을 `src/components`, `src/services`, `src/data`로 분리해줘."
4. "수요예측, MPS, KPI, 예외 페이지를 Streamlit multipage 구조로 정리해줘."
5. "KPI 계산식을 더미 데이터 기반 실제 계산으로 바꿔줘."
6. "필터를 전 화면 공통으로 적용하고 캐시를 추가해줘."
7. "샘플 CSV 업로드 기능을 추가하고 데이터 스키마 검증을 넣어줘."
8. "FastAPI와 DB 연동을 위한 중급 구조로 확장 계획을 작성해줘."

각 작업 뒤에는 반드시 실행 또는 테스트 결과를 확인한다.

## 10. 검증 체크리스트

초급 MVP:

- [ ] `streamlit run app.py` 실행 성공
- [ ] 홈/수요예측/MPS/KPI/예외 페이지 이동 성공
- [ ] Plotly 차트 렌더링 성공
- [ ] KPI 카드 4개 표시
- [ ] 예외 목록 표시
- [ ] MES/QMS 링크 자리 표시

중급 운영형 앱:

- [ ] 샘플 CSV 또는 Excel 로딩
- [ ] 제품/고객사/기간 필터 적용
- [ ] KPI 계산식 테스트
- [ ] 캐시 적용
- [ ] 에러 메시지 처리
- [ ] Docker 실행 가능

중상급 API/DB:

- [ ] API 엔드포인트 문서화
- [ ] DB 스키마 적용
- [ ] Streamlit API 클라이언트 분리
- [ ] API 실패 시 UI fallback
- [ ] CI에서 테스트 실행

상급 Control Tower:

- [ ] 이벤트 정의
- [ ] 실시간 예외 탐지
- [ ] 모델 버전 관리
- [ ] 권한/RBAC
- [ ] 감사 로그
- [ ] 알림 채널
- [ ] 운영 모니터링

## 11. 추천 실행 순서

가장 안전한 첫 개발 순서는 다음이다.

1. 현재 `Docs/`를 기준 문서로 두고 `scm-portal/` 앱 폴더를 새로 만든다.
2. 초급 MVP 구조만 먼저 생성한다.
3. 더미 데이터 기반으로 모든 화면을 연결한다.
4. 앱을 실행해 화면 흐름을 확인한다.
5. KPI 계산식을 실제 계산 함수로 바꾼다.
6. 공통 필터와 캐시를 추가한다.
7. 샘플 CSV/Excel을 받아 데이터 스키마를 고정한다.
8. FastAPI/DB 연동은 MVP 검증 후 중급 단계에서 분리한다.

처음부터 Kafka, MLOps, Kubernetes를 넣지 않는다. 이들은 상급 설계에는 필요하지만, MVP의 핵심 가치는 "수요예측 변동 → MPS 영향 → 예외 경보" 흐름을 빠르게 보여주는 데 있다.

## 12. 최종 방향

SCM Portal은 다음 순서로 성장시키는 것이 좋다.

```text
더미 데이터 Streamlit MVP
→ 샘플 파일 기반 운영형 Streamlit 앱
→ API/DB 분리형 SCM 대시보드
→ 이벤트 기반 SCM Control Tower
→ 예측/재계획/알림 자동화 플랫폼
```

이 구조를 따르면 초급 단계에서는 바로 실행되는 프로토타입을 얻고, 중급 이후에는 같은 화면과 도메인 구조를 유지한 채 데이터 연동, 예측 모델, 운영 자동화, 권한/감사 체계를 단계적으로 확장할 수 있다.
