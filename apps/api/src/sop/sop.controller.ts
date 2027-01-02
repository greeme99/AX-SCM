// SCM S&OP 합의 승인을 처리하고 com.ax.scm.sop.approved.v1 CloudEvent를 PP/MRP로 발행한다.
import { BadRequestException, Body, Controller, HttpCode, Logger, Post } from "@nestjs/common";
import { randomUUID } from "node:crypto";

export const SCM_SOP_APPROVED = "com.ax.scm.sop.approved.v1";

interface SopPlanItem {
  itemCode: string;
  quantity: number | string;
  weekStart?: string;
  periodWeek?: string;
}

interface ApproveSopBody {
  sopId?: string;
  cycle: string;
  approvedBy: string;
  items?: SopPlanItem[];
}

@Controller("sop")
export class SopController {
  private readonly logger = new Logger(SopController.name);

  @Post("approve")
  @HttpCode(200)
  async approve(@Body() body: ApproveSopBody) {
    if (!body?.cycle || !body?.approvedBy) {
      throw new BadRequestException("cycle과 approvedBy는 필수입니다.");
    }

    const now = new Date().toISOString();
    const sopId = body.sopId ?? randomUUID();
    const event = {
      specversion: "1.0",
      id: randomUUID(),
      source: "/domains/scm",
      type: SCM_SOP_APPROVED,
      time: now,
      datacontenttype: "application/json",
      subject: sopId,
      data: {
        sopId,
        cycle: body.cycle,
        approvedBy: body.approvedBy,
        approvedAt: now,
        items: body.items ?? [],
      },
    };

    const targetUrl =
      process.env.PPMRP_SOP_EVENT_URL ?? "http://127.0.0.1:3006/api/internal/events/scm-sop-approved";

    let relayStatus = "SKIPPED";
    let downstream: unknown = null;
    try {
      const res = await fetch(targetUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Trace-Id": event.id },
        body: JSON.stringify(event),
        signal: AbortSignal.timeout(8000),
      });
      downstream = await res.json().catch(() => null);
      relayStatus = res.ok ? "DELIVERED" : `HTTP_${res.status}`;
    } catch (err) {
      relayStatus = `ERROR:${err instanceof Error ? err.message : String(err)}`;
      this.logger.warn(`S&OP 이벤트 전달 실패 (${targetUrl}): ${relayStatus}`);
    }

    const erpUrl = process.env.ERP_SOP_EVENT_URL?.trim();
    let erpRelayStatus = "SKIPPED";
    if (erpUrl) {
      try {
        const erpHeaders: Record<string, string> = { "Content-Type": "application/json", "X-Trace-Id": event.id };
        const secret = process.env.INTERNAL_EVENT_SECRET?.trim();
        if (secret) erpHeaders["x-internal-event-secret"] = secret;
        const erpRes = await fetch(erpUrl, {
          method: "POST",
          headers: erpHeaders,
          body: JSON.stringify(event),
          signal: AbortSignal.timeout(8000),
        });
        erpRelayStatus = erpRes.ok ? "DELIVERED" : `HTTP_${erpRes.status}`;
      } catch (err) {
        erpRelayStatus = `ERROR:${err instanceof Error ? err.message : String(err)}`;
        this.logger.warn(`ERP S&OP 이벤트 전달 실패 (${erpUrl}): ${erpRelayStatus}`);
      }
    }

    return {
      sopId,
      cycle: body.cycle,
      eventId: event.id,
      eventType: SCM_SOP_APPROVED,
      relayStatus,
      erpRelayStatus,
      downstream,
    };
  }
}
