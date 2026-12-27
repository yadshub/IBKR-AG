# 📊 Portfolio Tracking & UX Guide

Master the visual interface and real-time tracking capabilities of your IBKR Portfolio Dashboard.

---

## 🧭 Menu Navigation System

The dashboard uses a sidebar-based navigation system to organize information logically and reduce scrolling.

### Sidebar Sections
- **MAIN**: Overview, Positions, AI Analysis.
- **PLANNING**: Financial Goals, Scenario Testing.
- **ANALYTICS**: Smart Alerts, Performance Charts.
- **TOOLS**: Market News, Activity Logs.

### Pro Tips
- **Toggle Sidebar**: Click the `☰` button in the top-left to hide/show the menu.
- **Mobile Friendly**: The menu auto-collapses on small screens to maximize space.
- **Instant Switching**: Sections use fade transitions for a premium SPA (Single Page Application) feel.

---

## 📋 Enhanced Position Cards

Each position in your portfolio is represented by an intelligent card that tracks historical performance and technical levels.

### Card Layout breakdown
- **Header**: Symbol, Shares, and Real-time P&L.
- **Historical Analysis**: 7d, 30d, and 90d performance trends.
- **Technical Levels**: Support and Resistance (R1/S1) markers.
- **Volatility**: Average True Range (ATR) and daily volatility metrics.

### Technical Analysis Flags
| Flag | Meaning |
|------|---------|
| 🟢 Golden Cross | 50-day MA crossed above 200-day MA (Bullish) |
| 🔴 Death Cross | 50-day MA crossed below 200-day MA (Bearish) |
| 📍 Near Support | Price within 3% of calculated support |
| ⚠️ Overbought | Price >10% above its 20-day Moving Average |

---

## 🔍 Data Collection & History

The system automatically tracks your positions and stores snapshots in `ibkr_portfolio_manager/data/position_history.json`.

- **Update Frequency**: Position snapshots are taken daily after market close.
- **Historical Depth**: Default lookback is 90 trading days for accurate technical analysis.
- **Storage**: JSON-based storage ensures portability and ease of backup.

---

## 🛠️ Troubleshooting Metrics

### Common Issue: "N/A" Displayed on Cards
If you see "N/A" for performance metrics or technical levels:
1. **Empty History**: The system needs historical data. Ensure IBKR has been connected for at least 24 hours.
2. **Missing Market Data**: Ensure you have the appropriate "Level 1" data subscriptions for the symbol.
3. **Quick Fix**: Run the initialization script to generate sample history for visual testing:
   ```bash
   python tests/initialize_position_history.py
   ```

### Metric Inaccuracies
- **Timezone Alignment**: Ensure your system clock matches your trading region.
- **Ticker Mapping**: Some Swiss tickers (like CHSPI) require specific IBKR Smart Routing settings.

---
*Last Updated: February 2026*
