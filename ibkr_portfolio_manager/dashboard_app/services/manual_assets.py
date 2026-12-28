"""
Manual Asset Manager Service
Handles storage and retrieval of assets not tracked automatically by IBKR.
"""

from __future__ import annotations

import copy
import logging
import math
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .portfolio_schema import convert_to_chf
from .storage import DATA_DIR, load_json, save_json_atomic

logger = logging.getLogger(__name__)


def _validate_balance(value: Any) -> float:
    if value is None or value == "":
        raise ValueError("Balance is required and must be a finite non-negative number.")
    try:
        bal = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid balance value: {value!r}") from exc
    if math.isnan(bal) or math.isinf(bal):
        raise ValueError("Balance must be a finite number.")
    if bal < 0:
        raise ValueError("Balance cannot be negative.")
    return bal


VALID_PURPOSES = {
    "emergency_fund",
    "pillar_3a",
    "investable_wealth",
    "education_fund",
    "house_reserve",
    "india_earmarked",
    "ulip_locked",
    "illiquid_real_estate",
    "other",
}


def _infer_purpose(category: str, region: str = "") -> str:
    cat = str(category or "").strip().lower()
    if "3a" in cat or "pension" in cat:
        return "pillar_3a"
    if "real_estate" in cat or "property" in cat:
        return "illiquid_real_estate"
    if "investment" in cat or "securit" in cat or "stock" in cat:
        return "investable_wealth"
    if "cash" in cat or "bank" in cat:
        return "india_earmarked" if "india" in str(region or "").lower() else "investable_wealth"
    return "other"


def _infer_lookthrough(category: str, institution: str, name: str) -> str:
    blob = f"{category} {institution} {name}".lower()
    if "viac" in blob:
        return "viac_global_80"
    if "ubs" in blob and ("3a" in blob or "vitainvest" in blob or "fisca" in blob):
        return "ubs_world_100"
    if "ulip" in blob:
        return "ulip"
    if "gold" in blob:
        return "gold"
    if "real_estate" in blob or "property" in blob or "house" in blob:
        return "real_estate"
    if "cash" in blob or "bank" in blob or "checking" in blob or "nre" in blob:
        return "cash"
    return ""


class ManualAssetManager:
    """Thread-safe manager for manual assets stored in a local JSON file."""

    def __init__(self, data_dir: Optional[Path] = None):
        if data_dir is None:
            self.data_file = DATA_DIR / "manual_assets.json"
        else:
            self.data_file = Path(data_dir) / "manual_assets.json"

        self._lock = threading.RLock()
        self.assets: Dict[str, Any] = self._load_assets()

    def _load_assets(self) -> Dict[str, Any]:
        data = load_json(self.data_file, lambda: {"assets": []})
        if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
            return {"assets": []}
        return data

    def _save_assets(self) -> bool:
        return save_json_atomic(self.data_file, self.assets)

    def get_all_assets(self) -> List[Dict[str, Any]]:
        """Return deep copies of all manual assets."""
        with self._lock:
            return copy.deepcopy(self.assets.get("assets", []))

    def get_asset(self, asset_id: str) -> Optional[Dict[str, Any]]:
        """Return a deep copy of a specific asset by ID."""
        with self._lock:
            for asset in self.assets.get("assets", []):
                if asset.get("id") == asset_id:
                    return copy.deepcopy(asset)
        return None

    def add_asset(self, asset_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate, add, and atomically persist a new manual asset."""
        if not isinstance(asset_data, dict):
            raise ValueError("Asset payload must be a JSON object.")

        name = str(asset_data.get("name") or "").strip()
        if not name:
            raise ValueError("Asset name is required.")

        balance = _validate_balance(asset_data.get("balance", 0))
        currency = str(asset_data.get("currency") or "CHF").strip().upper()
        institution = str(asset_data.get("institution") or "Other").strip()
        category = str(asset_data.get("category") or "other").strip()
        region = str(asset_data.get("region") or "Global").strip()

        raw_purpose = str(asset_data.get("purpose") or "").strip().lower()
        purpose = raw_purpose if raw_purpose in VALID_PURPOSES else _infer_purpose(category, region)

        raw_lt = str(asset_data.get("lookthrough_profile") or "").strip().lower()
        lookthrough_profile = raw_lt or _infer_lookthrough(category, institution, name)
        maturity_date = str(asset_data.get("maturity_date") or "").strip()

        new_asset = {
            "id": str(uuid.uuid4()),
            "name": name,
            "institution": institution,
            "category": category,
            "region": region,
            "currency": currency,
            "balance": balance,
            "purpose": purpose,
            "lookthrough_profile": lookthrough_profile,
            "maturity_date": maturity_date,
            "description": str(asset_data.get("description") or "").strip(),
            "last_updated": datetime.now().isoformat(),
        }

        with self._lock:
            self.assets.setdefault("assets", []).append(new_asset)
            if not self._save_assets():
                # Roll back in-memory mutation if persistence fails
                self.assets["assets"].pop()
                raise RuntimeError("Failed to persist manual asset to disk.")

        logger.info("Added manual asset: %s", new_asset["name"])
        return copy.deepcopy(new_asset)

    def update_asset(self, asset_id: str, asset_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Validate, update, and atomically persist an existing asset."""
        if not isinstance(asset_data, dict):
            raise ValueError("Asset payload must be a JSON object.")

        with self._lock:
            assets_list = self.assets.get("assets", [])
            for i, asset in enumerate(assets_list):
                if asset.get("id") == asset_id:
                    updated_asset = asset.copy()
                    if "name" in asset_data:
                        new_name = str(asset_data.get("name") or "").strip()
                        if not new_name:
                            raise ValueError("Asset name cannot be empty.")
                        updated_asset["name"] = new_name
                    if "balance" in asset_data:
                        updated_asset["balance"] = _validate_balance(asset_data["balance"])
                    if "currency" in asset_data:
                        updated_asset["currency"] = str(asset_data["currency"] or "CHF").strip().upper()
                    for field in ("institution", "category", "region", "description", "maturity_date", "lookthrough_profile"):
                        if field in asset_data:
                            updated_asset[field] = str(asset_data.get(field) or "").strip()
                    if "purpose" in asset_data:
                        raw_purpose = str(asset_data.get("purpose") or "").strip().lower()
                        if raw_purpose in VALID_PURPOSES:
                            updated_asset["purpose"] = raw_purpose
                    updated_asset["last_updated"] = datetime.now().isoformat()

                    previous = assets_list[i]
                    assets_list[i] = updated_asset
                    if not self._save_assets():
                        assets_list[i] = previous
                        raise RuntimeError("Failed to persist manual asset update to disk.")

                    logger.info("Updated manual asset: %s", updated_asset["name"])
                    return copy.deepcopy(updated_asset)

        logger.warning("Attempted to update non-existent asset: %s", asset_id)
        return None

    def delete_asset(self, asset_id: str) -> bool:
        """Delete an asset and atomically persist."""
        with self._lock:
            previous_list = self.assets.get("assets", [])
            filtered = [a for a in previous_list if a.get("id") != asset_id]
            if len(filtered) == len(previous_list):
                return False

            self.assets["assets"] = filtered
            if not self._save_assets():
                self.assets["assets"] = previous_list
                logger.error("Failed to save after deleting manual asset %s", asset_id)
                return False

        logger.info("Deleted manual asset: %s", asset_id)
        return True

    def get_total_value_chf(self, fx_rates: Optional[Dict[str, float]] = None) -> float:
        """Calculate total value of manual assets in CHF."""
        total = 0.0
        with self._lock:
            for asset in self.assets.get("assets", []):
                currency = str(asset.get("currency") or "CHF").strip().upper()
                balance = float(asset.get("balance") or 0.0)
                chf_val, _ = convert_to_chf(balance, currency, fx_rates)
                total += chf_val
        return total

    def get_assets_as_positions(self, fx_rates: Optional[Dict[str, float]] = None) -> List[Dict[str, Any]]:
        """Convert manual assets to the position format expected by the dashboard."""
        positions: List[Dict[str, Any]] = []
        with self._lock:
            for asset in self.assets.get("assets", []):
                currency = str(asset.get("currency") or "CHF").strip().upper()
                balance = float(asset.get("balance") or 0.0)
                market_value_chf, _ = convert_to_chf(balance, currency, fx_rates)
                rate = (market_value_chf / balance) if balance > 0 else 1.0

                positions.append({
                    "Symbol": asset.get("name", "Manual Asset"),
                    "Description": f"{asset.get('institution', 'Other')} - {asset.get('category', 'other')}",
                    "Position": balance,
                    "Market Price": rate,
                    "Market Value": market_value_chf,
                    "Average Cost": rate,  # Per-unit cost basis equals implied FX rate
                    "Unrealized PnL": 0.0,
                    "Currency": currency,
                    "AssetClass": asset.get("category", "other"),
                    "Sector": "Manual Asset",
                    "is_manual": True,
                    "region": asset.get("region", "Global"),
                })

        return positions


# Singleton instance
manual_asset_manager = ManualAssetManager()
