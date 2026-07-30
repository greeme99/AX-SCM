// SCM 운영 개요의 KPI와 경보를 API 응답으로 조합한다.
import { Injectable } from "@nestjs/common";
import { bullwhip, forecastAccuracy, inventoryTurnover, mpsAdherence, onTimeRate } from "./overview.metrics";
import type { Alert, DailyRecord, Kpi } from "./overview.types";

@Injectable()
export class OverviewService {
  private readonly records = buildDevelopmentRecords();

  getOverview() {
    const kpis = this.getKpis();
    return {
      generatedAt: new Date().toISOString(),
      source: "development-fixture",
      kpis,
      alerts: this.getAlerts(),
      trend: this.records.slice(-12).map((record) => ({ date: record.date, demand: record.actualOrder, plan: record.mpsPlan, shipment: record.shipments })),
    };
  }

  getKpis(): Kpi[] {
    const accuracy = forecastAccuracy(this.records);
    const adherence = mpsAdherence(this.records);
    const onTime = onTimeRate(this.records);
    const turnover = inventoryTurnover(this.records);
    return [
      { key: "forecastAccuracy", label: "예측 정확도", value: `${accuracy.toFixed(1)}%`, tone: accuracy >= 90 ? "good" : "warning", description: "영업예측과 실제 주문의 일별 정합성" },
      { key: "mpsAdherence", label: "MPS 달성률", value: `${adherence.toFixed(1)}%`, tone: adherence >= 95 ? "good" : "warning", description: "계획 대비 생산실적 달성 수준" },
      { key: "onTimeRate", label: "납기 준수율", value: `${onTime.toFixed(1)}%`, tone: onTime >= 95 ? "good" : "warning", description: "출하 약속 준수 비율" },
      { key: "inventoryTurnover", label: "재고 회전", value: `${turnover.toFixed(1)}회`, tone: turnover >= 5 ? "good" : "neutral", description: "최근 기간 출하 기준 재고 효율" },
    ];
  }

  getAlerts(): Alert[] {
    const alerts: Alert[] = [];
    const coefficient = bullwhip(this.records);
    const accuracy = forecastAccuracy(this.records);
    const onTime = onTimeRate(this.records);
    if (coefficient > 1.3) alerts.push({ level: "Critical", category: "수요", message: `Bullwhip 계수 ${coefficient.toFixed(2)}`, action: "수요 변동과 공급계획 재검토", owner: "수요계획", priorityScore: 115 });
    if (accuracy < 90) alerts.push({ level: "Warning", category: "수요", message: `예측 정확도 ${accuracy.toFixed(1)}%`, action: "고객·영업 예측 편차 확인", owner: "영업/수요계획", priorityScore: 74 });
    if (onTime < 95) alerts.push({ level: "Warning", category: "납기", message: `납기 준수율 ${onTime.toFixed(1)}%`, action: "생산·물류 병목 확인", owner: "SCM 운영", priorityScore: 70 });
    return alerts.length ? alerts : [{ level: "Info", category: "운영", message: "핵심 KPI가 임계값 안에 있습니다.", action: "정상 모니터링 유지", owner: "SCM 운영", priorityScore: 10 }];
  }
}

function buildDevelopmentRecords(): DailyRecord[] {
  const start = Date.UTC(2026, 5, 1);
  return Array.from({ length: 60 }, (_, index) => {
    const base = 940 + index * 3 + Math.round(Math.sin(index / 5) * 55);
    const salesForecast = base + Math.round(Math.cos(index / 4) * 26);
    const actualOrder = base + Math.round(Math.sin(index / 3) * 42);
    const mpsPlan = salesForecast + 24;
    const mpsActual = mpsPlan - 12 + Math.round(Math.cos(index / 6) * 18);
    return {
      date: new Date(start + index * 86_400_000).toISOString().slice(0, 10),
      customerForecast: base + 18,
      salesForecast,
      actualOrder,
      mpsPlan,
      mpsActual,
      shipments: Math.min(actualOrder, mpsActual + 8),
      inventory: 1_450 + Math.round(Math.sin(index / 8) * 160) + (mpsActual - actualOrder),
      onTime: index % 14 !== 0,
    };
  });
}
