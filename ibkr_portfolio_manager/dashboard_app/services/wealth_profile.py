"""
Single Source of Truth: Personal Wealth Profile Manager
Stores personal configuration, execution rules, Pillar 3a YTD contributions,
and life milestones atomically in gitignored ``data/wealth_profile.json``.
"""

from __future__ import annotations

import copy
import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from .portfolio_schema import get_pillar_3a_limit
from .storage import DATA_DIR, load_json, save_json_atomic

logger = logging.getLogger(__name__)

WEALTH_PROFILE_FILE = DATA_DIR / "wealth_profile.json"


def build_default_profile() -> Dict[str, Any]:
    """Return default wealth profile tailored to the current Personal Wealth OS."""
    return {
        "version": "2.0",
        "personal": {
            "age": 36,
            "retirement_age": 65,
            "canton": "ZH",
            "municipality": "Bonstetten",
            "permit_type": "B",
            "ordinary_tax_assessment": True,
            "marginal_tax_rate_est": 0.27,
            "base_currency": "CHF",
            "retirement_location": "open_ch_or_india",
        },
        "cashflow": {
            "net_monthly_salary_chf": 10697.0,
            "monthly_expenses_chf": 5000.0,
            "ibkr_monthly_contribution_chf": 500.0,
            "viac_monthly_contribution_chf": 605.0,
            "ubs_3a_monthly_contribution_chf": 0.0,
        },
        "execution_rules": {
            "ibkr_flat_commission_chf": 5.0,
            "max_commission_pct": 0.5,
            "min_ticket_chf": 1000.0,
            "rebalance_by_buy_only": True,
            "max_single_stock_pct": 15.0,
        },
        "pillar_3a_ytd": {
            # Reflects confirmed 2026 contributions: VIAC (2,300 + 2,558 on 2026-12-27) + UBS (2,400) = 7,258
            "2026": {
                "VIAC": 4858.0,
                "UBS": 2400.0,
            }
        },
        "milestones": {
            "emergency_fund": {
                "title": "Emergency Fund (Ring-Fenced)",
                "target_chf": 30000.0,
                "currency": "CHF",
                "priority": "High",
            },
            "son_education": {
                "title": "Son's Higher Education",
                "target_chf": 100000.0,
                "target_year": 2041,
                "currency": "CHF",
                "priority": "High",
            },
            "ulip_maturity": {
                "title": "Kotak ULIP Maturity -> CHF",
                "expected_inr": 4070000.0,
                "maturity_date": "2029-12-01",
                "priority": "Medium",
            },
            "retirement": {
                "title": "Retirement Target (Age 65)",
                "target_chf": 500000.0,
                "target_year": 2055,
                "currency": "CHF",
                "priority": "High",
            },
        },
        "last_updated": datetime.now().isoformat(),
    }


def _deep_merge(base: Dict[str, Any], patch: Dict[str, Any]) -> Dict[str, Any]:
    result = copy.deepcopy(base)
    for key, val in patch.items():
        if isinstance(val, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], val)
        else:
            result[key] = copy.deepcopy(val)
    return result


class WealthProfileManager:
    """Thread-safe manager for ``data/wealth_profile.json``."""

    def __init__(self, profile_file: Optional[Path] = None):
        self.profile_file = Path(profile_file) if profile_file is not None else WEALTH_PROFILE_FILE
        self._lock = threading.RLock()
        self._profile = self._load_or_init()

    def _load_or_init(self) -> Dict[str, Any]:
        defaults = build_default_profile()
        if not self.profile_file.exists():
            save_json_atomic(self.profile_file, defaults)
            return defaults
        loaded = load_json(self.profile_file, build_default_profile)
        if not isinstance(loaded, dict):
            return defaults
        # Ensure newly added default keys exist without overriding user edits
        return _deep_merge(defaults, loaded)

    def get_profile(self) -> Dict[str, Any]:
        with self._lock:
            return copy.deepcopy(self._profile)

    def update_profile(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(patch, dict):
            raise ValueError("Profile patch must be a JSON object.")

        allowed_sections = {
            "personal",
            "cashflow",
            "execution_rules",
            "pillar_3a_ytd",
            "milestones",
        }
        filtered = {k: v for k, v in patch.items() if k in allowed_sections}
        if not filtered:
            raise ValueError("No valid profile sections provided.")

        with self._lock:
            previous = self._profile
            merged = _deep_merge(previous, filtered)
            # Keep numeric sanity on critical rule fields
            rules = merged.get("execution_rules", {})
            flat_fee = max(0.0, float(rules.get("ibkr_flat_commission_chf", 5.0)))
            max_pct = max(0.1, float(rules.get("max_commission_pct", 0.5)))
            rules["ibkr_flat_commission_chf"] = flat_fee
            rules["max_commission_pct"] = max_pct
            if "min_ticket_chf" not in filtered.get("execution_rules", {}):
                rules["min_ticket_chf"] = round(flat_fee / (max_pct / 100.0), 2) if max_pct > 0 else 1000.0
            merged["last_updated"] = datetime.now().isoformat()

            if not save_json_atomic(self.profile_file, merged):
                raise RuntimeError("Failed to persist wealth profile to disk.")
            self._profile = merged
            return copy.deepcopy(self._profile)

    def record_pillar_3a_contribution(
        self,
        year: Optional[int],
        provider: str,
        amount_chf: float,
        mode: str = "set",
    ) -> Dict[str, Any]:
        """Set or add a Pillar 3a contribution for a given year & provider."""
        target_year = str(int(year if year is not None else datetime.now().year))
        prov = str(provider or "VIAC").strip().upper()
        if not prov:
            raise ValueError("Provider name is required.")
        amount = float(amount_chf)
        if amount < 0:
            raise ValueError("Contribution amount cannot be negative.")

        with self._lock:
            ytd_map = self._profile.setdefault("pillar_3a_ytd", {})
            year_map = ytd_map.setdefault(target_year, {})
            if mode == "add":
                year_map[prov] = round(float(year_map.get(prov, 0.0)) + amount, 2)
            else:
                year_map[prov] = round(amount, 2)
            self._profile["last_updated"] = datetime.now().isoformat()
            if not save_json_atomic(self.profile_file, self._profile):
                raise RuntimeError("Failed to persist Pillar 3a update to disk.")
        return self.get_pillar_3a_status(int(target_year))

    def get_pillar_3a_status(self, year: Optional[int] = None) -> Dict[str, Any]:
        """Return YTD Pillar 3a progress vs statutory limit and estimated ZH tax savings."""
        target_year = int(year if year is not None else datetime.now().year)
        annual_limit = get_pillar_3a_limit(target_year)

        with self._lock:
            raw_year = self._profile.get("pillar_3a_ytd", {}).get(str(target_year), {})
            by_provider = {str(k): round(float(v or 0.0), 2) for k, v in raw_year.items()}
            tax_rate = float(self._profile.get("personal", {}).get("marginal_tax_rate_est", 0.27))

        total_contributed = round(sum(by_provider.values()), 2)
        remaining_room = round(max(0.0, annual_limit - total_contributed), 2)
        pct_filled = round(min(100.0, (total_contributed / annual_limit) * 100.0), 1) if annual_limit > 0 else 0.0

        return {
            "year": target_year,
            "annual_limit_chf": annual_limit,
            "by_provider": by_provider,
            "total_contributed_chf": total_contributed,
            "remaining_room_chf": remaining_room,
            "pct_filled": pct_filled,
            "is_maxed": remaining_room <= 0.01,
            "marginal_tax_rate_est": tax_rate,
            "estimated_tax_savings_chf": round(min(total_contributed, annual_limit) * tax_rate, 2),
            "remaining_tax_savings_chf": round(remaining_room * tax_rate, 2),
        }


_wealth_profile_manager: Optional[WealthProfileManager] = None
_wealth_profile_lock = threading.Lock()


def get_wealth_profile_manager() -> WealthProfileManager:
    global _wealth_profile_manager
    if _wealth_profile_manager is None:
        with _wealth_profile_lock:
            if _wealth_profile_manager is None:
                _wealth_profile_manager = WealthProfileManager()
    return _wealth_profile_manager
