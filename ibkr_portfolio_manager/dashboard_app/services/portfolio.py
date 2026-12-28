"""Position history tracker with atomic batched persistence and price-based returns."""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from .storage import DATA_DIR, load_json, save_json_atomic

logger = logging.getLogger(__name__)


class PositionTracker:
    """Track historical position data for intraday and weekly metrics."""

    def __init__(self, data_dir: Optional[Path] = None, history_file: Optional[Path] = None):
        if history_file is not None:
            self.data_file = Path(history_file)
        elif data_dir is not None:
            self.data_file = Path(data_dir) / "position_history.json"
        else:
            self.data_file = DATA_DIR / "position_history.json"

        self._lock = threading.RLock()
        self.history: Dict[str, Any] = self._load_history()

    def _load_history(self) -> Dict[str, Any]:
        """Load position history from disk safely."""
        data = load_json(self.data_file, dict)
        return data if isinstance(data, dict) else {}

    def _save_history(self) -> bool:
        """Persist position history atomically."""
        with self._lock:
            return save_json_atomic(self.data_file, self.history)

    def _record_position_locked(
        self,
        symbol: str,
        market_value: float,
        market_price: float,
        now: datetime,
    ) -> bool:
        """Update in-memory record for a single symbol. Caller holds ``self._lock``."""
        if not symbol:
            return False
        mv = float(market_value or 0.0)
        mp = float(market_price or 0.0)
        # Skip unpopulated quotes so open/low aren't locked to 0 all day
        if mv <= 0 and mp <= 0:
            return False

        today = now.strftime("%Y-%m-%d")
        current_time = now.strftime("%H:%M:%S")

        entry = self.history.setdefault(symbol, {"daily": {}})
        daily = entry.setdefault("daily", {})

        if today not in daily:
            daily[today] = {
                "open_value": mv,
                "open_price": mp,
                "open_time": current_time,
                "close_value": mv,
                "close_price": mp,
                "close_time": current_time,
                "high_value": mv,
                "low_value": mv,
                "high_price": mp,
                "low_price": mp,
            }
        else:
            day_data = daily[today]
            # Heal legacy records whose open was accidentally initialized to 0
            if (day_data.get("open_value") or 0) <= 0 and mv > 0:
                day_data["open_value"] = mv
                day_data["low_value"] = mv
            if (day_data.get("open_price") or 0) <= 0 and mp > 0:
                day_data["open_price"] = mp
                day_data["low_price"] = mp

            day_data["close_value"] = mv
            day_data["close_price"] = mp
            day_data["close_time"] = current_time
            if mv > 0:
                day_data["high_value"] = max(day_data.get("high_value", mv), mv)
                prev_low_val = day_data.get("low_value", mv)
                day_data["low_value"] = min(prev_low_val if prev_low_val > 0 else mv, mv)
            if mp > 0:
                day_data["high_price"] = max(day_data.get("high_price", mp), mp)
                prev_low_px = day_data.get("low_price", mp)
                day_data["low_price"] = min(prev_low_px if prev_low_px > 0 else mp, mp)

        # Retain last 30 days
        dates = sorted(daily.keys())
        if len(dates) > 30:
            for old_date in dates[:-30]:
                del daily[old_date]

        return True

    def update_position(self, symbol: str, market_value: float, market_price: float) -> None:
        """Update a single position and persist immediately."""
        with self._lock:
            changed = self._record_position_locked(symbol, market_value, market_price, datetime.now())
            if changed:
                self._save_history()

    def update_positions(self, positions: List[Dict[str, Any]]) -> None:
        """Batch-update all positions and write ``position_history.json`` once."""
        if not positions:
            return
        now = datetime.now()
        any_changed = False
        with self._lock:
            for pos in positions:
                symbol = pos.get("Symbol") or pos.get("symbol") or ""
                mv = pos.get("Market Value", pos.get("market_value", 0.0))
                mp = pos.get("Market Price", pos.get("market_price", 0.0))
                if self._record_position_locked(symbol, mv, mp, now):
                    any_changed = True
            if any_changed:
                self._save_history()

    def get_position_metrics(self, symbol: str, current_value: float, current_price: float) -> Dict[str, Any]:
        """Compute daily/weekly change metrics and 30-day close-price sparkline.

        Percentage returns use ``market_price`` (falling back to ``market_value``
        only if price is unavailable) so share buys/sells are not misreported as PnL.
        """
        metrics: Dict[str, Any] = {
            "today_open_value": None,
            "today_open_price": None,
            "today_change_value": None,
            "today_change_pct": None,
            "week_open_value": None,
            "week_open_price": None,
            "week_change_value": None,
            "week_change_pct": None,
            "week_high": None,
            "week_low": None,
            "sparkline": [],
        }

        with self._lock:
            if symbol not in self.history:
                return metrics
            daily_history = self.history[symbol].get("daily", {})
            if not daily_history:
                return metrics

            all_dates = sorted(daily_history.keys())
            metrics["sparkline"] = [
                daily_history[d].get("close_price", 0.0) for d in all_dates
            ]

            today = datetime.now().strftime("%Y-%m-%d")
            week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")

            cur_val = float(current_value or 0.0)
            cur_px = float(current_price or 0.0)

            if today in daily_history:
                today_data = daily_history[today]
                open_val = float(today_data.get("open_value") or 0.0)
                open_px = float(today_data.get("open_price") or 0.0)
                metrics["today_open_value"] = open_val
                metrics["today_open_price"] = open_px
                metrics["today_change_value"] = cur_val - open_val
                if open_px > 0 and cur_px > 0:
                    metrics["today_change_pct"] = ((cur_px - open_px) / open_px) * 100.0
                elif open_val > 0:
                    metrics["today_change_pct"] = ((cur_val - open_val) / open_val) * 100.0

            week_dates = [d for d in all_dates if d >= week_ago]
            if week_dates:
                week_open = daily_history[week_dates[0]]
                w_open_val = float(week_open.get("open_value") or 0.0)
                w_open_px = float(week_open.get("open_price") or 0.0)
                metrics["week_open_value"] = w_open_val
                metrics["week_open_price"] = w_open_px
                metrics["week_change_value"] = cur_val - w_open_val
                if w_open_px > 0 and cur_px > 0:
                    metrics["week_change_pct"] = ((cur_px - w_open_px) / w_open_px) * 100.0
                elif w_open_val > 0:
                    metrics["week_change_pct"] = ((cur_val - w_open_val) / w_open_val) * 100.0

                metrics["week_high"] = max(daily_history[d].get("high_value", 0.0) for d in week_dates)
                metrics["week_low"] = min(daily_history[d].get("low_value", 0.0) for d in week_dates)

        return metrics


# Singleton instance
position_tracker = PositionTracker()
