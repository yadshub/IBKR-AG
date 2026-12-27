
"""
Portfolio Scenario Analysis and Stress Testing Service
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

def calculate_scenario_impact(current_portfolio: Dict[str, Any], proposed_changes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate the impact of proposed portfolio changes
    
    Args:
        current_portfolio: Current portfolio holdings and allocation
        proposed_changes: List of proposed trades with action, symbol, amount/shares
        
    Returns:
        Comprehensive impact analysis including allocation changes, costs, tax impact
    """
    try:
        # Initialize analysis results
        impact_analysis = {
            'current_value': current_portfolio.get('total_portfolio_chf', 0),
            'new_value': 0,
            'allocation_changes': {},
            'sector_changes': {},
            'risk_score_change': 0,
            'transaction_costs': 0,
            'tax_impact': 0,
            'warnings': []
        }
        
        # Clone current holdings
        holdings = {h['symbol']: h.copy() for h in current_portfolio.get('holdings', [])}
        current_value = impact_analysis['current_value']
        
        # Swiss broker transaction costs (0.1% typical)
        TRANSACTION_COST_PCT = 0.001
        STAMP_DUTY_PCT = 0.0015  # Swiss stamp duty
        
        # Process each proposed change
        total_trade_value = 0
        for change in proposed_changes:
            action = change.get('action', '').lower()
            symbol = change.get('symbol', '')
            amount_chf = change.get('amount_chf', 0)
            shares = change.get('shares', 0)
            
            if action == 'buy':
                # Add new position or increase existing
                trade_value = amount_chf
                total_trade_value += trade_value
                
                if symbol in holdings:
                    holdings[symbol]['value_chf'] += amount_chf
                else:
                    holdings[symbol] = {
                        'symbol': symbol,
                        'value_chf': amount_chf,
                        'name': symbol,  # Would lookup real name
                        'percentage': 0  # Recalculated below
                    }
                    
            elif action == 'sell':
                trade_value = holdings.get(symbol, {}).get('value_chf', 0) * (shares / 100)  # Simplified
                total_trade_value += trade_value
                
                if symbol in holdings:
                    holdings[symbol]['value_chf'] -= trade_value
                    if holdings[symbol]['value_chf'] <= 0:
                        del holdings[symbol]
                        
        # Calculate transaction costs
        impact_analysis['transaction_costs'] = total_trade_value * (TRANSACTION_COST_PCT + STAMP_DUTY_PCT)
        
        # Recalculate portfolio value and percentages
        new_value = sum(h['value_chf'] for h in holdings.values())
        impact_analysis['new_value'] = new_value - impact_analysis['transaction_costs']
        
        for symbol, holding in holdings.items():
            holding['percentage'] = (holding['value_chf'] / new_value * 100) if new_value > 0 else 0
            
        # Calculate allocation changes
        current_allocation = {h['symbol']: h['percentage'] for h in current_portfolio.get('holdings', [])}
        new_allocation = {symbol: h['percentage'] for symbol, h in holdings.items()}
        
        for symbol in set(list(current_allocation.keys()) + list(new_allocation.keys())):
            current_pct = current_allocation.get(symbol, 0)
            new_pct = new_allocation.get(symbol, 0)
            if abs(new_pct - current_pct) > 0.1:  # Only show meaningful changes
                impact_analysis['allocation_changes'][symbol] = {
                    'current': round(current_pct, 2),
                    'new': round(new_pct, 2),
                    'change': round(new_pct - current_pct, 2)
                }
        
        # Calculate tax impact (simplified - capital gains at 0% for Swiss residents on most holdings)
        # Swiss withholding tax on foreign dividends
        foreign_holdings_increase = sum(
            h['value_chf'] for h in holdings.values() 
            if not h['symbol'].endswith('.SW')
        ) - sum(
            h['value_chf'] for h in current_portfolio.get('holdings', [])
            if not h['symbol'].endswith('.SW')
        )
        
        if foreign_holdings_increase > 0:
            # Estimate annual dividend impact with 35% withholding tax
            impact_analysis['tax_impact'] = foreign_holdings_increase * 0.03 * 0.35  # 3% dividend yield assumption
            impact_analysis['warnings'].append(
                f"Increased foreign holdings may result in higher withholding tax: ~CHF {impact_analysis['tax_impact']:.0f}/year"
            )
        
        # Risk score estimation (simplified)
        # Check concentration risk
        max_position = max((h['percentage'] for h in holdings.values()), default=0)
        if max_position > 30:
            impact_analysis['warnings'].append(f"High concentration risk: {max_position:.1f}% in single position")
            impact_analysis['risk_score_change'] = 5
        elif max_position < 20:
            impact_analysis['risk_score_change'] = -3  # Improved diversification
            
        impact_analysis['new_holdings'] = list(holdings.values())
        
        return impact_analysis
        
    except Exception as e:
        logger.error(f"Error calculating scenario impact: {e}")
        return {
            'error': str(e),
            'current_value': 0,
            'new_value': 0
        }


def stress_test_portfolio(portfolio_data: Dict[str, Any], stress_scenarios: List[str]) -> Dict[str, Any]:
    """
    Stress test portfolio under various market conditions
    
    Args:
        portfolio_data: Current portfolio holdings and allocation
        stress_scenarios: List of scenario names to test
        
    Returns:
        Results for each stress scenario with projected values and resilience scores
    """
    try:
        current_value = portfolio_data.get('total_portfolio_chf', 0)
        holdings = portfolio_data.get('holdings', [])
        
        # Define stress scenario parameters
        scenarios = {
            'market_crash_10': {
                'name': 'Market Crash -10%',
                'equity_impact': -0.10,
                'bond_impact': -0.02,
                'chf_impact': 0.05,
                'description': 'Broad market downturn of 10%'
            },
            'market_crash_20': {
                'name': 'Market Crash -20%',
                'equity_impact': -0.20,
                'bond_impact': -0.05,
                'chf_impact': 0.10,
                'description': 'Severe market downturn of 20%'
            },
            'market_crash_30': {
                'name': 'Market Crash -30%',
                'equity_impact': -0.30,
                'bond_impact': -0.08,
                'chf_impact': 0.15,
                'description': 'Extreme market crash of 30%'
            },
            'chf_appreciation_10': {
                'name': 'CHF Strength +10%',
                'equity_impact': -0.05,
                'bond_impact': 0.02,
                'chf_impact': 0.10,
                'description': 'Swiss Franc appreciates 10% vs foreign currencies'
            },
            'chf_appreciation_15': {
                'name': 'CHF Strength +15%',
                'equity_impact': -0.08,
                'bond_impact': 0.03,
                'chf_impact': 0.15,
                'description': 'Swiss Franc appreciates 15% vs foreign currencies'
            },
            'tech_downturn': {
                'name': 'Tech Sector Crash',
                'equity_impact': -0.15,
                'bond_impact': 0.01,
                'chf_impact': 0.03,
                'sector_impacts': {'Technology': -0.35, 'Healthcare': -0.05, 'Financials': -0.10},
                'description': 'Technology sector specific downturn'
            },
            'healthcare_crisis': {
                'name': 'Healthcare Crisis',
                'equity_impact': -0.10,
                'bond_impact': 0.01,
                'chf_impact': 0.02,
                'sector_impacts': {'Healthcare': -0.30, 'Financials': -0.05},
                'description': 'Healthcare sector regulatory crisis'
            },
            'inflation_shock': {
                'name': 'Inflation Shock',
                'equity_impact': -0.12,
                'bond_impact': -0.15,
                'chf_impact': -0.05,
                'description': 'Sudden high inflation environment'
            },
            'swiss_recession': {
                'name': 'Swiss Recession',
                'equity_impact': -0.15,
                'bond_impact': -0.03,
                'chf_impact': -0.08,
                'description': 'Swiss-specific economic recession'
            },
            'snb_policy_shock': {
                'name': 'SNB Policy Shock',
                'equity_impact': -0.08,
                'bond_impact': -0.10,
                'chf_impact': 0.12,
                'description': 'Unexpected Swiss National Bank policy change'
            }
        }
        
        results = []
        
        for scenario_name in stress_scenarios:
            if scenario_name not in scenarios:
                continue
                
            scenario = scenarios[scenario_name]
            projected_value = 0
            
            # Apply scenario impacts to each holding
            for holding in holdings:
                holding_value = holding.get('value_chf', 0)
                symbol = holding.get('symbol', '')
                
                # Determine impact based on asset type
                if symbol.endswith('.SW'):
                    # Swiss holdings - apply equity impact + CHF benefit
                    impact = scenario['equity_impact'] + (scenario['chf_impact'] * 0.5)
                else:
                    # Foreign holdings - full equity impact + full CHF impact
                    impact = scenario['equity_impact'] + scenario['chf_impact']
                
                # Apply sector-specific impacts if defined
                sector_impacts = scenario.get('sector_impacts', {})
                for sector, sector_impact in sector_impacts.items():
                    if sector.lower() in holding.get('name', '').lower():
                        impact = sector_impact
                        break
                
                projected_value += holding_value * (1 + impact)
            
            # Calculate metrics
            drawdown = ((projected_value - current_value) / current_value * 100) if current_value > 0 else 0
            
            # Resilience score (0-100, higher is better)
            # Based on how well portfolio holds up compared to scenario severity
            expected_loss_pct = abs(scenario['equity_impact'] * 100)
            actual_loss_pct = abs(drawdown)
            resilience_score = max(0, min(100, 100 - (actual_loss_pct / expected_loss_pct) * 50))
            
            # Recovery time estimation (simplified)
            recovery_months = abs(drawdown) * 2 if drawdown < 0 else 0
            
            results.append({
                'scenario': scenario_name,
                'name': scenario['name'],
                'description': scenario['description'],
                'current_value_chf': round(current_value, 2),
                'projected_value_chf': round(projected_value, 2),
                'drawdown_chf': round(projected_value - current_value, 2),
                'drawdown_pct': round(drawdown, 2),
                'resilience_score': round(resilience_score, 1),
                'estimated_recovery_months': round(recovery_months, 0),
                'severity': 'High' if abs(drawdown) > 15 else 'Medium' if abs(drawdown) > 8 else 'Low'
            })
        
        # Summary statistics
        avg_drawdown = sum(r['drawdown_pct'] for r in results) / len(results) if results else 0
        worst_case = min(results, key=lambda x: x['projected_value_chf']) if results else None
        best_case = max(results, key=lambda x: x['projected_value_chf']) if results else None
        avg_resilience = sum(r['resilience_score'] for r in results) / len(results) if results else 0
        
        return {
            'results': results,
            'summary': {
                'average_drawdown_pct': round(avg_drawdown, 2),
                'worst_case_scenario': worst_case['name'] if worst_case else None,
                'worst_case_value_chf': worst_case['projected_value_chf'] if worst_case else 0,
                'best_case_scenario': best_case['name'] if best_case else None,
                'best_case_value_chf': best_case['projected_value_chf'] if best_case else 0,
                'average_resilience_score': round(avg_resilience, 1),
                'portfolio_robustness': 'Strong' if avg_resilience > 70 else 'Moderate' if avg_resilience > 50 else 'Weak'
            },
            'tested_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in stress testing: {e}")
        return {
            'error': str(e),
            'results': [],
            'summary': {}
        }


def simulate_rebalancing(current_portfolio: Dict[str, Any], target_allocation: Dict[str, float]) -> Dict[str, Any]:
    """
    Simulate portfolio rebalancing to target allocation
    
    Args:
        current_portfolio: Current portfolio holdings
        target_allocation: Target allocation percentages by symbol or category
        
    Returns:
        Detailed rebalancing plan with exact orders and costs
    """
    try:
        current_value = current_portfolio.get('total_portfolio_chf', 0)
        holdings = {h['symbol']: h for h in current_portfolio.get('holdings', [])}
        
        # Transaction costs
        TRANSACTION_COST_PCT = 0.001
        STAMP_DUTY_PCT = 0.0015
        MIN_TRADE_SIZE = 100  # Minimum trade size in CHF
        
        rebalancing_plan = {
            'orders': [],
            'summary': {},
            'costs': {},
            'warnings': []
        }
        
        # Calculate target values
        target_values = {}
        for symbol, target_pct in target_allocation.items():
            target_values[symbol] = current_value * (target_pct / 100)
        
        # Generate orders
        total_buys = 0
        total_sells = 0
        
        for symbol, target_value in target_values.items():
            current_holding = holdings.get(symbol, {})
            current_value_symbol = current_holding.get('value_chf', 0)
            
            difference = target_value - current_value_symbol
            
            if abs(difference) < MIN_TRADE_SIZE:
                continue  # Skip small adjustments
            
            if difference > 0:
                # Need to buy
                order = {
                    'action': 'BUY',
                    'symbol': symbol,
                    'amount_chf': round(difference, 2),
                    'current_value': round(current_value_symbol, 2),
                    'target_value': round(target_value, 2),
                    'transaction_cost': round(difference * (TRANSACTION_COST_PCT + STAMP_DUTY_PCT), 2)
                }
                rebalancing_plan['orders'].append(order)
                total_buys += difference
                
            elif difference < 0:
                # Need to sell
                order = {
                    'action': 'SELL',
                    'symbol': symbol,
                    'amount_chf': round(abs(difference), 2),
                    'current_value': round(current_value_symbol, 2),
                    'target_value': round(target_value, 2),
                    'transaction_cost': round(abs(difference) * (TRANSACTION_COST_PCT + STAMP_DUTY_PCT), 2)
                }
                rebalancing_plan['orders'].append(order)
                total_sells += abs(difference)
        
        # Calculate total costs
        total_transaction_cost = sum(order['transaction_cost'] for order in rebalancing_plan['orders'])
        
        # Tax impact (simplified)
        # Swiss residents generally don't pay capital gains tax on portfolio investments
        # But may face withholding tax on foreign dividends
        tax_impact = 0
        
        rebalancing_plan['costs'] = {
            'transaction_costs_chf': round(total_transaction_cost, 2),
            'stamp_duty_chf': round(total_transaction_cost * (STAMP_DUTY_PCT / (TRANSACTION_COST_PCT + STAMP_DUTY_PCT)), 2),
            'broker_fees_chf': round(total_transaction_cost * (TRANSACTION_COST_PCT / (TRANSACTION_COST_PCT + STAMP_DUTY_PCT)), 2),
            'tax_impact_chf': round(tax_impact, 2),
            'total_cost_chf': round(total_transaction_cost + tax_impact, 2)
        }
        
        rebalancing_plan['summary'] = {
            'total_orders': len(rebalancing_plan['orders']),
            'buy_orders': sum(1 for o in rebalancing_plan['orders'] if o['action'] == 'BUY'),
            'sell_orders': sum(1 for o in rebalancing_plan['orders'] if o['action'] == 'SELL'),
            'total_buys_chf': round(total_buys, 2),
            'total_sells_chf': round(total_sells, 2),
            'net_investment_chf': round(total_buys - total_sells, 2),
            'execution_strategy': 'sequential' if len(rebalancing_plan['orders']) > 5 else 'batch',
            'estimated_time_minutes': len(rebalancing_plan['orders']) * 2
        }
        
        # Warnings
        if total_buys > total_sells + 1000:
            rebalancing_plan['warnings'].append(f"Requires additional CHF {total_buys - total_sells:.0f} cash investment")
        if len(rebalancing_plan['orders']) > 10:
            rebalancing_plan['warnings'].append("Large number of orders may take time to execute")
            
        return rebalancing_plan
        
    except Exception as e:
        logger.error(f"Error simulating rebalancing: {e}")
        return {
            'error': str(e),
            'orders': [],
            'summary': {},
            'costs': {}
        }
