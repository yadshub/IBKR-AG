# ⚙️ Technical Setup & Operations Guide

The master manual for architecture, configuration, and advanced operations of the IBKR Portfolio Manager.

---

## 🏛️ System Architecture

The dashboard is built on a 4-tier modular architecture:
1. **Client Tier**: Responsive web interface using vanilla JS and CSS.
2. **Application Tier**: Flask + SocketIO for real-time data streaming.
3. **Integration Tier**: IBKR API (via `ib_insync`) and external News APIs.
4. **Data Tier**: JSON and Parquet files for position tracking and goals history.

### Data Flow
`IBKR TWS` → `Connector` → `Processors (Math)` → `SocketIO` → `Web UI`

---

## 🚀 Getting Started

### Prerequisites
- **Python**: 3.8+
- **IBKR TWS/Gateway**: Must be running with API enabled (Port 7497/7496).
- **Market Data**: Subscriptions for your traded symbols (e.g., US Equity Bundle).

### Start Commands
```powershell
# Paper Trading (Recommended)
.\start_paper.bat

# Manual Startup
python production_dashboard.py
```

---

## 🇨🇭 Swiss Tax & Exports

The system includes a specialized export engine for Swiss financial reporting.

### DA-1 Swiss Tax Export
Generate the required documentation for "Foreign Securities and Income":
1. Navigate to the **ANALYTICS** section.
2. Select **Export DA-1**.
3. Output includes ISINs, Market Value in USD/CHF, and Unrealized P&L.
4. *Note: Exchange rates are approximate; verify with official FTA rates.*

### Export Formats
- **JSON/CSV**: For advanced spreadsheet analysis.
- **Excel (.xlsx)**: Formatted reports with charts.
- **Text Report**: Human-readable summaries.

---

## 📡 External API Integration

### News & Sentiment Analysis
Enable news monitoring by obtaining API keys from:
- [NewsAPI.org](https://newsapi.org/)
- [Alpha Vantage](https://www.alphavantage.co/)
- [Finnhub](https://finnhub.io/)

Add these to your `.env` file or environment variables to activate the **TOOLS > Market News** section.

---

## 🛠️ Advanced Troubleshooting

### Market Data Permissions Issue
If you see "Permission Denied" for Swiss stocks (CHSPI, NESN):
- **Problem**: IBKR requires specific subscriptions for SIX Swiss Exchange data.
- **Solution A**: Subscribe to "SIX Swiss Exchange" in TWS (approx. CHF 1.50/mo).
- **Solution B**: The dashboard implements a **Yahoo Finance Fallback** for delayed prices when IBKR data is missing.

### Module Not Found Errors
Ensure all dependencies are installed:
```bash
pip install flask flask-socketio ib_insync pandas-ta textblob aiohttp
```

---

## 🗺️ Engineering Roadmap (Next Level)

Based on current feedback and system modularity, the next evolution includes:
- **Mobile App Integration**: Native React Native companion app.
- **AI Price Prediction**: LSTM-based forecasting for top-5 positions.
- **Multi-Broker Support**: Integration with DEGIRO or FlowBank.
- **Automated Rebalancing**: One-click execution of AI recommended trades.

---
*Last Updated: February 2026*
