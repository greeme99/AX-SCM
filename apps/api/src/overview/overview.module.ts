// SCM 운영 개요 조회 기능을 NestJS 모듈로 묶는다.
import { Module } from "@nestjs/common";
import { OverviewController } from "./overview.controller";
import { OverviewService } from "./overview.service";

@Module({ controllers: [OverviewController], providers: [OverviewService] })
export class OverviewModule {}
