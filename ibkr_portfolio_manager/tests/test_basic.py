"""
Basic tests for Enhanced IBKR Dashboard
Run with: python -m pytest tests/
"""

import pytest
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_config_loading():
    """Test configuration loading from the active config module."""
    try:
        from config import get_config

        config = get_config('ibkr')
        assert 'host' in config
        assert 'port' in config
        assert 'client_id' in config
    except ImportError:
        pytest.skip("Configuration not available")

def test_manual_assets_manager_default_structure():
    """Manual asset manager should always expose a list-backed assets payload."""
    from dashboard_app.services.manual_assets import ManualAssetManager

    temp_dir = Path(__file__).parent / "_tmp_basic_test_data"
    temp_dir.mkdir(exist_ok=True)
    try:
        manager = ManualAssetManager(data_dir=temp_dir)
        assets = manager.get_all_assets()
        assert isinstance(assets, list)
    finally:
        data_file = temp_dir / 'manual_assets.json'
        if data_file.exists():
            data_file.unlink()
        temp_dir.rmdir()

def test_position_tracker_metrics_shape():
    """Position tracker should return the expected metric keys."""
    from dashboard_app.services.portfolio import PositionTracker

    temp_dir = Path(__file__).parent / "_tmp_position_test_data"
    temp_dir.mkdir(exist_ok=True)
    try:
        tracker = PositionTracker(data_dir=temp_dir)
        tracker.update_position('TEST', 1000.0, 10.0)
        metrics = tracker.get_position_metrics('TEST', 1050.0, 10.5)

        expected_keys = {
            'today_open_value', 'today_open_price', 'today_change_value', 'today_change_pct',
            'week_open_value', 'week_open_price', 'week_change_value', 'week_change_pct',
            'week_high', 'week_low'
        }
        assert expected_keys.issubset(set(metrics.keys()))
    finally:
        data_file = temp_dir / 'position_history.json'
        if data_file.exists():
            data_file.unlink()
        temp_dir.rmdir()

if __name__ == "__main__":
    print("Run with: python -m pytest tests/test_basic.py")
