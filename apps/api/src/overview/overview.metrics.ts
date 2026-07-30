// Streamlit 프로토타입의 SCM KPI 산식을 UI와 무관한 TypeScript 모듈로 이식한다.
import type { DailyRecord } from "./overview.types";

export function forecastAccuracy(records: DailyRecord[]): number {
  if (!records.length) return 0;
  const total = records.reduce((sum, record) => sum + Math.abs(record.salesForecast - record.actualOrder) / Math.max(record.actualOrder, 1), 0);
  return Math.max(0, (1 - total / records.length) * 100);
}

export function mpsAdherence(records: DailyRecord[]): number {
  const plan = records.reduce((sum, record) => sum + record.mpsPlan, 0);
  if (!plan) return 0;
  const actual = records.reduce((sum, record) => sum + record.mpsActual, 0);
  return Math.max(0, (1 - Math.abs(actual - plan) / plan) * 100);
}

export function onTimeRate(records: DailyRecord[]): number {
  if (!records.length) return 0;
  return (records.filter((record) => record.onTime).length / records.length) * 100;
}

export function inventoryTurnover(records: DailyRecord[]): number {
  if (!records.length) return 0;
  const inventory = records.reduce((sum, record) => sum + record.inventory, 0) / records.length;
  const shipments = records.reduce((sum, record) => sum + record.shipments, 0);
  return inventory ? (shipments / inventory) * (30 / records.length) : 0;
}

export function bullwhip(records: DailyRecord[]): number {
  if (records.length < 2) return 0;
  const variation = (values: number[]) => {
    const average = values.reduce((sum, value) => sum + value, 0) / values.length;
    return values.reduce((sum, value) => sum + (value - average) ** 2, 0) / values.length;
  };
  const ratios = (key: "customerForecast" | "actualOrder") => records.slice(1).map((record, index) => (record[key] - records[index][key]) / Math.max(records[index][key], 1));
  const demandVariation = variation(ratios("customerForecast"));
  return demandVariation ? variation(ratios("actualOrder")) / demandVariation : 0;
}
