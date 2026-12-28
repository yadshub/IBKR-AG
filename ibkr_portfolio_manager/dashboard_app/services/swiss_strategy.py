"""
Swiss Investment Strategy Module

Uses consistent percentage units (0-100) internally, matches config.py's actual
key names, supports both Title-Case IBKR and lowercase DataFrame columns, and
enforces monthly budget constraints cleanly.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List

import pandas as pd

from config import get_config
from .portfolio_schema import clean_symbol

logger = logging.getLogger(__name__)


def _to_pct_100(value: float) -> float:
    """Convert decimal fraction (0.67) to percentage (67.0); pass 0-100 values through."""
    val = float(value)
    return val * 100.0 if 0.0 < val <= 1.0 else val


class SwissInvestmentStrategy:
    """Swiss-focused investment strategy implementation."""

    def __init__(self):
        self.config = get_config().get("swiss", {})
        target_alloc = self.config.get("target_allocation", {})
        self.target_etf_allocation = _to_pct_100(target_alloc.get("etf_percentage", 0.67))
        self.target_stock_allocation = _to_pct_100(target_alloc.get("stock_percentage", 0.33))
        self.rebalance_threshold = _to_pct_100(target_alloc.get("rebalance_threshold", 0.05))
        self.monthly_investment = float(self.config.get("monthly_investment", {}).get("total_amount", 300))

        raw_sec = self.config.get("swiss_securities", {})
        etfs: List[str] = []
        if "etfs" in raw_sec:
            etfs.extend(raw_sec["etfs"])
        if raw_sec.get("primary_etf"):
            etfs.append(raw_sec["primary_etf"])
        etfs.extend(raw_sec.get("secondary_etfs", []))
        self.etf_symbols = list(dict.fromkeys(clean_symbol(s) for s in etfs if s))

        stocks: List[str] = []
        if "individual_stocks" in raw_sec:
            stocks.extend(raw_sec["individual_stocks"])
        stocks.extend(raw_sec.get("core_stocks", []))
        # Include IBKR's alternate Roche symbol
        if "ROG" in stocks and "ROP" not in stocks:
            stocks.append("ROP")
        self.stock_symbols = list(dict.fromkeys(clean_symbol(s) for s in stocks if s))

        raw_limits = self.config.get("swiss_risk_limits", {})
        self.max_single_stock_pct = _to_pct_100(
            raw_limits.get(
                "max_single_stock",
                raw_limits.get("max_single_stock_percentage", raw_limits.get("max_single_position_percentage", 0.15)),
            )
        )
        self.max_sector_concentration_pct = _to_pct_100(raw_limits.get("max_sector_concentration", 0.35))

    def calculate_current_allocation(self, portfolio_data: pd.DataFrame) -> Dict[str, float]:
        """Calculate current allocation between Swiss ETFs and individual stocks."""
        empty = {
            "etf_percentage": 0.0,
            "stock_percentage": 0.0,
            "etf_value_chf": 0.0,
            "stock_value_chf": 0.0,
            "total_value_chf": 0.0,
        }
        try:
            if portfolio_data is None or portfolio_data.empty:
                return empty

            sym_col = "Symbol" if "Symbol" in portfolio_data.columns else ("symbol" if "symbol" in portfolio_data.columns else None)
            val_col = "Market Value" if "Market Value" in portfolio_data.columns else ("market_value" if "market_value" in portfolio_data.columns else None)
            if not sym_col or not val_col:
                logger.warning("Portfolio DataFrame missing symbol/market_value columns.")
                return empty

            df = portfolio_data.copy()
            df["_clean_sym"] = df[sym_col].apply(clean_symbol)
            df["_val"] = pd.to_numeric(df[val_col], errors="coerce").fillna(0.0)

            etf_value = float(df[df["_clean_sym"].isin(self.etf_symbols)]["_val"].sum())
            stock_value = float(df[df["_clean_sym"].isin(self.stock_symbols)]["_val"].sum())
            total_value = etf_value + stock_value

            if total_value <= 0:
                return empty

            return {
                "etf_percentage": (etf_value / total_value) * 100.0,
                "stock_percentage": (stock_value / total_value) * 100.0,
                "etf_value_chf": etf_value,
                "stock_value_chf": stock_value,
                "total_value_chf": total_value,
            }
        except Exception as exc:
            logger.error("Error calculating current allocation: %s", exc)
            return empty

    def calculate_allocation_drift(self, current_allocation: Dict[str, float]) -> Dict[str, Any]:
        """Calculate drift from target allocation (all percentages 0-100)."""
        etf_drift = current_allocation["etf_percentage"] - self.target_etf_allocation
        stock_drift = current_allocation["stock_percentage"] - self.target_stock_allocation
        total_value = current_allocation["total_value_chf"]

        if total_value > 0:
            target_etf_value = total_value * (self.target_etf_allocation / 100.0)
            target_stock_value = total_value * (self.target_stock_allocation / 100.0)
            etf_rebalance_chf = target_etf_value - current_allocation["etf_value_chf"]
            stock_rebalance_chf = target_stock_value - current_allocation["stock_value_chf"]
        else:
            etf_rebalance_chf = 0.0
            stock_rebalance_chf = 0.0

        max_drift = max(abs(etf_drift), abs(stock_drift))
        needs_rebalancing = max_drift > self.rebalance_threshold
        severity = "high" if max_drift > 10.0 else ("medium" if max_drift > self.rebalance_threshold else "low")

        return {
            "etf_drift_percentage": etf_drift,
            "stock_drift_percentage": stock_drift,
            "etf_rebalance_chf": etf_rebalance_chf,
            "stock_rebalance_chf": stock_rebalance_chf,
            "needs_rebalancing": needs_rebalancing,
            "rebalance_threshold": self.rebalance_threshold,
            "drift_severity": severity,
        }

    def analyze_current_portfolio_status(self) -> Dict[str, Any]:
        current_portfolio = self.config.get("current_portfolio", {})
        if not current_portfolio:
            return {"status": "no_portfolio_data"}

        total_value = float(current_portfolio.get("total_value_chf", 0.0))
        positions = current_portfolio.get("positions", {})
        unrealized_pnl = float(current_portfolio.get("unrealized_pnl_chf", 0.0))

        etf_value = sum(
            float(pos.get("value_chf", 0.0))
            for pos in positions.values()
            if pos.get("target_category") == "swiss_etf"
        )
        stock_value = sum(
            float(pos.get("value_chf", 0.0))
            for pos in positions.values()
            if pos.get("target_category") == "swiss_stock"
        )

        current_etf_pct = (etf_value / total_value) * 100.0 if total_value > 0 else 0.0
        current_stock_pct = (stock_value / total_value) * 100.0 if total_value > 0 else 0.0
        etf_drift = current_etf_pct - self.target_etf_allocation
        stock_drift = current_stock_pct - self.target_stock_allocation

        cost_basis = total_value - unrealized_pnl
        pnl_pct = (unrealized_pnl / cost_basis) * 100.0 if cost_basis > 0 else 0.0

        next_month_plan = self.generate_next_month_investment_plan(
            current_etf_pct / 100.0, current_stock_pct / 100.0, total_value
        )

        return {
            "portfolio_summary": {
                "total_value_chf": total_value,
                "unrealized_pnl_chf": unrealized_pnl,
                "pnl_percentage": pnl_pct,
                "positions_count": len(positions),
            },
            "allocation_analysis": {
                "current_etf_percentage": current_etf_pct,
                "current_stock_percentage": current_stock_pct,
                "target_etf_percentage": self.target_etf_allocation,
                "target_stock_percentage": self.target_stock_allocation,
                "etf_drift": etf_drift,
                "stock_drift": stock_drift,
                "drift_status": "acceptable" if abs(etf_drift) < self.rebalance_threshold else "needs_attention",
            },
            "next_month_investment": next_month_plan,
            "portfolio_health": self._assess_portfolio_health(positions, total_value),
            "timestamp": datetime.now().isoformat(),
        }

    def generate_next_month_investment_plan(
        self,
        current_etf_fraction: float,
        current_stock_fraction: float,
        current_value: float,
    ) -> Dict[str, Any]:
        """Generate a monthly investment plan strictly bounded by ``self.monthly_investment``."""
        budget = self.monthly_investment
        target_etf_frac = self.target_etf_allocation / 100.0
        target_stock_frac = self.target_stock_allocation / 100.0

        future_total = current_value + budget
        needed_etf = max(0.0, future_total * target_etf_frac - current_value * current_etf_fraction)
        needed_stock = max(0.0, future_total * target_stock_frac - current_value * current_stock_fraction)
        positive_total = needed_etf + needed_stock

        if positive_total <= 0:
            etf_investment = budget * target_etf_frac
            stock_investment = budget * target_stock_frac
            strategy = "maintain_targets"
        else:
            # Always scale strictly to the available monthly budget (no overflow!)
            etf_investment = budget * (needed_etf / positive_total)
            stock_investment = budget * (needed_stock / positive_total)
            strategy = "rebalancing_to_target" if abs(needed_etf - needed_stock) > 0 else "maintain_targets"

        return {
            "total_budget_chf": budget,
            "recommended_etf_investment_chf": round(etf_investment, 2),
            "recommended_stock_investment_chf": round(stock_investment, 2),
            "strategy": strategy,
            "primary_etf": self.etf_symbols[0] if self.etf_symbols else "CHSPI",
            "stock_recommendations": self._get_next_stock_recommendations(current_value),
            "rationale": (
                f"Current allocation: {current_etf_fraction * 100:.1f}% ETF, "
                f"{current_stock_fraction * 100:.1f}% stocks"
            ),
        }

    def _get_next_stock_recommendations(self, current_value: float) -> List[Dict[str, Any]]:
        swiss_stocks = [
            {"symbol": "ROG", "name": "Roche", "sector": "Healthcare", "rationale": "Healthcare diversification, defensive characteristics"},
            {"symbol": "NOVN", "name": "Novartis", "sector": "Healthcare", "rationale": "Pharma sector, complements Nestlé consumer focus"},
            {"symbol": "UBSG", "name": "UBS", "sector": "Financials", "rationale": "Financial sector exposure, Swiss market leader"},
            {"symbol": "ABBN", "name": "ABB", "sector": "Industrials", "rationale": "Industrial/tech exposure, global operations"},
        ]
        return [
            {
                "symbol": s["symbol"],
                "company_name": s["name"],
                "sector": s["sector"],
                "recommended_allocation_chf": 50,
                "rationale": s["rationale"],
                "priority": "high" if s["symbol"] == "ROG" else "medium",
            }
            for s in swiss_stocks[:3]
        ]

    def _assess_portfolio_health(self, positions: Dict[str, Any], total_value: float) -> Dict[str, Any]:
        swiss_set = set(self.etf_symbols) | set(self.stock_symbols)
        swiss_count = sum(1 for sym in positions.keys() if clean_symbol(sym) in swiss_set)
        return {
            "position_count": len(positions),
            "diversification_score": min(80, len(positions) * 25) if len(positions) >= 2 else 20,
            "risk_level": "very_low" if total_value < 1000 else ("low" if total_value < 5000 else "moderate"),
            "swiss_focus_score": (swiss_count / max(1, len(positions))) * 100.0,
        }

    def generate_monthly_investment_plan(self, current_allocation: Dict[str, float]) -> Dict[str, Any]:
        """Generate monthly investment plan aligned to target allocation (0-100 scale)."""
        try:
            available_amount = self.monthly_investment
            if current_allocation.get("total_value_chf", 0.0) <= 0:
                etf_inv = available_amount * (self.target_etf_allocation / 100.0)
                stock_inv = available_amount * (self.target_stock_allocation / 100.0)
                return {
                    "total_investment_chf": available_amount,
                    "etf_investment_chf": round(etf_inv, 2),
                    "stock_investment_chf": round(stock_inv, 2),
                    "etf_percentage_of_monthly": self.target_etf_allocation,
                    "stock_percentage_of_monthly": self.target_stock_allocation,
                    "strategy": "initial_allocation",
                    "primary_etf_recommendation": self.etf_symbols[0] if self.etf_symbols else "CHSPI",
                    "stock_recommendations": self._get_stock_recommendations(),
                    "drift_correction": False,
                }

            drift_info = self.calculate_allocation_drift(current_allocation)
            if drift_info["needs_rebalancing"]:
                if drift_info["etf_drift_percentage"] < -2:
                    etf_inv, stock_inv = available_amount * 0.8, available_amount * 0.2
                    strategy = "rebalance_etf_heavy"
                elif drift_info["stock_drift_percentage"] < -2:
                    etf_inv, stock_inv = available_amount * 0.5, available_amount * 0.5
                    strategy = "rebalance_stock_heavy"
                else:
                    etf_inv = available_amount * (self.target_etf_allocation / 100.0)
                    stock_inv = available_amount * (self.target_stock_allocation / 100.0)
                    strategy = "maintain_targets"
            else:
                etf_inv = available_amount * (self.target_etf_allocation / 100.0)
                stock_inv = available_amount * (self.target_stock_allocation / 100.0)
                strategy = "maintain_targets"

            return {
                "total_investment_chf": available_amount,
                "etf_investment_chf": round(etf_inv, 2),
                "stock_investment_chf": round(stock_inv, 2),
                "etf_percentage_of_monthly": (etf_inv / available_amount) * 100.0,
                "stock_percentage_of_monthly": (stock_inv / available_amount) * 100.0,
                "strategy": strategy,
                "primary_etf_recommendation": self.etf_symbols[0] if self.etf_symbols else "CHSPI",
                "stock_recommendations": self._get_stock_recommendations(),
                "drift_correction": drift_info["needs_rebalancing"],
            }
        except Exception as exc:
            logger.error("Error generating monthly investment plan: %s", exc)
            return {
                "total_investment_chf": self.monthly_investment,
                "etf_investment_chf": round(self.monthly_investment * 0.67, 2),
                "stock_investment_chf": round(self.monthly_investment * 0.33, 2),
                "error": str(exc),
            }

    def _get_stock_recommendations(self) -> List[str]:
        return ["NESN", "ROG", "NOVN"]

    def validate_trade_against_risk_limits(self, symbol: str, quantity: int, price: float) -> Dict[str, Any]:
        """Validate a potential trade against configured Swiss risk management limits."""
        try:
            sym = clean_symbol(symbol)
            trade_value = float(quantity) * float(price)
            is_etf = sym in self.etf_symbols
            is_swiss_stock = sym in self.stock_symbols

            if not (is_etf or is_swiss_stock):
                return {
                    "valid": False,
                    "reason": f"Symbol {symbol} not in Swiss securities universe",
                    "risk_level": "high",
                }
            if quantity <= 0 or price <= 0:
                return {
                    "valid": False,
                    "reason": "Quantity and price must be positive",
                    "risk_level": "high",
                }
            if is_swiss_stock and trade_value > self.monthly_investment * 2:
                return {
                    "valid": False,
                    "reason": f"Trade value CHF {trade_value:.2f} exceeds individual stock limit",
                    "risk_level": "high",
                }
            if trade_value < 100:
                return {
                    "valid": False,
                    "reason": f"Trade value CHF {trade_value:.2f} below minimum threshold (CHF 100)",
                    "risk_level": "low",
                }
            return {
                "valid": True,
                "trade_value_chf": round(trade_value, 2),
                "security_type": "ETF" if is_etf else "Stock",
                "max_single_stock_pct": self.max_single_stock_pct,
                "risk_level": "low" if is_etf else "medium",
            }
        except Exception as exc:
            logger.error("Error validating trade: %s", exc)
            return {
                "valid": False,
                "reason": f"Validation error: {exc}",
                "risk_level": "high",
            }

    def generate_swiss_market_insights(self, portfolio_data: pd.DataFrame) -> Dict[str, Any]:
        try:
            current_allocation = self.calculate_current_allocation(portfolio_data)
            drift_info = self.calculate_allocation_drift(current_allocation)
            monthly_plan = self.generate_monthly_investment_plan(current_allocation)

            return {
                "portfolio_summary": {
                    "total_value_chf": current_allocation["total_value_chf"],
                    "etf_allocation_current": f"{current_allocation['etf_percentage']:.1f}%",
                    "stock_allocation_current": f"{current_allocation['stock_percentage']:.1f}%",
                    "target_etf_allocation": f"{self.target_etf_allocation:.0f}%",
                    "target_stock_allocation": f"{self.target_stock_allocation:.0f}%",
                },
                "rebalancing_status": {
                    "needs_rebalancing": drift_info["needs_rebalancing"],
                    "drift_severity": drift_info["drift_severity"],
                    "etf_drift": f"{drift_info['etf_drift_percentage']:+.1f}%",
                    "stock_drift": f"{drift_info['stock_drift_percentage']:+.1f}%",
                },
                "monthly_investment_plan": {
                    "total_budget_chf": monthly_plan["total_investment_chf"],
                    "etf_allocation_chf": monthly_plan["etf_investment_chf"],
                    "stock_allocation_chf": monthly_plan["stock_investment_chf"],
                    "strategy": monthly_plan["strategy"],
                    "primary_etf": monthly_plan["primary_etf_recommendation"],
                    "recommended_stocks": monthly_plan["stock_recommendations"],
                },
                "swiss_market_context": {
                    "trading_hours": "09:00-17:30 Europe/Zurich",
                    "exchange": "SIX Swiss Exchange (EBS) - Primary market for Swiss securities",
                    "base_currency": "CHF",
                    "tax_residency": "Swiss resident",
                },
                "learning_focus": {
                    "current_month_stocks": monthly_plan["stock_recommendations"],
                    "diversification_sectors": [
                        "Consumer Staples (NESN)",
                        "Healthcare (ROG/ROP, NOVN, LONN)",
                        "Financials (UBSG)",
                        "Industrials (ABBN)",
                    ],
                    "etf_core_holding": "CHSPI - Swiss Performance Index",
                },
            }
        except Exception as exc:
            logger.error("Error generating Swiss market insights: %s", exc)
            return {"error": str(exc), "portfolio_summary": {"total_value_chf": 0.0}}


def get_swiss_strategy() -> SwissInvestmentStrategy:
    return SwissInvestmentStrategy()
