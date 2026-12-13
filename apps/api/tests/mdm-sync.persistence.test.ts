// SCM MDM 품목 참조 캐시가 재기동(새 인스턴스) 후에도 유지되는지 검증한다(ADR-025 SYNC-V7).
import assert from "node:assert/strict";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";

process.env.SCM_MDM_CACHE_FILE = join(mkdtempSync(join(tmpdir(), "scm-mdm-")), "mdm-items.json");
delete process.env.INTERNAL_EVENT_SECRET;

import { MdmSyncController } from "../src/mdm-sync.controller";

const event = (id: string, time: string, status = "ACTIVE") => ({
  id,
  time,
  data: { id: "01a2-uuid", itemCode: "PRD-E2E-001", itemName: "스마트 제어모듈 A1", itemType: "PRODUCT", baseUom: "EA", status, companyCode: "AX" },
});

test("재기동 후에도 동기화된 품목이 남는다", () => {
  new MdmSyncController().onItemUpserted(undefined, event("e1", "2026-12-13T00:00:00Z"));
  const restarted = new MdmSyncController();
  const list = restarted.listSyncedItems();
  assert.equal(list.total, 1);
  assert.equal(list.items[0].itemCode, "PRD-E2E-001");
  assert.equal(list.items[0].itemId, "01a2-uuid");
});

test("재기동 후 같은 이벤트 재수신은 멱등, 구버전은 NOOP_STALE", () => {
  const c = new MdmSyncController();
  assert.equal(c.onItemUpserted(undefined, event("e1", "2026-12-13T00:00:00Z")).reason, "DUPLICATE_EVENT");
  assert.equal(c.onItemUpserted(undefined, event("e0", "2026-12-01T00:00:00Z")).reason, "NOOP_STALE");
});

test("비활성화도 영속된다", () => {
  new MdmSyncController().onItemDeactivated(undefined, event("e2", "2026-12-14T00:00:00Z", "INACTIVE"));
  assert.equal(new MdmSyncController().listSyncedItems().items[0].status, "INACTIVE");
});
