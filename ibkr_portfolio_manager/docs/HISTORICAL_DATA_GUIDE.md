# 📈 Historical Data & Analytics Guide

Learn how to leverage IBKR's historical data farm to generate technical analysis and trend insights for your portfolio.

---

## 🎯 System Capabilities

The `HistoricalDataManager` provides high-performance access to IBKR's historical bars with intelligent caching.

### 1. Technical Indicators
- **Moving Averages (SMA)**: 20-day, 50-day, and 200-day calculations.
- **Support & Resistance**: Pivot points and 90-day range analysis.
- **Trend Detection**: Crossover signals (Golden/Death Cross).
- **Volatility**: Average True Range (ATR) and daily percentage swings.

### 2. Multi-Timeframe Analysis
Request data for various periods to confirm trends across different horizons:
- `1 Month` for short-term noise reduction.
- `6 Months` for medium-term trend identification (Recommended).
- `1 Year` for annual context and major support/resistance.

---

## 🚀 Technical Implementation

### Module Components
- `historical_data_manager.py`: The core engine (>700 lines) handling API calls and technical math.
- `historical_data/`: A dedicated cache directory storing data in high-performance **Parquet** format.

### Intelligent Caching
The system uses a 3-tier caching strategy to avoid IBKR pacing violations:
1. **Memory Cache**: Instant retrieval for active dashboard sessions.
2. **Disk Cache**: Persistent Parquet files for daily use.
3. **IBKR API**: Request new data only when cache expires (default 1 hour).

---

## 🛠️ Usage for Developers

### Basic Data Retrieval
```python
from historical_data_manager import HistoricalDataManager

# Get historical data with 1-day bar size
manager = HistoricalDataManager(ibkr_connector)
df = manager.get_historical_data('AAPL', duration='6 M', bar_size='1 day')
```

### Comprehensive Analysis
Retrieve all technical signals in a single call:
```python
analysis = manager.get_comprehensive_analysis('AAPL')
summary = analysis['summary']
print(f"Overall Trend: {summary['overall_trend']}")
```

---

## ⚠️ Important Considerations

- **Pacing Violations**: IBKR limits the number of historical requests. Batch your requests and use the built-in cache.
- **Market Data Permissions**: Historical data requires an active market data subscription for the specific exchange (e.g., US Equity Bundle).
- **Time Gaps**: Data is only available for symbols where the contract details can be uniquely identified.

---
*Last Updated: February 2026*
