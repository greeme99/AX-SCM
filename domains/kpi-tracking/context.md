# KPI Tracking (AX-SCM)

재고 및 출하 KPI 트래킹 도메인.
- 기능: 재고 회전율, 출하 달성률 모니터링, 대시보드 시각화.

---

## 표준 연계 (Platform Standard) — 2026-07-18

> 근거. 05 §3.2 데이터 소유권, 06 ADR. Event/API 계약은 제안(안)이다.

**표준 역할.** 재고·출하 KPI 모니터링. 주의. 전사 KPI 정의·집계의 Owner는 EIS/Data Platform이다 (05 §3.2). 본 도메인은 SCM 영역 KPI를 소비·표출하며, P4에 Data Platform으로 집계 로직 이관을 검토한다.

**스택 표준.** P2에 표준 스택으로 재구현하고, P4 Data Platform 편입을 검토한다.

**데이터 소유권.** Owner. 없음(집계 원천은 EIS). 소비. 재고(WMS), 출하지시(ERP), 계획 달성(PP/MRP·SCM).

**Event 계약(안).** 구독 위주. 발행. 없음 또는 파생 지표 `com.ax.scm.kpi-snapshot.computed.v1` [확인 필요].

**공통 packages.** `@ax/auth`, `@ax/api-client`, `@ax/event-schema`, `@ax/design-system`, `@ax/config`.

**로드맵.** P2 재구현, P4 Data Platform 연계.

**KPI 소유 확정(2026-07-18, EA Board).** 전사 KPI 정의·집계 로직은 EIS/Data Platform 단일 소유로 일원화하고, 본 도메인은 운영 모니터링용 표출(파생)만 유지한다 (06 ADR-013).
