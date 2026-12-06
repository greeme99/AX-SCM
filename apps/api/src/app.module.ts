// SCM 운영 개요 API 모듈을 구성한다.
import { Module } from "@nestjs/common";
import { HealthController } from "./health.controller";
import { MdmSyncController } from "./mdm-sync.controller";
import { OverviewModule } from "./overview/overview.module";
import { SopController } from "./sop/sop.controller";

@Module({
  imports: [OverviewModule],
  controllers: [HealthController, SopController, MdmSyncController],
})
export class AppModule {}
