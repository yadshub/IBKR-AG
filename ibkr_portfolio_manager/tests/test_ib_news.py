import os
import pytest
from ib_insync import *
import nest_asyncio

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1",
    reason="Requires live IBKR TWS/Gateway connection",
)

def test_news():
    nest_asyncio.apply()
    ib = IB()
    try:
        print("Connecting to IBKR...")
        # Use default port 7496 or 7497 (paper) - trying 7496 first as per config default assumption
        # Note: User's system seems to be using 7496 per ibkr_connector.py default
        ib.connect('127.0.0.1', 7496, clientId=999) 
        print("Connected!")

        print("\nRequesting News Providers...")
        providers = ib.reqNewsProviders()
        print(f"Found {len(providers)} providers:")
        for p in providers:
            print(f" - {p.code}: {p.name}")

        # Construct codes string
        codes = '+'.join(p.code for p in providers) if providers else 'BRFG+DJNL+IBWIRE'
        print(f"\nRequesting Historical News (Generic) using codes: {codes}")
        
        # Try fetching news for a generic contract or just broad market
        # Using a dummy contract or None sometimes works for broad news depending on API version
        # Actually reqHistoricalNews takes (conId, providerCodes, startDateTime, endDateTime, totalResults, historicalChartOptions)
        # We can pass conId=0 for broad market? Or need a specific contract.
        # Let's try getting news for SMI (Swiss Market Index) to see if we get Swiss news
        
        smi = Index('SMI', 'EBS', 'CHF')
        ib.qualifyContracts(smi)
        print(f"\nQualified SMI Contract: {smi}")
        
        headlines = ib.reqHistoricalNews(smi.conId, codes, '', '', 5, None)
        print(f"\nFound {len(headlines)} headlines for SMI:")
        for h in headlines:
            print(f" - [{h.time}] {h.providerCode}: {h.headline}")

        # Also try broad market if possible (using strict codes might be needed)
        # Often Broad Tape news doesn't need a specific contract? 
        # API requires conId. 
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        ib.disconnect()
        print("\nDisconnected.")

if __name__ == "__main__":
    test_news()
