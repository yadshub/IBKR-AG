#!/usr/bin/env python3
"""
Swiss Tax & Export Integration Module
Handles exports for Swiss tax reporting (DA-1 forms), performance reports,
transaction history, and goal progress summaries
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import io
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class SwissTaxExporter:
    """Handle all export functionality for Swiss tax reporting and performance analysis"""
    
    def __init__(self):
        self.export_dir = Path("exports").resolve()
        self.export_dir.mkdir(parents=True, exist_ok=True)
        
    def generate_da1_report(self, positions: List[Dict], account_info: Dict, 
                           year: int = None) -> Dict[str, Any]:
        """
        Generate Swiss DA-1 tax form data for foreign securities
        DA-1: Declaration of Foreign Securities and Income
        
        Args:
            positions: List of position dictionaries
            account_info: Account information dictionary
            year: Tax year (defaults to current year)
            
        Returns:
            Dictionary with DA-1 form data and formatted report
        """
        if year is None:
            year = datetime.now().year
            
        logger.info(f"Generating DA-1 report for year {year}")
        
        # Calculate values for DA-1 form
        da1_data = {
            'tax_year': year,
            'report_date': datetime.now().strftime('%Y-%m-%d'),
            'account_holder': account_info.get('account_id', 'Unknown'),
            'positions': [],
            'totals': {
                'total_securities_value_chf': 0,
                'total_dividends_chf': 0,
                'total_interest_chf': 0,
                'total_capital_gains_chf': 0
            }
        }
        
        for pos in positions:
            symbol = pos.get('Symbol', 'Unknown')
            corporate_name = pos.get('CorporateName', pos.get('Description', symbol))
            shares = pos.get('Position', 0)
            market_price = pos.get('Market Price', 0)
            market_value = pos.get('Market Value', 0)
            avg_cost = pos.get('Average Cost', 0)
            unrealized_pnl = pos.get('Unrealized PnL', 0)
            
            # Determine currency and conversion
            currency = pos.get('Currency', 'USD') # Default to USD if missing (safe fallback for older data)
            
            if currency == 'CHF':
                market_value_chf = market_value
                usd_to_chf = 1.0 # Not used for conversion but for clarity
            else:
                # Estimate conversion for non-CHF assets
                usd_to_chf = 0.88  # Approximate rate for USD
                if currency == 'EUR': usd_to_chf = 0.95
                if currency == 'GBP': usd_to_chf = 1.12
                market_value_chf = market_value * usd_to_chf
            
            name_display = f"{symbol} - {corporate_name}" if symbol.upper() != corporate_name.upper() else corporate_name
            
            position_data = {
                'security_name': name_display,
                'isin': self._get_isin_placeholder(symbol),
                'quantity': shares,
                'price_usd': market_price,
                'value_usd': market_value,
                'value_chf': market_value_chf,
                'cost_basis_usd': shares * avg_cost,
                'unrealized_gain_usd': unrealized_pnl,
                'unrealized_gain_chf': unrealized_pnl if currency == 'CHF' else unrealized_pnl * usd_to_chf,
                'country_of_issue': 'USA' if currency == 'USD' else 'CH',  # Simplified country logic
                'currency': currency
            }
            
            da1_data['positions'].append(position_data)
            da1_data['totals']['total_securities_value_chf'] += market_value_chf
            
        da1_data['totals']['total_securities_value_chf'] = round(
            da1_data['totals']['total_securities_value_chf'], 2
        )
        
        return da1_data
    
    def generate_transaction_history(self, start_date: str = None, 
                                     end_date: str = None) -> pd.DataFrame:
        """
        Generate transaction history export
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            
        Returns:
            DataFrame with transaction history
        """
        # In production, this would query IBKR transaction data
        # For now, return sample structure
        logger.info(f"Generating transaction history from {start_date} to {end_date}")
        
        transactions = pd.DataFrame({
            'Date': pd.date_range(start='2025-01-01', periods=10, freq='W'),
            'Symbol': ['AAPL', 'GOOGL', 'MSFT', 'TSLA', 'AAPL', 
                      'NVDA', 'MSFT', 'GOOGL', 'AAPL', 'TSLA'],
            'Action': ['BUY', 'BUY', 'BUY', 'BUY', 'BUY', 
                      'BUY', 'SELL', 'BUY', 'BUY', 'SELL'],
            'Quantity': [5, 3, 10, 4, 3, 2, 5, 2, 2, 1],
            'Price': [175.20, 142.80, 338.50, 248.90, 178.30, 
                     485.20, 340.10, 145.60, 180.40, 252.30],
            'Commission': [1.00] * 10,
            'Total_USD': [876.00, 428.40, 3385.00, 995.60, 534.90, 
                         970.40, -1700.50, 291.20, 360.80, -252.30]
        })
        
        # Add CHF conversion
        transactions['Total_CHF'] = transactions['Total_USD'] * 0.88
        
        # Filter by date range if provided
        if start_date:
            transactions = transactions[transactions['Date'] >= pd.to_datetime(start_date)]
        if end_date:
            transactions = transactions[transactions['Date'] <= pd.to_datetime(end_date)]
            
        return transactions
    
    def generate_performance_report(self, positions: List[Dict], 
                                    account_info: Dict,
                                    period: str = 'YTD') -> Dict[str, Any]:
        """
        Generate comprehensive performance report
        
        Args:
            positions: List of position dictionaries
            account_info: Account information
            period: Reporting period (YTD, 1M, 3M, 6M, 1Y, ALL)
            
        Returns:
            Dictionary with performance metrics and analysis
        """
        logger.info(f"Generating performance report for period: {period}")
        
        total_value = account_info.get('total_value', 0)
        total_cash = account_info.get('total_cash', 0)
        total_unrealized_pnl = account_info.get('unrealized_pnl', 0)
        
        # Calculate portfolio metrics
        total_invested = sum(
            pos.get('Position', 0) * pos.get('Average Cost', 0) 
            for pos in positions
        )
        
        total_return_pct = ((total_value - total_invested) / total_invested * 100) if total_invested > 0 else 0
        
        # Position breakdown
        position_details = []
        for pos in positions:
            symbol = pos.get('Symbol', '')
            shares = pos.get('Position', 0)
            market_value = pos.get('Market Value', 0)
            avg_cost = pos.get('Average Cost', 0)
            unrealized_pnl = pos.get('Unrealized PnL', 0)
            
            cost_basis = shares * avg_cost
            position_return = ((market_value - cost_basis) / cost_basis * 100) if cost_basis > 0 else 0
            weight = (market_value / total_value * 100) if total_value > 0 else 0
            
            position_details.append({
                'symbol': symbol,
                'shares': shares,
                'avg_cost': avg_cost,
                'current_price': pos.get('Market Price', 0),
                'market_value': market_value,
                'cost_basis': cost_basis,
                'unrealized_pnl': unrealized_pnl,
                'return_pct': round(position_return, 2),
                'portfolio_weight': round(weight, 2)
            })
        
        # Sort by market value descending
        position_details.sort(key=lambda x: x['market_value'], reverse=True)
        
        report = {
            'report_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'period': period,
            'account_summary': {
                'account_id': account_info.get('account_id', 'Unknown'),
                'total_value': total_value,
                'total_cash': total_cash,
                'invested_capital': total_invested,
                'unrealized_pnl': total_unrealized_pnl,
                'total_return_pct': round(total_return_pct, 2),
                'positions_count': len(positions)
            },
            'positions': position_details,
            'statistics': {
                'largest_position': max(position_details, key=lambda x: x['market_value'])['symbol'] if position_details else None,
                'best_performer': max(position_details, key=lambda x: x['return_pct'])['symbol'] if position_details else None,
                'worst_performer': min(position_details, key=lambda x: x['return_pct'])['symbol'] if position_details else None,
                'avg_position_return': round(sum(p['return_pct'] for p in position_details) / len(position_details), 2) if position_details else 0
            }
        }
        
        return report
    
    def generate_goal_progress_report(self, goals_data: Dict) -> Dict[str, Any]:
        """
        Generate goal progress summary report
        
        Args:
            goals_data: Dictionary with financial goals configuration
            
        Returns:
            Dictionary with goal progress analysis
        """
        logger.info("Generating goal progress report")
        
        report = {
            'report_date': datetime.now().strftime('%Y-%m-%d'),
            'user_profile': goals_data.get('user_profile', {}),
            'goals_summary': [],
            'overall_progress': {
                'total_goals': 0,
                'completed_goals': 0,
                'in_progress_goals': 0,
                'total_target': 0,
                'total_current': 0,
                'overall_completion_pct': 0
            }
        }
        
        goals = goals_data.get('goals', {})
        
        for goal_key, goal in goals.items():
            if not goal.get('enabled', True):
                continue
                
            target = goal.get('target', 0)
            current = goal.get('current_allocation', 0)
            monthly = goal.get('monthly_allocation', 0)
            
            progress_pct = (current / target * 100) if target > 0 else 0
            remaining = max(0, target - current)
            months_to_goal = (remaining / monthly) if monthly > 0 else 999
            
            goal_summary = {
                'goal_key': goal_key,
                'title': goal.get('title', goal_key),
                'target': target,
                'current': current,
                'monthly_allocation': monthly,
                'progress_pct': round(progress_pct, 2),
                'remaining': remaining,
                'months_to_goal': round(months_to_goal, 1) if months_to_goal < 999 else 'N/A',
                'status': 'Completed' if progress_pct >= 100 else 'In Progress'
            }
            
            report['goals_summary'].append(goal_summary)
            report['overall_progress']['total_goals'] += 1
            report['overall_progress']['total_target'] += target
            report['overall_progress']['total_current'] += current
            
            if progress_pct >= 100:
                report['overall_progress']['completed_goals'] += 1
            else:
                report['overall_progress']['in_progress_goals'] += 1
        
        # Calculate overall completion percentage
        total_target = report['overall_progress']['total_target']
        total_current = report['overall_progress']['total_current']
        report['overall_progress']['overall_completion_pct'] = round(
            (total_current / total_target * 100) if total_target > 0 else 0, 2
        )
        
        return report
    
    def export_to_csv(self, data: pd.DataFrame, filename: str) -> str:
        """
        Export data to CSV file
        
        Args:
            data: DataFrame to export
            filename: Output filename
            
        Returns:
            Path to exported file
        """
        filepath = self.export_dir / filename
        data.to_csv(filepath, index=False, encoding='utf-8')
        logger.info(f"Exported CSV to {filepath}")
        return str(filepath)
    
    def export_to_excel(self, data_dict: Dict[str, pd.DataFrame], 
                       filename: str) -> str:
        """
        Export multiple sheets to Excel file
        
        Args:
            data_dict: Dictionary of sheet_name: DataFrame
            filename: Output filename
            
        Returns:
            Path to exported file
        """
        filepath = self.export_dir / filename
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            for sheet_name, df in data_dict.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        logger.info(f"Exported Excel to {filepath}")
        return str(filepath)
    
    def format_da1_for_print(self, da1_data: Dict) -> str:
        """
        Format DA-1 data as printable text report
        
        Args:
            da1_data: DA-1 form data dictionary
            
        Returns:
            Formatted text report
        """
        report = []
        report.append("=" * 80)
        report.append("SWISS TAX DECLARATION - DA-1 FORM")
        report.append("Declaration of Foreign Securities and Income")
        report.append("=" * 80)
        report.append(f"\nTax Year: {da1_data['tax_year']}")
        report.append(f"Report Date: {da1_data['report_date']}")
        report.append(f"Account Holder: {da1_data['account_holder']}")
        report.append("\n" + "-" * 80)
        report.append("\nFOREIGN SECURITIES HOLDINGS")
        report.append("-" * 80)
        
        for i, pos in enumerate(da1_data['positions'], 1):
            report.append(f"\n{i}. {pos['security_name']}")
            report.append(f"   ISIN: {pos['isin']}")
            report.append(f"   Quantity: {pos['quantity']}")
            report.append(f"   Value: ${pos['value_usd']:.2f} USD / CHF {pos['value_chf']:.2f}")
            report.append(f"   Cost Basis: ${pos['cost_basis_usd']:.2f} USD")
            report.append(f"   Unrealized Gain/Loss: ${pos['unrealized_gain_usd']:.2f} USD / CHF {pos['unrealized_gain_chf']:.2f}")
            report.append(f"   Country: {pos['country_of_issue']}")
        
        report.append("\n" + "=" * 80)
        report.append("SUMMARY")
        report.append("=" * 80)
        report.append(f"Total Securities Value: CHF {da1_data['totals']['total_securities_value_chf']:.2f}")
        report.append("\n" + "=" * 80)
        report.append("\nNOTE: This report is for informational purposes.")
        report.append("Please consult with a Swiss tax advisor for official filings.")
        report.append("Exchange rates are approximate and should be verified.")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def _get_isin_placeholder(self, symbol: str) -> str:
        """
        Get ISIN code placeholder (in production, would query actual ISIN database)
        
        Args:
            symbol: Stock symbol
            
        Returns:
            ISIN code or placeholder
        """
        # Common US stock ISINs (examples)
        isin_map = {
            'AAPL': 'US0378331005',
            'GOOGL': 'US02079K3059',
            'MSFT': 'US5949181045',
            'TSLA': 'US88160R1014',
            'NVDA': 'US67066G1040',
            'AMZN': 'US0231351067',
            'META': 'US30303M1027'
        }
        
        return isin_map.get(symbol, f'US{symbol}000000')  # Placeholder format

    def generate_wealth_statement(self, positions: List[Dict], manual_assets: List[Dict], 
                                account_info: Dict, year: int = None) -> Dict[str, Any]:
        """
        Generate Consolidated Wealth Statement for Swiss Tax
        Combines IBKR positions and Manual Assets
        
        Args:
            positions: List of IBKR positions
            manual_assets: List of manual assets
            account_info: IBKR account info
            year: Tax year
            
        Returns:
            Dictionary with wealth statement data
        """
        if year is None:
            year = datetime.now().year
            
        logger.info(f"Generating Wealth Statement for {year}")
        
        statement_data = {
            'tax_year': year,
            'report_date': datetime.now().strftime('%Y-%m-%d'),
            'account_holder': account_info.get('account_id', 'Unknown'),
            'assets': {
                'securities': [],
                'bank_accounts': [],
                'real_estate': [],
                'other': []
            },
            'summary': {
                'total_net_wealth_chf': 0,
                'total_securities_chf': 0,
                'total_bank_chf': 0,
                'total_real_estate_chf': 0,
                'total_other_chf': 0
            }
        }
        
        # 1. Process IBKR Securities
        for pos in positions:
            symbol = pos.get('Symbol', 'Unknown')
            corporate_name = pos.get('CorporateName', pos.get('Description', symbol))
            market_value = pos.get('Market Value', 0)
            # Determine currency
            currency = pos.get('Currency', 'USD')
            
            if currency == 'CHF':
                market_value_chf = market_value
            else:
                # Estimate conversion
                rate = 0.88
                if currency == 'EUR': rate = 0.95
                if currency == 'GBP': rate = 1.12
                market_value_chf = market_value * rate
            
            name_display = f"{symbol} - {corporate_name}" if symbol.upper() != corporate_name.upper() else corporate_name
            
            asset = {
                'description': f"IBKR: {name_display}",
                'isin': self._get_isin_placeholder(symbol),
                'quantity': pos.get('Position', 0),
                'value_original': market_value,
                'value_original': market_value,
                'currency': currency,
                'value_chf': round(market_value_chf, 2),
                'type': 'Security'
            }
            statement_data['assets']['securities'].append(asset)
            statement_data['summary']['total_securities_chf'] += market_value_chf

        # 2. Process IBKR Cash
        ibkr_cash = account_info.get('total_cash', 0)
        ibkr_cash_chf = ibkr_cash * 0.88 # Simplified conversion
        statement_data['assets']['bank_accounts'].append({
            'description': f"IBKR Cash Balance ({account_info.get('account_id')})",
            'value_original': ibkr_cash,
            'currency': 'USD',
            'value_chf': round(ibkr_cash_chf, 2),
            'type': 'Cash'
        })
        statement_data['summary']['total_bank_chf'] += ibkr_cash_chf

        # 3. Process Manual Assets
        manual_list = manual_assets
        fx_rates = {'CHF': 1.0, 'USD': 0.88, 'EUR': 0.95, 'GBP': 1.12, 'INR': 0.0105}
        
        for asset in manual_list:
            currency = asset.get('currency', 'CHF')
            balance = float(asset.get('balance', 0))
            rate = fx_rates.get(currency, 1.0)
            value_chf = balance * rate
            
            asset_entry = {
                'description': f"{asset.get('institution', '')} - {asset.get('name', '')}",
                'value_original': balance,
                'currency': currency,
                'value_chf': round(value_chf, 2),
                'type': asset.get('category', 'Other')
            }
            
            category = asset.get('category', 'other').lower()
            if category in ['cash', 'bank']:
                statement_data['assets']['bank_accounts'].append(asset_entry)
                statement_data['summary']['total_bank_chf'] += value_chf
            elif category in ['real_estate', 'property']:
                statement_data['assets']['real_estate'].append(asset_entry)
                statement_data['summary']['total_real_estate_chf'] += value_chf
            elif category == 'securities':
                statement_data['assets']['securities'].append(asset_entry)
                statement_data['summary']['total_securities_chf'] += value_chf
            else:
                statement_data['assets']['other'].append(asset_entry)
                statement_data['summary']['total_other_chf'] += value_chf

        # Calculate Total Net Wealth
        statement_data['summary']['total_net_wealth_chf'] = round(
            statement_data['summary']['total_securities_chf'] +
            statement_data['summary']['total_bank_chf'] +
            statement_data['summary']['total_real_estate_chf'] +
            statement_data['summary']['total_other_chf'], 2
        )
        
        # Round sub-totals
        for key in statement_data['summary']:
            statement_data['summary'][key] = round(statement_data['summary'][key], 2)
            
        return statement_data

    def format_wealth_statement_for_print(self, data: Dict) -> str:
        """Format wealth statement as text report"""
        lines = []
        lines.append("=" * 80)
        lines.append("GLOBAL WEALTH STATEMENT - SWISS TAX REPORT")
        lines.append(f"Tax Year: {data['tax_year']}")
        lines.append(f"Date: {data['report_date']}")
        lines.append("=" * 80)
        lines.append("")
        
        # Bankable Assets
        lines.append("A. BANKABLE ASSETS (Cash & Accounts)")
        lines.append("-" * 80)
        for asset in data['assets']['bank_accounts']:
            lines.append(f"{asset['description']:<50} CHF {asset['value_chf']:>15,.2f}")
        lines.append("-" * 80)
        lines.append(f"Total Bankable Assets:{' ' * 42} CHF {data['summary']['total_bank_chf']:>15,.2f}")
        lines.append("")
        
        # Securities
        lines.append("B. SECURITIES (Shares, Funds, Bonds)")
        lines.append("-" * 80)
        for asset in data['assets']['securities']:
            lines.append(f"{asset['description']:<50} CHF {asset['value_chf']:>15,.2f}")
        lines.append("-" * 80)
        lines.append(f"Total Securities:{' ' * 47} CHF {data['summary']['total_securities_chf']:>15,.2f}")
        lines.append("")
        
        # Real Estate
        if data['assets']['real_estate']:
            lines.append("C. REAL ESTATE")
            lines.append("-" * 80)
            for asset in data['assets']['real_estate']:
                lines.append(f"{asset['description']:<50} CHF {asset['value_chf']:>15,.2f}")
            lines.append("-" * 80)
            lines.append(f"Total Real Estate:{' ' * 46} CHF {data['summary']['total_real_estate_chf']:>15,.2f}")
            lines.append("")
            
        # Other
        if data['assets']['other']:
            lines.append("D. OTHER ASSETS")
            lines.append("-" * 80)
            for asset in data['assets']['other']:
                lines.append(f"{asset['description']:<50} CHF {asset['value_chf']:>15,.2f}")
            lines.append("-" * 80)
            lines.append(f"Total Other Assets:{' ' * 45} CHF {data['summary']['total_other_chf']:>15,.2f}")
            lines.append("")
            
        lines.append("=" * 80)
        lines.append(f"TOTAL NET WEALTH (Worldwide):{' ' * 35} CHF {data['summary']['total_net_wealth_chf']:>15,.2f}")
        lines.append("=" * 80)
        
        return "\n".join(lines)
_swiss_tax_exporter = None

def get_swiss_tax_exporter() -> SwissTaxExporter:
    """Get singleton instance of SwissTaxExporter"""
    global _swiss_tax_exporter
    if _swiss_tax_exporter is None:
        _swiss_tax_exporter = SwissTaxExporter()
    return _swiss_tax_exporter
