"""Comprehensive offline regression test suite for all implemented fixes."""

from __future__ import annotations

import json
import math
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from dashboard_app import app
from dashboard_app import routes as app_routes
from dashboard_app.services import ai_advisor, news as news_service
from dashboard_app.services.action_items import ActionItemsManager
from dashboard_app.services.alerts import get_portfolio_alerts
from dashboard_app.services.analytics import (
    get_performance_attribution,
    get_portfolio_sector_analysis,
    get_swiss_tax_optimization,
)
from dashboard_app.services.evaluation_pdf_export import EvaluationPDFExporter
from dashboard_app.services.export_manager import PortfolioExportManager
from dashboard_app.services.goals import get_goal_progress_data
from dashboard_app.services.llm_service import (
    CLAUDE_DEFAULT_MODEL,
    CLAUDE_HAIKU_MODEL,
    GEMINI_MODEL,
    AnthropicProvider,
    GeminiProvider,
    MultiLLMService,
    _anthropic_supports_temperature,
    _extract_json,
    _normalize_anthropic_messages,
)
from dashboard_app.services.manual_assets import ManualAssetManager
from dashboard_app.services.portfolio_schema import (
    convert_to_chf,
    get_pillar_3a_limit,
    get_security_info,
    normalize_portfolio_data,
)
from dashboard_app.services.remittance import RemittanceManager
from dashboard_app.services.scenarios import (
    calculate_scenario_impact,
    simulate_rebalancing,
    stress_test_portfolio,
)
from dashboard_app.services.storage import load_json, save_json_atomic
from dashboard_app.services.swiss_tax_export import SwissTaxExporter


def _sample_ibkr_portfolio(include_foreign: bool = False):
    positions = [
        {
            "Symbol": "CHSPI",
            "Description": "iShares Core SPI",
            "CorporateName": "iShares Core SPI ETF",
            "Position": 10,
            "Market Price": 150.0,
            "Market Value": 1500.0,
            "Unrealized PnL": 100.0,
            "Average Cost": 140.0,
            "Currency": "CHF",
        },
        {
            "Symbol": "ROP",
            "Description": "Roche Holding AG",
            "CorporateName": "Roche Holding AG",
            "Position": 2,
            "Market Price": 300.0,
            "Market Value": 600.0,
            "Unrealized PnL": 40.0,
            "Average Cost": 280.0,
            "Currency": "CHF",
        },
        {
            "Symbol": "NESN",
            "Description": "Nestlé S.A.",
            "CorporateName": "Nestlé S.A.",
            "Position": 5,
            "Market Price": 80.0,
            "Market Value": 400.0,
            "Unrealized PnL": -50.0,
            "Average Cost": 90.0,
            "Currency": "CHF",
        },
    ]
    if include_foreign:
        positions.append(
            {
                "Symbol": "AAPL",
                "Description": "Apple Inc.",
                "CorporateName": "Apple Inc.",
                "Position": 5,
                "Market Price": 200.0,
                "Market Value": 1000.0,
                "Unrealized PnL": 100.0,
                "Average Cost": 180.0,
                "Currency": "USD",
            }
        )
    return {
        "account": {
            "account_id": "DU99999",
            "total_value": sum(
                p["Market Value"] * (0.88 if p["Currency"] == "USD" else 1.0)
                for p in positions
            ),
            "total_cash": 1000.0,
            "unrealized_pnl": 90.0,
            "positions_count": len(positions),
            "currency": "CHF",
        },
        "positions": positions,
    }


# ── storage.py ────────────────────────────────────────────────────────────────

def test_storage_atomic_utf8_and_corrupt_backup(tmp_path):
    target = tmp_path / "sample.json"
    payload = {"note": "Remittance ₹ 50,000 für Zürich"}
    assert save_json_atomic(target, payload) is True
    assert load_json(target, dict) == payload

    target.write_text("{broken json", encoding="utf-8")
    loaded = load_json(target, lambda: {"recovered": True})
    assert loaded == {"recovered": True}
    backups = list(tmp_path.glob("sample.corrupt.*.json"))
    assert len(backups) == 1


# ── portfolio_schema.py ───────────────────────────────────────────────────────

def test_schema_fx_security_master_and_pillar_3a():
    chf_val, known = convert_to_chf(100.0, "USD")
    assert known is True
    assert chf_val == pytest.approx(88.0)

    raw_val, unknown_ok = convert_to_chf(100.0, "XYZ")
    assert unknown_ok is False
    assert raw_val == pytest.approx(100.0)

    assert get_security_info("ROP")["name"] == "Roche Holding AG"
    assert get_security_info("UBSG")["is_swiss"] is True
    assert get_security_info("ABBN")["is_swiss"] is True
    assert get_security_info("GIVN")["sector"] == "Materials"
    assert get_pillar_3a_limit(2025) == 7258
    assert get_pillar_3a_limit(2026) == 7258


def test_normalize_portfolio_data_supports_all_shapes():
    assert normalize_portfolio_data(None)["connected"] is False

    ibkr = _sample_ibkr_portfolio()
    norm_ibkr = normalize_portfolio_data(ibkr)
    assert norm_ibkr["connected"] is True
    assert norm_ibkr["total_value_chf"] == pytest.approx(2500.0)
    assert norm_ibkr["total_cash_chf"] == pytest.approx(1000.0)

    wrapped = {
        "portfolio": {
            "total_value": 1500.0,
            "total_cash": 200.0,
            "positions": [{"symbol": "CHSPI", "value": 1500.0, "currency": "CHF"}],
        }
    }
    norm_wrapped = normalize_portfolio_data(wrapped)
    assert norm_wrapped["positions"][0]["symbol"] == "CHSPI"

    legacy = {
        "total_portfolio_chf": 1000.0,
        "holdings": [{"symbol": "NESN", "value_chf": 1000.0, "percentage": 100.0}],
    }
    norm_legacy = normalize_portfolio_data(legacy)
    assert norm_legacy["total_value_chf"] == pytest.approx(1000.0)


# ── analytics.py, alerts.py, scenarios.py, goals.py, action_items.py ─────────

def test_disconnected_state_never_fabricates_mock_data():
    sectors = get_portfolio_sector_analysis(None)
    assert sectors["connected"] is False
    assert sectors["total_value"] == 0.0
    assert sectors["sector_breakdown"] == {}

    perf = get_performance_attribution(None)
    assert perf["connected"] is False
    assert perf["total_portfolio_value"] == 0.0

    tax = get_swiss_tax_optimization(None)
    assert tax["connected"] is False
    assert tax["tax_loss_harvesting_opportunities"] == []

    alerts = get_portfolio_alerts(None)
    assert alerts["connected"] is False
    assert alerts["total_alert_count"] == 0


def test_zero_cost_basis_and_swiss_tax_rules():
    zero_cost = {
        "account": {"account_id": "DU1", "total_value": 1000.0, "total_cash": 0.0},
        "positions": [
            {
                "Symbol": "CHSPI",
                "Position": 10,
                "Market Price": 100.0,
                "Market Value": 1000.0,
                "Unrealized PnL": 1000.0,
                "Average Cost": 0.0,
                "Currency": "CHF",
            },
            {
                "Symbol": "AAPL",
                "Position": 5,
                "Market Price": 200.0,
                "Market Value": 1000.0,
                "Unrealized PnL": -100.0,
                "Average Cost": 220.0,
                "Currency": "USD",
            },
        ],
    }
    perf = get_performance_attribution(zero_cost)
    assert perf["connected"] is True

    tax = get_swiss_tax_optimization(zero_cost)
    assert tax["tax_loss_harvesting_opportunities"] == []
    assert tax["estimated_swiss_verrechnungssteuer_reclaimable"] > 0
    assert tax["estimated_foreign_da1_withholding"] > 0


def test_scenarios_ibkr_schema_and_chf_appreciation_sign():
    portfolio = _sample_ibkr_portfolio(include_foreign=True)

    stress = stress_test_portfolio(portfolio, ["chf_appreciation_10", "market_crash_20"])
    assert stress["connected"] is True
    chf_scen = stress["scenarios"]["chf_appreciation_10"]
    # AAPL is USD 1000 (CHF 880); +10% CHF appreciation reduces it by ~CHF 88
    assert chf_scen["drawdown_chf"] == pytest.approx(-88.0, abs=0.5)
    assert chf_scen["drawdown_chf"] < 0

    impact = calculate_scenario_impact(
        portfolio,
        [{"action": "buy", "symbol": "CHSPI", "amount_chf": 300.0}],
    )
    assert impact["connected"] is True
    assert impact["projected_portfolio"]["cash_chf"] < 700.0

    rebal = simulate_rebalancing(portfolio, {"CHSPI": 70, "ROP": 30})
    assert rebal["connected"] is True
    sells = {o["symbol"] for o in rebal["orders"] if o["action"] == "SELL"}
    assert "NESN" in sells and "AAPL" in sells


def test_goals_reads_ibkr_account_and_pillar_3a_manual_asset():
    portfolio = _sample_ibkr_portfolio()
    portfolio["manual_assets"] = {
        "total_value_chf": 5000.0,
        "assets": [{"name": "VIAC Pillar 3a", "category": "pillar_3a", "balance": 5000.0, "currency": "CHF"}],
    }
    goals = get_goal_progress_data(portfolio)
    assert goals["connected"] is True
    assert goals["pillar_system"]["pillar_3a"]["current_annual_limit"] == 7258
    assert goals["pillar_system"]["pillar_3a"]["current_balance_chf"] == pytest.approx(5000.0)
    # Emergency fund uses actual cash (1000), not cash * 3
    assert goals["goals"]["emergency_fund"]["current"] == pytest.approx(1000.0)


def test_action_items_rebalancing_exact_etf_and_transitions(tmp_path):
    mgr = ActionItemsManager(state_file=tmp_path / "action_items.json")
    portfolio = {
        "account": {"account_id": "DU1", "total_value": 1000.0, "total_cash": 100.0},
        "positions": [
            # NVTS contains 'VT' substring; must NOT be classified as ETF
            {"Symbol": "NVTS", "Market Value": 1000.0, "Currency": "CHF"},
        ],
    }
    result = mgr.get_action_items(portfolio)
    ids = {item["id"] for item in result["items"]}
    assert "rebalance_allocation_drift" in ids

    assert mgr.complete_item("rebalance_allocation_drift") is True
    assert mgr.start_item("rebalance_allocation_drift") is True
    st = mgr.get_action_items(portfolio)
    status_map = {i["id"]: i["status"] for i in st["items"]}
    assert status_map["rebalance_allocation_drift"] == "in_progress"

    assert mgr.dismiss_item("rebalance_allocation_drift") is True
    assert "rebalance_allocation_drift" not in {i["id"] for i in mgr.get_action_items(portfolio)["items"]}

    assert mgr.reset_item("rebalance_allocation_drift") is True
    status_map = {i["id"]: i["status"] for i in mgr.get_action_items(portfolio)["items"]}
    assert status_map["rebalance_allocation_drift"] == "pending"


# ── llm_service.py & ai_advisor.py ───────────────────────────────────────────

def test_llm_helpers_context_and_provider_guards():
    assert _extract_json('{"a": 1}') == {"a": 1}
    assert _extract_json('Here you go:\n```JSON\n{"b": 2}\n```') == {"b": 2}
    assert _extract_json('Intro text {"c": 3} trailing') == {"c": 3}

    msgs = _normalize_anthropic_messages(
        [
            {"role": "assistant", "content": "leading greeting"},
            {"role": "user", "content": "hello"},
            {"role": "user", "content": "follow-up"},
            {"role": "assistant", "content": ""},
        ],
        "final question",
    )
    assert msgs[0]["role"] == "user"
    assert len(msgs) == 1
    assert "hello" in msgs[0]["content"] and "final question" in msgs[0]["content"]

    portfolio = _sample_ibkr_portfolio()
    ctx = ai_advisor.build_llm_context(portfolio, include_news=False)
    gp = GeminiProvider()
    gp.client = None
    prompt_ctx = gp._calculate_prompt_context(ctx)
    # Must NOT double-subtract cash (invested=2500, cash=1000 -> total=3500)
    assert prompt_ctx["invested_value"] == pytest.approx(2500.0)
    assert prompt_ctx["actual_cash"] == pytest.approx(1000.0)
    assert prompt_ctx["total_value"] == pytest.approx(3500.0)

    assert "error" in gp.generate_insights(ctx)
    assert "error" in gp.generate_evaluation(ctx)
    assert "error" in gp.generate_evaluation_chat(ctx, "hi", [])
    assert "error" in gp.generate_position_chat(ctx, "ROP", portfolio["positions"][1], "hi", [])


def test_position_chat_prompt_receives_real_holdings_and_roche_name():
    portfolio = _sample_ibkr_portfolio()
    ctx = ai_advisor.build_llm_context(portfolio, include_news=False)
    gp = GeminiProvider()
    prompt = gp._build_position_chat_system_prompt(
        ctx,
        "ROP",
        portfolio["positions"][1],
        ticker_details={
            "contract": {"longName": "Roche Holding AG", "conId": 123},
            "fundamentals": {"summary": "Roche is a Swiss healthcare company."},
        },
    )
    assert "CHF 2,500.00" in prompt
    assert "24.0%" in prompt
    assert "Roche Holding AG" in prompt


def test_updated_llm_defaults_and_config_sync():
    from config import LLM_CONFIG, get_config

    assert LLM_CONFIG["gemini_model"] == "gemini-4-helium"
    assert LLM_CONFIG["claude_default_model"] == "claude-sonnet-5-6"
    assert LLM_CONFIG["claude_haiku_model"] == "claude-haiku-5-5"
    assert get_config("llm") == LLM_CONFIG
    assert GEMINI_MODEL == LLM_CONFIG["gemini_model"]
    assert CLAUDE_DEFAULT_MODEL == LLM_CONFIG["claude_default_model"]
    assert CLAUDE_HAIKU_MODEL == LLM_CONFIG["claude_haiku_model"]


def test_anthropic_temperature_guard_for_claude_5_and_legacy():
    for model in (
        "claude-sonnet-5-6",
        "claude-opus-5-6",
        "claude-haiku-5-5",
        "claude-fable-5-2",
        "claude-opus-4-7",
        "claude-opus-4-8",
    ):
        assert _anthropic_supports_temperature(model) is False
    assert _anthropic_supports_temperature("claude-sonnet-4-6") is True

    captured_calls = []

    def fake_create(**kwargs):
        captured_calls.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(text='{"summary": "ok"}')])

    ap = AnthropicProvider()
    ap.client = SimpleNamespace(messages=SimpleNamespace(create=fake_create))

    portfolio = _sample_ibkr_portfolio()
    ctx = ai_advisor.build_llm_context(portfolio, include_news=False)

    # New Claude 5.x models must NOT send temperature
    ap.generate_insights(ctx, model_name="claude-sonnet-5-6")
    ap.generate_evaluation(ctx, model_name="claude-opus-5-6")
    ap.generate_evaluation_chat(ctx, "hi", [], model_name="claude-sonnet-5-6")
    ap.generate_position_chat(ctx, "ROP", portfolio["positions"][1], "hi", [], model_name="claude-opus-5-6")
    for call in captured_calls:
        assert "temperature" not in call

    # Legacy Claude 4.6 should still pass temperature
    captured_calls.clear()
    ap.generate_insights(ctx, model_name="claude-sonnet-4-6")
    ap.generate_evaluation(ctx, model_name="claude-sonnet-4-6")
    ap.generate_evaluation_chat(ctx, "hi", [], model_name="claude-sonnet-4-6")
    ap.generate_position_chat(ctx, "ROP", portfolio["positions"][1], "hi", [], model_name="claude-sonnet-4-6")
    assert len(captured_calls) == 4
    for call in captured_calls:
        assert "temperature" in call


def test_evaluation_and_chat_prompts_include_wallet_and_roche():
    portfolio = _sample_ibkr_portfolio()
    ctx = ai_advisor.build_llm_context(portfolio, include_news=False)
    gp = GeminiProvider()
    gp.client = None

    eval_prompt = gp._build_evaluation_prompt(ctx, ctx["goals"])
    chat_prompt = gp._build_chat_system_prompt(ctx)

    for prompt in (eval_prompt, chat_prompt):
        assert "WHOLE-WALLET & EXECUTION CONSTRAINTS" in prompt
        assert "Roche Holding AG" in prompt


def test_multi_llm_service_routes_new_models():
    service = MultiLLMService()
    service.gemini = MagicMock()
    service.anthropic = MagicMock()
    service.gemini.generate_insights.return_value = {"summary": "gemini-ok"}
    service.anthropic.generate_insights.return_value = {"summary": "claude-ok"}

    ctx = {"portfolio": {}, "news": [], "goals": {}}

    gem_res = service.generate_portfolio_insights(ctx, claude_model="gemini-4-neon")
    service.gemini.generate_insights.assert_called_once_with(ctx, model_name="gemini-4-neon")
    assert gem_res["gemini"]["summary"] == "gemini-ok"
    assert gem_res["claude"]["is_fallback"] is True

    cla_res = service.generate_portfolio_insights(ctx, claude_model="claude-sonnet-5-6")
    service.anthropic.generate_insights.assert_called_once_with(ctx, model_name="claude-sonnet-5-6")
    assert cla_res["claude"]["summary"] == "claude-ok"
    assert cla_res["gemini"]["is_fallback"] is True


# ── swiss_tax_export.py, export_manager.py, evaluation_pdf_export.py ──────────

def test_swiss_tax_wealth_statement_and_da1():
    exporter = SwissTaxExporter()
    portfolio = _sample_ibkr_portfolio(include_foreign=True)

    wealth = exporter.generate_wealth_statement(portfolio["positions"], [], portfolio["account"], 2026)
    # IBKR cash is already CHF 1000 (NOT multiplied by 0.88 -> 880!)
    assert wealth["summary"]["total_bank_chf"] == pytest.approx(1000.0)

    da1 = exporter.generate_da1_report(portfolio["positions"], portfolio["account"], 2026)
    da1_syms = {p["symbol"] for p in da1["positions"]}
    excluded_syms = {p["symbol"] for p in da1["domestic_positions_excluded"]}
    assert da1_syms == {"AAPL"}
    assert excluded_syms == {"CHSPI", "ROP", "NESN"}
    for p in da1["positions"] + da1["domestic_positions_excluded"]:
        assert not p["isin"].startswith("USCHSPI")
        assert not p["isin"].startswith("USNESN")


def test_export_manager_enrichment_no_runtime_error_and_safe_filename(tmp_path):
    mgr = PortfolioExportManager(
        export_config={
            "export_directory": str(tmp_path),
            "compress_exports": False,
            "retention_days": 0,
        }
    )
    portfolio = _sample_ibkr_portfolio()
    res = mgr.export_portfolio_data(portfolio, export_format="json", custom_filename="../../escape_test", compress=False)
    assert res["success"] is True
    assert "escape_test" in res["filename"]
    assert str(tmp_path) in res["filepath"]


def test_evaluation_pdf_handles_xml_special_chars_and_string_score():
    pdf_exp = EvaluationPDFExporter()
    eval_data = {
        "ai_model_used": "Gemini & Claude <test>",
        "evaluation": {
            "evaluation_date": "2026-12-27 & live",
            "overall_health_score": "84",
            "risk_profile": "Balanced <CHF>",
            "executive_summary": "Strong **Swiss** core & snake_case_token.",
            "detailed_analysis": "### Section 1\n- Item with **bold** & <tag>\n\nParagraph with *italic*.",
            "strengths": ["Diversified & low-cost"],
            "areas_for_improvement": ["Check A < B allocation"],
            "strategic_outlook": "Steady outlook.",
        },
    }
    buf = pdf_exp.generate_pdf(eval_data, _sample_ibkr_portfolio(include_foreign=True))
    data = buf.read()
    assert data.startswith(b"%PDF")
    assert len(data) > 1000


# ── remittance.py & news.py ───────────────────────────────────────────────────

def test_remittance_utf8_and_validation(tmp_path):
    rm = RemittanceManager(data_dir=tmp_path)
    tx = rm.add_transaction({
        "date": "2026-12-27",
        "amount_chf": 1000.0,
        "rate": 92.5,
        "category": "family_support",
        "notes": "Sent ₹ for parents in Zürich",
    })
    assert tx is not None
    assert tx["amount_inr"] == pytest.approx(92500.0)
    assert rm.get_all_transactions()[0]["notes"] == "Sent ₹ for parents in Zürich"

    with pytest.raises(ValueError):
        rm.add_transaction({"date": "2026-12-27", "amount_chf": -10, "rate": 92.5})
    with pytest.raises(ValueError):
        rm.add_transaction({"date": "2026-12-27", "amount_chf": math.nan, "rate": 92.5})

    assert rm.delete_transaction(tx["id"]) is True
    assert rm.get_all_transactions() == []


def test_news_html_strip_atom_and_limit_cap():
    rss_xml = b"""<rss><channel>
        <item><title>One</title><link>https://example.com/1</link><description><![CDATA[<p>Hello &amp; <b>world</b></p>]]></description></item>
        <item><title>Two</title><link>https://example.com/2</link><description>Second</description></item>
    </channel></rss>"""
    parsed = news_service._parse_feed(rss_xml, "TestRSS", limit=1)
    assert len(parsed) == 1
    assert parsed[0]["summary"] == "Hello & world"

    atom_xml = b"""<feed xmlns="http://www.w3.org/2005/Atom">
        <entry><title>Atom Item</title><link href="https://example.com/a"/><summary>Atom summary</summary></entry>
    </feed>"""
    parsed_atom = news_service._parse_feed(atom_xml, "TestAtom", limit=3)
    assert len(parsed_atom) == 1
    assert parsed_atom[0]["link"] == "https://example.com/a"


# ── Flask routes via test_client() ────────────────────────────────────────────

def test_flask_routes_smoke_and_security(tmp_path, monkeypatch):
    tmp_assets = ManualAssetManager(data_dir=tmp_path)
    tmp_remit = RemittanceManager(data_dir=tmp_path)
    monkeypatch.setattr(app_routes, "manual_asset_manager", tmp_assets)
    monkeypatch.setattr(app_routes, "remittance_manager", tmp_remit)
    monkeypatch.setattr(app_routes, "get_current_portfolio_data", lambda include_manual=True: None)

    client = app.test_client()

    # Main page serves the React SPA (or fallback) without debug_analytics.js
    home = client.get("/")
    assert home.status_code == 200
    home_text = home.get_data(as_text=True)
    assert 'id="root"' in home_text
    assert "debug_analytics.js" not in home_text

    # Legacy page loads with DOMPurify, help modal, and without debug_analytics.js
    legacy = client.get("/legacy")
    assert legacy.status_code == 200
    html_text = legacy.get_data(as_text=True)
    assert "dompurify" in html_text.lower()
    assert "evaluation-help-modal" in html_text
    assert "debug_analytics.js" not in html_text

    assert client.get("/api/status").status_code == 200

    # Disconnected export returns 503 instead of crashing with TypeError
    exp = client.post("/api/export", json={"format": "json"})
    assert exp.status_code == 503

    # Path traversal blocked
    trav = client.get("/api/export/download/..%2Fconfig.py")
    assert trav.status_code in (400, 404)

    # CRUD manual assets in isolated tmp_path
    add_res = client.post("/api/assets/manual", json={"name": "VIAC", "balance": 1000, "currency": "CHF"})
    assert add_res.status_code == 200
    asset_id = add_res.get_json()["asset"]["id"]
    assert len(client.get("/api/assets/manual").get_json()["assets"]) == 1
    assert client.delete(f"/api/assets/manual/{asset_id}").get_json()["success"] is True

    # CRUD remittance in isolated tmp_path
    rem_res = client.post("/api/remittance", json={"date": "2026-12-27", "amount_chf": 500, "rate": 92.0})
    assert rem_res.status_code == 200
    tx_id = rem_res.get_json()["transaction"]["id"]
    assert len(client.get("/api/remittance").get_json()["transactions"]) == 1
    assert client.delete(f"/api/remittance/{tx_id}").get_json()["success"] is True

    # Analytics / goals / exports work cleanly when disconnected
    assert client.get("/api/action-items").status_code == 200
    assert client.get("/api/goals").status_code == 200
    assert client.get("/api/analytics/sectors").get_json()["data"]["connected"] is False
    assert client.get("/api/analytics/performance").get_json()["data"]["connected"] is False
    assert client.get("/api/analytics/tax").get_json()["data"]["connected"] is False
    assert client.post("/api/scenario/stress-test", json={}).status_code == 200
    assert client.get("/api/export/da1").status_code == 200
    assert client.get("/api/export/wealth").status_code == 200
    assert client.get("/api/export/goals").status_code == 200

    pdf_res = client.post(
        "/api/export/evaluation-pdf",
        json={"evaluation_data": {"evaluation": {"overall_health_score": 75, "risk_profile": "Balanced"}}},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.data.startswith(b"%PDF")


def test_ibkr_connector_no_silent_simulation_fallback(monkeypatch):
    import logging
    import threading
    from ibkr_connector import IBKRConnector

    def _make_connector():
        conn = object.__new__(IBKRConnector)
        conn.connected = False
        conn.monitoring = False
        conn.simulation_mode = False
        conn.last_error = None
        conn.host = "127.0.0.1"
        conn.port = 7497
        conn.client_id = 1
        conn.trading_mode = "paper"
        conn.logger = logging.getLogger("test_ibkr")
        conn._account_summary = {"account_id": "STALE"}
        conn._positions = [{"Symbol": "STALE"}]
        conn._last_update = None
        conn._lock = threading.Lock()
        conn.ib = SimpleNamespace(connectAsync=MagicMock(return_value="coro"))

        def _fail_run(coro, timeout=15.0):
            raise ConnectionRefusedError("refused")

        conn._run_on_ib_loop = _fail_run
        return conn

    # Default: no silent simulation fallback
    monkeypatch.delenv("IBKR_ALLOW_SIMULATION", raising=False)
    conn = _make_connector()
    assert conn.connect() is False
    assert conn.connected is False
    assert conn.simulation_mode is False
    assert "127.0.0.1:7497" in (conn.last_error or "")
    assert conn.get_positions() == []
    assert conn.get_account_summary() == {}
    assert conn.get_connection_status()["error"] == conn.last_error

    # Explicit opt-in: simulation mode enabled
    monkeypatch.setenv("IBKR_ALLOW_SIMULATION", "true")
    sim_conn = _make_connector()
    assert sim_conn.connect() is True
    assert sim_conn.connected is True
    assert sim_conn.simulation_mode is True


def test_enrich_portfolio_data_skips_history_write_in_simulation(monkeypatch):
    from dashboard_app import events as events_mod

    spy = MagicMock()
    monkeypatch.setattr(events_mod.position_tracker, "update_positions", spy)
    monkeypatch.setattr(events_mod.position_tracker, "get_position_metrics", lambda *a, **k: {})

    sample = {"positions": [{"Symbol": "ABBN", "Market Value": 100.0, "Market Price": 50.0}]}
    events_mod.enrich_portfolio_data(sample, is_simulation=True)
    spy.assert_not_called()

    events_mod.enrich_portfolio_data(sample, is_simulation=False)
    spy.assert_called_once()
