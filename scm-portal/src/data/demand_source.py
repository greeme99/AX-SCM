from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pandas as pd


CUSTOMER_FORECAST_REQUIRED = {
    "기준주",
    "고객코드",
    "고객사",
    "제품코드",
    "제품명",
    "고객예측수량",
}
SALES_FORECAST_REQUIRED = {
    "기준주",
    "고객코드",
    "고객사",
    "제품코드",
    "제품명",
    "영업예측수량",
}
ACTUAL_ORDER_REQUIRED = {
    "주문일자",
    "고객코드",
    "고객사",
    "제품코드",
    "제품명",
    "주문수량",
}


DEMAND_TEMPLATE_ROWS = {
    "고객예측": {
        "기준주": "2026-01-05",
        "고객코드": "C001",
        "고객사": "Sample Customer",
        "제품코드": "P001",
        "제품명": "Sample Product",
        "고객예측수량": 1000,
    },
    "영업예측": {
        "기준주": "2026-01-05",
        "고객코드": "C001",
        "고객사": "Sample Customer",
        "제품코드": "P001",
        "제품명": "Sample Product",
        "영업예측수량": 980,
    },
    "실제주문": {
        "주문일자": "2026-01-05",
        "고객코드": "C001",
        "고객사": "Sample Customer",
        "제품코드": "P001",
        "제품명": "Sample Product",
        "주문수량": 960,
    },
}


@dataclass
class DemandSchemaReport:
    source_names: dict[str, str]
    source_rows: dict[str, int]
    missing_required: dict[str, list[str]]
    invalid_numeric: dict[str, list[str]]
    invalid_dates: dict[str, int]
    merged_rows: int
    unmatched_rows: int

    @property
    def is_valid(self) -> bool:
        return (
            not any(self.missing_required.values())
            and not any(self.invalid_numeric.values())
            and not any(self.invalid_dates.values())
        )

    @property
    def status_text(self) -> str:
        return "정상" if self.is_valid else "확인 필요"


def load_demand_data(
    customer_file: BinaryIO | None = None,
    sales_file: BinaryIO | None = None,
    order_file: BinaryIO | None = None,
) -> tuple[pd.DataFrame, DemandSchemaReport]:
    customer_raw = _read_csv(customer_file, "고객예측.csv")
    sales_raw = _read_csv(sales_file, "영업예측.csv")
    order_raw = _read_csv(order_file, "실제주문.csv")

    missing_required = {
        "고객예측": _missing(customer_raw, CUSTOMER_FORECAST_REQUIRED),
        "영업예측": _missing(sales_raw, SALES_FORECAST_REQUIRED),
        "실제주문": _missing(order_raw, ACTUAL_ORDER_REQUIRED),
    }
    invalid_numeric = {
        "고객예측": _invalid_numeric(customer_raw, ["고객예측수량"]),
        "영업예측": _invalid_numeric(sales_raw, ["영업예측수량"]),
        "실제주문": _invalid_numeric(order_raw, ["주문수량"]),
    }
    invalid_dates = {
        "고객예측": _invalid_dates(customer_raw, "기준주"),
        "영업예측": _invalid_dates(sales_raw, "기준주"),
        "실제주문": _invalid_dates(order_raw, "주문일자"),
    }

    report = DemandSchemaReport(
        source_names={
            "고객예측": customer_file.name if customer_file else "sample data/고객예측.csv",
            "영업예측": sales_file.name if sales_file else "sample data/영업예측.csv",
            "실제주문": order_file.name if order_file else "sample data/실제주문.csv",
        },
        source_rows={
            "고객예측": len(customer_raw),
            "영업예측": len(sales_raw),
            "실제주문": len(order_raw),
        },
        missing_required=missing_required,
        invalid_numeric=invalid_numeric,
        invalid_dates=invalid_dates,
        merged_rows=0,
        unmatched_rows=0,
    )

    if not report.is_valid:
        return pd.DataFrame(), report

    demand_df = _merge_demand_sources(customer_raw, sales_raw, order_raw)
    unmatched_rows = int(
        demand_df[["customer_forecast", "sales_forecast", "actual_order"]].isna().any(axis=1).sum()
    )
    demand_df = _fill_operational_placeholders(demand_df)

    report.merged_rows = len(demand_df)
    report.unmatched_rows = unmatched_rows
    return demand_df, report


def build_demand_template_csv(name: str) -> bytes:
    return pd.DataFrame([DEMAND_TEMPLATE_ROWS[name]]).to_csv(index=False).encode("utf-8-sig")


def _merge_demand_sources(customer_raw: pd.DataFrame, sales_raw: pd.DataFrame, order_raw: pd.DataFrame) -> pd.DataFrame:
    customer = customer_raw.copy()
    sales = sales_raw.copy()
    orders = order_raw.copy()

    customer["date"] = pd.to_datetime(customer["기준주"], errors="coerce")
    sales["date"] = pd.to_datetime(sales["기준주"], errors="coerce")
    orders["date"] = _week_start(pd.to_datetime(orders["주문일자"], errors="coerce"))

    key = ["date", "고객코드", "고객사", "제품코드", "제품명"]

    customer = customer[key + ["고객예측수량"]].rename(columns={"고객예측수량": "customer_forecast"})
    sales = sales[key + ["영업예측수량"]].rename(columns={"영업예측수량": "sales_forecast"})
    orders = (
        orders[key + ["주문수량"]]
        .rename(columns={"주문수량": "actual_order"})
        .groupby(key, as_index=False)["actual_order"]
        .sum()
    )

    merged = customer.merge(sales, on=key, how="outer").merge(orders, on=key, how="outer")
    merged = merged.rename(
        columns={
            "고객코드": "customer",
            "고객사": "customer_name",
            "제품코드": "product",
            "제품명": "product_name",
        }
    )
    return merged.sort_values("date")


def _fill_operational_placeholders(df: pd.DataFrame) -> pd.DataFrame:
    filled = df.copy()
    for column in ["customer_forecast", "sales_forecast", "actual_order"]:
        filled[column] = pd.to_numeric(filled[column], errors="coerce").fillna(0)

    filled["mps_plan"] = filled["sales_forecast"]
    filled["mps_actual"] = filled["actual_order"]
    filled["shipments"] = filled["actual_order"]
    filled["inventory"] = (filled["sales_forecast"] * 0.45).round()
    filled["safety_inventory"] = (filled["sales_forecast"] * 0.25).round()
    filled["on_time"] = 1.0
    filled["exception_level"] = "정상"
    filled["exception_message"] = ""
    return filled


def _read_csv(uploaded_file: BinaryIO | None, sample_name: str) -> pd.DataFrame:
    if uploaded_file:
        return pd.read_csv(uploaded_file, encoding="utf-8-sig")
    sample_path = Path(__file__).resolve().parents[3] / "sample data" / sample_name
    return pd.read_csv(sample_path, encoding="utf-8-sig")


def _week_start(series: pd.Series) -> pd.Series:
    return series - pd.to_timedelta(series.dt.weekday, unit="D")


def _missing(df: pd.DataFrame, required: set[str]) -> list[str]:
    return sorted(required - set(df.columns))


def _invalid_numeric(df: pd.DataFrame, columns: list[str]) -> list[str]:
    invalid = []
    for column in columns:
        if column in df.columns:
            converted = pd.to_numeric(df[column], errors="coerce")
            if converted.isna().any() and df[column].notna().any():
                invalid.append(column)
    return invalid


def _invalid_dates(df: pd.DataFrame, column: str) -> int:
    if column not in df.columns:
        return len(df)
    return int(pd.to_datetime(df[column], errors="coerce").isna().sum())
