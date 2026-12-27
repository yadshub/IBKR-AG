#!/usr/bin/env python3
"""
Quick test to verify historical data is being added to positions
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'ibkr_portfolio_manager'))

from ibkr_connector import get_ibkr_connector
from historical_data_manager import HistoricalDataManager
from production_dashboard import enhance_position_with_historical_data

def test_position_enhancement():
    """Test that positions are enhanced with historical data"""
    
    print("\n" + "="*80)
    print("TESTING POSITION ENHANCEMENT WITH HISTORICAL DATA")
    print("="*80 + "\n")
    
    # Connect to IBKR
    connector = get_ibkr_connector()
    
    if not connector.connect():
        print("❌ Failed to connect to IBKR")
        print("\n⚠️  Make sure TWS or IB Gateway is running!")
        return
    
    print("✓ Connected to IBKR\n")
    
    # Get actual portfolio data
    portfolio = connector.get_portfolio_data()
    positions = portfolio.get('positions', [])
    
    if not positions:
        print("⚠️  No positions found in portfolio")
        print("   Using sample position for testing...")
        positions = [
            {
                'Symbol': 'AAPL',
                'Position': 10,
                'Market Price': 175.20,
                'Market Value': 1752.00,
                'Average Cost': 168.50
            }
        ]
    
    print(f"Found {len(positions)} position(s) to test:\n")
    
    # Test enhancement for each position
    hist_manager = HistoricalDataManager(connector)
    
    for i, pos in enumerate(positions[:3], 1):  # Test first 3 positions
        symbol = pos.get('Symbol', 'Unknown')
        
        print(f"\n{i}. Testing {symbol}")
        print("-" * 60)
        
        # Show original position data
        print(f"   Original position keys: {list(pos.keys())}")
        print(f"   Has 'historical_data'? {('historical_data' in pos)}")
        
        # Enhance with historical data
        print(f"\n   Calling enhance_position_with_historical_data()...")
        enhanced = enhance_position_with_historical_data(symbol, hist_manager)
        
        if enhanced and 'historical_data' in enhanced:
            print(f"   ✓ Enhancement returned data")
            
            hist_data = enhanced['historical_data']
            print(f"\n   Historical data sections:")
            
            # Check trends
            if 'trends' in hist_data:
                trends = hist_data['trends']
                print(f"      📈 Trends:")
                print(f"         7d: {trends.get('7d_change', 0):+.2f}%")
                print(f"         30d: {trends.get('30d_change', 0):+.2f}%")
                print(f"         90d: {trends.get('90d_change', 0):+.2f}%")
            else:
                print(f"      ❌ No trends section")
            
            # Check moving averages
            if 'moving_averages' in hist_data:
                mas = hist_data['moving_averages']
                print(f"      📉 Moving Averages:")
                print(f"         SMA 20: ${mas.get('sma_20', 0):.2f} ({mas.get('sma_20_position', 'unknown')})")
                print(f"         SMA 50: ${mas.get('sma_50', 0):.2f} ({mas.get('sma_50_position', 'unknown')})")
                print(f"         SMA 200: ${mas.get('sma_200', 0):.2f} ({mas.get('sma_200_position', 'unknown')})")
                
                if mas.get('sma_20', 0) == 0 and mas.get('sma_50', 0) == 0:
                    print(f"         ⚠️  WARNING: MAs are zero!")
            else:
                print(f"      ❌ No moving_averages section")
            
            # Check key levels
            if 'key_levels' in hist_data:
                levels = hist_data['key_levels']
                print(f"      🎯 Key Levels:")
                print(f"         Resistance: ${levels.get('resistance_r1', 0):.2f}")
                print(f"         Support: ${levels.get('support_s1', 0):.2f}")
            else:
                print(f"      ❌ No key_levels section")
            
            # Now merge it into position
            pos.update(enhanced)
            print(f"\n   Position after update:")
            print(f"      Keys: {list(pos.keys())}")
            print(f"      Has 'historical_data'? {('historical_data' in pos)}")
            
        else:
            print(f"   ❌ Enhancement returned empty or no data")
            print(f"      Result: {enhanced}")
    
    print("\n" + "="*80)
    print("SIMULATION: What dashboard sends to browser")
    print("="*80 + "\n")
    
    # Simulate what the dashboard would send
    print("Position object that would be sent via SocketIO:\n")
    
    if positions:
        test_pos = positions[0]
        symbol = test_pos.get('Symbol', 'Unknown')
        
        # Enhance it
        enhanced = enhance_position_with_historical_data(symbol, hist_manager)
        if enhanced:
            test_pos.update(enhanced)
        
        print(f"Symbol: {symbol}")
        print(f"Keys available in JavaScript: {list(test_pos.keys())}")
        
        if 'historical_data' in test_pos:
            print(f"\n✓ historical_data exists!")
            print(f"  Can access: pos.historical_data")
            print(f"  Sections: {list(test_pos['historical_data'].keys())}")
            
            # Show how to access in template
            print(f"\nTemplate conditional would be:")
            print(f"  ${{pos.historical_data ? 'YES' : 'NO'}}")
            print(f"  Result: YES (sections will display)")
        else:
            print(f"\n❌ historical_data MISSING!")
            print(f"  Template conditional would be:")
            print(f"  ${{pos.historical_data ? 'YES' : 'NO'}}")
            print(f"  Result: NO (sections will NOT display)")
    
    print("\n" + "="*80)
    print("DIAGNOSIS")
    print("="*80 + "\n")
    
    if positions and 'historical_data' in positions[0]:
        print("✅ Position enhancement is WORKING")
        print("✅ Historical data is being added to positions")
        print("✅ Template should display the sections")
        print("\n💡 If you still don't see it in browser:")
        print("   1. Hard refresh browser (Ctrl+F5)")
        print("   2. Check browser console for errors (F12)")
        print("   3. Verify IBKR is connected in dashboard")
        print("   4. Click 'Request Update' button to refresh data")
    else:
        print("❌ Position enhancement is NOT working")
        print("❌ Historical data is NOT being added")
        print("\n💡 Possible causes:")
        print("   1. IBKR not connected")
        print("   2. Enhancement function failing silently")
        print("   3. Contract info not detected correctly")
    
    connector.disconnect()
    print()

if __name__ == '__main__':
    test_position_enhancement()
