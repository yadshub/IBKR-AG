---
name: Import Monthly Performance XML
description: How to process a new IBKR Flex Query XML containing historical performance and update the dashboard monthly history.
---

## Purpose
This skill provides instructions for the Antigravity agent on how to update the internal portfolio history using an XML file (such as `performance_history.xml`) that the user downloaded from Interactive Brokers.

## Instructions for AI Agent
When the user asks to "update the performance data based on the new performance history" or "import new XML history":
1. Verify the location of the XML file (typically `F:\GitRepo\IBKR Antigravity\ibkr_portfolio_manager\data\historical\performance_history.xml`).
2. Run the `HistoryManager` python script to parse the XML and generate the required monthly JSON fragments.
   - You can execute the following Python one-liner to perform the import:
     ```python
     python -c "import sys; sys.path.append('f:\\GitRepo\\IBKR\\ibkr_portfolio_manager'); from dashboard_app.services.history_manager import get_history_manager; hm = get_history_manager(); res = hm.import_ibkr_xml(r'F:\GitRepo\IBKR Antigravity\ibkr_portfolio_manager\data\historical\performance_history.xml'); print('Import Success:', res)"
     ```
3. Check the command output to ensure it correctly prints the number of data points successfully imported.
4. After importing, determine which monthly JSON files were updated and their new record counts.
   - You can execute a quick Python snippet to list files modified in the last 2 minutes in `data/monthly_history` and output their lengths:
     ```python
     python -c "import os, json, time; d=r'f:\GitRepo\IBKR\ibkr_portfolio_manager\data\monthly_history'; [print(f'{f}: {len(json.load(open(os.path.join(d,f))))} records') for f in os.listdir(d) if f.endswith('.json') and time.time() - os.path.getmtime(os.path.join(d,f)) < 120]"
     ```
5. Return this list of updated files and their record counts to the user in your final response.
6. Remind the user that they may need to restart the dashboard (`python production_dashboard.py`) for the new history to be reflected on the performance charts.

## Common Pitfalls
- The XML structure from IBKR can be messy. Ensure that the XML contains the `EquitySummaryByReportDateInBase` container, which `HistoryManager` parses.
- If the import fails or reports `0 XML data points`, verify the exact structure of the XML or write a quick debug script to see why `import_ibkr_xml` didn't find the `reportDate` and `total` attributes.
