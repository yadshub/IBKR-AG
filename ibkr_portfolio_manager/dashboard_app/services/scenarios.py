"""
Scenario Modeling, Stress Testing, and Rebalancing Simulation Service
Works directly with canonicalized IBKR portfolio payloads and accurate CHF FX math.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .portfolio_schema import clean_symbol, is_swiss_security, normalize_portfolio_data, to_chf

logger = logging.getLogger(__name__)


def _build_holdings_map(norm: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    holdings: Dict[str, Dict[str, Any]] = {}
    for pos in norm["positions"]:
        sym = pos["symbol"]
        holdings[sym] = {
            "symbol": sym,
            "name": pos["corporate_name"],
            "value_chf": pos["market_value_chf"],
            "percentage": pos["weight_pct"],
            "currency": pos["currency"],
            "is_swiss": pos["is_swiss"],
            "quantity": pos["quantity"],
            "market_price": pos["market_price"],
        }
    return holdings


def calculate_scenario_impact(
    portfolio_data: Optional[Dict[str, Any]],
    proposed_changes: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Calculate the impact of proposed buy/sell changes on the portfolio."""
    try:
        norm = normalize_portfolio_data(portfolio_data)
        if not norm["connected"]:
            return {"error": "IBKR not connected", "connected": False}

        holdings = _build_holdings_map(norm)
        cash_chf = norm["total_cash_chf"]
        initial_invested = sum(h["value_chf"] for h in holdings.values())
        initial_total = initial_invested + cash_chf

        new_holdings: Dict[str, Dict[str, Any]] = {k: v.copy() for k, v in holdings.items()}
        new_cash = cash_chf
        total_costs = 0.0
        foreign_tax_est = 0.0
        swiss_vst_est = 0.0

        for change in proposed_changes or []:
            action = str(change.get("action") or "").lower()
            raw_sym = str(change.get("symbol") or "")
            symbol = clean_symbol(raw_sym)
            if not symbol:
                continue

            amount = float(change.get("amount_chf") or 0.0)
            sell_pct = change.get("sell_pct")
            shares = change.get("shares")

            if action == "buy":
                if amount <= 0:
                    continue
                if symbol in new_holdings:
                    new_holdings[symbol]["value_chf"] += amount
                else:
                    new_holdings[symbol] = {
                        "symbol": symbol,
                        "name": change.get("name", symbol),
                        "value_chf": amount,
                        "currency": str(change.get("currency") or "CHF").upper(),
                        "is_swiss": is_swiss_security(symbol, change.get("currency")),
                    }
                fee = max(1.50, amount * 0.001)
                total_costs += fee
                new_cash -= amount + fee

            elif action == "sell" and symbol in new_holdings:
                cur_val = new_holdings[symbol]["value_chf"]
                if amount > 0:
                    trade_value = min(amount, cur_val)
                elif sell_pct is not None:
                    pct = max(0.0, min(100.0, float(sell_pct)))
                    trade_value = cur_val * (pct / 100.0)
                elif shares is not None:
                    qty = new_holdings[symbol].get("quantity", 0.0)
                    px = new_holdings[symbol].get("market_price", 0.0)
                    if qty > 0 and px > 0:
                        trade_value = min(float(shares) * px, cur_val)
                    else:
                        trade_value = cur_val * (max(0.0, min(100.0, float(shares))) / 100.0)
                else:
                    trade_value = 0.0

                if trade_value <= 0:
                    continue
                new_holdings[symbol]["value_chf"] = max(0.0, cur_val - trade_value)
                fee = max(1.50, trade_value * 0.001)
                total_costs += fee
                new_cash += trade_value - fee
                if new_holdings[symbol]["value_chf"] <= 1e-6:
                    del new_holdings[symbol]

        new_invested = sum(h["value_chf"] for h in new_holdings.values())
        new_total = new_invested + new_cash

        for sym, h in new_holdings.items():
            h["percentage"] = round((h["value_chf"] / new_invested) * 100.0, 2) if new_invested > 0 else 0.0
            h["value_chf"] = round(h["value_chf"], 2)
            # Estimated annual dividend withholding (2.5% assumed yield)
            if h.get("is_swiss") or is_swiss_security(sym, h.get("currency")):
                swiss_vst_est += h["value_chf"] * 0.025 * 0.35  # Reclaimable Verrechnungssteuer
            else:
                foreign_tax_est += h["value_chf"] * 0.025 * 0.15  # Treaty DA-1 withholding

        total_value_change = new_total - initial_total
        return {
            "connected": True,
            "current_portfolio": {
                "total_value": round(initial_total, 2),
                "invested_value": round(initial_invested, 2),
                "cash_chf": round(cash_chf, 2),
                "holdings_count": len(holdings),
            },
            "projected_portfolio": {
                "total_value": round(new_total, 2),
                "invested_value": round(new_invested, 2),
                "cash_chf": round(new_cash, 2),
                "holdings_count": len(new_holdings),
                "holdings": new_holdings,
            },
            "impact_summary": {
                "value_change_chf": round(total_value_change, 2),
                "value_change_pct": round((total_value_change / initial_total) * 100.0, 2) if initial_total > 0 else 0.0,
                "estimated_transaction_costs": round(total_costs, 2),
                "estimated_foreign_withholding_tax": round(foreign_tax_est, 2),
                "estimated_swiss_verrechnungssteuer_reclaimable": round(swiss_vst_est, 2),
            },
            "risk_metrics": _assess_scenario_risk(new_holdings, new_invested),
        }

    except Exception as exc:
        logger.error("Error in calculate_scenario_impact: %s", exc)
        return {"error": str(exc)}


def _assess_scenario_risk(holdings: Dict[str, Dict[str, Any]], total_value: float) -> Dict[str, Any]:
    if total_value <= 0 or not holdings:
        return {
            "concentration_risk": "Low",
            "largest_position_pct": 0.0,
            "swiss_exposure_pct": 0.0,
            "diversification_score": 0.0,
        }
    largest_pct = max(h["percentage"] for h in holdings.values())
    swiss_pct = sum(h["percentage"] for h in holdings.values() if h.get("is_swiss"))
    hhi = sum((h["percentage"] / 100.0) ** 2 for h in holdings.values())
    div_score = round(max(0.0, min(100.0, (1.0 - hhi) * 100.0)), 1)
    conc_risk = "High" if largest_pct > 40 else ("Medium" if largest_pct > 25 else "Low")
    return {
        "concentration_risk": conc_risk,
        "largest_position_pct": round(largest_pct, 2),
        "swiss_exposure_pct": round(swiss_pct, 2),
        "diversification_score": div_score,
    }


def stress_test_portfolio(
    portfolio_data: Optional[Dict[str, Any]],
    scenarios: Optional[List[str]] = None,
    manual_assets: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Run market, FX, and liquidity stress tests with correct CHF-base signs.

    Supports both IBKR-only portfolios and whole-wallet stress tests when
    ``manual_assets`` (or ``portfolio_data['manual_assets']``) are supplied.
    """
    try:
        norm = normalize_portfolio_data(portfolio_data)
        assets_list = manual_assets if manual_assets is not None else norm.get("manual_assets", [])
        has_any_assets = bool(norm["positions"] or norm["total_cash_chf"] > 0 or assets_list)
        if not norm["connected"] and not has_any_assets:
            return {"error": "IBKR not connected", "connected": False, "scenarios": {}}

        if scenarios is None:
            scenarios = ["market_crash_10", "market_crash_20", "chf_appreciation_10", "inr_depreciation_15", "house_cash_shock_20k"]

        scenario_defs: Dict[str, Dict[str, Any]] = {
            "market_crash_10": {
                "name": "Market Correction (-10%)",
                "description": "Broad equity decline of 10% with slight CHF safe-haven strengthening",
                "equity_impact": -0.10,
                "fx_impact_foreign": -0.02,
                "inr_impact": -0.03,
                "cash_draw_chf": 0.0,
            },
            "market_crash_20": {
                "name": "Bear Market (-20%)",
                "description": "Major equity downturn of 20% with CHF appreciation",
                "equity_impact": -0.20,
                "fx_impact_foreign": -0.05,
                "inr_impact": -0.06,
                "cash_draw_chf": 0.0,
            },
            "market_crash_30": {
                "name": "Severe Crisis (-30%)",
                "description": "Severe equity crash of 30% with strong CHF flight-to-safety",
                "equity_impact": -0.30,
                "fx_impact_foreign": -0.10,
                "inr_impact": -0.10,
                "cash_draw_chf": 0.0,
            },
            "chf_appreciation_10": {
                "name": "CHF Appreciation (+10%)",
                "description": "Swiss franc strengthens 10% vs foreign currencies (hurts FX holdings in CHF)",
                "equity_impact": 0.0,
                "fx_impact_foreign": -0.10,
                "inr_impact": -0.10,
                "cash_draw_chf": 0.0,
            },
            "chf_depreciation_10": {
                "name": "CHF Depreciation (-10%)",
                "description": "Swiss franc weakens 10% vs foreign currencies (boosts FX holdings in CHF)",
                "equity_impact": 0.0,
                "fx_impact_foreign": 0.10,
                "inr_impact": 0.10,
                "cash_draw_chf": 0.0,
            },
            "inr_depreciation_15": {
                "name": "INR Depreciation (-15%)",
                "description": "Indian rupee weakens 15% vs CHF (tests NRE / ULIP / India exposure)",
                "equity_impact": 0.0,
                "fx_impact_foreign": 0.0,
                "inr_impact": -0.15,
                "cash_draw_chf": 0.0,
            },
            "house_cash_shock_20k": {
                "name": "House Build Draw (-CHF 20k)",
                "description": "Staged CHF 20,000 liquidity payment alongside flat markets",
                "equity_impact": 0.0,
                "fx_impact_foreign": 0.0,
                "inr_impact": 0.0,
                "cash_draw_chf": 20000.0,
            },
            "inflation_spike": {
                "name": "Inflation Spike",
                "description": "Higher inflation and rates weighing on equities",
                "equity_impact": -0.15,
                "fx_impact_foreign": 0.02,
                "inr_impact": -0.05,
                "cash_draw_chf": 0.0,
            },
            "bull_market_20": {
                "name": "Bull Market (+20%)",
                "description": "Strong global equity rally of 20%",
                "equity_impact": 0.20,
                "fx_impact_foreign": 0.0,
                "inr_impact": 0.0,
                "cash_draw_chf": 0.0,
            },
        }

        holdings = _build_holdings_map(norm)
        # Include manual assets as stress-testable items when present
        manual_items: List[Dict[str, Any]] = []
        for asset in assets_list or []:
            if not isinstance(asset, dict):
                continue
            ccy = str(asset.get("currency") or "CHF").upper()
            val_chf = to_chf(asset.get("balance", 0.0), ccy)
            if val_chf <= 0:
                continue
            cat = str(asset.get("category") or "").lower()
            purpose = str(asset.get("purpose") or "").lower()
            is_equity_like = ("3a" in cat or purpose == "pillar_3a" or "investment" in cat)
            manual_items.append({
                "symbol": str(asset.get("name") or "Manual Asset"),
                "value_chf": val_chf,
                "currency": ccy,
                "is_equity_like": is_equity_like,
            })

        current_invested = sum(h["value_chf"] for h in holdings.values())
        current_manual = sum(m["value_chf"] for m in manual_items)
        cash_chf = norm["total_cash_chf"]
        current_total = current_invested + cash_chf + current_manual

        results: Dict[str, Any] = {}
        for scenario_key in scenarios:
            cfg = scenario_defs.get(scenario_key)
            if not cfg:
                continue

            eq_imp = cfg["equity_impact"]
            fx_imp = cfg["fx_impact_foreign"]
            inr_imp = cfg.get("inr_impact", fx_imp)
            cash_draw = cfg.get("cash_draw_chf", 0.0)
            stressed_invested = 0.0
            position_impacts: List[Dict[str, Any]] = []

            for sym, h in holdings.items():
                val = h["value_chf"]
                if h["is_swiss"] or h["currency"] == "CHF":
                    total_imp = eq_imp
                elif h["currency"] == "INR":
                    total_imp = (1.0 + eq_imp) * (1.0 + inr_imp) - 1.0
                else:
                    total_imp = (1.0 + eq_imp) * (1.0 + fx_imp) - 1.0

                new_val = max(0.0, val * (1.0 + total_imp))
                stressed_invested += new_val
                position_impacts.append(
                    {
                        "symbol": sym,
                        "current_value": round(val, 2),
                        "stressed_value": round(new_val, 2),
                        "change_chf": round(new_val - val, 2),
                        "change_pct": round(total_imp * 100.0, 2),
                    }
                )

            stressed_manual = 0.0
            for m in manual_items:
                val = m["value_chf"]
                m_eq = eq_imp * 0.8 if m["is_equity_like"] else 0.0
                m_fx = inr_imp if m["currency"] == "INR" else (0.0 if m["currency"] == "CHF" else fx_imp)
                total_imp = (1.0 + m_eq) * (1.0 + m_fx) - 1.0
                new_val = max(0.0, val * (1.0 + total_imp))
                stressed_manual += new_val
                if abs(new_val - val) > 0.01:
                    position_impacts.append(
                        {
                            "symbol": m["symbol"],
                            "current_value": round(val, 2),
                            "stressed_value": round(new_val, 2),
                            "change_chf": round(new_val - val, 2),
                            "change_pct": round(total_imp * 100.0, 2),
                        }
                    )

            stressed_total = max(0.0, stressed_invested + stressed_manual + cash_chf - cash_draw)
            drawdown_chf = stressed_total - current_total
            drawdown_pct = (drawdown_chf / current_total) * 100.0 if current_total > 0 else 0.0

            if drawdown_pct >= 0:
                resilience = 100.0
            else:
                resilience = max(0.0, round(100.0 + drawdown_pct * 2.0, 1))

            rating = "Strong" if resilience >= 75 else ("Moderate" if resilience >= 50 else "Vulnerable")

            results[scenario_key] = {
                "name": cfg["name"],
                "description": cfg["description"],
                "current_value": round(current_total, 2),
                "stressed_value": round(stressed_total, 2),
                "drawdown_chf": round(drawdown_chf, 2),
                "drawdown_pct": round(drawdown_pct, 2),
                "resilience_score": resilience,
                "resilience_rating": rating,
                "position_impacts": position_impacts,
            }

        return {
            "connected": True,
            "current_portfolio_value": round(current_total, 2),
            "cash_buffer_chf": round(cash_chf, 2),
            "includes_manual_assets": bool(manual_items),
            "scenarios": results,
        }

    except Exception as exc:
        logger.error("Error in stress_test_portfolio: %s", exc)
        return {"error": str(exc), "scenarios": {}}


def simulate_rebalancing(
    portfolio_data: Optional[Dict[str, Any]],
    target_allocation: Dict[str, float],
) -> Dict[str, Any]:
    """Generate buy/sell orders to move current holdings toward ``target_allocation``.

    Validates targets are non-negative and sum to ~100%.
    Existing holdings omitted from ``target_allocation`` are treated as 0% target (sold).
    """
    try:
        norm = normalize_portfolio_data(portfolio_data)
        if not norm["connected"]:
            return {"error": "IBKR not connected", "connected": False, "orders": []}

        if not isinstance(target_allocation, dict) or not target_allocation:
            return {"error": "Target allocation must be a non-empty dict of symbol -> %", "orders": []}

        cleaned_targets: Dict[str, float] = {}
        for sym, pct in target_allocation.items():
            val = float(pct)
            if val < 0:
                return {"error": f"Target allocation for {sym} cannot be negative ({val}%).", "orders": []}
            cleaned_targets[clean_symbol(sym)] = val

        total_target_pct = sum(cleaned_targets.values())
        if abs(total_target_pct - 100.0) > 1.0:
            return {
                "error": f"Target allocation must sum to 100% (got {total_target_pct:.2f}%).",
                "orders": [],
            }

        holdings = _build_holdings_map(norm)
        total_invested = sum(h["value_chf"] for h in holdings.values())
        all_symbols = sorted(set(holdings.keys()) | set(cleaned_targets.keys()))

        orders: List[Dict[str, Any]] = []
        total_buy_chf = 0.0
        total_sell_chf = 0.0
        total_fees = 0.0

        for sym in all_symbols:
            cur_val = holdings[sym]["value_chf"] if sym in holdings else 0.0
            cur_pct = (cur_val / total_invested) * 100.0 if total_invested > 0 else 0.0
            tgt_pct = cleaned_targets.get(sym, 0.0)
            tgt_val = total_invested * (tgt_pct / 100.0)
            diff = tgt_val - cur_val

            if abs(diff) < 10.0:  # Ignore tiny rounding noise < CHF 10
                continue

            action = "BUY" if diff > 0 else "SELL"
            trade_amount = abs(diff)
            fee = max(1.50, trade_amount * 0.001)
            total_fees += fee
            if action == "BUY":
                total_buy_chf += trade_amount
            else:
                total_sell_chf += trade_amount

            orders.append(
                {
                    "symbol": sym,
                    "action": action,
                    "current_value_chf": round(cur_val, 2),
                    "current_pct": round(cur_pct, 2),
                    "target_value_chf": round(tgt_val, 2),
                    "target_pct": round(tgt_pct, 2),
                    "trade_amount_chf": round(trade_amount, 2),
                    "estimated_fee_chf": round(fee, 2),
                }
            )

        orders.sort(key=lambda o: (0 if o["action"] == "SELL" else 1, -o["trade_amount_chf"]))

        return {
            "connected": True,
            "total_portfolio_value_chf": round(total_invested, 2),
            "target_sum_pct": round(total_target_pct, 2),
            "orders": orders,
            "summary": {
                "total_buy_chf": round(total_buy_chf, 2),
                "total_sell_chf": round(total_sell_chf, 2),
                "net_cash_required_chf": round(total_buy_chf - total_sell_chf + total_fees, 2),
                "estimated_total_fees_chf": round(total_fees, 2),
                "orders_count": len(orders),
            },
        }

    except Exception as exc:
        logger.error("Error in simulate_rebalancing: %s", exc)
        return {"error": str(exc), "orders": []}
