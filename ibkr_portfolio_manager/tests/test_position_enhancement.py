"""Offline tests for PositionTracker batch updates, zero-quote guards, and sparklines."""

import pytest

from dashboard_app.services.portfolio import PositionTracker


def test_position_tracker_skips_zero_quotes_and_returns_price_based_pct(tmp_path):
    tracker = PositionTracker(data_dir=tmp_path)
    tracker.update_position("CHSPI", 0.0, 0.0)
    assert "CHSPI" not in tracker.history

    tracker.update_positions([
        {"Symbol": "CHSPI", "Market Value": 1000.0, "Market Price": 100.0},
        {"Symbol": "NESN", "Market Value": 500.0, "Market Price": 50.0},
    ])
    # Simulate buying more shares at a higher price (+10% price, +120% value)
    metrics = tracker.get_position_metrics("CHSPI", current_value=2200.0, current_price=110.0)
    assert metrics["today_change_pct"] == pytest.approx(10.0)
    assert metrics["sparkline"] == [100.0]

    # New unknown symbol always includes sparkline key
    unknown = tracker.get_position_metrics("UNKNOWN", 0.0, 0.0)
    assert unknown["sparkline"] == []
