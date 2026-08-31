# Demand Planning (AX-SCM)

수요 계획 관리 기능 도메인. 
- 기능: 기준 수요 예측, 수요 계획 조정, 합의.
- 제외: 생산 상세 스케줄링.

---

## 표준 연계 (Platform Standard) — 2026-07-18

> 근거. 05 §3.2 데이터 소유권, 06 ADR, AX-Platform/platform/packages. Event/API 계약은 P2 설계 시 `event-schema` 등록으로 확정하는 제안(안)이다.

**표준 역할.** 수요예측의 Owner다 (05 §3.2). 소비자. PP/MRP, ERP.

**스택 표준.** 현재 Streamlit 앱은 설계 검증용 프로토타입으로 한정한다 (05 §6·G6, ADR-002 Consequences). P2에 표준 스택(NestJS + Next.js 15)으로 재구현하되, 수요예측 도메인 로직을 UI 무관 순수 모듈로 먼저 분리해 이식한다 (05 §6 즉시조치).

**데이터 소유권.** Owner. 기준 수요예측, 수요계획 합의본. 소비. 품목 마스터(MDM), 실적·출하(MES/ERP)로 예측 보정.

**Event 계약(안).** 발행. `com.ax.scm.demand-forecast.published.v1`. 구독. `com.ax.mdm.item.upserted.v1` (CloudEvents 1.0, ADR-005).

**공통 packages.** `@ax/auth`, `@ax/api-client`, `@ax/event-schema`, `@ax/design-system`, `@ax/config`.

**로드맵.** P2 재구현(M9~M14). M7~ 선행 설계 중첩 대상 (05 §5.3).

**연계 미결.** [확인 필요] 예측 단위(품목/품목군)와 MDM 품목군 체계 정합.

## P2 발행 계약 (확정, ADR-014)

`@ax/event-schema`의 `SCM_EVENT_TYPES.DEMAND_FORECAST_PUBLISHED`로 발행한다. 트리거 — 수요예측 확정·버전 발행 시(월/주 버킷). Transactional Outbox, source `/domains/scm`. 소비자는 PP/MRP·ERP다.
