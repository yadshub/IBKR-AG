import os
import pytest
from ib_insync import *
import nest_asyncio
import time

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1",
    reason="Requires live IBKR TWS/Gateway connection",
)

def test_news_fetch():
    nest_asyncio.apply()
    ib = IB()
    try:
        print("Connecting to IBKR...")
        ib.connect('127.0.0.1', 7496, clientId=998)
        print("Connected!")

        # 1. Qualify Contract
        contract = Forex('EURUSD')
        print(f"Qualifying {contract}...")
        ib.qualifyContracts(contract)
        print(f"Qualified: {contract}, ConId: {contract.conId}")

        # 2. Request News
        # Try generic APPL stock just to see if news works
        apple = Stock('AAPL', 'SMART', 'USD')
        ib.qualifyContracts(apple)
        print(f"Qualified AAPL: {apple.conId}")

        print(f"Requesting News for AAPL (BRFG)...")
        headlines = ib.reqHistoricalNews(apple.conId, 'BRFG', '', '', 5, None)
        print(f"Results AAPL (BRFG): {len(headlines)} items")
        for h in headlines:
            print(f" - {h.time} | {h.headline}")

        print(f"Requesting News for EURUSD (BRFG)...")
        headlines = ib.reqHistoricalNews(contract.conId, 'BRFG', '', '', 5, None)
        print(f"Results EURUSD (BRFG): {len(headlines)} items")
        for h in headlines:
            print(f" - {h.time} | {h.headline}")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        ib.disconnect()
        print("Disconnected")

if __name__ == "__main__":
    test_news_fetch()
