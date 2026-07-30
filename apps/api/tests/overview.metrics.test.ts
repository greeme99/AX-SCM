// SCM KPI 계산이 빈 데이터와 정상 데이터를 일관되게 처리하는지 검증한다.
import assert from "node:assert/strict";
import test from "node:test";
import { forecastAccuracy, mpsAdherence, onTimeRate } from "../src/overview/overview.metrics";

const records = [
  { date: "2026-06-01", customerForecast: 100, salesForecast: 100, actualOrder: 100, mpsPlan: 100, mpsActual: 95, shipments: 95, inventory: 100, onTime: true },
  { date: "2026-06-02", customerForecast: 100, salesForecast: 90, actualOrder: 100, mpsPlan: 100, mpsActual: 100, shipments: 100, inventory: 90, onTime: false },
];

test("KPI는 Streamlit 프로토타입과 같은 기준으로 계산한다", () => {
  assert.equal(forecastAccuracy(records), 95);
  assert.equal(mpsAdherence(records), 97.5);
  assert.equal(onTimeRate(records), 50);
});

test("빈 데이터는 0으로 처리한다", () => {
  assert.equal(forecastAccuracy([]), 0);
  assert.equal(mpsAdherence([]), 0);
  assert.equal(onTimeRate([]), 0);
});
