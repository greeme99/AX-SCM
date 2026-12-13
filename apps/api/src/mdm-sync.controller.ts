// AX-SCM MDM 품목 이벤트 수신 및 로컬 참조 캐시 컨트롤러를 제공한다(ADR-025).
// ponytail: SCM API에 PrismaService가 아직 미연결 상태이므로 파일 영속 캐시(SCM_MDM_CACHE_FILE)로 재기동 유실을 막고, DB 계층 연결 시 scm.item_references로 승격한다.
import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { Body, Controller, Get, Headers, HttpCode, Post, UnauthorizedException } from "@nestjs/common";

interface MdmItemRef {
  itemId: string;
  itemCode: string;
  itemName: string;
  itemType: string;
  baseUom: string;
  status: string;
  companyCode: string;
  sourceUpdatedAt: string;
}

@Controller("internal/events")
export class MdmSyncController {
  private readonly expectedSecret = process.env.INTERNAL_EVENT_SECRET?.trim() || "";
  private readonly cacheFile = resolve(process.env.SCM_MDM_CACHE_FILE?.trim() || ".data/mdm-items.json");
  private readonly processed = new Set<string>();
  private readonly items = new Map<string, MdmItemRef>();

  constructor() {
    this.load();
  }

  @Get("mdm-items")
  listSyncedItems() {
    return { total: this.items.size, items: Array.from(this.items.values()) };
  }

  @Post("mdm-item-upserted")
  @HttpCode(200)
  onItemUpserted(
    @Headers("x-internal-event-secret") secret: string | undefined,
    @Body() event: Record<string, unknown>,
  ) {
    this.verifySecret(secret);
    const eventId = String(event?.id ?? "");
    const data = (event?.data ?? {}) as Record<string, unknown>;
    const itemId = String(data.id ?? "");
    const itemCode = String(data.itemCode ?? "");
    if (!eventId || !itemId || !itemCode) {
      return { applied: false, reason: "INVALID_PAYLOAD" };
    }
    if (this.processed.has(eventId)) {
      return { applied: false, reason: "DUPLICATE_EVENT" };
    }

    const eventTime = String(event?.time ?? new Date().toISOString());
    const existing = this.items.get(itemCode);
    if (existing && existing.sourceUpdatedAt > eventTime) {
      this.processed.add(eventId);
      return { applied: false, reason: "NOOP_STALE", itemCode };
    }

    this.items.set(itemCode, {
      itemId,
      itemCode,
      itemName: String(data.itemName ?? itemCode),
      itemType: String(data.itemType ?? "PRODUCT"),
      baseUom: String(data.baseUom ?? "EA"),
      status: String(data.status ?? "ACTIVE"),
      companyCode: String(data.companyCode ?? "AX"),
      sourceUpdatedAt: eventTime,
    });
    this.processed.add(eventId);
    this.save();
    return { applied: true, itemCode };
  }

  @Post("mdm-item-deactivated")
  @HttpCode(200)
  onItemDeactivated(
    @Headers("x-internal-event-secret") secret: string | undefined,
    @Body() event: Record<string, unknown>,
  ) {
    this.verifySecret(secret);
    const eventId = String(event?.id ?? "");
    const data = (event?.data ?? {}) as Record<string, unknown>;
    const itemCode = String(data.itemCode ?? "");
    if (!eventId || !itemCode) {
      return { applied: false, reason: "INVALID_PAYLOAD" };
    }
    if (this.processed.has(eventId)) {
      return { applied: false, reason: "DUPLICATE_EVENT" };
    }
    const existing = this.items.get(itemCode);
    if (existing) {
      existing.status = String(data.status ?? "INACTIVE");
      existing.sourceUpdatedAt = String(event?.time ?? new Date().toISOString());
    }
    this.processed.add(eventId);
    this.save();
    return { applied: true, itemCode };
  }

  private load(): void {
    let raw: string;
    try {
      raw = readFileSync(this.cacheFile, "utf8");
    } catch {
      return; // 최초 기동: 캐시 파일 없음
    }
    const saved = JSON.parse(raw) as { items?: MdmItemRef[]; processed?: string[] };
    for (const item of saved.items ?? []) this.items.set(item.itemCode, item);
    for (const id of saved.processed ?? []) this.processed.add(id);
  }

  // 임시 파일 기록 후 rename으로 원자 교체한다. processed는 최근 1000건만 보존한다.
  private save(): void {
    mkdirSync(dirname(this.cacheFile), { recursive: true });
    const tmp = `${this.cacheFile}.tmp`;
    writeFileSync(tmp, JSON.stringify({ items: [...this.items.values()], processed: [...this.processed].slice(-1000) }));
    renameSync(tmp, this.cacheFile);
  }

  private verifySecret(provided: string | undefined): void {
    if (this.expectedSecret && provided !== this.expectedSecret) {
      throw new UnauthorizedException("유효하지 않은 X-Internal-Event-Secret 헤더입니다");
    }
  }
}
