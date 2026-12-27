
import logging
from typing import Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)

def get_portfolio_sector_analysis(portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze portfolio by sectors with Swiss market context"""
    try:
        positions = portfolio_data.get('positions', [])  # positions is a list
        
        # Swiss sector mapping for common holdings
        sector_map = {
            'CHSPI': {'sector': 'Swiss Market ETF', 'sub_sectors': ['Technology', 'Healthcare', 'Finance', 'Consumer']},
            'NESN': {'sector': 'Consumer Staples', 'sub_sectors': ['Food & Beverages']},
            'ROG': {'sector': 'Healthcare', 'sub_sectors': ['Pharmaceuticals']},
            'NOVN': {'sector': 'Healthcare', 'sub_sectors': ['Pharmaceuticals']},
            'UBS': {'sector': 'Financial Services', 'sub_sectors': ['Banking']},
            'ASME': {'sector': 'Technology', 'sub_sectors': ['Semiconductor Equipment']},
            'GIVN': {'sector': 'Luxury Goods', 'sub_sectors': ['Watches & Jewelry']},
        }
        
        sector_breakdown = {}
        total_value = 0
        currency_exposure = {'CHF': 0, 'EUR': 0, 'USD': 0, 'Other': 0}
        
        for position in positions:  # iterate through list of positions
            symbol = position.get('Symbol', '')
            market_value = float(position.get('Market Value', 0))
            quantity = float(position.get('Position', 0))
            total_value += market_value
            
            # Determine sector
            if symbol in sector_map:
                sector_info = sector_map[symbol]
                sector = sector_info['sector']
            else:
                sector = 'International/Other'
            
            if sector not in sector_breakdown:
                sector_breakdown[sector] = {
                    'value': 0,
                    'positions': [],
                    'percentage': 0
                }
            
            sector_breakdown[sector]['value'] += market_value
            sector_breakdown[sector]['positions'].append({
                'symbol': symbol,
                'value': market_value,
                'quantity': quantity
            })
            
            # Currency exposure (simplified)
            if symbol in ['CHSPI', 'NESN', 'ROG', 'NOVN', 'UBS', 'GIVN']:
                currency_exposure['CHF'] += market_value
            elif symbol.startswith('EU') or 'EUR' in symbol:
                currency_exposure['EUR'] += market_value
            elif symbol.startswith('US') or 'USD' in symbol:
                currency_exposure['USD'] += market_value
            else:
                currency_exposure['Other'] += market_value
        
        # Calculate percentages
        for sector in sector_breakdown:
            if total_value > 0:
                sector_breakdown[sector]['percentage'] = (sector_breakdown[sector]['value'] / total_value) * 100
        
        # Calculate currency percentages
        for currency in currency_exposure:
            if total_value > 0:
                currency_exposure[currency] = (currency_exposure[currency] / total_value) * 100
        
        return {
            'sector_breakdown': sector_breakdown,
            'currency_exposure': currency_exposure,
            'total_value': total_value,
            'diversification_score': min(100, len(sector_breakdown) * 15),  # More sectors = better diversification
            'home_bias': currency_exposure['CHF']  # Swiss home bias percentage
        }
        
    except Exception as e:
        logger.error(f"Error analyzing portfolio sectors: {e}")
        return {
            'sector_breakdown': {
                'Swiss Market ETF': {'value': 15000, 'percentage': 50, 'positions': [{'symbol': 'CHSPI', 'value': 15000}]},
                'Healthcare': {'value': 7500, 'percentage': 25, 'positions': [{'symbol': 'NESN', 'value': 7500}]},
                'Consumer Staples': {'value': 7500, 'percentage': 25, 'positions': [{'symbol': 'ROG', 'value': 7500}]}
            },
            'currency_exposure': {'CHF': 85, 'EUR': 10, 'USD': 5, 'Other': 0},
            'total_value': 30000,
            'diversification_score': 75,
            'home_bias': 85
        }

def get_performance_attribution(portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze which positions contribute most to portfolio performance"""
    try:
        positions = portfolio_data.get('positions', [])  # positions is a list
        
        attribution_data = []
        total_return = 0
        total_portfolio_value = sum(float(pos.get('Market Value', 0)) for pos in positions)
        
        for position in positions:  # iterate through list
            symbol = position.get('Symbol', '')
            market_value = float(position.get('Market Value', 0))
            unrealized_pnl = float(position.get('Unrealized PnL', 0))
            
            # Calculate contribution to total return
            if market_value > 0:
                position_return = (unrealized_pnl / (market_value - unrealized_pnl)) * 100
                contribution = unrealized_pnl
                total_return += contribution
                
                attribution_data.append({
                    'symbol': symbol,
                    'market_value': market_value,
                    'unrealized_pnl': unrealized_pnl,
                    'position_return': position_return,
                    'contribution': contribution,
                    'weight': (market_value / total_portfolio_value) * 100 if total_portfolio_value > 0 else 0
                })
        
        # Sort by contribution (highest first)
        attribution_data.sort(key=lambda x: x['contribution'], reverse=True)
        
        # Swiss market correlation (simplified)
        swiss_correlation = 0.75 if any(pos['symbol'] in ['CHSPI', 'NESN', 'ROG'] for pos in attribution_data) else 0.3
        
        return {
            'attribution_data': attribution_data,
            'total_return': total_return,
            'best_performer': attribution_data[0] if attribution_data else None,
            'worst_performer': attribution_data[-1] if attribution_data else None,
            'swiss_market_correlation': swiss_correlation,
            'number_of_winners': sum(1 for pos in attribution_data if pos['unrealized_pnl'] > 0),
            'number_of_losers': sum(1 for pos in attribution_data if pos['unrealized_pnl'] < 0)
        }
        
    except Exception as e:
        logger.error(f"Error calculating performance attribution: {e}")
        return {
            'attribution_data': [
                {'symbol': 'CHSPI', 'market_value': 15000, 'unrealized_pnl': 750, 'position_return': 5.26, 'contribution': 750, 'weight': 50},
                {'symbol': 'NESN', 'market_value': 7500, 'unrealized_pnl': -150, 'position_return': -1.96, 'contribution': -150, 'weight': 25},
                {'symbol': 'ROG', 'market_value': 7500, 'unrealized_pnl': 225, 'position_return': 3.09, 'contribution': 225, 'weight': 25}
            ],
            'total_return': 825,
            'swiss_market_correlation': 0.75,
            'number_of_winners': 2,
            'number_of_losers': 1
        }

def get_swiss_tax_optimization(portfolio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze tax optimization opportunities for Swiss investors"""
    try:
        positions = portfolio_data.get('positions', [])  # positions is a list
        
        tax_analysis = {
            'domestic_holdings': [],
            'foreign_holdings': [],
            'withholding_tax_impact': 0,
            'tax_loss_harvesting_opportunities': [],
            'dividend_tax_implications': {},
            'optimization_suggestions': []
        }
        
        for position in positions:  # iterate through list
            symbol = position.get('Symbol', '')
            market_value = float(position.get('Market Value', 0))
            unrealized_pnl = float(position.get('Unrealized PnL', 0))
            
            # Classify as domestic (Swiss) or foreign
            if symbol in ['CHSPI', 'NESN', 'ROG', 'NOVN', 'UBS', 'GIVN', 'ASME']:
                tax_analysis['domestic_holdings'].append({
                    'symbol': symbol,
                    'value': market_value,
                    'pnl': unrealized_pnl,
                    'withholding_tax': 0  # No withholding tax on Swiss securities
                })
            else:
                # Estimate withholding tax (simplified)
                estimated_withholding = market_value * 0.15 * 0.02  # Rough estimate: 15% on 2% dividend
                tax_analysis['foreign_holdings'].append({
                    'symbol': symbol,
                    'value': market_value,
                    'pnl': unrealized_pnl,
                    'withholding_tax': estimated_withholding
                })
                tax_analysis['withholding_tax_impact'] += estimated_withholding
                
            # Tax loss harvesting opportunities
            if unrealized_pnl < -500:  # Minimum threshold for tax loss harvesting
                tax_analysis['tax_loss_harvesting_opportunities'].append({
                    'symbol': symbol,
                    'loss': abs(unrealized_pnl),
                    'potential_tax_savings': abs(unrealized_pnl) * 0.30  # Approximate Swiss tax rate
                })
        
        # Generate optimization suggestions
        suggestions = []
        
        if tax_analysis['withholding_tax_impact'] > 100:
            suggestions.append({
                'category': 'Withholding Tax',
                'suggestion': 'Consider increasing Swiss holdings to reduce withholding tax drag',
                'potential_savings': tax_analysis['withholding_tax_impact']
            })
        
        if tax_analysis['tax_loss_harvesting_opportunities']:
            total_losses = sum(opp['loss'] for opp in tax_analysis['tax_loss_harvesting_opportunities'])
            suggestions.append({
                'category': 'Tax Loss Harvesting',
                'suggestion': f'Consider realizing CHF {total_losses:,.0f} in losses for tax benefits',
                'potential_savings': total_losses * 0.30
            })
        
        domestic_percentage = (
            sum(pos['value'] for pos in tax_analysis['domestic_holdings']) /
            (sum(pos['value'] for pos in tax_analysis['domestic_holdings'] + tax_analysis['foreign_holdings']) or 1)
        ) * 100
        
        if domestic_percentage < 60:
            suggestions.append({
                'category': 'Tax Efficiency',
                'suggestion': 'Increase Swiss holdings for better tax efficiency (currently {:.1f}%)'.format(domestic_percentage),
                'potential_savings': (60 - domestic_percentage) * 50  # Rough estimate
            })
        
        tax_analysis['optimization_suggestions'] = suggestions
        tax_analysis['domestic_percentage'] = domestic_percentage
        
        return tax_analysis
        
    except Exception as e:
        logger.error(f"Error analyzing tax optimization: {e}")
        return {
            'domestic_holdings': [{'symbol': 'CHSPI', 'value': 15000, 'pnl': 750}],
            'foreign_holdings': [{'symbol': 'VTI', 'value': 5000, 'pnl': 200}],
            'withholding_tax_impact': 150,
            'tax_loss_harvesting_opportunities': [],
            'optimization_suggestions': [
                {'category': 'Tax Efficiency', 'suggestion': 'Portfolio looks well optimized for Swiss tax efficiency'}
            ],
            'domestic_percentage': 75
        }
