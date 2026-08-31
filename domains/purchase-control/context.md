# Purchase Control (AX-SCM)

구매 제어 및 리스크 관리 도메인.
- 기능: 구매 발주 추적, 자재 수급 리스크 분석.

---

## 표준 연계 (Platform Standard) — 2026-07-18

> 근거. 05 §3.2 데이터 소유권, 06 ADR. Event/API 계약은 제안(안)이다.

**표준 역할.** 구매 관제·자재 수급 리스크 분석. 주의. 구매 발주(PO)의 Owner는 ERP(구매)다 (05 §3.2). 본 도메인은 발주·입고 데이터를 소비해 관제·리스크 분석만 수행하고 원장을 변경하지 않는다.

**스택 표준.** P2에 표준 스택으로 재구현한다.

**데이터 소유권.** Owner. 수급 리스크 지표·관제 뷰(파생). 소비. 발주·입고(ERP), 재고(WMS), 공급계획(SCM supply-planning).

**Event 계약(안).** 구독. `com.ax.erp.purchase-order.*`, `com.ax.wms.goods-receipt.recorded.v1`. 발행. `com.ax.scm.supply-risk.flagged.v1`.

**공통 packages.** `@ax/auth`, `@ax/api-client`, `@ax/event-schema`, `@ax/design-system`, `@ax/config`.

**로드맵.** P2 재구현.

**비소유 원칙 확정(2026-07-18, EA Board).** 본 도메인은 발주 원장을 소유하지 않고 소비·파생만 한다 (06 ADR-013).

**ERP 구매 Event 대조 결과(2026-07-18, ADR-014).** ERP는 구매(MM) 모듈에 구매요청(PR, MM-001)·구매발주(PO, MM-002)·입고 도메인과 Purchase Order 엔티티를 설계로 보유하나, CloudEvents 기반 Event 계약은 미정의다(1.5 인터페이스정의서는 스텁, 5.2 OpenAPI에 PO 경로 미포함). 따라서 **신규 등록** 대상이며 ERP P1 구현 시 ERP 소유로 발행한다. 후보 `com.ax.erp.purchase-order.issued.v1`·`com.ax.erp.purchase-order.changed.v1`을 본 도메인이 구독한다. [확인 필요] ERP 팀과 발행 시점·페이로드 확정.

## P2 발행 계약 (확정, ADR-014)

`SUPPLY_RISK_FLAGGED`(수급 리스크 판정 시, 파생)만 발행한다. 발주 원장은 소유·발행하지 않는다(ADR-013 — ERP 소유). source `/domains/scm`.
