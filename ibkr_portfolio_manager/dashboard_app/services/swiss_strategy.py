"""
Swiss Investment Strategy Module

Implements Swiss-focused investment strategy for a Swiss resident with B permit:
- 67% Swiss ETFs (primarily CHSPI)
- 33% individual Swiss stocks for learning
- CHF 300 monthly IBKR allocation
- Focus on Swiss market (SIX exchange)
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any
import logging
from config import get_config

logger = logging.getLogger(__name__)

class SwissInvestmentStrategy:
    """Swiss-focused investment strategy implementation"""
    
    def __init__(self):
        """Initialize Swiss strategy with configuration"""
        self.config = get_config()['swiss']
        self.target_etf_allocation = self.config['target_allocation']['etf_percentage']  # 67%
        self.target_stock_allocation = self.config['target_allocation']['stock_percentage']  # 33%
        self.monthly_investment = self.config['monthly_investment']['total_amount']  # CHF 300
        self.swiss_securities = self.config['swiss_securities']
        
        # Initialize risk limits if available in config
        self.risk_limits = self.config.get('swiss_risk_limits', {
            'max_single_stock_percentage': 0.15,
            'max_sector_concentration': 0.40,
            'min_diversification_stocks': 3
        })
        
    def calculate_current_allocation(self, portfolio_data: pd.DataFrame) -> Dict[str, float]:
        """
        Calculate current allocation between Swiss ETFs and individual stocks
        
        Args:
            portfolio_data: DataFrame with position data including symbols and market values
            
        Returns:
            Dict with current allocation percentages and values
        """
        try:
            if portfolio_data.empty:
                return {
                    'etf_percentage': 0.0,
                    'stock_percentage': 0.0,
                    'etf_value_chf': 0.0,
                    'stock_value_chf': 0.0,
                    'total_value_chf': 0.0
                }
            
            # Filter for Swiss securities only
            swiss_positions = portfolio_data[
                portfolio_data['symbol'].isin(self.swiss_securities['etfs'] + self.swiss_securities['individual_stocks'])
            ].copy()
            
            if swiss_positions.empty:
                logger.warning("No Swiss securities found in portfolio")
                return {
                    'etf_percentage': 0.0,
                    'stock_percentage': 0.0,
                    'etf_value_chf': 0.0,
                    'stock_value_chf': 0.0,
                    'total_value_chf': 0.0
                }
            
            # Calculate ETF and stock values
            etf_positions = swiss_positions[swiss_positions['symbol'].isin(self.swiss_securities['etfs'])]
            stock_positions = swiss_positions[swiss_positions['symbol'].isin(self.swiss_securities['individual_stocks'])]
            
            etf_value = etf_positions['market_value'].sum() if not etf_positions.empty else 0.0
            stock_value = stock_positions['market_value'].sum() if not stock_positions.empty else 0.0
            total_value = etf_value + stock_value
            
            if total_value == 0:
                return {
                    'etf_percentage': 0.0,
                    'stock_percentage': 0.0,
                    'etf_value_chf': 0.0,
                    'stock_value_chf': 0.0,
                    'total_value_chf': 0.0
                }
            
            return {
                'etf_percentage': (etf_value / total_value) * 100,
                'stock_percentage': (stock_value / total_value) * 100,
                'etf_value_chf': etf_value,
                'stock_value_chf': stock_value,
                'total_value_chf': total_value
            }
            
        except Exception as e:
            logger.error(f"Error calculating current allocation: {e}")
            return {
                'etf_percentage': 0.0,
                'stock_percentage': 0.0,
                'etf_value_chf': 0.0,
                'stock_value_chf': 0.0,
                'total_value_chf': 0.0
            }
    
    def calculate_allocation_drift(self, current_allocation: Dict[str, float]) -> Dict[str, Any]:
        """
        Calculate drift from target allocation and suggest rebalancing
        
        Args:
            current_allocation: Current allocation percentages
            
        Returns:
            Dict with drift analysis and rebalancing suggestions
        """
        etf_drift = current_allocation['etf_percentage'] - self.target_etf_allocation
        stock_drift = current_allocation['stock_percentage'] - self.target_stock_allocation
        
        # Calculate rebalancing needs (positive = buy, negative = sell)
        total_value = current_allocation['total_value_chf']
        
        if total_value > 0:
            target_etf_value = total_value * (self.target_etf_allocation / 100)
            target_stock_value = total_value * (self.target_stock_allocation / 100)
            
            etf_rebalance_chf = target_etf_value - current_allocation['etf_value_chf']
            stock_rebalance_chf = target_stock_value - current_allocation['stock_value_chf']
        else:
            etf_rebalance_chf = 0.0
            stock_rebalance_chf = 0.0
        
        # Determine if rebalancing is needed (threshold: 5%)
        rebalance_threshold = 5.0
        needs_rebalancing = abs(etf_drift) > rebalance_threshold or abs(stock_drift) > rebalance_threshold
        
        return {
            'etf_drift_percentage': etf_drift,
            'stock_drift_percentage': stock_drift,
            'etf_rebalance_chf': etf_rebalance_chf,
            'stock_rebalance_chf': stock_rebalance_chf,
            'needs_rebalancing': needs_rebalancing,
            'rebalance_threshold': rebalance_threshold,
            'drift_severity': 'high' if max(abs(etf_drift), abs(stock_drift)) > 10 else 'medium' if max(abs(etf_drift), abs(stock_drift)) > 5 else 'low'
        }
    
    def analyze_current_portfolio_status(self) -> Dict[str, Any]:
        """
        Analyze current portfolio based on config data
        """
        config = get_config()['swiss']
        current_portfolio = config.get('current_portfolio', {})
        
        if not current_portfolio:
            return {'status': 'no_portfolio_data'}
            
        total_value = current_portfolio['total_value_chf']
        positions = current_portfolio['positions']
        unrealized_pnl = current_portfolio['unrealized_pnl_chf']
        
        # Calculate current allocation
        etf_value = sum(pos['value_chf'] for pos in positions.values() 
                       if pos['target_category'] == 'swiss_etf')
        stock_value = sum(pos['value_chf'] for pos in positions.values() 
                         if pos['target_category'] == 'swiss_stock')
        
        current_etf_pct = etf_value / total_value if total_value > 0 else 0
        current_stock_pct = stock_value / total_value if total_value > 0 else 0
        
        # Check drift from targets
        target_etf_pct = self.target_etf_allocation
        target_stock_pct = self.target_stock_allocation
        
        etf_drift = current_etf_pct - target_etf_pct
        stock_drift = current_stock_pct - target_stock_pct
        
        # Generate next month investment plan
        next_month_plan = self.generate_next_month_investment_plan(
            current_etf_pct, current_stock_pct, total_value
        )
        
        return {
            'portfolio_summary': {
                'total_value_chf': total_value,
                'unrealized_pnl_chf': unrealized_pnl,
                'pnl_percentage': (unrealized_pnl / (total_value - unrealized_pnl)) * 100,
                'positions_count': len(positions)
            },
            'allocation_analysis': {
                'current_etf_percentage': current_etf_pct * 100,
                'current_stock_percentage': current_stock_pct * 100,
                'target_etf_percentage': target_etf_pct * 100,
                'target_stock_percentage': target_stock_pct * 100,
                'etf_drift': etf_drift * 100,
                'stock_drift': stock_drift * 100,
                'drift_status': 'acceptable' if abs(etf_drift) < 0.05 else 'needs_attention'
            },
            'next_month_investment': next_month_plan,
            'portfolio_health': self._assess_portfolio_health(positions, total_value),
            'timestamp': datetime.now().isoformat()
        }
    
    def generate_next_month_investment_plan(self, current_etf_pct: float, 
                                          current_stock_pct: float, 
                                          current_value: float) -> Dict[str, Any]:
        """
        Generate specific investment plan for next month (CHF 300)
        """
        monthly_budget = 300  # CHF
        target_etf_pct = self.target_etf_allocation
        target_stock_pct = self.target_stock_allocation
        
        # Calculate desired future allocation after CHF 300 investment
        future_total = current_value + monthly_budget
        desired_etf_value = future_total * target_etf_pct
        desired_stock_value = future_total * target_stock_pct
        
        current_etf_value = current_value * current_etf_pct
        current_stock_value = current_value * current_stock_pct
        
        # Calculate needed investment in each category
        needed_etf_investment = desired_etf_value - current_etf_value
        needed_stock_investment = desired_stock_value - current_stock_value
        
        # Adjust to monthly budget constraint
        total_needed = needed_etf_investment + needed_stock_investment
        
        if total_needed <= monthly_budget:
            etf_investment = needed_etf_investment
            stock_investment = needed_stock_investment
            strategy = 'rebalancing_to_target'
        else:
            # Proportional allocation if can't fully rebalance
            etf_proportion = needed_etf_investment / total_needed
            etf_investment = monthly_budget * etf_proportion
            stock_investment = monthly_budget * (1 - etf_proportion)
            strategy = 'gradual_rebalancing'
        
        return {
            'total_budget_chf': monthly_budget,
            'recommended_etf_investment_chf': max(0, etf_investment),
            'recommended_stock_investment_chf': max(0, stock_investment),
            'strategy': strategy,
            'primary_etf': 'CHSPI',  # Your current holding
            'stock_recommendations': self._get_next_stock_recommendations(current_value),
            'rationale': f"Current allocation: {current_etf_pct*100:.1f}% ETF, {current_stock_pct*100:.1f}% stocks"
        }
    
    def _get_next_stock_recommendations(self, current_value: float) -> List[Dict]:
        """Get recommendations for next Swiss stock purchases"""
        recommendations = []
        
        # Swiss stocks for learning and diversification
        swiss_stocks = [
            {'symbol': 'ROG', 'name': 'Roche', 'sector': 'Healthcare', 
             'rationale': 'Healthcare diversification, defensive characteristics'},
            {'symbol': 'NOVN', 'name': 'Novartis', 'sector': 'Pharmaceuticals',
             'rationale': 'Pharma sector, complements Nestlé consumer focus'},
            {'symbol': 'UBSG', 'name': 'UBS', 'sector': 'Financial Services',
             'rationale': 'Financial sector exposure, Swiss market leader'},
            {'symbol': 'ABBN', 'name': 'ABB', 'sector': 'Industrial Technology',
             'rationale': 'Industrial/tech exposure, global operations'},
        ]
        
        # Prioritize based on sector diversification
        for stock in swiss_stocks[:3]:  # Top 3 recommendations
            recommendations.append({
                'symbol': stock['symbol'],
                'company_name': stock['name'],
                'sector': stock['sector'],
                'recommended_allocation_chf': 50,  # Conservative CHF 50 per stock
                'rationale': stock['rationale'],
                'priority': 'high' if stock['symbol'] == 'ROG' else 'medium'
            })
        
        return recommendations

    def _assess_portfolio_health(self, positions: Dict, total_value: float) -> Dict[str, Any]:
        """Assess overall portfolio health for Swiss investment strategy"""
        health_metrics = {
            'position_count': len(positions),
            'diversification_score': 0,
            'risk_level': 'low',
            'swiss_focus_score': 0
        }
        
        # Calculate diversification score
        if len(positions) >= 2:
            health_metrics['diversification_score'] = min(80, len(positions) * 25)
        
        # Assess Swiss focus
        swiss_symbols = ['CHSPI', 'NESN', 'ROG', 'NOVN', 'UBSG', 'ABBN', 'LONN']
        swiss_positions = sum(1 for symbol in positions.keys() if symbol in swiss_symbols)
        health_metrics['swiss_focus_score'] = (swiss_positions / max(1, len(positions))) * 100
        
        # Risk assessment for Swiss market
        if total_value < 1000:
            health_metrics['risk_level'] = 'very_low'
        elif total_value < 5000:
            health_metrics['risk_level'] = 'low'
        else:
            health_metrics['risk_level'] = 'moderate'
            
        return health_metrics

    def generate_monthly_investment_plan(self, current_allocation: Dict[str, float]) -> Dict[str, Any]:
        """
        Generate CHF 300 monthly investment plan based on current allocation
        
        Args:
            current_allocation: Current portfolio allocation
            
        Returns:
            Dict with monthly investment recommendations
        """
        try:
            available_amount = self.monthly_investment
            
            # If portfolio is empty, start with target allocation
            if current_allocation['total_value_chf'] == 0:
                etf_investment = available_amount * (self.target_etf_allocation / 100)
                stock_investment = available_amount * (self.target_stock_allocation / 100)
                
                return {
                    'total_investment_chf': available_amount,
                    'etf_investment_chf': etf_investment,
                    'stock_investment_chf': stock_investment,
                    'etf_percentage_of_monthly': (etf_investment / available_amount) * 100,
                    'stock_percentage_of_monthly': (stock_investment / available_amount) * 100,
                    'strategy': 'initial_allocation',
                    'primary_etf_recommendation': 'CHSPI',
                    'stock_recommendations': self.swiss_securities['individual_stocks'][:3]  # Top 3 for learning
                }
            
            # Calculate drift and adjust monthly investment accordingly
            drift_info = self.calculate_allocation_drift(current_allocation)
            
            if drift_info['needs_rebalancing']:
                # Adjust monthly investment to help correct drift
                if drift_info['etf_drift_percentage'] < -2:  # ETFs underweight
                    etf_investment = available_amount * 0.8  # 80% to ETFs
                    stock_investment = available_amount * 0.2
                    strategy = 'rebalance_etf_heavy'
                elif drift_info['stock_drift_percentage'] < -2:  # Stocks underweight
                    etf_investment = available_amount * 0.5
                    stock_investment = available_amount * 0.5  # 50% to stocks
                    strategy = 'rebalance_stock_heavy'
                else:
                    # Standard allocation
                    etf_investment = available_amount * (self.target_etf_allocation / 100)
                    stock_investment = available_amount * (self.target_stock_allocation / 100)
                    strategy = 'maintain_targets'
            else:
                # Standard allocation when no rebalancing needed
                etf_investment = available_amount * (self.target_etf_allocation / 100)
                stock_investment = available_amount * (self.target_stock_allocation / 100)
                strategy = 'maintain_targets'
            
            return {
                'total_investment_chf': available_amount,
                'etf_investment_chf': etf_investment,
                'stock_investment_chf': stock_investment,
                'etf_percentage_of_monthly': (etf_investment / available_amount) * 100,
                'stock_percentage_of_monthly': (stock_investment / available_amount) * 100,
                'strategy': strategy,
                'primary_etf_recommendation': 'CHSPI',
                'stock_recommendations': self._get_stock_recommendations(),
                'drift_correction': drift_info['needs_rebalancing']
            }
            
        except Exception as e:
            logger.error(f"Error generating monthly investment plan: {e}")
            return {
                'total_investment_chf': self.monthly_investment,
                'etf_investment_chf': self.monthly_investment * 0.67,
                'stock_investment_chf': self.monthly_investment * 0.33,
                'error': str(e)
            }
    
    def _get_stock_recommendations(self) -> List[str]:
        """Get prioritized Swiss stock recommendations for learning"""
        # Prioritize based on learning value and stability
        priority_order = [
            'NESN',  # Nestle - defensive, large cap
            'ROG',   # Roche - pharma, stable
            'NOVN',  # Novartis - pharma, dividend
            'UBSG',  # UBS - financial sector understanding
            'ABBN',  # ABB - industrial, cyclical
            'LONN'   # Lonza - specialty chemicals
        ]
        
        # Return top 3 for monthly focus
        return priority_order[:3]
    
    def validate_trade_against_risk_limits(self, symbol: str, quantity: int, price: float) -> Dict[str, Any]:
        """
        Validate a potential trade against Swiss risk management rules
        
        Args:
            symbol: Security symbol
            quantity: Number of shares
            price: Price per share in CHF
            
        Returns:
            Dict with validation results and risk assessment
        """
        try:
            trade_value = quantity * price
            
            # Check single position limit
            max_single_position = self.risk_limits['max_single_position_percentage'] / 100
            
            # Check if it's an ETF or individual stock
            is_etf = symbol in self.swiss_securities['etfs']
            is_swiss_stock = symbol in self.swiss_securities['individual_stocks']
            
            if not (is_etf or is_swiss_stock):
                return {
                    'valid': False,
                    'reason': f'Symbol {symbol} not in Swiss securities universe',
                    'risk_level': 'high'
                }
            
            # For individual stocks, apply stricter limits
            if is_swiss_stock and trade_value > self.monthly_investment * 2:  # No more than 2x monthly investment in single stock
                return {
                    'valid': False,
                    'reason': f'Trade value CHF {trade_value:.2f} exceeds individual stock limit',
                    'risk_level': 'high'
                }
            
            # Check minimum trade size (avoid micro-trades)
            if trade_value < 100:  # Minimum CHF 100 per trade
                return {
                    'valid': False,
                    'reason': f'Trade value CHF {trade_value:.2f} below minimum threshold',
                    'risk_level': 'low'
                }
            
            return {
                'valid': True,
                'trade_value_chf': trade_value,
                'security_type': 'ETF' if is_etf else 'Stock',
                'risk_level': 'low' if is_etf else 'medium'
            }
            
        except Exception as e:
            logger.error(f"Error validating trade: {e}")
            return {
                'valid': False,
                'reason': f'Validation error: {str(e)}',
                'risk_level': 'high'
            }
    
    def generate_swiss_market_insights(self, portfolio_data: pd.DataFrame) -> Dict[str, Any]:
        """
        Generate Swiss market-specific insights and recommendations
        
        Args:
            portfolio_data: Current portfolio data
            
        Returns:
            Dict with Swiss market insights
        """
        try:
            current_allocation = self.calculate_current_allocation(portfolio_data)
            drift_info = self.calculate_allocation_drift(current_allocation)
            monthly_plan = self.generate_monthly_investment_plan(current_allocation)
            
            # Swiss market context
            swiss_market_hours = "09:00-17:30 CET"
            six_exchange_info = "SIX Swiss Exchange - Primary market for Swiss securities"
            
            insights = {
                'portfolio_summary': {
                    'total_value_chf': current_allocation['total_value_chf'],
                    'etf_allocation_current': f"{current_allocation['etf_percentage']:.1f}%",
                    'stock_allocation_current': f"{current_allocation['stock_percentage']:.1f}%",
                    'target_etf_allocation': f"{self.target_etf_allocation}%",
                    'target_stock_allocation': f"{self.target_stock_allocation}%"
                },
                'rebalancing_status': {
                    'needs_rebalancing': drift_info['needs_rebalancing'],
                    'drift_severity': drift_info['drift_severity'],
                    'etf_drift': f"{drift_info['etf_drift_percentage']:+.1f}%",
                    'stock_drift': f"{drift_info['stock_drift_percentage']:+.1f}%"
                },
                'monthly_investment_plan': {
                    'total_budget_chf': monthly_plan['total_investment_chf'],
                    'etf_allocation_chf': monthly_plan['etf_investment_chf'],
                    'stock_allocation_chf': monthly_plan['stock_investment_chf'],
                    'strategy': monthly_plan['strategy'],
                    'primary_etf': monthly_plan['primary_etf_recommendation'],
                    'recommended_stocks': monthly_plan['stock_recommendations']
                },
                'swiss_market_context': {
                    'trading_hours': swiss_market_hours,
                    'exchange': six_exchange_info,
                    'base_currency': 'CHF',
                    'tax_residency': 'Swiss resident with B permit',
                    'investment_timeline': '29 years to retirement'
                },
                'learning_focus': {
                    'current_month_stocks': monthly_plan['stock_recommendations'],
                    'diversification_sectors': ['Healthcare (NESN, ROG, NOVN)', 'Financial (UBSG)', 'Industrial (ABBN)', 'Specialty Chemicals (LONN)'],
                    'etf_core_holding': 'CHSPI - Swiss Performance Index'
                }
            }
            
            return insights
            
        except Exception as e:
            logger.error(f"Error generating Swiss market insights: {e}")
            return {
                'error': str(e),
                'portfolio_summary': {'total_value_chf': 0.0}
            }

def get_swiss_strategy() -> SwissInvestmentStrategy:
    """Factory function to get Swiss investment strategy instance"""
    return SwissInvestmentStrategy()

# Example usage and testing functions
if __name__ == "__main__":
    # Test the Swiss strategy module
    strategy = get_swiss_strategy()
    
    # Create sample portfolio data for testing
    sample_data = pd.DataFrame({
        'symbol': ['CHSPI', 'NESN', 'ROG', 'OTHER'],
        'market_value': [500.0, 150.0, 100.0, 50.0]  # CHF values
    })
    
    print("Swiss Investment Strategy Test:")
    print("=" * 50)
    
    # Test allocation calculation
    allocation = strategy.calculate_current_allocation(sample_data)
    print(f"Current Allocation: ETF {allocation['etf_percentage']:.1f}%, Stocks {allocation['stock_percentage']:.1f}%")
    
    # Test monthly plan
    monthly_plan = strategy.generate_monthly_investment_plan(allocation)
    print(f"Monthly Plan: ETF CHF {monthly_plan['etf_investment_chf']:.2f}, Stocks CHF {monthly_plan['stock_investment_chf']:.2f}")
    
    # Test insights
    insights = strategy.generate_swiss_market_insights(sample_data)
    print(f"Strategy: {insights['monthly_investment_plan']['strategy']}")
    print(f"Recommended Stocks: {insights['monthly_investment_plan']['recommended_stocks']}")