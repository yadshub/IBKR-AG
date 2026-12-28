"""
Portfolio Analytics Service
Uses canonical portfolio schema and unified security master.
Never fabricates mock portfolio data when IBKR is disconnected or empty.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .portfolio_schema import normalize_portfolio_data

logger = logging.getLogger(__name__)


def get_portfolio_sector_analysis(portfolio_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze portfolio sector and currency breakdown with CHF-converted values."""
    try:
        norm = normalize_portfolio_data(portfolio_data)
        if not norm["connected"] or not norm["positions"]:
            return {
                "connected": norm["connected"],
                "sector_breakdown": {},
                "currency_exposure": {},
                "diversification_score": 0.0,
                "swiss_home_bias": 0.0,
                "total_value": 0.0,
                "positions_count": 0,
                "fx_warnings": norm["fx_warnings"],
            }

        sector_totals: Dict[str, Dict[str, Any]] = {}
        currency_totals: Dict[str, float] = {}
        total_value = 0.0
        swiss_value = 0.0

        for pos in norm["positions"]:
            mv_chf = pos["market_value_chf"]
            if mv_chf <= 0:
                continue
            total_value += mv_chf

            sector = pos["sector"]
            bucket = sector_totals.setdefault(
                sector,
                {
                    "value": 0.0,
                    "percentage": 0.0,
                    "positions": [],
                    "position_count": 0,
                },
            )
            bucket["value"] += mv_chf
            bucket["positions"].append(
                {
                    "symbol": pos["symbol"],
                    "description": pos["corporate_name"],
                    "value": round(mv_chf, 2),
                    "currency": pos["currency"],
                }
            )
            bucket["position_count"] += 1

            ccy = pos["currency"]
            currency_totals[ccy] = currency_totals.get(ccy, 0.0) + mv_chf

            if pos["is_swiss"]:
                swiss_value += mv_chf

        if total_value <= 0:
            return {
                "connected": norm["connected"],
                "sector_breakdown": {},
                "currency_exposure": {},
                "diversification_score": 0.0,
                "swiss_home_bias": 0.0,
                "total_value": 0.0,
                "positions_count": len(norm["positions"]),
                "fx_warnings": norm["fx_warnings"],
            }

        for bucket in sector_totals.values():
            bucket["percentage"] = round((bucket["value"] / total_value) * 100.0, 2)
            bucket["value"] = round(bucket["value"], 2)

        currency_exposure = {
            ccy: round((val / total_value) * 100.0, 2)
            for ccy, val in currency_totals.items()
        }

        hhi = sum((b["percentage"] / 100.0) ** 2 for b in sector_totals.values())
        diversification_score = round(max(0.0, min(100.0, (1.0 - hhi) * 100.0)), 1)
        swiss_home_bias = round((swiss_value / total_value) * 100.0, 2)

        return {
            "connected": True,
            "sector_breakdown": sector_totals,
            "currency_exposure": currency_exposure,
            "diversification_score": diversification_score,
            "swiss_home_bias": swiss_home_bias,
            "total_value": round(total_value, 2),
            "positions_count": len(norm["positions"]),
            "fx_warnings": norm["fx_warnings"],
        }

    except Exception as exc:
        logger.error("Error in sector analysis: %s", exc)
        return {
            "connected": False,
            "sector_breakdown": {},
            "currency_exposure": {},
            "diversification_score": 0.0,
            "swiss_home_bias": 0.0,
            "total_value": 0.0,
            "positions_count": 0,
            "error": str(exc),
        }


def get_performance_attribution(portfolio_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate per-position return and PnL contribution (all CHF-converted)."""
    try:
        norm = normalize_portfolio_data(portfolio_data)
        if not norm["connected"] or not norm["positions"]:
            return {
                "connected": norm["connected"],
                "attribution_data": [],
                "total_return": 0.0,
                "total_return_pct": 0.0,
                "total_portfolio_value": 0.0,
                "best_performer": None,
                "worst_performer": None,
                "top_winners": [],
                "top_losers": [],
            }

        positive_positions = [p for p in norm["positions"] if p["market_value_chf"] > 0]
        total_value = sum(p["market_value_chf"] for p in positive_positions)
        total_cost = sum(p["cost_basis_chf"] for p in positive_positions)
        total_pnl = sum(p["unrealized_pnl_chf"] for p in positive_positions)

        attribution_data: List[Dict[str, Any]] = []
        for pos in positive_positions:
            mv = pos["market_value_chf"]
            pnl = pos["unrealized_pnl_chf"]
            cost = pos["cost_basis_chf"]
            weight = (mv / total_value) * 100.0 if total_value > 0 else 0.0
            pos_return = (pnl / cost) * 100.0 if cost > 0 else 0.0

            attribution_data.append(
                {
                    "symbol": pos["symbol"],
                    "description": pos["corporate_name"],
                    "weight": round(weight, 2),
                    "position_value": round(mv, 2),
                    "cost_basis": round(cost, 2),
                    "position_return": round(pos_return, 2),
                    "contribution": round(pnl, 2),
                    "currency": pos["currency"],
                }
            )

        attribution_data.sort(key=lambda x: x["contribution"], reverse=True)
        total_return_pct = (total_pnl / total_cost) * 100.0 if total_cost > 0 else 0.0

        winners = [p for p in attribution_data if p["contribution"] > 0][:3]
        losers = sorted(
            [p for p in attribution_data if p["contribution"] < 0],
            key=lambda x: x["contribution"],
        )[:3]

        return {
            "connected": True,
            "attribution_data": attribution_data,
            "total_return": round(total_pnl, 2),
            "total_return_pct": round(total_return_pct, 2),
            "total_portfolio_value": round(total_value, 2),
            "best_performer": attribution_data[0] if attribution_data else None,
            "worst_performer": attribution_data[-1] if attribution_data else None,
            "top_winners": winners,
            "top_losers": losers,
        }

    except Exception as exc:
        logger.error("Error in performance attribution: %s", exc)
        return {
            "connected": False,
            "attribution_data": [],
            "total_return": 0.0,
            "total_return_pct": 0.0,
            "total_portfolio_value": 0.0,
            "best_performer": None,
            "worst_performer": None,
            "top_winners": [],
            "top_losers": [],
            "error": str(exc),
        }


def get_swiss_tax_optimization(portfolio_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Swiss tax efficiency analysis for a private Swiss resident investor.

    Key Swiss tax rules applied accurately:
    - Private capital gains are tax-free (and capital losses are NOT deductible;
      US-style capital-loss harvesting is invalid for Swiss private investors).
    - Domestic Swiss dividends incur 35% Verrechnungssteuer (fully reclaimable
      on the Swiss tax declaration).
    - Foreign dividends typically incur 15% treaty withholding tax (creditable via DA-1).
    """
    try:
        norm = normalize_portfolio_data(portfolio_data)
        if not norm["connected"] or not norm["positions"]:
            return {
                "connected": norm["connected"],
                "domestic_value": 0.0,
                "foreign_value": 0.0,
                "domestic_percentage": 0.0,
                "foreign_percentage": 0.0,
                "estimated_swiss_verrechnungssteuer_reclaimable": 0.0,
                "estimated_foreign_da1_withholding": 0.0,
                "withholding_tax_impact": 0.0,
                "tax_loss_harvesting_opportunities": [],
                "capital_gains_note": (
                    "Private capital gains are tax-free in Switzerland and capital "
                    "losses are not tax-deductible."
                ),
                "recommendations": [],
            }

        domestic_value = 0.0
        foreign_value = 0.0
        for pos in norm["positions"]:
            mv = pos["market_value_chf"]
            if mv <= 0:
                continue
            if pos["is_swiss"]:
                domestic_value += mv
            else:
                foreign_value += mv

        total_value = domestic_value + foreign_value
        domestic_pct = (domestic_value / total_value) * 100.0 if total_value > 0 else 0.0
        foreign_pct = (foreign_value / total_value) * 100.0 if total_value > 0 else 0.0

        # Illustrative 2.5% dividend yield estimate until actual Flex Query dividend history is imported
        assumed_yield = 0.025
        est_swiss_vst = round(domestic_value * assumed_yield * 0.35, 2)
        est_foreign_da1 = round(foreign_value * assumed_yield * 0.15, 2)

        recommendations: List[str] = [
            "Private capital gains are tax-free in Switzerland; capital losses are not deductible (no US-style tax-loss harvesting)."
        ]
        if est_swiss_vst > 0:
            recommendations.append(
                f"Claim back estimated CHF {est_swiss_vst:,.2f} in Swiss Verrechnungssteuer (35% on domestic dividends) on your tax return."
            )
        if est_foreign_da1 > 0:
            recommendations.append(
                f"File Form DA-1 to credit estimated CHF {est_foreign_da1:,.2f} in foreign treaty withholding tax (15% assumed)."
            )
        if foreign_pct > 50.0:
            recommendations.append(
                "Review foreign withholding tax treaties and consider Swiss-domiciled ETFs (e.g., CHSPI) to simplify tax reclamation."
            )

        return {
            "connected": True,
            "domestic_value": round(domestic_value, 2),
            "foreign_value": round(foreign_value, 2),
            "domestic_percentage": round(domestic_pct, 2),
            "foreign_percentage": round(foreign_pct, 2),
            "estimated_swiss_verrechnungssteuer_reclaimable": est_swiss_vst,
            "estimated_foreign_da1_withholding": est_foreign_da1,
            "withholding_tax_impact": est_foreign_da1,
            # Intentionally empty for Swiss private investors (capital losses are not deductible)
            "tax_loss_harvesting_opportunities": [],
            "capital_gains_note": (
                "Private capital gains are tax-free in Switzerland and capital "
                "losses are not tax-deductible."
            ),
            "recommendations": recommendations,
        }

    except Exception as exc:
        logger.error("Error in Swiss tax optimization: %s", exc)
        return {
            "connected": False,
            "domestic_value": 0.0,
            "foreign_value": 0.0,
            "domestic_percentage": 0.0,
            "foreign_percentage": 0.0,
            "estimated_swiss_verrechnungssteuer_reclaimable": 0.0,
            "estimated_foreign_da1_withholding": 0.0,
            "withholding_tax_impact": 0.0,
            "tax_loss_harvesting_opportunities": [],
            "recommendations": [],
            "error": str(exc),
        }
