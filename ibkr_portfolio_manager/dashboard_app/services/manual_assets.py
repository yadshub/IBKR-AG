"""
Manual Asset Manager Service
Handles storage and retrieval of assets not tracked automatically by IBKR
"""
import json
import logging
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

class ManualAssetManager:
    """Manages manual assets stored in a local JSON file"""
    
    def __init__(self, data_dir: Path = None):
        if data_dir is None:
            # Default to parent of parent of this file -> 'data'
            # dashboard_app/services/manual_assets.py -> dashboard_app/services -> dashboard_app -> ibkr_portfolio_manager -> data
            self.data_file = Path(__file__).parent.parent.parent / 'data' / 'manual_assets.json'
        else:
            self.data_file = data_dir / 'manual_assets.json'
            
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        self.assets = self._load_assets()
        
    def _load_assets(self) -> Dict[str, Any]:
        """Load assets from JSON file"""
        if self.data_file.exists():
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading manual assets: {e}")
                return {'assets': []}
        return {'assets': []}
        
    def _save_assets(self):
        """Save assets to JSON file"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.assets, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving manual assets: {e}")
            
    def get_all_assets(self) -> List[Dict[str, Any]]:
        """Get all manual assets"""
        return self.assets.get('assets', [])
        
    def get_asset(self, asset_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific asset by ID"""
        for asset in self.assets.get('assets', []):
            if asset.get('id') == asset_id:
                return asset
        return None
        
    def add_asset(self, asset_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add a new manual asset"""
        new_asset = {
            'id': str(uuid.uuid4()),
            'name': asset_data.get('name', 'Unnamed Asset'),
            'institution': asset_data.get('institution', 'Other'),
            'category': asset_data.get('category', 'other'),
            'region': asset_data.get('region', 'Global'),
            'currency': asset_data.get('currency', 'CHF'),
            'balance': float(asset_data.get('balance', 0)),
            'description': asset_data.get('description', ''),
            'last_updated': datetime.now().isoformat()
        }
        
        if 'assets' not in self.assets:
            self.assets['assets'] = []
            
        self.assets['assets'].append(new_asset)
        self._save_assets()
        logger.info(f"Added manual asset: {new_asset['name']}")
        return new_asset
        
    def update_asset(self, asset_id: str, asset_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update an existing asset"""
        for i, asset in enumerate(self.assets.get('assets', [])):
            if asset.get('id') == asset_id:
                # Update fields
                updated_asset = asset.copy()
                updated_asset.update({
                    'name': asset_data.get('name', asset['name']),
                    'institution': asset_data.get('institution', asset['institution']),
                    'category': asset_data.get('category', asset['category']),
                    'region': asset_data.get('region', asset['region']),
                    'currency': asset_data.get('currency', asset['currency']),
                    'balance': float(asset_data.get('balance', asset['balance'])),
                    'description': asset_data.get('description', asset.get('description', '')),
                    'last_updated': datetime.now().isoformat()
                })
                
                self.assets['assets'][i] = updated_asset
                self._save_assets()
                logger.info(f"Updated manual asset: {updated_asset['name']}")
                return updated_asset
        
        logger.warning(f"Attempted to update non-existent asset: {asset_id}")
        return None
        
    def delete_asset(self, asset_id: str) -> bool:
        """Delete an asset"""
        initial_count = len(self.assets.get('assets', []))
        self.assets['assets'] = [a for a in self.assets.get('assets', []) if a.get('id') != asset_id]
        
        if len(self.assets.get('assets', [])) < initial_count:
            try:
                self._save_assets()
                logger.info(f"Deleted manual asset: {asset_id}")
                return True
            except Exception as e:
                logger.error(f"Failed to save after deletion: {e}")
                return False
            
        return False
    
    def get_total_value_chf(self, fx_rates: Dict[str, float] = None) -> float:
        """Calculate total value of manual assets in CHF"""
        total = 0
        if fx_rates is None:
            # Default simple rates if not provided
            fx_rates = {'CHF': 1.0, 'USD': 0.90, 'EUR': 0.95, 'GBP': 1.10, 'INR': 0.01}
            
        for asset in self.assets.get('assets', []):
            currency = asset.get('currency', 'CHF')
            balance = asset.get('balance', 0)
            
            # Convert to CHF
            rate = fx_rates.get(currency, 1.0)
            if currency == 'CHF':
                rate = 1.0
            
            # Handle inverse rates if needed, here assuming Rate = 1 Unit -> X CHF
            # If rate is missing, try to find it, otherwise report error or assume 1:1 if it's CHF
            
            total += balance * rate
            
        return total

    def get_assets_as_positions(self, fx_rates: Dict[str, float] = None) -> List[Dict[str, Any]]:
        """Convert manual assets to position format expected by dashboard"""
        positions = []
        if fx_rates is None:
            # Default simple rates
            fx_rates = {'CHF': 1.0, 'USD': 0.88, 'EUR': 0.95, 'GBP': 1.12, 'INR': 0.0105}
            
        for asset in self.assets.get('assets', []):
            currency = asset.get('currency', 'CHF')
            balance = asset.get('balance', 0)
            rate = fx_rates.get(currency, 1.0)
            if currency == 'CHF': rate = 1.0
            
            market_value_chf = balance * rate
            
            positions.append({
                'Symbol': asset['name'], 
                'Description': f"{asset['institution']} - {asset['category']}",
                'Position': balance, 
                'Market Price': rate, # Implied exchange rate
                'Market Value': market_value_chf, 
                'Average Cost': balance * rate, # Assume cost = current value for now
                'Unrealized PnL': 0.0,
                'Currency': currency,
                'AssetClass': asset['category'],
                'Sector': 'Manual Asset',
                'is_manual': True,
                'region': asset.get('region', 'Global')
            })
            
        return positions

# Singleton instance
manual_asset_manager = ManualAssetManager()
