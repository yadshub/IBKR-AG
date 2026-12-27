#!/usr/bin/env python3
"""
Test historical data for Swiss symbols (CHSPI, NESN, ROG)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'ibkr_portfolio_manager'))

from ibkr_connector import get_ibkr_connector
from historical_data_manager import HistoricalDataManager

def test_swiss_symbols():
    """Test historical data for Swiss stocks"""
    
    print("\n" + "="*80)
    print("TESTING SWISS SYMBOLS: CHSPI, NESN, ROG")
    print("="*80 + "\n")
    
    connector = get_ibkr_connector()
    
    if not connector.connect():
        print("❌ Failed to connect to IBKR")
        return
    
    print("✓ Connected to IBKR\n")
    
    hist_manager = HistoricalDataManager(connector)
    
    symbols = ['CHSPI', 'NESN', 'ROG']
    
    for symbol in symbols:
        print("\n" + "="*60)
        print(f"Testing: {symbol}")
        print("="*60)
        
        # Test 1: Basic data fetch
        print("\n1. Fetching 3 months of data...")
        df = hist_manager.get_historical_data(symbol, duration='3 M', bar_size='1 day')
        
        if df is not None and not df.empty:
            print(f"   ✓ Data fetched: {len(df)} bars")
            print(f"   Date range: {df.index[0]} to {df.index[-1]}")
            print(f"   Latest close: {df['close'].iloc[-1]:.2f} CHF")
            print(f"   Columns: {df.columns.tolist()}")
        else:
            print(f"   ✗ No data returned for {symbol}")
            print(f"   This could be due to:")
            print(f"      - Incorrect symbol")
            print(f"      - No market data subscription")
            print(f"      - Symbol not traded on expected exchange")
            continue
        
        # Test 2: Comprehensive analysis
        print("\n2. Running comprehensive analysis...")
        analysis = hist_manager.get_comprehensive_analysis(symbol)
        
        if analysis:
            print(f"   ✓ Analysis generated")
            
            # Check trends
            if 'trends' in analysis:
                trends = analysis['trends']
                print(f"\n   Price Trends:")
                for period in ['7d', '30d', '90d']:
                    if period in trends:
                        change = trends[period].get('change_pct', 0)
                        trend = trends[period].get('trend', 'N/A')
                        print(f"      {period}: {change:+.2f}% ({trend})")
            
            # Check support/resistance
            if 'support_resistance' in analysis:
                sr = analysis['support_resistance']
                print(f"\n   Support/Resistance:")
                if 'resistance_levels' in sr:
                    r1 = sr['resistance_levels'].get('r1', 0)
                    print(f"      Resistance R1: {r1:.2f} CHF")
                if 'support_levels' in sr:
                    s1 = sr['support_levels'].get('s1', 0)
                    print(f"      Support S1: {s1:.2f} CHF")
            
            # Check moving averages
            if 'moving_averages' in analysis:
                ma = analysis['moving_averages']
                print(f"\n   Moving Averages:")
                if 'moving_averages' in ma:
                    mas = ma['moving_averages']
                    for period in ['sma_20', 'sma_50', 'sma_200']:
                        if period in mas:
                            val = mas[period].get('value', 0)
                            pos = mas[period].get('position', 'N/A')
                            print(f"      {period.upper()}: {val:.2f} CHF ({pos})")
                        else:
                            print(f"      {period.upper()}: Not available")
                else:
                    print(f"      ⚠️  No moving average data in response")
            else:
                print(f"\n   ⚠️  No moving_averages section in analysis")
            
            # Check volatility
            if 'volatility' in analysis:
                vol = analysis['volatility']
                print(f"\n   Volatility:")
                print(f"      Daily: {vol.get('volatility_pct', 0):.2f}%")
                print(f"      ATR: {vol.get('atr_pct', 0):.2f}%")
            
        else:
            print(f"   ✗ No analysis generated")
        
        # Test 3: Position enhancement
        print("\n3. Testing position enhancement...")
        try:
            from production_dashboard import enhance_position_with_historical_data
            enhanced = enhance_position_with_historical_data(symbol, hist_manager)
            
            if enhanced and 'historical_data' in enhanced:
                print(f"   ✓ Position enhancement successful")
                hist_data = enhanced['historical_data']
                
                # Check if MAs have values
                if 'moving_averages' in hist_data:
                    ma_data = hist_data['moving_averages']
                    sma_20 = ma_data.get('sma_20', 0)
                    sma_50 = ma_data.get('sma_50', 0)
                    sma_200 = ma_data.get('sma_200', 0)
                    
                    print(f"      SMA 20: {sma_20:.2f}")
                    print(f"      SMA 50: {sma_50:.2f}")
                    print(f"      SMA 200: {sma_200:.2f}")
                    
                    if sma_20 == 0 and sma_50 == 0 and sma_200 == 0:
                        print(f"      ⚠️  WARNING: All MAs are zero!")
                else:
                    print(f"      ⚠️  No moving_averages in enhanced data")
            else:
                print(f"   ✗ Enhancement failed or returned empty")
                print(f"      Result: {enhanced}")
        except Exception as e:
            print(f"   ✗ Enhancement error: {e}")
    
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)
    
    connector.disconnect()

if __name__ == '__main__':
    test_swiss_symbols()
