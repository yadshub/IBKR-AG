from ib_insync import *
import nest_asyncio
import time

nest_asyncio.apply()

def test_pnl():
    ib = IB()
    try:
        print("Connecting to IBKR...")
        ib.connect('127.0.0.1', 7496, clientId=997)
        print("Connected!")

        # Get account
        accounts = ib.managedAccounts()
        print(f"Accounts: {accounts}")
        if not accounts:
            print("No accounts found.")
            return

        account = accounts[0]
        print(f"Requesting PnL for {account}...")
        
        # Subscribe to PnL
        pnl = ib.reqPnL(account)
        
        print("Waiting for PnL updates (5s)...")
        # We need to run the loop to get updates
        start = time.time()
        while time.time() - start < 5:
            ib.sleep(1)
            print(f"PnL: {pnl}")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        ib.disconnect()
        print("Disconnected.")

if __name__ == "__main__":
    test_pnl()
