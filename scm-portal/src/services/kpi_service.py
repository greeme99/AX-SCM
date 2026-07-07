import numpy as np


def _daily_totals(df):
    return (
        df.groupby("date", as_index=False)
        .agg(
            {
                "customer_forecast": "sum",
                "sales_forecast": "sum",
                "actual_order": "sum",
                "mps_plan": "sum",
                "mps_actual": "sum",
                "shipments": "sum",
                "inventory": "sum",
                "on_time": "mean",
            }
        )
        .sort_values("date")
    )


def calculate_forecast_accuracy(df) -> float:
    if df.empty:
        return 0.0
    df = _daily_totals(df)
    actual = df["actual_order"].replace(0, np.nan)
    error_rate = (df["sales_forecast"] - df["actual_order"]).abs() / actual
    return max(0.0, (1 - error_rate.mean()) * 100)


def calculate_forecast_bias(df) -> float:
    if df.empty:
        return 0.0
    df = _daily_totals(df)
    actual_total = df["actual_order"].sum()
    if actual_total == 0:
        return 0.0
    return ((df["sales_forecast"].sum() - actual_total) / actual_total) * 100


def calculate_mps_variance(df) -> float:
    if df.empty:
        return 0.0
    df = _daily_totals(df)
    variance = df["mps_plan"].pct_change().abs().dropna()
    if variance.empty:
        return 0.0
    return variance.tail(14).mean() * 100


def calculate_order_gap_rate(df) -> float:
    if df.empty:
        return 0.0
    df = _daily_totals(df)
    actual_total = df["actual_order"].sum()
    if actual_total == 0:
        return 0.0
    return abs(df["actual_order"].sum() - df["sales_forecast"].sum()) / actual_total * 100


def calculate_mps_adherence(df) -> float:
    if df.empty:
        return 0.0
    df = _daily_totals(df)
    plan_total = df["mps_plan"].sum()
    if plan_total == 0:
        return 0.0
    error_rate = abs(df["mps_actual"].sum() - plan_total) / plan_total
    return max(0.0, (1 - error_rate) * 100)


def calculate_on_time_rate(df) -> float:
    if df.empty:
        return 0.0
    rate = df["on_time"].mean()
    if rate <= 1:
        return rate * 100
    return rate


def calculate_inventory_turnover(df) -> float:
    if df.empty:
        return 0.0
    df = _daily_totals(df)
    average_inventory = df["inventory"].mean()
    if average_inventory == 0:
        return 0.0
    days = max(1, df["date"].nunique())
    return (df["shipments"].sum() / average_inventory) * (30 / days)


def calculate_bullwhip(df) -> float:
    if df.empty:
        return 0.0
    df = _daily_totals(df)
    demand_var = df["customer_forecast"].pct_change().dropna().var()
    order_var = df["actual_order"].pct_change().dropna().var()
    if demand_var == 0 or np.isnan(demand_var):
        return 0.0
    return order_var / demand_var


def get_kpi_summary(df) -> dict[str, str]:
    current_df, previous_df = _split_current_previous(df)
    forecast_accuracy = calculate_forecast_accuracy(df)
    forecast_bias = calculate_forecast_bias(df)
    mps_variance = calculate_mps_variance(df)
    order_gap_rate = calculate_order_gap_rate(df)
    mps_adherence = calculate_mps_adherence(df)
    on_time_rate = calculate_on_time_rate(df)
    inventory_turnover = calculate_inventory_turnover(df)
    bullwhip = calculate_bullwhip(df)

    previous_forecast_accuracy = calculate_forecast_accuracy(previous_df)
    previous_order_gap_rate = calculate_order_gap_rate(previous_df)
    previous_mps_adherence = calculate_mps_adherence(previous_df)
    previous_on_time_rate = calculate_on_time_rate(previous_df)
    previous_inventory_turnover = calculate_inventory_turnover(previous_df)
    previous_bullwhip = calculate_bullwhip(previous_df)

    return {
        "forecast_accuracy": f"{forecast_accuracy:.1f}%",
        "forecast_accuracy_value": forecast_accuracy,
        "forecast_delta": _delta_text(forecast_accuracy, previous_forecast_accuracy, unit="%p", higher_is_better=True),
        "forecast_bias": f"{forecast_bias:+.1f}%",
        "forecast_bias_delta": "0에 가까울수록 안정",
        "mps_variance": f"{mps_variance:.1f}%",
        "mps_variance_value": mps_variance,
        "mps_delta": "낮을수록 안정",
        "order_gap_rate": f"{order_gap_rate:.1f}%",
        "order_gap_rate_value": order_gap_rate,
        "order_gap_delta": _delta_text(order_gap_rate, previous_order_gap_rate, unit="%p", higher_is_better=False),
        "mps_adherence": f"{mps_adherence:.1f}%",
        "mps_adherence_value": mps_adherence,
        "mps_adherence_delta": _delta_text(mps_adherence, previous_mps_adherence, unit="%p", higher_is_better=True),
        "on_time_rate": f"{on_time_rate:.1f}%",
        "on_time_rate_value": on_time_rate,
        "on_time_delta": _delta_text(on_time_rate, previous_on_time_rate, unit="%p", higher_is_better=True),
        "inventory_turnover": f"{inventory_turnover:.1f}회",
        "inventory_turnover_value": inventory_turnover,
        "inventory_delta": _delta_text(inventory_turnover, previous_inventory_turnover, unit="회", higher_is_better=True),
        "bullwhip": f"{bullwhip:.2f}",
        "bullwhip_value": bullwhip,
        "bullwhip_delta": _delta_text(bullwhip, previous_bullwhip, unit="", higher_is_better=False),
    }


def _split_current_previous(df):
    if df.empty:
        return df, df
    daily = _daily_totals(df)
    period = min(14, max(1, len(daily) // 2))
    current_dates = daily["date"].tail(period)
    previous_dates = daily["date"].iloc[-period * 2 : -period]
    current_df = df[df["date"].isin(current_dates)]
    previous_df = df[df["date"].isin(previous_dates)]
    return current_df, previous_df


def _delta_text(current: float, previous: float, unit: str, higher_is_better: bool) -> str:
    if previous == 0 or np.isnan(previous):
        return "기준값 없음"
    diff = current - previous
    symbol = "+" if diff >= 0 else ""
    if abs(diff) < 0.05:
        return f"변동 없음 vs 직전"
    improved = diff > 0 if higher_is_better else diff < 0
    label = "개선" if improved else "악화"
    return f"{label} {symbol}{diff:.1f}{unit} vs 직전"
