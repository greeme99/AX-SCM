import plotly.graph_objects as go

from src.services.settings_service import get_settings
from src.utils.constants import COLORS


CHART_FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
TEXT_COLOR = "#0f172a"
MUTED_COLOR = "#64748b"
GRID_COLOR = "#e2e8f0"
LINE_COLOR = "#cbd5e1"
CARD_BG = "#ffffff"
BAR_BORDER = "rgba(15, 23, 42, 0.10)"
MARKER_BORDER = "#ffffff"


def _sap_week_label(dates):
    return dates.dt.isocalendar().week.astype(int).map(lambda week: f"W{week:02d}")


def _daily_totals(df):
    daily = (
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
    daily["week_label"] = _sap_week_label(daily["date"])
    return daily


def _base_layout(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        template="plotly_white",
        hovermode="x unified",
        font=dict(family=CHART_FONT, color=TEXT_COLOR, size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.04,
            xanchor="left",
            x=0,
            bgcolor="rgba(255, 255, 255, 0.86)",
            bordercolor=GRID_COLOR,
            borderwidth=1,
            font=dict(size=11, color="#334155"),
            itemwidth=30,
        ),
        margin=dict(l=18, r=18, t=46, b=28),
        plot_bgcolor=CARD_BG,
        paper_bgcolor=CARD_BG,
        bargap=0.22,
        bargroupgap=0.08,
        uniformtext_minsize=10,
        uniformtext_mode="hide",
        hoverlabel=dict(
            bgcolor="#111827",
            bordercolor="#111827",
            font=dict(family=CHART_FONT, color="#ffffff", size=12),
        ),
    )
    fig.update_xaxes(
        type="category",
        tickangle=0,
        showgrid=False,
        showline=True,
        linewidth=1,
        linecolor=LINE_COLOR,
        zeroline=False,
        automargin=True,
        tickfont=dict(color=MUTED_COLOR, size=11),
        title_font=dict(color="#475569", size=12),
    )
    fig.update_yaxes(
        gridcolor=GRID_COLOR,
        zerolinecolor=LINE_COLOR,
        showline=False,
        automargin=True,
        tickfont=dict(color=MUTED_COLOR, size=11),
        title_font=dict(color="#475569", size=12),
    )
    fig.update_traces(
        selector=dict(type="bar"),
        opacity=0.9,
        marker_line=dict(color=BAR_BORDER, width=1),
        hovertemplate="%{x}<br>%{y:,.1f}<extra>%{fullData.name}</extra>",
    )
    fig.update_traces(
        selector=dict(type="scatter"),
        marker=dict(size=7, line=dict(color=MARKER_BORDER, width=1.5)),
        hovertemplate="%{x}<br>%{y:,.1f}<extra>%{fullData.name}</extra>",
    )
    return fig


def _secondary_axis(title: str, ticksuffix: str = "", axis_range: list[int] | None = None) -> dict:
    axis = dict(
        title=title,
        overlaying="y",
        side="right",
        ticksuffix=ticksuffix,
        showgrid=False,
        zeroline=False,
        tickfont=dict(color=MUTED_COLOR, size=11),
        title_font=dict(color="#475569", size=12),
    )
    if axis_range is not None:
        axis["range"] = axis_range
    return axis


def _zero_line(fig: go.Figure) -> None:
    fig.add_hline(y=0, line_width=1, line_color=LINE_COLOR, opacity=0.9)


def _padded_range(*series) -> list[float] | None:
    values = []
    for item in series:
        values.extend([float(v) for v in item if v is not None])
    if not values:
        return None
    low = min(values)
    high = max(values)
    if low == high:
        pad = max(abs(high) * 0.08, 10)
    else:
        pad = (high - low) * 0.12
    return [low - pad, high + pad]


def forecast_chart(df) -> go.Figure:
    df = _daily_totals(df)
    x = df["week_label"]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x,
            y=df["customer_forecast"],
            mode="lines+markers",
            name="고객예측",
            line=dict(color=COLORS["info"], width=3.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=df["sales_forecast"],
            mode="lines+markers",
            name="영업예측",
            line=dict(color=COLORS["success"], width=3.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=df["actual_order"],
            mode="lines+markers",
            name="실제주문",
            line=dict(color=COLORS["danger"], width=3.2),
        )
    )
    fig.update_layout(yaxis=dict(range=_padded_range(df["customer_forecast"], df["sales_forecast"], df["actual_order"])))
    return _base_layout(fig, 380)


def forecast_scenario_chart(df, scenario_df, adjusted_df=None) -> go.Figure:
    baseline = _daily_totals(df)
    scenario = _daily_totals(scenario_df)
    adjusted = _daily_totals(adjusted_df) if adjusted_df is not None else None
    x = baseline["week_label"]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x,
            y=baseline["actual_order"],
            mode="lines+markers",
            name="실제주문",
            line=dict(color=COLORS["danger"], width=3.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=baseline["sales_forecast"],
            mode="lines+markers",
            name="기준 영업예측",
            line=dict(color=COLORS["success"], width=2.8),
        )
    )
    if adjusted is not None:
        fig.add_trace(
            go.Scatter(
                x=x,
                y=adjusted["sales_forecast"],
                mode="lines+markers",
                name="조정 예측",
                line=dict(color=COLORS["warning"], width=3.3),
            )
        )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=scenario["sales_forecast"],
            mode="lines+markers",
            name="시나리오 수요",
            line=dict(color=COLORS["info"], width=3.6, dash="dash"),
            fill="tonexty",
            fillcolor="rgba(59, 130, 246, 0.12)",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=baseline["customer_forecast"],
            mode="lines",
            name="고객예측",
            line=dict(color=COLORS["neutral"], width=2, dash="dot"),
        )
    )
    fig.update_layout(
        yaxis=dict(
            range=_padded_range(
                baseline["customer_forecast"],
                baseline["sales_forecast"],
                baseline["actual_order"],
                scenario["sales_forecast"],
                adjusted["sales_forecast"] if adjusted is not None else [],
            )
        )
    )
    return _base_layout(fig, 400)


def forecast_error_chart(df) -> go.Figure:
    df = _daily_totals(df)
    error = df["sales_forecast"] - df["actual_order"]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["week_label"],
            y=error,
            name="영업예측 오차",
            marker_color=[COLORS["warning"] if value > 0 else COLORS["info"] for value in error],
        )
    )
    _zero_line(fig)
    return _base_layout(fig, 320)


def customer_forecast_change_chart(df) -> go.Figure:
    daily = _daily_totals(df)
    daily["previous_customer_forecast"] = daily["customer_forecast"].shift(1)
    daily["change"] = daily["customer_forecast"] - daily["previous_customer_forecast"]
    colors = [COLORS["success"] if value >= 0 else COLORS["danger"] for value in daily["change"].fillna(0)]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=daily["week_label"],
            y=daily["change"].fillna(0),
            name="고객예측 변동",
            marker_color=colors,
        )
    )
    _zero_line(fig)
    return _base_layout(fig, 340)


def customer_forecast_by_product_chart(df) -> go.Figure:
    product = (
        df.groupby("product_name", as_index=False)["customer_forecast"]
        .sum()
        .sort_values("customer_forecast", ascending=True)
        .tail(10)
    )
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=product["customer_forecast"],
            y=product["product_name"],
            orientation="h",
            name="고객예측수량",
            marker_color=COLORS["info"],
        )
    )
    fig.update_layout(yaxis=dict(tickfont=dict(size=11)))
    return _base_layout(fig, 360)


def forecast_bias_area_chart(df) -> go.Figure:
    daily = _daily_totals(df)
    daily["bias"] = daily["sales_forecast"] - daily["actual_order"]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["bias"],
            fill="tozeroy",
            mode="lines+markers",
            name="예측 편향",
            line=dict(color=COLORS["warning"], width=3.2),
            fillcolor="rgba(245, 158, 11, 0.16)",
        )
    )
    _zero_line(fig)
    return _base_layout(fig, 340)


def forecast_accuracy_by_product_chart(df) -> go.Figure:
    settings = get_settings()
    product = (
        df.groupby("product_name", as_index=False)
        .agg({"sales_forecast": "sum", "actual_order": "sum"})
        .sort_values("product_name")
    )
    actual = product["actual_order"].replace(0, None)
    product["accuracy"] = (1 - (product["sales_forecast"] - product["actual_order"]).abs() / actual).clip(lower=0) * 100
    product = product.sort_values("accuracy", ascending=True)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=product["accuracy"],
            y=product["product_name"],
            orientation="h",
            name="예측 정확도",
            marker_color=COLORS["success"],
        )
    )
    fig.add_vline(
        x=settings["forecast_accuracy_danger"],
        line_dash="dash",
        line_color=COLORS["danger"],
        annotation_text=f"경고 {settings['forecast_accuracy_danger']:.0f}%",
    )
    fig.update_layout(xaxis=dict(range=[0, 105], ticksuffix="%"), yaxis=dict(tickfont=dict(size=11)))
    return _base_layout(fig, 360)


def mps_chart(df) -> go.Figure:
    recent = _daily_totals(df).tail(14)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=recent["week_label"],
            y=recent["mps_plan"],
            name="MPS 계획",
            marker_color=COLORS["info"],
        )
    )
    fig.add_trace(
        go.Bar(
            x=recent["week_label"],
            y=recent["mps_actual"],
            name="MPS 실적",
            marker_color=COLORS["neutral"],
        )
    )
    fig.update_layout(barmode="group")
    return _base_layout(fig, 350)


def supply_impact_mps_chart(impact_df) -> go.Figure:
    recent = (
        impact_df.groupby("date", as_index=False)
        .agg(
            {
                "mps_plan": "sum",
                "mps_actual": "sum",
                "required_mps": "sum",
                "reflected_mps": "sum",
            }
        )
        .sort_values("date")
        .tail(14)
    )
    recent["week_label"] = _sap_week_label(recent["date"])
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=recent["week_label"],
            y=recent["mps_plan"],
            name="기준 MPS 계획",
            marker_color=COLORS["info"],
        )
    )
    fig.add_trace(
        go.Bar(
            x=recent["week_label"],
            y=recent["mps_actual"],
            name="MPS 실적",
            marker_color=COLORS["neutral"],
        )
    )
    fig.add_trace(
        go.Scatter(
            x=recent["week_label"],
            y=recent["required_mps"],
            mode="lines+markers",
            name="조정 필요 MPS",
            line=dict(color=COLORS["warning"], width=3.3),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=recent["week_label"],
            y=recent["reflected_mps"],
            mode="lines+markers",
            name="생산 반영 MPS",
            line=dict(color=COLORS["success"], width=3.3, dash="dash"),
        )
    )
    fig.update_layout(
        barmode="group",
        yaxis=dict(
            range=_padded_range(
                recent["mps_plan"],
                recent["mps_actual"],
                recent["required_mps"],
                recent["reflected_mps"],
            )
        ),
    )
    return _base_layout(fig, 390)


def mps_variance_chart(df) -> go.Figure:
    settings = get_settings()
    df = _daily_totals(df)
    variance = df["mps_plan"].pct_change().abs().fillna(0) * 100
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["week_label"],
            y=variance,
            mode="lines+markers",
            name="MPS 변동율",
            line=dict(color=COLORS["warning"], width=3.2),
        )
    )
    fig.add_hline(
        y=settings["mps_variance_danger"],
        line_dash="dash",
        line_color=COLORS["danger"],
        annotation_text=f"경고 {settings['mps_variance_danger']:.0f}%",
    )
    return _base_layout(fig, 320)


def mps_change_history_chart(df) -> go.Figure:
    daily = _daily_totals(df)
    daily["mps_change"] = daily["mps_plan"].diff().fillna(0)
    daily["mps_change_rate"] = daily["mps_plan"].pct_change().fillna(0) * 100
    colors = [COLORS["success"] if value >= 0 else COLORS["danger"] for value in daily["mps_change"]]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=daily["week_label"],
            y=daily["mps_change"],
            name="MPS 계획 증감",
            marker_color=colors,
            yaxis="y",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["mps_change_rate"],
            mode="lines+markers",
            name="변동율",
            line=dict(color=COLORS["warning"], width=3.2),
            yaxis="y2",
        )
    )
    _zero_line(fig)
    fig.update_layout(
        yaxis=dict(title="계획 증감 수량"),
        yaxis2=_secondary_axis("변동율", "%"),
    )
    return _base_layout(fig, 360)


def production_adherence_chart(df) -> go.Figure:
    daily = _daily_totals(df)
    plan = daily["mps_plan"].replace(0, None)
    daily["adherence"] = (daily["mps_actual"] / plan * 100).fillna(0).clip(upper=140)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=daily["week_label"],
            y=daily["mps_actual"],
            name="생산 실적",
            marker_color=COLORS["success"],
            yaxis="y",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["adherence"],
            mode="lines+markers",
            name="계획 준수율",
            line=dict(color=COLORS["info"], width=3.2),
            yaxis="y2",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["mps_plan"],
            mode="lines",
            name="MPS 계획",
            line=dict(color=COLORS["neutral"], width=2, dash="dash"),
            yaxis="y",
        )
    )
    fig.update_layout(
        yaxis=dict(title="수량"),
        yaxis2=_secondary_axis("준수율", "%", [0, 140]),
    )
    return _base_layout(fig, 360)


def shipment_on_time_chart(df) -> go.Figure:
    settings = get_settings()
    daily = _daily_totals(df)
    rate = daily["on_time"]
    daily["on_time_rate"] = rate * 100 if rate.max() <= 1 else rate

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=daily["week_label"],
            y=daily["shipments"],
            name="출고수량",
            marker_color=COLORS["neutral"],
            yaxis="y",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["on_time_rate"],
            mode="lines+markers",
            name="출고 달성율",
            line=dict(color=COLORS["success"], width=3.2),
            yaxis="y2",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=[settings["on_time_target"]] * len(daily),
            mode="lines",
            name=f"목표 {settings['on_time_target']:.0f}%",
            line=dict(color=COLORS["danger"], width=2, dash="dash"),
            yaxis="y2",
        )
    )
    fig.update_layout(
        yaxis=dict(title="출고수량"),
        yaxis2=_secondary_axis("달성율", "%", [0, 120]),
    )
    return _base_layout(fig, 360)


def inventory_turnover_chart(df) -> go.Figure:
    daily = _daily_totals(df)
    avg_inventory = daily["inventory"].replace(0, None)
    daily["turnover"] = (daily["shipments"] / avg_inventory * 4).fillna(0)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=daily["week_label"],
            y=daily["shipments"],
            name="출고수량",
            marker_color=COLORS["info"],
            yaxis="y",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["turnover"],
            mode="lines+markers",
            name="재고 회전율",
            line=dict(color=COLORS["success"], width=3.2),
            yaxis="y2",
        )
    )
    fig.update_layout(
        yaxis=dict(title="출고수량"),
        yaxis2=_secondary_axis("회전율", "회"),
    )
    return _base_layout(fig, 360)


def inventory_vs_safety_chart(df) -> go.Figure:
    daily = (
        df.groupby("date", as_index=False)
        .agg({"inventory": "sum", "safety_inventory": "sum", "shipments": "sum"})
        .sort_values("date")
    )
    daily["week_label"] = _sap_week_label(daily["date"])

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["inventory"],
            mode="lines+markers",
            name="기말재고",
            line=dict(color=COLORS["info"], width=3.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["safety_inventory"],
            mode="lines",
            name="안전재고",
            line=dict(color=COLORS["danger"], width=2, dash="dash"),
        )
    )
    return _base_layout(fig, 340)


def v2_inventory_stock_chart(inventory_df) -> go.Figure:
    daily = (
        inventory_df.groupby("기준일", as_index=False)
        .agg({"기말재고": "sum", "가용재고": "sum", "안전재고": "sum", "부족위험수량": "sum", "과잉재고수량": "sum"})
        .sort_values("기준일")
    )
    daily["week_label"] = _sap_week_label(daily["기준일"])

    fig = go.Figure()
    fig.add_trace(go.Bar(x=daily["week_label"], y=daily["기말재고"], name="기말재고", marker_color=COLORS["info"]))
    fig.add_trace(go.Bar(x=daily["week_label"], y=daily["가용재고"], name="가용재고", marker_color=COLORS["success"]))
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["안전재고"],
            mode="lines+markers",
            name="안전재고",
            line=dict(color=COLORS["danger"], width=2.8, dash="dash"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["부족위험수량"],
            mode="lines+markers",
            name="부족위험",
            line=dict(color=COLORS["warning"], width=3),
            yaxis="y2",
        )
    )
    fig.update_layout(barmode="group", yaxis=dict(title="재고수량"), yaxis2=_secondary_axis("부족위험"))
    return _base_layout(fig, 380)


def v2_inventory_dos_chart(inventory_df) -> go.Figure:
    daily = (
        inventory_df.groupby("기준일", as_index=False)
        .agg({"재고일수_DOS": "mean", "안전재고충족률": "mean"})
        .sort_values("기준일")
    )
    daily["week_label"] = _sap_week_label(daily["기준일"])

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["재고일수_DOS"],
            mode="lines+markers",
            name="재고일수",
            line=dict(color=COLORS["info"], width=3.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["안전재고충족률"],
            mode="lines+markers",
            name="안전재고 충족률",
            line=dict(color=COLORS["success"], width=3.2),
            yaxis="y2",
        )
    )
    fig.update_layout(yaxis=dict(title="일"), yaxis2=_secondary_axis("충족률", "%", [0, 130]))
    return _base_layout(fig, 340)


def v2_inventory_location_chart(inventory_df) -> go.Figure:
    location = (
        inventory_df.groupby("로케이션", as_index=False)
        .agg({"총재고금액": "sum", "기말재고": "sum", "부족위험수량": "sum"})
        .sort_values("총재고금액", ascending=True)
    )
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=location["총재고금액"],
            y=location["로케이션"],
            orientation="h",
            name="총재고금액",
            marker_color=COLORS["neutral"],
        )
    )
    fig.add_trace(
        go.Scatter(
            x=location["부족위험수량"],
            y=location["로케이션"],
            mode="markers",
            name="부족위험",
            marker=dict(color=COLORS["danger"], size=10, line=dict(color=MARKER_BORDER, width=1.5)),
            yaxis="y",
            xaxis="x2",
        )
    )
    fig.update_layout(xaxis=dict(title="재고금액"), xaxis2=dict(title="부족위험", overlaying="x", side="top", showgrid=False))
    return _base_layout(fig, 360)


def purchase_plan_execution_chart(purchase_po) -> go.Figure:
    weekly = (
        purchase_po.groupby("기준일", as_index=False)
        .agg({"구매계획수량": "sum", "발주수량": "sum", "입고실적수량": "sum"})
        .sort_values("기준일")
    )
    weekly["week_label"] = _sap_week_label(weekly["기준일"])

    fig = go.Figure()
    fig.add_trace(go.Bar(x=weekly["week_label"], y=weekly["구매계획수량"], name="구매계획", marker_color=COLORS["neutral"]))
    fig.add_trace(go.Bar(x=weekly["week_label"], y=weekly["발주수량"], name="발주", marker_color=COLORS["info"]))
    fig.add_trace(
        go.Scatter(
            x=weekly["week_label"],
            y=weekly["입고실적수량"],
            mode="lines+markers",
            name="입고실적",
            line=dict(color=COLORS["success"], width=3.2),
        )
    )
    fig.update_layout(barmode="group", yaxis=dict(title="수량"))
    return _base_layout(fig, 380)


def purchase_status_risk_chart(purchase_po) -> go.Figure:
    status = purchase_po.get("PO상태", "").astype(str).value_counts().reset_index()
    status.columns = ["PO상태", "건수"]
    risk = purchase_po.get("구매리스크레벨", "").astype(str).value_counts().reset_index()
    risk.columns = ["구매리스크레벨", "건수"]

    fig = go.Figure()
    fig.add_trace(go.Bar(x=status["PO상태"], y=status["건수"], name="PO 상태", marker_color=COLORS["info"]))
    fig.add_trace(
        go.Scatter(
            x=risk["구매리스크레벨"],
            y=risk["건수"],
            mode="markers+text",
            text=risk["건수"],
            textposition="top center",
            name="리스크 레벨",
            marker=dict(color=COLORS["danger"], size=13, line=dict(color=MARKER_BORDER, width=1.5)),
            yaxis="y2",
        )
    )
    fig.update_layout(yaxis=dict(title="PO 건수"), yaxis2=_secondary_axis("리스크 건수"))
    return _base_layout(fig, 340)


def supplier_delivery_chart(supplier_kpi) -> go.Figure:
    supplier = supplier_kpi.copy()
    supplier["납기준수율_pct"] = supplier["납기준수율"].astype(float) * 100
    supplier = supplier.sort_values("납기준수율_pct", ascending=True)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=supplier["납기준수율_pct"],
            y=supplier["공급사명"],
            orientation="h",
            name="납기준수율",
            marker_color=COLORS["success"],
        )
    )
    fig.add_trace(
        go.Scatter(
            x=supplier["미납기PO건수"],
            y=supplier["공급사명"],
            mode="markers+text",
            text=supplier["미납기PO건수"],
            textposition="middle right",
            name="미납기 PO",
            marker=dict(color=COLORS["warning"], size=11, line=dict(color=MARKER_BORDER, width=1.5)),
            xaxis="x2",
        )
    )
    fig.update_layout(
        xaxis=dict(title="납기준수율", ticksuffix="%", range=[0, max(100, float(supplier["납기준수율_pct"].max() or 0) + 10)]),
        xaxis2=dict(title="미납기 PO", overlaying="x", side="top", showgrid=False),
    )
    return _base_layout(fig, 360)


def strategy_progress_chart(portfolio) -> go.Figure:
    data = portfolio.sort_values("진척률", ascending=True)
    colors = data["상태"].map({"완료": COLORS["success"], "진행": COLORS["info"], "지연": COLORS["warning"], "위험": COLORS["danger"]}).fillna(COLORS["neutral"])
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=data["진척률"],
            y=data["전략과제"],
            orientation="h",
            name="진척률",
            marker_color=colors,
            text=data["진척률"].map(lambda value: f"{value:.0f}%"),
            textposition="auto",
        )
    )
    fig.update_layout(xaxis=dict(title="진척률", ticksuffix="%", range=[0, 100]), yaxis=dict(title=""))
    return _base_layout(fig, 360)


def strategy_impact_chart(portfolio) -> go.Figure:
    data = portfolio.sort_values("영향금액", ascending=False)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=data["전략과제"],
            y=data["영향금액"],
            name="영향금액",
            marker_color=COLORS["neutral"],
        )
    )
    fig.add_trace(
        go.Scatter(
            x=data["전략과제"],
            y=data["우선순위점수"],
            mode="lines+markers",
            name="우선순위 점수",
            line=dict(color=COLORS["danger"], width=3),
            yaxis="y2",
        )
    )
    fig.update_layout(yaxis=dict(title="영향금액"), yaxis2=_secondary_axis("우선순위"))
    return _base_layout(fig, 360)


def issue_type_level_chart(issues) -> go.Figure:
    pivot = issues.pivot_table(index="이슈유형", columns="리스크레벨", values="이슈ID", aggfunc="count", fill_value=0)
    pivot = pivot.reindex(columns=[column for column in ["Critical", "Warning", "Normal", "위험", "주의", "정상"] if column in pivot.columns])
    fig = go.Figure()
    color_map = {"Critical": COLORS["danger"], "위험": COLORS["danger"], "Warning": COLORS["warning"], "주의": COLORS["warning"], "Normal": COLORS["success"], "정상": COLORS["success"]}
    for column in pivot.columns:
        fig.add_trace(go.Bar(x=pivot.index, y=pivot[column], name=column, marker_color=color_map.get(column, COLORS["neutral"])))
    fig.update_layout(barmode="stack", yaxis=dict(title="이슈 건수"))
    return _base_layout(fig, 360)


def issue_week_trend_chart(issues) -> go.Figure:
    weekly = (
        issues.groupby(["기준주", "SLA상태"], as_index=False)
        .agg({"이슈ID": "count", "영향금액": "sum"})
        .rename(columns={"이슈ID": "건수"})
        .sort_values("기준주")
    )
    fig = go.Figure()
    for status, color in [("정상", COLORS["success"]), ("SLA 임박", COLORS["warning"]), ("SLA 초과", COLORS["danger"])]:
        data = weekly[weekly["SLA상태"] == status]
        if not data.empty:
            fig.add_trace(go.Bar(x=data["기준주"], y=data["건수"], name=status, marker_color=color))
    impact = weekly.groupby("기준주", as_index=False)["영향금액"].sum()
    fig.add_trace(
        go.Scatter(
            x=impact["기준주"],
            y=impact["영향금액"],
            mode="lines+markers",
            name="영향금액",
            line=dict(color=COLORS["neutral"], width=3),
            yaxis="y2",
        )
    )
    fig.update_layout(barmode="stack", yaxis=dict(title="이슈 건수"), yaxis2=_secondary_axis("영향금액"))
    return _base_layout(fig, 360)


def issue_owner_queue_chart(owner_queue) -> go.Figure:
    data = owner_queue.copy()
    data["담당"] = data["담당부서"].astype(str) + " / " + data["담당자"].astype(str)
    data = data.sort_values("전체", ascending=True)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=data["전체"], y=data["담당"], orientation="h", name="오픈 이슈", marker_color=COLORS["info"]))
    fig.add_trace(
        go.Scatter(
            x=data["SLA초과"],
            y=data["담당"],
            mode="markers+text",
            text=data["SLA초과"],
            textposition="middle right",
            name="SLA 초과",
            marker=dict(color=COLORS["danger"], size=11, line=dict(color=MARKER_BORDER, width=1.5)),
            xaxis="x2",
        )
    )
    fig.update_layout(xaxis=dict(title="오픈 이슈"), xaxis2=dict(title="SLA 초과", overlaying="x", side="top", showgrid=False))
    return _base_layout(fig, 360)


def action_status_chart(actions) -> go.Figure:
    status = actions.get("조치상태", "").astype(str).value_counts().reset_index()
    status.columns = ["조치상태", "건수"]
    sla = actions.get("SLA상태", "").astype(str).value_counts().reset_index()
    sla.columns = ["SLA상태", "건수"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=status["조치상태"], y=status["건수"], name="조치상태", marker_color=COLORS["info"]))
    fig.add_trace(
        go.Scatter(
            x=sla["SLA상태"],
            y=sla["건수"],
            mode="markers+text",
            text=sla["건수"],
            textposition="top center",
            name="SLA 상태",
            marker=dict(color=COLORS["danger"], size=13, line=dict(color=MARKER_BORDER, width=1.5)),
            yaxis="y2",
        )
    )
    fig.update_layout(yaxis=dict(title="조치 건수"), yaxis2=_secondary_axis("SLA 건수"))
    return _base_layout(fig, 340)


def action_owner_workload_chart(owner_queue) -> go.Figure:
    data = owner_queue.copy()
    data["담당"] = data["담당부서"].astype(str) + " / " + data["담당자"].astype(str)
    data = data.sort_values("오픈조치", ascending=True)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=data["오픈조치"], y=data["담당"], orientation="h", name="오픈 조치", marker_color=COLORS["info"]))
    fig.add_trace(
        go.Scatter(
            x=data["SLA미준수"],
            y=data["담당"],
            mode="markers+text",
            text=data["SLA미준수"],
            textposition="middle right",
            name="SLA 미준수",
            marker=dict(color=COLORS["danger"], size=11, line=dict(color=MARKER_BORDER, width=1.5)),
            xaxis="x2",
        )
    )
    fig.update_layout(xaxis=dict(title="오픈 조치"), xaxis2=dict(title="SLA 미준수", overlaying="x", side="top", showgrid=False))
    return _base_layout(fig, 360)


def action_progress_timeline_chart(actions) -> go.Figure:
    data = actions.copy()
    if "시작일" in data.columns:
        data["시작주"] = _sap_week_label(data["시작일"])
    else:
        data["시작주"] = "-"
    weekly = (
        data.groupby("시작주", as_index=False)
        .agg({"조치ID": "count", "진척률": "mean", "영향금액": "sum"})
        .rename(columns={"조치ID": "조치건수"})
        .sort_values("시작주")
    )
    fig = go.Figure()
    fig.add_trace(go.Bar(x=weekly["시작주"], y=weekly["조치건수"], name="조치 건수", marker_color=COLORS["neutral"]))
    fig.add_trace(
        go.Scatter(
            x=weekly["시작주"],
            y=weekly["진척률"],
            mode="lines+markers",
            name="평균 진척률",
            line=dict(color=COLORS["success"], width=3.2),
            yaxis="y2",
        )
    )
    fig.update_layout(yaxis=dict(title="조치 건수"), yaxis2=_secondary_axis("진척률", "%", [0, 100]))
    return _base_layout(fig, 360)


def delivery_adherence_chart(df) -> go.Figure:
    settings = get_settings()
    daily = _daily_totals(df)
    rate = daily["on_time"]
    daily["on_time_rate"] = rate * 100 if rate.max() <= 1 else rate

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=daily["on_time_rate"],
            mode="lines+markers",
            name="납기 준수율",
            line=dict(color=COLORS["success"], width=3.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["week_label"],
            y=[settings["on_time_target"]] * len(daily),
            mode="lines",
            name=f"목표 {settings['on_time_target']:.0f}%",
            line=dict(color=COLORS["danger"], width=2, dash="dash"),
        )
    )
    fig.update_layout(yaxis=dict(range=[0, 120], ticksuffix="%"))
    return _base_layout(fig, 340)


def delivery_gap_by_product_chart(df) -> go.Figure:
    product = (
        df.groupby("product_name", as_index=False)
        .agg({"actual_order": "sum", "shipments": "sum"})
        .sort_values("product_name")
    )
    product["delivery_gap"] = (product["actual_order"] - product["shipments"]).clip(lower=0)
    product = product.sort_values("delivery_gap", ascending=True).tail(10)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=product["delivery_gap"],
            y=product["product_name"],
            orientation="h",
            name="납기 미달 수량",
            marker_color=COLORS["warning"],
        )
    )
    fig.update_layout(yaxis=dict(tickfont=dict(size=11)))
    return _base_layout(fig, 340)


def shipment_delay_status_chart(df) -> go.Figure:
    daily = _daily_totals(df)
    daily["delay_qty"] = (daily["actual_order"] - daily["shipments"]).clip(lower=0)
    colors = [COLORS["danger"] if value > 0 else COLORS["success"] for value in daily["delay_qty"]]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=daily["week_label"],
            y=daily["delay_qty"],
            name="출고 지연 수량",
            marker_color=colors,
        )
    )
    _zero_line(fig)
    return _base_layout(fig, 340)


def kpi_trend_chart(df) -> go.Figure:
    df = _daily_totals(df)
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["week_label"],
            y=df["actual_order"],
            mode="lines",
            name="실제주문",
            line=dict(color=COLORS["info"], width=3.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["week_label"],
            y=df["mps_actual"],
            mode="lines",
            name="MPS 실적",
            line=dict(color=COLORS["success"], width=3.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["week_label"],
            y=df["shipments"],
            mode="lines",
            name="출고",
            line=dict(color=COLORS["neutral"], width=2),
        )
    )
    return _base_layout(fig, 360)
