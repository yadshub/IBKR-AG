
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path to import modules
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from ibkr_connector import get_ibkr_connector
from dashboard_app.services.manual_assets import manual_asset_manager
from dashboard_app.services.ai_advisor import get_ai_investment_recommendations 

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('portfolio_export')

def export_portfolio_data():
    """
    Export portfolio data excluding manual assets, but including AI recommendations
    generated from the full portfolio context.
    """
    try:
        logger.info("Starting portfolio export...")
        
        # 0. Parse Arguments
        import argparse
        parser = argparse.ArgumentParser(description='Export portfolio data.')
        parser.add_argument('--mock', action='store_true', help='Run in mock mode without connecting to IBKR')
        args = parser.parse_args()

        # 1. Initialize IBKR Connector
        if not args.mock:
            connector = get_ibkr_connector()
            if not connector.connect():
                 logger.error("Could not connect to IBKR. Please ensure TWS/Gateway is running.")
                 return
            
            # 2. Fetch Live Portfolio Data (IBKR Only)
            logger.info("Fetching live portfolio data...")
            portfolio_data = connector.get_portfolio_data()
        else:
            logger.info("Running in MOCK mode. Generating dummy data...")
            portfolio_data = {
                'account': {
                    'account_id': 'MOCK123',
                    'total_value': 100000,
                    'total_cash': 20000,
                    'unrealized_pnl': 5000,
                    'positions_count': 2
                },
                'positions': [
                    {
                        'Symbol': 'AAPL',
                        'Position': 10,
                        'Market Price': 150.0,
                        'Market Value': 1500.0,
                        'Unrealized PnL': 100.0,
                        'Average Cost': 140.0
                    },
                    {
                        'Symbol': 'NVDA',
                        'Position': 5,
                        'Market Price': 400.0,
                        'Market Value': 2000.0,
                        'Unrealized PnL': 500.0,
                        'Average Cost': 300.0
                    }
                ],
                'ai_advisor': {} 
            }
        
        # 3. Fetch Manual Assets (for AI Context Only)
        logger.info("Fetching manual assets for AI context...")
        try:
            manual_data_list = manual_asset_manager.get_all_assets()
            total_manual_value = manual_asset_manager.get_total_value_chf()
        except Exception as e:
            logger.warning(f"Could not fetch manual assets: {e}")
            manual_data_list = []
            total_manual_value = 0

        # 4. Create Combined Context for AI
        # We need a deep copy or a new dict to avoid polluting the export object with manual assets
        ai_context_data = json.loads(json.dumps(portfolio_data)) # Deep copy simple way
        
        ai_context_data['manual_assets'] = {
            'total_value_chf': total_manual_value,
            'assets': manual_data_list
        }
        
        # Update total account value in context to include manual assets
        if 'account' not in ai_context_data:
            ai_context_data['account'] = {'total_value': 0}
        
        current_total = ai_context_data['account'].get('total_value', 0)
        ai_context_data['account']['total_value'] = current_total + total_manual_value

        # 5. Generate AI Recommendations
        logger.info("Generating AI recommendations...")
        try:
            ai_recommendations = get_ai_investment_recommendations(ai_context_data)
        except Exception as e:
            logger.error(f"Error generating AI recommendations: {e}")
            ai_recommendations = {"error": "Could not generate recommendations"}

        # 6. Construct Final Export Object
        # logic: export pure IBKR data + AI analysis based on full picture
        export_object = {
            "metadata": {
                "exported_at": datetime.now().isoformat(),
                "description": "Portfolio export excluding manual assets, including AI insights."
            },
            "portfolio": portfolio_data,
            "ai_insights": ai_recommendations
        }

        # 7. Save to JSON
        output_file = project_root / "exports" / "json" / "portfolio_export_no_manual.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_object, f, indent=2, default=str)
            
        logger.info(f"Export successful! File saved to: {output_file}")
        
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}", exc_info=True)
    finally:
        # Disconnect is handled by the connector automatically usually, 
        # but good practice if we were keeping it open long term.
        # For this script, we can just let it exit.
        pass

if __name__ == "__main__":
    export_portfolio_data()
