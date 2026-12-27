#!/usr/bin/env python3
"""
Test script to verify historical data integration in dashboard
"""

import sys
import logging
from pathlib import Path

# Add ibkr_portfolio_manager to path
sys.path.insert(0, str(Path(__file__).parent / 'ibkr_portfolio_manager'))

from ibkr_connector import get_ibkr_connector
from historical_data_manager import HistoricalDataManager

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_historical_data():
    """Test historical data fetching and enhancement"""
    
    print("\n" + "="*80)
    print("TESTING HISTORICAL DATA INTEGRATION")
    print("="*80 + "\n")
    
    # Test 1: Check if we can create HistoricalDataManager
    print("Test 1: Create HistoricalDataManager")
    print("-" * 80)
    
    try:
        connector = get_ibkr_connector()
        print(f"✓ IBKR Connector created")
        print(f"  Connected: {connector.connected}")
        print(f"  IB instance: {connector.ib}")
        
        hist_manager = HistoricalDataManager(connector)
        print(f"✓ HistoricalDataManager created")
        print(f"  Cache dir: {hist_manager.cache_dir}")
        print(f"  Cache duration: {hist_manager._cache_duration}s")
        
    except Exception as e:
        print(f"✗ Failed to create managers: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print()
    
    # Test 2: Try to fetch historical data for AAPL (even if not connected)
    print("Test 2: Fetch Historical Data for AAPL")
    print("-" * 80)
    
    test_symbol = 'AAPL'
    
    try:
        if not connector.connected:
            print("⚠ IBKR not connected - attempting to connect...")
            if connector.connect():
                print("✓ Connected to IBKR")
            else:
                print("✗ Failed to connect - will test offline functionality")
        
        print(f"\nFetching historical data for {test_symbol}...")
        df = hist_manager.get_historical_data(test_symbol, duration="3 M", bar_size="1 day")
        
        if df is not None and not df.empty:
            print(f"✓ Historical data fetched successfully")
            print(f"  Rows: {len(df)}")
            print(f"  Columns: {df.columns.tolist()}")
            print(f"  Date range: {df.index[0]} to {df.index[-1]}")
            print(f"\n  Latest data:")
            print(df.tail(3))
        else:
            print(f"✗ No historical data returned")
            
    except Exception as e:
        print(f"✗ Error fetching historical data: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    
    # Test 3: Test comprehensive analysis
    print("Test 3: Get Comprehensive Analysis")
    print("-" * 80)
    
    try:
        analysis = hist_manager.get_comprehensive_analysis(test_symbol)
        
        if analysis:
            print(f"✓ Comprehensive analysis generated")
            print(f"\n  Available sections:")
            for key in analysis.keys():
                print(f"    - {key}")
            
            # Show trends
            if 'trends' in analysis:
                print(f"\n  📈 Price Trends:")
                trends = analysis['trends']
                for period in ['7d', '30d', '90d']:
                    if period in trends:
                        t = trends[period]
                        print(f"    {period}: {t.get('change_pct', 0):+.2f}% ({t.get('trend', 'N/A')})")
            
            # Show key levels
            if 'support_resistance' in analysis:
                sr = analysis['support_resistance']
                print(f"\n  🎯 Key Levels:")
                if 'resistance_levels' in sr:
                    print(f"    Resistance R1: ${sr['resistance_levels'].get('r1', 0):.2f}")
                if 'support_levels' in sr:
                    print(f"    Support S1: ${sr['support_levels'].get('s1', 0):.2f}")
                if 'range' in sr:
                    print(f"    90d High: ${sr['range'].get('high_90d', 0):.2f}")
                    print(f"    90d Low: ${sr['range'].get('low_90d', 0):.2f}")
            
            # Show moving averages
            if 'moving_averages' in analysis:
                ma = analysis['moving_averages']
                print(f"\n  📉 Moving Averages:")
                if 'moving_averages' in ma:
                    mas = ma['moving_averages']
                    for period in ['sma_20', 'sma_50', 'sma_200']:
                        if period in mas:
                            val = mas[period].get('value', 0)
                            pos = mas[period].get('position', 'N/A')
                            print(f"    {period.upper()}: ${val:.2f} ({pos})")
                
                if 'crossover' in ma and ma['crossover'] != 'none':
                    print(f"    🚨 {ma['crossover'].replace('_', ' ').title()}!")
            
            # Show volatility
            if 'volatility' in analysis:
                vol = analysis['volatility']
                print(f"\n  ⚡ Volatility (30d):")
                print(f"    Daily Volatility: {vol.get('volatility_pct', 0):.2f}%")
                print(f"    ATR: {vol.get('atr_pct', 0):.2f}%")
                print(f"    Up Days: {vol.get('up_days', 0)}, Down Days: {vol.get('down_days', 0)}")
            
            # Show summary
            if 'summary' in analysis:
                summary = analysis['summary']
                print(f"\n  💡 Summary:")
                print(f"    Overall Trend: {summary.get('overall_trend', 'N/A')}")
                print(f"    Strength: {summary.get('strength', 'N/A')}")
                if 'signals' in summary and summary['signals']:
                    print(f"    Signals:")
                    for signal in summary['signals'][:3]:  # First 3 signals
                        print(f"      • {signal}")
        else:
            print(f"✗ No analysis data returned")
            
    except Exception as e:
        print(f"✗ Error getting analysis: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    
    # Test 4: Test position enhancement function
    print("Test 4: Test Position Enhancement")
    print("-" * 80)
    
    try:
        # Import the enhancement function
        from production_dashboard import enhance_position_with_historical_data
        
        enhanced = enhance_position_with_historical_data(test_symbol, hist_manager)
        
        if enhanced and 'historical_data' in enhanced:
            print(f"✓ Position enhancement successful")
            print(f"\n  Enhanced data structure:")
            hist_data = enhanced['historical_data']
            
            for section in hist_data.keys():
                print(f"    - {section}")
                if isinstance(hist_data[section], dict):
                    for key in list(hist_data[section].keys())[:3]:  # First 3 keys
                        val = hist_data[section][key]
                        if isinstance(val, (int, float)):
                            print(f"        {key}: {val}")
                        else:
                            print(f"        {key}: {val}")
        else:
            print(f"✗ Enhancement returned empty data")
            print(f"  Result: {enhanced}")
            
    except Exception as e:
        print(f"✗ Error testing enhancement: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("="*80)
    print("TEST COMPLETE")
    print("="*80)
    
    # Final verdict
    print("\n📊 DIAGNOSIS:")
    print("-" * 80)
    
    if connector.connected:
        print("✓ IBKR Connection: WORKING")
    else:
        print("✗ IBKR Connection: NOT CONNECTED (normal if TWS/Gateway not running)")
    
    if df is not None and not df.empty:
        print("✓ Historical Data Fetching: WORKING")
    else:
        print("⚠ Historical Data Fetching: NO DATA (requires IBKR connection)")
    
    if analysis:
        print("✓ Analysis Generation: WORKING")
    else:
        print("⚠ Analysis Generation: FAILED (requires historical data)")
    
    if enhanced and 'historical_data' in enhanced:
        print("✓ Position Enhancement: WORKING")
    else:
        print("⚠ Position Enhancement: FAILED (requires analysis)")
    
    print("\n💡 Next Steps:")
    print("-" * 80)
    
    if not connector.connected:
        print("1. Start TWS or IB Gateway")
        print("2. Enable API connections (socket port 7496 for TWS, 4002 for Gateway)")
        print("3. Run this test again")
        print("4. Then start the dashboard: python production_dashboard.py")
    else:
        print("1. Start the dashboard: python production_dashboard.py")
        print("2. Open browser to http://localhost:5000")
        print("3. Connect to IBKR from the dashboard")
        print("4. Check position cards for historical data sections")
    
    print()

if __name__ == '__main__':
    test_historical_data()
