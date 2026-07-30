// SCM 운영 개요 API 모듈을 구성한다.
import { Module } from "@nestjs/common";
import { HealthController } from "./health.controller";
import { OverviewModule } from "./overview/overview.module";

@Module({
  imports: [OverviewModule],
  controllers: [HealthController],
})
export class AppModule {}
