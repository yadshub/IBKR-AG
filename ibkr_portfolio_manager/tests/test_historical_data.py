"""Offline tests for HistoryManager (replaces broken historical_data_manager test)."""

import pytest

from dashboard_app.services.history_manager import HistoryManager


def test_history_manager_xml_overwrites_snapshot(tmp_path):
    hm = HistoryManager(data_dir=tmp_path)
    hm.save_history([
        {"date": "2026-01-15", "value": 1000.0, "timestamp": 1768480000000, "source": "snapshot"}
    ])

    xml_path = tmp_path / "flex.xml"
    xml_path.write_text(
        """<FlexQueryResponse>
            <FlexStatements>
                <FlexStatement>
                    <EquitySummaryInBase>
                        <EquitySummaryByReportDateInBase reportDate="20260115" total="1234.56" />
                        <EquitySummaryByReportDateInBase reportDate="20260116" total="1250.00" />
                    </EquitySummaryInBase>
                </FlexStatement>
            </FlexStatements>
        </FlexQueryResponse>""",
        encoding="utf-8",
    )

    assert hm.import_ibkr_xml(str(xml_path)) is True
    records = {r["date"]: r for r in hm.get_history()}
    assert records["2026-01-15"]["value"] == pytest.approx(1234.56)
    assert records["2026-01-16"]["value"] == pytest.approx(1250.00)


def test_history_manager_csv_with_quotes_and_zero(tmp_path):
    hm = HistoryManager(data_dir=tmp_path)
    csv_path = tmp_path / "activity.csv"
    csv_path.write_text(
        'Net Liquidation Value,Data,Total,,20260201,"1,543.25"\n'
        'Net Liquidation Value,Data,Total,,20260202,0.00\n',
        encoding="utf-8",
    )

    assert hm.import_ibkr_csv(str(csv_path)) is True
    records = {r["date"]: r for r in hm.get_history()}
    assert records["2026-02-01"]["value"] == pytest.approx(1543.25)
    assert records["2026-02-02"]["value"] == pytest.approx(0.0)


def test_history_manager_equal_timestamp_reimport_updates(tmp_path):
    hm = HistoryManager(data_dir=tmp_path)
    hm.save_history([
        {"date": "2026-03-10", "value": 500.0, "timestamp": 1773100800000, "source": "ibkr_xml"}
    ])
    hm.save_history([
        {"date": "2026-03-10", "value": 555.0, "timestamp": 1773100800000, "source": "ibkr_xml"}
    ])
    records = hm.get_history()
    assert len(records) == 1
    assert records[0]["value"] == pytest.approx(555.0)
