import pandas as pd

from src.components.filters import render_data_source_selector, render_sidebar_filters
from src.data.filters import apply_filters
from src.data.source import SchemaReport, load_dashboard_data


def prepare_dashboard_context(active_menu: str, include_severity: bool = False) -> tuple[pd.DataFrame, dict, SchemaReport]:
    uploaded_file = render_data_source_selector()
    source_df, schema_report = load_dashboard_data(uploaded_file)
    product_options = _sorted_options(source_df, "product")
    customer_options = _sorted_options(source_df, "customer")
    filters = render_sidebar_filters(
        product_options=product_options,
        customer_options=customer_options,
        include_severity=include_severity,
        active_menu=active_menu,
    )
    filtered_df = apply_filters(source_df, filters) if schema_report.is_valid else source_df
    return filtered_df, filters, schema_report


def _sorted_options(df: pd.DataFrame, column: str) -> list[str]:
    if df.empty or column not in df.columns:
        return []
    return sorted(df[column].dropna().astype(str).unique().tolist())
