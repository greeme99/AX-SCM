// AX-SCM PostgreSQL(axedp.scm) 연결용 Prisma 서비스를 제공한다.
import { Injectable, Logger, OnModuleDestroy, OnModuleInit } from "@nestjs/common";
import { PrismaClient } from "@prisma/client";

@Injectable()
export class ScmPrismaService extends PrismaClient implements OnModuleInit, OnModuleDestroy {
  private readonly logger = new Logger(ScmPrismaService.name);
  readonly enabled = Boolean(process.env.DATABASE_URL?.trim());

  async onModuleInit() {
    if (!this.enabled) return;
    await this.$connect();
    this.logger.log("AX-SCM PostgreSQL (axedp.scm) connected");
  }

  async onModuleDestroy() {
    if (!this.enabled) return;
    await this.$disconnect();
  }
}
