# SCM API·웹 분리 전환 계획

## 목표

SCM Streamlit 프로토타입을 플랫폼 표준인 Next.js·React·TypeScript 웹과 NestJS·Prisma·PostgreSQL API로 분리한다. SCM은 수요예측과 S&OP·공급계획의 Owner이며, 구매·KPI 기능은 소비·파생 뷰로 유지한다.

## 범위

이번 구현은 표준 실행 기반과 운영 개요 수직 슬라이스를 만든다.

- `apps/api`에 SCM 조회 API와 OpenAPI 기반 REST 계약을 만든다.
- `apps/web`에 MES형 SCM 독립 포털 셸과 운영 개요 화면을 만든다.
- 기존 Python 서비스의 KPI·경보 계산을 API에서 호출 가능한 순수 계산 모듈로 분리한다.
- Streamlit은 삭제하지 않고 전환 중 비교 기준으로 유지한다.

전체 18개 Streamlit 화면의 기능 이식은 이 기반 위에서 수요계획, 공급계획, 구매관제, KPI 순으로 계속 진행한다.

## 2차 화면 이식 범위

사용자 승인 순서를 적용한다.

1. 수요계획
2. 공급계획
3. 구매관제
4. 예외관리
5. KPI 분석
6. 관리설정

각 화면은 NestJS 조회·명령 API와 Next.js 라우트로 함께 이식한다. 기존 Streamlit은 결과 대조 기준으로 남기며, 저장이 필요한 설정·조치 기능은 PostgreSQL 적용 뒤 API를 통해서만 변경한다.

## 완료 기준

- 웹은 API를 통해 운영 개요 데이터를 조회하며 데이터 파일을 직접 읽지 않는다.
- API 응답은 OpenAPI 문서와 헬스 체크를 제공한다.
- SCM 포털은 All-in-One에서 독립 헤더와 내부 메뉴로 열린다.
- API와 웹의 빌드·테스트가 통과한다.

## 구현 순서

1. 기존 도메인 서비스와 데이터 계약을 읽어 조회 모델을 확정한다.
2. NestJS API와 Prisma 스키마를 생성하고 운영 개요·KPI·경보 조회 API를 구현한다.
3. Next.js 웹 앱과 SCM 포털 셸, 운영 개요 화면을 구현한다.
4. API·웹 테스트와 로컬 기동 검증을 수행한다.
5. Streamlit 대비 결과를 기록하고 후속 화면 이식 백로그를 남긴다.
