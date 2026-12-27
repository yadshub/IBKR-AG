# 🎯 Financial Goals Mastery Guide

This comprehensive guide covers everything from basic setup to advanced programmatic management of your financial goals in the Swiss IBKR Portfolio Manager.

---

## 🚀 Quick Start

### 🎯 Four Ways to Update Your Financial Goals

#### Method 1: Edit Configuration File (Easiest)
**Best for**: Making permanent changes to goals, targets, or user profile.
1. Open `ibkr_portfolio_manager/financial_goals.json`
2. Edit the values and save.
3. Refresh the dashboard.

#### Method 2: Use REST API (Most Flexible)
**Best for**: Automation and scripting.
```bash
curl -X POST http://localhost:5000/api/goals/update \
  -H "Content-Type: application/json" \
  -d '{"goals": {"emergency_fund": {"target": 25000}}}'
```

#### Method 3: Python Script
**Best for**: Batch updates or complex calculations.
```python
import requests
data = {"user_profile": {"current_age": 36}}
requests.post("http://localhost:5000/api/goals/update", json=data)
```

#### Method 4: Dashboard Interaction
**Best for**: Monitoring progress and visual tracking.

---

## 📝 Configuration & Management

### User Profile Settings
Edit these in `financial_goals.json` under `"user_profile"`:
- `current_age`: Update annually for accurate projections.
- `retirement_age`: Your target retirement age.
- `monthly_investment_total`: Your total savings rate across all platforms.
- `ibkr_monthly_allocation`: Portion going to IBKR.

### Adding Custom Goals
Add a new entry to the `"goals"` object in `financial_goals.json`:
```json
"vacation_fund": {
  "title": "Dream Vacation",
  "target": 8000,
  "priority": "Low",
  "enabled": true,
  "calculation_method": "portfolio_value"
}
```

### Calculation Methods
- `portfolio_value`: Uses total portfolio value (Default).
- `cash_based`: Uses cash/emergency fund portion.
- `annual_contributions`: Tracks yearly investments.
- `pillar_3a`: Specific to Swiss Pillar 3a tracking.

---

## 📊 Pre-configured Swiss Goals
The system comes with 8 ready-to-use goals optimized for the Swiss context:
1. **Emergency Fund**: 6 months of expenses (High Priority).
2. **Investment Milestones**: 10k, 50k, 100k targets.
3. **Retirement Savings**: Long-term wealth goal.
4. **Annual Investment Target**: Monthly goal x 12.
5. **Pillar 3a Contributions**: Swiss tax-advantaged maximum (Disabled by default).
6. **House Down Payment**: Long-term property goal (Disabled by default).

---

## 🔧 API Reference

### Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/goals/config` | Retrieve current configuration |
| `POST` | `/api/goals/update` | Update profile, goals, or projections |
| `POST` | `/api/goals/toggle/<key>` | Enable/Disable a specific goal |

### Example: Toggle Goal via PowerShell
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/goals/toggle/pillar_3a_contributions" -Method Post
```

---

## 🛠️ Troubleshooting

- **Goal Not Appearing?**: Check if `"enabled": true` is set in the JSON.
- **Timeline Looks Off?**: Ensure your `current_age` and `monthly_investment_total` are up to date.
- **JSON Errors?**: Use a linter to ensure your `financial_goals.json` has valid syntax.

---
*Last Updated: February 2026*
