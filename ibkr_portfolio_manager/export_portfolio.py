"""Standalone CLI script to export IBKR-only portfolio + AI recommendations."""

from __future__ import annotations

import argparse
import copy
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

project_root = Path(__file__).parent
sys.path.append(str(project_root))

from ibkr_connector import get_ibkr_connector
from dashboard_app.services.ai_advisor import get_ai_investment_recommendations
from dashboard_app.services.manual_assets import manual_asset_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("portfolio_export")


def export_portfolio_data(mock: bool = False) -> None:
    """Export IBKR-only portfolio data alongside AI recommendations based on full context."""
    connector = None
    try:
        logger.info("Starting portfolio export...")

        if not mock:
            connector = get_ibkr_connector()
            if not connector.connect():
                logger.error("Could not connect to IBKR. Please ensure TWS/Gateway is running.")
                return
            logger.info("Fetching live portfolio data...")
            portfolio_data = connector.get_portfolio_data()
        else:
            logger.info("Running in MOCK mode. Generating dummy data...")
            portfolio_data = {
                "account": {
                    "account_id": "MOCK123",
                    "total_value": 2500.0,
                    "total_cash": 500.0,
                    "unrealized_pnl": 150.0,
                    "positions_count": 2,
                },
                "positions": [
                    {
                        "Symbol": "CHSPI",
                        "Position": 10,
                        "Market Price": 150.0,
                        "Market Value": 1500.0,
                        "Unrealized PnL": 100.0,
                        "Average Cost": 140.0,
                        "Currency": "CHF",
                    },
                    {
                        "Symbol": "NESN",
                        "Position": 10,
                        "Market Price": 100.0,
                        "Market Value": 1000.0,
                        "Unrealized PnL": 50.0,
                        "Average Cost": 95.0,
                        "Currency": "CHF",
                    },
                ],
                "ai_advisor": {},
            }

        # Fetch manual assets for AI context only (keep account.total_value pure IBKR!)
        try:
            manual_data_list = manual_asset_manager.get_all_assets()
            total_manual_value = manual_asset_manager.get_total_value_chf()
        except Exception as exc:
            logger.warning("Could not fetch manual assets: %s", exc)
            manual_data_list = []
            total_manual_value = 0.0

        ai_context_data = copy.deepcopy(portfolio_data)
        ai_context_data["manual_assets"] = {
            "total_value_chf": total_manual_value,
            "assets": manual_data_list,
        }

        logger.info("Generating AI recommendations...")
        try:
            ai_recommendations = get_ai_investment_recommendations(ai_context_data)
        except Exception as exc:
            logger.error("Error generating AI recommendations: %s", exc)
            ai_recommendations = {"error": "Could not generate recommendations"}

        export_object = {
            "metadata": {
                "exported_at": datetime.now().isoformat(),
                "description": "Portfolio export excluding manual assets, including AI insights.",
            },
            "portfolio": portfolio_data,
            "ai_insights": ai_recommendations,
        }

        output_file = project_root / "exports" / "json" / "portfolio_export_no_manual.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as fh:
            json.dump(export_object, fh, indent=2, default=str)

        logger.info("Export successful! File saved to: %s", output_file)
    except Exception as exc:
        logger.error("An unexpected error occurred: %s", exc, exc_info=True)
    finally:
        if connector is not None:
            try:
                connector.disconnect()
            except Exception:
                pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export portfolio data.")
    parser.add_argument("--mock", action="store_true", help="Run in mock mode without connecting to IBKR")
    cli_args = parser.parse_args()
    export_portfolio_data(mock=cli_args.mock)
