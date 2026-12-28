"""
Action Items Service

Generates and manages actionable growth steps for portfolio optimization.
Uses atomic locked JSON persistence, canonical portfolio schema, mutually
exclusive status transitions, and accurate Swiss tax rules.
"""

from __future__ import annotations

import json
import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .portfolio_schema import (
    KNOWN_ETF_SYMBOLS,
    get_pillar_3a_limit,
    normalize_portfolio_data,
)
from .storage import DATA_DIR, PROJECT_ROOT, load_json, save_json_atomic
from .wealth_profile import get_wealth_profile_manager
from .whole_wallet import get_whole_wallet_snapshot

logger = logging.getLogger(__name__)

ACTION_ITEMS_FILE = DATA_DIR / "action_items.json"


class ActionItemsManager:
    """Thread-safe manager for actionable portfolio optimization steps."""

    PRIORITY_IMMEDIATE = "immediate"
    PRIORITY_SHORT_TERM = "short_term"
    PRIORITY_MEDIUM_TERM = "medium_term"

    STATUS_PENDING = "pending"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_COMPLETED = "completed"
    STATUS_DISMISSED = "dismissed"

    def __init__(self, state_file: Optional[Path] = None):
        self.state_file = Path(state_file) if state_file is not None else ACTION_ITEMS_FILE
        self._lock = threading.RLock()
        self.state = self._load_state()

    def _default_state(self) -> Dict[str, Any]:
        return {
            "completed": {},
            "dismissed": {},
            "in_progress": {},
            "custom_items": [],
        }

    def _load_state(self) -> Dict[str, Any]:
        data = load_json(self.state_file, self._default_state)
        if not isinstance(data, dict):
            return self._default_state()
        for key in ("completed", "dismissed", "in_progress"):
            if not isinstance(data.get(key), dict):
                data[key] = {}
        if not isinstance(data.get("custom_items"), list):
            data["custom_items"] = []
        return data

    def _save_state(self) -> bool:
        with self._lock:
            return save_json_atomic(self.state_file, self.state)

    def get_action_items(
        self,
        portfolio_data: Optional[Dict[str, Any]],
        goals_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate and return prioritized action items with persisted statuses."""
        items: List[Dict[str, Any]] = []
        items.extend(self._generate_tax_optimization_actions(portfolio_data, goals_data))
        items.extend(self._generate_rebalancing_actions(portfolio_data))
        items.extend(self._generate_goal_milestone_actions(portfolio_data, goals_data))
        items.extend(self._generate_periodic_reminders())
        items.extend(self._generate_swiss_regulatory_actions())

        active_items: List[Dict[str, Any]] = []
        with self._lock:
            completed = self.state.get("completed", {})
            dismissed = self.state.get("dismissed", {})
            in_progress = self.state.get("in_progress", {})

            for item in items:
                item_id = item["id"]
                if item_id in completed:
                    item["status"] = self.STATUS_COMPLETED
                    item["completed_at"] = completed[item_id]
                elif item_id in dismissed:
                    item["status"] = self.STATUS_DISMISSED
                    continue
                elif item_id in in_progress:
                    item["status"] = self.STATUS_IN_PROGRESS
                else:
                    item["status"] = self.STATUS_PENDING
                active_items.append(item)

        priority_order = {
            self.PRIORITY_IMMEDIATE: 0,
            self.PRIORITY_SHORT_TERM: 1,
            self.PRIORITY_MEDIUM_TERM: 2,
        }
        status_order = {
            self.STATUS_PENDING: 0,
            self.STATUS_IN_PROGRESS: 1,
            self.STATUS_COMPLETED: 2,
        }
        active_items.sort(
            key=lambda x: (
                status_order.get(x["status"], 3),
                priority_order.get(x["priority"], 3),
            )
        )

        summary = {
            "pending": len([i for i in active_items if i["status"] == self.STATUS_PENDING]),
            "in_progress": len([i for i in active_items if i["status"] == self.STATUS_IN_PROGRESS]),
            "completed": len([i for i in active_items if i["status"] == self.STATUS_COMPLETED]),
            "total": len(active_items),
        }

        return {
            "items": active_items,
            "summary": summary,
            "last_updated": datetime.now().isoformat(),
        }

    def complete_item(self, item_id: str) -> bool:
        """Mark an action item as completed (mutually exclusive)."""
        with self._lock:
            self.state["completed"][item_id] = datetime.now().isoformat()
            self.state["in_progress"].pop(item_id, None)
            self.state["dismissed"].pop(item_id, None)
            return self._save_state()

    def dismiss_item(self, item_id: str) -> bool:
        """Dismiss an action item (mutually exclusive)."""
        with self._lock:
            self.state["dismissed"][item_id] = datetime.now().isoformat()
            self.state["in_progress"].pop(item_id, None)
            self.state["completed"].pop(item_id, None)
            return self._save_state()

    def start_item(self, item_id: str) -> bool:
        """Mark an action item as in progress (mutually exclusive)."""
        with self._lock:
            self.state["in_progress"][item_id] = datetime.now().isoformat()
            self.state["completed"].pop(item_id, None)
            self.state["dismissed"].pop(item_id, None)
            return self._save_state()

    def reset_item(self, item_id: str) -> bool:
        """Reset an action item back to pending."""
        with self._lock:
            self.state["completed"].pop(item_id, None)
            self.state["dismissed"].pop(item_id, None)
            self.state["in_progress"].pop(item_id, None)
            return self._save_state()

    def _generate_tax_optimization_actions(
        self,
        portfolio_data: Optional[Dict[str, Any]],
        goals_data: Optional[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        now = datetime.now()
        limit = get_pillar_3a_limit(now.year)

        try:
            goals_file = PROJECT_ROOT / "financial_goals.json"
            if goals_file.exists():
                with open(goals_file, "r", encoding="utf-8") as fh:
                    goals_config = json.load(fh)
                pillar_3a = goals_config.get("goals", {}).get("pillar_3a_max", {})
                if not pillar_3a.get("enabled", True):
                    est_saving = int(limit * 0.25)
                    items.append(
                        {
                            "id": "tax_enable_pillar_3a",
                            "category": "tax_optimization",
                            "priority": self.PRIORITY_IMMEDIATE,
                            "title": "Enable Pillar 3a Goal",
                            "description": f"Maximize tax-deductible Pillar 3a contributions (CHF {limit:,} max for {now.year}).",
                            "impact": f"Potential tax savings: ~CHF {est_saving:,}/year (25% marginal rate assumed)",
                            "action_text": "Enable in financial_goals.json or dashboard settings",
                            "icon": "fa-piggy-bank",
                        }
                    )
        except Exception as exc:
            logger.error("Error checking Pillar 3a status: %s", exc)

        if now.month >= 10:
            items.append(
                {
                    "id": f"tax_year_end_planning_{now.year}",
                    "category": "tax_optimization",
                    "priority": self.PRIORITY_IMMEDIATE,
                    "title": "Year-End Swiss Tax Checklist",
                    "description": (
                        f"Gather dividend statements for Verrechnungssteuer (35%) and DA-1 reclaim, "
                        f"and confirm Pillar 3a contributions before {now.year} ends."
                    ),
                    "impact": "Ensure full withholding tax reclaim and Pillar 3a deduction",
                    "action_text": "Export Wealth Statement and DA-1 draft from Reports",
                    "icon": "fa-calculator",
                }
            )

        if 1 <= now.month <= 3:
            items.append(
                {
                    "id": f"tax_da1_filing_{now.year}",
                    "category": "tax_optimization",
                    "priority": self.PRIORITY_SHORT_TERM,
                    "title": "Prepare DA-1 Tax Form",
                    "description": "File DA-1 to reclaim foreign treaty withholding tax on dividends.",
                    "impact": "Reclaim up to 15% withholding tax on foreign dividends",
                    "action_text": "Export DA-1 from Reports section",
                    "icon": "fa-file-invoice",
                }
            )

        return items

    def _generate_rebalancing_actions(
        self,
        portfolio_data: Optional[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        norm = normalize_portfolio_data(portfolio_data)
        positions = norm["positions"]
        if not positions:
            return items

        total_value = sum(p["market_value_chf"] for p in positions if p["market_value_chf"] > 0)
        if total_value <= 0:
            return items

        etf_value = 0.0
        stock_value = 0.0
        for pos in positions:
            val = pos["market_value_chf"]
            if val <= 0:
                continue
            sym = pos["symbol"].upper()
            if sym in KNOWN_ETF_SYMBOLS or pos["asset_class"] == "etf":
                etf_value += val
            else:
                stock_value += val

        etf_pct = (etf_value / total_value) * 100.0
        stock_pct = (stock_value / total_value) * 100.0
        target_etf = 67.0
        target_stock = 33.0
        drift = abs(etf_pct - target_etf)

        if drift > 5.0:
            direction = "more ETFs" if etf_pct < target_etf else "more stocks"
            items.append(
                {
                    "id": "rebalance_allocation_drift",
                    "category": "rebalancing",
                    "priority": self.PRIORITY_SHORT_TERM,
                    "title": "Allocation Drift Detected",
                    "description": f"Current: {etf_pct:.0f}% ETF / {stock_pct:.0f}% stocks — Target: {target_etf:.0f}/{target_stock:.0f}",
                    "impact": f"Consider allocating next investment to {direction}",
                    "action_text": "Review allocation in Analytics view",
                    "icon": "fa-balance-scale",
                }
            )

        now = datetime.now()

        # Whole-wallet commission efficiency reminder
        try:
            wallet = get_whole_wallet_snapshot(portfolio_data)
            comm = wallet.get("commission_efficiency", {})
            if comm.get("below_efficiency_threshold"):
                items.append(
                    {
                        "id": "execution_consolidate_tickets",
                        "category": "rebalancing",
                        "priority": self.PRIORITY_SHORT_TERM,
                        "title": f"Avoid Small IBKR Tickets (CHF {comm['flat_commission_chf']:.0f} Fee)",
                        "description": (
                            f"A single CHF {comm['monthly_contribution_chf']:,.0f} order costs "
                            f"{comm['single_ticket_fee_pct']:.2f}% (2 split orders = {comm['split_two_ticket_fee_pct']:.2f}%). "
                            f"Batch to >= CHF {comm['recommended_min_ticket_chf']:,.0f} for <= {comm['max_target_fee_pct']:.1f}% drag."
                        ),
                        "impact": "Save ~1-2.5% instant fee drag per buy",
                        "action_text": "Execute 1 consolidated buy ticket or bi-monthly CHF 1,000 order",
                        "icon": "fa-coins",
                    }
                )
            for warn in wallet.get("concentration_warnings", [])[:2]:
                items.append(
                    {
                        "id": f"lookthrough_cap_{warn['company'].lower().replace(' ', '_').replace('.', '')}",
                        "category": "rebalancing",
                        "priority": self.PRIORITY_SHORT_TERM,
                        "title": f"Look-Through Cap: {warn['company']} ({warn['lookthrough_pct_ibkr']:.1f}%)",
                        "description": (
                            f"Direct ({warn['direct_pct_ibkr']:.1f}%) + CHSPI overlap puts effective weight at "
                            f"{warn['lookthrough_pct_ibkr']:.1f}% of IBKR invested capital."
                        ),
                        "impact": "Hidden overlap reduces diversification",
                        "action_text": "Avoid adding direct shares of this company",
                        "icon": "fa-layer-group",
                    }
                )
        except Exception as exc:
            logger.warning("Whole-wallet action enrichment skipped: %s", exc)

        # Monthly investment reminder uses wealth_profile contribution amount
        monthly_ibkr = float(get_wealth_profile_manager().get_profile().get("cashflow", {}).get("ibkr_monthly_contribution_chf", 500.0))
        if now.day <= 5:
            items.append(
                {
                    "id": f"rebalance_monthly_investment_{now.strftime('%Y_%m')}",
                    "category": "rebalancing",
                    "priority": self.PRIORITY_IMMEDIATE,
                    "title": "Monthly Investment Due",
                    "description": f"Time for your CHF {monthly_ibkr:,.0f} monthly IBKR contribution (prefer 1 consolidated ticket).",
                    "impact": "Stay on track with your systematic investment plan",
                    "action_text": "Review allocation and execute consolidated buy order",
                    "icon": "fa-calendar-check",
                }
            )

        return items

    def _generate_goal_milestone_actions(
        self,
        portfolio_data: Optional[Dict[str, Any]],
        goals_data: Optional[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        if not goals_data or "goals" not in goals_data:
            return items

        for goal_key, goal in goals_data.get("goals", {}).items():
            progress = float(goal.get("progress") or 0.0)
            target = float(goal.get("target") or 0.0)
            current = float(goal.get("current") or 0.0)
            title = goal.get("title", goal_key)

            if 90 <= progress < 100:
                remaining = max(0.0, target - current)
                items.append(
                    {
                        "id": f"goal_approaching_{goal_key}",
                        "category": "goal_milestone",
                        "priority": self.PRIORITY_SHORT_TERM,
                        "title": f"Approaching: {title}",
                        "description": f"You're {progress:.0f}% of the way to your goal!",
                        "impact": f"Only CHF {remaining:,.0f} remaining",
                        "action_text": "Keep up the momentum!",
                        "icon": "fa-flag-checkered",
                    }
                )
            elif progress >= 100:
                items.append(
                    {
                        "id": f"goal_achieved_{goal_key}",
                        "category": "goal_milestone",
                        "priority": self.PRIORITY_MEDIUM_TERM,
                        "title": f"Achieved: {title}",
                        "description": "Congratulations! You've reached this milestone.",
                        "impact": "Consider setting a new target",
                        "action_text": "Review and update goals",
                        "icon": "fa-trophy",
                    }
                )

        return items

    def _generate_periodic_reminders(self) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = [
            {
                "id": "reminder_weekly_ai_review",
                "category": "periodic",
                "priority": self.PRIORITY_MEDIUM_TERM,
                "title": "Review AI Recommendations",
                "description": "Check your AI Wealth Manager for personalized insights.",
                "impact": "Stay informed about portfolio optimization opportunities",
                "action_text": "Go to AI Analysis section",
                "icon": "fa-robot",
            }
        ]
        now = datetime.now()
        if now.day <= 7:
            items.append(
                {
                    "id": f"reminder_monthly_review_{now.strftime('%Y_%m')}",
                    "category": "periodic",
                    "priority": self.PRIORITY_SHORT_TERM,
                    "title": "Monthly Portfolio Review",
                    "description": "Take 15 minutes to review your portfolio performance.",
                    "impact": "Track progress and identify opportunities",
                    "action_text": "Review Analytics and Positions",
                    "icon": "fa-chart-line",
                }
            )
        return items

    def _generate_swiss_regulatory_actions(self) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        now = datetime.now()
        year = now.year
        limit = get_pillar_3a_limit(year)

        if 2 <= now.month <= 4:
            items.append(
                {
                    "id": f"swiss_tax_filing_{year}",
                    "category": "swiss_regulatory",
                    "priority": self.PRIORITY_SHORT_TERM,
                    "title": "Swiss Tax Filing Preparation",
                    "description": f"Prepare documents for {year - 1} tax declaration.",
                    "impact": "Ensure accurate reporting and maximize deductions",
                    "action_text": "Export Wealth Statement from Reports",
                    "icon": "fa-landmark",
                }
            )

        if now.month >= 10:
            p3a = get_wealth_profile_manager().get_pillar_3a_status(year)
            remaining = p3a["remaining_room_chf"]
            if remaining > 0.01:
                items.append(
                    {
                        "id": f"swiss_3a_deadline_{year}",
                        "category": "swiss_regulatory",
                        "priority": self.PRIORITY_IMMEDIATE if now.month == 12 else self.PRIORITY_SHORT_TERM,
                        "title": f"Top Up Pillar 3a (CHF {remaining:,.0f} Left)",
                        "description": (
                            f"CHF {p3a['total_contributed_chf']:,.0f} of CHF {limit:,} contributed for {year}. "
                            f"Deadline is December 31st."
                        ),
                        "impact": f"Estimated ZH tax savings: ~CHF {p3a['remaining_tax_savings_chf']:,.0f}",
                        "action_text": "Transfer remaining room to VIAC before Dec 31",
                        "icon": "fa-hourglass-end",
                    }
                )
            else:
                items.append(
                    {
                        "id": f"swiss_3a_maxed_{year}",
                        "category": "swiss_regulatory",
                        "priority": self.PRIORITY_MEDIUM_TERM,
                        "title": f"{year} Pillar 3a Fully Maxed (CHF {limit:,})",
                        "description": (
                            f"Full annual limit contributed for {year}. "
                            f"Estimated ZH tax savings: ~CHF {p3a['estimated_tax_savings_chf']:,.0f}."
                        ),
                        "impact": "Ready to claim full deduction on ordinary ZH tax return",
                        "action_text": "Save VIAC & UBS annual tax certificates for filing",
                        "icon": "fa-check-circle",
                    }
                )

        return items


_action_items_manager: Optional[ActionItemsManager] = None
_action_items_lock = threading.Lock()


def get_action_items_manager() -> ActionItemsManager:
    global _action_items_manager
    if _action_items_manager is None:
        with _action_items_lock:
            if _action_items_manager is None:
                _action_items_manager = ActionItemsManager()
    return _action_items_manager
