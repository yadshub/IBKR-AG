#!/usr/bin/env python3
"""
Initialize position history with sample data to demonstrate metrics
This creates historical data for the position tracker so you can see today's and weekly metrics
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

# Path to position history file
data_file = Path(__file__).parent / 'ibkr_portfolio_manager' / 'data' / 'position_history.json'
data_file.parent.mkdir(parents=True, exist_ok=True)

# Sample positions (adjust these to match your actual positions)
positions = {
    'AAPL': {
        'base_value': 2628.00,
        'base_price': 175.20,
        'volatility': 0.02  # 2% daily volatility
    },
    'GOOGL': {
        'base_value': 1142.40,
        'base_price': 142.80,
        'volatility': 0.025
    },
    'TSLA': {
        'base_value': 2986.80,
        'base_price': 248.90,
        'volatility': 0.04  # More volatile
    },
    'MSFT': {
        'base_value': 8462.50,
        'base_price': 338.50,
        'volatility': 0.015
    }
}

# Generate historical data
history = {}

for symbol, data in positions.items():
    history[symbol] = {'daily': {}, 'intraday': {}}
    
    base_value = data['base_value']
    base_price = data['base_price']
    volatility = data['volatility']
    
    # Generate data for the last 10 days (including today)
    for days_ago in range(9, -1, -1):
        date = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
        
        # Calculate values with some randomness
        import random
        day_factor = 1 + random.uniform(-volatility, volatility)
        
        open_value = base_value * day_factor * random.uniform(0.98, 1.00)
        close_value = base_value * day_factor * random.uniform(1.00, 1.02)
        high_value = max(open_value, close_value) * random.uniform(1.00, 1.01)
        low_value = min(open_value, close_value) * random.uniform(0.99, 1.00)
        
        open_price = base_price * day_factor * random.uniform(0.98, 1.00)
        close_price = base_price * day_factor * random.uniform(1.00, 1.02)
        
        history[symbol]['daily'][date] = {
            'open_value': round(open_value, 2),
            'open_price': round(open_price, 2),
            'open_time': '09:30:00',
            'close_value': round(close_value, 2),
            'close_price': round(close_price, 2),
            'close_time': '16:00:00',
            'high_value': round(high_value, 2),
            'low_value': round(low_value, 2)
        }

# Save to file
with open(data_file, 'w') as f:
    json.dump(history, f, indent=2)

print(f"✅ Position history initialized!")
print(f"📁 File: {data_file}")
print(f"📊 Symbols: {', '.join(history.keys())}")
print(f"📅 Days of data: 10")
print(f"\nNow restart the dashboard to see today's and weekly metrics!")
print(f"Command: .\\start_dashboard.bat")
