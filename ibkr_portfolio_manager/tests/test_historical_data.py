"""
Test script for IBKR Historical Data Manager
Demonstrates fetching and analyzing historical price data from IBKR
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from ibkr_connector import get_ibkr_connector
from historical_data_manager import HistoricalDataManager
import json
from datetime import datetime


def print_section(title):
    """Print formatted section header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def test_basic_data_fetch():
    """Test basic historical data fetching"""
    print_section("TEST 1: Basic Historical Data Fetch")
    
    try:
        # Get connector
        connector = get_ibkr_connector()
        
        if not connector.connect():
            print("❌ Failed to connect to IBKR")
            print("   Make sure TWS/Gateway is running")
            return False
        
        print("✅ Connected to IBKR")
        
        # Create manager
        manager = HistoricalDataManager(connector)
        
        # Test with AAPL
        symbol = "AAPL"
        print(f"\nFetching 6 months of daily data for {symbol}...")
        
        df = manager.get_historical_data(symbol, duration="6 M", bar_size="1 day")
        
        if df is not None and len(df) > 0:
            print(f"✅ Successfully fetched {len(df)} bars")
            print(f"   Date range: {df.index[0].date()} to {df.index[-1].date()}")
            print(f"   Latest close: ${df['close'].iloc[-1]:.2f}")
            print(f"   6M High: ${df['high'].max():.2f}")
            print(f"   6M Low: ${df['low'].min():.2f}")
            print(f"   6M Range: {((df['high'].max() - df['low'].min()) / df['low'].min() * 100):.1f}%")
            
            # Show last 5 days
            print("\n   Last 5 trading days:")
            for idx in range(-5, 0):
                row = df.iloc[idx]
                change = ((row['close'] - row['open']) / row['open']) * 100
                print(f"   {row.name.date()}: ${row['close']:.2f} ({change:+.2f}%)")
            
            connector.disconnect()
            return True
        else:
            print("❌ Failed to fetch data")
            connector.disconnect()
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_price_trends():
    """Test price trend analysis"""
    print_section("TEST 2: Price Trend Analysis")
    
    try:
        connector = get_ibkr_connector()
        if not connector.connect():
            print("❌ Connection failed")
            return False
        
        manager = HistoricalDataManager(connector)
        
        symbols = ["AAPL", "MSFT", "GOOGL"]
        print(f"Analyzing price trends for: {', '.join(symbols)}\n")
        
        for symbol in symbols:
            trends = manager.calculate_price_trends(symbol, periods=[7, 30, 90])
            
            if trends:
                print(f"📊 {symbol} - Current: ${trends['current_price']:.2f}")
                
                for period in [7, 30, 90]:
                    key = f'{period}d'
                    if key in trends:
                        data = trends[key]
                        direction = '📈' if data['change_pct'] > 0 else '📉'
                        print(f"   {period}-day: {direction} {data['change_pct']:+.2f}% "
                              f"(volatility: {data['volatility']:.2f}%)")
                print()
        
        connector.disconnect()
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_support_resistance():
    """Test support and resistance calculation"""
    print_section("TEST 3: Support & Resistance Levels")
    
    try:
        connector = get_ibkr_connector()
        if not connector.connect():
            print("❌ Connection failed")
            return False
        
        manager = HistoricalDataManager(connector)
        
        symbol = "AAPL"
        print(f"Calculating key levels for {symbol}...\n")
        
        sr = manager.calculate_support_resistance(symbol, lookback_days=90)
        
        if sr:
            current = sr['current_price']
            print(f"Current Price: ${current:.2f}\n")
            
            # Resistance levels
            print("🔴 Resistance Levels:")
            r1 = sr['resistance_levels']['r1']
            r2 = sr['resistance_levels']['r2']
            print(f"   R1: ${r1:.2f} (+{((r1-current)/current*100):.1f}%)")
            print(f"   R2: ${r2:.2f} (+{((r2-current)/current*100):.1f}%)")
            
            if sr['resistance_levels']['swing_highs']:
                print(f"   Swing Highs: {', '.join([f'${x:.2f}' for x in sr['resistance_levels']['swing_highs'][:3]])}")
            
            # Support levels
            print("\n🟢 Support Levels:")
            s1 = sr['support_levels']['s1']
            s2 = sr['support_levels']['s2']
            print(f"   S1: ${s1:.2f} (-{((current-s1)/current*100):.1f}%)")
            print(f"   S2: ${s2:.2f} (-{((current-s2)/current*100):.1f}%)")
            
            if sr['support_levels']['swing_lows']:
                print(f"   Swing Lows: {', '.join([f'${x:.2f}' for x in sr['support_levels']['swing_lows'][:3]])}")
            
            # Range
            print("\n📏 90-Day Range:")
            print(f"   High: ${sr['range']['high_90d']:.2f}")
            print(f"   Low: ${sr['range']['low_90d']:.2f}")
            print(f"   Range: {sr['range']['range_pct']:.1f}%")
            
            # Position in range
            range_position = ((current - sr['range']['low_90d']) / 
                            (sr['range']['high_90d'] - sr['range']['low_90d'])) * 100
            print(f"   Current position: {range_position:.0f}% of range")
            
            connector.disconnect()
            return True
        else:
            print("❌ Failed to calculate levels")
            connector.disconnect()
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_moving_averages():
    """Test moving average calculations"""
    print_section("TEST 4: Moving Average Analysis")
    
    try:
        connector = get_ibkr_connector()
        if not connector.connect():
            print("❌ Connection failed")
            return False
        
        manager = HistoricalDataManager(connector)
        
        symbol = "MSFT"
        print(f"Analyzing moving averages for {symbol}...\n")
        
        ma_data = manager.calculate_moving_averages(symbol, periods=[20, 50, 200])
        
        if ma_data:
            current = ma_data['current_price']
            print(f"Current Price: ${current:.2f}\n")
            
            print("Moving Averages:")
            for ma_name, ma_info in ma_data['moving_averages'].items():
                value = ma_info['value']
                distance = ma_info['distance_pct']
                position = ma_info['position']
                
                indicator = '🟢' if position == 'above' else '🔴'
                print(f"   {indicator} {ma_name.upper()}: ${value:.2f} "
                      f"({distance:+.1f}% from price)")
            
            # Check for crossovers
            if 'crossover' in ma_data:
                print("\nCrossover Analysis:")
                if ma_data['crossover'] == 'golden_cross':
                    print("   🌟 GOLDEN CROSS DETECTED!")
                    print("   50-day MA crossed above 200-day MA - Bullish Signal")
                elif ma_data['crossover'] == 'death_cross':
                    print("   ⚠️ DEATH CROSS DETECTED!")
                    print("   50-day MA crossed below 200-day MA - Bearish Signal")
                else:
                    sma_50 = ma_data['moving_averages'].get('sma_50', {}).get('value', 0)
                    sma_200 = ma_data['moving_averages'].get('sma_200', {}).get('value', 0)
                    
                    if sma_50 and sma_200:
                        if sma_50 > sma_200:
                            print("   ✓ 50-day MA above 200-day MA - Uptrend intact")
                        else:
                            print("   ✓ 50-day MA below 200-day MA - Downtrend intact")
            
            connector.disconnect()
            return True
        else:
            print("❌ Failed to calculate moving averages")
            connector.disconnect()
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_volatility():
    """Test volatility calculations"""
    print_section("TEST 5: Volatility Analysis")
    
    try:
        connector = get_ibkr_connector()
        if not connector.connect():
            print("❌ Connection failed")
            return False
        
        manager = HistoricalDataManager(connector)
        
        symbols = ["TSLA", "AAPL", "SPY"]
        print(f"Comparing volatility for: {', '.join(symbols)}\n")
        
        for symbol in symbols:
            vol = manager.get_recent_volatility(symbol, period=30)
            
            if vol:
                print(f"📊 {symbol}:")
                print(f"   Volatility: {vol['volatility_pct']:.2f}%")
                print(f"   ATR: ${vol['atr']:.2f} ({vol['atr_pct']:.2f}%)")
                print(f"   Up Days: {vol['up_days']} | Down Days: {vol['down_days']}")
                
                if vol['up_down_ratio']:
                    print(f"   Up/Down Ratio: {vol['up_down_ratio']:.2f}:1")
                
                print(f"   Largest Gain: {vol['largest_gain_pct']:+.2f}%")
                print(f"   Largest Loss: {vol['largest_loss_pct']:+.2f}%")
                
                # Risk assessment
                if vol['volatility_pct'] > 3:
                    print("   ⚠️ HIGH VOLATILITY - Higher risk")
                elif vol['volatility_pct'] < 1:
                    print("   ✓ LOW VOLATILITY - More stable")
                else:
                    print("   ✓ MODERATE VOLATILITY - Normal")
                
                print()
        
        connector.disconnect()
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_comprehensive_analysis():
    """Test comprehensive analysis"""
    print_section("TEST 6: Comprehensive Analysis")
    
    try:
        connector = get_ibkr_connector()
        if not connector.connect():
            print("❌ Connection failed")
            return False
        
        manager = HistoricalDataManager(connector)
        
        symbol = "AAPL"
        print(f"Running comprehensive analysis for {symbol}...\n")
        
        analysis = manager.get_comprehensive_analysis(symbol)
        
        if analysis:
            # Summary
            summary = analysis.get('summary', {})
            print(f"📈 OVERALL ANALYSIS:")
            print(f"   Trend: {summary.get('overall_trend', 'unknown').upper()}")
            print(f"   Strength: {summary.get('strength', 'unknown').upper()}")
            
            # Key levels
            if summary.get('key_levels'):
                print(f"\n   Key Levels:")
                for level in summary['key_levels']:
                    print(f"      • {level}")
            
            # Signals
            if summary.get('signals'):
                print(f"\n   Signals:")
                for signal in summary['signals']:
                    print(f"      • {signal}")
            
            # Save full analysis to file
            output_file = f"analysis_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_file, 'w') as f:
                json.dump(analysis, f, indent=2, default=str)
            
            print(f"\n✅ Full analysis saved to: {output_file}")
            
            connector.disconnect()
            return True
        else:
            print("❌ Analysis failed")
            connector.disconnect()
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_cache_functionality():
    """Test data caching"""
    print_section("TEST 7: Cache Functionality")
    
    try:
        connector = get_ibkr_connector()
        if not connector.connect():
            print("❌ Connection failed")
            return False
        
        manager = HistoricalDataManager(connector)
        
        symbol = "GOOGL"
        
        # First fetch (no cache)
        print(f"First fetch for {symbol} (no cache)...")
        import time
        start_time = time.time()
        df1 = manager.get_historical_data(symbol, duration="1 M")
        time1 = time.time() - start_time
        
        if df1 is not None:
            print(f"✅ Fetched {len(df1)} bars in {time1:.2f} seconds")
        
        # Second fetch (from cache)
        print(f"\nSecond fetch for {symbol} (from cache)...")
        start_time = time.time()
        df2 = manager.get_historical_data(symbol, duration="1 M")
        time2 = time.time() - start_time
        
        if df2 is not None:
            print(f"✅ Fetched {len(df2)} bars in {time2:.2f} seconds")
            print(f"   Cache speedup: {time1/time2:.1f}x faster")
        
        # Test cache clearing
        print(f"\nClearing cache for {symbol}...")
        manager.clear_cache(symbol)
        print("✅ Cache cleared")
        
        connector.disconnect()
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("  IBKR HISTORICAL DATA MANAGER - TEST SUITE")
    print("=" * 70)
    print(f"\n  Testing historical data fetching from IBKR")
    print(f"  Make sure TWS/Gateway is running and market data is subscribed")
    print()
    
    tests = [
        ("Basic Data Fetch", test_basic_data_fetch),
        ("Price Trends", test_price_trends),
        ("Support & Resistance", test_support_resistance),
        ("Moving Averages", test_moving_averages),
        ("Volatility Analysis", test_volatility),
        ("Comprehensive Analysis", test_comprehensive_analysis),
        ("Cache Functionality", test_cache_functionality)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ Test '{test_name}' crashed: {e}")
            results.append((test_name, False))
        
        # Small delay between tests
        import time
        time.sleep(2)
    
    # Summary
    print_section("TEST SUMMARY")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\nResults: {passed}/{total} tests passed\n")
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {status} - {test_name}")
    
    print("\n" + "=" * 70)
    
    if passed == total:
        print("  🎉 ALL TESTS PASSED!")
    else:
        print(f"  ⚠️ {total - passed} test(s) failed")
    
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
