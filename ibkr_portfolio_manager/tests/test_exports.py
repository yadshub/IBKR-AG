"""Live API export script (run explicitly with RUN_LIVE_TESTS=1)."""

import os
import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1",
    reason="Requires live running dashboard server on localhost:5000",
)


def _call_endpoint(url, method="GET", json_data=None):
    import requests

    if method == "POST":
        return requests.post(url, json=json_data, timeout=10)
    return requests.get(url, timeout=10)


def test_live_export_endpoints():
    base = "http://localhost:5000"
    for path in ("/api/export/da1", "/api/export/wealth", "/api/export/performance", "/api/export/goals"):
        resp = _call_endpoint(f"{base}{path}")
        assert resp.status_code in (200, 503)
