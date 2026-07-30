// SCM 이식 화면별 읽기 모델을 REST 계약으로 제공한다.
import { BadRequestException, Controller, Get, Param } from "@nestjs/common";
import { ApiOkResponse, ApiTags } from "@nestjs/swagger";
import { ViewsService } from "./views.service";
import type { ViewKey } from "./overview.types";

const viewKeys = new Set<ViewKey>(["demand", "supply", "purchase", "exceptions", "kpis", "administration"]);

@ApiTags("SCM 전환 화면")
@Controller("scm/views")
export class ViewsController {
  constructor(private readonly viewsService: ViewsService) {}

  @Get(":view")
  @ApiOkResponse({ description: "SCM 화면별 KPI, 테이블, 경보 읽기 모델" })
  getView(@Param("view") view: string) {
    if (!viewKeys.has(view as ViewKey)) throw new BadRequestException("지원하지 않는 SCM 화면입니다.");
    return this.viewsService.getView(view as ViewKey);
  }
}
