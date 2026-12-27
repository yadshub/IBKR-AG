# Enhanced IBKR Portfolio Manager 🇨🇭

Professional-grade AI-powered portfolio management dashboard for Interactive Brokers, optimized for Swiss investors.

---

## 🚀 Quick Start (Windows)

### Modern Setup (Recommended)
1. **Setup with uv**:
   ```powershell
   .\setup_uv.ps1
   ```
2. **Run with uv**:
   ```powershell
   python -m uv run python production_dashboard.py
   ```

### Legacy Setup
1. **Install dependencies**: `pip install -r requirements.txt`
2. **Setup environment**: Rename `.env.template` to `.env` and add your API keys.
3. **Connect to IBKR**: Ensure TWS/Gateway is running (Paper port: 7497).
4. **Launch**:
   ```cmd
   .\start_paper.bat
   ```
5. **Dashboard URL**: [http://localhost:5000](http://localhost:5000)

---

## 📖 Modern Documentation Suite

We have consolidated 20+ documentation files into four master guides to make managing your portfolio easier:

### 1. [Financial Goals Mastery](docs/FINANCIAL_GOALS_GUIDE.md)
*Master Swiss Pillar 3a tracking, monthly investment planning, and goal automation.*

### 2. [Portfolio Tracking & UX](docs/PORTFOLIO_TRACKING_GUIDE.md)
*Understand your enhanced position cards, menu navigation, and real-time performance metrics.*

### 3. [Historical Data & Analytics](docs/HISTORICAL_DATA_GUIDE.md)
*Leverage the IBKR historical data farm for technical analysis and trend identification.*

### 4. [Technical Setup & Operations](docs/SETUP_AND_TECHNICAL_GUIDE.md)
*Architecture details, News API setup, Swiss DA-1 tax exports, and troubleshooting.*

---

## ✨ Core Features

- **Real-time Monitoring**: WebSocket-powered live P&L and cost basis tracking.
- **Swiss Localization**: CHF currency conversions and dedicated DA-1 tax reporting.
- **AI Portfolio Advisor**: Proactive recommendations based on your unique Swiss strategy.
- **Modern Navigation**: Sidebar-based interface for fast section switching.
- **Data Persistence**: Automated snapshots in JSON and Parquet formats.

---

## ⚠️ Safety First

- Always start in **Paper Trading** mode (`.\start_paper.bat`).
- Live trading requires manual confirmation ("I UNDERSTAND").
- The developers are not responsible for financial losses. Use at your own risk.

---
*Version: 2.0 (Consolidated Docs) | February 2026*
