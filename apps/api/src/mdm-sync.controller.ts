// AX-SCM MDM 품목 이벤트 수신 및 로컬 참조 캐시 컨트롤러를 제공한다(ADR-025).
// ponytail: SCM API에 PrismaService가 아직 미연결 상태이므로 인메모리 캐시로 시작하고, DB 계층 연결 시 scm.item_references로 승격한다.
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
  private readonly processed = new Set<string>();
  private readonly items = new Map<string, MdmItemRef>();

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
    return { applied: true, itemCode };
  }

  private verifySecret(provided: string | undefined): void {
    if (this.expectedSecret && provided !== this.expectedSecret) {
      throw new UnauthorizedException("유효하지 않은 X-Internal-Event-Secret 헤더입니다");
    }
  }
}
