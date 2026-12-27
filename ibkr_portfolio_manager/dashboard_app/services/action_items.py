"""
Action Items Service

Generates and manages actionable growth steps for portfolio optimization.
Actions are prioritized and trackable, with persistence across sessions.
"""

import logging
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import uuid

logger = logging.getLogger(__name__)

# Data file path
DATA_DIR = Path(__file__).parent.parent.parent / 'data'
ACTION_ITEMS_FILE = DATA_DIR / 'action_items.json'


class ActionItemsManager:
    """Manages actionable growth steps for portfolio optimization."""
    
    PRIORITY_IMMEDIATE = 'immediate'
    PRIORITY_SHORT_TERM = 'short_term'
    PRIORITY_MEDIUM_TERM = 'medium_term'
    
    STATUS_PENDING = 'pending'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_DISMISSED = 'dismissed'
    
    def __init__(self):
        self._ensure_data_dir()
        self.state = self._load_state()
    
    def _ensure_data_dir(self):
        """Ensure data directory exists."""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    def _load_state(self) -> Dict[str, Any]:
        """Load persisted action item state."""
        if ACTION_ITEMS_FILE.exists():
            try:
                with open(ACTION_ITEMS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading action items state: {e}")
        
        return {
            'completed': {},  # id -> timestamp
            'dismissed': {},  # id -> timestamp
            'in_progress': {},  # id -> timestamp
            'custom_items': []  # user-added items
        }
    
    def _save_state(self):
        """Persist action item state."""
        try:
            with open(ACTION_ITEMS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.state, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving action items state: {e}")
    
    def get_action_items(self, portfolio_data: Dict[str, Any], goals_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Generate and return all action items based on current portfolio state.
        
        Args:
            portfolio_data: Current portfolio data from IBKR
            goals_data: Financial goals data
            
        Returns:
            Dict with categorized action items and summary
        """
        items = []
        
        # Generate dynamic action items
        items.extend(self._generate_tax_optimization_actions(portfolio_data, goals_data))
        items.extend(self._generate_rebalancing_actions(portfolio_data))
        items.extend(self._generate_goal_milestone_actions(portfolio_data, goals_data))
        items.extend(self._generate_periodic_reminders())
        items.extend(self._generate_swiss_regulatory_actions())
        
        # Apply persisted state (completed, dismissed, in_progress)
        active_items = []
        for item in items:
            item_id = item['id']
            
            if item_id in self.state.get('completed', {}):
                item['status'] = self.STATUS_COMPLETED
                item['completed_at'] = self.state['completed'][item_id]
            elif item_id in self.state.get('dismissed', {}):
                item['status'] = self.STATUS_DISMISSED
                continue  # Don't include dismissed items
            elif item_id in self.state.get('in_progress', {}):
                item['status'] = self.STATUS_IN_PROGRESS
            else:
                item['status'] = self.STATUS_PENDING
            
            active_items.append(item)
        
        # Sort by priority and status
        priority_order = {self.PRIORITY_IMMEDIATE: 0, self.PRIORITY_SHORT_TERM: 1, self.PRIORITY_MEDIUM_TERM: 2}
        status_order = {self.STATUS_PENDING: 0, self.STATUS_IN_PROGRESS: 1, self.STATUS_COMPLETED: 2}
        
        active_items.sort(key=lambda x: (status_order.get(x['status'], 3), priority_order.get(x['priority'], 3)))
        
        # Calculate summary
        summary = {
            'pending': len([i for i in active_items if i['status'] == self.STATUS_PENDING]),
            'in_progress': len([i for i in active_items if i['status'] == self.STATUS_IN_PROGRESS]),
            'completed': len([i for i in active_items if i['status'] == self.STATUS_COMPLETED]),
            'total': len(active_items)
        }
        
        return {
            'items': active_items,
            'summary': summary,
            'last_updated': datetime.now().isoformat()
        }
    
    def complete_item(self, item_id: str) -> bool:
        """Mark an action item as completed."""
        self.state['completed'][item_id] = datetime.now().isoformat()
        self.state['in_progress'].pop(item_id, None)
        self._save_state()
        return True
    
    def dismiss_item(self, item_id: str) -> bool:
        """Dismiss an action item."""
        self.state['dismissed'][item_id] = datetime.now().isoformat()
        self.state['in_progress'].pop(item_id, None)
        self._save_state()
        return True
    
    def start_item(self, item_id: str) -> bool:
        """Mark an action item as in progress."""
        self.state['in_progress'][item_id] = datetime.now().isoformat()
        self._save_state()
        return True
    
    def reset_item(self, item_id: str) -> bool:
        """Reset an action item to pending."""
        self.state['completed'].pop(item_id, None)
        self.state['dismissed'].pop(item_id, None)
        self.state['in_progress'].pop(item_id, None)
        self._save_state()
        return True
    
    def _generate_tax_optimization_actions(self, portfolio_data: Dict, goals_data: Dict) -> List[Dict]:
        """Generate tax optimization action items."""
        items = []
        
        # Check if Pillar 3a goal is disabled
        try:
            goals_file = Path(__file__).parent.parent.parent / 'financial_goals.json'
            if goals_file.exists():
                with open(goals_file, 'r', encoding='utf-8') as f:
                    goals_config = json.load(f)
                
                pillar_3a = goals_config.get('goals', {}).get('pillar_3a_max', {})
                if not pillar_3a.get('enabled', True):
                    items.append({
                        'id': 'tax_enable_pillar_3a',
                        'category': 'tax_optimization',
                        'priority': self.PRIORITY_IMMEDIATE,
                        'title': 'Enable Pillar 3a Goal',
                        'description': 'Maximize tax-deductible Pillar 3a contributions for significant tax savings.',
                        'impact': 'Potential tax savings: ~CHF 1,750/year (25% of CHF 7,056)',
                        'action_text': 'Enable in financial_goals.json or dashboard settings',
                        'icon': 'fa-piggy-bank'
                    })
        except Exception as e:
            logger.error(f"Error checking Pillar 3a status: {e}")
        
        # Year-end tax planning (October-December)
        current_month = datetime.now().month
        if current_month >= 10:
            items.append({
                'id': f'tax_year_end_planning_{datetime.now().year}',
                'category': 'tax_optimization',
                'priority': self.PRIORITY_IMMEDIATE,
                'title': 'Year-End Tax Planning',
                'description': f'Review tax-loss harvesting opportunities before {datetime.now().year} ends.',
                'impact': 'Optimize capital gains/losses for tax efficiency',
                'action_text': 'Review positions with unrealized losses in Analytics view',
                'icon': 'fa-calculator'
            })
        
        # DA-1 reminder (January-March)
        if 1 <= current_month <= 3:
            items.append({
                'id': f'tax_da1_filing_{datetime.now().year}',
                'category': 'tax_optimization',
                'priority': self.PRIORITY_SHORT_TERM,
                'title': 'Prepare DA-1 Tax Form',
                'description': 'File DA-1 to reclaim foreign withholding tax on dividends.',
                'impact': 'Reclaim up to 15% withholding tax on foreign dividends',
                'action_text': 'Export DA-1 from Reports section',
                'icon': 'fa-file-invoice'
            })
        
        return items
    
    def _generate_rebalancing_actions(self, portfolio_data: Dict) -> List[Dict]:
        """Generate portfolio rebalancing action items."""
        items = []
        
        # Calculate current allocation from positions
        positions = portfolio_data.get('positions', [])
        if not positions:
            return items
        
        total_value = sum(p.get('marketValue', 0) for p in positions)
        if total_value <= 0:
            return items
        
        # Calculate ETF vs Stock allocation
        etf_symbols = ['CHSPI.SW', 'CHSPI', 'VT', 'VOO', 'VTI']
        etf_value = 0
        stock_value = 0
        
        for pos in positions:
            symbol = pos.get('symbol', '')
            value = pos.get('marketValue', 0)
            
            if any(etf in symbol.upper() for etf in etf_symbols):
                etf_value += value
            else:
                stock_value += value
        
        if total_value > 0:
            etf_pct = (etf_value / total_value) * 100
            stock_pct = (stock_value / total_value) * 100
            
            # Target: 67% ETF / 33% stocks
            target_etf = 67
            target_stock = 33
            drift = abs(etf_pct - target_etf)
            
            if drift > 5:
                direction = "more ETFs" if etf_pct < target_etf else "more stocks"
                items.append({
                    'id': 'rebalance_allocation_drift',
                    'category': 'rebalancing',
                    'priority': self.PRIORITY_SHORT_TERM,
                    'title': 'Allocation Drift Detected',
                    'description': f'Current: {etf_pct:.0f}% ETF / {stock_pct:.0f}% stocks — Target: {target_etf}/{target_stock}',
                    'impact': f'Consider allocating next investment to {direction}',
                    'action_text': 'Review allocation in Analytics view',
                    'icon': 'fa-balance-scale'
                })
        
        # Monthly investment reminder (if it's investment day - e.g., 1st or 15th)
        day_of_month = datetime.now().day
        if day_of_month <= 5:
            items.append({
                'id': f'rebalance_monthly_investment_{datetime.now().strftime("%Y_%m")}',
                'category': 'rebalancing',
                'priority': self.PRIORITY_IMMEDIATE,
                'title': 'Monthly Investment Due',
                'description': 'Time for your CHF 300 monthly IBKR investment.',
                'impact': 'Stay on track with your CHF 10,656 annual investment goal',
                'action_text': 'Execute monthly buy order',
                'icon': 'fa-calendar-check'
            })
        
        return items
    
    def _generate_goal_milestone_actions(self, portfolio_data: Dict, goals_data: Dict) -> List[Dict]:
        """Generate goal milestone action items."""
        items = []
        
        if not goals_data or 'goals' not in goals_data:
            return items
        
        for goal_key, goal in goals_data.get('goals', {}).items():
            progress = goal.get('progress', 0)
            target = goal.get('target', 0)
            current = goal.get('current', 0)
            title = goal.get('title', goal_key)
            
            # Approaching milestone (90%+)
            if 90 <= progress < 100:
                remaining = target - current
                items.append({
                    'id': f'goal_approaching_{goal_key}',
                    'category': 'goal_milestone',
                    'priority': self.PRIORITY_SHORT_TERM,
                    'title': f'Approaching: {title}',
                    'description': f'You\'re {progress:.0f}% of the way to your goal!',
                    'impact': f'Only CHF {remaining:,.0f} remaining',
                    'action_text': 'Keep up the momentum!',
                    'icon': 'fa-flag-checkered'
                })
            
            # Goal achieved
            elif progress >= 100:
                items.append({
                    'id': f'goal_achieved_{goal_key}',
                    'category': 'goal_milestone',
                    'priority': self.PRIORITY_MEDIUM_TERM,
                    'title': f'🎉 Achieved: {title}',
                    'description': 'Congratulations! You\'ve reached this milestone.',
                    'impact': 'Consider setting a new target',
                    'action_text': 'Review and update goals',
                    'icon': 'fa-trophy'
                })
        
        return items
    
    def _generate_periodic_reminders(self) -> List[Dict]:
        """Generate periodic reminder action items."""
        items = []
        
        # Weekly AI review reminder
        items.append({
            'id': 'reminder_weekly_ai_review',
            'category': 'periodic',
            'priority': self.PRIORITY_MEDIUM_TERM,
            'title': 'Review AI Recommendations',
            'description': 'Check your AI Wealth Manager for personalized insights.',
            'impact': 'Stay informed about portfolio optimization opportunities',
            'action_text': 'Go to AI Analysis section',
            'icon': 'fa-robot'
        })
        
        # Monthly portfolio review
        if datetime.now().day <= 7:
            items.append({
                'id': f'reminder_monthly_review_{datetime.now().strftime("%Y_%m")}',
                'category': 'periodic',
                'priority': self.PRIORITY_SHORT_TERM,
                'title': 'Monthly Portfolio Review',
                'description': 'Take 15 minutes to review your portfolio performance.',
                'impact': 'Track progress and identify opportunities',
                'action_text': 'Review Analytics and Positions',
                'icon': 'fa-chart-line'
            })
        
        return items
    
    def _generate_swiss_regulatory_actions(self) -> List[Dict]:
        """Generate Swiss regulatory action items."""
        items = []
        
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        # Tax filing season (February-March)
        if 2 <= current_month <= 4:
            items.append({
                'id': f'swiss_tax_filing_{current_year}',
                'category': 'swiss_regulatory',
                'priority': self.PRIORITY_SHORT_TERM,
                'title': 'Swiss Tax Filing Preparation',
                'description': f'Prepare documents for {current_year - 1} tax declaration.',
                'impact': 'Ensure accurate reporting and maximize deductions',
                'action_text': 'Export Wealth Statement from Reports',
                'icon': 'fa-landmark'
            })
        
        # Pillar 3a contribution deadline (December)
        if current_month == 12:
            items.append({
                'id': f'swiss_3a_deadline_{current_year}',
                'category': 'swiss_regulatory',
                'priority': self.PRIORITY_IMMEDIATE,
                'title': 'Pillar 3a Contribution Deadline',
                'description': f'Last chance to maximize {current_year} Pillar 3a contributions (CHF 7,056 max).',
                'impact': 'Tax deduction deadline is December 31st',
                'action_text': 'Verify 3a contributions are on track',
                'icon': 'fa-hourglass-end'
            })
        
        return items


# Singleton instance
_action_items_manager = None


def get_action_items_manager() -> ActionItemsManager:
    """Get or create the ActionItemsManager singleton."""
    global _action_items_manager
    if _action_items_manager is None:
        _action_items_manager = ActionItemsManager()
    return _action_items_manager
