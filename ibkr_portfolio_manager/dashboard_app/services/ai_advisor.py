"""
AI Advisor Facade Service
Normalizes portfolio context consistently, computes real health scores,
and delegates alerts/goals to alerts.py and goals.py (no duplicate legacy copies).
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from .alerts import get_portfolio_alerts  # noqa: F401 (re-exported for backwards compat)
from .goals import get_goal_progress_data  # noqa: F401 (re-exported for backwards compat)
from .portfolio_schema import normalize_portfolio_data
from .wealth_profile import get_wealth_profile_manager
from .whole_wallet import get_whole_wallet_snapshot

logger = logging.getLogger(__name__)


def build_llm_context(
    portfolio_data: Optional[Dict[str, Any]],
    include_news: bool = True,
    include_goals: bool = False,
) -> Dict[str, Any]:
    """Build one canonical context dict shared by insights, evaluation, and chats."""
    norm = normalize_portfolio_data(portfolio_data)
    invested = norm["total_value_chf"]
    total_pnl = norm["unrealized_pnl_chf"]
    cost_basis = norm["cost_basis_chf"] if norm["cost_basis_chf"] > 0 else (invested - total_pnl)
    growth_pct = (total_pnl / cost_basis * 100.0) if cost_basis > 0 else 0.0

    news_items: List[Dict[str, Any]] = []
    if include_news:
        try:
            from .news import get_financial_news

            news_items = get_financial_news(limit=3)
        except Exception as exc:
            logger.warning("Could not fetch news for LLM context: %s", exc)

    goals_block: Dict[str, Any] = (
        get_goal_progress_data(portfolio_data)
        if include_goals
        else {"strategy": "Swiss Wealth Accumulation", "currency": "CHF", "user_focus": "Growth & Stability"}
    )
    prof = get_wealth_profile_manager().get_profile()
    wallet = get_whole_wallet_snapshot(portfolio_data, profile=prof)
    monthly_ibkr = float(prof.get("cashflow", {}).get("ibkr_monthly_contribution_chf", 500.0))

    return {
        "account": {
            "account_id": norm["account_id"],
            "total_value": invested,
            "total_cash": norm["total_cash_chf"],
            "unrealized_pnl": total_pnl,
        },
        "portfolio": {
            "account_id": norm["account_id"],
            "total_value": invested,
            "total_cash": norm["total_cash_chf"],
            "total_pnl": total_pnl,
            "growth_pct": growth_pct,
            "monthly_contribution": monthly_ibkr,
            "positions": [
                {
                    "symbol": p["symbol"],
                    "description": p["corporate_name"],
                    "value": p["market_value_chf"],
                    "pnl": p["unrealized_pnl_chf"],
                    "currency": p["currency"],
                    "pct_portfolio": p["weight_pct"],
                }
                for p in norm["positions"]
            ],
            "allocations": {
                "current": {
                    p["symbol"]: round(p["weight_pct"], 2)
                    for p in norm["positions"]
                    if p["weight_pct"] > 1.0
                }
            },
            "manual_assets": portfolio_data.get("manual_assets", {}) if isinstance(portfolio_data, dict) else {},
        },
        "manual_assets": portfolio_data.get("manual_assets", {}) if isinstance(portfolio_data, dict) else {},
        "whole_wallet": wallet,
        "wealth_profile": prof,
        "news": news_items,
        "goals": goals_block,
    }


def _compute_portfolio_health(portfolio_data: Optional[Dict[str, Any]]) -> Dict[str, int]:
    """Compute data-driven health scores instead of static constants."""
    norm = normalize_portfolio_data(portfolio_data)
    positions = norm["positions"]
    if not positions or norm["total_value_chf"] <= 0:
        return {
            "overall_score": 0,
            "risk_score": 0,
            "diversification_score": 0,
            "performance_score": 0,
            "volatility_score": 0,
        }

    hhi = sum((p["weight_pct"] / 100.0) ** 2 for p in positions)
    diversification_score = int(max(0, min(100, round((1.0 - hhi) * 100.0))))

    largest_stock_pct = max(
        (p["weight_pct"] for p in positions if p["asset_class"] == "stock"),
        default=0.0,
    )
    risk_score = int(max(0, min(100, round(largest_stock_pct * 2.5))))

    cost_basis = norm["cost_basis_chf"] if norm["cost_basis_chf"] > 0 else (norm["total_value_chf"] - norm["unrealized_pnl_chf"])
    pnl_pct = (norm["unrealized_pnl_chf"] / cost_basis * 100.0) if cost_basis > 0 else 0.0
    performance_score = int(max(0, min(100, round(50.0 + pnl_pct * 2.0))))

    overall_score = int(
        max(0, min(100, round((100 - risk_score) * 0.35 + diversification_score * 0.4 + performance_score * 0.25)))
    )
    chspi_pct = sum(p["weight_pct"] for p in positions if p["symbol"] == "CHSPI")
    volatility_score = int(max(20, min(90, round(85 - chspi_pct * 0.5))))

    return {
        "overall_score": overall_score,
        "risk_score": risk_score,
        "diversification_score": diversification_score,
        "performance_score": performance_score,
        "volatility_score": volatility_score,
    }


def get_ai_investment_recommendations(portfolio_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate Swiss-focused AI investment recommendations and computed health scores."""
    try:
        from .llm_service import llm_service

        context = build_llm_context(portfolio_data, include_news=True)
        claude_model = portfolio_data.get("claude_model") if isinstance(portfolio_data, dict) else None

        llm_results = llm_service.generate_portfolio_insights(context, claude_model=claude_model)
        gemini_data = llm_results.get("gemini", {})
        claude_data = llm_results.get("claude", {})

        if claude_model and str(claude_model).lower().startswith("claude"):
            if not claude_data.get("error"):
                primary_data = claude_data
                model_info = f"Claude ({claude_model})"
            else:
                primary_data = {"error": claude_data.get("error")}
                model_info = f"Claude ({claude_model}) - Failed"
        else:
            if not gemini_data.get("error"):
                primary_data = gemini_data
                model_info = claude_model if claude_model else "Gemini (Default)"
            elif not claude_data.get("error"):
                primary_data = claude_data
                model_info = "Claude (Fallback)"
            else:
                primary_data = {"error": gemini_data.get("error") or "All models failed"}
                model_info = "None"

        if primary_data.get("error") or not primary_data.get("recommendations"):
            logger.warning("AI Provider failed or returned empty: %s", primary_data.get("error"))
            fallback = _generate_smart_fallback(portfolio_data)
            fallback.setdefault("swiss_context", {})
            fallback["swiss_context"]["ai_model_used"] = "None (Smart Fallback)"
            fallback["swiss_context"]["failure_reason"] = str(primary_data.get("error", "Unknown Error"))
            return fallback

        is_fallback = bool(primary_data.get("is_fallback", False))
        return {
            "providers": {"gemini": gemini_data, "claude": claude_data},
            "recommendations": primary_data.get("recommendations", []),
            "portfolio_health": _compute_portfolio_health(portfolio_data),
            "swiss_context": {
                "market_sentiment": primary_data.get("market_sentiment", "Neutral"),
                "summary": primary_data.get("summary", ""),
                "available_budget": primary_data.get("available_budget", ""),
                "is_ai_generated": not is_fallback,
                "ai_model_used": model_info,
            },
            "is_ai_generated": not is_fallback,
        }

    except Exception as exc:
        logger.error("Error in AI advisor recommendations: %s", exc)
        return _generate_smart_fallback(portfolio_data)


def get_portfolio_evaluation(portfolio_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate a deep prose AI portfolio evaluation directly from the LLM."""
    try:
        from .llm_service import llm_service

        context = build_llm_context(portfolio_data, include_news=True)
        claude_model = portfolio_data.get("claude_model") if isinstance(portfolio_data, dict) else None

        llm_results = llm_service.generate_portfolio_evaluation(
            context, claude_model=claude_model, allow_fallback=True
        )
        gemini_data = llm_results.get("gemini", {})
        claude_data = llm_results.get("claude", {})

        if claude_model and str(claude_model).lower().startswith("claude"):
            if not claude_data.get("error"):
                primary_data = claude_data
                model_info = f"Claude ({claude_model})"
            elif not gemini_data.get("error"):
                # Actually use the fallback result instead of discarding it!
                primary_data = gemini_data
                model_info = "Gemini (Fallback)"
            else:
                primary_data = {"error": claude_data.get("error")}
                model_info = "None"
        else:
            if not gemini_data.get("error"):
                primary_data = gemini_data
                model_info = claude_model if claude_model else "Gemini (Default)"
            elif not claude_data.get("error"):
                primary_data = claude_data
                model_info = "Claude (Fallback)"
            else:
                primary_data = {"error": gemini_data.get("error") or "All models failed for evaluation."}
                model_info = "None"

        if primary_data.get("error") or "detailed_analysis" not in primary_data:
            logger.warning("AI Evaluation failed: %s", primary_data.get("error"))
            return {
                "error": primary_data.get("error", "Failed to generate evaluation report"),
                "is_ai_generated": False,
                "model_used": "None",
            }

        return {
            "evaluation": {
                "evaluation_date": primary_data.get("evaluation_date", datetime.now().strftime("%Y-%m-%d")),
                "overall_health_score": primary_data.get("overall_health_score", 0),
                "risk_profile": primary_data.get("risk_profile", "Unknown"),
                "executive_summary": primary_data.get("executive_summary", ""),
                "detailed_analysis": primary_data.get("detailed_analysis", ""),
                "strengths": primary_data.get("strengths", []),
                "areas_for_improvement": primary_data.get("areas_for_improvement", []),
                "strategic_outlook": primary_data.get("strategic_outlook", ""),
            },
            "is_ai_generated": True,
            "ai_model_used": model_info,
        }

    except Exception as exc:
        logger.error("Critical error in get_portfolio_evaluation: %s", exc)
        return {"error": str(exc), "is_ai_generated": False}


def handle_chat_message(
    portfolio_data: Optional[Dict[str, Any]],
    message: str,
    history: List[Dict[str, str]],
    claude_model_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Handle a follow-up chat message regarding the portfolio evaluation."""
    try:
        from .llm_service import llm_service

        context = build_llm_context(portfolio_data, include_news=True, include_goals=True)
        logger.info("Processing chat message for model: %s", claude_model_name or "Default")
        return llm_service.generate_evaluation_chat(
            context=context,
            message=message,
            history=history,
            claude_model=claude_model_name,
        )
    except Exception as exc:
        logger.error("Error handling chat message: %s", exc, exc_info=True)
        return {"error": "Internal server error processing chat message."}


def _generate_smart_fallback(portfolio_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate rule-based Swiss recommendations when LLM is unavailable."""
    norm = normalize_portfolio_data(portfolio_data)
    positions = norm["positions"]
    recommendations: List[Dict[str, Any]] = []

    if positions:
        sorted_pos = sorted(positions, key=lambda x: x["unrealized_pnl_chf"], reverse=True)
        winner = sorted_pos[0]
        loser = sorted_pos[-1]

        if winner["unrealized_pnl_chf"] > 0:
            recommendations.append(
                {
                    "title": f"Performance Leader: {winner['symbol']}",
                    "description": f"{winner['symbol']} leads with CHF {winner['unrealized_pnl_chf']:,.2f} unrealized gain.",
                    "risk_level": "Medium",
                    "potential_return": "Hold / Monitor",
                    "time_horizon": "Long-term",
                    "action": f"Review {winner['symbol']} position weight ({winner['weight_pct']:.1f}%)",
                    "priority": "High",
                }
            )

        if loser["unrealized_pnl_chf"] < -100:
            recommendations.append(
                {
                    "title": f"Underperformer Review: {loser['symbol']}",
                    "description": (
                        f"{loser['symbol']} is down CHF {abs(loser['unrealized_pnl_chf']):,.2f}. "
                        "Note: in Switzerland private capital losses are not tax-deductible, so evaluate on fundamentals."
                    ),
                    "risk_level": "Medium",
                    "potential_return": "Reassess Thesis",
                    "time_horizon": "Medium-term",
                    "action": f"Review fundamentals for {loser['symbol']}",
                    "priority": "Medium",
                }
            )

    swiss_count = sum(1 for p in positions if p["is_swiss"])
    if swiss_count > 0 and len(positions) < 5:
        recommendations.append(
            {
                "title": "Swiss Core Strength",
                "description": f"You hold {swiss_count} Swiss positions. Consider broadening with CHSPI or core blue chips.",
                "risk_level": "Medium",
                "potential_return": "Diversification",
                "time_horizon": "Long-term",
                "action": "Evaluate CHSPI core allocation (target 67%)",
                "priority": "High",
            }
        )
    elif not positions:
        recommendations.append(
            {
                "title": "Start Your Swiss Portfolio",
                "description": "No positions currently loaded. CHSPI provides broad Swiss Performance Index exposure.",
                "risk_level": "Low",
                "potential_return": "6-8% long-term historical",
                "time_horizon": "Long-term",
                "action": "Review CHSPI (iShares Core SPI ETF)",
                "priority": "High",
            }
        )

    cash = norm["total_cash_chf"]
    if cash >= 300:
        recommendations.append(
            {
                "title": "Cash Deployment",
                "description": f"You have CHF {cash:,.2f} in available cash.",
                "risk_level": "Low",
                "potential_return": "Market Rate",
                "time_horizon": "Immediate",
                "action": "Deploy cash according to your 67/33 ETF/stock target",
                "priority": "Medium",
            }
        )

    while len(recommendations) < 3:
        recommendations.append(
            {
                "title": "Swiss Defensive Balance",
                "description": "Swiss defensive sectors (Healthcare, Consumer Staples) help stabilize long-term portfolios.",
                "risk_level": "Low",
                "potential_return": "Stable",
                "time_horizon": "Long-term",
                "action": "Monitor NESN, ROG/ROP, and NOVN weights",
                "priority": "Low",
            }
        )

    return {
        "recommendations": recommendations[:3],
        "portfolio_health": _compute_portfolio_health(portfolio_data),
        "swiss_context": {
            "market_sentiment": "Neutral",
            "summary": "Generated via local Swiss rule-based fallback.",
            "is_ai_generated": False,
        },
        "is_ai_generated": False,
    }
