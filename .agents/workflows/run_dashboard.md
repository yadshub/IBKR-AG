---
description: Start the IBKR Portfolio Manager Dashboard (Paper or Live mode)
---

1. **Pre-flight Check**:
Ensure your Interactive Brokers TWS or Gateway is running and API access is enabled.
- Paper Trading Port: 7497
- Live Trading Port: 7496

2. **Option A: Run in Paper Trading Mode (Safe)**:
Use this for testing and simulated trading.
`$env:IBKR_PORT=7497; $env:TRADING_MODE='paper'; python -m uv run --project .\ibkr_portfolio_manager\ python .\ibkr_portfolio_manager\production_dashboard.py`

3. **Option B: Run in Live Trading Mode (REAL MONEY)**:
> [!CAUTION]
> This connects to your live account. Real money will be used for trades.
> ONLY proceed if you have typed 'I UNDERSTAND' in the chat.

`$env:IBKR_PORT=7496; $env:TRADING_MODE='live'; python -m uv run --project .\ibkr_portfolio_manager\ python .\ibkr_portfolio_manager\production_dashboard.py`

4. **Verify**:
The dashboard should be available at [http://localhost:5000](http://localhost:5000).
