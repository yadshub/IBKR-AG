
"""
Intelligent Portfolio Alerts Service
"""

import logging
from typing import Dict, List, Any
from datetime import datetime

from .analytics import get_portfolio_sector_analysis, get_performance_attribution, get_swiss_tax_optimization

logger = logging.getLogger(__name__)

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
                    alerts.append({
                        'type': 'rebalancing',
                        'priority': 'medium' if shortage > 10 else 'low',
                        'title': f'{sector} Under-allocated',
                        'message': f'{sector} is {current_percentage:.1f}% of portfolio, below target range of {target_range[0]}-{target_range[1]}%',
                        'action': f'Consider increasing allocation by ~{shortage:.1f}%',
                        'estimated_amount': f'CHF {(shortage / 100) * portfolio_data.get("account", {}).get("total_value", 0):.0f}',
                        'timestamp': datetime.now().isoformat()
                    })
                elif current_percentage > target_range[1]:
                    # Over-allocated
                    excess = current_percentage - target_pct
                    alerts.append({
                        'type': 'rebalancing',
                        'priority': 'medium' if excess > 10 else 'low',
                        'title': f'{sector} Over-allocated',
                        'message': f'{sector} is {current_percentage:.1f}% of portfolio, above target range of {target_range[0]}-{target_range[1]}%',
                        'action': f'Consider reducing allocation by ~{excess:.1f}%',
                        'estimated_amount': f'CHF {(excess / 100) * portfolio_data.get("account", {}).get("total_value", 0):.0f}',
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
        current_value = portfolio_data.get('account', {}).get('total_value', 0)
        
        if isinstance(goals, dict):
            goals_list = goals.values()
        elif isinstance(goals, list):
            goals_list = goals
        else:
            goals_list = []
            
        for goal in goals_list:
            goal_name = goal.get('title', '')
            target = goal.get('target', 0)
            current_progress = goal.get('current', 0)
            progress_percentage = (current_progress / target) * 100 if target > 0 else 0
            
            # Milestone achievements
            if progress_percentage >= 90 and progress_percentage < 95:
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
            position_return = position.get('position_return', 0)
            symbol = position.get('symbol', '')
            contribution = position.get('contribution', 0)
            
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
        total_return = performance_data.get('total_return', 0)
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
        
        # Swiss tax law updates (example - would be updated with real changes)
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

def get_portfolio_alerts(portfolio_data: Dict[str, Any], goals_data: Dict[str, Any] = None) -> Dict[str, Any]:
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
        all_alerts = (
            alerts['rebalancing_alerts'] + 
            alerts['goal_milestone_alerts'] + 
            alerts['tax_optimization_alerts'] + 
            alerts['market_movement_alerts'] + 
            alerts['swiss_regulatory_alerts']
        )
        
        alerts['total_alert_count'] = len(all_alerts)
        
        for alert in all_alerts:
            priority = alert.get('priority', 'low')
            alerts['priority_levels'][priority] += 1
        
        logger.info(f"Generated {alerts['total_alert_count']} portfolio alerts")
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
