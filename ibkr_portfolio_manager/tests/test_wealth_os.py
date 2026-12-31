"""Offline tests for the 4 Personal Wealth OS upgrades."""

from __future__ import annotations

import io
import pytest

from dashboard_app import app
from dashboard_app import routes as app_routes
from dashboard_app.services import ai_advisor, swiss_tax_export as tax_mod
from dashboard_app.services.goals import get_goal_progress_data
from dashboard_app.services.llm_service import GeminiProvider
from dashboard_app.services.manual_assets import ManualAssetManager
from dashboard_app.services.portfolio_schema import get_security_info
from dashboard_app.services.scenarios import stress_test_portfolio
from dashboard_app.services.swiss_tax_export import SwissTaxExporter
from dashboard_app.services.wealth_profile import WealthProfileManager
from dashboard_app.services.whole_wallet import get_whole_wallet_snapshot


def _sample_portfolio():
    return {
        "account": {"account_id": "DU1", "total_value": 8000.0, "total_cash": 500.0, "unrealized_pnl": 400.0, "currency": "CHF"},
        "positions": [
            {"Symbol": "CHSPI", "Position": 40, "Market Price": 150.0, "Market Value": 6000.0, "Unrealized PnL": 300.0, "Average Cost": 142.5, "Currency": "CHF"},
            {"Symbol": "NESN", "Position": 10, "Market Price": 100.0, "Market Value": 1000.0, "Unrealized PnL": 50.0, "Average Cost": 95.0, "Currency": "CHF"},
            {"Symbol": "SREN", "Position": 8, "Market Price": 125.0, "Market Value": 1000.0, "Unrealized PnL": 50.0, "Average Cost": 118.75, "Currency": "CHF"},
        ],
    }


def _sample_manual_assets():
    return [
        {"id": "1", "name": "VIAC Global 80", "institution": "VIAC", "category": "pension_pillar_3a", "purpose": "pillar_3a", "lookthrough_profile": "viac_global_80", "region": "Switzerland", "currency": "CHF", "balance": 3656.42},
        {"id": "2", "name": "UBS Fisca 3a", "institution": "UBS", "category": "pension_pillar_3a", "purpose": "pillar_3a", "lookthrough_profile": "ubs_world_100", "region": "Global", "currency": "CHF", "balance": 2500.0},
        {"id": "3", "name": "Kotak NRE", "institution": "Kotak", "category": "cash", "purpose": "india_earmarked", "lookthrough_profile": "cash", "region": "India", "currency": "INR", "balance": 4560000.0},
        {"id": "4", "name": "Kotak ULIP", "institution": "Kotak", "category": "other", "purpose": "ulip_locked", "lookthrough_profile": "ulip", "region": "India", "currency": "INR", "balance": 4070000.0, "maturity_date": "2029-12-01"},
        {"id": "5", "name": "Emergency Savings", "institution": "UBS", "category": "cash", "purpose": "emergency_fund", "lookthrough_profile": "cash", "region": "Switzerland", "currency": "CHF", "balance": 30000.0},
    ]


def test_wealth_profile_default_and_pillar_3a_tracking(tmp_path):
    mgr = WealthProfileManager(profile_file=tmp_path / "wealth_profile.json")
    p3a_2026 = mgr.get_pillar_3a_status(2026)
    assert p3a_2026["annual_limit_chf"] == 7258
    assert p3a_2026["total_contributed_chf"] == pytest.approx(7258.0)
    assert p3a_2026["is_maxed"] is True

    mgr.record_pillar_3a_contribution(2027, "VIAC", 1000.0, mode="set")
    mgr.record_pillar_3a_contribution(2027, "VIAC", 500.0, mode="add")
    p3a_2027 = mgr.get_pillar_3a_status(2027)
    assert p3a_2027["total_contributed_chf"] == pytest.approx(1500.0)
    assert p3a_2027["remaining_room_chf"] == pytest.approx(5758.0)

    updated = mgr.update_profile({"cashflow": {"ibkr_monthly_contribution_chf": 600.0}})
    assert updated["cashflow"]["ibkr_monthly_contribution_chf"] == pytest.approx(600.0)


def test_whole_wallet_buckets_lookthrough_overlap_and_fees(tmp_path):
    prof = WealthProfileManager(profile_file=tmp_path / "wp.json").get_profile()
    wallet = get_whole_wallet_snapshot(_sample_portfolio(), _sample_manual_assets(), profile=prof)

    totals = wallet["totals"]
    assert totals["has_gold_in_3a"] is True
    assert totals["ring_fenced_chf"] == pytest.approx(30000.0 + 4560000.0 * 0.0105, abs=1.0)
    assert totals["total_net_worth_chf"] > totals["investable_wealth_chf"]

    # NESN direct (1000) + CHSPI 14% * 6000 (840) = 1840 / 8000 = 23% (>15% cap!)
    nesn_row = next(r for r in wallet["lookthrough_companies"] if "Nestl" in r["company"])
    assert nesn_row["direct_pct_ibkr"] == pytest.approx(12.5, abs=0.1)
    assert nesn_row["lookthrough_pct_ibkr"] == pytest.approx(23.0, abs=0.1)
    assert nesn_row["exceeds_cap"] is True

    # Flat CHF 5 on CHF 500/mo = 1.00% (> 0.5% target)
    comm = wallet["commission_efficiency"]
    assert comm["single_ticket_fee_pct"] == pytest.approx(1.0)
    assert comm["recommended_min_ticket_chf"] == pytest.approx(1000.0)
    assert comm["below_efficiency_threshold"] is True

    # True currency exposure captures INR, CHF, USD
    assert wallet["currency_exposure_pct"]["INR"] > 40.0
    assert wallet["currency_exposure_pct"]["USD"] > 1.0


def test_stress_test_inr_and_house_draw():
    res = stress_test_portfolio(
        _sample_portfolio(),
        ["inr_depreciation_15", "house_cash_shock_20k"],
        manual_assets=_sample_manual_assets(),
    )
    assert res["connected"] is True
    assert res["includes_manual_assets"] is True
    assert res["scenarios"]["inr_depreciation_15"]["drawdown_chf"] < -10000.0
    assert res["scenarios"]["house_cash_shock_20k"]["drawdown_chf"] == pytest.approx(-20000.0, abs=0.1)


def test_flex_tax_xml_import_and_zh_ordinary_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(tax_mod, "DATA_DIR", tmp_path)
    exporter = SwissTaxExporter(export_dir=tmp_path)
    xml = """<FlexQueryResponse>
        <FlexStatements>
            <FlexStatement>
                <OpenPositions>
                    <OpenPosition symbol="AAPL" isin="US0378331005" currency="USD" />
                    <OpenPosition symbol="CHSPI" isin="CH0237935652" currency="CHF" />
                </OpenPositions>
                <CashTransactions>
                    <CashTransaction type="Dividends" symbol="AAPL" currency="USD" amount="100.0" dateTime="20260510" />
                    <CashTransaction type="Withholding Tax" symbol="AAPL" currency="USD" amount="-15.0" dateTime="20260510" />
                    <CashTransaction type="Withholding Tax" symbol="CHSPI" currency="CHF" amount="-35.0" dateTime="20260410" />
                </CashTransactions>
            </FlexStatement>
        </FlexStatements>
    </FlexQueryResponse>"""

    imp = exporter.import_flex_tax_xml(xml, year=2026)
    assert imp["isin_by_symbol"]["AAPL"] == "US0378331005"

    da1 = exporter.generate_da1_report(
        [{"Symbol": "AAPL", "Position": 5, "Market Price": 200, "Market Value": 1000, "Currency": "USD"}],
        {"account_id": "DU1"},
        year=2026,
    )
    assert da1["flex_data_imported"] is True
    assert da1["positions"][0]["isin"] == "US0378331005"
    assert da1["totals"]["total_dividends_chf"] > 0
    assert da1["totals"]["total_withholding_tax_chf"] > 0

    wealth = exporter.generate_wealth_statement([], [], {"account_id": "DU1", "total_cash": 1000}, year=2026)
    zh = wealth["zh_ordinary_tax_summary"]
    assert zh["pillar_3a_deduction_chf"] == pytest.approx(7258.0)
    assert zh["swiss_verrechnungssteuer_reclaimable_chf"] == pytest.approx(35.0)
    assert zh["da1_foreign_withholding_credit_chf"] > 0


def test_llm_prompt_includes_whole_wallet_and_commission_guardrail():
    ctx = ai_advisor.build_llm_context(_sample_portfolio(), include_news=False)
    gp = GeminiProvider()
    prompt = gp._build_system_prompt(ctx, ctx["goals"])
    assert "WHOLE-WALLET & EXECUTION CONSTRAINTS" in prompt
    assert "Flat Commission Rule" in prompt
    assert "Bonstetten" in prompt


def test_wealth_os_flask_endpoints(tmp_path, monkeypatch):
    tmp_assets = ManualAssetManager(data_dir=tmp_path)
    tmp_prof = WealthProfileManager(profile_file=tmp_path / "wp.json")
    monkeypatch.setattr(app_routes, "manual_asset_manager", tmp_assets)
    monkeypatch.setattr(app_routes, "get_wealth_profile_manager", lambda: tmp_prof)
    monkeypatch.setattr(app_routes, "get_current_portfolio_data", lambda include_manual=True: None)
    monkeypatch.setattr(tax_mod, "DATA_DIR", tmp_path)

    client = app.test_client()

    assert client.get("/").status_code == 200
    html_text = client.get("/legacy").get_data(as_text=True)
    assert 'id="section-planning"' in html_text
    assert 'id="section-scenarios"' in html_text

    # Add + update manual asset via PUT
    added = client.post(
        "/api/assets/manual",
        json={"name": "Emergency Savings", "institution": "UBS", "category": "cash", "purpose": "emergency_fund", "balance": 25000, "currency": "CHF"},
    ).get_json()["asset"]
    upd = client.put(f"/api/assets/manual/{added['id']}", json={"balance": 30000})
    assert upd.status_code == 200
    assert upd.get_json()["asset"]["balance"] == pytest.approx(30000.0)

    ov = client.get("/api/wealth/overview")
    assert ov.status_code == 200
    assert ov.get_json()["data"]["totals"]["ring_fenced_chf"] == pytest.approx(30000.0)

    p_res = client.post("/api/wealth/profile", json={"cashflow": {"ibkr_monthly_contribution_chf": 600}})
    assert p_res.status_code == 200
    assert p_res.get_json()["profile"]["cashflow"]["ibkr_monthly_contribution_chf"] == pytest.approx(600.0)

    p3a_res = client.post("/api/wealth/pillar3a", json={"year": 2027, "provider": "VIAC", "amount_chf": 1200, "mode": "set"})
    assert p3a_res.status_code == 200
    assert p3a_res.get_json()["pillar_3a"]["total_contributed_chf"] == pytest.approx(1200.0)

    xml_bytes = b'<FlexQueryResponse><OpenPositions><OpenPosition symbol="AAPL" isin="US0378331005"/></OpenPositions></FlexQueryResponse>'
    up = client.post("/api/export/tax-flex-import?year=2026", data={"file": (io.BytesIO(xml_bytes), "flex.xml")}, content_type="multipart/form-data")
    assert up.status_code == 200
    assert up.get_json()["imported"]["isin_by_symbol"]["AAPL"] == "US0378331005"


def test_vwra_security_master_and_global_lookthrough(tmp_path):
    meta = get_security_info("VWRA", "CHF")
    assert meta["is_swiss"] is False
    assert meta["country"] == "IE"
    assert meta["asset_class"] == "etf"

    prof = WealthProfileManager(profile_file=tmp_path / "wp.json").get_profile()
    vwra_only = {
        "account": {"account_id": "DU1", "total_value": 10000.0, "total_cash": 0.0, "unrealized_pnl": 0.0, "currency": "CHF"},
        "positions": [
            {"Symbol": "VWRA", "Position": 100, "Market Price": 100.0, "Market Value": 10000.0, "Unrealized PnL": 0.0, "Average Cost": 100.0, "Currency": "CHF"},
        ],
    }
    wallet = get_whole_wallet_snapshot(vwra_only, manual_assets=[], profile=prof)
    assert wallet["currency_exposure_pct"]["USD"] > 50.0
    assert wallet["currency_exposure_pct"]["CHF"] < 10.0
    assert wallet["lookthrough_companies"] == []


def test_tax_print_formatters_include_flex_and_zh_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(tax_mod, "DATA_DIR", tmp_path)
    exporter = SwissTaxExporter(export_dir=tmp_path)
    xml = """<FlexQueryResponse>
        <FlexStatements>
            <FlexStatement>
                <OpenPositions>
                    <OpenPosition symbol="AAPL" isin="US0378331005" currency="USD" />
                    <OpenPosition symbol="CHSPI" isin="CH0237935652" currency="CHF" />
                </OpenPositions>
                <CashTransactions>
                    <CashTransaction type="Dividends" symbol="AAPL" currency="USD" amount="100.0" dateTime="20260510" />
                    <CashTransaction type="Withholding Tax" symbol="AAPL" currency="USD" amount="-15.0" dateTime="20260510" />
                    <CashTransaction type="Withholding Tax" symbol="CHSPI" currency="CHF" amount="-35.0" dateTime="20260410" />
                </CashTransactions>
            </FlexStatement>
        </FlexStatements>
    </FlexQueryResponse>"""
    exporter.import_flex_tax_xml(xml, year=2026)

    da1 = exporter.generate_da1_report(
        [{"Symbol": "AAPL", "Position": 5, "Market Price": 200, "Market Value": 1000, "Currency": "USD"}],
        {"account_id": "DU1"},
        year=2026,
    )
    da1_txt = exporter.format_da1_for_print(da1)
    assert "Flex Tax XML Imported: Yes" in da1_txt
    assert "Dividends: CHF" in da1_txt
    assert "Withholding Tax: CHF" in da1_txt
    assert "Total Foreign Dividends (DA-1):" in da1_txt
    assert "Total Foreign Withholding Tax (DA-1):" in da1_txt

    wealth = exporter.generate_wealth_statement(
        [],
        [{"name": "VIAC Global 80", "institution": "VIAC", "category": "pension_pillar_3a", "purpose": "pillar_3a", "currency": "CHF", "balance": 5000.0}],
        {"account_id": "DU1", "total_cash": 1000.0},
        year=2026,
    )
    assert wealth["summary"]["total_net_wealth_chf"] == pytest.approx(6000.0)
    assert wealth["summary"]["pillar_3a_exempt_chf"] == pytest.approx(5000.0)
    assert wealth["summary"]["taxable_net_wealth_chf"] == pytest.approx(1000.0)

    wealth_txt = exporter.format_wealth_statement_for_print(wealth)
    assert "ZURICH ORDINARY TAX SUMMARY" in wealth_txt
    assert "Pillar 3a Deduction:" in wealth_txt
    assert "Swiss Verrechnungssteuer Reclaimable (35%):" in wealth_txt
    assert "DA-1 Foreign Withholding Credit:" in wealth_txt
    assert "Taxable Net Wealth (excl. Pillar 3a):" in wealth_txt


def test_wealth_and_performance_export_routes(tmp_path, monkeypatch):
    tmp_assets = ManualAssetManager(data_dir=tmp_path)
    tmp_assets.add_asset({
        "name": "Emergency Cash",
        "institution": "UBS",
        "category": "cash",
        "purpose": "emergency_fund",
        "currency": "CHF",
        "balance": 30000.0,
    })
    monkeypatch.setattr(app_routes, "manual_asset_manager", tmp_assets)
    monkeypatch.setattr(app_routes, "get_current_portfolio_data", lambda include_manual=True: _sample_portfolio())
    client = app.test_client()

    res_inc = client.get("/api/export/wealth?year=2026&format=json")
    assert res_inc.status_code == 200
    assert res_inc.get_json()["summary"]["total_bank_chf"] == pytest.approx(30500.0)

    res_exc = client.get("/api/export/wealth?year=2026&format=json&include_manual=false")
    assert res_exc.status_code == 200
    assert res_exc.get_json()["summary"]["total_bank_chf"] == pytest.approx(500.0)

    perf_txt = client.get("/api/export/performance?format=txt").get_data(as_text=True)
    assert "CHF " in perf_txt
    assert "$" not in perf_txt


def test_goals_reflect_wealth_profile(tmp_path, monkeypatch):
    import dashboard_app.services.goals as goals_mod

    tmp_prof = WealthProfileManager(profile_file=tmp_path / "wp.json")
    monkeypatch.setattr(goals_mod, "get_wealth_profile_manager", lambda: tmp_prof)
    data = get_goal_progress_data(_sample_portfolio())
    assert data["monthly_breakdown"]["ibkr_investment"] == pytest.approx(500.0)
    assert data["goals"]["emergency_fund"]["target"] == pytest.approx(30000.0)
    assert data["goals"]["annual_investment_target"]["target"] == pytest.approx(
        data["monthly_breakdown"]["total_investment"] * 12
    )
    assert data["projections"]["balanced"]["projected_value"] > 0
