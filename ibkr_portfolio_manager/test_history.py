"""Isolated manual test for HistoryManager (uses TemporaryDirectory, never touches data/)."""

import tempfile
from pathlib import Path

from dashboard_app.services.history_manager import HistoryManager


def run_test():
    with tempfile.TemporaryDirectory() as tmp:
        hm = HistoryManager(data_dir=Path(tmp))
        assert hm.add_snapshot(1234.56) is True
        history = hm.get_history()
        assert len(history) == 1
        assert history[0]["value"] == 1234.56
        print("OK: isolated HistoryManager test passed.")


if __name__ == "__main__":
    run_test()
