// SCM 운영 개요의 읽기 전용 REST 계약을 제공한다.
import { Controller, Get } from "@nestjs/common";
import { ApiOkResponse, ApiTags } from "@nestjs/swagger";
import { OverviewService } from "./overview.service";

@ApiTags("SCM 운영 개요")
@Controller("scm")
export class OverviewController {
  constructor(private readonly overviewService: OverviewService) {}

  @Get("overview")
  @ApiOkResponse({ description: "KPI, 경보, 추이를 포함한 SCM 운영 개요" })
  overview() {
    return this.overviewService.getOverview();
  }

  @Get("kpis")
  @ApiOkResponse({ description: "SCM 운영 KPI 목록" })
  kpis() {
    return this.overviewService.getKpis();
  }

  @Get("alerts")
  @ApiOkResponse({ description: "SCM 운영 경보 목록" })
  alerts() {
    return this.overviewService.getAlerts();
  }
}
