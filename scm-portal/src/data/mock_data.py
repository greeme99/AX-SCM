from datetime import datetime

import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data
def generate_mock_data(days: int = 60) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    dates = pd.date_range(end=datetime.today().date(), periods=days, freq="D")
    products = ["P001", "P002", "P003", "P004"]
    customers = ["C001", "C002", "C003"]
    product_factor = {"P001": 1.20, "P002": 1.00, "P003": 0.82, "P004": 0.68}
    customer_factor = {"C001": 1.15, "C002": 0.95, "C003": 0.78}

    rows = []
    for product in products:
        for customer in customers:
            scale = product_factor[product] * customer_factor[customer]
            trend = np.linspace(0, 120, days)
            seasonality = 95 * np.sin(np.linspace(0, 4 * np.pi, days) + products.index(product) * 0.4)
            base_demand = (760 + trend + seasonality) * scale

            customer_forecast = base_demand + rng.normal(0, 45, days)
            sales_forecast = base_demand * rng.normal(0.99, 0.035, days) + rng.normal(0, 38, days)
            actual_order = base_demand + rng.normal(0, 62, days)
            mps_plan = sales_forecast * 1.03 + rng.normal(0, 36, days)
            mps_actual = mps_plan - rng.normal(18, 48, days)
            shipments = np.minimum(mps_actual + rng.normal(12, 32, days), actual_order + rng.normal(0, 35, days))
            inventory = 1200 * scale + np.cumsum(mps_actual - shipments)

            for idx, date in enumerate(dates):
                rows.append(
                    {
                        "date": date,
                        "product": product,
                        "customer": customer,
                        "customer_forecast": round(max(customer_forecast[idx], 100)),
                        "sales_forecast": round(max(sales_forecast[idx], 100)),
                        "actual_order": round(max(actual_order[idx], 100)),
                        "mps_plan": round(max(mps_plan[idx], 100)),
                        "mps_actual": round(max(mps_actual[idx], 100)),
                        "shipments": round(max(shipments[idx], 100)),
                        "inventory": round(max(inventory[idx], 100)),
                        "on_time": rng.choice([True, False], p=[0.93, 0.07]),
                    }
                )

    return pd.DataFrame(rows)
