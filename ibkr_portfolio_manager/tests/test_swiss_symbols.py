"""Offline tests for SwissMarketDataHandler & SwissInvestmentStrategy."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from dashboard_app.services.swiss_market_data import SwissMarketDataHandler
from dashboard_app.services.swiss_strategy import SwissInvestmentStrategy


def test_swiss_market_handler_uses_ebs_and_stk():
    handler = SwissMarketDataHandler()
    chspi = handler.format_symbol_for_ibkr("CHSPI")
    assert chspi["exchange"] == "EBS"
    assert chspi["secType"] == "STK"
    assert handler.validate_swiss_symbol("ROP")[0] is True
    assert handler.get_swiss_security_info("GIVN")["sector"] == "Materials"


def test_swiss_market_hours_and_holidays():
    handler = SwissMarketDataHandler()
    tz = ZoneInfo("Europe/Zurich")
    assert handler.is_swiss_market_open(datetime(2026, 6, 15, 10, 0, tzinfo=tz)) is True
    assert handler.is_swiss_market_open(datetime(2026, 6, 15, 17, 30, 15, tzinfo=tz)) is False
    # Good Friday 2026 (April 3, 2026)
    assert handler.is_swiss_market_open(datetime(2026, 4, 3, 10, 0, tzinfo=tz)) is False
    # Weekend
    assert handler.is_swiss_market_open(datetime(2026, 6, 14, 10, 0, tzinfo=tz)) is False


def test_swiss_strategy_units_and_budget_bounds():
    strategy = SwissInvestmentStrategy()
    assert strategy.target_etf_allocation == pytest.approx(67.0)
    assert strategy.target_stock_allocation == pytest.approx(33.0)

    df = pd.DataFrame({
        "Symbol": ["CHSPI", "NESN", "ROP"],
        "Market Value": [2000.0, 500.0, 500.0],
    })
    alloc = strategy.calculate_current_allocation(df)
    assert alloc["etf_percentage"] == pytest.approx(66.666, rel=1e-2)
    assert alloc["stock_percentage"] == pytest.approx(33.333, rel=1e-2)

    # Budget overflow test: heavily overweight ETFs must not exceed CHF 300 total
    plan = strategy.generate_next_month_investment_plan(0.95, 0.05, 5000.0)
    total = plan["recommended_etf_investment_chf"] + plan["recommended_stock_investment_chf"]
    assert total == pytest.approx(strategy.monthly_investment, abs=0.05)

    trade = strategy.validate_trade_against_risk_limits("NESN", 2, 80.0)
    assert trade["valid"] is True
