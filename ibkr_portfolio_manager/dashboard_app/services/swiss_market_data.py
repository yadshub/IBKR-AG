"""
Swiss Market Data Handler

Uses unified SECURITY_MASTER metadata, IBKR-correct exchange ('EBS') and
secType ('STK' for ETFs), timezone-aware Europe/Zurich market hours with
moveable SIX holidays, and FX-converted DataFrame allocation math.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import pandas as pd

from .portfolio_schema import SECURITY_MASTER, clean_symbol, to_chf

logger = logging.getLogger(__name__)

ZURICH_TZ = ZoneInfo("Europe/Zurich")


def _easter_sunday(year: int) -> date:
    """Anonymous Gregorian algorithm for Easter Sunday."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


class SwissMarketDataHandler:
    """Handler for Swiss market data and symbol formatting."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.swiss_securities_info: Dict[str, Dict[str, str]] = {
            sym: {
                "name": meta["name"],
                "type": "ETF" if meta["asset_class"] == "etf" else "Stock",
                "exchange": meta["exchange"],
                "currency": meta["currency"],
                "sector": meta["sector"],
                "description": meta["name"],
                "ibkr_symbol": sym,
                "six_symbol": sym,
            }
            for sym, meta in SECURITY_MASTER.items()
            if meta.get("is_swiss")
        }

        self.swiss_market_info = {
            "exchange_name": "SIX Swiss Exchange",
            "exchange_code": "EBS",
            "base_currency": "CHF",
            "trading_hours": {"open": "09:00", "close": "17:30", "timezone": "Europe/Zurich"},
            "settlement_days": 2,
            "market_holidays": self._get_swiss_market_holidays(),
        }

    def format_symbol_for_ibkr(self, symbol: str) -> Dict[str, str]:
        """Format Swiss symbol for IBKR API using EBS exchange and STK secType."""
        sym = clean_symbol(symbol)
        if sym in self.swiss_securities_info:
            info = self.swiss_securities_info[sym]
            return {
                "symbol": info["ibkr_symbol"],
                "exchange": "EBS",
                "currency": info["currency"],
                "secType": "STK",  # IBKR represents ETFs as STK
                "primaryExchange": "EBS",
            }
        self.logger.warning("Unknown Swiss symbol: %s", symbol)
        return {
            "symbol": sym or str(symbol),
            "exchange": "EBS",
            "currency": "CHF",
            "secType": "STK",
        }

    def get_swiss_security_info(self, symbol: str) -> Dict[str, str]:
        sym = clean_symbol(symbol)
        return self.swiss_securities_info.get(
            sym,
            {
                "name": f"Unknown Swiss Security ({sym})",
                "type": "Unknown",
                "exchange": "EBS",
                "currency": "CHF",
                "sector": "Unknown",
                "description": "Information not available",
            },
        )

    def validate_swiss_symbol(self, symbol: str) -> Tuple[bool, str]:
        if not symbol:
            return False, "Empty symbol"
        sym = clean_symbol(symbol)
        if sym not in self.swiss_securities_info:
            return False, f"Symbol {symbol} not in Swiss securities universe"
        return True, "Valid Swiss security"

    def get_swiss_etf_symbols(self) -> List[str]:
        return [s for s, info in self.swiss_securities_info.items() if info["type"] == "ETF"]

    def get_swiss_stock_symbols(self) -> List[str]:
        return [s for s, info in self.swiss_securities_info.items() if info["type"] == "Stock"]

    def get_symbols_by_sector(self, sector: str) -> List[str]:
        return [
            s
            for s, info in self.swiss_securities_info.items()
            if info["sector"].lower() == sector.lower()
        ]

    def format_chf_amount(self, amount: float, include_currency: bool = True) -> str:
        try:
            value = float(amount)
            return f"CHF {value:,.2f}" if include_currency else f"{value:,.2f}"
        except (TypeError, ValueError):
            return "CHF 0.00" if include_currency else "0.00"

    def convert_portfolio_to_swiss_format(self, portfolio_df: pd.DataFrame) -> pd.DataFrame:
        """Enrich portfolio DataFrame with Swiss market metadata and CHF values."""
        if portfolio_df is None or portfolio_df.empty:
            return portfolio_df

        try:
            enhanced_df = portfolio_df.copy()
            sym_col = "Symbol" if "Symbol" in enhanced_df.columns else "symbol"
            val_col = "Market Value" if "Market Value" in enhanced_df.columns else "market_value"
            ccy_col = "Currency" if "Currency" in enhanced_df.columns else "currency"

            names, types, sectors, descs, is_swiss_flags = [], [], [], [], []
            mv_chf_nums, mv_chf_strs = [], []

            for _, row in enhanced_df.iterrows():
                raw_sym = row.get(sym_col, "")
                sym = clean_symbol(raw_sym)
                if sym in self.swiss_securities_info:
                    info = self.swiss_securities_info[sym]
                    names.append(info["name"])
                    types.append(info["type"])
                    sectors.append(info["sector"])
                    descs.append(info["description"])
                    is_swiss_flags.append(True)
                else:
                    names.append("Non-Swiss Security")
                    types.append("Other")
                    sectors.append("Other")
                    descs.append("Not in Swiss universe")
                    is_swiss_flags.append(False)

                ccy = str(row.get(ccy_col, "CHF") or "CHF").upper()
                mv = float(row.get(val_col, 0.0) or 0.0) if val_col in enhanced_df.columns else 0.0
                chf_val = to_chf(mv, ccy)
                mv_chf_nums.append(chf_val)
                mv_chf_strs.append(self.format_chf_amount(chf_val))

            enhanced_df["Swiss_Name"] = names
            enhanced_df["Swiss_Type"] = types
            enhanced_df["Swiss_Sector"] = sectors
            enhanced_df["Swiss_Description"] = descs
            enhanced_df["Is_Swiss_Security"] = is_swiss_flags
            enhanced_df["Market_Value_CHF_Num"] = mv_chf_nums
            enhanced_df["Market_Value_CHF"] = mv_chf_strs
            return enhanced_df

        except Exception as exc:
            self.logger.error("Error converting portfolio to Swiss format: %s", exc)
            return portfolio_df

    def calculate_swiss_allocation(self, portfolio_df: pd.DataFrame) -> Dict[str, float]:
        """Calculate allocation between Swiss ETFs and stocks in CHF."""
        empty = {
            "etf_percentage": 0.0,
            "stock_percentage": 0.0,
            "etf_value_chf": 0.0,
            "stock_value_chf": 0.0,
            "total_swiss_value_chf": 0.0,
            "non_swiss_value_chf": 0.0,
        }
        if portfolio_df is None or portfolio_df.empty:
            return empty

        try:
            enhanced_df = self.convert_portfolio_to_swiss_format(portfolio_df)
            if "Is_Swiss_Security" not in enhanced_df.columns:
                return empty

            val_col = "Market_Value_CHF_Num" if "Market_Value_CHF_Num" in enhanced_df.columns else "Market Value"
            swiss_positions = enhanced_df[enhanced_df["Is_Swiss_Security"] == True]  # noqa: E712
            non_swiss_positions = enhanced_df[enhanced_df["Is_Swiss_Security"] == False]  # noqa: E712

            non_swiss_value = float(non_swiss_positions[val_col].sum()) if not non_swiss_positions.empty else 0.0
            if swiss_positions.empty:
                result = dict(empty)
                result["non_swiss_value_chf"] = non_swiss_value
                return result

            etf_positions = swiss_positions[swiss_positions["Swiss_Type"] == "ETF"]
            stock_positions = swiss_positions[swiss_positions["Swiss_Type"] == "Stock"]

            etf_value = float(etf_positions[val_col].sum()) if not etf_positions.empty else 0.0
            stock_value = float(stock_positions[val_col].sum()) if not stock_positions.empty else 0.0
            total_swiss_value = etf_value + stock_value

            if total_swiss_value > 0:
                etf_pct = (etf_value / total_swiss_value) * 100.0
                stock_pct = (stock_value / total_swiss_value) * 100.0
            else:
                etf_pct = 0.0
                stock_pct = 0.0

            return {
                "etf_percentage": etf_pct,
                "stock_percentage": stock_pct,
                "etf_value_chf": etf_value,
                "stock_value_chf": stock_value,
                "total_swiss_value_chf": total_swiss_value,
                "non_swiss_value_chf": non_swiss_value,
            }
        except Exception as exc:
            self.logger.error("Error calculating Swiss allocation: %s", exc)
            return empty

    def _get_swiss_market_holidays(self, year: Optional[int] = None) -> List[str]:
        """Return SIX Swiss Exchange holidays for ``year`` (including moveable Easter dates)."""
        y = year if year is not None else datetime.now(ZURICH_TZ).year
        easter = _easter_sunday(y)
        holidays = [
            date(y, 1, 1),   # New Year's Day
            date(y, 1, 2),   # Berchtoldstag
            easter - timedelta(days=2),   # Good Friday
            easter + timedelta(days=1),   # Easter Monday
            date(y, 5, 1),   # Labour Day
            easter + timedelta(days=39),  # Ascension Day
            easter + timedelta(days=50),  # Whit Monday
            date(y, 8, 1),   # Swiss National Day
            date(y, 12, 24), # Christmas Eve
            date(y, 12, 25), # Christmas Day
            date(y, 12, 26), # St. Stephen's Day
            date(y, 12, 31), # New Year's Eve
        ]
        return [d.strftime("%Y-%m-%d") for d in holidays]

    def is_swiss_market_open(self, check_time: Optional[datetime] = None) -> bool:
        """Check whether SIX Swiss Exchange is open (09:00-17:30 Europe/Zurich)."""
        if check_time is None:
            local_dt = datetime.now(ZURICH_TZ)
        elif check_time.tzinfo is None:
            local_dt = check_time.replace(tzinfo=ZURICH_TZ)
        else:
            local_dt = check_time.astimezone(ZURICH_TZ)

        if local_dt.weekday() >= 5:
            return False

        if local_dt.strftime("%Y-%m-%d") in self._get_swiss_market_holidays(local_dt.year):
            return False

        secs = local_dt.hour * 3600 + local_dt.minute * 60 + local_dt.second
        open_secs = 9 * 3600
        close_secs = 17 * 3600 + 30 * 60
        return open_secs <= secs < close_secs

    def get_market_status(self) -> Dict[str, str]:
        is_open = self.is_swiss_market_open()
        return {
            "status": "OPEN" if is_open else "CLOSED",
            "exchange": "SIX Swiss Exchange",
            "timezone": "Europe/Zurich",
            "trading_hours": "09:00 - 17:30",
            "currency": "CHF",
        }


def get_swiss_market_handler() -> SwissMarketDataHandler:
    return SwissMarketDataHandler()
