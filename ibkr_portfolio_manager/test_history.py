import os
import sys

# Add the project directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

from dashboard_app.services.history_manager import get_history_manager

def main():
    print("Testing HistoryManager...")
    hm = get_history_manager()
    print(f"Data Dir: {hm.data_dir}")
    print(f"History Dir: {hm.history_dir}")
    
    # Check if migration happened (monthly_history should have files if there was old data)
    monthly_files = os.listdir(hm.history_dir)
    print(f"Monthly files found: {len(monthly_files)}")
    for f in monthly_files:
        print(f" - {f}")
        
    # Get all history
    history = hm.get_history()
    print(f"Total history records loaded: {len(history)}")
    
    if history:
        print(f"Earliest: {history[0]['date']}")
        print(f"Latest: {history[-1]['date']}")
        
    print("Testing add_snapshot...")
    hm.add_snapshot(99999.99)
    print("Snapshot added.")

if __name__ == "__main__":
    main()
