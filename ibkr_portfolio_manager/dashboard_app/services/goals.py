"""
Financial Goals Service
Reads canonical normalized portfolio data, dynamic monthly allocations from
financial_goals.json, and official year-keyed Swiss Pillar 3a limits.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional

from .portfolio_schema import get_pillar_3a_limit, normalize_portfolio_data, to_chf
from .storage import PROJECT_ROOT
from .wealth_profile import get_wealth_profile_manager

logger = logging.getLogger(__name__)


def calculate_investment_timeline(current: float, target: float, monthly: float, annual_return: float) -> float:
    """Calculate months needed to reach investment target with compound growth."""
    if current >= target:
        return 0.0
    if monthly <= 0:
        return float("inf")

    monthly_rate = annual_return / 12.0
    if monthly_rate <= 0:
        return (target - current) / monthly

    for months in range(1, 601):
        fv = (
            monthly * (((1.0 + monthly_rate) ** months - 1.0) / monthly_rate)
            + current * ((1.0 + monthly_rate) ** months)
        )
        if fv >= target:
            return float(months)
    return 600.0


def calculate_retirement_projections(
    current: float,
    monthly: float,
    years: int,
    return_rates: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Calculate retirement savings projections with configurable return scenarios."""
    rates = return_rates or {
        "conservative": 0.04,
        "balanced": 0.06,
        "growth": 0.08,
    }
    years = max(0, int(years))
    months = years * 12
    scenarios: Dict[str, Any] = {}

    for scenario_name, annual_return in rates.items():
        monthly_rate = annual_return / 12.0
        if monthly_rate == 0:
            projected_value = current + (monthly * months)
        else:
            projected_value = (
                monthly * (((1.0 + monthly_rate) ** months - 1.0) / monthly_rate)
                + current * ((1.0 + monthly_rate) ** months)
            )
        total_contributions = monthly * months
        scenarios[scenario_name] = {
            "projected_value": int(projected_value),
            "annual_return": f"{annual_return * 100:.0f}%",
            "total_contributions": int(total_contributions),
            "growth": int(projected_value - current - total_contributions),
        }

    return scenarios


def _sum_pillar_3a_assets(manual_assets: list) -> float:
    total = 0.0
    for asset in manual_assets:
        if not isinstance(asset, dict):
            continue
        blob = " ".join(
            str(asset.get(k) or "")
            for k in ("name", "category", "institution", "description")
        ).lower()
        if any(marker in blob for marker in ("3a", "pillar_3a", "pillar 3a", "viac", "finpension")):
            total += to_chf(asset.get("balance", 0.0), asset.get("currency", "CHF"))
    return total


def get_goal_progress_data(portfolio_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate comprehensive financial goal tracking with Swiss context."""
    try:
        norm = normalize_portfolio_data(portfolio_data)
        prof_mgr = get_wealth_profile_manager()
        wealth_profile = prof_mgr.get_profile()
        wp_personal = wealth_profile.get("personal", {})
        wp_cashflow = wealth_profile.get("cashflow", {})
        p3a_status = prof_mgr.get_pillar_3a_status()
        ibkr_invested = norm["total_value_chf"]
        cash_chf = norm["total_cash_chf"]
        manual_total = norm["manual_assets_total_chf"]
        total_portfolio_value = ibkr_invested + manual_total

        # Emergency fund: prefer manual assets tagged purpose='emergency_fund'
        ef_tagged = sum(
            to_chf(a.get("balance", 0.0), a.get("currency", "CHF"))
            for a in norm["manual_assets"]
            if isinstance(a, dict) and str(a.get("purpose") or "").lower() == "emergency_fund"
        )
        edu_tagged = sum(
            to_chf(a.get("balance", 0.0), a.get("currency", "CHF"))
            for a in norm["manual_assets"]
            if isinstance(a, dict) and str(a.get("purpose") or "").lower() == "education_fund"
        )
        ulip_tagged = sum(
            to_chf(a.get("balance", 0.0), a.get("currency", "CHF"))
            for a in norm["manual_assets"]
            if isinstance(a, dict) and str(a.get("purpose") or "").lower() == "ulip_locked"
        )
        pillar_3a_balance = _sum_pillar_3a_assets(norm["manual_assets"])
        pillar_3a_limit = p3a_status["annual_limit_chf"]
        ms_cfg = wealth_profile.get("milestones", {})
        ef_target_profile = float(ms_cfg.get("emergency_fund", {}).get("target_chf", 30000.0))
        ret_target_profile = ms_cfg.get("retirement", {}).get("target_chf")
        effective_ef_current = ef_tagged if ef_tagged > 0 else cash_chf

        goals_file = PROJECT_ROOT / "financial_goals.json"
        if goals_file.exists():
            with open(goals_file, "r", encoding="utf-8") as fh:
                goals_config = json.load(fh)

            file_profile = goals_config.get("user_profile", {})
            ibkr_monthly = float(wp_cashflow.get("ibkr_monthly_contribution_chf", file_profile.get("ibkr_monthly_allocation", 500)))
            viac_monthly = float(wp_cashflow.get("viac_monthly_contribution_chf", file_profile.get("viac_monthly_allocation", 605)))
            ubs_monthly = float(wp_cashflow.get("ubs_3a_monthly_contribution_chf", file_profile.get("ubs_monthly_allocation", 0)))
            monthly_investment = float(ibkr_monthly + viac_monthly + ubs_monthly)
            current_age = int(wp_personal.get("age", file_profile.get("current_age", 36)))
            retirement_age = int(wp_personal.get("retirement_age", file_profile.get("retirement_age", 65)))

            proj_cfg = goals_config.get("projections", {})
            estimated_annual_return = float(proj_cfg.get("default_return_assumption", 0.06))
            return_rates = {
                "conservative": float(proj_cfg.get("annual_return_conservative", 0.04)),
                "balanced": float(proj_cfg.get("annual_return_moderate", 0.06)),
                "growth": float(proj_cfg.get("annual_return_aggressive", 0.08)),
            }

            goals: Dict[str, Dict[str, Any]] = {}
            for goal_key, goal_data in goals_config.get("goals", {}).items():
                if not goal_data.get("enabled", True):
                    continue
                item = goal_data.copy()
                calc_method = item.get("calculation_method", "portfolio_value")

                if calc_method == "cash_based":
                    item["current"] = round(effective_ef_current, 2)
                    if goal_key == "emergency_fund":
                        item["target"] = ef_target_profile
                        item["ring_fenced"] = ef_tagged > 0
                elif calc_method == "annual_contributions":
                    months_elapsed = datetime.now().month
                    item["current"] = round(monthly_investment * months_elapsed, 2)
                    if goal_key == "annual_investment_target":
                        item["target"] = round(monthly_investment * 12, 2)
                elif calc_method == "pillar_3a":
                    item["current"] = round(p3a_status["total_contributed_chf"], 2)
                    item["target"] = pillar_3a_limit
                else:
                    item["current"] = round(total_portfolio_value, 2)
                    if goal_key == "retirement_savings" and ret_target_profile is not None:
                        item["target"] = float(ret_target_profile)

                goals[goal_key] = item

            # Ensure Wealth OS milestones are always surfaced
            if "son_education" not in goals:
                edu_cfg = ms_cfg.get("son_education", {})
                goals["son_education"] = {
                    "title": edu_cfg.get("title", "Son's Higher Education"),
                    "target": float(edu_cfg.get("target_chf", 100000.0)),
                    "current": round(edu_tagged, 2),
                    "priority": edu_cfg.get("priority", "High"),
                    "timeline": str(edu_cfg.get("target_year", 2041)),
                    "calculation_method": "education_fund",
                    "enabled": True,
                }
            if "ulip_maturity" not in goals:
                ulip_cfg = ms_cfg.get("ulip_maturity", {})
                expected_chf = to_chf(float(ulip_cfg.get("expected_inr", 4070000.0)), "INR")
                goals["ulip_maturity"] = {
                    "title": ulip_cfg.get("title", "Kotak ULIP Maturity -> CHF"),
                    "target": round(expected_chf, 2),
                    "current": round(ulip_tagged if ulip_tagged > 0 else expected_chf, 2),
                    "priority": ulip_cfg.get("priority", "Medium"),
                    "timeline": str(ulip_cfg.get("maturity_date", "2029-12-01")),
                    "calculation_method": "ulip_locked",
                    "enabled": True,
                }
        else:
            logger.warning("Goals configuration file not found: %s. Using defaults.", goals_file)
            ibkr_monthly = 300.0
            viac_monthly = 388.0
            ubs_monthly = 200.0
            monthly_investment = ibkr_monthly + viac_monthly + ubs_monthly
            current_age = 35
            retirement_age = 65
            estimated_annual_return = 0.06
            return_rates = {"conservative": 0.04, "balanced": 0.06, "growth": 0.08}
            current_year = datetime.now().year
            goals = {
                "emergency_fund": {
                    "title": "Emergency Fund (6 Months)",
                    "target": 20000,
                    "current": round(cash_chf, 2),
                    "priority": "High",
                    "timeline": "Next 12 months",
                    "calculation_method": "cash_based",
                    "description": "Maintain liquid emergency fund covering 6 months of living expenses",
                },
                "investment_milestone_10k": {
                    "title": "First Investment Milestone",
                    "target": 10000,
                    "current": round(total_portfolio_value, 2),
                    "priority": "Medium",
                    "timeline": "Next 6-12 months",
                    "calculation_method": "portfolio_value",
                    "description": "Reach CHF 10,000 in total investment portfolio",
                },
                "annual_investment_target": {
                    "title": f"Annual Investment Target {current_year}",
                    "target": monthly_investment * 12,
                    "current": round(monthly_investment * datetime.now().month, 2),
                    "priority": "High",
                    "timeline": f"End of {current_year}",
                    "calculation_method": "annual_contributions",
                    "description": f"Maintain CHF {monthly_investment:,.0f} monthly systematic investment",
                },
            }

        years_to_retirement = max(0, retirement_age - current_age)

        for goal_key, goal in goals.items():
            target = float(goal.get("target") or 0.0)
            current = float(goal.get("current") or 0.0)
            progress = min((current / target) * 100.0, 100.0) if target > 0 else 0.0
            remaining = max(target - current, 0.0)
            goal["progress"] = round(progress, 2)
            goal["progress_pct"] = round(progress, 2)
            goal["remaining"] = round(remaining, 2)

            if remaining <= 0 and target > 0:
                goal["months_to_goal"] = 0
                goal["projected_completion"] = "Achieved"
            elif remaining > 0 and monthly_investment > 0:
                calc_method = goal.get("calculation_method", "portfolio_value")
                if calc_method == "cash_based" or goal_key == "emergency_fund":
                    months_to_goal = remaining / max(1.0, monthly_investment * 0.1)
                elif calc_method == "annual_contributions" or goal_key == "annual_investment_target":
                    months_to_goal = float(max(0, 12 - datetime.now().month))
                else:
                    months_to_goal = calculate_investment_timeline(
                        current, target, monthly_investment, estimated_annual_return
                    )
                goal["months_to_goal"] = None if months_to_goal == float("inf") else round(months_to_goal, 1)
                if months_to_goal < 600:
                    goal["projected_completion"] = (
                        datetime.now() + timedelta(days=months_to_goal * 30.44)
                    ).strftime("%B %Y")
                else:
                    goal["projected_completion"] = "50+ years"
            else:
                goal["months_to_goal"] = None
                goal["projected_completion"] = "On track"

        pillar_breakdown = {
            "pillar_1": {
                "title": "AHV (1st Pillar)",
                "estimated_monthly": 2500,
                "description": "State pension - automatic deductions from salary",
            },
            "pillar_2": {
                "title": "Occupational Pension (2nd Pillar)",
                "estimated_monthly": 3000,
                "description": "Employer pension fund contributions",
            },
            "pillar_3a": {
                "title": "3a Tax-Advantaged Savings",
                "current_annual_limit": pillar_3a_limit,
                "current_balance_chf": round(pillar_3a_balance, 2),
                "ytd_contributed_chf": p3a_status["total_contributed_chf"],
                "ytd_remaining_room_chf": p3a_status["remaining_room_chf"],
                "is_maxed": p3a_status["is_maxed"],
                "by_provider": p3a_status["by_provider"],
                "description": f"Tax-deductible retirement savings ({datetime.now().year} limit: CHF {pillar_3a_limit:,})",
            },
            "pillar_3b": {
                "title": "3b Free Investment (IBKR)",
                "monthly_allocation": ibkr_monthly,
                "description": "Flexible investment strategy via Interactive Brokers",
            },
        }

        return {
            "connected": norm["connected"],
            "goals": goals,
            "pillar_system": pillar_breakdown,
            "monthly_breakdown": {
                "total_investment": monthly_investment,
                "viac_3a": viac_monthly,
                "ubs_savings": ubs_monthly,
                "ibkr_investment": ibkr_monthly,
            },
            "projections": calculate_retirement_projections(
                total_portfolio_value,
                monthly_investment,
                years_to_retirement,
                return_rates=return_rates,
            ),
        }

    except Exception as exc:
        logger.error("Error calculating goal progress: %s", exc)
        return {
            "connected": False,
            "goals": {},
            "error": str(exc),
        }
