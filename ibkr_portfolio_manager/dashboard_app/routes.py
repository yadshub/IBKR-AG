
from flask import render_template, render_template_string, jsonify, request, send_file, send_from_directory
import logging
import json
import io
import tempfile
from pathlib import Path
from datetime import datetime
import pandas as pd
import threading
import time
import os
import signal

# Imports from app and other modules
from . import app, socketio
from config import DASHBOARD_CONFIG, IBKR_CONFIG, LLM_CONFIG
from ibkr_connector import get_ibkr_connector
from .services.export_manager import get_export_manager
from .services.history_manager import get_history_manager
from .services.fx_rates import get_fx_service
from .services.transactions import get_transaction_ledger
from .services.llm_service import CLAUDE_DEFAULT_MODEL, CLAUDE_HAIKU_MODEL, GEMINI_MODEL
from dashboard_app.services.swiss_tax_export import get_swiss_tax_exporter

# Import services
from .services.news import get_financial_news
from .services.portfolio import position_tracker
from .services.analytics import get_portfolio_sector_analysis, get_performance_attribution, get_swiss_tax_optimization
from .services.ai_advisor import get_ai_investment_recommendations
from .services.scenarios import calculate_scenario_impact, stress_test_portfolio, simulate_rebalancing
from .services.alerts import get_portfolio_alerts
from .services.goals import get_goal_progress_data
from .services.manual_assets import manual_asset_manager
from .services.action_items import get_action_items_manager

logger = logging.getLogger(__name__)

# Helper function for export functionality
def get_current_portfolio_data(include_manual=True):
    """Get current portfolio data for export"""
    try:
        connector = get_ibkr_connector()
        
        if connector.connected:
            # Get real portfolio data from IBKR
            portfolio_data = connector.get_portfolio_data()
            logger.info(f"Retrieved real IBKR data for export: {len(portfolio_data.get('positions', []))} positions")
        else:
            # Return None if not connected
            logger.warning("IBKR not connected, cannot export data")
            return None
            
        # ADD MANUAL ASSETS SEPARATELY (If requested)
        try:
            # Always fetch manual assets for potential AI context usage or inclusion
            # But we separate the retrieval from the merging
            manual_data_list = manual_asset_manager.get_all_assets()
            total_manual_value = manual_asset_manager.get_total_value_chf()
            
            # Store manual assets in a separate key even if excluded from main account totals if needed for AI
            # BUT for the requested feature, we want to OPTIONALLY exclude them from the export data structure's "portfolio" concept 
            # while keeping them available for calculations if needed.
            # However, the user request says "excluding manual assets. It should also include the AI recommendation"
            
            # For the 'portfolio_data' object we return:
            if include_manual:
                portfolio_data['manual_assets'] = {
                    'total_value_chf': total_manual_value,
                    'assets': manual_data_list
                }
                
                # Update total account value to include manual assets
                if 'account' not in portfolio_data:
                    portfolio_data['account'] = {'total_value': 0}
                    
                current_total = portfolio_data['account'].get('total_value', 0)
                # We add manual value to the TOTAL account value, but keep positions separate
                # MODIFICATION: Keep total_value as pure IBKR value.
                # portfolio_data['account']['total_value'] = current_total + total_manual_value
                pass
            else:
                 # Even if excluded from display/export structure, we might want to attach them 
                 # in a way that doesn't affect the main 'portfolio' view but is available for AI.
                 # For now, let's strictly follow the "exclude" for the return object
                 # The calling function (api_export) will handle AI context generation.
                 pass

        except Exception as e:
            logger.error(f"Error getting manual assets in helper: {e}")
            if include_manual:
                 portfolio_data['manual_assets'] = {'total_value_chf': 0, 'assets': []}
            
        return portfolio_data
            
    except Exception as e:
        logger.error(f"Error getting portfolio data: {e}")
        return {
            'account': {},
            'positions': [],
            'error': str(e)
        }

# Routes
@app.route('/api/debug/data')
def debug_data():
    """Debug endpoint to dump portfolio data"""
    try:
        portfolio_data = get_current_portfolio_data(include_manual=True)
        return jsonify(portfolio_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

SPA_DIST_DIR = Path(__file__).parent / 'static' / 'spa'


@app.route('/')
def dashboard():
    """Main dashboard route — serves the built React/M3 SPA with legacy fallback."""
    spa_index = SPA_DIST_DIR / 'index.html'
    if spa_index.exists():
        return send_from_directory(SPA_DIST_DIR, 'index.html')
    return render_template('index.html')


@app.route('/assets/<path:filename>')
def spa_assets(filename):
    """Serve Vite-built SPA assets from dashboard_app/static/spa/assets."""
    return send_from_directory(SPA_DIST_DIR / 'assets', filename)


@app.route('/legacy')
def dashboard_legacy():
    """Legacy Flask/Jinja dashboard fallback."""
    return render_template('index.html')

@app.route('/api/assets/manual', methods=['GET'])
def list_manual_assets():
    """Get all manual assets"""
    assets = manual_asset_manager.get_all_assets()
    return jsonify({'success': True, 'assets': assets})

@app.route('/api/assets/manual', methods=['POST'])
def add_manual_asset():
    """Add a new manual asset"""
    try:
        data = request.json
        new_asset = manual_asset_manager.add_asset(data)
        return jsonify({'success': True, 'asset': new_asset})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/assets/manual/<asset_id>', methods=['PUT'])
def update_manual_asset(asset_id):
    """Update an existing manual asset"""
    try:
        data = request.json or {}
        updated = manual_asset_manager.update_asset(asset_id, data)
        if updated is None:
            return jsonify({'success': False, 'error': 'Asset not found'}), 404
        return jsonify({'success': True, 'asset': updated})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/assets/manual/<asset_id>', methods=['DELETE'])
def delete_manual_asset(asset_id):
    """Delete a manual asset"""
    success = manual_asset_manager.delete_asset(asset_id)
    return jsonify({'success': success})


# WEALTH OS PROFILE, WHOLE-WALLET & PILLAR 3A ENDPOINTS
from .services.wealth_profile import get_wealth_profile_manager
from .services.whole_wallet import get_whole_wallet_snapshot

@app.route('/api/wealth/overview', methods=['GET'])
def api_wealth_overview():
    """Return whole-wallet snapshot (works even when IBKR is disconnected)."""
    try:
        portfolio_data = get_current_portfolio_data(include_manual=True)
        assets = manual_asset_manager.get_all_assets()
        fx_rates = get_fx_service().get_cached_status()['rates']
        snapshot = get_whole_wallet_snapshot(portfolio_data, manual_assets=assets, fx_rates=fx_rates)
        return jsonify({'success': True, 'data': snapshot, 'timestamp': datetime.now().isoformat()})
    except Exception as e:
        logger.error(f"Error building whole-wallet overview: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/wealth/profile', methods=['GET'])
def api_get_wealth_profile():
    try:
        mgr = get_wealth_profile_manager()
        return jsonify({'success': True, 'profile': mgr.get_profile(), 'pillar_3a': mgr.get_pillar_3a_status()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/wealth/profile', methods=['POST'])
def api_update_wealth_profile():
    try:
        patch = request.get_json() or {}
        mgr = get_wealth_profile_manager()
        updated = mgr.update_profile(patch)
        return jsonify({'success': True, 'profile': updated, 'pillar_3a': mgr.get_pillar_3a_status()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/wealth/pillar3a', methods=['POST'])
def api_record_pillar_3a():
    try:
        data = request.get_json() or {}
        year = data.get('year', datetime.now().year)
        provider = data.get('provider', 'VIAC')
        amount_chf = data.get('amount_chf', 0)
        mode = data.get('mode', 'set')
        status = get_wealth_profile_manager().record_pillar_3a_contribution(year, provider, amount_chf, mode=mode)
        return jsonify({'success': True, 'pillar_3a': status})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

# REMITTANCE TRACKER ENDPOINTS
from .services.remittance import RemittanceManager
remittance_manager = RemittanceManager()

@app.route('/api/remittance', methods=['GET'])
def list_remittances():
    """Get remittance transactions with optional year filtering (?year=all or ?year=YYYY)."""
    transactions = remittance_manager.get_all_transactions()
    available_years = sorted(
        {
            int(str(t.get('date', ''))[:4])
            for t in transactions
            if str(t.get('date', ''))[:4].isdigit()
        },
        reverse=True,
    )
    year_param = request.args.get('year', '').strip().lower()
    if year_param == 'all':
        selected_year = None
        filtered_txs = transactions
    elif year_param.isdigit():
        selected_year = int(year_param)
        year_prefix = str(selected_year)
        filtered_txs = [t for t in transactions if str(t.get('date') or '').startswith(year_prefix)]
    else:
        selected_year = datetime.now().year
        filtered_txs = transactions
    summary = remittance_manager.get_summary_stats(year=selected_year)
    return jsonify({
        'success': True,
        'transactions': filtered_txs,
        'summary': summary,
        'selected_year': 'all' if selected_year is None else selected_year,
        'available_years': available_years,
    })

@app.route('/api/remittance', methods=['POST'])
def add_remittance():
    """Add a new remittance transaction"""
    try:
        data = request.json
        new_transaction = remittance_manager.add_transaction(data)
        if new_transaction is None:
            return jsonify({'success': False, 'error': 'Failed to save remittance transaction'}), 500
        return jsonify({'success': True, 'transaction': new_transaction})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/remittance/<transaction_id>', methods=['PUT'])
def update_remittance(transaction_id):
    """Update an existing remittance transaction"""
    try:
        data = request.json or {}
        updated = remittance_manager.update_transaction(transaction_id, data)
        if updated is None:
            return jsonify({'success': False, 'error': 'Remittance transaction not found'}), 404
        return jsonify({'success': True, 'transaction': updated})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/remittance/<transaction_id>', methods=['DELETE'])
def delete_remittance(transaction_id):
    """Delete a remittance transaction"""
    success = remittance_manager.delete_transaction(transaction_id)
    return jsonify({'success': success})


# LIVE FX RATES, HISTORICAL NAV IMPORT, TRANSACTIONS LEDGER & DIAGNOSTICS
@app.route('/api/fx-rates', methods=['GET'])
def api_fx_rates():
    """Return live or cached CHF FX conversion rates (CCY -> CHF)."""
    try:
        refresh = request.args.get('refresh', '').strip().lower() in ('1', 'true', 'yes')
        fx_data = get_fx_service().get_rates(force_refresh=refresh)
        return jsonify({'success': True, **fx_data})
    except Exception as e:
        logger.error(f"Error fetching FX rates: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/history/import', methods=['POST'])
def api_import_history():
    """Import historical NAV data from an IBKR Flex XML or Activity CSV file."""
    tmp_path = None
    try:
        if 'file' not in request.files or not request.files['file'].filename:
            return jsonify({'success': False, 'error': 'No file uploaded'}), 400
        uploaded = request.files['file']
        ext = Path(uploaded.filename).suffix.lower()
        if ext not in ('.xml', '.csv'):
            return jsonify({'success': False, 'error': 'Unsupported file type. Upload a .xml or .csv file.'}), 400
        raw_bytes = uploaded.read()
        if not raw_bytes or not raw_bytes.strip():
            return jsonify({'success': False, 'error': 'Uploaded file is empty'}), 400

        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(raw_bytes)
            tmp_path = tmp.name

        mgr = get_history_manager()
        ok = mgr.import_ibkr_xml(tmp_path) if ext == '.xml' else mgr.import_ibkr_csv(tmp_path)
        if not ok:
            return jsonify({'success': False, 'error': f'No valid NAV records found in {uploaded.filename}'}), 400
        history = mgr.get_history()
        return jsonify({
            'success': True,
            'count': len(history),
            'latest_date': history[-1]['date'] if history else None,
        })
    except Exception as e:
        logger.error(f"Error importing history file: {e}")
        return jsonify({'success': False, 'error': str(e)}), 400
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


@app.route('/api/transactions', methods=['GET'])
def api_list_transactions():
    """List transactions from the local ledger with optional filters."""
    try:
        year_raw = request.args.get('year', '').strip()
        year_val = int(year_raw) if year_raw.isdigit() else None
        symbol = request.args.get('symbol', '').strip() or None
        tx_type = request.args.get('type', '').strip() or None
        start_date = request.args.get('start_date', '').strip() or None
        end_date = request.args.get('end_date', '').strip() or None

        ledger = get_transaction_ledger()
        txs = ledger.get_transactions(
            start_date=start_date,
            end_date=end_date,
            year=year_val,
            symbol=symbol,
            tx_type=tx_type,
        )
        all_txs = ledger.get_transactions()
        available_years = sorted(
            {int(str(t.get('date', ''))[:4]) for t in all_txs if str(t.get('date', ''))[:4].isdigit()},
            reverse=True,
        )
        summary = ledger.get_summary(txs)
        return jsonify({
            'success': True,
            'transactions': txs,
            'summary': summary,
            'available_years': available_years,
        })
    except Exception as e:
        logger.error(f"Error listing transactions: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/transactions', methods=['POST'])
def api_add_transaction():
    """Add a manual transaction to the ledger."""
    try:
        data = request.get_json() or {}
        record = get_transaction_ledger().add_transaction(data)
        return jsonify({'success': True, 'transaction': record})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/transactions/<tx_id>', methods=['DELETE'])
def api_delete_transaction(tx_id):
    """Delete a transaction by ID."""
    success = get_transaction_ledger().delete_transaction(tx_id)
    return jsonify({'success': success})


@app.route('/api/transactions/import-flex', methods=['POST'])
def api_import_transactions_flex():
    """Import trades and cash transactions from an IBKR Flex Query XML."""
    try:
        if 'file' in request.files and request.files['file'].filename:
            xml_bytes = request.files['file'].read()
        else:
            xml_bytes = request.get_data()
        if not xml_bytes or not xml_bytes.strip():
            return jsonify({'success': False, 'error': 'No XML content uploaded'}), 400
        stats = get_transaction_ledger().import_flex_xml(xml_bytes)
        return jsonify({'success': True, **stats})
    except Exception as e:
        logger.error(f"Error importing transactions Flex XML: {e}")
        return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/transactions/sync-ibkr', methods=['POST'])
def api_sync_ibkr_transactions():
    """Sync live trade executions from IBKR into the transaction ledger."""
    try:
        connector = get_ibkr_connector()
        if not connector.connected:
            return jsonify({'success': False, 'error': 'Not connected to IBKR'}), 503
        executions = connector.get_executions()
        stats = get_transaction_ledger().sync_ibkr_executions(executions)
        return jsonify({'success': True, 'executions_found': len(executions), **stats})
    except Exception as e:
        logger.error(f"Error syncing IBKR executions: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/diagnostics', methods=['GET'])
def api_diagnostics():
    """Return read-only runtime diagnostics without exposing any secret values."""
    try:
        connector = get_ibkr_connector()
        fx_status = get_fx_service().get_cached_status()
        history_count = len(get_history_manager().get_history())
        tx_count = len(get_transaction_ledger().get_transactions())
        rem_count = len(remittance_manager.get_all_transactions())
        manual_count = len(manual_asset_manager.get_all_assets())

        return jsonify({
            'success': True,
            'ibkr': {
                'host': IBKR_CONFIG.get('host', '127.0.0.1'),
                'port': connector.port,
                'client_id': IBKR_CONFIG.get('client_id', 1),
                'trading_mode': connector.trading_mode,
                'connected': connector.connected,
                'monitoring': connector.monitoring,
                'simulation': connector.simulation_mode,
            },
            'update_interval_sec': int(DASHBOARD_CONFIG.get('update_interval', 30)),
            'api_keys': {
                'google_gemini': bool(os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')),
                'anthropic_claude': bool(os.getenv('ANTHROPIC_API_KEY')),
                'newsapi': bool(os.getenv('NEWS_API_KEY')),
                'alpha_vantage': bool(os.getenv('ALPHA_VANTAGE_API_KEY')),
                'finnhub': bool(os.getenv('FINNHUB_API_KEY')),
            },
            'llm_defaults': {
                'gemini_model': LLM_CONFIG.get('gemini_model', GEMINI_MODEL),
                'claude_default_model': LLM_CONFIG.get('claude_default_model', CLAUDE_DEFAULT_MODEL),
                'claude_haiku_model': LLM_CONFIG.get('claude_haiku_model', CLAUDE_HAIKU_MODEL),
            },
            'fx_status': {
                'source': fx_status.get('source'),
                'is_live': fx_status.get('is_live'),
                'updated_at': fx_status.get('updated_at'),
                'rates': fx_status.get('rates'),
            },
            'storage_counts': {
                'manual_assets': manual_count,
                'transactions': tx_count,
                'remittances': rem_count,
                'history_points': history_count,
            },
            'timestamp': datetime.now().isoformat(),
        })
    except Exception as e:
        logger.error(f"Error gathering diagnostics: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/test-news')
def test_news():
    """Test endpoint for news functionality"""
    try:
        news_items = get_financial_news()
        return jsonify({
            'success': True,
            'count': len(news_items),
            'news': news_items
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/status')
def api_status():
    """API status endpoint"""
    try:
        connector = get_ibkr_connector()
        return jsonify({
            'status': 'online',
            'ibkr_connected': connector.connected,
            'simulation': connector.simulation_mode,
            'port': connector.port,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/export', methods=['POST'])
def api_export_portfolio():
    """Export portfolio data endpoint"""
    try:
        # Get export parameters
        data = request.get_json() or {}
        export_format = data.get('format', 'json').lower()
        custom_filename = data.get('filename')
        compress = data.get('compress', True)
        include_manual = data.get('include_manual', True) # Default to True to match previous behavior
        
        if export_format not in ['json', 'csv', 'excel']:
            return jsonify({
                'success': False,
                'error': 'Invalid format. Supported formats: json, csv, excel'
            }), 400
        
        # 1. Get FULL potential context for AI (always include manual assets for analysis)
        ai_context_data = get_current_portfolio_data(include_manual=True)
        if ai_context_data is None:
            return jsonify({
                'success': False,
                'error': 'IBKR is not connected. Connect to IBKR before exporting portfolio data.',
                'timestamp': datetime.now().isoformat()
            }), 503

        # Handle Model Selection
        selected_model = data.get('ai_model', 'gemini')
        if selected_model == 'claude':
            # Pass the Claude Sonnet model signal to the advisor via the data dict
            ai_context_data['claude_model'] = CLAUDE_DEFAULT_MODEL
        elif selected_model == 'claude-haiku':
            # Pass the Claude Haiku (fast) model signal
            ai_context_data['claude_model'] = CLAUDE_HAIKU_MODEL
        elif selected_model == 'gemini':
            # Pass the default Gemini model
            ai_context_data['claude_model'] = GEMINI_MODEL
        else:
            # Assume it's an explicit model name (e.g. gemini-4-neon)
            ai_context_data['claude_model'] = selected_model
        
        # 2. Get Actual Export Data (respecting user choice)
        if include_manual:
             portfolio_data = ai_context_data # Same object
        else:
             portfolio_data = get_current_portfolio_data(include_manual=False)
        
        # Enhance with AI investment recommendations
        try:
            # Generate AI data based on FULL context
            ai_data = get_ai_investment_recommendations(ai_context_data)
            
            if not ai_data:
                ai_data = {}

            # Ensure ai_advisor exists in portfolio_data
            if 'ai_advisor' not in portfolio_data:
                portfolio_data['ai_advisor'] = {}
            
            # Add investment recommendations and portfolio health to the export data
            portfolio_data['ai_advisor']['investment_recommendations'] = ai_data.get('recommendations', [])
            portfolio_data['ai_advisor']['portfolio_health'] = ai_data.get('portfolio_health', {})
            portfolio_data['ai_advisor']['swiss_context'] = ai_data.get('swiss_context', {})
            
        except Exception as e:
            logger.error(f"Error adding investment recommendations to export: {e}")
            if 'ai_advisor' not in portfolio_data:
                portfolio_data['ai_advisor'] = {}
            portfolio_data['ai_advisor']['investment_recommendations'] = []
            
        # Export data
        export_manager = get_export_manager()
        result = export_manager.export_portfolio_data(
            portfolio_data=portfolio_data,
            export_format=export_format,
            custom_filename=custom_filename,
            compress=compress
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Export API error: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/export/download/<path:filename>')
def api_download_export(filename):
    """Download exported file endpoint with strict path-traversal protection."""
    try:
        # Reject traversal attempts and path separators
        if not filename or '..' in filename or '/' in filename or '\\' in filename or ':' in filename:
            return jsonify({'error': 'Invalid filename'}), 400

        export_manager = get_export_manager()
        export_dir = Path(export_manager.export_dir).resolve()

        file_path = None
        for format_dir in ['json', 'csv', 'excel']:
            potential_path = (export_dir / format_dir / filename).resolve()
            if potential_path.is_relative_to(export_dir) and potential_path.exists():
                file_path = potential_path
                break

        if not file_path:
            potential_path = (export_dir / filename).resolve()
            if potential_path.is_relative_to(export_dir) and potential_path.exists():
                file_path = potential_path

        if not file_path or not file_path.exists():
            return jsonify({'error': 'File not found'}), 404

        if file_path.is_dir():
            import zipfile

            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for entry in file_path.rglob('*'):
                    if entry.is_file():
                        zipf.write(entry, entry.relative_to(file_path))
            zip_buffer.seek(0)
            return send_file(
                zip_buffer,
                as_attachment=True,
                download_name=f"{file_path.name}.zip",
                mimetype='application/zip'
            )

        return send_file(
            file_path,
            as_attachment=True,
            download_name=file_path.name
        )

    except Exception as e:
        logger.error(f"Download API error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/list')
def api_list_exports():
    """List available export files endpoint"""
    try:
        export_manager = get_export_manager()
        exports = export_manager.list_exports()
        
        return jsonify({
            'success': True,
            'exports': exports,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"List exports API error: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/shutdown', methods=['POST'])
def api_shutdown():
    """Shutdown the dashboard server (localhost only)."""
    remote = request.remote_addr or ''
    if remote not in ('127.0.0.1', '::1', 'localhost'):
        return jsonify({'success': False, 'error': 'Shutdown is restricted to localhost'}), 403
    logger.info("Shutdown request received")
    
    def delayed_shutdown():
        """Shutdown the server after a small delay"""
        time.sleep(2)
        logger.info("Shutting down Flask server...")
        try:
            connector = get_ibkr_connector()
            if connector and hasattr(connector, 'disconnect'):
                connector.disconnect()
        except Exception:
            pass
        os.kill(os.getpid(), signal.SIGTERM)
    
    shutdown_thread = threading.Thread(target=delayed_shutdown)
    shutdown_thread.daemon = True
    shutdown_thread.start()
    
    return jsonify({
        'success': True,
        'message': 'Dashboard shutdown initiated',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/goals')
def api_goals():
    """Get goal progress data (includes manual assets even when IBKR is disconnected)."""
    try:
        portfolio_data = get_current_portfolio_data(include_manual=True)
        if portfolio_data is None:
            fx_rates = get_fx_service().get_cached_status()['rates']
            manual_list = manual_asset_manager.get_all_assets()
            manual_total = manual_asset_manager.get_total_value_chf(fx_rates=fx_rates)
            portfolio_data = {
                'account': {'account_id': 'NOT CONNECTED', 'status': 'disconnected', 'total_value': 0.0, 'total_cash': 0.0},
                'positions': [],
                'manual_assets': {'total_value_chf': manual_total, 'assets': manual_list},
            }
        goals_data = get_goal_progress_data(portfolio_data)
        
        return jsonify({
            'success': True,
            'data': goals_data,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error retrieving goal progress: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analytics/sectors')
def api_sector_analysis():
    """Get portfolio sector breakdown and analysis"""
    try:
        portfolio_data = get_current_portfolio_data()
        sector_data = get_portfolio_sector_analysis(portfolio_data)
        
        return jsonify({
            'success': True,
            'data': sector_data,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error retrieving sector analysis: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analytics/performance')
def api_performance_attribution():
    """Get performance attribution analysis"""
    try:
        portfolio_data = get_current_portfolio_data()
        performance_data = get_performance_attribution(portfolio_data)
        
        return jsonify({
            'success': True,
            'data': performance_data,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error retrieving performance attribution: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/analytics/tax')
def api_tax_optimization():
    """Get Swiss tax optimization analysis"""
    try:
        portfolio_data = get_current_portfolio_data()
        tax_data = get_swiss_tax_optimization(portfolio_data)
        
        return jsonify({
            'success': True,
            'data': tax_data,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error retrieving tax optimization: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/alerts')
def api_portfolio_alerts():
    """Get intelligent portfolio alerts"""
    try:
        portfolio_data = get_current_portfolio_data()
        goals_data = get_goal_progress_data(portfolio_data)
        alerts_response = get_portfolio_alerts(portfolio_data, goals_data)
        
        # Transform to expected format for frontend
        all_alerts = []
        for category in ['rebalancing_alerts', 'goal_milestone_alerts', 'tax_optimization_alerts', 
                        'market_movement_alerts', 'swiss_regulatory_alerts']:
            if category in alerts_response:
                for alert in alerts_response[category]:
                    formatted_alert = {
                        'id': f"{alert['type']}_{len(all_alerts)}",
                        'category': alert['type'],
                        'priority': alert['priority'],
                        'title': alert['title'],
                        'message': alert['message'],
                        'action_required': alert.get('action'),
                        'amount': alert.get('estimated_amount'),
                        'timestamp': alert['timestamp']
                    }
                    all_alerts.append(formatted_alert)
        
        return jsonify({
            'alerts': all_alerts,
            'summary': {
                'total': alerts_response.get('total_alert_count', 0),
                'high': alerts_response.get('priority_levels', {}).get('high', 0),
                'medium': alerts_response.get('priority_levels', {}).get('medium', 0),
                'low': alerts_response.get('priority_levels', {}).get('low', 0)
            },
            'last_updated': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error retrieving portfolio alerts: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/scenario/model', methods=['POST'])
def api_scenario_model():
    """Model the impact of proposed portfolio changes"""
    try:
        data = request.get_json()
        proposed_changes = data.get('changes', [])
        portfolio_data = get_current_portfolio_data()
        impact_analysis = calculate_scenario_impact(portfolio_data, proposed_changes)
        
        return jsonify({
            'success': True,
            'impact': impact_analysis,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error in scenario modeling: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/scenario/stress-test', methods=['POST'])
def api_stress_test():
    """Run stress tests on portfolio"""
    try:
        data = request.get_json() or {}
        scenarios = data.get('scenarios', ['market_crash_10', 'market_crash_20', 'chf_appreciation_10', 'inr_depreciation_15', 'house_cash_shock_20k'])
        include_manual = bool(data.get('include_manual', True))
        portfolio_data = get_current_portfolio_data(include_manual=include_manual)
        manual_assets = manual_asset_manager.get_all_assets() if include_manual else []
        stress_results = stress_test_portfolio(portfolio_data, scenarios, manual_assets=manual_assets)
        
        return jsonify({
            'success': True,
            'stress_test': stress_results,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error in stress testing: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/scenario/rebalance', methods=['POST'])
def api_rebalance_simulator():
    """Simulate portfolio rebalancing"""
    try:
        data = request.get_json()
        target_allocation = data.get('target_allocation', {})
        portfolio_data = get_current_portfolio_data()
        rebalancing_plan = simulate_rebalancing(portfolio_data, target_allocation)
        
        return jsonify({
            'success': True,
            'rebalancing_plan': rebalancing_plan,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error in rebalancing simulation: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/goals/config', methods=['GET'])
def get_goals_config():
    """Retrieve current financial goals configuration"""
    try:
        # Assuming goals file relative to this file's parent's parent (app root)
        goals_file = Path(__file__).parent.parent / 'financial_goals.json'
        
        if not goals_file.exists():
            return jsonify({
                'error': 'Goals configuration file not found',
                'message': 'Please create financial_goals.json from the template'
            }), 404
            
        with open(goals_file, 'r', encoding='utf-8') as f:
            goals_config = json.load(f)
            
        return jsonify({
            'success': True,
            'config': goals_config,
            'file_path': str(goals_file)
        })
        
    except Exception as e:
        logger.error(f"Error loading goals configuration: {e}")
        return jsonify({
            'error': 'Failed to load goals configuration',
            'message': str(e)
        }), 500

@app.route('/api/goals/update', methods=['POST'])
def update_goals_config():
    """Update financial goals configuration"""
    try:
        data = request.json
        goals_file = Path(__file__).parent.parent / 'financial_goals.json'
        
        # Load existing configuration
        if goals_file.exists():
            with open(goals_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
        else:
            config = {'user_profile': {}, 'goals': {}, 'projections': {}}
        
        # Update sections if provided
        if 'user_profile' in data:
            config['user_profile'].update(data['user_profile'])
        if 'goals' in data:
            for goal_key, goal_data in data['goals'].items():
                if goal_key in config['goals']:
                    config['goals'][goal_key].update(goal_data)
                else:
                    config['goals'][goal_key] = goal_data
        if 'projections' in data:
            config['projections'].update(data['projections'])
        
        with open(goals_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2)
        
        return jsonify({
            'success': True,
            'message': 'Goals configuration updated successfully',
            'updated_config': config
        })
        
    except Exception as e:
        logger.error(f"Error updating goals configuration: {e}")
        return jsonify({
            'error': 'Failed to update goals configuration',
            'message': str(e)
        }), 500

@app.route('/api/goals/toggle/<goal_key>', methods=['POST'])
def toggle_goal(goal_key):
    """Enable or disable a specific financial goal"""
    try:
        goals_file = Path(__file__).parent.parent / 'financial_goals.json'
        
        if not goals_file.exists():
            return jsonify({'error': 'Goals configuration file not found'}), 404
            
        with open(goals_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        if goal_key not in config.get('goals', {}):
            return jsonify({'error': f'Goal "{goal_key}" not found in configuration'}), 404
        
        current_status = config['goals'][goal_key].get('enabled', True)
        config['goals'][goal_key]['enabled'] = not current_status
        
        with open(goals_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2)
        
        return jsonify({
            'success': True,
            'goal': goal_key,
            'enabled': config['goals'][goal_key]['enabled'],
            'message': f'Goal "{goal_key}" {"enabled" if config["goals"][goal_key]["enabled"] else "disabled"}'
        })
        
    except Exception as e:
        logger.error(f"Error toggling goal: {e}")
        return jsonify({
            'error': 'Failed to toggle goal',
            'message': str(e)
        }), 500

@app.route('/api/export/da1', methods=['GET'])
def export_da1():
    """Generate and export DA-1 Swiss tax form (IBKR positions only)"""
    try:
        exporter = get_swiss_tax_exporter()
        
        year = request.args.get('year', type=int, default=datetime.now().year - 1)
        format_type = request.args.get('format', 'json')
        
        portfolio_data = get_current_portfolio_data(include_manual=False)
        if portfolio_data is None:
            portfolio_data = {'positions': [], 'account': {}}
        positions = portfolio_data.get('positions', [])
        account_info = portfolio_data.get('account', {})
        
        da1_data = exporter.generate_da1_report(positions, account_info, year)
        
        if format_type == 'txt':
            report_text = exporter.format_da1_for_print(da1_data)
            return report_text, 200, {'Content-Type': 'text/plain; charset=utf-8'}
        elif format_type == 'csv':
            df = pd.DataFrame(da1_data['positions'])
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False)
            return csv_buffer.getvalue(), 200, {
                'Content-Type': 'text/csv; charset=utf-8',
                'Content-Disposition': f'attachment; filename=DA1_Tax_Report_{year}.csv'
            }
        else:
            return jsonify(da1_data)
        
    except Exception as e:
        logger.error(f"Error generating DA-1 export: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/wealth', methods=['GET'])
def export_wealth_statement():
    """Generate and export Swiss Wealth Statement (consolidated by default)"""
    try:
        exporter = get_swiss_tax_exporter()
        
        year = request.args.get('year', type=int, default=datetime.now().year - 1)
        format_type = request.args.get('format', 'txt')
        include_manual = request.args.get('include_manual', 'true').strip().lower() not in ('false', '0', 'no')
        
        portfolio_data = get_current_portfolio_data(include_manual=False)
        if portfolio_data is None:
            portfolio_data = {'positions': [], 'account': {}}
        positions = portfolio_data.get('positions', [])
        account_info = portfolio_data.get('account', {})
        manual_assets = manual_asset_manager.get_all_assets() if include_manual else []
        
        wealth_data = exporter.generate_wealth_statement(positions, manual_assets, account_info, year)
        
        if format_type == 'txt':
            report_text = exporter.format_wealth_statement_for_print(wealth_data)
            return report_text, 200, {'Content-Type': 'text/plain; charset=utf-8'}
        elif format_type == 'csv':
            # Flatten for CSV
            rows = []
            for category, assets in wealth_data['assets'].items():
                for asset in assets:
                    row = dict(asset)
                    row['category'] = category
                    rows.append(row)
            
            df = pd.DataFrame(rows)
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False)
            filename = f'Swiss_Wealth_Statement_{year}.csv' if include_manual else f'IBKR_Wealth_Statement_{year}.csv'
            return csv_buffer.getvalue(), 200, {
                'Content-Type': 'text/csv; charset=utf-8',
                'Content-Disposition': f'attachment; filename={filename}'
            }
        else:
            return jsonify(wealth_data)
            
    except Exception as e:
        logger.error(f"Error generating Wealth Statement: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/tax-flex-import', methods=['POST'])
def import_tax_flex_xml():
    """Import an IBKR Flex Query XML (dividends, withholding tax, real ISINs) for Swiss tax drafts."""
    try:
        exporter = get_swiss_tax_exporter()
        year = request.form.get('year', type=int) or request.args.get('year', type=int)
        if 'file' in request.files and request.files['file'].filename:
            xml_bytes = request.files['file'].read()
        else:
            xml_bytes = request.get_data()
        if not xml_bytes or not xml_bytes.strip():
            return jsonify({'success': False, 'error': 'No XML content uploaded'}), 400
        result = exporter.import_flex_tax_xml(xml_bytes, year=year)
        return jsonify({'success': True, 'imported': result})
    except Exception as e:
        logger.error(f"Error importing Flex tax XML: {e}")
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/export/transactions', methods=['GET'])
def export_transactions():
    """Export transaction history as JSON, CSV, or printable TXT."""
    try:
        start_date = request.args.get('start_date', '').strip() or None
        end_date = request.args.get('end_date', '').strip() or None
        year_raw = request.args.get('year', '').strip()
        year_val = int(year_raw) if year_raw.isdigit() else None
        symbol = request.args.get('symbol', '').strip() or None
        tx_type = request.args.get('type', '').strip() or None
        format_type = request.args.get('format', 'json').strip().lower()

        ledger = get_transaction_ledger()
        txs = ledger.get_transactions(
            start_date=start_date,
            end_date=end_date,
            year=year_val,
            symbol=symbol,
            tx_type=tx_type,
        )
        summary = ledger.get_summary(txs)

        if format_type == 'csv':
            cols = ['date', 'type', 'symbol', 'quantity', 'price', 'amount', 'currency', 'amount_chf', 'commission', 'source', 'notes']
            df = pd.DataFrame(txs)
            for col in cols:
                if col not in df.columns:
                    df[col] = '' if col in ('date', 'type', 'symbol', 'currency', 'source', 'notes') else 0.0
            csv_buffer = io.StringIO()
            df[cols].to_csv(csv_buffer, index=False)
            return csv_buffer.getvalue(), 200, {
                'Content-Type': 'text/csv; charset=utf-8',
                'Content-Disposition': 'attachment; filename=Transactions_Export.csv',
            }
        elif format_type == 'txt':
            report_text = ledger.format_for_print(txs, summary)
            return report_text, 200, {'Content-Type': 'text/plain; charset=utf-8'}
        else:
            return jsonify({
                'success': True,
                'transactions': txs,
                'summary': summary,
                'export_date': datetime.now().isoformat(),
            })
        
    except Exception as e:
        logger.error(f"Error exporting transactions: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/performance', methods=['GET'])
def export_performance():
    """Export performance report (IBKR positions only)"""
    try:
        exporter = get_swiss_tax_exporter()
        
        period = request.args.get('period', 'YTD')
        format_type = request.args.get('format', 'json')
        
        portfolio_data = get_current_portfolio_data(include_manual=False)
        if portfolio_data is None:
            portfolio_data = {'positions': [], 'account': {}}
        positions = portfolio_data.get('positions', [])
        account_info = portfolio_data.get('account', {})
        
        report = exporter.generate_performance_report(positions, account_info, period)
        
        if format_type == 'txt':
            # Format as text report
            lines = []
            lines.append('=' * 80)
            lines.append('PORTFOLIO PERFORMANCE REPORT')
            lines.append(f"Period: {report.get('period', period)}")
            lines.append(f"Report Date: {report.get('report_date', '')}")
            lines.append('=' * 80)
            summary = report.get('account_summary', {})
            lines.append(f"\nAccount: {summary.get('account_id', 'N/A')}")
            lines.append(f"Total Value: CHF {summary.get('total_value', 0):,.2f}")
            lines.append(f"Invested Capital: CHF {summary.get('invested_capital', 0):,.2f}")
            lines.append(f"Unrealized P&L: CHF {summary.get('unrealized_pnl', 0):,.2f}")
            lines.append(f"Total Return: {summary.get('total_return_pct', 0):.2f}%")
            lines.append(f"Positions: {summary.get('positions_count', 0)}")
            lines.append('\n' + '-' * 80)
            lines.append('POSITIONS')
            lines.append('-' * 80)
            for pos in report.get('positions', []):
                lines.append(f"  {pos['symbol']:>8s}  Value: CHF {pos['market_value']:>12,.2f}  P&L: CHF {pos['unrealized_pnl']:>10,.2f}  Return: {pos['return_pct']:>7.2f}%  Weight: {pos['portfolio_weight']:>5.1f}%")
            lines.append('\n' + '=' * 80)
            stats = report.get('statistics', {})
            lines.append(f"Best Performer:    {stats.get('best_performer', 'N/A')}")
            lines.append(f"Worst Performer:   {stats.get('worst_performer', 'N/A')}")
            lines.append(f"Avg Return:        {stats.get('avg_position_return', 0):.2f}%")
            lines.append('=' * 80)
            report_text = '\n'.join(lines)
            return report_text, 200, {'Content-Type': 'text/plain; charset=utf-8'}
        else:
            return jsonify(report)
        
    except Exception as e:
        logger.error(f"Error generating performance export: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export/evaluation-pdf', methods=['POST'])
def export_evaluation_pdf():
    """Export the AI portfolio evaluation as a formatted PDF report"""
    try:
        from .services.evaluation_pdf_export import get_evaluation_pdf_exporter
        
        data = request.get_json() or {}
        evaluation_data = data.get('evaluation_data', {})
        
        if not evaluation_data:
            return jsonify({'error': 'No evaluation data provided'}), 400
        
        # Get fresh portfolio data for the summary
        portfolio_data = get_current_portfolio_data(include_manual=True)
        if portfolio_data is None:
            portfolio_data = {'positions': [], 'account': {}}
        
        # Generate PDF
        exporter = get_evaluation_pdf_exporter()
        pdf_buffer = exporter.generate_pdf(evaluation_data, portfolio_data)
        
        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'Portfolio_Evaluation_{timestamp}.pdf'
        
        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name=filename,
            mimetype='application/pdf'
        )
        
    except Exception as e:
        logger.error(f"Error generating evaluation PDF: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat', methods=['POST'])
def api_chat():
    """Handle follow-up chat messages for the portfolio evaluation"""
    try:
        from .services.ai_advisor import build_llm_context
        from .services.llm_service import llm_service
        
        data = request.get_json() or {}
        message = data.get('message', '')
        history = data.get('history', [])
        model = data.get('model', GEMINI_MODEL)
        
        if not message:
            return jsonify({'error': 'No message provided'}), 400
            
        portfolio_data = get_current_portfolio_data(include_manual=True)
        if portfolio_data is None:
            portfolio_data = {'positions': [], 'account': {}}
            
        llm_context = build_llm_context(portfolio_data, include_news=True, include_goals=True)
        response = llm_service.generate_evaluation_chat(llm_context, message, history, model)
        
        return jsonify({
            'success': True,
            'response': response.get('response', ''),
            'error': response.get('error', None)
        })
        
    except Exception as e:
        logger.error(f"Error generating chat response: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/position-details/<symbol>', methods=['GET'])
def api_position_details(symbol: str):
    """
    Fetch comprehensive ticker details from IBKR for a specific symbol.
    Returns contract info, live market snapshot, and recent news headlines.
    """
    try:
        connector = get_ibkr_connector()
        if not connector.connected:
            return jsonify({
                'success': False,
                'error': 'Not connected to IBKR',
                'symbol': symbol
            }), 503

        exchange = request.args.get('exchange', 'EBS')
        currency = request.args.get('currency', 'CHF')

        logger.info(f"Fetching ticker details for {symbol} on {exchange}/{currency}")
        data = connector.get_ticker_details(symbol, exchange=exchange, currency=currency)

        if data.get('error') and not data.get('contract'):
            return jsonify({'success': False, **data}), 502

        return jsonify({'success': True, **data})

    except Exception as e:
        logger.error(f"Error fetching position details for {symbol}: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e), 'symbol': symbol}), 500


@app.route('/api/export/goals', methods=['GET'])
def export_goals():
    """Export financial goals progress report"""
    try:
        exporter = get_swiss_tax_exporter()
        format_type = request.args.get('format', 'json')
        
        portfolio_data = get_current_portfolio_data(include_manual=True)
        goals_data = get_goal_progress_data(portfolio_data)
        report = exporter.generate_goal_progress_report(goals_data)
        
        if format_type == 'txt':
            lines = []
            lines.append('=' * 80)
            lines.append('FINANCIAL GOALS PROGRESS REPORT')
            lines.append(f"Date: {report.get('report_date', '')}")
            lines.append('=' * 80)
            overall = report.get('overall_progress', {})
            lines.append(f"\nTotal Goals: {overall.get('total_goals', 0)}")
            lines.append(f"Completed: {overall.get('completed_goals', 0)}")
            lines.append(f"In Progress: {overall.get('in_progress_goals', 0)}")
            lines.append(f"Overall Completion: {overall.get('overall_completion_pct', 0):.1f}%")
            lines.append('\n' + '-' * 80)
            for goal in report.get('goals_summary', []):
                lines.append(f"\n  {goal.get('title', goal.get('goal_key', 'Unknown'))}")
                lines.append(f"    Target:   CHF {goal.get('target', 0):,.2f}")
                lines.append(f"    Current:  CHF {goal.get('current', 0):,.2f}")
                lines.append(f"    Progress: {goal.get('progress_pct', 0):.1f}%")
                lines.append(f"    Status:   {goal.get('status', 'Unknown')}")
                months = goal.get('months_to_goal', 'N/A')
                lines.append(f"    ETA:      {months} months")
            lines.append('\n' + '=' * 80)
            report_text = '\n'.join(lines)
            return report_text, 200, {'Content-Type': 'text/plain; charset=utf-8'}
        else:
            return jsonify(report)
        
    except Exception as e:
        logger.error(f"Error generating goals export: {e}")
        return jsonify({'error': str(e)}), 500


# ACTION ITEMS ENDPOINTS
@app.route('/api/action-items', methods=['GET'])
def api_action_items():
    """Get all actionable growth steps"""
    try:
        portfolio_data = get_current_portfolio_data()
        
        # Handle case when IBKR not connected
        if portfolio_data is None:
            portfolio_data = {'positions': [], 'account': {}}
        
        goals_data = get_goal_progress_data(portfolio_data)
        
        manager = get_action_items_manager()
        action_items = manager.get_action_items(portfolio_data, goals_data)
        
        return jsonify({
            'success': True,
            **action_items
        })
        
    except Exception as e:
        logger.error(f"Error retrieving action items: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/action-items/<item_id>/complete', methods=['POST'])
def api_complete_action_item(item_id):
    """Mark an action item as completed"""
    try:
        manager = get_action_items_manager()
        success = manager.complete_item(item_id)
        
        return jsonify({
            'success': success,
            'item_id': item_id,
            'status': 'completed'
        })
        
    except Exception as e:
        logger.error(f"Error completing action item: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/action-items/<item_id>/dismiss', methods=['POST'])
def api_dismiss_action_item(item_id):
    """Dismiss an action item"""
    try:
        manager = get_action_items_manager()
        success = manager.dismiss_item(item_id)
        
        return jsonify({
            'success': success,
            'item_id': item_id,
            'status': 'dismissed'
        })
        
    except Exception as e:
        logger.error(f"Error dismissing action item: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/action-items/<item_id>/start', methods=['POST'])
def api_start_action_item(item_id):
    """Mark an action item as in progress"""
    try:
        manager = get_action_items_manager()
        success = manager.start_item(item_id)
        
        return jsonify({
            'success': success,
            'item_id': item_id,
            'status': 'in_progress'
        })
        
    except Exception as e:
        logger.error(f"Error starting action item: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/action-items/<item_id>/reset', methods=['POST'])
def api_reset_action_item(item_id):
    """Reset an action item to pending"""
    try:
        manager = get_action_items_manager()
        success = manager.reset_item(item_id)
        
        return jsonify({
            'success': success,
            'item_id': item_id,
            'status': 'pending'
        })
        
    except Exception as e:
        logger.error(f"Error resetting action item: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

