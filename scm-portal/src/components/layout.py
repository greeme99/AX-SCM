from datetime import datetime

import streamlit as st

from src.utils.constants import APP_TITLE


TOP_NAV_ITEMS = [
    ("운영 개요", "app.py"),
    ("SCM 관제", "pages/12_scm_control_tower.py"),
    ("수요계획", "pages/02_demand_forecast.py"),
    ("공급계획", "pages/03_mps_monitoring.py"),
    ("구매/조달", "pages/13_purchase_control.py"),
    ("재고/출고", None),
    ("전략과제", "pages/14_strategy_portfolio.py"),
    ("KPI 추적", "pages/06_kpi_tracking.py"),
    ("예외 관리", "pages/07_exceptions.py"),
    ("MES/QMS 연계", None),
    ("관리자 설정", "pages/11_admin_settings.py"),
]

SUB_NAV_ITEMS = {
    "운영 개요": [
        ("운영 개요", "app.py"),
        ("KPI 추적", "pages/06_kpi_tracking.py"),
        ("예외 관리", "pages/07_exceptions.py"),
    ],
    "SCM 관제": [
        ("관제 종합", "pages/12_scm_control_tower.py"),
        ("수요예측 현황", "pages/02_demand_forecast.py"),
        ("MPS 계획 변동", "pages/04_mps_change_history.py"),
        ("구매 관제", "pages/13_purchase_control.py"),
        ("재고 KPI 요약", "pages/08_inventory_turnover.py"),
        ("전략과제 현황", "pages/14_strategy_portfolio.py"),
        ("SCM 이슈/리스크", "pages/07_exceptions.py"),
        ("조치 추적", "pages/15_action_tracking.py"),
    ],
    "수요계획": [
        ("수요예측 분석", "pages/02_demand_forecast.py"),
        ("고객예측 변동", "pages/02_customer_forecast_change.py"),
        ("예측오차/편향", "pages/02_forecast_error_bias.py"),
    ],
    "공급계획": [
        ("MPS 계획 모니터링", "pages/03_mps_monitoring.py"),
        ("MPS 변동 이력", "pages/04_mps_change_history.py"),
        ("적기 생산/출고", "pages/05_on_time_production_shipment.py"),
    ],
    "재고/출고": [
        ("재고 KPI 대시보드", "pages/08_inventory_turnover.py"),
        ("납기 준수율", "pages/09_delivery_adherence.py"),
        ("출고 지연 현황", "pages/10_shipment_delay_status.py"),
    ],
    "구매/조달": [
        ("구매/조달 관제", "pages/13_purchase_control.py"),
        ("발주 진행 현황", "pages/13_purchase_control.py"),
        ("공급사별 납기", "pages/13_purchase_control.py"),
        ("구매 리스크 알림", "pages/13_purchase_control.py"),
    ],
    "전략과제": [
        ("전략과제 현황", "pages/14_strategy_portfolio.py"),
        ("목표/지표", "pages/14_strategy_portfolio.py"),
        ("일정/마일스톤", "pages/14_strategy_portfolio.py"),
        ("효과/리스크", "pages/14_strategy_portfolio.py"),
    ],
    "예외 관리": [
        ("SCM 이슈/리스크", "pages/07_exceptions.py"),
        ("조치 추적", "pages/15_action_tracking.py"),
    ],
    "MES/QMS 연계": [
        ("MES 생산 실행 현황", None),
        ("QMS 품질 이슈 현황", None),
    ],
}


def apply_portal_style() -> None:
    css = """
        <style>
        :root {
            --app-bg: #f7f9fc;
            --surface: #ffffff;
            --surface-2: #f8fafc;
            --text: #0f172a;
            --muted: #64748b;
            --line: #e2e8f0;
            --brand: #2563eb;
            --brand-soft: #eff6ff;
            --green: #16a34a;
            --green-soft: #ecfdf5;
            --amber: #d97706;
            --amber-soft: #fffbeb;
            --red: #dc2626;
            --red-soft: #fef2f2;
            --shadow: 0 12px 30px rgba(15, 23, 42, 0.06);
        }

        .stApp {
            background:
                radial-gradient(circle at top left, rgba(37, 99, 235, 0.08), transparent 34rem),
                var(--app-bg);
            color: var(--text);
        }

        header[data-testid="stHeader"] {
            background: transparent;
            height: 2.25rem;
        }

        #MainMenu,
        footer,
        div[data-testid="stDecoration"],
        div[data-testid="stStatusWidget"],
        div[data-testid="stSidebarNav"],
        div[data-testid="stSidebarNavItems"],
        button[data-testid="stBaseButton-header"],
        button[data-testid="stMainMenuButton"],
        section[data-testid="stSidebar"] nav {
            display: none !important;
        }

        div[data-testid="stToolbar"] {
            display: flex !important;
            visibility: visible !important;
            pointer-events: auto !important;
        }

        button[data-testid="stSidebarCollapseButton"],
        button[data-testid="stSidebarCollapsedControl"],
        button[data-testid="stBaseButton-headerNoPadding"],
        button[data-testid="stExpandSidebarButton"] {
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            visibility: visible !important;
            width: 1.75rem !important;
            height: 1.75rem !important;
            min-width: 1.75rem !important;
            min-height: 1.75rem !important;
            padding: 0 !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 999px !important;
            background: #ffffff !important;
            color: #111827 !important;
            box-shadow: 0 6px 16px rgba(15, 23, 42, 0.08) !important;
        }

        button[data-testid="stExpandSidebarButton"] {
            position: fixed !important;
            left: 0.75rem !important;
            top: 0.75rem !important;
            z-index: 999999 !important;
        }

        div:has(> button[data-testid="stBaseButton-headerNoPadding"]),
        div:has(> button[data-testid="stSidebarCollapseButton"]),
        div:has(> button[data-testid="stSidebarCollapsedControl"]),
        div:has(> button[data-testid="stExpandSidebarButton"]) {
            visibility: visible !important;
            pointer-events: auto !important;
            display: block !important;
            width: auto !important;
            height: auto !important;
        }

        .block-container {
            max-width: 1360px;
            padding: 1rem 1.5rem 2.5rem;
        }

        section[data-testid="stSidebar"] {
            background: #ffffff;
            border-right: 1px solid var(--line);
        }

        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0.55rem;
        }

        section[data-testid="stSidebar"] label {
            color: #334155;
            font-size: 0.78rem;
            font-weight: 650;
        }

        div[data-testid="stSelectbox"] > div {
            border-radius: 10px;
        }

        div[data-testid="stMetric"] {
            min-height: 4.35rem;
            padding: 0.22rem 0.18rem;
        }

        div[data-testid="stMetricLabel"],
        div[data-testid="stMetricLabel"] *,
        div[data-testid="stMetricLabel"] p {
            color: #475569;
            font-size: 0.76rem !important;
            font-weight: 750;
            line-height: 1.25;
            min-height: 1.05rem;
        }

        div[data-testid="stMetricValue"],
        div[data-testid="stMetricValue"] *,
        div[data-testid="stMetricValue"] div {
            color: var(--text);
            font-size: 1.21rem !important;
            font-weight: 850 !important;
            line-height: 1.08;
            letter-spacing: 0;
            white-space: nowrap !important;
        }

        div[data-testid="stMetricDelta"],
        div[data-testid="stMetricDelta"] *,
        div[data-testid="stMetricDelta"] p {
            font-size: 0.7rem !important;
            line-height: 1.2;
        }

        @media (max-width: 980px) {
            div[data-testid="stMetricValue"],
            div[data-testid="stMetricValue"] *,
            div[data-testid="stMetricValue"] div {
                font-size: 1.06rem !important;
            }

            div[data-testid="stMetricLabel"],
            div[data-testid="stMetricLabel"] *,
            div[data-testid="stMetricLabel"] p {
                font-size: 0.72rem !important;
            }
        }

        .app-shell {
            border: 1px solid rgba(226, 232, 240, 0.9);
            border-radius: 18px;
            background: rgba(255, 255, 255, 0.82);
            box-shadow: var(--shadow);
            overflow: hidden;
            backdrop-filter: blur(12px);
            margin-bottom: 1.1rem;
        }

        .scm-portal-header {
            min-height: 60px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            margin: -1rem -1.5rem 0;
            padding: 0 1.4rem;
            background: #111b3d;
            color: #ffffff;
        }

        .scm-portal-brand {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            font-size: 1.25rem;
            font-weight: 800;
        }

        .scm-portal-brand span {
            border-radius: 4px;
            background: #1976d2;
            padding: 0.25rem 0.5rem;
            font-size: 0.75rem;
            letter-spacing: 0.04em;
        }

        .scm-portal-tools {
            display: flex;
            align-items: center;
            gap: 1.35rem;
            color: #c9d3e8;
            font-size: 0.85rem;
        }

        .scm-portal-search {
            min-width: 290px;
            border: 1px solid #263968;
            border-radius: 5px;
            background: #182653;
            padding: 0.65rem 0.85rem;
            color: #aebbd6;
        }

        .app-topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            padding: 1rem 1.1rem;
            border-bottom: 1px solid var(--line);
            background: rgba(255, 255, 255, 0.9);
        }

        .app-tabs-standalone {
            min-height: 52px;
            margin: 0 -1.5rem 0.8rem;
            padding: 0.35rem 1rem;
            background: #1b2a57;
            border-bottom: 0;
        }

        .app-brand {
            display: flex;
            align-items: center;
            gap: 0.7rem;
            min-width: 220px;
        }

        .app-logo {
            width: 36px;
            height: 36px;
            border-radius: 12px;
            display: grid;
            place-items: center;
            background: linear-gradient(135deg, #2563eb, #14b8a6);
            color: #ffffff;
            font-weight: 800;
            font-size: 0.78rem;
            letter-spacing: 0.02em;
        }

        .app-brand-title {
            color: var(--text);
            font-size: 0.98rem;
            font-weight: 800;
            line-height: 1.1;
        }

        .app-brand-sub {
            color: var(--muted);
            font-size: 0.75rem;
            margin-top: 0.15rem;
        }

        .app-search {
            flex: 1;
            max-width: 460px;
            color: #94a3b8;
            background: #f8fafc;
            border: 1px solid var(--line);
            border-radius: 999px;
            padding: 0.66rem 1rem;
            font-size: 0.84rem;
        }

        .app-actions {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            color: var(--muted);
            font-size: 0.82rem;
            white-space: nowrap;
        }

        .app-pill {
            border: 1px solid var(--line);
            background: #ffffff;
            border-radius: 999px;
            padding: 0.45rem 0.7rem;
        }

        .app-tabs {
            display: flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.75rem 1rem;
            background: #fbfdff;
            overflow-x: auto;
        }

        .app-tabs [data-testid="stHorizontalBlock"] {
            gap: 0.35rem;
        }

        .app-tabs div[data-testid="stButton"] > button {
            color: #475569;
            background: transparent;
            border: 1px solid transparent;
            border-radius: 999px;
            padding: 0.52rem 0.82rem;
            font-size: 0.82rem;
            font-weight: 700;
            white-space: nowrap;
            min-height: 2.45rem;
        }

        .app-tabs div[data-testid="stPopover"] > button,
        .app-tabs button[data-testid="stPopoverButton"] {
            color: #475569;
            background: transparent;
            border: 1px solid transparent;
            border-radius: 999px;
            padding: 0.52rem 0.82rem;
            font-size: 0.82rem;
            font-weight: 700;
            white-space: nowrap;
            min-height: 2.45rem;
            width: 100%;
        }

        .app-tabs div[data-testid="stButton"] > button:hover {
            color: #1d4ed8;
            background: #f8fafc;
            border-color: #dbeafe;
        }

        .app-tabs div[data-testid="stPopover"] > button:hover,
        .app-tabs button[data-testid="stPopoverButton"]:hover {
            color: #1d4ed8;
            background: #f8fafc;
            border-color: #bfdbfe;
        }

        .page-hero {
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            gap: 1rem;
            margin: 0.35rem 0 1rem;
        }

        .breadcrumb {
            color: var(--muted);
            font-size: 0.78rem;
            margin-bottom: 0.35rem;
        }

        .page-title {
            color: var(--text);
            font-size: 1.55rem;
            font-weight: 850;
            line-height: 1.15;
            letter-spacing: 0;
        }

        .page-caption {
            color: var(--muted);
            font-size: 0.88rem;
            margin-top: 0.35rem;
        }

        .page-meta {
            color: var(--muted);
            border: 1px solid var(--line);
            background: #ffffff;
            border-radius: 12px;
            padding: 0.55rem 0.75rem;
            font-size: 0.78rem;
            white-space: nowrap;
        }

        .portal-kpi-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.95rem;
            margin-bottom: 1rem;
        }

        .maturity-banner {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            border: 1px solid #bfdbfe;
            border-radius: 16px;
            background: linear-gradient(135deg, #eff6ff, #ecfdf5);
            padding: 1rem;
            margin: 0.35rem 0 1rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }

        .maturity-eyebrow {
            color: var(--brand);
            font-size: 0.72rem;
            font-weight: 900;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }

        .maturity-title {
            color: var(--text);
            font-size: 1rem;
            font-weight: 900;
            margin-top: 0.15rem;
        }

        .maturity-desc {
            color: var(--muted);
            font-size: 0.82rem;
            margin-top: 0.2rem;
        }

        .maturity-steps {
            display: flex;
            flex-wrap: wrap;
            justify-content: flex-end;
            gap: 0.35rem;
        }

        .maturity-steps span {
            color: #64748b;
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 999px;
            padding: 0.32rem 0.55rem;
            font-size: 0.72rem;
            font-weight: 800;
        }

        .maturity-steps span.done {
            color: #047857;
            background: #ecfdf5;
            border-color: #a7f3d0;
        }

        .maturity-steps span.active {
            color: #1d4ed8;
            background: #dbeafe;
            border-color: #93c5fd;
        }

        .ops-snapshot-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.85rem;
            margin: 0 0 1rem;
        }

        .ops-snapshot-card {
            border: 1px solid var(--line);
            border-radius: 14px;
            background: var(--surface);
            padding: 0.9rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            min-height: 112px;
        }

        .ops-snapshot-label {
            color: var(--muted);
            font-size: 0.74rem;
            font-weight: 800;
            margin-bottom: 0.45rem;
        }

        .ops-snapshot-value {
            color: var(--text);
            font-size: 1.06rem;
            line-height: 1;
            font-weight: 950;
            margin-bottom: 0.5rem;
        }

        .ops-snapshot-desc {
            color: #64748b;
            font-size: 0.76rem;
            line-height: 1.35;
        }

        .data-health-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.75rem;
            margin: 0.25rem 0 0.85rem;
        }

        .data-health-card {
            border: 1px solid var(--line);
            border-radius: 14px;
            background: var(--surface);
            padding: 0.85rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }

        .data-health-card.ok {
            border-color: #bbf7d0;
            background: #f0fdf4;
        }

        .data-health-card.bad {
            border-color: #fecaca;
            background: #fef2f2;
        }

        .data-health-label {
            color: var(--muted);
            font-size: 0.72rem;
            font-weight: 850;
            margin-bottom: 0.35rem;
        }

        .data-health-value {
            color: var(--text);
            font-size: 0.9rem;
            font-weight: 950;
            line-height: 1;
        }

        .data-health-desc {
            color: #64748b;
            font-size: 0.72rem;
            margin-top: 0.42rem;
            line-height: 1.35;
        }

        .portal-kpi-card {
            position: relative;
            min-height: 132px;
            border: 1px solid var(--line);
            border-radius: 16px;
            background: var(--surface);
            padding: 1rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }

        .portal-kpi-card::after {
            content: "";
            position: absolute;
            left: 1rem;
            right: 1rem;
            bottom: 0;
            height: 3px;
            border-radius: 999px 999px 0 0;
            background: var(--green);
        }

        .portal-kpi-card.warning::after {
            background: var(--amber);
        }

        .portal-kpi-card.danger::after {
            background: var(--red);
        }

        .portal-kpi-icon {
            position: absolute;
            top: 1rem;
            right: 1rem;
            width: 34px;
            height: 34px;
            border-radius: 12px;
            display: grid;
            place-items: center;
            background: var(--brand-soft);
            color: var(--brand);
            font-size: 0.72rem;
            font-weight: 800;
        }

        .portal-kpi-card.warning .portal-kpi-icon {
            background: var(--amber-soft);
            color: var(--amber);
        }

        .portal-kpi-card.danger .portal-kpi-icon {
            background: var(--red-soft);
            color: var(--red);
        }

        .portal-kpi-label {
            color: var(--muted);
            font-size: 0.8rem;
            font-weight: 700;
            margin-bottom: 0.65rem;
        }

        .portal-kpi-value {
            color: var(--text);
            font-size: 1.33rem;
            line-height: 1;
            font-weight: 900;
            letter-spacing: 0;
        }

        .portal-kpi-unit {
            color: var(--muted);
            font-size: 0.8rem;
            margin-left: 0.2rem;
            font-weight: 650;
        }

        .portal-kpi-foot {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 0.9rem;
            gap: 0.5rem;
            font-size: 0.78rem;
        }

        .portal-kpi-delta.good {
            color: var(--green);
        }

        .portal-kpi-delta.warn {
            color: var(--amber);
        }

        .portal-kpi-delta.bad {
            color: var(--red);
        }

        .portal-status {
            border-radius: 999px;
            padding: 0.22rem 0.55rem;
            background: var(--green-soft);
            color: var(--green);
            font-size: 0.72rem;
            font-weight: 800;
        }

        .portal-status.warning {
            background: var(--amber-soft);
            color: var(--amber);
        }

        .portal-status.danger {
            background: var(--red-soft);
            color: var(--red);
        }

        h2, h3 {
            color: var(--text) !important;
            letter-spacing: 0;
        }

        div[data-testid="stMarkdownContainer"] h3 {
            font-size: 1rem;
            font-weight: 800;
            margin-top: 0.3rem;
        }

        .stPlotlyChart,
        div[data-testid="stDataFrame"],
        div[data-testid="stExpander"] {
            border: 1px solid var(--line);
            border-radius: 16px;
            background: var(--surface);
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.045);
            padding: 0.65rem;
        }

        .stPlotlyChart {
            overflow: hidden;
        }

        .stPlotlyChart > div {
            border-radius: 12px;
        }

        .menu-group-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.95rem;
            margin: 0.4rem 0 1.2rem;
        }

        .menu-group-card {
            border: 1px solid var(--line);
            border-radius: 16px;
            background: var(--surface);
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            padding: 1rem;
            min-height: 178px;
        }

        .menu-group-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            margin-bottom: 0.75rem;
        }

        .menu-group-title {
            color: var(--text);
            font-weight: 850;
            font-size: 0.95rem;
        }

        .menu-group-badge {
            color: var(--brand);
            background: var(--brand-soft);
            border: 1px solid #bfdbfe;
            border-radius: 999px;
            padding: 0.18rem 0.48rem;
            font-size: 0.68rem;
            font-weight: 850;
        }

        .menu-group-desc {
            color: var(--muted);
            font-size: 0.78rem;
            line-height: 1.45;
            margin-bottom: 0.75rem;
            min-height: 34px;
        }

        .menu-link {
            display: flex;
            justify-content: space-between;
            gap: 0.75rem;
            color: #334155;
            border-top: 1px solid #f1f5f9;
            padding: 0.42rem 0;
            font-size: 0.8rem;
            font-weight: 650;
        }

        .menu-link span:last-child {
            color: #94a3b8;
        }

        .side-brand {
            display: flex;
            align-items: center;
            gap: 0.6rem;
            min-height: 2.15rem;
            margin-top: -3.15rem;
            margin-bottom: 1.05rem;
            padding: 0.15rem 0 0.1rem;
            position: relative;
            z-index: 5;
        }

        .side-logo {
            width: 32px;
            height: 32px;
            border-radius: 10px;
            display: grid;
            place-items: center;
            background: linear-gradient(135deg, #2563eb, #14b8a6);
            color: #ffffff;
            font-size: 0.68rem;
            font-weight: 900;
        }

        .side-title {
            color: var(--text);
            font-weight: 850;
            font-size: 0.98rem;
            line-height: 1.1;
            white-space: nowrap;
        }

        .side-subtitle {
            color: var(--muted);
            font-size: 0.72rem;
        }

        .side-section {
            color: #334155;
            font-size: 0.72rem;
            font-weight: 850;
            margin: 1rem 0 0.35rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }

        .side-menu-item,
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
            color: #475569;
            background: transparent;
            border: 1px solid transparent;
            border-radius: 10px;
            padding: 0.5rem 0.6rem;
            margin: 0.08rem 0;
            font-size: 0.82rem;
            font-weight: 700;
            text-decoration: none;
            width: 100%;
            justify-content: flex-start;
            min-height: 2.35rem;
        }

        .side-menu-item.active {
            color: #1d4ed8;
            background: var(--brand-soft);
            border-color: #bfdbfe;
        }

        .side-menu-item:hover {
            color: #1d4ed8;
            background: #f8fafc;
            border-color: #dbeafe;
            text-decoration: none;
        }

        section[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
            color: #1d4ed8;
            background: #f8fafc;
            border-color: #dbeafe;
        }

        .side-menu-item::before {
            content: "";
            display: inline-block;
            width: 6px;
            height: 6px;
            margin-right: 0.5rem;
            border-radius: 50%;
            background: #cbd5e1;
            vertical-align: 1px;
        }

        .side-menu-item.active::before {
            background: var(--brand);
        }

        @media (max-width: 980px) {
            .portal-kpi-grid,
            .menu-group-grid,
            .ops-snapshot-grid,
            .data-health-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
            .app-search {
                display: none;
            }
            .page-hero {
                align-items: flex-start;
                flex-direction: column;
            }
        }

        @media (max-width: 640px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }
            .portal-kpi-grid,
            .menu-group-grid,
            .ops-snapshot-grid,
            .data-health-grid {
                grid-template-columns: 1fr;
            }
            .app-actions {
                display: none;
            }

            .scm-portal-header {
                margin-left: -1rem;
                margin-right: -1rem;
                padding: 0 1rem;
            }

            .scm-portal-search {
                display: none;
            }
        }

        </style>
        """
    st.markdown(css, unsafe_allow_html=True)


def render_portal_header(active: str = "운영 개요") -> None:
    st.markdown(
        """
        <header class="scm-portal-header">
            <div class="scm-portal-brand">SCM Portal <span>SCM HQ</span></div>
            <div class="scm-portal-tools"><span class="scm-portal-search">⌕ 수요, 공급, 구매, 예외 검색</span><span>● SCM 관리자</span></div>
        </header>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div class="app-tabs app-tabs-standalone">', unsafe_allow_html=True)
    columns = st.columns([1 for _ in TOP_NAV_ITEMS])
    for column, (label, page) in zip(columns, TOP_NAV_ITEMS):
        with column:
            button_type = "primary" if label == active else "secondary"
            if label in SUB_NAV_ITEMS:
                with st.popover(
                    label,
                    type=button_type,
                    disabled=False,
                    use_container_width=True,
                    width=260,
                    key=f"top_nav_menu_{label}",
                ):
                    for item_label, item_page in SUB_NAV_ITEMS[label]:
                        item_type = "primary" if item_label == st.session_state.get("current_page_title") else "secondary"
                        if st.button(
                            item_label,
                            key=f"dropdown_nav_{label}_{item_label}",
                            disabled=item_page is None,
                            type=item_type,
                            width="stretch",
                        ):
                            st.switch_page(item_page)
            else:
                disabled = page is None
                if st.button(label, key=f"top_nav_{label}", disabled=disabled, type=button_type, width="stretch"):
                    st.switch_page(page)
    st.markdown('</div>', unsafe_allow_html=True)


def render_page_shell(title: str, caption: str = "", active: str = "운영 개요") -> None:
    st.session_state["current_page_title"] = title
    apply_portal_style()
    render_portal_header(active=active)
    now = datetime.now().strftime("%H:%M")
    st.markdown(
        f"""
        <div class="page-hero">
            <div>
                <div class="breadcrumb">Home / SCM Portal / {title}</div>
                <div class="page-title">{title}</div>
                <div class="page-caption">{caption}</div>
            </div>
            <div class="page-meta">Updated {now} · Auto refresh 30s</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
