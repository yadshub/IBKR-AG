
import json
import logging
import os
from datetime import datetime
import uuid

logger = logging.getLogger(__name__)

class RemittanceManager:
    def __init__(self, data_dir='data'):
        self.data_dir = data_dir
        self.data_file = os.path.join(data_dir, 'remittances.json')
        self.ensure_data_file()

    def ensure_data_file(self):
        """Ensure the data directory and JSON file exist."""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        
        if not os.path.exists(self.data_file):
            self._save_data({'transactions': []})

    def _load_data(self):
        """Load remittance data from JSON file."""
        try:
            with open(self.data_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading remittance data: {e}")
            return {'transactions': []}

    def _save_data(self, data):
        """Save remittance data to JSON file."""
        try:
            with open(self.data_file, 'w') as f:
                json.dump(data, f, indent=4)
            return True
        except Exception as e:
            logger.error(f"Error saving remittance data: {e}")
            return False

    def add_transaction(self, transaction_data):
        """Add a new remittance transaction."""
        data = self._load_data()
        
        new_transaction = {
            'id': str(uuid.uuid4()),
            'date': transaction_data.get('date', datetime.now().strftime('%Y-%m-%d')),
            'amount_chf': float(transaction_data.get('amount_chf', 0)),
            'rate': float(transaction_data.get('rate', 0)),
            'amount_inr': float(transaction_data.get('amount_chf', 0)) * float(transaction_data.get('rate', 0)),
            'category': transaction_data.get('category', 'family_support'),
            'destination': transaction_data.get('destination', ''),
            'notes': transaction_data.get('notes', ''),
            'created_at': datetime.now().isoformat()
        }
        
        data['transactions'].append(new_transaction)
        
        # Sort by date (newest first)
        data['transactions'].sort(key=lambda x: x['date'], reverse=True)
        
        if self._save_data(data):
            return new_transaction
        return None

    def delete_transaction(self, transaction_id):
        """Delete a transaction by ID."""
        data = self._load_data()
        original_count = len(data['transactions'])
        
        data['transactions'] = [t for t in data['transactions'] if t['id'] != transaction_id]
        
        if len(data['transactions']) < original_count:
            self._save_data(data)
            return True
        return False

    def get_all_transactions(self):
        """Get all transactions."""
        return self._load_data()['transactions']

    def get_summary_stats(self, year=None):
        """Get summary statistics for remittances."""
        data = self._load_data()
        transactions = data['transactions']
        
        if year:
            transactions = [t for t in transactions if t['date'].startswith(str(year))]
            
        total_chf = sum(t['amount_chf'] for t in transactions)
        total_inr = sum(t['amount_inr'] for t in transactions)
        
        # Category split
        categories = {}
        for t in transactions:
            cat = t['category']
            categories[cat] = categories.get(cat, 0) + t['amount_chf']
            
        return {
            'total_sent_chf': total_chf,
            'total_sent_inr': total_inr,
            'count': len(transactions),
            'category_split_chf': categories
        }
