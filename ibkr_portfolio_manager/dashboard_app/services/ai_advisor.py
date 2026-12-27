
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json
from pathlib import Path

# Import analytics functions
from .analytics import get_portfolio_sector_analysis, get_performance_attribution, get_swiss_tax_optimization

logger = logging.getLogger(__name__)

def get_ai_investment_recommendations(portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate Swiss-focused AI investment recommendations and portfolio health scores"""
    try:
        # ---------------------------------------------------------
        # GENERATIVE AI INTEGRATION (GEMINI)
        # ---------------------------------------------------------
        try:
            from .llm_service import llm_service
            from .news import get_financial_news
            
            # Build Context with robust math
            positions = portfolio_data.get('positions', [])
            # Try to get total_value from account dict, fall back to top-level, or calc from positions
            total_val = portfolio_data.get('account', {}).get('total_value') or portfolio_data.get('total_value') or sum(p.get('Market Value', 0) for p in positions) or 1
            
            # Calculate additional history metrics
            total_pnl = portfolio_data.get('account', {}).get('unrealized_pnl', 0)
            # Estimate growth: (Current - Cost) / Cost
            # If cost basis missing, assume 0 growth
            total_cost = total_val - total_pnl
            growth_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0

            # Enriched context
            context = {
                'portfolio': {
                    'total_value': total_val,
                    'total_cash': portfolio_data.get('account', {}).get('total_cash', 0),
                    'total_pnl': total_pnl,
                    'growth_pct': growth_pct,
                    'monthly_contribution': 300,  # Systematic investment
                    'positions': [
                        {
                            'symbol': p.get('Symbol'), 
                            'description': p.get('CorporateName') or p.get('Description', '') or p.get('Symbol', ''),
                            'value': p.get('Market Value'), 
                            'pnl': p.get('Unrealized PnL'),
                            'pct_portfolio': (p.get('Market Value', 0) / total_val) * 100 if total_val else 0
                        } for p in positions
                    ],
                    'allocations': {
                        'current': {
                            # Dynamically list significant positions (>1%) for AI context
                            p.get('Symbol'): (p.get('Market Value', 0)/total_val*100) 
                            for p in positions if (p.get('Market Value', 0)/total_val*100) > 1
                        }
                    },
                    'manual_assets': portfolio_data.get('manual_assets', {})
                },
                'news': get_financial_news(limit=3),
                'goals': {
                    'strategy': 'Swiss Wealth Accumulation',
                    'currency': 'CHF',
                    'user_focus': 'Growth & Stability'
                }
            }
            
            # Generate Insights (Dual AI)
            # Check if user requested specific model via request context (passed through portfolio_data hack or distinct arg)
            claude_model = portfolio_data.get('claude_model') 
            
            llm_results = llm_service.generate_portfolio_insights(context, claude_model=claude_model)
            
            gemini_data = llm_results.get('gemini', {})
            claude_data = llm_results.get('claude', {})
            
            # Determine Primary and Fallback Logic
            primary_data = {}
            model_info = "Unknown"
            
            if claude_model and claude_model.lower().startswith("claude"):
                # User specifically requested Claude
                if not claude_data.get('error'):
                    primary_data = claude_data
                    model_info = f"Claude ({claude_model})"
                else:
                    # Claude failed, DO NOT fallback
                    primary_data = {'error': claude_data.get('error')}
                    model_info = f"Claude ({claude_model}) - Failed"
            else:
                # Default behavior (Gemini preferred or auto)
                if not gemini_data.get('error'):
                    primary_data = gemini_data
                    model_info = claude_model if claude_model else "Gemini (Default)"
                elif not claude_data.get('error'):
                    primary_data = claude_data
                    model_info = "Claude (Fallback)"
                else:
                    primary_data = {'error': "All models failed"}
                    model_info = "None"

            
            # CRITICAL: If primary has error or NO recommendations, trigger smart fallback
            if primary_data.get('error') or not primary_data.get('recommendations'):
                logger.warning(f"AI Provider failed or returned empty. Error: {primary_data.get('error')}")
                fallback_result = _generate_smart_fallback(portfolio_data)
                
                # Add failure reason to fallback safely
                if fallback_result and isinstance(fallback_result, dict):
                    if 'swiss_context' not in fallback_result:
                        fallback_result['swiss_context'] = {}
                    
                    if isinstance(fallback_result['swiss_context'], dict):
                        fallback_result['swiss_context']['ai_model_used'] = "None (Smart Fallback)"
                        fallback_result['swiss_context']['failure_reason'] = str(primary_data.get('error', 'Unknown Error'))
                
                return fallback_result
            
            is_fallback = primary_data.get('is_fallback', False)

            return {
                'providers': {
                    'gemini': gemini_data,
                    'claude': claude_data
                },
                # Legacy fields for backward compatibility (points to Primary)
                'recommendations': primary_data.get('recommendations', []),
                'portfolio_health': {
                    'overall_score': 85,
                    'risk_score': 30,
                    'diversification_score': 75,
                    'performance_score': 88,
                    'volatility_score': 65
                },
                'swiss_context': {
                    'market_sentiment': primary_data.get('market_sentiment', 'Neutral'),
                    'summary': primary_data.get('summary', ''),
                    'available_budget': primary_data.get('available_budget', ''),
                    'is_ai_generated': not is_fallback,
                    'ai_model_used': model_info
                },
                'is_ai_generated': not is_fallback
            }
            
        except Exception as llm_error:
            logger.warning(f"LLM Generation failed or returned fallback, using Smart Logic: {llm_error}")
            return _generate_smart_fallback(portfolio_data)


    except Exception as e:
        logger.error(f"Critical error in AI advisor: {e}")
        return _generate_smart_fallback(portfolio_data)

def get_portfolio_evaluation(portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a deep prose AI portfolio evaluation directly from the LLM"""
    try:
        from .llm_service import llm_service
        from .news import get_financial_news
        
        # Build Context
        positions = portfolio_data.get('positions', [])
        total_val = portfolio_data.get('account', {}).get('total_value') or portfolio_data.get('total_value') or sum(p.get('Market Value', 0) for p in positions) or 1
        total_pnl = portfolio_data.get('account', {}).get('unrealized_pnl', 0)
        total_cost = total_val - total_pnl
        growth_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0

        # Enriched context
        context = {
            'portfolio': {
                'total_value': total_val,
                'total_cash': portfolio_data.get('account', {}).get('total_cash', 0),
                'total_pnl': total_pnl,
                'growth_pct': growth_pct,
                'monthly_contribution': 300,
                'positions': [
                    {
                        'symbol': p.get('Symbol'), 
                        'description': p.get('CorporateName') or p.get('Description', '') or p.get('Symbol', ''),
                        'value': p.get('Market Value'), 
                        'pnl': p.get('Unrealized PnL'),
                        'pct_portfolio': (p.get('Market Value', 0) / total_val) * 100 if total_val > 0 else 0
                    } for p in positions
                ],
                'manual_assets': portfolio_data.get('manual_assets', {})
            },
            'news': get_financial_news(limit=3),
            'goals': {
                'strategy': 'Swiss Wealth Accumulation'
            }
        }
        
        claude_model = portfolio_data.get('claude_model')
        
        llm_results = llm_service.generate_portfolio_evaluation(context, claude_model=claude_model)
        
        gemini_data = llm_results.get('gemini', {})
        claude_data = llm_results.get('claude', {})
        
        primary_data = {}
        model_info = "Unknown"
        if claude_model and claude_model.lower().startswith("claude"):
            if not claude_data.get('error'):
                primary_data = claude_data
                model_info = f"Claude ({claude_model})"
            else:
                primary_data = {'error': claude_data.get('error')}
                model_info = f"Claude ({claude_model}) - Failed"
        else:
            if not gemini_data.get('error'):
                primary_data = gemini_data
                model_info = claude_model if claude_model else "Gemini (Default)"
            elif not claude_data.get('error'):
                primary_data = claude_data
                model_info = "Claude (Fallback)"
            else:
                primary_data = {'error': "All models failed for evaluation."}
                model_info = "None"

        # If it failed to generate an evaluation block
        if primary_data.get('error') or 'detailed_analysis' not in primary_data:
            logger.warning(f"AI Evaluation failed. Error: {primary_data.get('error')}")
            return {
                "error": primary_data.get('error', "Failed to generate evaluation report"),
                "is_ai_generated": False,
                "model_used": "None"
            }
            
        # Return success payload
        return {
            "evaluation": {
                "evaluation_date": primary_data.get("evaluation_date", datetime.now().strftime("%Y-%m-%d")),
                "overall_health_score": primary_data.get("overall_health_score", 0),
                "risk_profile": primary_data.get("risk_profile", "Unknown"),
                "executive_summary": primary_data.get("executive_summary", ""),
                "detailed_analysis": primary_data.get("detailed_analysis", ""),
                "strengths": primary_data.get("strengths", []),
                "areas_for_improvement": primary_data.get("areas_for_improvement", []),
                "strategic_outlook": primary_data.get("strategic_outlook", "")
            },
            "is_ai_generated": True,
            "ai_model_used": model_info
        }

    except Exception as e:
        logger.error(f"Critical error in get_portfolio_evaluation: {e}")
        return {
            "error": str(e),
            "is_ai_generated": False
        }

def handle_chat_message(portfolio_data: Dict[str, Any], message: str, history: List[Dict[str, str]], claude_model_name: Optional[str] = None) -> Dict[str, Any]:
    """Handle a follow-up chat message regarding the current portfolio evaluation."""
    try:
        from .llm_service import llm_service
        from .news import get_financial_news
        
        # Build Context (Identical to evaluations to ensure LLM memory alignment)
        positions = portfolio_data.get('positions', [])
        total_val = portfolio_data.get('account', {}).get('total_value') or portfolio_data.get('total_value') or sum(p.get('Market Value', 0) for p in positions) or 1
        total_pnl = portfolio_data.get('account', {}).get('unrealized_pnl', 0)
        
        total_cost = total_val - total_pnl
        growth_pct = (total_pnl / total_cost * 100) if total_cost > 0 else 0

        context = {
            'portfolio': {
                'total_value': total_val,
                'total_cash': portfolio_data.get('account', {}).get('total_cash', 0),
                'total_pnl': total_pnl,
                'growth_pct': growth_pct,
                'monthly_contribution': 300,
                'positions': [
                    {
                        'symbol': p.get('Symbol'), 
                        'description': p.get('CorporateName') or p.get('Description', '') or p.get('Symbol', ''),
                        'value': p.get('Market Value'), 
                        'pnl': p.get('Unrealized PnL'),
                        'pct_portfolio': (p.get('Market Value', 0) / total_val) * 100 if total_val else 0
                    } for p in positions
                ],
                'allocations': {
                    'current': {
                        p.get('Symbol'): (p.get('Market Value', 0)/total_val*100) 
                        for p in positions if (p.get('Market Value', 0)/total_val*100) > 1
                    }
                },
                'manual_assets': portfolio_data.get('manual_assets', {})
            },
            'news': get_financial_news(limit=3),
            'goals': get_goal_progress_data(portfolio_data)
        }
        
        logger.info(f"💬 Processing chat message for model: {claude_model_name or 'Default'}")
        
        # Call the new chat service routing
        result = llm_service.generate_evaluation_chat(
            context=context, 
            message=message, 
            history=history, 
            claude_model=claude_model_name
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error handling chat message: {e}", exc_info=True)
        return {"error": "Internal server error processing chat message."}

def _generate_smart_fallback(portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate insight-rich recommendations based on hard data when LLM is unavailable"""
    recommendations = []
    positions = portfolio_data.get('positions', [])
    total_value = portfolio_data.get('account', {}).get('total_value', 0)
    
    # 1. Performance-Based Insight
    if positions:
        sorted_pos = sorted(positions, key=lambda x: x.get('Unrealized PnL', 0), reverse=True)
        winner = sorted_pos[0]
        loser = sorted_pos[-1]
        
        # Winner Insight
        if winner.get('Unrealized PnL', 0) > 0:
            recommendations.append({
                'title': f"🚀 Performance Star: {winner.get('Symbol')}",
                'description': f"{winner.get('Symbol')} is leading with a profit of CHF {winner.get('Unrealized PnL', 0):.0f}.",
                'risk_level': 'Medium',
                'potential_return': 'Hold',
                'time_horizon': 'Long-term',
                'action': f"Review {winner.get('Symbol')} Position",
                'priority': 'High'
            })
            
        # Loser Insight (Tax Harvesting)
        if loser.get('Unrealized PnL', 0) < -100:
             recommendations.append({
                'title': f"📉 Tax Harvest Opportunity: {loser.get('Symbol')}",
                'description': f"{loser.get('Symbol')} is down CHF {abs(loser.get('Unrealized PnL', 0)):.0f}. Selling could offset capital gains tax.",
                'risk_level': 'Low',
                'potential_return': 'Tax Savings',
                'time_horizon': 'Immediate',
                'action': 'Consider Tax Loss Harvesting',
                'priority': 'Medium'
            })

    # 2. Diversification Insight (Swiss Context)
    swiss_stocks = sum(1 for p in positions if p.get('Symbol') in ['NESN', 'ROG', 'NOVN', 'UBSG', 'CSGN', 'ZURN'])
    if swiss_stocks > 0 and len(positions) < 5:
        recommendations.append({
            'title': "🇨🇭 Swiss Core Strength",
            'description': f"You have strong Swiss exposure ({swiss_stocks} active positions). Consider diversifying into international ETFs.",
            'risk_level': 'Medium',
            'potential_return': 'Diversification',
            'time_horizon': 'Long-term',
            'action': 'Research VT or VTI ETFs',
            'priority': 'High'
        })
    elif len(positions) == 0:
         recommendations.append({
            'title': "🌱 Start Your Swiss Portfolio",
            'description': "Your portfolio is currently empty. The Swiss Market Index (SMI) has historical stability.",
            'risk_level': 'Low',
            'potential_return': '6-8%',
            'time_horizon': 'Long-term',
            'action': 'Buy CHSPI (iShares Core SPI EPS)',
            'priority': 'High'
        })

    # 3. Allocator Insight
    cash = portfolio_data.get('account', {}).get('BuyingPower', 0)
    if cash > 1000:
        recommendations.append({
            'title': "💰 Cash Deployment",
            'description': f"You have approx CHF {cash:.0f} in buying power available.",
            'risk_level': 'Low',
            'potential_return': 'Market Rate',
            'time_horizon': 'Immediate',
            'action': 'Deploy Cash into Core Holdings',
            'priority': 'Medium'
        })

    # Ensure we always have 3
    while len(recommendations) < 3:
        recommendations.append({
            'title': "📈 Defensive Strategy",
            'description': "In volatile markets, Swiss defensive sectors (Pharma, Food) outperform.",
            'risk_level': 'Low',
            'potential_return': 'Stable',
            'time_horizon': 'Long-term',
            'action': 'Monitor Nestlé & Roche',
            'priority': 'Low'
        })

    # Calculate simple data-driven sentiment
    pnl = portfolio_data.get('account', {}).get('unrealized_pnl', 0)
    sentiment = 'Bullish' if pnl > 0 else 'Bearish'
    if -100 < pnl < 100: sentiment = 'Neutral'

    summary_text = f"Portfolio is {sentiment.lower()} (PnL: CHF {pnl:.0f}). "
    if len(positions) < 3:
        summary_text += "Consider adding more positions for diversification."
    elif swiss_stocks > len(positions) * 0.7:
        summary_text += "High concentration in Swiss assets observed."
    else:
        summary_text += "Allocation looks balanced across sectors."

    return {
        'recommendations': recommendations[:3],
        'portfolio_health': {
            'overall_score': 72 if pnl > 0 else 65,
            'risk_score': 45,
            'diversification_score': 40 if len(positions) < 3 else 75,
            'performance_score': 82,
            'volatility_score': 55
        },
        'swiss_context': {
            'market_sentiment': sentiment,
            'summary': summary_text,
            'available_budget': 'CHF 300 (Systematic)',
            'is_ai_generated': False
        },
        'is_ai_generated': False
    }

def get_portfolio_alerts(portfolio_data: Dict[str, Any], goals_data: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Generate intelligent alerts for portfolio optimization opportunities"""
    try:
        alerts = {
            'rebalancing_alerts': [],
            'goal_milestone_alerts': [],
            'tax_optimization_alerts': [],
            'market_movement_alerts': [],
            'swiss_regulatory_alerts': [],
            'total_alert_count': 0,
            'priority_levels': {'high': 0, 'medium': 0, 'low': 0}
        }
        
        # Get analytics data for alert generation
        sector_analysis = get_portfolio_sector_analysis(portfolio_data)
        performance_data = get_performance_attribution(portfolio_data)
        tax_analysis = get_swiss_tax_optimization(portfolio_data)
        
        # 1. Rebalancing Alerts
        alerts['rebalancing_alerts'] = generate_rebalancing_alerts(sector_analysis, portfolio_data)
        
        # 2. Goal Milestone Alerts
        if goals_data:
            alerts['goal_milestone_alerts'] = generate_goal_milestone_alerts(goals_data, portfolio_data)
        
        # 3. Tax Optimization Alerts
        alerts['tax_optimization_alerts'] = generate_tax_alerts(tax_analysis)
        
        # 4. Market Movement Alerts
        alerts['market_movement_alerts'] = generate_market_movement_alerts(performance_data)
        
        # 5. Swiss Regulatory Alerts
        alerts['swiss_regulatory_alerts'] = generate_swiss_regulatory_alerts()
        
        
        # Calculate totals
        all_alerts = []
        all_alerts.extend(alerts.get('rebalancing_alerts') or [])
        all_alerts.extend(alerts.get('goal_milestone_alerts') or [])
        all_alerts.extend(alerts.get('tax_optimization_alerts') or [])
        all_alerts.extend(alerts.get('market_movement_alerts') or [])
        all_alerts.extend(alerts.get('swiss_regulatory_alerts') or [])
        
        alerts['total_alert_count'] = len(all_alerts)
        
        for alert in all_alerts:
            if isinstance(alert, dict):
                priority = alert.get('priority', 'low')
                alerts['priority_levels'][priority] += 1
            else:
                logger.warning(f"Expected dict alert, got: {type(alert)} - {alert}")
        
        return alerts
        
    except Exception as e:
        logger.error(f"Error generating portfolio alerts: {e}")
        return {
            'rebalancing_alerts': [],
            'goal_milestone_alerts': [],
            'tax_optimization_alerts': [],
            'market_movement_alerts': [],
            'swiss_regulatory_alerts': [],
            'total_alert_count': 0,
            'priority_levels': {'high': 0, 'medium': 0, 'low': 0}
        }

def generate_rebalancing_alerts(sector_analysis: Dict[str, Any], portfolio_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate alerts for portfolio rebalancing opportunities"""
    alerts = []
    
    try:
        # Swiss investment target allocation (conservative approach)
        target_allocation = {
            'Swiss Market ETF': {'target': 50, 'range': (40, 60)},
            'Healthcare': {'target': 20, 'range': (15, 25)},
            'Consumer Staples': {'target': 15, 'range': (10, 20)},
            'Financial Services': {'target': 10, 'range': (5, 15)},
            'International/Other': {'target': 5, 'range': (0, 10)}
        }
        
        sector_breakdown = sector_analysis.get('sector_breakdown', {})
        
        for sector, current_data in sector_breakdown.items():
            current_percentage = current_data.get('percentage', 0)
            
            if sector in target_allocation:
                target_info = target_allocation[sector]
                target_range = target_info['range']
                target_pct = target_info['target']
                
                if current_percentage < target_range[0]:
                    # Under-allocated
                    shortage = target_pct - current_percentage
                    total_val = float(portfolio_data.get("account", {}).get("total_value") or 0.0)
                    alerts.append({
                        'type': 'rebalancing',
                        'priority': 'medium' if shortage > 10 else 'low',
                        'title': f'{sector} Under-allocated',
                        'message': f'{sector} is {current_percentage:.1f}% of portfolio, below target range of {target_range[0]}-{target_range[1]}%',
                        'action': f'Consider increasing allocation by ~{shortage:.1f}%',
                        'estimated_amount': f'CHF {(shortage / 100) * total_val:.0f}',
                        'timestamp': datetime.now().isoformat()
                    })
                elif current_percentage > target_range[1]:
                    # Over-allocated
                    excess = current_percentage - target_pct
                    total_val = float(portfolio_data.get("account", {}).get("total_value") or 0.0)
                    alerts.append({
                        'type': 'rebalancing',
                        'priority': 'medium' if excess > 10 else 'low',
                        'title': f'{sector} Over-allocated',
                        'message': f'{sector} is {current_percentage:.1f}% of portfolio, above target range of {target_range[0]}-{target_range[1]}%',
                        'action': f'Consider reducing allocation by ~{excess:.1f}%',
                        'estimated_amount': f'CHF {(excess / 100) * total_val:.0f}',
                        'timestamp': datetime.now().isoformat()
                    })
        
        # Currency exposure alerts
        currency_exposure = sector_analysis.get('currency_exposure', {})
        chf_exposure = currency_exposure.get('CHF', 0)
        
        if chf_exposure < 60:  # Swiss home bias target
            alerts.append({
                'type': 'rebalancing',
                'priority': 'medium',
                'title': 'Low Swiss Currency Exposure',
                'message': f'Only {chf_exposure:.1f}% of portfolio in CHF. Consider increasing Swiss holdings for currency protection',
                'action': 'Increase Swiss ETFs or domestic stocks',
                'estimated_amount': f'Target: {60 - chf_exposure:.1f}% more CHF exposure',
                'timestamp': datetime.now().isoformat()
            })
        elif chf_exposure > 80:
            alerts.append({
                'type': 'rebalancing',
                'priority': 'low',
                'title': 'High Home Bias',
                'message': f'{chf_exposure:.1f}% of portfolio in CHF. Consider international diversification',
                'action': 'Add international ETFs for better diversification',
                'estimated_amount': f'Target: Reduce CHF exposure by {chf_exposure - 70:.1f}%',
                'timestamp': datetime.now().isoformat()
            })
        
    except Exception as e:
        logger.error(f"Error generating rebalancing alerts: {e}")
    
    return alerts

def generate_goal_milestone_alerts(goals_data: Dict[str, Any], portfolio_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate alerts for goal milestone achievements and progress"""
    alerts = []
    
    try:
        goals = goals_data.get('goals', [])
        current_value = float(portfolio_data.get('account', {}).get('total_value', 0) or 0)
        
        for goal in goals:
            goal_name = goal.get('name', '')
            try:
                target = float(goal.get('target', 0))
                current_progress = float(goal.get('current_progress', 0))
            except (ValueError, TypeError):
                continue
                
            progress_percentage = (current_progress / target) * 100 if target > 0 else 0
            
            # Milestone achievements
            if 90 <= progress_percentage < 95:
                alerts.append({
                    'type': 'goal_milestone',
                    'priority': 'high',
                    'title': f'{goal_name} Nearly Complete!',
                    'message': f'You\'re at {progress_percentage:.1f}% of your {goal_name} goal (CHF {target:,.0f})',
                    'action': f'Only CHF {target - current_progress:,.0f} remaining to reach this goal',
                    'estimated_amount': f'CHF {target - current_progress:,.0f}',
                    'timestamp': datetime.now().isoformat()
                })
            elif progress_percentage >= 75 and progress_percentage < 80:
                alerts.append({
                    'type': 'goal_milestone',
                    'priority': 'medium',
                    'title': f'{goal_name} 3/4 Complete',
                    'message': f'{goal_name} is 75% funded! Great progress toward CHF {target:,.0f}',
                    'action': 'Stay consistent with monthly contributions',
                    'estimated_amount': f'CHF {target - current_progress:,.0f} remaining',
                    'timestamp': datetime.now().isoformat()
                })
            elif progress_percentage >= 50 and progress_percentage < 55:
                alerts.append({
                    'type': 'goal_milestone',
                    'priority': 'low',
                    'title': f'{goal_name} Halfway There!',
                    'message': f'{goal_name} has reached the halfway milestone',
                    'action': 'Consider increasing contributions if possible',
                    'estimated_amount': f'CHF {target - current_progress:,.0f} remaining',
                    'timestamp': datetime.now().isoformat()
                })
        
        # Monthly contribution efficiency alert
        monthly_target = 888  # CHF from user's strategy
        if current_value < monthly_target * 6:  # Less than 6 months of contributions
            alerts.append({
                'type': 'goal_milestone',
                'priority': 'medium',
                'title': 'Contribution Momentum Building',
                'message': f'Current portfolio value: CHF {current_value:,.0f}. Keep up the monthly CHF 888 momentum!',
                'action': 'Maintain consistent monthly investments across all platforms',
                'estimated_amount': f'Target: CHF {monthly_target * 12:,.0f} annual contributions',
                'timestamp': datetime.now().isoformat()
            })
    
    except Exception as e:
        logger.error(f"Error generating goal milestone alerts: {e}")
    
    return alerts

def generate_tax_alerts(tax_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate Swiss tax optimization alerts"""
    alerts = []
    
    try:
        # Tax loss harvesting opportunities
        loss_opportunities = tax_analysis.get('tax_loss_harvesting_opportunities', [])
        for opportunity in loss_opportunities:
            if opportunity.get('potential_tax_savings', 0) > 100:  # Significant savings
                alerts.append({
                    'type': 'tax_optimization',
                    'priority': 'high',
                    'title': f'Tax Loss Harvesting: {opportunity.get("symbol", "Unknown")}',
                    'message': f'Realize CHF {opportunity.get("loss", 0):.0f} loss to save CHF {opportunity.get("potential_tax_savings", 0):.0f} in taxes',
                    'action': 'Consider selling to realize tax loss, then reinvest in similar asset',
                    'estimated_amount': f'CHF {opportunity.get("potential_tax_savings", 0):.0f} tax savings',
                    'timestamp': datetime.now().isoformat()
                })
        
        # Withholding tax impact alert
        withholding_tax = tax_analysis.get('withholding_tax_impact', 0)
        if withholding_tax > 500:
            alerts.append({
                'type': 'tax_optimization',
                'priority': 'medium',
                'title': 'High Withholding Tax Impact',
                'message': f'Estimated annual withholding tax: CHF {withholding_tax:.0f}',
                'action': 'Consider increasing Swiss holdings to reduce foreign tax impact',
                'estimated_amount': f'Potential annual savings: CHF {withholding_tax * 0.3:.0f}',
                'timestamp': datetime.now().isoformat()
            })
        
        # Domestic vs foreign balance
        domestic_pct = tax_analysis.get('domestic_percentage', 0)
        if domestic_pct < 50:
            alerts.append({
                'type': 'tax_optimization',
                'priority': 'low',
                'title': 'Low Swiss Holdings for Tax Efficiency',
                'message': f'Only {domestic_pct:.1f}% in Swiss securities. Swiss holdings have tax advantages',
                'action': 'Consider increasing CHSPI or other Swiss ETFs',
                'estimated_amount': f'Target: 60-70% Swiss allocation',
                'timestamp': datetime.now().isoformat()
            })
        
        # Year-end tax planning (Q4 alert)
        current_month = datetime.now().month
        if current_month >= 10:  # Q4
            alerts.append({
                'type': 'tax_optimization',
                'priority': 'medium',
                'title': 'Year-End Tax Planning',
                'message': 'Q4 is ideal time for tax optimization moves before year-end',
                'action': 'Review tax loss harvesting and rebalancing opportunities',
                'estimated_amount': 'Potential tax savings available',
                'timestamp': datetime.now().isoformat()
            })
    
    except Exception as e:
        logger.error(f"Error generating tax alerts: {e}")
    
    return alerts

def generate_market_movement_alerts(performance_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate alerts for significant market movements"""
    alerts = []
    
    try:
        attribution_data = performance_data.get('attribution_data', [])
        
        # Significant winners/losers
        for position in attribution_data:
            try:
                position_return = float(position.get('position_return', 0))
                contribution = float(position.get('contribution', 0))
            except (ValueError, TypeError):
                continue
                
            symbol = position.get('symbol', '')
            
            if position_return > 15:  # Strong performer
                alerts.append({
                    'type': 'market_movement',
                    'priority': 'low',
                    'title': f'{symbol} Strong Performance',
                    'message': f'{symbol} is up {position_return:.1f}%, contributing CHF {contribution:.0f} to returns',
                    'action': 'Monitor for potential profit-taking or rebalancing',
                    'estimated_amount': f'CHF {contribution:.0f} contribution',
                    'timestamp': datetime.now().isoformat()
                })
            elif position_return < -15:  # Significant decline
                alerts.append({
                    'type': 'market_movement',
                    'priority': 'medium',
                    'title': f'{symbol} Significant Decline',
                    'message': f'{symbol} is down {abs(position_return):.1f}%, impacting portfolio by CHF {contribution:.0f}',
                    'action': 'Consider if this represents a buying opportunity or need to reassess',
                    'estimated_amount': f'CHF {abs(contribution):.0f} impact',
                    'timestamp': datetime.now().isoformat()
                })
        
        # Overall portfolio performance alert
        try:
            total_return = float(performance_data.get('total_return', 0))
        except (ValueError, TypeError):
            total_return = 0.0
            
        if total_return < -1000:
            alerts.append({
                'type': 'market_movement',
                'priority': 'medium',
                'title': 'Portfolio Decline Alert',
                'message': f'Portfolio is down CHF {abs(total_return):.0f} recently',
                'action': 'Stay disciplined - market volatility is normal. Consider if rebalancing is needed',
                'estimated_amount': f'CHF {abs(total_return):.0f} unrealized loss',
                'timestamp': datetime.now().isoformat()
            })
        elif total_return > 1000:
            alerts.append({
                'type': 'market_movement',
                'priority': 'low',
                'title': 'Portfolio Growth Alert',
                'message': f'Portfolio has gained CHF {total_return:.0f} recently!',
                'action': 'Great progress! Consider if any rebalancing is needed',
                'estimated_amount': f'CHF {total_return:.0f} unrealized gain',
                'timestamp': datetime.now().isoformat()
            })
    
    except Exception as e:
        logger.error(f"Error generating market movement alerts: {e}")
    
    return alerts

def generate_swiss_regulatory_alerts() -> List[Dict[str, Any]]:
    """Generate alerts for Swiss regulatory changes and opportunities"""
    alerts = []
    
    try:
        current_date = datetime.now()
        
        # Pillar 3a contribution reminder
        if current_date.month == 12:
            alerts.append({
                'type': 'swiss_regulatory',
                'priority': 'high',
                'title': 'Pillar 3a Contribution Deadline',
                'message': 'December 31st deadline for maximum Pillar 3a contributions (CHF 7,056 for 2025)',
                'action': 'Maximize your tax-deductible retirement contributions before year-end',
                'estimated_amount': 'CHF 7,056 maximum contribution',
                'timestamp': datetime.now().isoformat()
            })
        
        # Swiss tax law updates
        alerts.append({
            'type': 'swiss_regulatory',
            'priority': 'low',
            'title': 'Swiss Investment Tax Updates',
            'message': 'Stay informed about Swiss withholding tax treaties and FATCA compliance',
            'action': 'Review your international holdings for tax efficiency',
            'estimated_amount': 'Potential tax savings available',
            'timestamp': datetime.now().isoformat()
        })
        
        # SIX Swiss Exchange updates
        if current_date.month % 3 == 0:  # Quarterly
            alerts.append({
                'type': 'swiss_regulatory',
                'priority': 'low',
                'title': 'Swiss Market Update',
                'message': 'Review quarterly Swiss market performance and new ETF offerings',
                'action': 'Consider if new Swiss investment products fit your strategy',
                'estimated_amount': 'Portfolio optimization opportunity',
                'timestamp': datetime.now().isoformat()
            })
    
    except Exception as e:
        logger.error(f"Error generating Swiss regulatory alerts: {e}")
    
    return alerts

def get_goal_progress_data(portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate comprehensive financial goal tracking with Swiss context"""
    try:
        current_portfolio_value = portfolio_data.get('total_value', 0)
        
        # Load goals from configuration file
        # This will need valid path resolution
        goals_file = Path(__file__).parent.parent.parent / 'financial_goals.json'
        
        if goals_file.exists():
            with open(goals_file, 'r', encoding='utf-8') as f:
                goals_config = json.load(f)
                
            # Extract user profile
            profile = goals_config.get('user_profile', {})
            monthly_investment = profile.get('monthly_investment_total', 888)
            ibkr_monthly = profile.get('ibkr_monthly_allocation', 300)
            current_age = profile.get('current_age', 35)
            retirement_age = profile.get('retirement_age', 65)
            
            # Extract projections settings
            projections = goals_config.get('projections', {})
            estimated_annual_return = projections.get('default_return_assumption', 0.06)
            
            # Default empty goals
            goals = {}
            configured_goals = {}
            for goal_key, goal_data in goals_config.get('goals', {}).items():
                if goal_data.get('enabled', True):
                    configured_goals[goal_key] = goal_data.copy()
                    
                    # Calculate current value
                    calc_method = goal_data.get('calculation_method', 'portfolio_value')
                    
                    if calc_method == 'cash_based':
                        try:
                            cash_val = float(portfolio_data.get('cash', 0))
                        except (ValueError, TypeError):
                            cash_val = 0.0
                        configured_goals[goal_key]['current'] = min(
                            cash_val * 3, 
                            goal_data.get('target', 0)
                        )
                    elif calc_method == 'annual_contributions':
                        months_elapsed = datetime.now().month
                        configured_goals[goal_key]['current'] = monthly_investment * months_elapsed
                    elif calc_method == 'pillar_3a':
                        configured_goals[goal_key]['current'] = 0  # Placeholder
                    else:
                        configured_goals[goal_key]['current'] = current_portfolio_value
            
            goals = configured_goals
            
        else:
            # Fallback defaults
            logger.warning(f"Goals configuration file not found: {goals_file}. Using defaults.")
            monthly_investment = 888
            ibkr_monthly = 300
            current_age = 35
            retirement_age = 65
            estimated_annual_return = 0.06
            
            goals = {
                'retirement_savings': {
                    'title': 'Retirement Savings Target',
                    'target': 500000,
                    'current': current_portfolio_value,
                    'priority': 'High',
                    'timeline': f'{retirement_age - current_age} years',
                    'description': f'Accumulate CHF 500,000 by age {retirement_age}'
                }
            }
        
        years_to_retirement = retirement_age - current_age
        
        # Calculate progress percentages and projections
        for goal_key, goal in goals.items():
            try:
                current_val = float(goal.get('current', 0))
                target_val = float(goal.get('target', 1))  # avoid div by zero
                target_val = target_val if target_val > 0 else 1.0
            except (ValueError, TypeError):
                current_val = 0.0
                target_val = 1.0
            
            goal['progress'] = min((current_val / target_val) * 100, 100)
            goal['remaining'] = max(target_val - current_val, 0)
            
            if goal['remaining'] > 0 and monthly_investment > 0:
                calc_method = goal.get('calculation_method', 'portfolio_value')
                
                if calc_method == 'cash_based' or goal_key == 'emergency_fund':
                    months_to_goal = goal['remaining'] / (monthly_investment * 0.1)
                elif calc_method == 'annual_contributions' or goal_key == 'annual_investment_target':
                    remaining_months = 12 - datetime.now().month
                    months_to_goal = remaining_months
                else:
                    months_to_goal = calculate_investment_timeline(
                        current_val, 
                        target_val, 
                        monthly_investment, 
                        estimated_annual_return
                    )
                
                goal['projected_completion'] = (datetime.now() + timedelta(days=float(months_to_goal) * 30.44)).strftime('%B %Y')
            else:
                goal['projected_completion'] = 'Achieved' if goal['progress'] >= 100 else 'On track'
        
        # Swiss retirement planning context
        pillar_breakdown = {
            'pillar_1': {
                'title': 'AHV (1st Pillar)',
                'estimated_monthly': 2500,
                'description': 'State pension - automatic deductions'
            },
            'pillar_2': {
                'title': 'Occupational Pension (2nd Pillar)',
                'estimated_monthly': 3000,
                'description': 'Employer pension fund contributions'
            },
            'pillar_3a': {
                'title': '3a Tax-Advantaged Savings',
                'current_annual_limit': 7056,
                'description': 'Tax-deductible retirement savings (Viac allocation)'
            },
            'pillar_3b': {
                'title': '3b Free Investment (IBKR)',
                'monthly_allocation': ibkr_monthly,
                'description': 'Flexible investment strategy via Interactive Brokers'
            }
        }
        
        return {
            'goals': goals,
            'pillar_system': pillar_breakdown,
            'monthly_breakdown': {
                'total_investment': monthly_investment,
                'viac_3a': 350,
                'ubs_savings': 238,
                'ibkr_investment': 300
            },
            'projections': calculate_retirement_projections(
                current_portfolio_value, 
                monthly_investment, 
                years_to_retirement
            )
        }
        
    except Exception as e:
        logger.error(f"Error calculating goal progress: {e}")
        return {
            'goals': {},
            'error': str(e)
        }

def calculate_investment_timeline(current: float, target: float, monthly: float, annual_return: float) -> float:
    """Calculate months needed to reach investment target with compound growth"""
    if monthly <= 0:
        return float('inf')
    
    monthly_rate = annual_return / 12
    
    if monthly_rate == 0:
        return (target - current) / monthly
    
    # Iterative solution (simplified limit)
    for months in range(1, 600):  # Max 50 years
        fv = monthly * (((1 + monthly_rate) ** months - 1) / monthly_rate) + current * ((1 + monthly_rate) ** months)
        if fv >= target:
            return months
    
    return 600

def calculate_retirement_projections(current: float, monthly: float, years: int) -> Dict[str, Any]:
    """Calculate retirement savings projections with different scenarios"""
    scenarios = {}
    
    for scenario_name, annual_return in [('conservative', 0.05), ('balanced', 0.07), ('growth', 0.09)]:
        monthly_rate = annual_return / 12
        months = years * 12
        
        if monthly_rate == 0:
            projected_value = current + (monthly * months)
        else:
            projected_value = (
                monthly * (((1 + monthly_rate) ** months - 1) / monthly_rate) + 
                current * ((1 + monthly_rate) ** months)
            )
        
        scenarios[scenario_name] = {
            'projected_value': int(projected_value),
            'annual_return': f"{annual_return*100:.0f}%",
            'total_contributions': int(monthly * months),
            'growth': int(projected_value - current - (monthly * months))
        }
    
    return scenarios
