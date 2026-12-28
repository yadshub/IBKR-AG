"""
Intelligent Portfolio Alerts Service
Accurate Swiss tax/regulatory rules, no blind spots, no fake alerts when disconnected.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from .analytics import (
    get_performance_attribution,
    get_portfolio_sector_analysis,
    get_swiss_tax_optimization,
)
from .portfolio_schema import get_pillar_3a_limit, normalize_portfolio_data
from .wealth_profile import get_wealth_profile_manager
from .whole_wallet import get_whole_wallet_snapshot

logger = logging.getLogger(__name__)


def generate_rebalancing_alerts(
    sector_analysis: Dict[str, Any],
    portfolio_data: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Generate rebalancing alerts including 0% target sectors."""
    alerts: List[Dict[str, Any]] = []
    if not sector_analysis.get("connected", False):
        return alerts

    try:
        target_allocation = {
            "Swiss Broad Market ETF": {"target": 50, "range": (40, 65)},
            "Healthcare": {"target": 20, "range": (10, 30)},
            "Consumer Staples": {"target": 15, "range": (5, 25)},
            "Financials": {"target": 10, "range": (5, 20)},
            "Industrials": {"target": 5, "range": (0, 15)},
        }

        sector_breakdown = sector_analysis.get("sector_breakdown", {})
        total_value = float(sector_analysis.get("total_value") or 0.0)
        if total_value <= 0:
            return alerts

        # Iterate over ALL target sectors (so 0%-allocated targets are caught)
        for sector, target_info in target_allocation.items():
            current_percentage = float(sector_breakdown.get(sector, {}).get("percentage", 0.0))
            low, high = target_info["range"]
            target_pct = target_info["target"]

            if current_percentage < low:
                shortage = target_pct - current_percentage
                alerts.append(
                    {
                        "type": "rebalancing",
                        "priority": "medium" if shortage > 10 else "low",
                        "title": f"{sector} Under-allocated",
                        "message": f"{sector} is {current_percentage:.1f}% of portfolio, below target range {low}-{high}%",
                        "action": f"Consider increasing allocation by ~{shortage:.1f}%",
                        "estimated_amount": f"CHF {(shortage / 100.0) * total_value:,.0f}",
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            elif current_percentage > high:
                excess = current_percentage - target_pct
                alerts.append(
                    {
                        "type": "rebalancing",
                        "priority": "medium" if excess > 10 else "low",
                        "title": f"{sector} Over-allocated",
                        "message": f"{sector} is {current_percentage:.1f}% of portfolio, above target range {low}-{high}%",
                        "action": f"Consider reducing allocation by ~{excess:.1f}%",
                        "estimated_amount": f"CHF {(excess / 100.0) * total_value:,.0f}",
                        "timestamp": datetime.now().isoformat(),
                    }
                )

        chf_exposure = float(sector_analysis.get("currency_exposure", {}).get("CHF", 0.0))
        if chf_exposure < 60:
            alerts.append(
                {
                    "type": "rebalancing",
                    "priority": "medium",
                    "title": "Low Swiss Currency Exposure",
                    "message": f"Only {chf_exposure:.1f}% of portfolio in CHF. Consider increasing Swiss holdings for currency protection.",
                    "action": "Increase Swiss ETFs or domestic stocks",
                    "estimated_amount": f"Target: {60 - chf_exposure:.1f}% more CHF exposure",
                    "timestamp": datetime.now().isoformat(),
                }
            )
        elif chf_exposure > 85:
            alerts.append(
                {
                    "type": "rebalancing",
                    "priority": "low",
                    "title": "High Home Bias",
                    "message": f"{chf_exposure:.1f}% of portfolio in CHF. Consider international diversification.",
                    "action": "Add global ETFs if desired for currency/region diversification",
                    "estimated_amount": f"Target: Reduce CHF exposure by {chf_exposure - 75:.1f}%",
                    "timestamp": datetime.now().isoformat(),
                }
            )
    except Exception as exc:
        logger.error("Error generating rebalancing alerts: %s", exc)

    return alerts


def generate_goal_milestone_alerts(
    goals_data: Dict[str, Any],
    portfolio_data: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Generate goal milestone alerts without blind-spot gaps."""
    alerts: List[Dict[str, Any]] = []
    try:
        goals = goals_data.get("goals", {})
        goals_list = goals.values() if isinstance(goals, dict) else (goals if isinstance(goals, list) else [])

        norm = normalize_portfolio_data(portfolio_data)
        current_value = norm["total_value_chf"]

        for goal in goals_list:
            if not isinstance(goal, dict):
                continue
            goal_name = goal.get("title", "Goal")
            target = float(goal.get("target") or 0.0)
            current_progress = float(goal.get("current") or 0.0)
            if target <= 0:
                continue
            pct = (current_progress / target) * 100.0
            remaining = max(0.0, target - current_progress)

            if pct >= 100:
                alerts.append(
                    {
                        "type": "goal_milestone",
                        "priority": "low",
                        "title": f"{goal_name} Achieved!",
                        "message": f"You reached {pct:.1f}% of your {goal_name} goal (CHF {target:,.0f}).",
                        "action": "Consider reviewing or raising your target",
                        "estimated_amount": "CHF 0 remaining",
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            elif pct >= 90:
                alerts.append(
                    {
                        "type": "goal_milestone",
                        "priority": "high",
                        "title": f"{goal_name} Nearly Complete!",
                        "message": f"You're at {pct:.1f}% of your {goal_name} goal (CHF {target:,.0f}).",
                        "action": f"Only CHF {remaining:,.0f} remaining to reach this goal",
                        "estimated_amount": f"CHF {remaining:,.0f}",
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            elif pct >= 75:
                alerts.append(
                    {
                        "type": "goal_milestone",
                        "priority": "medium",
                        "title": f"{goal_name} 3/4 Complete",
                        "message": f"{goal_name} is {pct:.1f}% funded toward CHF {target:,.0f}.",
                        "action": "Stay consistent with monthly contributions",
                        "estimated_amount": f"CHF {remaining:,.0f} remaining",
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            elif pct >= 50:
                alerts.append(
                    {
                        "type": "goal_milestone",
                        "priority": "low",
                        "title": f"{goal_name} Halfway There!",
                        "message": f"{goal_name} has reached {pct:.1f}% of CHF {target:,.0f}.",
                        "action": "Maintain or increase contributions if possible",
                        "estimated_amount": f"CHF {remaining:,.0f} remaining",
                        "timestamp": datetime.now().isoformat(),
                    }
                )

        monthly_target = float(goals_data.get("monthly_breakdown", {}).get("total_investment") or 888.0)
        if norm["connected"] and current_value < monthly_target * 6:
            alerts.append(
                {
                    "type": "goal_milestone",
                    "priority": "medium",
                    "title": "Contribution Momentum Building",
                    "message": f"Current IBKR portfolio value: CHF {current_value:,.0f}. Keep up the monthly CHF {monthly_target:,.0f} plan!",
                    "action": "Maintain consistent monthly investments across all platforms",
                    "estimated_amount": f"Target: CHF {monthly_target * 12:,.0f} annual contributions",
                    "timestamp": datetime.now().isoformat(),
                }
            )
    except Exception as exc:
        logger.error("Error generating goal milestone alerts: %s", exc)

    return alerts


def generate_tax_alerts(tax_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate Swiss-accurate tax alerts (no US capital-loss harvesting)."""
    alerts: List[Dict[str, Any]] = []
    if not tax_analysis.get("connected", False):
        return alerts

    try:
        foreign_da1 = float(tax_analysis.get("estimated_foreign_da1_withholding") or 0.0)
        if foreign_da1 > 50:
            alerts.append(
                {
                    "type": "tax_optimization",
                    "priority": "medium",
                    "title": "Foreign Withholding Tax (DA-1)",
                    "message": f"Estimated annual foreign withholding tax: CHF {foreign_da1:,.2f}.",
                    "action": "File Form DA-1 with your Swiss tax return to reclaim/credit treaty withholding",
                    "estimated_amount": f"CHF {foreign_da1:,.2f} estimated",
                    "timestamp": datetime.now().isoformat(),
                }
            )

        swiss_vst = float(tax_analysis.get("estimated_swiss_verrechnungssteuer_reclaimable") or 0.0)
        if swiss_vst > 50:
            alerts.append(
                {
                    "type": "tax_optimization",
                    "priority": "low",
                    "title": "Swiss Verrechnungssteuer Reclaim",
                    "message": f"Estimated reclaimable 35% Swiss dividend withholding: CHF {swiss_vst:,.2f}.",
                    "action": "Declare domestic dividends in Wertschriftenverzeichnis to reclaim 35%",
                    "estimated_amount": f"CHF {swiss_vst:,.2f} reclaimable",
                    "timestamp": datetime.now().isoformat(),
                }
            )

        current_month = datetime.now().month
        if current_month >= 10:
            year = datetime.now().year
            limit = get_pillar_3a_limit(year)
            alerts.append(
                {
                    "type": "tax_optimization",
                    "priority": "medium",
                    "title": "Year-End Swiss Tax Planning",
                    "message": f"Q4 is ideal to verify Pillar 3a contributions (max CHF {limit:,} for {year}) and dividend records.",
                    "action": "Prepare dividend statements and verify 3a deposits before Dec 31",
                    "estimated_amount": f"Up to CHF {limit:,} deductible",
                    "timestamp": datetime.now().isoformat(),
                }
            )
    except Exception as exc:
        logger.error("Error generating tax alerts: %s", exc)

    return alerts


def generate_market_movement_alerts(performance_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate alerts for significant unrealized position returns."""
    alerts: List[Dict[str, Any]] = []
    if not performance_data.get("connected", False):
        return alerts

    try:
        for position in performance_data.get("attribution_data", []):
            position_return = float(position.get("position_return") or 0.0)
            symbol = position.get("symbol", "")
            contribution = float(position.get("contribution") or 0.0)

            if position_return > 15:
                alerts.append(
                    {
                        "type": "market_movement",
                        "priority": "low",
                        "title": f"{symbol} Strong Performance",
                        "message": f"{symbol} has {position_return:.1f}% unrealized gain (CHF {contribution:,.0f}).",
                        "action": "Monitor position weight for rebalancing",
                        "estimated_amount": f"CHF {contribution:,.0f} unrealized gain",
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            elif position_return < -15:
                alerts.append(
                    {
                        "type": "market_movement",
                        "priority": "medium",
                        "title": f"{symbol} Significant Decline",
                        "message": f"{symbol} has {position_return:.1f}% unrealized loss (CHF {contribution:,.0f}).",
                        "action": "Review investment thesis and allocation weight",
                        "estimated_amount": f"CHF {abs(contribution):,.0f} unrealized loss",
                        "timestamp": datetime.now().isoformat(),
                    }
                )

        total_return = float(performance_data.get("total_return") or 0.0)
        total_pct = float(performance_data.get("total_return_pct") or 0.0)
        if total_pct <= -10.0:
            alerts.append(
                {
                    "type": "market_movement",
                    "priority": "medium",
                    "title": "Portfolio Unrealized Drawdown",
                    "message": f"Cumulative unrealized P&L is CHF {total_return:,.0f} ({total_pct:.1f}%).",
                    "action": "Stay disciplined and review rebalancing targets",
                    "estimated_amount": f"CHF {abs(total_return):,.0f} unrealized loss",
                    "timestamp": datetime.now().isoformat(),
                }
            )
    except Exception as exc:
        logger.error("Error generating market movement alerts: %s", exc)

    return alerts


def generate_swiss_regulatory_alerts() -> List[Dict[str, Any]]:
    """Generate Swiss regulatory reminders aware of actual Pillar 3a YTD room."""
    alerts: List[Dict[str, Any]] = []
    try:
        now = datetime.now()
        year = now.year
        p3a = get_wealth_profile_manager().get_pillar_3a_status(year)
        pillar_3a_limit = p3a["annual_limit_chf"]
        remaining = p3a["remaining_room_chf"]

        if now.month >= 10:
            if remaining > 0.01:
                alerts.append(
                    {
                        "type": "swiss_regulatory",
                        "priority": "high" if now.month == 12 else "medium",
                        "title": f"Pillar 3a Shortfall: CHF {remaining:,.0f} Left",
                        "message": (
                            f"You contributed CHF {p3a['total_contributed_chf']:,.0f} of CHF {pillar_3a_limit:,} "
                            f"for {year}. Topping up saves ~CHF {p3a['remaining_tax_savings_chf']:,.0f} in ZH tax."
                        ),
                        "action": "Transfer remaining room to VIAC before Dec 31",
                        "estimated_amount": f"CHF {remaining:,.0f} room remaining",
                        "timestamp": now.isoformat(),
                    }
                )
            else:
                alerts.append(
                    {
                        "type": "swiss_regulatory",
                        "priority": "low",
                        "title": f"{year} Pillar 3a Maxed Out",
                        "message": (
                            f"Full CHF {pillar_3a_limit:,} contributed for {year} "
                            f"(est. ZH tax savings: CHF {p3a['estimated_tax_savings_chf']:,.0f})."
                        ),
                        "action": "No further 3a deposit needed this year",
                        "estimated_amount": f"CHF {pillar_3a_limit:,} / {pillar_3a_limit:,}",
                        "timestamp": now.isoformat(),
                    }
                )

        if now.month % 3 == 0:
            alerts.append(
                {
                    "type": "swiss_regulatory",
                    "priority": "low",
                    "title": "Quarterly Swiss Market Review",
                    "message": "Review quarterly Swiss market allocation and SIX ETF expense ratios.",
                    "action": "Verify core ETF ratio aligns with target strategy",
                    "estimated_amount": "Portfolio maintenance",
                    "timestamp": now.isoformat(),
                }
            )
    except Exception as exc:
        logger.error("Error generating Swiss regulatory alerts: %s", exc)

    return alerts


def get_portfolio_alerts(
    portfolio_data: Optional[Dict[str, Any]],
    goals_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Generate intelligent alerts; never emits fake portfolio alerts when disconnected."""
    empty_response: Dict[str, Any] = {
        "connected": False,
        "rebalancing_alerts": [],
        "goal_milestone_alerts": [],
        "tax_optimization_alerts": [],
        "market_movement_alerts": [],
        "swiss_regulatory_alerts": [],
        "total_alert_count": 0,
        "priority_levels": {"high": 0, "medium": 0, "low": 0},
    }

    try:
        norm = normalize_portfolio_data(portfolio_data)
        if not norm["connected"]:
            return empty_response

        alerts = dict(empty_response)
        alerts["connected"] = True
        alerts["priority_levels"] = {"high": 0, "medium": 0, "low": 0}

        sector_analysis = get_portfolio_sector_analysis(portfolio_data)
        performance_data = get_performance_attribution(portfolio_data)
        tax_analysis = get_swiss_tax_optimization(portfolio_data)

        alerts["rebalancing_alerts"] = generate_rebalancing_alerts(sector_analysis, portfolio_data)
        if goals_data:
            alerts["goal_milestone_alerts"] = generate_goal_milestone_alerts(goals_data, portfolio_data)
        alerts["tax_optimization_alerts"] = generate_tax_alerts(tax_analysis)
        alerts["market_movement_alerts"] = generate_market_movement_alerts(performance_data)
        # 5. Swiss Regulatory Alerts
        alerts["swiss_regulatory_alerts"] = generate_swiss_regulatory_alerts()

        # 6. Whole-Wallet Commission Drag & Look-Through Concentration Alerts
        try:
            wallet = get_whole_wallet_snapshot(portfolio_data)
            comm = wallet.get("commission_efficiency", {})
            if comm.get("below_efficiency_threshold"):
                alerts["rebalancing_alerts"].append(
                    {
                        "type": "rebalancing",
                        "priority": "medium",
                        "title": f"IBKR Commission Drag ({comm['single_ticket_fee_pct']:.2f}%)",
                        "message": (
                            f"CHF {comm['flat_commission_chf']:.0f} flat fee on CHF {comm['monthly_contribution_chf']:,.0f}/mo "
                            f"exceeds your {comm['max_target_fee_pct']:.1f}% target. Consolidate to >= CHF {comm['recommended_min_ticket_chf']:,.0f} tickets."
                        ),
                        "action": "Place 1 consolidated ticket (or batch bi-monthly) instead of splitting orders",
                        "estimated_amount": f"Min ticket: CHF {comm['recommended_min_ticket_chf']:,.0f}",
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            for warn in wallet.get("concentration_warnings", []):
                alerts["rebalancing_alerts"].append(
                    {
                        "type": "rebalancing",
                        "priority": "medium",
                        "title": f"Look-Through Concentration: {warn['company']}",
                        "message": (
                            f"Direct {warn['direct_pct_ibkr']:.1f}% + CHSPI look-through = "
                            f"{warn['lookthrough_pct_ibkr']:.1f}% of IBKR invested capital (above cap)."
                        ),
                        "action": "Avoid adding more direct shares; direct new money to diversified core",
                        "estimated_amount": f"CHF {warn['lookthrough_chf']:,.0f} effective exposure",
                        "timestamp": datetime.now().isoformat(),
                    }
                )
        except Exception as exc:
            logger.warning("Whole-wallet alert enrichment skipped: %s", exc)

        all_alerts = (
            alerts["rebalancing_alerts"]
            + alerts["goal_milestone_alerts"]
            + alerts["tax_optimization_alerts"]
            + alerts["market_movement_alerts"]
            + alerts["swiss_regulatory_alerts"]
        )
        alerts["total_alert_count"] = len(all_alerts)
        for alert in all_alerts:
            priority = str(alert.get("priority", "low")).lower()
            if priority not in alerts["priority_levels"]:
                priority = "low"
            alerts["priority_levels"][priority] += 1

        logger.info("Generated %d portfolio alerts", alerts["total_alert_count"])
        return alerts

    except Exception as exc:
        logger.error("Error generating portfolio alerts: %s", exc)
        return empty_response
