// SCM 운영 개요 API 모듈을 구성한다.
import { Module } from "@nestjs/common";
import { HealthController } from "./health.controller";
import { OverviewModule } from "./overview/overview.module";
import { SopController } from "./sop/sop.controller";

@Module({
  imports: [OverviewModule],
  controllers: [HealthController, SopController],
})
export class AppModule {}
