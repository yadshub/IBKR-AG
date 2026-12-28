import os
import pytest
from ib_insync import *
import sys

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1",
    reason="Requires live IBKR TWS/Gateway connection",
)

def test_connection():
    print(f"Python Version: {sys.version}")
    print("Initializing IB...")
    ib = IB()
    try:
        print("Attempting to connect to 127.0.0.1:7496...")
        ib.connect('127.0.0.1', 7496, clientId=999) # Use a distinct clientID
        print("✅ SUCCESS: Connected to IBKR!")
        
        print("Requesting Account Summary...")
        summary = ib.accountSummary()
        print(f"Received {len(summary)} summary items.")
        
        print("Requesting Positions (Detailed Check)...")
        positions = ib.portfolio() # use portfolio() for rich data, positions() is basic
        print(f"Received {len(positions)} portfolio items.")
        
        if len(positions) > 0:
            p = positions[0]
            print("\n--- SAMPLE POSITION DATA ---")
            print(f"Symbol: {p.contract.symbol}")
            print(f"Description: {p.contract.description}")
            print(f"Position: {p.position}")
            print(f"Market Price: {p.marketPrice}")
            print(f"Market Value: {p.marketValue}")
            print(f"Average Cost: {p.averageCost}")
            print(f"Unrealized PnL: {p.unrealizedPNL}")
            print(f"Realized PnL: {p.realizedPNL}")
            print("-----------------------------")
        
        print("\nRequesting Historical Data (Sparkline Check) for AAPL (US)...")
        stock_us = Stock('AAPL', 'SMART', 'USD')
        ib.qualifyContracts(stock_us)
        bars_us = ib.reqHistoricalData(
            stock_us, endDateTime='', durationStr='1 M',
            barSizeSetting='1 day', whatToShow='TRADES', useRTH=True
        )
        print(f"Received {len(bars_us)} daily bars for AAPL.")

        print("\nRequesting Historical Data (Sparkline Check) for NESN (Swiss)...")
        stock_ch = Stock('NESN', 'SMART', 'CHF') # Try SMART routing
        ib.qualifyContracts(stock_ch)
        bars_ch = ib.reqHistoricalData(
            stock_ch, endDateTime='', durationStr='1 M',
            barSizeSetting='1 day', whatToShow='TRADES', useRTH=True
        )
        print(f"Received {len(bars_ch)} daily bars for NESN.")
        
        ib.disconnect()
        print("Disconnected.")
        
    except Exception as e:
        print(f"❌ FAILURE: Could not connect. Error: {e}")

if __name__ == "__main__":
    test_connection()
