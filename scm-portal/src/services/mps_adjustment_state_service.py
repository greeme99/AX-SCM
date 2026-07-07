import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.services.supply_impact_service import normalize_mps_adjustment_decisions


HISTORY_PATH = Path(__file__).resolve().parents[2] / ".streamlit" / "mps_adjustment_history.json"
RELEASE_STATUS_OPTIONS = ["배포대기", "배포완료", "반영완료", "보류"]


def save_mps_adjustment_decisions(rows: list[dict], actor: str = "SCM 운영", memo: str = "") -> list[dict]:
    selected_rows = [row for row in normalize_mps_adjustment_decisions(rows) if row.get("selected")]
    if not selected_rows:
        return []

    saved_at = datetime.now().isoformat(timespec="seconds")
    batch_id = f"MPS-BATCH-{saved_at.replace(':', '').replace('-', '').replace('T', '-')}"
    entries = [
        {
            "batch_id": batch_id,
            "adjustment_id": row.get("id", ""),
            "saved_at": saved_at,
            "actor": actor.strip() or "SCM 운영",
            "memo": memo.strip(),
            "decision": row.get("decision", "보류"),
            "date": row.get("date", ""),
            "customer": row.get("customer", ""),
            "customer_name": row.get("customer_name", ""),
            "product": row.get("product", ""),
            "product_name": row.get("product_name", ""),
            "status": row.get("status", ""),
            "priority_score": row.get("priority_score", 0),
            "current_mps": row.get("current_mps", 0),
            "required_mps": row.get("required_mps", 0),
            "recommended_adjustment": row.get("recommended_adjustment", 0),
            "approved_adjustment": row.get("approved_adjustment", 0),
            "projected_mps": row.get("projected_mps", 0),
            "reflected_shortage": row.get("reflected_shortage", 0),
            "shipment_shortage": row.get("shipment_shortage", 0),
            "row_memo": row.get("memo", ""),
            "release_status": "배포대기",
            "release_updated_at": "",
            "release_actor": "",
            "release_memo": "",
            "release_history": [],
        }
        for row in selected_rows
    ]
    _append_history(entries)
    return entries


def apply_mps_adjustment_history(df: pd.DataFrame, history: list[dict] | None = None) -> tuple[pd.DataFrame, dict]:
    projected = df.copy()
    if projected.empty:
        return projected, _empty_apply_summary()

    approved_history = _latest_approved_history(history if history is not None else get_mps_adjustment_history())
    before_total = float(projected["mps_plan"].sum())
    applied_count = 0
    applied_adjustment = 0.0

    for item in approved_history:
        mask = _history_match_mask(projected, item)
        if not mask.any():
            continue

        current_plan = projected.loc[mask, "mps_plan"].astype(float)
        projected_mps = float(item.get("projected_mps", 0) or 0)
        approved_adjustment = float(item.get("approved_adjustment", 0) or 0)
        next_plan = projected_mps if projected_mps > 0 else current_plan + approved_adjustment
        projected.loc[mask, "mps_plan"] = next_plan
        applied_count += int(mask.sum())
        applied_adjustment += float((projected.loc[mask, "mps_plan"].astype(float) - current_plan).sum())

    after_total = float(projected["mps_plan"].sum())
    return projected, {
        "approved_history_count": len(approved_history),
        "applied_count": applied_count,
        "applied_adjustment": applied_adjustment,
        "mps_plan_total_before": before_total,
        "mps_plan_total_after": after_total,
        "mps_plan_delta": after_total - before_total,
    }


def build_mps_adjustment_release_export(history: list[dict] | None = None) -> bytes:
    approved_history = _latest_approved_history(history if history is not None else get_mps_adjustment_history())
    export_rows = [
        {
            "배치ID": item.get("batch_id", ""),
            "조정안ID": item.get("adjustment_id", ""),
            "저장시각": item.get("saved_at", ""),
            "담당자": item.get("actor", ""),
            "기준주": item.get("date", ""),
            "고객코드": item.get("customer", ""),
            "고객사": item.get("customer_name", ""),
            "제품코드": item.get("product", ""),
            "제품": item.get("product_name", ""),
            "현재MPS": item.get("current_mps", 0),
            "조정필요MPS": item.get("required_mps", 0),
            "승인조정": item.get("approved_adjustment", 0),
            "확정MPS": item.get("projected_mps", 0),
            "추천상태": item.get("status", ""),
            "반영상태": item.get("release_status", "배포대기"),
            "확정메모": item.get("memo", ""),
            "행메모": item.get("row_memo", ""),
        }
        for item in approved_history
    ]
    return pd.DataFrame(export_rows).to_csv(index=False).encode("utf-8-sig")


def get_mps_adjustment_history(limit: int | None = None) -> list[dict]:
    if not HISTORY_PATH.exists():
        return []

    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    history = [item for item in data if isinstance(item, dict)]
    history = sorted(history, key=lambda item: item.get("saved_at", ""), reverse=True)
    if limit is not None:
        return history[:limit]
    return history


def update_mps_adjustment_release_statuses(
    updates: dict[str, str],
    actor: str = "SCM 운영",
    memo: str = "",
) -> list[dict]:
    if not HISTORY_PATH.exists():
        return []

    history = get_mps_adjustment_history()
    changed = []
    changed_at = datetime.now().isoformat(timespec="seconds")
    for item in history:
        key = _release_key(item)
        next_status = updates.get(key)
        if next_status not in RELEASE_STATUS_OPTIONS:
            continue

        previous_status = item.get("release_status", "배포대기")
        if previous_status == next_status:
            continue

        item["release_status"] = next_status
        item["release_updated_at"] = changed_at
        item["release_actor"] = actor.strip() or "SCM 운영"
        item["release_memo"] = memo.strip()
        item.setdefault("release_history", []).append(
            {
                "changed_at": changed_at,
                "actor": actor.strip() or "SCM 운영",
                "memo": memo.strip(),
                "previous_status": previous_status,
                "next_status": next_status,
            }
        )
        changed.append(
            {
                "key": key,
                "previous_status": previous_status,
                "next_status": next_status,
            }
        )

    if changed:
        _write_history(history)
    return changed


def get_mps_adjustment_release_history(limit: int | None = None) -> list[dict]:
    entries = []
    for item in get_mps_adjustment_history():
        for release_item in item.get("release_history", []):
            entries.append(
                {
                    "batch_id": item.get("batch_id", ""),
                    "adjustment_id": item.get("adjustment_id", ""),
                    "date": item.get("date", ""),
                    "customer_name": item.get("customer_name", ""),
                    "product_name": item.get("product_name", ""),
                    "approved_adjustment": item.get("approved_adjustment", 0),
                    **release_item,
                }
            )
    entries = sorted(entries, key=lambda item: item.get("changed_at", ""), reverse=True)
    if limit is not None:
        return entries[:limit]
    return entries


def summarize_mps_adjustment_history(history: list[dict]) -> dict:
    approved = [item for item in history if item.get("decision") == "승인"]
    return {
        "saved_count": len(history),
        "approved_count": len(approved),
        "approved_adjustment": sum(float(item.get("approved_adjustment", 0)) for item in approved),
        "release_ready": sum(1 for item in approved if item.get("release_status", "배포대기") == "배포대기"),
        "released": sum(1 for item in approved if item.get("release_status") == "배포완료"),
        "applied": sum(1 for item in approved if item.get("release_status") == "반영완료"),
        "latest_saved_at": history[0].get("saved_at", "") if history else "",
    }


def _append_history(entries: list[dict]) -> None:
    history = get_mps_adjustment_history()
    history.extend(entries)
    _write_history(history)


def _write_history(history: list[dict]) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(history, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def _latest_approved_history(history: list[dict]) -> list[dict]:
    latest = {}
    for item in sorted(history, key=lambda entry: entry.get("saved_at", "")):
        if item.get("decision") != "승인":
            continue
        latest[_history_key(item)] = item
    return list(latest.values())


def _history_key(item: dict) -> tuple:
    return (
        item.get("date", ""),
        item.get("customer", "") or item.get("customer_name", ""),
        item.get("product", "") or item.get("product_name", ""),
    )


def _release_key(item: dict) -> str:
    return f"{item.get('batch_id', '')}|{item.get('adjustment_id', '')}"


def _history_match_mask(df: pd.DataFrame, item: dict):
    date_value = pd.to_datetime(item.get("date"), errors="coerce")
    mask = df["date"].dt.normalize() == date_value.normalize() if not pd.isna(date_value) else df["date"].astype(str) == item.get("date", "")

    customer = item.get("customer")
    customer_name = item.get("customer_name")
    product = item.get("product")
    product_name = item.get("product_name")

    if customer and "customer" in df.columns:
        mask &= df["customer"].astype(str) == str(customer)
    elif customer_name and "customer_name" in df.columns:
        mask &= df["customer_name"].astype(str) == str(customer_name)

    if product and "product" in df.columns:
        mask &= df["product"].astype(str) == str(product)
    elif product_name and "product_name" in df.columns:
        mask &= df["product_name"].astype(str) == str(product_name)

    return mask


def _empty_apply_summary() -> dict:
    return {
        "approved_history_count": 0,
        "applied_count": 0,
        "applied_adjustment": 0.0,
        "mps_plan_total_before": 0.0,
        "mps_plan_total_after": 0.0,
        "mps_plan_delta": 0.0,
    }
