# Quick Reference Cheat Sheet 🚀

### 🛠️ Common Commands

| Task | Command |
|------|---------|
| **Start (Paper)** | `.\start_paper.bat` |
| **Start (Live)** | `.\start_live.bat` |
| **Check Logs** | `Get-Content logs/dashboard.log -Tail 20` |
| **View Goals API** | `curl http://localhost:5000/api/goals/config` |
| **Update Goal** | `curl -X POST http://localhost:5000/api/goals/update -d '{"goals": {...}}'` |

---

### 🧪 Testing & Samples

| Task | Command |
|------|---------|
| **Run All Tests** | `python -m pytest tests/` |
| **Sample Data** | `python tests/initialize_position_history.py` |
| **IBKR Connect Test**| `python tests/test_ibkr_simple.py` |
| **Historical Test** | `python tests/test_historical_data.py` |

---

### 📖 Documentation Map

| Goal | Guide to Read |
|------|---------------|
| Setting up custom goals | [FINANCIAL_GOALS_GUIDE.md](ibkr_portfolio_manager/docs/FINANCIAL_GOALS_GUIDE.md) |
| Understanding card visuals | [PORTFOLIO_TRACKING_GUIDE.md](ibkr_portfolio_manager/docs/PORTFOLIO_TRACKING_GUIDE.md) |
| Fixing "N/A" metrics | [PORTFOLIO_TRACKING_GUIDE.md](ibkr_portfolio_manager/docs/PORTFOLIO_TRACKING_GUIDE.md) |
| Technical analysis signals | [HISTORICAL_DATA_GUIDE.md](ibkr_portfolio_manager/docs/HISTORICAL_DATA_GUIDE.md) |
| Exporting DA-1 for taxes | [SETUP_AND_TECHNICAL_GUIDE.md](ibkr_portfolio_manager/docs/SETUP_AND_TECHNICAL_GUIDE.md) |
| News API Key setup | [SETUP_AND_TECHNICAL_GUIDE.md](ibkr_portfolio_manager/docs/SETUP_AND_TECHNICAL_GUIDE.md) |

---

### 🎨 Visual Legend
- 🟢 **Green**: Profit / Bullish Trend / Golden Cross
- 🔴 **Red**: Loss / Bearish Trend / Death Cross
- 📍 **Near Support**: Price within 3% of support level
- ⚠️ **Overbought**: Price >10% above 20-day SMA

---

### 📁 Important Paths
- **Config**: `ibkr_portfolio_manager/financial_goals.json`
- **History**: `ibkr_portfolio_manager/data/position_history.json`
- **Logs**: `ibkr_portfolio_manager/logs/dashboard.log`

---

### 🧹 Antigravity Maintenance
Keep your disk space clear by monitoring and cleaning up large temporary files.

| Task | Command |
|------|---------|
| **Analyze Usage** | `.\maintenance\cleanup_antigravity.ps1 -AnalyzeOnly` |
| **Cleanup (30 days)** | `.\maintenance\cleanup_antigravity.ps1 -DaysToKeep 30` |
| **Full Guide** | [MAINTENANCE_GUIDE.md](ibkr_portfolio_manager/docs/MAINTENANCE_GUIDE.md) |

---
*Last Updated: February 2026*
