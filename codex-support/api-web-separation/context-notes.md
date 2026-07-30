# SCM API·웹 분리 전환 컨텍스트 노트

## 2026-07-31

- 사용자는 SCM을 Streamlit 방식에서 API와 화면이 분리된 다른 업무 시스템과 동일한 운영 방식으로 통합하도록 승인했다.
- 05 통합개발계획서 §3.3은 Frontend를 Next.js·React·TypeScript, Backend를 NestJS·Prisma·PostgreSQL로 정의한다. Streamlit은 프로토타입에 한정한다.
- SCM Owner 데이터는 수요예측과 S&OP·공급계획이다. 구매관제와 KPI는 ERP·WMS·PP/MRP·EIS 데이터를 소비한 파생 뷰이며 원장을 소유하지 않는다.
- 이번 수직 슬라이스는 운영 개요, KPI, 경보 조회로 한정한다. 상태 변경과 모든 Streamlit 화면의 이식은 수요계획·공급계획·구매관제·KPI 순으로 이어간다.
- 기존 `kpi_service.py`와 `alert_service.py`의 조회 산식을 `apps/api/src/overview`로 이식했다. API는 `GET /api/v1/scm/overview`, `/kpis`, `/alerts`와 `/api/v1/health/ready`, OpenAPI `/api/docs`를 제공한다.
- 운영 개요 API는 전환 중 개발 fixture를 사용한다. Prisma 모델·초기 migration·PostgreSQL Compose 구성은 준비됐지만 실제 계획 원장과 OIDC는 다음 이식 단계에서 연결한다.
- R&D API가 3008·4080을 사용하고 있어 SCM 웹은 3009, SCM API는 4090을 로컬 개발 기본값으로 정했다. 이 값은 SCM 설정 파일에만 두며 전사 고정 포트 표는 수정하지 않았다.
- `http://localhost:4090/api/v1/health/ready`와 overview HTTP 응답, API KPI 단위 테스트 2건, Nest 컴파일, Next production build, 브라우저의 API 연결 상태를 확인했다.
- 잔여 이식 순서는 수요계획, 공급계획, 구매관제, 예외관리, KPI 분석, 관리설정이다. Streamlit은 기능 대조가 끝날 때까지 유지한다.

## 2026-07-31 2차 이식 승인

- 사용자가 잔여 Streamlit 화면의 이식 순서를 확정했다. 화면별로 API 계약과 Next.js 라우트를 같이 만든다.
- 기존 Streamlit 코드의 화면 렌더링은 이식하지 않는다. 데이터 변환·계산 규칙만 API 도메인 서비스로 옮기며, 웹은 API 외의 데이터 파일이나 Python 모듈을 직접 읽지 않는다.
- `GET /api/v1/scm/views/{demand|supply|purchase|exceptions|kpis|administration}` 계약을 추가했다. 각 응답은 해당 화면의 KPI, 운영 테이블, 경보, 도메인 소유권 안내를 제공한다.
- Next.js 라우트는 `/demand`, `/supply`, `/purchase`, `/exceptions`, `/kpis`, `/administration`이며, 상단·사이드 메뉴에서 모두 이동할 수 있다.
- Nest 컴파일과 KPI 단위 테스트 2건, Next production build, 6개 API HTTP 응답, 6개 브라우저 화면의 API 연결·표·라우팅을 검증했다.
- 이번 단계의 관리설정과 예외 조치는 읽기 모델로 이식했다. 실제 저장 명령은 PostgreSQL 적용과 OIDC 권한 계약을 결합하는 후속 단계에서 활성화한다.
