from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pandas as pd
import streamlit as st


REQUIRED_COLUMNS = {
    "기준주",
    "고객코드",
    "고객사",
    "제품코드",
    "제품명",
    "고객예측수량",
    "영업예측수량",
    "실제주문수량",
    "MPS계획수량",
    "MPS실적수량",
    "출고수량",
    "기말재고수량",
}

OPTIONAL_COLUMNS = {
    "안전재고수량",
    "출고달성율",
    "예외레벨",
    "예외메시지",
}

TEMPLATE_COLUMNS = [
    "기준주",
    "고객코드",
    "고객사",
    "제품코드",
    "제품명",
    "고객예측수량",
    "영업예측수량",
    "실제주문수량",
    "MPS계획수량",
    "MPS실적수량",
    "출고수량",
    "기말재고수량",
    "안전재고수량",
    "출고달성율",
    "예외레벨",
    "예외메시지",
]

NUMERIC_COLUMNS = [
    "고객예측수량",
    "영업예측수량",
    "실제주문수량",
    "MPS계획수량",
    "MPS실적수량",
    "출고수량",
    "기말재고수량",
    "안전재고수량",
    "출고달성율",
]


@dataclass
class SchemaReport:
    source_name: str
    row_count: int
    column_count: int
    missing_required: list[str]
    missing_optional: list[str]
    invalid_numeric: list[str]
    invalid_dates: int

    @property
    def is_valid(self) -> bool:
        return not self.missing_required and not self.invalid_numeric and self.invalid_dates == 0

    @property
    def status_text(self) -> str:
        return "정상" if self.is_valid else "확인 필요"


def load_dashboard_data(uploaded_file: BinaryIO | None = None) -> tuple[pd.DataFrame, SchemaReport]:
    source_name = uploaded_file.name if uploaded_file else "sample data/통합업로드.csv"
    raw = _read_uploaded_file(uploaded_file) if uploaded_file else _read_default_integrated_sample()
    report = validate_integrated_schema(raw, source_name)

    if report.missing_required:
        return pd.DataFrame(), report

    normalized = normalize_integrated_data(raw)
    return normalized, report


def build_integrated_template_csv() -> bytes:
    example = {
        "기준주": "2026-01-05",
        "고객코드": "C001",
        "고객사": "Sample Customer",
        "제품코드": "P001",
        "제품명": "Sample Product",
        "고객예측수량": 1000,
        "영업예측수량": 980,
        "실제주문수량": 960,
        "MPS계획수량": 970,
        "MPS실적수량": 955,
        "출고수량": 950,
        "기말재고수량": 300,
        "안전재고수량": 250,
        "출고달성율": 0.99,
        "예외레벨": "정상",
        "예외메시지": "",
    }
    return pd.DataFrame([example], columns=TEMPLATE_COLUMNS).to_csv(index=False).encode("utf-8-sig")


def validate_integrated_schema(raw: pd.DataFrame, source_name: str) -> SchemaReport:
    columns = set(raw.columns)
    missing_required = sorted(REQUIRED_COLUMNS - columns)
    missing_optional = sorted(OPTIONAL_COLUMNS - columns)
    invalid_numeric = []

    for column in NUMERIC_COLUMNS:
        if column in raw.columns:
            converted = pd.to_numeric(raw[column], errors="coerce")
            if converted.isna().any() and raw[column].notna().any():
                invalid_numeric.append(column)

    if "기준주" in raw.columns:
        parsed_dates = pd.to_datetime(raw["기준주"], errors="coerce")
        invalid_dates = int(parsed_dates.isna().sum())
    else:
        invalid_dates = len(raw)

    return SchemaReport(
        source_name=source_name,
        row_count=len(raw),
        column_count=len(raw.columns),
        missing_required=missing_required,
        missing_optional=missing_optional,
        invalid_numeric=invalid_numeric,
        invalid_dates=invalid_dates,
    )


def normalize_integrated_data(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    for column in NUMERIC_COLUMNS:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0)

    normalized = pd.DataFrame(
        {
            "date": pd.to_datetime(df["기준주"], errors="coerce"),
            "customer": df["고객코드"].astype(str),
            "customer_name": df["고객사"].astype(str),
            "product": df["제품코드"].astype(str),
            "product_name": df["제품명"].astype(str),
            "customer_forecast": df["고객예측수량"],
            "sales_forecast": df["영업예측수량"],
            "actual_order": df["실제주문수량"],
            "mps_plan": df["MPS계획수량"],
            "mps_actual": df["MPS실적수량"],
            "shipments": df["출고수량"],
            "inventory": df["기말재고수량"],
            "safety_inventory": df["안전재고수량"] if "안전재고수량" in df.columns else 0,
            "on_time": _derive_on_time(df),
            "exception_level": df["예외레벨"] if "예외레벨" in df.columns else "정상",
            "exception_message": df["예외메시지"] if "예외메시지" in df.columns else "",
        }
    )
    return normalized.dropna(subset=["date"]).sort_values("date")


def _derive_on_time(df: pd.DataFrame) -> pd.Series:
    if "출고달성율" in df.columns:
        return pd.to_numeric(df["출고달성율"], errors="coerce").fillna(0).clip(lower=0)
    order = pd.to_numeric(df["실제주문수량"], errors="coerce").replace(0, pd.NA)
    shipments = pd.to_numeric(df["출고수량"], errors="coerce").fillna(0)
    return (shipments / order).fillna(0).clip(lower=0)


@st.cache_data(show_spinner=False)
def _read_default_integrated_sample() -> pd.DataFrame:
    sample_path = Path(__file__).resolve().parents[3] / "sample data" / "통합업로드.csv"
    return pd.read_csv(sample_path, encoding="utf-8-sig")


def _read_uploaded_file(uploaded_file: BinaryIO) -> pd.DataFrame:
    return pd.read_csv(uploaded_file, encoding="utf-8-sig")
