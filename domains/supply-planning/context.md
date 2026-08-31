# Supply Planning (AX-SCM)

공급 계획 관리 기능 도메인.
- 기능: 수요 대응 생산/구매/보충 계획 수립.
- 제외: 상세 제조 공정 관리.

---

## 표준 연계 (Platform Standard) — 2026-07-18

> 근거. 05 §3.2 데이터 소유권, 06 ADR, AX-Platform/platform/packages. Event/API 계약은 제안(안)이다.

**표준 역할.** S&OP·공급계획의 Owner다 (05 §3.2). 소비자. PP/MRP(계획체인), ERP.

**스택 표준.** P2에 표준 스택으로 재구현하고 도메인 로직은 UI 무관 모듈로 분리·이식한다 (05 §6, ADR-002).

**데이터 소유권.** Owner. 공급계획, S&OP 합의본. 소비. 수요예측(SCM demand-planning), 재고 스냅샷(WMS), MPS·생산능력(PP/MRP).

**Event 계약(안).** 발행. `com.ax.scm.supply-plan.published.v1`, `com.ax.scm.sop.approved.v1`. 구독. `com.ax.wms.stock.adjusted.v1`, `com.ax.ppmrp.mps.updated.v1`.

**공통 packages.** `@ax/auth`, `@ax/api-client`, `@ax/event-schema`, `@ax/design-system`, `@ax/config`.

**로드맵.** P2 재구현 + P2 계획체인 연결(Forecast-to-Plan). M7~ 선행 설계 중첩 (05 §5.3).

**계획 계층 확정(2026-07-18, EA Board).** SCM은 합의·집계 계획(월/주 버킷), PP/MRP는 실행 계획(주/일 버킷)이며, 주 버킷 확정분이 SCM→PP/MRP MPS 핸드오프 지점이다 (06 ADR-012).

## P2 발행 계약 (확정, ADR-014)

`SUPPLY_PLAN_PUBLISHED`(공급계획 확정 — 주 버킷 확정분이 PP/MRP MPS 입력 핸드오프, ADR-012)·`SOP_APPROVED`(S&OP 합의 승인)로 발행한다. Transactional Outbox, source `/domains/scm`. 소비자는 PP/MRP·ERP다.
