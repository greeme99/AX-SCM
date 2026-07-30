-- SCM 수요예측과 공급계획 저장소의 초기 PostgreSQL 스키마다.
CREATE SCHEMA IF NOT EXISTS "scm";

CREATE TABLE "scm"."demand_forecasts" (
  "id" UUID NOT NULL,
  "company_code" VARCHAR(10) NOT NULL,
  "item_code" VARCHAR(50) NOT NULL,
  "bucket_date" DATE NOT NULL,
  "quantity" DECIMAL(18,3) NOT NULL,
  "version" INTEGER NOT NULL DEFAULT 1,
  "status" VARCHAR(20) NOT NULL DEFAULT 'DRAFT',
  "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_at" TIMESTAMPTZ(3) NOT NULL,
  CONSTRAINT "demand_forecasts_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX "demand_forecasts_company_code_item_code_bucket_date_version_key"
  ON "scm"."demand_forecasts"("company_code", "item_code", "bucket_date", "version");
CREATE INDEX "demand_forecasts_company_code_bucket_date_status_idx"
  ON "scm"."demand_forecasts"("company_code", "bucket_date", "status");

CREATE TABLE "scm"."supply_plans" (
  "id" UUID NOT NULL,
  "company_code" VARCHAR(10) NOT NULL,
  "item_code" VARCHAR(50) NOT NULL,
  "bucket_date" DATE NOT NULL,
  "quantity" DECIMAL(18,3) NOT NULL,
  "version" INTEGER NOT NULL DEFAULT 1,
  "status" VARCHAR(20) NOT NULL DEFAULT 'DRAFT',
  "created_at" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updated_at" TIMESTAMPTZ(3) NOT NULL,
  CONSTRAINT "supply_plans_pkey" PRIMARY KEY ("id")
);

CREATE UNIQUE INDEX "supply_plans_company_code_item_code_bucket_date_version_key"
  ON "scm"."supply_plans"("company_code", "item_code", "bucket_date", "version");
CREATE INDEX "supply_plans_company_code_bucket_date_status_idx"
  ON "scm"."supply_plans"("company_code", "bucket_date", "status");
