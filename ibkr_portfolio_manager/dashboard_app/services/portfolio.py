
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PositionTracker:
    """Track historical position data for intraday and weekly metrics"""
    
    def __init__(self, data_dir: Path = None):
        if data_dir is None:
            # Default to parent's data directory if not specified
            self.data_file = Path(__file__).parent.parent.parent / 'data' / 'position_history.json'
        else:
            self.data_file = data_dir / 'position_history.json'
            
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        self.history = self._load_history()
        
    def _load_history(self) -> Dict:
        """Load position history from file"""
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Could not load position history: {e}")
        return {}
    
    def _save_history(self):
        """Save position history to file"""
        try:
            with open(self.data_file, 'w') as f:
                json.dump(self.history, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save position history: {e}")
    
    def update_position(self, symbol: str, market_value: float, market_price: float):
        """Update position with current values"""
        now = datetime.now()
        today = now.strftime('%Y-%m-%d')
        current_time = now.strftime('%H:%M:%S')
        
        if symbol not in self.history:
            self.history[symbol] = {
                'daily': {},
                'intraday': {}
            }
        
        # Track daily values (store first value as open, last as close)
        if today not in self.history[symbol]['daily']:
            self.history[symbol]['daily'][today] = {
                'open_value': market_value,
                'open_price': market_price,
                'open_time': current_time,
                'close_value': market_value,
                'close_price': market_price,
                'close_time': current_time,
                'high_value': market_value,
                'low_value': market_value
            }
        else:
            # Update close and high/low
            day_data = self.history[symbol]['daily'][today]
            day_data['close_value'] = market_value
            day_data['close_price'] = market_price
            day_data['close_time'] = current_time
            day_data['high_value'] = max(day_data['high_value'], market_value)
            day_data['low_value'] = min(day_data['low_value'], market_value)
        
        # Keep only last 30 days
        dates = sorted(self.history[symbol]['daily'].keys())
        if len(dates) > 30:
            for old_date in dates[:-30]:
                del self.history[symbol]['daily'][old_date]
        
        self._save_history()
    
    def get_position_metrics(self, symbol: str, current_value: float, current_price: float) -> Dict:
        """Get enhanced metrics for a position"""
        metrics = {
            'today_open_value': None,
            'today_open_price': None,
            'today_change_value': None,
            'today_change_pct': None,
            'week_open_value': None,
            'week_open_price': None,
            'week_change_value': None,
            'week_change_pct': None,
            'week_high': None,
            'week_low': None
        }
        
        if symbol not in self.history:
            return metrics
        
        today = datetime.now().strftime('%Y-%m-%d')
        week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        
        # Today's metrics
        if today in self.history[symbol]['daily']:
            today_data = self.history[symbol]['daily'][today]
            metrics['today_open_value'] = today_data['open_value']
            metrics['today_open_price'] = today_data['open_price']
            metrics['today_change_value'] = current_value - today_data['open_value']
            if today_data['open_value'] > 0:
                metrics['today_change_pct'] = (metrics['today_change_value'] / today_data['open_value']) * 100
        
        # Weekly metrics
        daily_history = self.history[symbol]['daily']
        dates = sorted([d for d in daily_history.keys() if d >= week_ago])
        
        if dates:
            # Week open from first day in range
            week_open_data = daily_history[dates[0]]
            metrics['week_open_value'] = week_open_data['open_value']
            metrics['week_open_price'] = week_open_data['open_price']
            metrics['week_change_value'] = current_value - week_open_data['open_value']
            if week_open_data['open_value'] > 0:
                metrics['week_change_pct'] = (metrics['week_change_value'] / week_open_data['open_value']) * 100
            
            # Week high/low
            metrics['week_high'] = max(daily_history[d]['high_value'] for d in dates)
            metrics['week_low'] = min(daily_history[d]['low_value'] for d in dates)
            
            # Sparkline Data (Last 30 days close prices, sorted by date)
            # Ensure we have at least 2 points for a line
            all_dates = sorted(daily_history.keys())
            metrics['sparkline'] = [daily_history[d]['close_price'] for d in all_dates]
        
        return metrics

# Singleton instance
position_tracker = PositionTracker()
