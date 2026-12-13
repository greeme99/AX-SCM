// AX-SCM MDM 품목·거래처 이벤트 수신 및 PostgreSQL(axedp.scm) 참조 영속 컨트롤러(ADR-025).
import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { Body, Controller, Get, Headers, HttpCode, Optional, Post, UnauthorizedException } from "@nestjs/common";
import { ScmPrismaService } from "./prisma.service";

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

  constructor(@Optional() private readonly prisma?: ScmPrismaService) {
    if (!this.usePg()) {
      this.load();
    }
  }

  private usePg(): boolean {
    return Boolean(this.prisma?.enabled);
  }

  @Get("mdm-items")
  listSyncedItems(): { total: number; items: MdmItemRef[] } | Promise<{ total: number; items: MdmItemRef[] }> {
    if (!this.usePg()) {
      return { total: this.items.size, items: Array.from(this.items.values()) };
    }
    return this.prisma!.$queryRaw<Array<{
      mdm_item_id: string;
      item_code: string;
      item_name: string;
      item_type: string;
      base_uom: string;
      status: string;
      company_code: string;
      source_updated_at: Date;
    }>>`
      SELECT mdm_item_id, item_code, item_name, item_type, base_uom, status, company_code, source_updated_at
      FROM scm.item_references
      ORDER BY item_code ASC
    `.then((rows) => ({
      total: rows.length,
      items: rows.map((r) => ({
        itemId: r.mdm_item_id,
        itemCode: r.item_code,
        itemName: r.item_name,
        itemType: r.item_type,
        baseUom: r.base_uom,
        status: r.status,
        companyCode: r.company_code,
        sourceUpdatedAt: r.source_updated_at.toISOString(),
      })),
    }));
  }

  @Get("mdm-partners")
  async listSyncedPartners() {
    if (!this.usePg()) return { total: 0, items: [] };
    const rows = await this.prisma!.$queryRaw<Array<Record<string, unknown>>>`
      SELECT mdm_partner_id, partner_code, partner_name, roles, status, company_code, source_updated_at
      FROM scm.partner_references
      ORDER BY partner_code ASC
    `;
    return { total: rows.length, items: rows };
  }

  @Post("mdm-item-upserted")
  @HttpCode(200)
  onItemUpserted(
    @Headers("x-internal-event-secret") secret: string | undefined,
    @Body() event: Record<string, unknown>,
  ): { applied: boolean; reason?: string; itemCode?: string } | Promise<{ applied: boolean; reason?: string; itemCode?: string }> {
    this.verifySecret(secret);
    const eventId = String(event?.id ?? "");
    const eventType = String(event?.type ?? "com.ax.mdm.item.updated.v1");
    const data = (event?.data ?? {}) as Record<string, unknown>;
    const itemId = String(data.id ?? "");
    const itemCode = String(data.itemCode ?? "");
    if (!eventId || !itemId || !itemCode) {
      return { applied: false, reason: "INVALID_PAYLOAD" };
    }
    const eventTime = String(event?.time ?? new Date().toISOString());

    if (this.usePg()) {
      return this.upsertItemPg(eventId, eventType, eventTime, itemId, itemCode, data);
    }

    if (this.processed.has(eventId)) {
      return { applied: false, reason: "DUPLICATE_EVENT" };
    }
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
  ): { applied: boolean; reason?: string; itemCode?: string } | Promise<{ applied: boolean; reason?: string; itemCode?: string }> {
    this.verifySecret(secret);
    const eventId = String(event?.id ?? "");
    const eventType = String(event?.type ?? "com.ax.mdm.item.deactivated.v1");
    const data = (event?.data ?? {}) as Record<string, unknown>;
    const itemCode = String(data.itemCode ?? "");
    if (!eventId || !itemCode) {
      return { applied: false, reason: "INVALID_PAYLOAD" };
    }
    const eventTime = String(event?.time ?? new Date().toISOString());
    const status = String(data.status ?? "INACTIVE");

    if (this.usePg()) {
      return this.deactivateItemPg(eventId, eventType, eventTime, itemCode, status);
    }

    if (this.processed.has(eventId)) {
      return { applied: false, reason: "DUPLICATE_EVENT" };
    }
    const existing = this.items.get(itemCode);
    if (existing) {
      existing.status = status;
      existing.sourceUpdatedAt = eventTime;
    }
    this.processed.add(eventId);
    this.save();
    return { applied: true, itemCode };
  }

  @Post("mdm-partner-upserted")
  @HttpCode(200)
  async onPartnerUpserted(
    @Headers("x-internal-event-secret") secret: string | undefined,
    @Body() event: Record<string, unknown>,
  ) {
    this.verifySecret(secret);
    if (!this.usePg()) return { applied: false, reason: "PG_DISABLED" };
    const eventId = String(event?.id ?? "");
    const eventType = String(event?.type ?? "com.ax.mdm.partner.updated.v1");
    const data = (event?.data ?? {}) as Record<string, unknown>;
    const partnerId = String(data.id ?? data.partnerId ?? "");
    const partnerCode = String(data.partnerCode ?? "");
    const partnerName = String(data.partnerName ?? "");
    if (!eventId || !partnerId || !partnerCode || !partnerName) {
      return { applied: false, reason: "INVALID_PAYLOAD" };
    }
    const eventTs = new Date(String(event?.time ?? new Date().toISOString()));
    const rolesJson = JSON.stringify(Array.isArray(data.roles) ? data.roles : []);
    const status = String(data.status ?? "ACTIVE");
    const companyCode = String(data.companyCode ?? "AX");

    return this.prisma!.$transaction(async (tx) => {
      const inserted = await tx.$executeRaw`
        INSERT INTO scm.processed_events (event_id, event_type)
        VALUES (${eventId}, ${eventType})
        ON CONFLICT (event_id) DO NOTHING
      `;
      if (inserted === 0) return { applied: false, reason: "DUPLICATE_EVENT" };

      const updated = await tx.$executeRaw`
        INSERT INTO scm.partner_references
          (mdm_partner_id, partner_code, partner_name, roles, status, company_code, source_updated_at, updated_at)
        VALUES
          (${partnerId}::uuid, ${partnerCode}, ${partnerName}, ${rolesJson}::jsonb, ${status}, ${companyCode}, ${eventTs}, now())
        ON CONFLICT (partner_code) DO UPDATE SET
          mdm_partner_id = EXCLUDED.mdm_partner_id,
          partner_name = EXCLUDED.partner_name,
          roles = EXCLUDED.roles,
          status = EXCLUDED.status,
          company_code = EXCLUDED.company_code,
          source_updated_at = EXCLUDED.source_updated_at,
          updated_at = now()
        WHERE scm.partner_references.source_updated_at <= EXCLUDED.source_updated_at
      `;
      return { applied: updated > 0, reason: updated > 0 ? undefined : "NOOP_STALE", partnerCode };
    });
  }

  private async upsertItemPg(
    eventId: string,
    eventType: string,
    eventTime: string,
    itemId: string,
    itemCode: string,
    data: Record<string, unknown>,
  ) {
    const eventTs = new Date(eventTime);
    const itemName = String(data.itemName ?? itemCode);
    const itemType = String(data.itemType ?? "PRODUCT");
    const baseUom = String(data.baseUom ?? "EA");
    const status = String(data.status ?? "ACTIVE");
    const companyCode = String(data.companyCode ?? "AX");

    return this.prisma!.$transaction(async (tx) => {
      const inserted = await tx.$executeRaw`
        INSERT INTO scm.processed_events (event_id, event_type)
        VALUES (${eventId}, ${eventType})
        ON CONFLICT (event_id) DO NOTHING
      `;
      if (inserted === 0) return { applied: false, reason: "DUPLICATE_EVENT" };

      const updated = await tx.$executeRaw`
        INSERT INTO scm.item_references
          (mdm_item_id, item_code, item_name, item_type, base_uom, status, company_code, source_updated_at, updated_at)
        VALUES
          (${itemId}::uuid, ${itemCode}, ${itemName}, ${itemType}, ${baseUom}, ${status}, ${companyCode}, ${eventTs}, now())
        ON CONFLICT (item_code) DO UPDATE SET
          mdm_item_id = EXCLUDED.mdm_item_id,
          item_name = EXCLUDED.item_name,
          item_type = EXCLUDED.item_type,
          base_uom = EXCLUDED.base_uom,
          status = EXCLUDED.status,
          company_code = EXCLUDED.company_code,
          source_updated_at = EXCLUDED.source_updated_at,
          updated_at = now()
        WHERE scm.item_references.source_updated_at <= EXCLUDED.source_updated_at
      `;
      return { applied: updated > 0, reason: updated > 0 ? undefined : "NOOP_STALE", itemCode };
    });
  }

  private async deactivateItemPg(
    eventId: string,
    eventType: string,
    eventTime: string,
    itemCode: string,
    status: string,
  ) {
    const eventTs = new Date(eventTime);
    return this.prisma!.$transaction(async (tx) => {
      const inserted = await tx.$executeRaw`
        INSERT INTO scm.processed_events (event_id, event_type)
        VALUES (${eventId}, ${eventType})
        ON CONFLICT (event_id) DO NOTHING
      `;
      if (inserted === 0) return { applied: false, reason: "DUPLICATE_EVENT" };

      const updated = await tx.$executeRaw`
        UPDATE scm.item_references
        SET status = ${status}, source_updated_at = ${eventTs}, updated_at = now()
        WHERE item_code = ${itemCode} AND source_updated_at <= ${eventTs}
      `;
      return { applied: updated > 0, reason: updated > 0 ? undefined : "NOOP_STALE", itemCode };
    });
  }

  private load(): void {
    let raw: string;
    try {
      raw = readFileSync(this.cacheFile, "utf8");
    } catch {
      return;
    }
    const saved = JSON.parse(raw) as { items?: MdmItemRef[]; processed?: string[] };
    for (const item of saved.items ?? []) this.items.set(item.itemCode, item);
    for (const id of saved.processed ?? []) this.processed.add(id);
  }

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
