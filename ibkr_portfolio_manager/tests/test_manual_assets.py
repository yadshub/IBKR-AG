
import sys
import os
import shutil
from pathlib import Path

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from dashboard_app.services.manual_assets import ManualAssetManager

def test_manual_asset_manager():
    print("Testing ManualAssetManager...")
    
    # Use a temp directory for testing
    temp_dir = Path("temp_test_data")
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir()
    
    try:
        manager = ManualAssetManager(data_dir=temp_dir)
        
        # 1. Test Add
        print("1. Testing Add Asset...")
        asset_data = {
            'name': 'Test Wise',
            'institution': 'Wise',
            'category': 'cash',
            'currency': 'GBP',
            'balance': 1000,
            'region': 'Global'
        }
        new_asset = manager.add_asset(asset_data)
        assert new_asset['name'] == 'Test Wise'
        assert new_asset['balance'] == 1000.0
        assert new_asset['id'] is not None
        print("   -> Asset added successfully")
        
        # 2. Test Get
        print("2. Testing Get Asset...")
        fetched_asset = manager.get_asset(new_asset['id'])
        assert fetched_asset['id'] == new_asset['id']
        print("   -> Asset retrieved successfully")
        
        # 3. Test Update
        print("3. Testing Update Asset...")
        update_data = {'balance': 1500}
        updated_asset = manager.update_asset(new_asset['id'], update_data)
        assert updated_asset['balance'] == 1500.0
        print("   -> Asset updated successfully")
        
        # 4. Test Total Value (CHF)
        print("4. Testing Total Value Calculation...")
        # GBP rate approx 1.12
        total_chf = manager.get_total_value_chf(fx_rates={'GBP': 1.12})
        assert abs(total_chf - (1500 * 1.12)) < 0.01
        print(f"   -> Total value calculated: {total_chf}")
        
        # 5. Test As Positions
        print("5. Testing Position Conversion...")
        positions = manager.get_assets_as_positions(fx_rates={'GBP': 1.12})
        assert len(positions) == 1
        assert positions[0]['Symbol'] == 'Test Wise'
        assert positions[0]['Market Value'] == 1500 * 1.12
        assert positions[0]['is_manual'] is True
        print("   -> Position conversion successful")
        
        # 6. Test Delete
        print("6. Testing Delete Asset...")
        manager.delete_asset(new_asset['id'])
        assert len(manager.get_all_assets()) == 0
        print("   -> Asset deleted successfully")
        
        print("\nAll tests passed!")
        
    finally:
        # Cleanup
        if temp_dir.exists():
            shutil.rmtree(temp_dir)

if __name__ == "__main__":
    test_manual_asset_manager()
