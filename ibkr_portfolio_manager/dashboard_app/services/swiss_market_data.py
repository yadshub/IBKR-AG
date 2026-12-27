"""
Swiss Market Data Handler

Handles Swiss security symbols, exchange formatting, and market data integration
for SIX Swiss Exchange securities and Swiss investment strategy.
"""

import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)

class SwissMarketDataHandler:
    """Handler for Swiss market data and symbol formatting"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Swiss symbol mappings and metadata
        self.swiss_securities_info = {
            # Swiss ETFs
            'CHSPI': {
                'name': 'iShares Core SPI',
                'type': 'ETF',
                'exchange': 'SIX',
                'currency': 'CHF',
                'sector': 'Broad Market',
                'description': 'Tracks Swiss Performance Index',
                'ibkr_symbol': 'CHSPI',
                'six_symbol': 'CHSPI'
            },
            
            # Major Swiss Stocks
            'NESN': {
                'name': 'Nestle SA',
                'type': 'Stock',
                'exchange': 'SIX',
                'currency': 'CHF',
                'sector': 'Consumer Staples',
                'description': 'Food & Beverages giant',
                'ibkr_symbol': 'NESN',
                'six_symbol': 'NESN'
            },
            'ROG': {
                'name': 'Roche Holding AG',
                'type': 'Stock',
                'exchange': 'SIX',
                'currency': 'CHF',
                'sector': 'Healthcare',
                'description': 'Pharmaceutical & Diagnostics',
                'ibkr_symbol': 'ROG',
                'six_symbol': 'ROG'
            },
            'NOVN': {
                'name': 'Novartis AG',
                'type': 'Stock',
                'exchange': 'SIX',
                'currency': 'CHF',
                'sector': 'Healthcare',
                'description': 'Pharmaceutical company',
                'ibkr_symbol': 'NOVN',
                'six_symbol': 'NOVN'
            },
            'UBSG': {
                'name': 'UBS Group AG',
                'type': 'Stock',
                'exchange': 'SIX',
                'currency': 'CHF',
                'sector': 'Financial Services',
                'description': 'Investment Bank & Wealth Management',
                'ibkr_symbol': 'UBSG',
                'six_symbol': 'UBSG'
            },
            'ABBN': {
                'name': 'ABB Ltd',
                'type': 'Stock',
                'exchange': 'SIX',
                'currency': 'CHF',
                'sector': 'Industrial',
                'description': 'Industrial automation & electrification',
                'ibkr_symbol': 'ABBN',
                'six_symbol': 'ABBN'
            },
            'LONN': {
                'name': 'Lonza Group AG',
                'type': 'Stock',
                'exchange': 'SIX',
                'currency': 'CHF',
                'sector': 'Healthcare',
                'description': 'Specialty chemicals & biotechnology',
                'ibkr_symbol': 'LONN',
                'six_symbol': 'LONN'
            }
        }
        
        # Swiss market metadata
        self.swiss_market_info = {
            'exchange_name': 'SIX Swiss Exchange',
            'exchange_code': 'SIX',
            'base_currency': 'CHF',
            'trading_hours': {
                'open': '09:00',
                'close': '17:30',
                'timezone': 'CET'
            },
            'settlement_days': 2,
            'market_holidays': self._get_swiss_market_holidays()
        }
    
    def format_symbol_for_ibkr(self, symbol: str) -> Dict[str, str]:
        """
        Format Swiss symbol for IBKR API
        
        Args:
            symbol: Swiss security symbol (e.g., 'NESN', 'CHSPI')
            
        Returns:
            Dict with IBKR contract details
        """
        try:
            if symbol not in self.swiss_securities_info:
                self.logger.warning(f"Unknown Swiss symbol: {symbol}")
                return {
                    'symbol': symbol,
                    'exchange': 'SIX',
                    'currency': 'CHF',
                    'secType': 'STK'  # Default to stock
                }
            
            info = self.swiss_securities_info[symbol]
            
            return {
                'symbol': info['ibkr_symbol'],
                'exchange': 'SIX',
                'currency': 'CHF',
                'secType': 'ETF' if info['type'] == 'ETF' else 'STK',
                'primaryExchange': 'SIX'
            }
            
        except Exception as e:
            self.logger.error(f"Error formatting symbol {symbol}: {e}")
            return {
                'symbol': symbol,
                'exchange': 'SIX',
                'currency': 'CHF',
                'secType': 'STK'
            }
    
    def get_swiss_security_info(self, symbol: str) -> Dict:
        """Get detailed information about a Swiss security"""
        return self.swiss_securities_info.get(symbol, {
            'name': f'Unknown Swiss Security ({symbol})',
            'type': 'Unknown',
            'exchange': 'SIX',
            'currency': 'CHF',
            'sector': 'Unknown',
            'description': 'Information not available'
        })
    
    def validate_swiss_symbol(self, symbol: str) -> Tuple[bool, str]:
        """
        Validate if symbol is a recognized Swiss security
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not symbol:
            return False, "Empty symbol"
        
        if symbol not in self.swiss_securities_info:
            return False, f"Symbol {symbol} not in Swiss securities universe"
        
        return True, "Valid Swiss security"
    
    def get_swiss_etf_symbols(self) -> List[str]:
        """Get list of Swiss ETF symbols"""
        return [
            symbol for symbol, info in self.swiss_securities_info.items()
            if info['type'] == 'ETF'
        ]
    
    def get_swiss_stock_symbols(self) -> List[str]:
        """Get list of Swiss stock symbols"""
        return [
            symbol for symbol, info in self.swiss_securities_info.items()
            if info['type'] == 'Stock'
        ]
    
    def get_symbols_by_sector(self, sector: str) -> List[str]:
        """Get Swiss symbols by sector"""
        return [
            symbol for symbol, info in self.swiss_securities_info.items()
            if info['sector'].lower() == sector.lower()
        ]
    
    def format_chf_amount(self, amount: float, include_currency: bool = True) -> str:
        """Format amount in CHF currency"""
        try:
            if include_currency:
                return f"CHF {amount:,.2f}"
            else:
                return f"{amount:,.2f}"
        except:
            return "CHF 0.00" if include_currency else "0.00"
    
    def convert_portfolio_to_swiss_format(self, portfolio_df: pd.DataFrame) -> pd.DataFrame:
        """
        Convert portfolio DataFrame to include Swiss market context
        
        Args:
            portfolio_df: Portfolio positions DataFrame
            
        Returns:
            Enhanced DataFrame with Swiss market info
        """
        try:
            if portfolio_df.empty:
                return portfolio_df
            
            # Create enhanced copy
            enhanced_df = portfolio_df.copy()
            
            # Add Swiss market context for recognized symbols
            swiss_info_columns = []
            for _, row in enhanced_df.iterrows():
                symbol = row.get('Symbol', '')
                if symbol in self.swiss_securities_info:
                    info = self.swiss_securities_info[symbol]
                    swiss_info_columns.append({
                        'Swiss_Name': info['name'],
                        'Swiss_Type': info['type'],
                        'Swiss_Sector': info['sector'],
                        'Swiss_Description': info['description'],
                        'Is_Swiss_Security': True
                    })
                else:
                    swiss_info_columns.append({
                        'Swiss_Name': 'Non-Swiss Security',
                        'Swiss_Type': 'Other',
                        'Swiss_Sector': 'Other',
                        'Swiss_Description': 'Not in Swiss universe',
                        'Is_Swiss_Security': False
                    })
            
            # Add Swiss info columns
            for col_data in swiss_info_columns:
                for key, value in col_data.items():
                    if key not in enhanced_df.columns:
                        enhanced_df[key] = None
            
            # Populate Swiss info
            for i, col_data in enumerate(swiss_info_columns):
                for key, value in col_data.items():
                    enhanced_df.iloc[i, enhanced_df.columns.get_loc(key)] = value
            
            # Format market values in CHF for Swiss securities
            if 'Market Value' in enhanced_df.columns and 'Currency' in enhanced_df.columns:
                enhanced_df['Market_Value_CHF'] = enhanced_df.apply(
                    lambda row: self.format_chf_amount(row['Market Value']) 
                    if row.get('Currency') == 'CHF' and row.get('Is_Swiss_Security', False)
                    else f"{row.get('Currency', 'USD')} {row.get('Market Value', 0):,.2f}",
                    axis=1
                )
            
            return enhanced_df
            
        except Exception as e:
            self.logger.error(f"Error converting portfolio to Swiss format: {e}")
            return portfolio_df
    
    def calculate_swiss_allocation(self, portfolio_df: pd.DataFrame) -> Dict[str, float]:
        """
        Calculate allocation between Swiss ETFs and stocks
        
        Returns:
            Dict with ETF/stock allocation percentages and values
        """
        try:
            if portfolio_df.empty:
                return {
                    'etf_percentage': 0.0,
                    'stock_percentage': 0.0,
                    'etf_value_chf': 0.0,
                    'stock_value_chf': 0.0,
                    'total_swiss_value_chf': 0.0,
                    'non_swiss_value_chf': 0.0
                }
            
            # Convert to Swiss format first
            enhanced_df = self.convert_portfolio_to_swiss_format(portfolio_df)
            
            # Filter for Swiss securities only
            swiss_positions = enhanced_df[enhanced_df.get('Is_Swiss_Security', False) == True]
            
            if swiss_positions.empty:
                return {
                    'etf_percentage': 0.0,
                    'stock_percentage': 0.0,
                    'etf_value_chf': 0.0,
                    'stock_value_chf': 0.0,
                    'total_swiss_value_chf': 0.0,
                    'non_swiss_value_chf': enhanced_df['Market Value'].sum() if 'Market Value' in enhanced_df.columns else 0.0
                }
            
            # Calculate ETF and stock values
            etf_positions = swiss_positions[swiss_positions['Swiss_Type'] == 'ETF']
            stock_positions = swiss_positions[swiss_positions['Swiss_Type'] == 'Stock']
            
            etf_value = etf_positions['Market Value'].sum() if not etf_positions.empty and 'Market Value' in etf_positions.columns else 0.0
            stock_value = stock_positions['Market Value'].sum() if not stock_positions.empty and 'Market Value' in stock_positions.columns else 0.0
            total_swiss_value = etf_value + stock_value
            
            # Calculate non-Swiss value
            non_swiss_positions = enhanced_df[enhanced_df.get('Is_Swiss_Security', False) == False]
            non_swiss_value = non_swiss_positions['Market Value'].sum() if not non_swiss_positions.empty and 'Market Value' in non_swiss_positions.columns else 0.0
            
            # Calculate percentages
            if total_swiss_value > 0:
                etf_percentage = (etf_value / total_swiss_value) * 100
                stock_percentage = (stock_value / total_swiss_value) * 100
            else:
                etf_percentage = 0.0
                stock_percentage = 0.0
            
            return {
                'etf_percentage': etf_percentage,
                'stock_percentage': stock_percentage,
                'etf_value_chf': etf_value,
                'stock_value_chf': stock_value,
                'total_swiss_value_chf': total_swiss_value,
                'non_swiss_value_chf': non_swiss_value
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating Swiss allocation: {e}")
            return {
                'etf_percentage': 0.0,
                'stock_percentage': 0.0,
                'etf_value_chf': 0.0,
                'stock_value_chf': 0.0,
                'total_swiss_value_chf': 0.0,
                'non_swiss_value_chf': 0.0
            }
    
    def _get_swiss_market_holidays(self) -> List[str]:
        """Get list of Swiss market holidays (simplified)"""
        # This would typically be loaded from an external source
        # For now, return major Swiss holidays
        current_year = datetime.now().year
        return [
            f"{current_year}-01-01",  # New Year's Day
            f"{current_year}-01-02",  # Berchtoldstag
            f"{current_year}-05-01",  # Labour Day
            f"{current_year}-08-01",  # Swiss National Day
            f"{current_year}-12-25",  # Christmas Day
            f"{current_year}-12-26"   # Boxing Day
        ]
    
    def is_swiss_market_open(self, check_time: datetime = None) -> bool:
        """Check if Swiss market is currently open"""
        if check_time is None:
            check_time = datetime.now()
        
        # Simple check - would need proper timezone handling in production
        hour = check_time.hour
        minute = check_time.minute
        weekday = check_time.weekday()  # 0=Monday, 6=Sunday
        
        # Check if it's a weekday
        if weekday >= 5:  # Weekend
            return False
        
        # Check if it's within trading hours (9:00-17:30 CET)
        if hour < 9 or hour > 17:
            return False
        
        if hour == 17 and minute > 30:
            return False
        
        # Check for holidays (simplified)
        date_str = check_time.strftime("%Y-%m-%d")
        if date_str in self._get_swiss_market_holidays():
            return False
        
        return True
    
    def get_market_status(self) -> Dict[str, str]:
        """Get current Swiss market status"""
        is_open = self.is_swiss_market_open()
        
        return {
            'status': 'OPEN' if is_open else 'CLOSED',
            'exchange': 'SIX Swiss Exchange',
            'timezone': 'CET',
            'trading_hours': '09:00 - 17:30',
            'currency': 'CHF'
        }

def get_swiss_market_handler() -> SwissMarketDataHandler:
    """Factory function to get Swiss market data handler"""
    return SwissMarketDataHandler()

# Example usage and testing
if __name__ == "__main__":
    handler = get_swiss_market_handler()
    
    print("Swiss Market Data Handler Test")
    print("=" * 50)
    
    # Test symbol formatting
    for symbol in ['NESN', 'CHSPI', 'ROG']:
        ibkr_format = handler.format_symbol_for_ibkr(symbol)
        print(f"Symbol {symbol}: {ibkr_format}")
    
    # Test market status
    status = handler.get_market_status()
    print(f"\nMarket Status: {status}")
    
    # Test Swiss securities info
    print(f"\nSwiss ETFs: {handler.get_swiss_etf_symbols()}")
    print(f"Swiss Stocks: {handler.get_swiss_stock_symbols()}")
    print(f"Healthcare Stocks: {handler.get_symbols_by_sector('Healthcare')}")