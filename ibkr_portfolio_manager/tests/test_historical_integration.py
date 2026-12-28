"""Offline integration tests for HistoryManager corrupt recovery & root nesting."""

from pathlib import Path

from dashboard_app.services.history_manager import HistoryManager


def test_history_manager_backs_up_corrupt_monthly_file(tmp_path):
    hm = HistoryManager(data_dir=tmp_path)
    monthly = Path(hm.history_dir) / "portfolio_history_2026_04.json"
    monthly.write_text("{corrupt json", encoding="utf-8")

    hm.save_history([{"date": "2026-04-02", "value": 2000.0, "timestamp": 1, "source": "snapshot"}])

    backups = list(Path(hm.history_dir).glob("portfolio_history_2026_04.corrupt.*.json"))
    assert len(backups) == 1
    assert hm.get_history()[0]["value"] == 2000.0


def test_history_manager_handles_flex_statements_root(tmp_path):
    hm = HistoryManager(data_dir=tmp_path)
    xml_path = tmp_path / "flat.xml"
    xml_path.write_text(
        """<FlexStatements>
            <FlexStatement>
                <EquitySummaryByReportDateInBase reportDate="2026-05-01" total="3000.50" />
            </FlexStatement>
        </FlexStatements>""",
        encoding="utf-8",
    )
    assert hm.import_ibkr_xml(str(xml_path)) is True
    assert hm.get_history()[0]["date"] == "2026-05-01"
