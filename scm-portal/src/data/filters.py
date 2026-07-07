from datetime import timedelta

import pandas as pd


def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    filtered = df.copy()

    product = filters.get("product", "전체")
    customer = filters.get("customer", "전체")
    period = filters.get("period", "최근 60일")

    if product != "전체":
        filtered = filtered[filtered["product"] == product]
    if customer != "전체":
        filtered = filtered[filtered["customer"] == customer]

    days = _period_to_days(period)
    if days:
        end_date = filtered["date"].max()
        start_date = end_date - timedelta(days=days - 1)
        filtered = filtered[filtered["date"] >= start_date]

    return filtered.sort_values("date")


def _period_to_days(period: str) -> int | None:
    if period == "최근 90일":
        return 90
    if period == "최근 60일":
        return 60
    if period == "최근 30일":
        return 30
    if period == "최근 7일":
        return 7
    return None
