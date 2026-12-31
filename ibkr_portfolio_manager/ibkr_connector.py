"""
IBKR Connector for Dashboard
Provides real-time data from Interactive Brokers API

Threading architecture:
  - One dedicated background thread ("IB_Event_Loop") owns the asyncio event loop
    and the single ib_insync IB() connection.
  - Flask/SocketIO worker threads submit work via asyncio.run_coroutine_threadsafe()
    and block on future.result(timeout=...) — no deadlocks, no second connections.
"""

import asyncio
import logging
import math
import os
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import xml.etree.ElementTree as ET

try:
    from ib_insync import IB, Stock, TagValue
    import ib_insync.util as ib_util
    import nest_asyncio
except ImportError:
    print("Please install required packages: pip install ib-insync nest_asyncio")
    raise

from config import IBKR_CONFIG
from dashboard_app.services.portfolio_schema import convert_to_chf, get_security_info


class IBKRConnector:
    """Thread-safe connector for IBKR data in Flask/SocketIO dashboard.

    A single IB() lives on a dedicated background asyncio event loop thread.
    All calls from Flask threads are dispatched there via run_coroutine_threadsafe.
    """

    def __init__(self):
        self.connected = False
        self.monitoring = False
        self.simulation_mode = False
        self.last_error: Optional[str] = None
        self.host = IBKR_CONFIG.get('host', '127.0.0.1')
        self.port = IBKR_CONFIG.get('port', 7496)
        self.client_id = IBKR_CONFIG.get('client_id', 25)
        self.trading_mode = IBKR_CONFIG.get('trading_mode', 'live')

        self.logger = logging.getLogger(__name__)

        # Cache for data — written/read under _lock
        self._account_summary: Dict = {}
        self._positions: List = []
        self._last_update: Optional[datetime] = None
        self._pnl_sub = None
        self._daily_pnl: Optional[float] = None
        self._lock = threading.Lock()

        # ── Background IB event loop ──────────────────────────────────────
        self._ib_loop = asyncio.new_event_loop()
        # Apply nest_asyncio so ib_insync's internal run() works inside run_forever()
        nest_asyncio.apply(self._ib_loop)

        self._thread = threading.Thread(
            target=self._run_event_loop,
            daemon=True,
            name="IB_Event_Loop",
        )
        self._thread.start()

        # Create IB() on the background loop so its internal references bind there
        self._run_on_ib_loop(self._async_create_ib())

    # ── Background loop helpers ───────────────────────────────────────────

    def _run_event_loop(self):
        asyncio.set_event_loop(self._ib_loop)
        self._ib_loop.run_forever()

    async def _async_create_ib(self):
        self.ib = IB()

    def _run_on_ib_loop(self, coro, timeout: float = 15.0):
        """Submit a coroutine to the IB background loop and block until done."""
        if not self._ib_loop.is_running():
            raise RuntimeError("IB event loop is not running")
        future = asyncio.run_coroutine_threadsafe(coro, self._ib_loop)
        return future.result(timeout=timeout)

    # ── Connection status ─────────────────────────────────────────────────

    def get_connection_status(self) -> Dict[str, Any]:
        status: Dict[str, Any] = {
            'connected': self.connected,
            'monitoring': self.monitoring,
            'simulation': self.simulation_mode,
            'trading_mode': self.trading_mode,
            'port': self.port,
            'timestamp': datetime.now().isoformat(),
        }
        if self.last_error:
            status['error'] = self.last_error
        return status

    # ── Connect / Disconnect ──────────────────────────────────────────────

    def connect(self) -> bool:
        """Connect to IBKR TWS/Gateway."""
        try:
            self.logger.info(f"Connecting to IBKR at {self.host}:{self.port} clientId={self.client_id}")
            self._run_on_ib_loop(
                self.ib.connectAsync(self.host, self.port, clientId=self.client_id, timeout=10),
                timeout=15.0,
            )
            self.last_error = None
            self.simulation_mode = False
            self.connected = True
            self.logger.info("Connected to IBKR")
            self._fetch_initial_data()
            return True

        except Exception as e:
            self.logger.error(f"Failed to connect to IBKR: {e}")
            self.connected = False
            self.simulation_mode = False
            self.last_error = (
                f"Could not connect to IBKR TWS/Gateway at {self.host}:{self.port} ({e}). "
                "Make sure TWS or IB Gateway is running with API enabled."
            )
            allow_sim = os.getenv('IBKR_ALLOW_SIMULATION', '').strip().lower() in ('1', 'true', 'yes')
            if allow_sim:
                self.simulation_mode = True
                self.logger.warning("⚠️ IBKR_ALLOW_SIMULATION enabled — falling back to SIMULATION MODE")
                self._simulate_mock_data()
                self.connected = True
                return True
            with self._lock:
                self._account_summary = {}
                self._positions = []
                self._last_update = None
            return False

    def disconnect(self):
        """Disconnect from IBKR."""
        try:
            if self.connected:
                self.monitoring = False
                if not self.simulation_mode:
                    self._run_on_ib_loop(self._async_disconnect(), timeout=10.0)
                self.connected = False
                self.simulation_mode = False
                self.last_error = None
                self.logger.info("Disconnected from IBKR")
        except Exception as e:
            self.logger.error(f"Error during disconnect: {e}")

    async def _async_disconnect(self):
        if self._pnl_sub is not None:
            try:
                self.ib.cancelPnL(self._pnl_sub.account, getattr(self._pnl_sub, 'modelCode', ''))
            except Exception as e:
                self.logger.debug(f"cancelPnL ignored during disconnect: {e}")
            finally:
                self._pnl_sub = None
        self._daily_pnl = None
        try:
            self.ib.cancelAccountSummary()
        except Exception:
            pass
        self.ib.disconnect()

    # ── Initial data fetch ────────────────────────────────────────────────

    def _fetch_initial_data(self):
        """Fetch initial portfolio data after connecting."""
        try:
            self._run_on_ib_loop(self._async_fetch_initial(), timeout=20.0)
            self._update_cached_data()
        except Exception as e:
            self.logger.error(f"Error fetching initial data: {e}")

    async def _async_fetch_initial(self):
        # reqPositionsAsync populates ib.positions() / ib.portfolio()
        await self.ib.reqPositionsAsync()
        # reqAccountSummaryAsync populates ib.accountSummary() (fire-and-forget, returns None)
        await self.ib.reqAccountSummaryAsync()
        # Give account values a moment to arrive
        await asyncio.sleep(2.0)
        # Subscribe to account-level daily P&L when an account ID is available
        try:
            portfolio_items = list(self.ib.portfolio())
            summary_items = list(self.ib.accountSummary())
            account_id = (
                portfolio_items[0].account
                if portfolio_items
                else (summary_items[0].account if summary_items else None)
            )
            if account_id:
                self._pnl_sub = self.ib.reqPnL(account_id)
                await asyncio.sleep(0.5)
        except Exception as e:
            self.logger.warning(f"Could not subscribe to IBKR daily PnL (non-fatal): {e}")
            self._pnl_sub = None

    # ── Data cache ────────────────────────────────────────────────────────

    async def _async_read_ib_snapshot(self):
        """Read portfolio items, account summary, and daily PnL safely on the IB event loop."""
        raw_daily_pnl = getattr(self._pnl_sub, 'dailyPnL', None) if self._pnl_sub is not None else None
        return list(self.ib.portfolio()), list(self.ib.accountSummary()), raw_daily_pnl

    def _update_cached_data(self):
        """Refresh cached account summary and positions from IB object."""
        try:
            portfolio_items, summary_items, raw_daily_pnl = self._run_on_ib_loop(
                self._async_read_ib_snapshot(), timeout=10.0
            )
            if not portfolio_items:
                self.logger.warning("_update_cached_data: portfolio() is empty")
                return

            daily_pnl_val = 0.0
            if raw_daily_pnl is not None:
                try:
                    candidate = float(raw_daily_pnl)
                    if math.isfinite(candidate) and abs(candidate) < 1e15:
                        daily_pnl_val = candidate
                        self._daily_pnl = candidate
                except (TypeError, ValueError):
                    pass

            total_market_value = 0.0
            total_unrealized_pnl = 0.0
            new_positions = []

            for i in portfolio_items:
                if i.position == 0:
                    continue
                currency = (i.contract.currency or 'CHF').upper()
                mv_local = float(i.marketValue or 0)
                pnl_local = float(i.unrealizedPNL or 0)
                mv_chf, _ = convert_to_chf(mv_local, currency)
                pnl_chf, _ = convert_to_chf(pnl_local, currency)
                total_market_value += mv_chf
                total_unrealized_pnl += pnl_chf

                sec = get_security_info(i.contract.symbol, currency)
                desc = i.contract.description or i.contract.localSymbol or i.contract.symbol
                new_positions.append({
                    'Symbol': i.contract.symbol,
                    'Description': desc,
                    'CorporateName': sec.get('name', desc) if sec.get('name') != i.contract.symbol.upper() else desc,
                    'Position': i.position,
                    'Market Price': float(i.marketPrice or 0),
                    'Market Value': mv_local,
                    'Market Value CHF': round(mv_chf, 2),
                    'Unrealized PnL': pnl_local,
                    'Unrealized PnL CHF': round(pnl_chf, 2),
                    'Average Cost': float(i.averageCost or 0),
                    'Currency': currency,
                })

            total_cash = 0.0
            base_cash = None
            chf_cash = None
            other_cash_sum = 0.0
            for item in summary_items:
                if item.tag == 'TotalCashValue':
                    try:
                        val = float(item.value)
                    except (TypeError, ValueError):
                        continue
                    ccy = (item.currency or '').upper()
                    if ccy == 'CHF':
                        chf_cash = val
                    elif ccy == 'BASE':
                        base_cash = val
                    elif ccy:
                        cash_chf, _ = convert_to_chf(val, ccy)
                        other_cash_sum += cash_chf

            if chf_cash is not None:
                total_cash = chf_cash
            elif base_cash is not None:
                total_cash = base_cash
            else:
                total_cash = other_cash_sum

            account_id = portfolio_items[0].account

            new_summary = {
                'account_id': account_id,
                'total_value': round(total_market_value, 2),
                'total_cash': round(total_cash, 2),
                'unrealized_pnl': round(total_unrealized_pnl, 2),
                'daily_pnl': round(daily_pnl_val, 2),
                'positions_count': len(new_positions),
                'currency': 'CHF',
            }

            with self._lock:
                self._account_summary = new_summary
                self._positions = new_positions
                self._last_update = datetime.now()

            self.logger.info(
                f"Cached {len(new_positions)} positions, total=CHF {total_market_value:,.2f}"
            )

        except Exception as e:
            self.logger.error(f"Error updating cached data: {e}")

    # ── Simulation mode ───────────────────────────────────────────────────

    def _is_simulation_mode(self) -> bool:
        return self.simulation_mode or '(SIM)' in str(self._account_summary.get('account_id', ''))

    def _simulate_mock_data(self):
        with self._lock:
            self._account_summary = {
                'account_id': 'DU12345 (SIM)',
                'total_value': 2815.07,
                'total_cash': 0.0,
                'unrealized_pnl': -92.18,
                'daily_pnl': 18.45,
                'positions_count': 6,
            }
            self._positions = [
                {'Symbol': 'ABBN', 'Description': 'ABB Ltd', 'CorporateName': 'ABB Ltd', 'Position': 5, 'Market Price': 63.14, 'Market Value': 315.70, 'Unrealized PnL': 17.10, 'Average Cost': 59.72, 'Currency': 'CHF'},
                {'Symbol': 'CHSPI', 'Description': 'iShares Core SPI', 'CorporateName': 'iShares Core SPI ETF', 'Position': 12.1314, 'Market Price': 151.31, 'Market Value': 1835.65, 'Unrealized PnL': -79.37, 'Average Cost': 157.86, 'Currency': 'CHF'},
                {'Symbol': 'NESN', 'Description': 'Nestlé S.A.', 'CorporateName': 'Nestlé S.A.', 'Position': 1.5, 'Market Price': 76.37, 'Market Value': 114.56, 'Unrealized PnL': 0.01, 'Average Cost': 76.38, 'Currency': 'CHF'},
                {'Symbol': 'NOVN', 'Description': 'Novartis AG', 'CorporateName': 'Novartis AG', 'Position': 1, 'Market Price': 119.14, 'Market Value': 119.14, 'Unrealized PnL': -10.80, 'Average Cost': 129.94, 'Currency': 'CHF'},
                {'Symbol': 'ROP', 'Description': 'Roche Holding AG', 'CorporateName': 'Roche Holding AG', 'Position': 1, 'Market Price': 312.50, 'Market Value': 312.50, 'Unrealized PnL': 14.90, 'Average Cost': 297.60, 'Currency': 'CHF'},
                {'Symbol': 'UBSG', 'Description': 'UBS Group AG', 'CorporateName': 'UBS Group AG', 'Position': 4, 'Market Price': 29.38, 'Market Value': 117.52, 'Unrealized PnL': -34.0, 'Average Cost': 37.88, 'Currency': 'CHF'},
            ]
            self._last_update = datetime.now()

    # ── Public data accessors ─────────────────────────────────────────────

    def get_account_summary(self) -> Dict[str, Any]:
        if not self.connected:
            return {}
        try:
            with self._lock:
                age = (datetime.now() - self._last_update).total_seconds() if self._last_update else 999
            if age > 30 and not self._is_simulation_mode():
                self._update_cached_data()
            with self._lock:
                return self._account_summary.copy()
        except Exception as e:
            self.logger.error(f"Error getting account summary: {e}")
            return {}

    def get_positions(self) -> List[Dict[str, Any]]:
        if not self.connected:
            return []
        try:
            with self._lock:
                age = (datetime.now() - self._last_update).total_seconds() if self._last_update else 999
            if age > 30 and not self._is_simulation_mode():
                self._update_cached_data()
            with self._lock:
                return self._positions.copy()
        except Exception as e:
            self.logger.error(f"Error getting positions: {e}")
            return []

    def get_portfolio_data(self) -> Dict[str, Any]:
        account_summary = self.get_account_summary()
        positions = self.get_positions()
        ai_advisor = self._generate_ai_insights(positions, account_summary)
        return {
            'account': account_summary,
            'positions': positions,
            'ai_advisor': ai_advisor,
        }

    def _generate_ai_insights(self, positions: List[Dict], account_summary: Dict) -> Dict[str, Any]:
        if not positions:
            return {
                'portfolio_health': {'overall_score': 0, 'risk_score': 0, 'diversification_score': 0},
                'recommendations': ['No positions found'],
            }
        try:
            symbols = len(positions)
            diversification_score = min(100, symbols * 20)
            total_value = sum(p.get('Market Value', 0) for p in positions)
            if total_value > 0:
                largest_pct = max(p.get('Market Value', 0) / total_value for p in positions) * 100
                risk_score = min(100, largest_pct * 2)
            else:
                largest_pct = risk_score = 0
            overall_score = max(0, (100 - risk_score) * 0.6 + diversification_score * 0.4)

            recommendations = []
            if symbols < 3:
                recommendations.append("Consider diversifying with more positions")
            if largest_pct > 40:
                recommendations.append("Large position concentration — consider rebalancing")
            if account_summary.get('unrealized_pnl', 0) >= 0:
                recommendations.append("Portfolio showing positive unrealized gains")
            else:
                recommendations.append("Monitor underperforming positions")
            if not recommendations:
                recommendations.append("Portfolio appears well-balanced")

            return {
                'portfolio_health': {
                    'overall_score': int(overall_score),
                    'risk_score': int(risk_score),
                    'diversification_score': int(diversification_score),
                },
                'recommendations': recommendations,
            }
        except Exception as e:
            self.logger.error(f"Error generating AI insights: {e}")
            return {
                'portfolio_health': {'overall_score': 50, 'risk_score': 50, 'diversification_score': 50},
                'recommendations': ['Unable to analyse portfolio'],
            }

    # ── Monitoring helpers ────────────────────────────────────────────────

    def start_monitoring(self):
        self.monitoring = True
        self.logger.info("Started portfolio monitoring")

    def stop_monitoring(self):
        self.monitoring = False
        self.logger.info("Stopped portfolio monitoring")

    # ── Ticker details ────────────────────────────────────────────────────

    def get_ticker_details(self, symbol: str, exchange: str = 'EBS', currency: str = 'CHF') -> Dict[str, Any]:
        """Fetch contract details + market snapshot + news via the shared background
        connection. No second connection is created.
        """
        self.logger.info(f"[ticker_details] START {symbol} exchange={exchange} currency={currency}")

        if not self.connected:
            return {'error': 'Not connected to IBKR', 'symbol': symbol}

        if self._is_simulation_mode():
            self.logger.info(f"[ticker_details] Simulation mode — returning stub for {symbol}")
            import random
            price = random.uniform(100, 500)
            return {
                'symbol': symbol, 'exchange': exchange, 'currency': currency,
                'contract': {
                    'conId': 9991234, 'symbol': symbol, 'localSymbol': symbol,
                    'description': f'{symbol} (Simulation)', 'exchange': exchange,
                    'currency': currency, 'secType': 'STK', 'industry': 'N/A (Simulation)',
                },
                'market_data': {
                    'last': round(price, 2), 'bid': round(price - 0.05, 2), 'ask': round(price + 0.05, 2),
                    'open': round(price * 0.98, 2), 'high': round(price * 1.02, 2), 'low': round(price * 0.97, 2),
                    'close': round(price * 0.99, 2), 'volume': random.randint(100000, 1000000),
                },
                'news': [
                    {'title': f'Simulated News: {symbol} reports strong earnings', 'published': '2024-03-29 10:00', 'source': 'Sim-News'},
                    {'title': f'Simulated News: Analysts upgrade {symbol}', 'published': '2024-03-28 14:30', 'source': 'Sim-News'}
                ],
                'fundamentals': {
                    'summary': "Roche Holding AG (Roche) is a research-based healthcare company. The Company's operating businesses are organized into two divisions: Pharmaceuticals and Diagnostics. (Simulation Note: This mock summary helps LLM identify symbols correctly like ROP on SIX Swiss Exchange).",
                },
                'timestamp': datetime.now().isoformat(), 'simulation': True,
            }

        result: Dict[str, Any] = {
            'symbol': symbol, 'exchange': exchange, 'currency': currency,
            'contract': {}, 'market_data': {}, 'news': [], 'fundamentals': {},
            'timestamp': datetime.now().isoformat(),
        }

        try:
            self._run_on_ib_loop(
                self._async_get_ticker_details(symbol, exchange, currency, result),
                timeout=30.0,
            )
        except Exception as e:
            self.logger.error(f"[ticker_details] Failed for {symbol}: {e}")
            result['error'] = str(e)

        return result

    async def _async_get_ticker_details(self, symbol: str, exchange: str, currency: str,
                                         result: Dict[str, Any]):
        """Run entirely on the IB background loop — safe to use ib.sleep()."""
        contract = Stock(symbol, exchange, currency)

        # 1. Contract details
        try:
            details_list = await self.ib.reqContractDetailsAsync(contract)
            if details_list:
                details = details_list[0]
                c = details.contract
                result['contract'] = {
                    'conId': c.conId,
                    'symbol': c.symbol,
                    'localSymbol': c.localSymbol or '',
                    'description': c.description or c.localSymbol or symbol,
                    'exchange': c.exchange or exchange,
                    'primaryExch': getattr(c, 'primaryExch', ''),
                    'currency': c.currency,
                    'secType': c.secType,
                    'isin': getattr(details, 'cusip', '') or '',
                    'industry': getattr(details, 'industry', '') or '',
                    'category': getattr(details, 'category', '') or '',
                    'subcategory': getattr(details, 'subcategory', '') or '',
                    'longName': getattr(details, 'longName', '') or '',
                    'minTick': getattr(details, 'minTick', None),
                }
                contract = c
                self.logger.info(f"[ticker_details] conId={c.conId}")
            else:
                self.logger.warning(f"[ticker_details] No details for {symbol}; trying qualifyContracts")
                await self.ib.qualifyContractsAsync(contract)
                result['contract'] = {
                    'conId': contract.conId,
                    'symbol': contract.symbol,
                    'localSymbol': contract.localSymbol or '',
                    'description': contract.description or symbol,
                    'exchange': contract.exchange,
                    'currency': contract.currency,
                    'secType': contract.secType,
                }
        except Exception as e:
            self.logger.warning(f"[ticker_details] Contract details failed: {e}")

        # 2. Market snapshot — empty genericTickList prevents Error 321
        contract_data = result.get('contract', {})
        if contract_data.get('conId'):
            try:
                # Set market data type to include delayed data if live is not available
                # Type 3: Delayed, Type 4: Frozen
                self.ib.reqMarketDataType(3)
                
                ticker = self.ib.reqMktData(contract, genericTickList='', snapshot=True,
                                             regulatorySnapshot=False)
                
                # Wait for ticker to fill (bid/ask/close usually arrive for snapshot)
                # We wait up to 5 seconds, checking every 500ms
                for _ in range(10):
                    if ticker.bid is not None and ticker.bid == ticker.bid: # NaN check
                        break
                    await asyncio.sleep(0.5)
                
                self.ib.cancelMktData(contract)

                def _safe(v):
                    try:
                        f = float(v)
                        return None if (f != f or abs(f) > 1e15) else round(f, 4)
                    except (TypeError, ValueError):
                        return None

                result['market_data'] = {
                    'last': _safe(ticker.last), 'bid': _safe(ticker.bid),
                    'ask': _safe(ticker.ask), 'open': _safe(ticker.open),
                    'high': _safe(ticker.high), 'low': _safe(ticker.low),
                    'close': _safe(ticker.close), 'volume': _safe(ticker.volume),
                    'bidSize': _safe(ticker.bidSize), 'askSize': _safe(ticker.askSize),
                    'lastSize': _safe(ticker.lastSize), 'halted': ticker.halted,
                    'week52High': _safe(getattr(ticker, 'week52High', None)),
                    'week52Low': _safe(getattr(ticker, 'week52Low', None)),
                    'markPrice': _safe(getattr(ticker, 'markPrice', None)),
                }
                self.logger.info(f"[ticker_details] Market data: close={result['market_data'].get('close')} bid={result['market_data'].get('bid')}")
            except Exception as e:
                self.logger.warning(f"[ticker_details] Market data failed: {e}")

        # 3. News (Error 300 is harmless — no news subscription)
        con_id = result['contract'].get('conId')
        if con_id:
            # 3.1 Historical News
            try:
                headlines = await self.ib.reqHistoricalNewsAsync(
                    con_id, 'BRFG+DJNL', '', '', 8
                )
                news_items = []
                for h in (headlines or []):
                    pub = h.time.strftime('%Y-%m-%d %H:%M') if getattr(h, 'time', None) else 'Recent'
                    title = getattr(h, 'headline', '')
                    if title.startswith('{') and '}' in title:
                        title = title.split('}', 1)[1].strip()
                    news_items.append({
                        'title': title, 'published': pub,
                        'source': f"IBKR ({getattr(h, 'providerCode', '')})",
                        'articleId': getattr(h, 'articleId', ''),
                    })
                result['news'] = news_items
                self.logger.info(f"[ticker_details] {len(news_items)} news items")
            except Exception as e:
                self.logger.warning(f"[ticker_details] News failed (harmless): {e}")

            # 3.2 Fundamentals (ReportSnapshot)
            try:
                self.logger.info(f"[ticker_details] Fetching Fundamentals for {symbol}")
                xml_data = await self.ib.reqFundamentalDataAsync(contract, 'ReportSnapshot')
                if xml_data:
                    root = ET.fromstring(xml_data)
                    # Use relative path searching for BusinessSummary -> Text
                    summary_node = root.find(".//BusinessSummary/Text")
                    if summary_node is not None and summary_node.text:
                        result['fundamentals']['summary'] = summary_node.text.strip()
                        self.logger.info(f"[ticker_details] Found fundamentals summary")
                    else:
                        # Fallback for some XML structures
                        summary_node = root.find(".//CompanyProfile/BusinessSummary/Text")
                        if summary_node is not None and summary_node.text:
                            result['fundamentals']['summary'] = summary_node.text.strip()
                            self.logger.info(f"[ticker_details] Found fundamentals summary (alternate path)")
            except Exception as e:
                self.logger.warning(f"[ticker_details] Fundamentals failed (likely no subscription): {e}")

        self.logger.info(f"[ticker_details] COMPLETE for {symbol}")

    # ── Executions / trade fills ──────────────────────────────────────────

    def get_executions(self) -> List[Dict[str, Any]]:
        """Fetch recent trade executions from IBKR."""
        if not self.connected:
            return []
        if self._is_simulation_mode():
            today = datetime.now().strftime('%Y-%m-%d')
            return [
                {
                    'exec_id': 'SIM-EXEC-001',
                    'date': today,
                    'time': '10:15:00',
                    'symbol': 'CHSPI',
                    'side': 'BUY',
                    'quantity': 2.0,
                    'price': 151.31,
                    'currency': 'CHF',
                    'commission': 5.0,
                    'exchange': 'EBS',
                    'account': 'DU12345 (SIM)',
                    'source': 'ibkr_live',
                },
                {
                    'exec_id': 'SIM-EXEC-002',
                    'date': today,
                    'time': '11:42:00',
                    'symbol': 'NESN',
                    'side': 'BUY',
                    'quantity': 1.0,
                    'price': 76.37,
                    'currency': 'CHF',
                    'commission': 5.0,
                    'exchange': 'EBS',
                    'account': 'DU12345 (SIM)',
                    'source': 'ibkr_live',
                },
            ]
        try:
            return self._run_on_ib_loop(self._async_get_executions(), timeout=15.0)
        except Exception as e:
            self.logger.error(f"Error fetching executions: {e}")
            return []

    async def _async_get_executions(self) -> List[Dict[str, Any]]:
        fills = await self.ib.reqExecutionsAsync()
        results: List[Dict[str, Any]] = []
        for fill in fills or []:
            ex = getattr(fill, 'execution', None)
            contract = getattr(fill, 'contract', None)
            comm_report = getattr(fill, 'commissionReport', None)
            if ex is None or contract is None:
                continue
            exec_time = getattr(ex, 'time', None)
            if hasattr(exec_time, 'strftime'):
                date_str = exec_time.strftime('%Y-%m-%d')
                time_str = exec_time.strftime('%H:%M:%S')
            else:
                date_str = datetime.now().strftime('%Y-%m-%d')
                time_str = str(exec_time or '')
            raw_side = str(getattr(ex, 'side', '') or '').upper()
            side = 'BUY' if raw_side in ('BOT', 'BUY') else ('SELL' if raw_side in ('SLD', 'SELL') else raw_side)
            comm_val = getattr(comm_report, 'commission', 0.0) if comm_report is not None else 0.0
            try:
                comm_float = abs(float(comm_val)) if comm_val is not None and math.isfinite(float(comm_val)) and abs(float(comm_val)) < 1e12 else 0.0
            except (TypeError, ValueError):
                comm_float = 0.0
            results.append({
                'exec_id': str(getattr(ex, 'execId', '') or ''),
                'date': date_str,
                'time': time_str,
                'symbol': str(getattr(contract, 'symbol', '') or '').upper(),
                'side': side,
                'quantity': float(getattr(ex, 'shares', 0.0) or 0.0),
                'price': float(getattr(ex, 'price', 0.0) or 0.0),
                'currency': str(getattr(contract, 'currency', 'CHF') or 'CHF').upper(),
                'commission': round(comm_float, 2),
                'exchange': str(getattr(ex, 'exchange', '') or getattr(contract, 'exchange', '') or ''),
                'account': str(getattr(ex, 'acctNumber', '') or ''),
                'source': 'ibkr_live',
            })
        return results

    # ── Market news ───────────────────────────────────────────────────────

    def get_market_news(self, limit: int = 5) -> List[Dict[str, Any]]:
        if not self.connected:
            return []
        try:
            return self._run_on_ib_loop(self._async_get_market_news(limit), timeout=15.0)
        except Exception as e:
            self.logger.error(f"Error fetching market news: {e}")
            return []

    async def _async_get_market_news(self, limit: int) -> List[Dict[str, Any]]:
        contract = Stock('UBSG', 'EBS', 'CHF')
        await self.ib.qualifyContractsAsync(contract)
        if not contract.conId:
            contract = Stock('AAPL', 'SMART', 'USD')
            await self.ib.qualifyContractsAsync(contract)
        if not contract.conId:
            return []

        headlines = await self.ib.reqHistoricalNewsAsync(
            contract.conId, 'BRFG+DJNL', '', '', limit
        )
        news_items = []
        for h in (headlines or []):
            pub = h.time.strftime('%Y-%m-%d %H:%M') if getattr(h, 'time', None) else 'Recent'
            title = getattr(h, 'headline', '')
            if title.startswith('{') and '}' in title:
                title = title.split('}', 1)[1].strip()
            news_items.append({
                'title': title, 'summary': title, 'published': pub,
                'link': '#', 'source': f"IBKR ({getattr(h, 'providerCode', '')})",
            })
        return news_items


# ── Global singleton ──────────────────────────────────────────────────────────

_ibkr_connector: Optional[IBKRConnector] = None
_ibkr_connector_lock = threading.Lock()


def get_ibkr_connector() -> IBKRConnector:
    global _ibkr_connector
    if _ibkr_connector is None:
        with _ibkr_connector_lock:
            if _ibkr_connector is None:
                _ibkr_connector = IBKRConnector()
    return _ibkr_connector


def test_connection():
    connector = IBKRConnector()
    print(f"Testing connection to {connector.host}:{connector.port}")
    if connector.connect():
        print("✅ Connected!")
        print("Account:", connector.get_account_summary())
        print("Positions:", len(connector.get_positions()))
        connector.disconnect()
        return True
    print("❌ Connection failed")
    return False


if __name__ == "__main__":
    test_connection()