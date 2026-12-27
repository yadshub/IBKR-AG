---
description: How to sync historical portfolio data from IBKR
---
1. Ensure the IBKR TWS (Trader Workstation) or IB Gateway is running and your API connection is actively enabled.
2. Trigger the historical data fetching service to poll the API for missing position-level details, specifically for end-of-year dates (e.g., December 31st) for tax reporting.
3. Validate that the downloaded data correctly populates the database and successfully updates `portfolio_history.json` and `performance_history.xml`.
4. Verify that the total asset values match the official Interactive Brokers activity statements.
