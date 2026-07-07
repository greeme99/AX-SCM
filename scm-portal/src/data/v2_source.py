from dataclasses import dataclass
from pathlib import Path
import warnings

import pandas as pd
import streamlit as st


V2_SAMPLE_PATH = Path(__file__).resolve().parents[3] / "sample data" / "SCM_Portal_v2_기능보완.xlsx"
HEADER_ROW = 3
DATE_COLUMNS = {
    "기준일",
    "주문일자",
    "MPS주차",
    "실적일자",
    "출고일자",
    "납기일",
    "실제출고일",
    "재고기준일",
    "최종입고일",
    "발주일",
    "요청납기일",
    "확정납기일",
    "실제입고일",
    "발생일",
    "SLA기한",
    "만료일",
    "종료일",
    "시작일",
    "목표일",
    "완료일",
}


@dataclass(frozen=True)
class V2ScmData:
    source_name: str
    weekly: pd.DataFrame
    inventory: pd.DataFrame
    purchase_po: pd.DataFrame
    supplier_kpi: pd.DataFrame
    purchase_alerts: pd.DataFrame
    issues: pd.DataFrame
    actions: pd.DataFrame

    @property
    def is_available(self) -> bool:
        return any(not frame.empty for frame in self.frames.values())

    @property
    def frames(self) -> dict[str, pd.DataFrame]:
        return {
            "weekly": self.weekly,
            "inventory": self.inventory,
            "purchase_po": self.purchase_po,
            "supplier_kpi": self.supplier_kpi,
            "purchase_alerts": self.purchase_alerts,
            "issues": self.issues,
            "actions": self.actions,
        }


def load_v2_scm_data(path: Path | None = None) -> V2ScmData:
    source_path = path or V2_SAMPLE_PATH
    if not source_path.exists():
        return _empty_v2_data(str(source_path))
    return _load_v2_workbook(str(source_path))


@st.cache_data(show_spinner=False)
def _load_v2_workbook(source_path: str) -> V2ScmData:
    sheets = {
        "weekly": "SCM관제_주차요약",
        "inventory": "재고KPI_확장",
        "purchase_po": "구매_PO",
        "supplier_kpi": "공급사KPI",
        "purchase_alerts": "구매리스크_알림",
        "issues": "통합이슈_리스크보드",
        "actions": "조치현황_담당자",
    }
    frames = {name: _read_sheet(source_path, sheet) for name, sheet in sheets.items()}
    return V2ScmData(source_name=source_path, **frames)


def _read_sheet(source_path: str, sheet_name: str) -> pd.DataFrame:
    try:
        df = pd.read_excel(source_path, sheet_name=sheet_name, header=HEADER_ROW)
    except (ValueError, ImportError, FileNotFoundError):
        return pd.DataFrame()
    df = df.dropna(how="all").copy()
    df.columns = [str(column).strip() for column in df.columns]
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    for column in df.columns:
        if column in DATE_COLUMNS:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                converted = pd.to_datetime(df[column], errors="coerce")
            if converted.notna().any():
                df[column] = converted
    return df


def _empty_v2_data(source_name: str) -> V2ScmData:
    return V2ScmData(
        source_name=source_name,
        weekly=pd.DataFrame(),
        inventory=pd.DataFrame(),
        purchase_po=pd.DataFrame(),
        supplier_kpi=pd.DataFrame(),
        purchase_alerts=pd.DataFrame(),
        issues=pd.DataFrame(),
        actions=pd.DataFrame(),
    )
