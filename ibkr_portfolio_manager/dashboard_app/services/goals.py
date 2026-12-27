
"""
Financial Goals Service
"""

import logging
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any

logger = logging.getLogger(__name__)

def calculate_investment_timeline(current: float, target: float, monthly: float, annual_return: float) -> float:
    """Calculate months needed to reach investment target with compound growth"""
    if monthly <= 0:
        return float('inf')
    
    # Using future value of annuity formula
    # FV = PMT * [((1 + r)^n - 1) / r] + PV * (1 + r)^n
    # Solve for n (months)
    monthly_rate = annual_return / 12
    
    if monthly_rate == 0:
        # Simple case without compound interest
        return (target - current) / monthly
    
    # Iterative solution (simplified)
    # Start with simplified estimate to speed up
    months = 0
    while months < 600: # Max 50 years check
        fv = monthly * (((1 + monthly_rate) ** months - 1) / monthly_rate) + current * ((1 + monthly_rate) ** months)
        if fv >= target:
            return months
        months += 1
    
    return 600  # Default to 50 years if not achievable

def calculate_retirement_projections(current: float, monthly: float, years: int) -> Dict[str, Any]:
    """Calculate retirement savings projections with different scenarios"""
    scenarios = {}
    
    for scenario_name, annual_return in [('conservative', 0.05), ('balanced', 0.07), ('growth', 0.09)]:
        monthly_rate = annual_return / 12
        months = years * 12
        
        # Future value calculation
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

def get_goal_progress_data(portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Generate comprehensive financial goal tracking with Swiss context"""
    try:
        current_portfolio_value = portfolio_data.get('total_value', 0)
        
        # Load goals from configuration file
        # Assuming financial_goals.json is in the project root (parent of services dir -> app -> manager)
        # Note: Adjust path based on deployment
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
            monthly_expenses = profile.get('monthly_expenses', 3333)
            
            # Extract projections settings
            projections = goals_config.get('projections', {})
            estimated_annual_return = projections.get('default_return_assumption', 0.06)
            
            # Load goals from config and filter enabled ones
            configured_goals = {}
            for goal_key, goal_data in goals_config.get('goals', {}).items():
                if goal_data.get('enabled', True):  # Only include enabled goals
                    configured_goals[goal_key] = goal_data.copy()
                    
                    # Calculate current value based on calculation method
                    calc_method = goal_data.get('calculation_method', 'portfolio_value')
                    
                    if calc_method == 'cash_based':
                        # Emergency fund based on cash position
                        configured_goals[goal_key]['current'] = min(
                            portfolio_data.get('cash', 0) * 3, 
                            goal_data['target']
                        )
                    elif calc_method == 'annual_contributions':
                        # Annual investment target based on months elapsed
                        months_elapsed = datetime.now().month
                        configured_goals[goal_key]['current'] = monthly_investment * months_elapsed
                    elif calc_method == 'pillar_3a':
                        # Pillar 3a tracking (would need separate tracking)
                        configured_goals[goal_key]['current'] = 0  # Placeholder
                    else:  # portfolio_value or default
                        configured_goals[goal_key]['current'] = current_portfolio_value
            
            goals = configured_goals
            
        else:
            # Fallback to hardcoded goals if file doesn't exist
            logger.warning(f"Goals configuration file not found: {goals_file}. Using defaults.")
            monthly_investment = 888
            ibkr_monthly = 300
            current_age = 35
            retirement_age = 65
            estimated_annual_return = 0.06
            
            goals = {
                'emergency_fund': {
                    'title': 'Emergency Fund (6 Months)',
                    'target': 20000,  # CHF 20k for 6 months expenses
                    'current': min(portfolio_data.get('cash', 0) * 3, 20000),  # Estimate from cash position
                    'priority': 'High',
                    'timeline': 'Next 12 months',
                    'description': 'Maintain liquid emergency fund covering 6 months of living expenses'
                },
                'investment_milestone_10k': {
                    'title': 'First Investment Milestone',
                    'target': 10000,
                    'current': current_portfolio_value,
                    'priority': 'Medium',
                    'timeline': 'Next 6-12 months',
                    'description': 'Reach CHF 10,000 in total investment portfolio'
                },
                'investment_milestone_50k': {
                    'title': 'Major Investment Milestone',
                    'target': 50000,
                    'current': current_portfolio_value,
                    'priority': 'Medium',
                    'timeline': '3-5 years',
                    'description': 'Build substantial CHF 50,000 investment portfolio'
                },
                'retirement_savings': {
                    'title': 'Retirement Savings Target',
                    'target': 500000,  # Conservative CHF 500k retirement goal
                    'current': current_portfolio_value,
                    'priority': 'High',
                    'timeline': f'{retirement_age - current_age} years',
                    'description': f'Accumulate CHF 500,000 by age {retirement_age} through systematic investing'
                },
                'annual_investment_target': {
                    'title': 'Annual Investment Target',
                    'target': 10656,  # CHF 888 * 12 months
                    'current': portfolio_data.get('annual_invested', monthly_investment * 9),  # Estimate based on current month
                    'priority': 'High',
                    'timeline': 'End of 2025',
                    'description': 'Maintain CHF 888 monthly systematic investment (Viac + UBS + IBKR)'
                }
            }
        
        years_to_retirement = retirement_age - current_age
        
        # Calculate progress percentages and projections
        for goal_key, goal in goals.items():
            goal['progress'] = min((goal['current'] / goal['target']) * 100, 100)
            goal['remaining'] = max(goal['target'] - goal['current'], 0)
            
            # Project completion timeline based on current savings rate
            if goal['remaining'] > 0 and monthly_investment > 0:
                # Use calculation method from goal config if available
                calc_method = goal.get('calculation_method', 'portfolio_value')
                
                if calc_method == 'cash_based' or goal_key == 'emergency_fund':
                    # Emergency fund built from cash/bonds
                    months_to_goal = goal['remaining'] / (monthly_investment * 0.1)  # 10% to emergency fund
                elif calc_method == 'annual_contributions' or goal_key == 'annual_investment_target':
                    # Annual target based on remaining months in year
                    remaining_months = 12 - datetime.now().month
                    months_to_goal = remaining_months
                else:
                    # Investment goals based on portfolio growth + contributions
                    months_to_goal = calculate_investment_timeline(
                        goal['current'], 
                        goal['target'], 
                        monthly_investment, 
                        estimated_annual_return
                    )
                
                goal['projected_completion'] = (datetime.now() + timedelta(days=months_to_goal * 30.44)).strftime('%B %Y')
            else:
                goal['projected_completion'] = 'Achieved' if goal['progress'] >= 100 else 'On track'
        
        # Swiss retirement planning context
        pillar_breakdown = {
            'pillar_1': {
                'title': 'AHV (1st Pillar)',
                'estimated_monthly': 2500,  # CHF estimate at retirement
                'description': 'State pension - automatic deductions from salary'
            },
            'pillar_2': {
                'title': 'Occupational Pension (2nd Pillar)',
                'estimated_monthly': 3000,  # CHF estimate based on salary
                'description': 'Employer pension fund contributions'
            },
            'pillar_3a': {
                'title': '3a Tax-Advantaged Savings',
                'current_annual_limit': 7056,  # 2025 limit for employees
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
                'viac_3a': 350,  # CHF
                'ubs_savings': 238,  # CHF  
                'ibkr_investment': 300  # CHF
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
