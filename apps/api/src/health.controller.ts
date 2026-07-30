// SCM API의 준비 상태를 외부 운영 도구에 제공한다.
import { Controller, Get } from "@nestjs/common";
import { ApiOkResponse, ApiTags } from "@nestjs/swagger";

@ApiTags("health")
@Controller("health")
export class HealthController {
  @Get("ready")
  @ApiOkResponse({ description: "SCM API 준비 상태" })
  ready() {
    return { status: "ready", service: "ax-scm-api" };
  }
}
