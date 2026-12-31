"""Offline unit & endpoint tests for newly implemented portfolio manager features."""

from __future__ import annotations

import io
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from dashboard_app import app
from dashboard_app import routes as app_routes
from dashboard_app.services import fx_rates as fx_mod
from dashboard_app.services.export_manager import PortfolioExportManager
from dashboard_app.services.history_manager import HistoryManager
from dashboard_app.services.remittance import RemittanceManager
from dashboard_app.services.transactions import TransactionLedgerManager
from ibkr_connector import IBKRConnector


# ── FX Rate Service ───────────────────────────────────────────────────────────

def test_fx_service_live_inversion_and_fallback(monkeypatch):
    # Mock primary Frankfurter endpoint
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        "base": "CHF",
        "rates": {"USD": 1.25, "EUR": 1.05, "INR": 100.0},
    }
    monkeypatch.setattr(fx_mod.requests, "get", lambda *a, **kw: mock_resp)

    svc = fx_mod.FXRateService(ttl_seconds=60)
    res = svc.get_rates(force_refresh=True)
    assert res["is_live"] is True
    assert res["source"] == "frankfurter"
    assert res["rates"]["CHF"] == 1.0
    assert res["rates"]["USD"] == pytest.approx(0.8)
    assert res["rates"]["INR"] == pytest.approx(0.01)

    # Mock total failure -> static fallback
    def _boom(*a, **kw):
        raise RuntimeError("offline")

    monkeypatch.setattr(fx_mod.requests, "get", _boom)
    fb = svc.get_rates(force_refresh=True)
    assert fb["is_live"] is False
    assert fb["source"] == "static_fallback"
    assert fb["rates"]["USD"] == pytest.approx(0.88)


def test_fx_endpoint(monkeypatch):
    fake_svc = fx_mod.FXRateService()
    monkeypatch.setattr(
        fake_svc,
        "get_rates",
        lambda force_refresh=False: {
            "rates": {"CHF": 1.0, "USD": 0.85},
            "source": "frankfurter",
            "is_live": True,
            "updated_at": "2026-12-31T14:00:00",
        },
    )
    monkeypatch.setattr(app_routes, "get_fx_service", lambda: fake_svc)
    client = app.test_client()
    r = client.get("/api/fx-rates?refresh=1")
    assert r.status_code == 200
    body = r.get_json()
    assert body["success"] is True
    assert body["is_live"] is True
    assert body["rates"]["USD"] == pytest.approx(0.85)


# ── Transaction Ledger ────────────────────────────────────────────────────────

def test_transaction_ledger_crud_flex_import_sync_and_summary(tmp_path):
    ledger = TransactionLedgerManager(data_dir=tmp_path)

    tx = ledger.add_transaction(
        {
            "date": "2026-06-15",
            "symbol": "NESN.SW",
            "type": "BUY",
            "quantity": 2,
            "price": 80.0,
            "commission": 5.0,
            "currency": "CHF",
            "notes": "Manual buy",
        }
    )
    assert tx["symbol"] == "NESN"
    assert tx["amount_chf"] == pytest.approx(160.0)

    flex_xml = """<FlexQueryResponse>
        <FlexStatements>
            <FlexStatement>
                <Trades>
                    <Trade tradeID="T-100" symbol="CHSPI" buySell="BUY" quantity="5" tradePrice="150" proceeds="-750" ibCommission="-5" currency="CHF" tradeDate="20260701" />
                </Trades>
                <CashTransactions>
                    <CashTransaction transactionID="C-200" type="Dividends" symbol="CHSPI" currency="CHF" amount="40" dateTime="20260715" />
                    <CashTransaction transactionID="C-201" type="Withholding Tax" symbol="CHSPI" currency="CHF" amount="-14" dateTime="20260715" />
                </CashTransactions>
            </FlexStatement>
        </FlexStatements>
    </FlexQueryResponse>"""

    imp1 = ledger.import_flex_xml(flex_xml)
    assert imp1["imported"] == 3
    assert imp1["skipped_duplicates"] == 0

    # Re-importing same XML skips all duplicates
    imp2 = ledger.import_flex_xml(flex_xml)
    assert imp2["imported"] == 0
    assert imp2["skipped_duplicates"] == 3

    sync1 = ledger.sync_ibkr_executions(
        [
            {
                "exec_id": "EX-1",
                "date": "2026-08-01",
                "symbol": "ROP",
                "side": "SELL",
                "quantity": 1,
                "price": 300.0,
                "commission": 5.0,
                "currency": "CHF",
                "exchange": "EBS",
            }
        ]
    )
    assert sync1["imported"] == 1
    sync2 = ledger.sync_ibkr_executions(
        [
            {
                "exec_id": "EX-1",
                "date": "2026-08-01",
                "symbol": "ROP",
                "side": "SELL",
                "quantity": 1,
                "price": 300.0,
                "commission": 5.0,
                "currency": "CHF",
            }
        ]
    )
    assert sync2["skipped_duplicates"] == 1

    all_txs = ledger.get_transactions()
    assert len(all_txs) == 5
    summary = ledger.get_summary(all_txs)
    assert summary["total_buys_chf"] == pytest.approx(910.0)
    assert summary["total_sells_chf"] == pytest.approx(300.0)
    assert summary["total_dividends_chf"] == pytest.approx(40.0)
    assert summary["total_withholding_tax_chf"] == pytest.approx(14.0)
    assert summary["total_commissions_chf"] == pytest.approx(15.0)

    assert ledger.delete_transaction(tx["id"]) is True
    assert len(ledger.get_transactions()) == 4


def test_transactions_and_export_endpoints(tmp_path, monkeypatch):
    tmp_ledger = TransactionLedgerManager(data_dir=tmp_path)
    monkeypatch.setattr(app_routes, "get_transaction_ledger", lambda: tmp_ledger)
    client = app.test_client()

    add = client.post(
        "/api/transactions",
        json={"date": "2026-09-01", "symbol": "ABBN", "type": "BUY", "quantity": 3, "price": 60, "commission": 5, "currency": "CHF"},
    )
    assert add.status_code == 200
    assert add.get_json()["success"] is True

    listing = client.get("/api/transactions?year=2026&type=BUY")
    assert listing.status_code == 200
    assert listing.get_json()["summary"]["count"] == 1

    xml_bytes = b'<FlexQueryResponse><Trades><Trade tradeID="X1" symbol="CHSPI" buySell="BUY" quantity="1" tradePrice="150" proceeds="-150" ibCommission="-5" currency="CHF" tradeDate="20260910"/></Trades></FlexQueryResponse>'
    up = client.post(
        "/api/transactions/import-flex",
        data={"file": (io.BytesIO(xml_bytes), "trades.xml")},
        content_type="multipart/form-data",
    )
    assert up.status_code == 200
    assert up.get_json()["imported"] == 1

    exp_json = client.get("/api/export/transactions?format=json")
    assert exp_json.status_code == 200
    assert len(exp_json.get_json()["transactions"]) == 2

    exp_csv = client.get("/api/export/transactions?format=csv")
    assert exp_csv.status_code == 200
    assert "text/csv" in exp_csv.content_type
    assert "CHSPI" in exp_csv.get_data(as_text=True)

    exp_txt = client.get("/api/export/transactions?format=txt")
    assert exp_txt.status_code == 200
    assert "TRANSACTION & DIVIDEND LEDGER REPORT" in exp_txt.get_data(as_text=True)


# ── Remittance Edit & Year Filter ─────────────────────────────────────────────

def test_remittance_update_and_year_filter(tmp_path, monkeypatch):
    tmp_rem = RemittanceManager(data_dir=tmp_path)
    monkeypatch.setattr(app_routes, "remittance_manager", tmp_rem)
    client = app.test_client()

    tx_2025 = client.post(
        "/api/remittance",
        json={"date": "2025-04-10", "amount_chf": 1000, "rate": 90, "category": "invest_house"},
    ).get_json()["transaction"]
    client.post(
        "/api/remittance",
        json={"date": "2026-04-10", "amount_chf": 500, "rate": 92, "category": "family_support"},
    )

    upd = client.put(
        f"/api/remittance/{tx_2025['id']}",
        json={"amount_chf": 1200, "rate": 95, "notes": "Updated transfer"},
    )
    assert upd.status_code == 200
    u_tx = upd.get_json()["transaction"]
    assert u_tx["amount_chf"] == pytest.approx(1200.0)
    assert u_tx["amount_inr"] == pytest.approx(114000.0)
    assert u_tx["notes"] == "Updated transfer"

    assert client.put("/api/remittance/missing-id", json={"amount_chf": 100}).status_code == 404

    r_2025 = client.get("/api/remittance?year=2025").get_json()
    assert len(r_2025["transactions"]) == 1
    assert r_2025["summary"]["total_sent_chf"] == pytest.approx(1200.0)
    assert 2025 in r_2025["available_years"] and 2026 in r_2025["available_years"]

    r_all = client.get("/api/remittance?year=all").get_json()
    assert len(r_all["transactions"]) == 2
    assert r_all["summary"]["total_sent_chf"] == pytest.approx(1700.0)


# ── History Import Endpoint ───────────────────────────────────────────────────

def test_history_import_endpoint_xml_and_csv(tmp_path, monkeypatch):
    tmp_hist = HistoryManager(data_dir=tmp_path)
    monkeypatch.setattr(app_routes, "get_history_manager", lambda: tmp_hist)
    client = app.test_client()

    xml = b'<FlexQueryResponse><FlexStatements><FlexStatement><EquitySummaryInBase><EquitySummaryByReportDateInBase reportDate="20261101" total="5000.50"/></EquitySummaryInBase></FlexStatement></FlexStatements></FlexQueryResponse>'
    r_xml = client.post(
        "/api/history/import",
        data={"file": (io.BytesIO(xml), "nav.xml")},
        content_type="multipart/form-data",
    )
    assert r_xml.status_code == 200
    assert r_xml.get_json()["latest_date"] == "2026-11-01"

    csv_bytes = b"Net Liquidation Value,Total,2026-11-02,5125.75\n"
    r_csv = client.post(
        "/api/history/import",
        data={"file": (io.BytesIO(csv_bytes), "nav.csv")},
        content_type="multipart/form-data",
    )
    assert r_csv.status_code == 200
    assert r_csv.get_json()["count"] == 2
    assert r_csv.get_json()["latest_date"] == "2026-11-02"


# ── Diagnostics Endpoint (no secret leak) ─────────────────────────────────────

def test_diagnostics_does_not_leak_secrets(tmp_path, monkeypatch):
    secret = "SUPER_SECRET_KEY_VALUE_12345"
    monkeypatch.setenv("GOOGLE_API_KEY", secret)
    monkeypatch.delenv("NEWS_API_KEY", raising=False)
    monkeypatch.setattr(app_routes, "get_transaction_ledger", lambda: TransactionLedgerManager(data_dir=tmp_path))
    monkeypatch.setattr(app_routes, "remittance_manager", RemittanceManager(data_dir=tmp_path))
    monkeypatch.setattr(app_routes, "get_history_manager", lambda: HistoryManager(data_dir=tmp_path))

    client = app.test_client()
    r = client.get("/api/diagnostics")
    assert r.status_code == 200
    raw_text = r.get_data(as_text=True)
    assert secret not in raw_text
    data = r.get_json()
    assert data["api_keys"]["google_gemini"] is True
    assert data["api_keys"]["newsapi"] is False
    assert "ibkr" in data and "storage_counts" in data


# ── Export Manager Company Name Fix ───────────────────────────────────────────

def test_export_manager_uses_security_master_company_name(tmp_path):
    mgr = PortfolioExportManager({"export_directory": str(tmp_path), "include_historical_data": False})
    enriched = mgr._enrich_with_swiss_data(
        {
            "account": {"total_value": 1000.0},
            "positions": [{"Symbol": "NESN", "Currency": "CHF", "Market Value": 1000.0, "Average Cost": 90.0, "Unrealized PnL": 10.0}],
        }
    )
    assert enriched["positions"][0]["swiss_company_name"] == "Nestlé S.A."


# ── IBKR Connector Simulation Daily PnL & Executions ──────────────────────────

def test_connector_simulation_daily_pnl_and_executions():
    conn = object.__new__(IBKRConnector)
    conn.connected = True
    conn.simulation_mode = True
    conn._lock = __import__("threading").Lock()
    conn._account_summary = {}
    conn._positions = []
    conn._last_update = None

    conn._simulate_mock_data()
    summary = conn.get_account_summary()
    assert summary["daily_pnl"] == pytest.approx(18.45)

    execs = conn.get_executions()
    assert len(execs) == 2
    assert execs[0]["symbol"] == "CHSPI"
    assert execs[0]["source"] == "ibkr_live"


def test_goals_include_manual_assets_when_disconnected_and_custom_fx(tmp_path, monkeypatch):
    from dashboard_app.services.manual_assets import ManualAssetManager
    from dashboard_app.services.whole_wallet import get_whole_wallet_snapshot

    tmp_assets = ManualAssetManager(data_dir=tmp_path)
    tmp_assets.add_asset({
        "name": "Emergency Savings",
        "institution": "UBS",
        "category": "cash",
        "purpose": "emergency_fund",
        "currency": "CHF",
        "balance": 30000.0,
    })
    tmp_assets.add_asset({
        "name": "VIAC 3a",
        "institution": "VIAC",
        "category": "pension_pillar_3a",
        "purpose": "pillar_3a",
        "currency": "CHF",
        "balance": 5000.0,
    })
    tmp_assets.add_asset({
        "name": "NRE",
        "institution": "Kotak",
        "category": "cash",
        "purpose": "india_earmarked",
        "currency": "INR",
        "balance": 1000000.0,
    })

    monkeypatch.setattr(app_routes, "manual_asset_manager", tmp_assets)
    monkeypatch.setattr(app_routes, "get_current_portfolio_data", lambda include_manual=True: None)

    client = app.test_client()
    r = client.get("/api/goals")
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["pillar_system"]["pillar_3a"]["current_balance_chf"] == pytest.approx(5000.0)
    assert data["goals"]["emergency_fund"]["current"] == pytest.approx(30000.0)

    # Custom FX rate applies cleanly in whole_wallet snapshot
    custom_wallet = get_whole_wallet_snapshot(None, manual_assets=tmp_assets.get_all_assets(), fx_rates={"CHF": 1.0, "INR": 0.009})
    assert custom_wallet["totals"]["india_earmarked_chf"] == pytest.approx(9000.0)

