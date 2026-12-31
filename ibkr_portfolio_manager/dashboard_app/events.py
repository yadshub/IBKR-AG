
from flask import request
from flask_socketio import emit
from datetime import datetime
import logging
import threading
import time

from . import socketio
from config import DASHBOARD_CONFIG, MONITORING_CONFIG
from ibkr_connector import get_ibkr_connector
from .services.news import get_financial_news
from .services.portfolio import position_tracker
from .services.portfolio_schema import convert_to_chf
from .services.ai_advisor import get_ai_investment_recommendations
from .services.manual_assets import manual_asset_manager
from .services.history_manager import get_history_manager
from .services.fx_rates import get_fx_service

logger = logging.getLogger(__name__)

_monitor_lock = threading.Lock()
_monitor_running = False

# SocketIO Event Handlers
@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info(f"Client connected: {request.sid}")
    
    try:
        # Check if IBKR is already connected
        connector = get_ibkr_connector()
        status = connector.get_connection_status()
        emit('connection_status', status)
    except Exception as e:
        logger.error(f"Error checking IBKR status: {e}")
        emit('connection_status', {
            'connected': False,
            'monitoring': False,
            'trading_mode': 'live',
            'port': 7496,
            'timestamp': datetime.now().isoformat()
        })

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info(f"Client disconnected: {request.sid}")

def enrich_portfolio_data(portfolio_data, is_simulation: bool = False):
    """Enrich portfolio positions with historical metrics (Sparklines, Week Change, etc.)"""
    positions = portfolio_data.get('positions', [])
    # Never pollute real position history with simulated mock data
    if not is_simulation:
        position_tracker.update_positions(positions)
    for pos in positions:
        symbol = pos.get('Symbol', '')
        market_value = pos.get('Market Value', 0)
        market_price = pos.get('Market Price', 0)
        metrics = position_tracker.get_position_metrics(symbol, market_value, market_price)
        pos.update(metrics)
    return portfolio_data

def _build_live_portfolio_payload(connector):
    """Build an enriched live portfolio payload including daily P&L backfill and manual assets."""
    portfolio_data = connector.get_portfolio_data()
    is_sim = connector._is_simulation_mode()
    portfolio_data = enrich_portfolio_data(portfolio_data, is_simulation=is_sim)

    account = portfolio_data.get('account')
    if isinstance(account, dict):
        raw_daily = account.get('daily_pnl')
        if raw_daily is None or float(raw_daily or 0.0) == 0.0:
            backfill = 0.0
            has_nonzero = False
            for pos in portfolio_data.get('positions', []):
                val = pos.get('today_change_value')
                if val is not None and float(val or 0.0) != 0.0:
                    has_nonzero = True
                    chf_val, _ = convert_to_chf(float(val), pos.get('Currency', 'CHF'))
                    backfill += chf_val
            if has_nonzero:
                account['daily_pnl'] = round(backfill, 2)
            elif raw_daily is None:
                account['daily_pnl'] = 0.0

    try:
        manual_data_list = manual_asset_manager.get_all_assets()
        fx_rates = get_fx_service().get_cached_status()['rates']
        total_manual_value = manual_asset_manager.get_total_value_chf(fx_rates=fx_rates)
        portfolio_data['manual_assets'] = {
            'total_value_chf': total_manual_value,
            'assets': manual_data_list,
        }
        if isinstance(account, dict):
            account['ibkr_total_value'] = account.get('total_value', 0)
    except Exception as e:
        logger.error(f"Error getting manual assets: {e}")

    return portfolio_data, is_sim


def _monitor_loop():
    """Single background loop pushing periodic portfolio updates and NAV snapshots."""
    global _monitor_running
    update_interval = max(5, int(DASHBOARD_CONFIG.get('update_interval', 30)))
    snapshot_interval = max(60, int(MONITORING_CONFIG.get('snapshot_interval', 300)))
    save_snapshots = bool(MONITORING_CONFIG.get('save_snapshots', True))
    last_snapshot_ts = 0.0
    logger.info(
        f"Starting live monitor loop (interval={update_interval}s, snapshot_interval={snapshot_interval}s, save_snapshots={save_snapshots})"
    )
    try:
        while True:
            socketio.sleep(update_interval)
            connector = get_ibkr_connector()
            if not connector.connected or not connector.monitoring:
                logger.info("Monitor loop stopping: IBKR disconnected or monitoring stopped")
                break
            try:
                payload, is_sim = _build_live_portfolio_payload(connector)
                if save_snapshots and not is_sim and (time.monotonic() - last_snapshot_ts) >= snapshot_interval:
                    acct = payload.get('account') or {}
                    ibkr_total = float(acct.get('total_value') or 0.0) + float(acct.get('total_cash') or 0.0)
                    if ibkr_total > 0:
                        get_history_manager().add_snapshot(ibkr_total)
                        last_snapshot_ts = time.monotonic()
                        logger.info(f"Saved automatic NAV snapshot: CHF {ibkr_total:,.2f}")
                socketio.emit('portfolio_update', payload)
            except Exception as exc:
                logger.error(f"Error in monitor loop tick: {exc}")
    finally:
        with _monitor_lock:
            _monitor_running = False
        logger.info("Monitor loop exited")


def _ensure_monitor_loop():
    """Start the background monitor loop if not already running."""
    global _monitor_running
    with _monitor_lock:
        if _monitor_running:
            return
        _monitor_running = True
    socketio.start_background_task(_monitor_loop)


@socketio.on('connect_ibkr')
def handle_connect_ibkr():
    """Handle IBKR connection request"""
    logger.info("IBKR connection requested")
    
    try:
        # Get IBKR connector instance
        connector = get_ibkr_connector()
        
        # Try to connect to IBKR
        if connector.connect():
            connector.start_monitoring()
            status = connector.get_connection_status()
            logger.info(f"Successfully connected to IBKR: {status}")
            emit('connection_status', status)
            
            # Send initial enriched portfolio data
            portfolio_data, _ = _build_live_portfolio_payload(connector)
            emit('portfolio_update', portfolio_data)

            # Ensure single periodic auto-refresh + snapshot loop is running
            _ensure_monitor_loop()
            
        else:
            logger.error("Failed to connect to IBKR")
            emit('connection_status', {
                'connected': False,
                'monitoring': False,
                'simulation': False,
                'trading_mode': connector.trading_mode,
                'port': connector.port,
                'timestamp': datetime.now().isoformat(),
                'error': connector.last_error or f'Connection failed at {connector.host}:{connector.port} - ensure IBKR TWS/Gateway is running.'
            })
    except Exception as e:
        logger.error(f"Error in IBKR connection: {e}")
        emit('connection_status', {
            'connected': False,
            'monitoring': False,
            'trading_mode': 'live',
            'port': 7496,
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        })

@socketio.on('disconnect_ibkr')
def handle_disconnect_ibkr():
    """Handle IBKR disconnection request"""
    logger.info("IBKR disconnection requested")
    
    try:
        connector = get_ibkr_connector()
        connector.stop_monitoring()
        connector.disconnect()
        
        emit('connection_status', {
            'connected': False,
            'monitoring': False,
            'trading_mode': connector.trading_mode,
            'port': connector.port,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error during IBKR disconnection: {e}")
        emit('connection_status', {
            'connected': False,
            'monitoring': False,
            'trading_mode': 'live',
            'port': 7496,
            'timestamp': datetime.now().isoformat()
        })

@socketio.on('request_data_update')
def handle_data_update():
    """Handle data update request"""
    logger.info("Data update requested")
    
    try:
        connector = get_ibkr_connector()
        
        if connector.connected:
            portfolio_data, is_sim = _build_live_portfolio_payload(connector)

            # DIAGNOSTIC: LOG DATA FOR USER VERIFICATION
            logger.info("\n" + "="*50)
            logger.info("!!! BACKEND EMITTING PORTFOLIO DATA !!!")
            logger.info(f"Timestamp: {portfolio_data.get('timestamp')}")
            logger.info(f"Positions Count: {len(portfolio_data.get('positions', []))}")
            if portfolio_data.get('positions'):
                logger.info("First Position Sample:")
                logger.info(portfolio_data['positions'][0])
            logger.info("="*50 + "\n")
            
            data_label = "simulated" if is_sim else "real"
            logger.info(f"Retrieved {data_label} IBKR data: {len(portfolio_data.get('positions', []))} positions")
            emit('portfolio_update', portfolio_data)
        else:

            # Return empty IBKR state while still surfacing manual assets
            logger.info("IBKR not connected, sending empty state with manual assets")
            try:
                manual_data_list = manual_asset_manager.get_all_assets()
                fx_rates = get_fx_service().get_cached_status()['rates']
                total_manual_value = manual_asset_manager.get_total_value_chf(fx_rates=fx_rates)
            except Exception as e:
                logger.error(f"Error loading manual assets for disconnected state: {e}")
                manual_data_list = []
                total_manual_value = 0.0
            
            emit('portfolio_update', {
                'account': {
                    'account_id': 'NOT CONNECTED',
                    'total_value': 0.00,
                    'total_cash': 0.00,
                    'unrealized_pnl': 0.00,
                    'positions_count': 0,
                    'status': 'disconnected'
                },
                'positions': [],
                'manual_assets': {'total_value_chf': total_manual_value, 'assets': manual_data_list},
                'ai_advisor': {
                    'portfolio_health': {
                        'overall_score': 0,
                        'risk_score': 0,
                        'diversification_score': 0
                    },
                    'recommendations': [
                        'Waiting for IBKR connection...',
                        'Please verify connection in the sidebar'
                    ]
                }
            })
            
    except Exception as e:
        logger.error(f"Error getting portfolio data: {e}")
        emit('portfolio_update', {
            'account': {
                'account_id': 'ERROR',
                'total_value': 0.00,
                'total_cash': 0.00,
                'unrealized_pnl': 0.00,
                'positions_count': 0
            },
            'positions': [],
            'ai_advisor': {
                'portfolio_health': {
                    'overall_score': 0,
                    'risk_score': 0,
                    'diversification_score': 0
                },
                'recommendations': [
                    f'Error retrieving data: {str(e)}',
                    'Check IBKR connection and try again'
                ]
            }
        })

@socketio.on('request_news_update')
def handle_news_request():
    """Handle request for financial news"""
    try:
        logger.info("Fetching financial news...")
        news_items = get_financial_news()
        emit('news_update', {'news': news_items})
    except Exception as e:
        logger.error(f"Error fetching news: {e}")
        emit('news_update', {
            'news': [{
                'title': 'News Service Temporarily Unavailable',
                'summary': 'Unable to fetch financial news. Please try again later.',
                'link': '#',
                'published': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }]
        })

@socketio.on('request_portfolio_history')
def handle_history_request():
    """Handle request for historical portfolio performance"""
    try:
        manager = get_history_manager()
        history = manager.get_history()
        emit('portfolio_history', history)
    except Exception as e:
        logger.error(f"Error serving history: {e}")
        emit('portfolio_history', [])

@socketio.on('request_investment_recommendations')
def handle_investment_recommendations_request(data=None):
    """Handle request for AI investment recommendations"""
    client_sid = getattr(request, 'sid', None)
    claude_model = data.get('claude_model') if data else None
    
    # 1. FETCH IBKR DATA ON MAIN THREAD to avoid asyncio cross-thread deadlock
    connector = get_ibkr_connector()
    safe_portfolio_data = {}
    
    if connector and connector.connected:
        try:
            safe_portfolio_data = connector.get_portfolio_data()
        except Exception as e:
            logger.warning(f"Could not get portfolio data from main thread: {e}")
            safe_portfolio_data = {'account': {'total_value': 0}, 'positions': [], 'manual_assets': {}}
    else:
        safe_portfolio_data = {'account': {'total_value': 0}, 'positions': [], 'manual_assets': {}}

    def _generate(portfolio_data):
        try:
            logger.info(f"Generating AI investment recommendations... (Requested Model: {claude_model})")
            
            # Fetch Manual Assets (file IO is thread-safe enough here)
            try:
                manual_data_list = manual_asset_manager.get_all_assets()
                total_manual_value = manual_asset_manager.get_total_value_chf()
                
                portfolio_data['manual_assets'] = {
                    'total_value_chf': total_manual_value,
                    'assets': manual_data_list
                }
                
                if 'account' in portfolio_data:
                    current_total = portfolio_data['account'].get('total_value', 0)
                    portfolio_data['account']['ibkr_total_value'] = current_total 
                    
            except Exception as e:
                logger.error(f"Error injecting manual assets into AI context: {e}")
                portfolio_data['manual_assets'] = {'total_value_chf': 0, 'assets': []}
            
            portfolio_data['claude_model'] = claude_model
            ai_data = get_ai_investment_recommendations(portfolio_data)
            
            if client_sid:
                socketio.emit('investment_recommendations', ai_data, to=client_sid)
            else:
                socketio.emit('investment_recommendations', ai_data)
            
        except Exception as e:
            logger.error(f"Error generating investment recommendations: {e}")
            error_data = {
                'recommendations': [{
                    'title': 'AI Recommendations Temporarily Unavailable',
                    'description': 'Unable to generate recommendations at this time.',
                    'risk_level': 'N/A',
                    'potential_return': 'N/A',
                    'time_horizon': 'N/A',
                    'action': 'Please try again later',
                    'priority': 'Info'
                }]
            }
            if client_sid:
                socketio.emit('investment_recommendations', error_data, to=client_sid)
            else:
                socketio.emit('investment_recommendations', error_data)
                
    socketio.start_background_task(_generate, safe_portfolio_data)

@socketio.on('request_portfolio_evaluation')
def handle_portfolio_evaluation_request(data=None):
    """Handle request for deep AI portfolio evaluation"""
    client_sid = getattr(request, 'sid', None)
    claude_model = data.get('claude_model') if data else None
    
    # 1. FETCH IBKR DATA ON MAIN THREAD to avoid asyncio cross-thread deadlock
    connector = get_ibkr_connector()
    safe_portfolio_data = {}
    
    if connector and connector.connected:
        try:
            safe_portfolio_data = connector.get_portfolio_data()
        except Exception as e:
            logger.warning(f"Could not get portfolio data from main thread: {e}")
            safe_portfolio_data = {'account': {'total_value': 0}, 'positions': [], 'manual_assets': {}}
    else:
        safe_portfolio_data = {'account': {'total_value': 0}, 'positions': [], 'manual_assets': {}}

    def _generate(portfolio_data):
        try:
            logger.info(f"Generating AI portfolio evaluation... (Requested Model: {claude_model})")
            
            # Fetch Manual Assets
            try:
                manual_data_list = manual_asset_manager.get_all_assets()
                total_manual_value = manual_asset_manager.get_total_value_chf()
                
                portfolio_data['manual_assets'] = {
                    'total_value_chf': total_manual_value,
                    'assets': manual_data_list
                }
                
                if 'account' in portfolio_data:
                    current_total = portfolio_data['account'].get('total_value', 0)
                    portfolio_data['account']['ibkr_total_value'] = current_total 
                    
            except Exception as e:
                logger.error(f"Error injecting manual assets into AI context: {e}")
                portfolio_data['manual_assets'] = {'total_value_chf': 0, 'assets': []}
            
            portfolio_data['claude_model'] = claude_model
            
            from dashboard_app.services.ai_advisor import get_portfolio_evaluation
            ai_data = get_portfolio_evaluation(portfolio_data)
            
            if client_sid:
                socketio.emit('portfolio_evaluation', ai_data, to=client_sid)
            else:
                socketio.emit('portfolio_evaluation', ai_data)
            
        except Exception as e:
            logger.error(f"Error generating portfolio evaluation: {e}")
            error_payload = {
                'error': str(e),
                'is_ai_generated': False,
                'evaluation': {
                     'overall_health_score': 0,
                     'risk_profile': 'Unknown',
                     'executive_summary': 'Portfolio evaluation unavailable due to a system error. Please try again later.',
                     'detailed_analysis': '',
                     'strengths': [],
                     'areas_for_improvement': [],
                     'strategic_outlook': ''
                }
            }
            if client_sid:
                socketio.emit('portfolio_evaluation', error_payload, to=client_sid)
            else:
                socketio.emit('portfolio_evaluation', error_payload)

    socketio.start_background_task(_generate, safe_portfolio_data)

@socketio.on('request_evaluation_chat')
def handle_evaluation_chat_request(data=None):
    """Handle follow-up chat messages for the portfolio evaluation"""
    client_sid = getattr(request, 'sid', None)
    
    if not data:
        error_msg = {"error": "No data received for chat request."}
        if client_sid:
            socketio.emit('evaluation_chat_response', error_msg, to=client_sid)
        else:
            socketio.emit('evaluation_chat_response', error_msg)
        return
        
    message = data.get('message', '')
    history = data.get('history', [])
    claude_model = data.get('claude_model')
    
    # 1. FETCH IBKR DATA ON MAIN THREAD
    connector = get_ibkr_connector()
    safe_portfolio_data = {}
    
    if connector and connector.connected:
        try:
            safe_portfolio_data = connector.get_portfolio_data()
        except Exception as e:
            logger.warning(f"Could not get portfolio data from main thread for chat: {e}")
            safe_portfolio_data = {'account': {'total_value': 0}, 'positions': [], 'manual_assets': {}}
    else:
        safe_portfolio_data = {'account': {'total_value': 0}, 'positions': [], 'manual_assets': {}}

    def _generate_chat(portfolio_data):
        try:
            logger.info(f"Generating AI chat response... (Model: {claude_model})")
            
            # Fetch Manual Assets
            try:
                manual_data_list = manual_asset_manager.get_all_assets()
                total_manual_value = manual_asset_manager.get_total_value_chf()
                
                portfolio_data['manual_assets'] = {
                    'total_value_chf': total_manual_value,
                    'assets': manual_data_list
                }
                
                if 'account' in portfolio_data:
                    current_total = portfolio_data['account'].get('total_value', 0)
                    portfolio_data['account']['ibkr_total_value'] = current_total 
                    
            except Exception as e:
                logger.error(f"Error injecting manual assets into chat context: {e}")
                portfolio_data['manual_assets'] = {'total_value_chf': 0, 'assets': []}
            
            from dashboard_app.services.ai_advisor import handle_chat_message
            ai_data = handle_chat_message(portfolio_data, message, history, claude_model_name=claude_model)
            
            if client_sid:
                socketio.emit('evaluation_chat_response', ai_data, to=client_sid)
            else:
                socketio.emit('evaluation_chat_response', ai_data)
            
        except Exception as e:
            logger.error(f"Error generating chat response: {e}")
            error_payload = {'error': str(e)}
            if client_sid:
                socketio.emit('evaluation_chat_response', error_payload, to=client_sid)
            else:
                socketio.emit('evaluation_chat_response', error_payload)

    socketio.start_background_task(_generate_chat, safe_portfolio_data)


@socketio.on('request_position_chat')
def handle_position_chat_request(data=None):
    """Handle chat messages focused on a specific portfolio position."""
    client_sid = getattr(request, 'sid', None)

    if not data:
        error_msg = {"error": "No data received for position chat request."}
        if client_sid:
            socketio.emit('position_chat_response', error_msg, to=client_sid)
        else:
            socketio.emit('position_chat_response', error_msg)
        return

    message = data.get('message', '')
    history = data.get('history', [])
    symbol = data.get('symbol', '')
    position_data = data.get('position_data', {})
    claude_model = data.get('claude_model')
    ticker_details = data.get('ticker_details')  # Pre-fetched IBKR data from frontend

    if not message or not symbol:
        error_msg = {"error": "Missing message or symbol for position chat."}
        if client_sid:
            socketio.emit('position_chat_response', error_msg, to=client_sid)
        else:
            socketio.emit('position_chat_response', error_msg)
        return

    # 1. FETCH PORTFOLIO CONTEXT ON MAIN THREAD (safe pattern)
    connector = get_ibkr_connector()
    safe_portfolio_data = {}

    if connector and connector.connected:
        try:
            safe_portfolio_data = connector.get_portfolio_data()
        except Exception as e:
            logger.warning(f"Could not get portfolio data from main thread for position chat: {e}")
            safe_portfolio_data = {'account': {'total_value': 0}, 'positions': [], 'manual_assets': {}}
    else:
        safe_portfolio_data = {'account': {'total_value': 0}, 'positions': [], 'manual_assets': {}}

    def _generate_position_chat(portfolio_data):
        try:
            logger.info(f"[Position Chat] Generating AI response for symbol={symbol} model={claude_model} has_ticker_details={bool(ticker_details)}")

            # Enrich with manual assets
            try:
                manual_data_list = manual_asset_manager.get_all_assets()
                total_manual_value = manual_asset_manager.get_total_value_chf()
                portfolio_data['manual_assets'] = {
                    'total_value_chf': total_manual_value,
                    'assets': manual_data_list
                }
                if 'account' in portfolio_data:
                    current_total = portfolio_data['account'].get('total_value', 0)
                    portfolio_data['account']['ibkr_total_value'] = current_total
            except Exception as e:
                logger.error(f"Error injecting manual assets into position chat context: {e}")
                portfolio_data['manual_assets'] = {'total_value_chf': 0, 'assets': []}

            from dashboard_app.services.ai_advisor import build_llm_context
            from dashboard_app.services.llm_service import llm_service
            llm_context = build_llm_context(portfolio_data, include_news=True)
            ai_data = llm_service.generate_position_chat(
                llm_context, symbol, position_data, message, history,
                claude_model=claude_model or 'gemini',
                ticker_details=ticker_details
            )

            if client_sid:
                socketio.emit('position_chat_response', ai_data, to=client_sid)
            else:
                socketio.emit('position_chat_response', ai_data)

        except Exception as e:
            logger.error(f"Error generating position chat response: {e}")
            error_payload = {'error': str(e)}
            if client_sid:
                socketio.emit('position_chat_response', error_payload, to=client_sid)
            else:
                socketio.emit('position_chat_response', error_payload)

    socketio.start_background_task(_generate_position_chat, safe_portfolio_data)
