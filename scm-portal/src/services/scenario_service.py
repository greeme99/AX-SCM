from dataclasses import dataclass

import pandas as pd

from src.services.kpi_service import get_kpi_summary
from src.services.settings_service import get_settings


@dataclass(frozen=True)
class DemandScenarioResult:
    demand_change_pct: float
    gap_close_rate_pct: float
    baseline_kpis: dict[str, str]
    scenario_kpis: dict[str, str]
    adjusted_kpis: dict[str, str]
    baseline_demand: float
    scenario_demand: float
    adjusted_demand: float
    additional_demand: float
    adjusted_additional_demand: float
    reduced_gap: float
    remaining_gap: float
    baseline_inventory: float
    scenario_inventory: float
    adjusted_inventory: float
    shortage_qty: float
    adjusted_shortage_qty: float
    exception_count: int
    adjusted_exception_count: int
    scenario_df: pd.DataFrame
    adjusted_df: pd.DataFrame


def build_demand_scenario(
    df: pd.DataFrame,
    demand_change_pct: float,
    gap_close_rate_pct: float = 60.0,
) -> DemandScenarioResult:
    scenario_df = _apply_demand_change(df, demand_change_pct)
    adjusted_df = _apply_gap_closure(df, scenario_df, gap_close_rate_pct)
    baseline_kpis = get_kpi_summary(df)
    scenario_kpis = get_kpi_summary(scenario_df)
    adjusted_kpis = get_kpi_summary(adjusted_df)

    if df.empty:
        return DemandScenarioResult(
            demand_change_pct=demand_change_pct,
            gap_close_rate_pct=gap_close_rate_pct,
            baseline_kpis=baseline_kpis,
            scenario_kpis=scenario_kpis,
            adjusted_kpis=adjusted_kpis,
            baseline_demand=0.0,
            scenario_demand=0.0,
            adjusted_demand=0.0,
            additional_demand=0.0,
            adjusted_additional_demand=0.0,
            reduced_gap=0.0,
            remaining_gap=0.0,
            baseline_inventory=0.0,
            scenario_inventory=0.0,
            adjusted_inventory=0.0,
            shortage_qty=0.0,
            adjusted_shortage_qty=0.0,
            exception_count=0,
            adjusted_exception_count=0,
            scenario_df=scenario_df,
            adjusted_df=adjusted_df,
        )

    baseline_demand = float(df["sales_forecast"].sum())
    scenario_demand = float(scenario_df["sales_forecast"].sum())
    adjusted_demand = float(adjusted_df["sales_forecast"].sum())
    baseline_inventory = float(df["inventory"].sum())
    scenario_inventory = float(scenario_df["inventory"].sum())
    adjusted_inventory = float(adjusted_df["inventory"].sum())
    shortage_qty = float((scenario_df["sales_forecast"] - scenario_df["shipments"]).clip(lower=0).sum())
    adjusted_shortage_qty = float((adjusted_df["sales_forecast"] - adjusted_df["shipments"]).clip(lower=0).sum())
    full_gap = abs(scenario_demand - baseline_demand)
    remaining_gap = abs(scenario_demand - adjusted_demand)

    return DemandScenarioResult(
        demand_change_pct=demand_change_pct,
        gap_close_rate_pct=gap_close_rate_pct,
        baseline_kpis=baseline_kpis,
        scenario_kpis=scenario_kpis,
        adjusted_kpis=adjusted_kpis,
        baseline_demand=baseline_demand,
        scenario_demand=scenario_demand,
        adjusted_demand=adjusted_demand,
        additional_demand=scenario_demand - baseline_demand,
        adjusted_additional_demand=adjusted_demand - baseline_demand,
        reduced_gap=max(0.0, full_gap - remaining_gap),
        remaining_gap=remaining_gap,
        baseline_inventory=baseline_inventory,
        scenario_inventory=scenario_inventory,
        adjusted_inventory=adjusted_inventory,
        shortage_qty=shortage_qty,
        adjusted_shortage_qty=adjusted_shortage_qty,
        exception_count=_count_scenario_exceptions(scenario_df),
        adjusted_exception_count=_count_scenario_exceptions(adjusted_df),
        scenario_df=scenario_df,
        adjusted_df=adjusted_df,
    )


def _apply_demand_change(df: pd.DataFrame, demand_change_pct: float) -> pd.DataFrame:
    scenario_df = df.copy()
    if scenario_df.empty:
        return scenario_df

    factor = max(0.0, 1 + demand_change_pct / 100)
    baseline_sales = scenario_df["sales_forecast"].astype(float)
    scenario_sales = (baseline_sales * factor).round()
    extra_demand = (scenario_sales - baseline_sales).clip(lower=0)

    scenario_df["sales_forecast"] = scenario_sales
    scenario_df["mps_plan"] = scenario_sales
    scenario_df["inventory"] = (scenario_df["inventory"].astype(float) - extra_demand).clip(lower=0)
    scenario_df["exception_level"] = "정상"
    scenario_df.loc[(scenario_df["sales_forecast"] - scenario_df["shipments"]) > 0, "exception_level"] = "주의"
    scenario_df.loc[scenario_df["inventory"] < scenario_df["safety_inventory"], "exception_level"] = "위험"
    return scenario_df


def _apply_gap_closure(df: pd.DataFrame, scenario_df: pd.DataFrame, gap_close_rate_pct: float) -> pd.DataFrame:
    adjusted_df = df.copy()
    if adjusted_df.empty:
        return adjusted_df

    close_rate = min(100.0, max(0.0, gap_close_rate_pct)) / 100
    baseline_sales = adjusted_df["sales_forecast"].astype(float)
    scenario_sales = scenario_df["sales_forecast"].astype(float)
    adjusted_sales = (baseline_sales + (scenario_sales - baseline_sales) * close_rate).round()
    extra_demand = (adjusted_sales - baseline_sales).clip(lower=0)

    adjusted_df["sales_forecast"] = adjusted_sales
    adjusted_df["mps_plan"] = adjusted_sales
    adjusted_df["inventory"] = (adjusted_df["inventory"].astype(float) - extra_demand).clip(lower=0)
    adjusted_df["exception_level"] = "정상"
    adjusted_df.loc[(adjusted_df["sales_forecast"] - adjusted_df["shipments"]) > 0, "exception_level"] = "주의"
    adjusted_df.loc[adjusted_df["inventory"] < adjusted_df["safety_inventory"], "exception_level"] = "위험"
    return adjusted_df


def _count_scenario_exceptions(df: pd.DataFrame) -> int:
    if df.empty:
        return 0

    settings = get_settings()
    actual = df["actual_order"].replace(0, pd.NA)
    forecast_error = ((df["sales_forecast"] - df["actual_order"]).abs() / actual * 100).fillna(0)
    shortage = (df["sales_forecast"] - df["shipments"]) > 0
    low_inventory = df["inventory"] < df["safety_inventory"]
    high_forecast_error = forecast_error > settings["order_gap_warning"]
    return int((shortage | low_inventory | high_forecast_error).sum())
