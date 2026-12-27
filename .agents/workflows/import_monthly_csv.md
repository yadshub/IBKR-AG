---
description: How to update history data when adding a new monthly CSV file
---
1. **Download the Statement**: Export the monthly activity statement from Interactive Brokers in CSV format.
2. **Place the File**: Drop the newly downloaded CSV file into your designated raw data folder (e.g., `data/raw/` or wherever you normally stage imports).
3. **Run the Importer**: Execute your historical data pipeline script to ingest the new statement. This should parse the new trades, dividends, and end-of-month positions.
4. **Update Aggregates**: Ensure `portfolio_history.json` and any performance XML files are successfully appended with the new month's metrics.
5. **Validation**: Check the dashboard or run your tests to verify that the ending Net Asset Value (NAV) matches your official PDF statement for that month.
