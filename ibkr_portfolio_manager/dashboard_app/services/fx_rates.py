"""Live FX rate service with 1-hour TTL cache and offline fallback.

IMPORTANT: Never modifies ``DEFAULT_FX_TO_CHF`` in ``portfolio_schema.py`` so
offline analytics and unit tests remain deterministic.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime
from typing import Any, Dict, Optional

import requests

from .portfolio_schema import DEFAULT_FX_TO_CHF

logger = logging.getLogger(__name__)

_CACHE_TTL_SECONDS = 3600.0
_TARGET_CURRENCIES = ("USD", "EUR", "GBP", "INR", "JPY", "CAD")
_FRANKFURTER_URL = "https://api.frankfurter.app/latest?from=CHF&to=" + ",".join(_TARGET_CURRENCIES)
_OPEN_ER_API_URL = "https://open.er-api.com/v6/latest/CHF"


class FXRateService:
    """Thread-safe live CHF FX rate fetcher with TTL caching and static fallback."""

    def __init__(self, ttl_seconds: float = _CACHE_TTL_SECONDS):
        self._ttl_seconds = float(ttl_seconds)
        self._lock = threading.Lock()
        self._cached_at: float = 0.0
        self._cached_payload: Optional[Dict[str, Any]] = None

    def _invert_rates(self, raw_from_chf: Dict[str, Any]) -> Dict[str, float]:
        """Convert CHF->CCY map into CCY->CHF map."""
        rates: Dict[str, float] = {"CHF": 1.0}
        for ccy in _TARGET_CURRENCIES:
            raw_val = raw_from_chf.get(ccy)
            if raw_val is None:
                continue
            try:
                num = float(raw_val)
            except (TypeError, ValueError):
                continue
            if num > 0:
                rates[ccy] = round(1.0 / num, 6)
        # Preserve any fallback currency missing from the upstream payload
        for ccy, fallback_val in DEFAULT_FX_TO_CHF.items():
            rates.setdefault(ccy, fallback_val)
        return rates

    def _fetch_frankfurter(self) -> Optional[Dict[str, float]]:
        resp = requests.get(_FRANKFURTER_URL, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        raw_rates = data.get("rates")
        if not isinstance(raw_rates, dict) or not raw_rates:
            return None
        return self._invert_rates(raw_rates)

    def _fetch_open_er_api(self) -> Optional[Dict[str, float]]:
        resp = requests.get(_OPEN_ER_API_URL, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        if data.get("result") not in (None, "success"):
            return None
        raw_rates = data.get("rates")
        if not isinstance(raw_rates, dict) or not raw_rates:
            return None
        return self._invert_rates(raw_rates)

    def get_cached_status(self) -> Dict[str, Any]:
        """Return cached FX metadata without triggering a network request."""
        with self._lock:
            if self._cached_payload is not None:
                return {
                    **self._cached_payload,
                    "rates": dict(self._cached_payload["rates"]),
                }
        return {
            "rates": DEFAULT_FX_TO_CHF.copy(),
            "source": "static_fallback",
            "is_live": False,
            "updated_at": datetime.now().isoformat(),
        }

    def get_rates(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Return CHF-base FX conversion rates (CCY -> CHF)."""
        now = time.monotonic()
        with self._lock:
            if (
                not force_refresh
                and self._cached_payload is not None
                and (now - self._cached_at) < self._ttl_seconds
            ):
                return {
                    **self._cached_payload,
                    "rates": dict(self._cached_payload["rates"]),
                }

        rates: Optional[Dict[str, float]] = None
        source = "static_fallback"
        is_live = False

        try:
            rates = self._fetch_frankfurter()
            if rates:
                source = "frankfurter"
                is_live = True
        except Exception as exc:
            logger.warning("Primary FX provider (frankfurter) failed: %s", exc)

        if not rates:
            try:
                rates = self._fetch_open_er_api()
                if rates:
                    source = "open_er_api"
                    is_live = True
            except Exception as exc:
                logger.warning("Secondary FX provider (open_er_api) failed: %s", exc)

        if not rates:
            rates = DEFAULT_FX_TO_CHF.copy()
            source = "static_fallback"
            is_live = False

        payload: Dict[str, Any] = {
            "rates": rates,
            "source": source,
            "is_live": is_live,
            "updated_at": datetime.now().isoformat(),
        }
        with self._lock:
            self._cached_payload = payload
            self._cached_at = now
        return {**payload, "rates": dict(payload["rates"])}


_fx_service: Optional[FXRateService] = None
_fx_service_lock = threading.Lock()


def get_fx_service() -> FXRateService:
    global _fx_service
    if _fx_service is None:
        with _fx_service_lock:
            if _fx_service is None:
                _fx_service = FXRateService()
    return _fx_service


def get_live_fx_rates(force_refresh: bool = False) -> Dict[str, float]:
    """Convenience helper returning only the CCY->CHF rate dict."""
    return get_fx_service().get_rates(force_refresh=force_refresh)["rates"]
