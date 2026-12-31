"""
Canonical portfolio schema, FX conversion, Swiss regulatory constants,
and unified security master registry for IBKR Portfolio Manager.
"""

from __future__ import annotations

import logging
import math
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Single fallback FX table (to CHF). Override by passing live rates when available.
DEFAULT_FX_TO_CHF: Dict[str, float] = {
    "CHF": 1.0,
    "USD": 0.88,
    "EUR": 0.95,
    "GBP": 1.12,
    "INR": 0.0105,
}

# Year-end FX rates to CHF (approximate ESTV reference; verify official rates before filing)
ESTV_YEAR_END_FX_TO_CHF: Dict[int, Dict[str, float]] = {
    2025: {"CHF": 1.0, "USD": 0.88, "EUR": 0.94, "GBP": 1.11, "INR": 0.0103, "JPY": 0.0056, "CAD": 0.62},
    2026: {"CHF": 1.0, "USD": 0.8621, "EUR": 0.9228, "GBP": 1.1028, "INR": 0.0105, "JPY": 0.0053, "CAD": 0.6008},
}


def get_estv_fx_rates(year: Optional[int] = None) -> Dict[str, float]:
    """Return year-end FX-to-CHF rates for a tax year (falls back to DEFAULT_FX_TO_CHF)."""
    target = year if year is not None else datetime.now().year
    if target in ESTV_YEAR_END_FX_TO_CHF:
        return ESTV_YEAR_END_FX_TO_CHF[target].copy()
    latest = max(ESTV_YEAR_END_FX_TO_CHF.keys())
    if target > latest:
        return ESTV_YEAR_END_FX_TO_CHF[latest].copy()
    return DEFAULT_FX_TO_CHF.copy()


# Approximate look-through weights inside iShares Core SPI ETF (CHSPI)
CHSPI_LOOKTHROUGH_TOP_WEIGHTS: Dict[str, float] = {
    "NESN": 0.14,
    "ROP": 0.13,
    "NOVN": 0.12,
    "UBSG": 0.06,
    "ABBN": 0.05,
    "ZURN": 0.05,
    "LONN": 0.03,
    "SREN": 0.025,
}

CHSPI_LOOKTHROUGH_SECTORS: Dict[str, float] = {
    "Healthcare": 0.34,
    "Financials": 0.18,
    "Consumer Staples": 0.16,
    "Industrials": 0.12,
    "Materials": 0.08,
    "Other": 0.12,
}

# Look-through profiles for manual assets (e.g. VIAC Global 80, UBS Vitainvest World 100)
LOOKTHROUGH_PROFILES: Dict[str, Dict[str, Dict[str, float]]] = {
    "viac_global_80": {
        "asset_classes": {
            "Equities": 0.802,
            "Real Estate": 0.101,
            "Gold & Commodities": 0.049,
            "Bonds": 0.039,
            "Cash": 0.009,
        },
        "currencies": {
            "CHF": 0.395,
            "USD": 0.350,
            "EUR": 0.059,
            "JPY": 0.043,
            "Other": 0.153,
        },
        "regions": {
            "Switzerland": 0.374,
            "North America": 0.346,
            "Asia": 0.137,
            "Europe": 0.118,
            "Other": 0.025,
        },
    },
    "ubs_world_100": {
        "asset_classes": {"Equities": 1.0},
        "currencies": {"USD": 0.65, "EUR": 0.12, "CHF": 0.03, "JPY": 0.06, "Other": 0.14},
        "regions": {"North America": 0.68, "Europe": 0.16, "Asia": 0.11, "Switzerland": 0.03, "Other": 0.02},
    },
    "cash": {"asset_classes": {"Cash": 1.0}},
    "gold": {"asset_classes": {"Gold & Commodities": 1.0}},
    "ulip": {"asset_classes": {"Locked ULIP": 1.0}},
    "real_estate": {"asset_classes": {"Real Estate": 1.0}},
}

# Approximate look-through profiles for broad global equity ETFs held in IBKR
_FTSE_ALL_WORLD_LOOKTHROUGH: Dict[str, Dict[str, float]] = {
    "currencies": {"USD": 0.62, "EUR": 0.12, "JPY": 0.06, "GBP": 0.04, "CHF": 0.025, "Other": 0.135},
    "sectors": {
        "Technology": 0.25,
        "Financials": 0.16,
        "Industrials": 0.11,
        "Consumer Discretionary": 0.11,
        "Healthcare": 0.10,
        "Communication Services": 0.08,
        "Consumer Staples": 0.06,
        "Energy": 0.04,
        "Other": 0.09,
    },
    "regions": {"North America": 0.65, "Europe": 0.15, "Asia": 0.15, "Switzerland": 0.025, "Other": 0.025},
}

GLOBAL_ETF_LOOKTHROUGH: Dict[str, Dict[str, Dict[str, float]]] = {
    "VWRA": _FTSE_ALL_WORLD_LOOKTHROUGH,
    "VWRL": _FTSE_ALL_WORLD_LOOKTHROUGH,
    "VT": _FTSE_ALL_WORLD_LOOKTHROUGH,
}

# Canonical company name map so alias tickers (ROG / ROP) never double-count
CANONICAL_COMPANY_NAME: Dict[str, str] = {
    "ROP": "Roche Holding AG",
    "ROG": "Roche Holding AG",
    "NESN": "Nestlé S.A.",
    "NOVN": "Novartis AG",
    "UBSG": "UBS Group AG",
    "UBS": "UBS Group AG",
    "ABBN": "ABB Ltd",
    "SREN": "Swiss Re AG",
    "ZURN": "Zurich Insurance Group AG",
    "LONN": "Lonza Group AG",
    "GIVN": "Givaudan SA",
    "SIKA": "Sika AG",
    "ALC": "Alcon Inc.",
}

# Official Swiss Pillar 3a maximum annual contribution for employees with a 2nd pillar (CHF)
SWISS_PILLAR_3A_MAX_BY_YEAR: Dict[int, int] = {
    2023: 7056,
    2024: 7056,
    2025: 7258,
    2026: 7258,
}

# Unified SIX Swiss Exchange / common security master registry
SECURITY_MASTER: Dict[str, Dict[str, Any]] = {
    "CHSPI": {
        "name": "iShares Core SPI ETF (CH)",
        "sector": "Swiss Broad Market ETF",
        "asset_class": "etf",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "CHSMI": {
        "name": "iShares Core SMI ETF (CH)",
        "sector": "Swiss Large Cap ETF",
        "asset_class": "etf",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "CSSMI": {
        "name": "iShares Core SMI ETF (CH)",
        "sector": "Swiss Large Cap ETF",
        "asset_class": "etf",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "SPMCHA": {
        "name": "UBS ETF (CH) SPI Mid",
        "sector": "Swiss Mid Cap ETF",
        "asset_class": "etf",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "ZGLD": {
        "name": "Swisscanto (CH) Gold ETF",
        "sector": "Commodities",
        "asset_class": "commodity",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "NESN": {
        "name": "Nestlé S.A.",
        "sector": "Consumer Staples",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "ROG": {
        "name": "Roche Holding AG",
        "sector": "Healthcare",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "ROP": {
        "name": "Roche Holding AG",
        "sector": "Healthcare",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "NOVN": {
        "name": "Novartis AG",
        "sector": "Healthcare",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "UBSG": {
        "name": "UBS Group AG",
        "sector": "Financials",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "UBS": {
        "name": "UBS Group AG",
        "sector": "Financials",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "ABBN": {
        "name": "ABB Ltd",
        "sector": "Industrials",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "LONN": {
        "name": "Lonza Group AG",
        "sector": "Healthcare",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "GIVN": {
        "name": "Givaudan SA",
        "sector": "Materials",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "ZURN": {
        "name": "Zurich Insurance Group AG",
        "sector": "Financials",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "SIKA": {
        "name": "Sika AG",
        "sector": "Materials",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "ALC": {
        "name": "Alcon Inc.",
        "sector": "Healthcare",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "SREN": {
        "name": "Swiss Re AG",
        "sector": "Financials",
        "asset_class": "stock",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": True,
        "country": "CH",
    },
    "ASME": {
        "name": "ASML Holding N.V.",
        "sector": "Technology",
        "asset_class": "stock",
        "currency": "EUR",
        "exchange": "IBIS",
        "primary_exchange": "AEB",
        "sec_type": "STK",
        "is_swiss": False,
        "country": "NL",
    },
    "VT": {
        "name": "Vanguard Total World Stock ETF",
        "sector": "Global Equity ETF",
        "asset_class": "etf",
        "currency": "USD",
        "exchange": "ARCA",
        "primary_exchange": "ARCA",
        "sec_type": "STK",
        "is_swiss": False,
        "country": "US",
    },
    "VWRL": {
        "name": "Vanguard FTSE All-World UCITS ETF",
        "sector": "Global Equity ETF",
        "asset_class": "etf",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": False,
        "country": "IE",
    },
    "VWRA": {
        "name": "Vanguard FTSE All-World UCITS ETF (Acc)",
        "sector": "Global Equity ETF",
        "asset_class": "etf",
        "currency": "CHF",
        "exchange": "EBS",
        "primary_exchange": "EBS",
        "sec_type": "STK",
        "is_swiss": False,
        "country": "IE",
    },
    "VOO": {
        "name": "Vanguard S&P 500 ETF",
        "sector": "US Equity ETF",
        "asset_class": "etf",
        "currency": "USD",
        "exchange": "ARCA",
        "primary_exchange": "ARCA",
        "sec_type": "STK",
        "is_swiss": False,
        "country": "US",
    },
    "SPY": {
        "name": "SPDR S&P 500 ETF Trust",
        "sector": "US Equity ETF",
        "asset_class": "etf",
        "currency": "USD",
        "exchange": "ARCA",
        "primary_exchange": "ARCA",
        "sec_type": "STK",
        "is_swiss": False,
        "country": "US",
    },
}

KNOWN_ETF_SYMBOLS = {
    sym for sym, meta in SECURITY_MASTER.items() if meta.get("asset_class") == "etf"
}

COUNTRY_BY_CURRENCY = {
    "CHF": "CH",
    "USD": "US",
    "EUR": "EU",
    "GBP": "GB",
    "INR": "IN",
    "JPY": "JP",
}


def get_pillar_3a_limit(year: Optional[int] = None) -> int:
    """Return official Swiss Pillar 3a max annual contribution (employees w/ 2nd pillar)."""
    target_year = year if year is not None else datetime.now().year
    if target_year in SWISS_PILLAR_3A_MAX_BY_YEAR:
        return SWISS_PILLAR_3A_MAX_BY_YEAR[target_year]
    if target_year >= 2025:
        return SWISS_PILLAR_3A_MAX_BY_YEAR[2026]
    return SWISS_PILLAR_3A_MAX_BY_YEAR[2024]


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        num = float(value)
        if math.isnan(num) or math.isinf(num):
            return default
        return num
    except (TypeError, ValueError):
        return default


def clean_symbol(symbol: Any) -> str:
    """Normalize a ticker symbol, stripping trailing .SW/.VX exchange suffixes."""
    sym = str(symbol or "").strip().upper()
    for suffix in (".SW", ".VX"):
        if sym.endswith(suffix):
            sym = sym[: -len(suffix)]
    return sym


def convert_to_chf(
    amount: Any,
    currency: Optional[str] = "CHF",
    fx_rates: Optional[Dict[str, float]] = None,
) -> Tuple[float, bool]:
    """Convert ``amount`` from ``currency`` into CHF.

    Returns ``(chf_amount, known_currency)``.
    If currency is unknown, logs a warning and returns ``(_safe_float(amount), False)``.
    """
    value = _safe_float(amount, 0.0)
    ccy = str(currency or "CHF").strip().upper()
    rates = fx_rates if fx_rates is not None else DEFAULT_FX_TO_CHF
    if ccy in rates:
        return value * float(rates[ccy]), True
    logger.warning("Unknown currency '%s' encountered during CHF conversion; leaving unconverted.", ccy)
    return value, False


def to_chf(
    amount: Any,
    currency: Optional[str] = "CHF",
    fx_rates: Optional[Dict[str, float]] = None,
) -> float:
    """Convenience wrapper returning only the converted CHF float."""
    converted, _ = convert_to_chf(amount, currency, fx_rates)
    return converted


def get_security_info(symbol: str, currency: Optional[str] = None) -> Dict[str, Any]:
    """Look up unified metadata for a security symbol."""
    raw = str(symbol or "").strip().upper()
    base = clean_symbol(raw)
    if base in SECURITY_MASTER:
        info = SECURITY_MASTER[base].copy()
        info["symbol"] = base
        return info

    ccy = str(currency or "CHF").strip().upper()
    inferred_swiss = raw.endswith((".SW", ".VX"))
    return {
        "symbol": base,
        "name": base,
        "sector": "Other",
        "asset_class": "stock",
        "currency": ccy,
        "exchange": "EBS" if inferred_swiss else "SMART",
        "primary_exchange": "EBS" if inferred_swiss else "SMART",
        "sec_type": "STK",
        "is_swiss": inferred_swiss,
        "country": COUNTRY_BY_CURRENCY.get(ccy, "UNKNOWN"),
    }


def is_swiss_security(symbol: str, currency: Optional[str] = None) -> bool:
    """Determine if a ticker represents a Swiss-domiciled/SIX security."""
    return bool(get_security_info(symbol, currency).get("is_swiss", False))


def _is_cash_symbol(symbol: str) -> bool:
    sym = str(symbol or "").strip().upper()
    return sym in {"CHF", "USD", "EUR", "GBP", "INR", "CASH", "BASE_CURRENCY"} or "CASH" in sym


def _extract_raw_positions(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    if isinstance(data.get("positions"), list):
        return data["positions"]
    if isinstance(data.get("portfolio"), dict) and isinstance(data["portfolio"].get("positions"), list):
        return data["portfolio"]["positions"]
    if isinstance(data.get("holdings"), list):
        return data["holdings"]
    return []


def normalize_portfolio_data(
    portfolio_data: Optional[Dict[str, Any]],
    fx_rates: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Normalize any supported portfolio dictionary shape into one canonical schema.

    Supports:
    - ``None`` / empty dict (returns ``connected: False`` with zeros)
    - Raw IBKR shape: ``{'account': {...}, 'positions': [{'Symbol', 'Market Value', ...}]}``
    - Wrapped LLM shape: ``{'portfolio': {'total_value', 'total_cash', 'positions': [...]}}``
    - Legacy scenarios shape: ``{'total_portfolio_chf': ..., 'holdings': [{'symbol', 'value_chf', ...}]}``
    """
    if not isinstance(portfolio_data, dict) or not portfolio_data:
        return {
            "connected": False,
            "account_id": "NOT CONNECTED",
            "total_value_chf": 0.0,
            "total_cash_chf": 0.0,
            "unrealized_pnl_chf": 0.0,
            "cost_basis_chf": 0.0,
            "manual_assets_total_chf": 0.0,
            "manual_assets": [],
            "net_worth_chf": 0.0,
            "positions": [],
            "fx_warnings": [],
        }

    account = portfolio_data.get("account") if isinstance(portfolio_data.get("account"), dict) else {}
    wrapped = portfolio_data.get("portfolio") if isinstance(portfolio_data.get("portfolio"), dict) else {}

    account_id = str(account.get("account_id") or wrapped.get("account_id") or "IBKR Account")
    connected_flag = account_id not in ("NOT CONNECTED", "ERROR", "") and account.get("status") != "disconnected"

    raw_positions = _extract_raw_positions(portfolio_data)
    fx_warnings: List[str] = []
    positions: List[Dict[str, Any]] = []

    for raw in raw_positions:
        if not isinstance(raw, dict):
            continue
        symbol_raw = raw.get("Symbol") or raw.get("symbol") or ""
        symbol = str(symbol_raw).strip()
        if not symbol or _is_cash_symbol(symbol):
            continue

        quantity = _safe_float(raw.get("Position", raw.get("quantity", raw.get("shares", 0.0))))
        currency = str(raw.get("Currency") or raw.get("currency") or "CHF").strip().upper()

        has_chf_value = "value_chf" in raw and "Market Value" not in raw and "value" not in raw
        market_value = _safe_float(
            raw.get("Market Value", raw.get("marketValue", raw.get("value", raw.get("value_chf", 0.0))))
        )
        market_price = _safe_float(raw.get("Market Price", raw.get("marketPrice", raw.get("price", 0.0))))
        if market_price == 0.0 and quantity != 0.0 and market_value != 0.0:
            market_price = market_value / quantity

        unrealized_pnl = _safe_float(
            raw.get("Unrealized PnL", raw.get("unrealizedPNL", raw.get("pnl", 0.0)))
        )
        avg_cost = _safe_float(raw.get("Average Cost", raw.get("averageCost", raw.get("avg_cost", 0.0))))

        if has_chf_value:
            market_value_chf = market_value
            unrealized_pnl_chf = unrealized_pnl
            known = True
        else:
            market_value_chf, known = convert_to_chf(market_value, currency, fx_rates)
            unrealized_pnl_chf, _ = convert_to_chf(unrealized_pnl, currency, fx_rates)
        if not known and currency not in fx_warnings:
            fx_warnings.append(currency)

        if quantity != 0 and avg_cost > 0:
            cost_basis_local = quantity * avg_cost
            cost_basis_chf, _ = convert_to_chf(cost_basis_local, currency, fx_rates) if not has_chf_value else (cost_basis_local, True)
        else:
            cost_basis_chf = market_value_chf - unrealized_pnl_chf

        sec = get_security_info(symbol, currency)
        description = str(
            raw.get("CorporateName")
            or raw.get("Description")
            or raw.get("description")
            or raw.get("name")
            or sec.get("name")
            or symbol
        )

        positions.append(
            {
                "symbol": clean_symbol(symbol) or symbol.upper(),
                "raw_symbol": symbol,
                "description": description,
                "corporate_name": str(raw.get("CorporateName") or sec.get("name") or description),
                "quantity": quantity,
                "market_price": market_price,
                "market_value": market_value,
                "market_value_chf": market_value_chf,
                "unrealized_pnl": unrealized_pnl,
                "unrealized_pnl_chf": unrealized_pnl_chf,
                "average_cost": avg_cost,
                "cost_basis_chf": cost_basis_chf,
                "currency": currency,
                "is_swiss": sec["is_swiss"],
                "sector": sec["sector"],
                "asset_class": sec["asset_class"],
                "country": sec["country"],
                "isin": str(raw.get("isin") or raw.get("ISIN") or ""),
                "weight_pct": 0.0,
            }
        )

    positions_total_chf = sum(p["market_value_chf"] for p in positions)
    positions_pnl_chf = sum(p["unrealized_pnl_chf"] for p in positions)
    positions_cost_chf = sum(p["cost_basis_chf"] for p in positions)

    raw_total_value = account.get(
        "total_value",
        wrapped.get("total_value", portfolio_data.get("total_portfolio_chf", portfolio_data.get("total_value"))),
    )
    total_value_chf = positions_total_chf if positions else _safe_float(raw_total_value, 0.0)

    raw_cash = account.get(
        "total_cash",
        wrapped.get("total_cash", portfolio_data.get("cash", portfolio_data.get("total_cash", 0.0))),
    )
    total_cash_chf = _safe_float(raw_cash, 0.0)

    raw_pnl = account.get(
        "unrealized_pnl",
        wrapped.get("total_pnl", portfolio_data.get("unrealized_pnl")),
    )
    unrealized_pnl_chf = positions_pnl_chf if positions else _safe_float(raw_pnl, 0.0)

    if positions_total_chf > 0:
        for p in positions:
            p["weight_pct"] = (p["market_value_chf"] / positions_total_chf) * 100.0

    manual_block = portfolio_data.get("manual_assets")
    manual_assets: List[Dict[str, Any]] = []
    manual_total_chf = 0.0
    if isinstance(manual_block, dict):
        manual_assets = manual_block.get("assets", []) if isinstance(manual_block.get("assets"), list) else []
        manual_total_chf = _safe_float(manual_block.get("total_value_chf", 0.0))
    elif isinstance(manual_block, list):
        manual_assets = manual_block
        manual_total_chf = sum(
            to_chf(a.get("balance", 0.0), a.get("currency", "CHF"), fx_rates)
            for a in manual_assets
            if isinstance(a, dict)
        )

    net_worth_chf = total_value_chf + total_cash_chf + manual_total_chf

    if raw_positions or raw_total_value is not None or manual_total_chf > 0:
        if account.get("status") != "disconnected" and account_id != "NOT CONNECTED":
            connected_flag = True

    return {
        "connected": connected_flag,
        "account_id": account_id,
        "total_value_chf": total_value_chf,
        "total_cash_chf": total_cash_chf,
        "unrealized_pnl_chf": unrealized_pnl_chf,
        "cost_basis_chf": positions_cost_chf,
        "manual_assets_total_chf": manual_total_chf,
        "manual_assets": manual_assets,
        "net_worth_chf": net_worth_chf,
        "positions": positions,
        "fx_warnings": fx_warnings,
    }
