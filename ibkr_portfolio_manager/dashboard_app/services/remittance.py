"""CHF -> INR remittance transaction tracker with UTF-8 atomic JSON persistence."""

from __future__ import annotations

import logging
import math
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .storage import DATA_DIR, load_json, save_json_atomic

logger = logging.getLogger(__name__)


def _parse_positive_finite(value: Any, field_name: str) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc
    if math.isnan(num) or math.isinf(num):
        raise ValueError(f"{field_name} must be finite.")
    if num <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")
    return num


def _validate_date(value: Any) -> str:
    if value is None or str(value).strip() == "":
        return datetime.now().strftime("%Y-%m-%d")
    text = str(value).strip()
    try:
        dt = datetime.strptime(text, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"Invalid date format '{text}'. Expected YYYY-MM-DD.") from exc


class RemittanceManager:
    def __init__(self, data_dir: Optional[str | Path] = None):
        self.data_dir = Path(data_dir) if data_dir is not None else DATA_DIR
        self.data_file = self.data_dir / "remittances.json"
        self._lock = threading.RLock()
        self.ensure_data_file()

    def ensure_data_file(self) -> None:
        with self._lock:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            if not self.data_file.exists():
                self._save_data({"transactions": []})

    def _load_data(self) -> Dict[str, Any]:
        data = load_json(self.data_file, lambda: {"transactions": []})
        if not isinstance(data, dict) or not isinstance(data.get("transactions"), list):
            return {"transactions": []}
        return data

    def _save_data(self, data: Dict[str, Any]) -> bool:
        return save_json_atomic(self.data_file, data, indent=4)

    def add_transaction(self, transaction_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Validate, add, and atomically persist a new remittance transaction."""
        if not isinstance(transaction_data, dict):
            raise ValueError("Transaction payload must be a JSON object.")

        tx_date = _validate_date(transaction_data.get("date"))
        amount_chf = _parse_positive_finite(transaction_data.get("amount_chf"), "amount_chf")
        rate = _parse_positive_finite(transaction_data.get("rate"), "rate")
        amount_inr = round(amount_chf * rate, 2)

        new_transaction = {
            "id": str(uuid.uuid4()),
            "date": tx_date,
            "amount_chf": round(amount_chf, 2),
            "rate": round(rate, 4),
            "amount_inr": amount_inr,
            "category": str(transaction_data.get("category") or "family_support").strip(),
            "destination": str(transaction_data.get("destination") or "").strip(),
            "notes": str(transaction_data.get("notes") or "").strip(),
            "created_at": datetime.now().isoformat(),
        }

        with self._lock:
            data = self._load_data()
            data["transactions"].append(new_transaction)
            data["transactions"].sort(key=lambda x: str(x.get("date") or ""), reverse=True)
            if self._save_data(data):
                return new_transaction
        return None

    def update_transaction(self, transaction_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Validate, update, and atomically persist an existing remittance transaction."""
        if not isinstance(updates, dict):
            raise ValueError("Transaction update payload must be a JSON object.")

        with self._lock:
            data = self._load_data()
            for idx, tx in enumerate(data["transactions"]):
                if tx.get("id") == transaction_id:
                    updated = dict(tx)
                    if "date" in updates:
                        updated["date"] = _validate_date(updates["date"])
                    if "amount_chf" in updates:
                        updated["amount_chf"] = round(_parse_positive_finite(updates["amount_chf"], "amount_chf"), 2)
                    if "rate" in updates:
                        updated["rate"] = round(_parse_positive_finite(updates["rate"], "rate"), 4)
                    updated["amount_inr"] = round(float(updated["amount_chf"]) * float(updated["rate"]), 2)
                    if "category" in updates:
                        updated["category"] = str(updates.get("category") or "family_support").strip()
                    if "destination" in updates:
                        updated["destination"] = str(updates.get("destination") or "").strip()
                    if "notes" in updates:
                        updated["notes"] = str(updates.get("notes") or "").strip()
                    updated["updated_at"] = datetime.now().isoformat()

                    data["transactions"][idx] = updated
                    data["transactions"].sort(key=lambda x: str(x.get("date") or ""), reverse=True)
                    if not self._save_data(data):
                        raise RuntimeError("Failed to persist updated remittance transaction.")
                    return updated
        return None

    def delete_transaction(self, transaction_id: str) -> bool:
        """Delete a transaction by ID; returns True only if deleted AND saved."""
        with self._lock:
            data = self._load_data()
            original_count = len(data["transactions"])
            data["transactions"] = [
                t for t in data["transactions"] if t.get("id") != transaction_id
            ]
            if len(data["transactions"]) < original_count:
                return self._save_data(data)
        return False

    def get_all_transactions(self) -> List[Dict[str, Any]]:
        with self._lock:
            return self._load_data().get("transactions", [])

    def get_summary_stats(self, year: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            transactions = self._load_data().get("transactions", [])

        if year is not None:
            year_prefix = str(year)
            transactions = [
                t for t in transactions if str(t.get("date") or "").startswith(year_prefix)
            ]

        total_chf = sum(float(t.get("amount_chf") or 0.0) for t in transactions)
        total_inr = sum(float(t.get("amount_inr") or 0.0) for t in transactions)

        categories: Dict[str, float] = {}
        for t in transactions:
            cat = str(t.get("category") or "uncategorized")
            categories[cat] = categories.get(cat, 0.0) + float(t.get("amount_chf") or 0.0)

        return {
            "total_sent_chf": round(total_chf, 2),
            "total_sent_inr": round(total_inr, 2),
            "count": len(transactions),
            "category_split_chf": {k: round(v, 2) for k, v in categories.items()},
        }
