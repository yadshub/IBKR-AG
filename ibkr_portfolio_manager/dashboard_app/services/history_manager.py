"""Historical portfolio NAV storage, CSV/XML import, and monthly sharding."""

from __future__ import annotations

import csv
import logging
import os
import threading
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .storage import DATA_DIR, load_json, save_json_atomic

logger = logging.getLogger(__name__)

# Higher priority sources overwrite lower priority sources on the same date
_SOURCE_PRIORITY = {
    "snapshot": 1,
    "ibkr_csv": 2,
    "ibkr_xml": 2,
}


def _parse_iso_date(date_str: str) -> Optional[datetime]:
    """Strictly parse YYYY-MM-DD (or YYYYMMDD) into a naive UTC date datetime."""
    if not isinstance(date_str, str):
        return None
    cleaned = date_str.strip()
    for fmt in ("%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(cleaned, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


class HistoryManager:
    def __init__(self, data_dir: Optional[str | Path] = None):
        self.data_dir = str(Path(data_dir) if data_dir is not None else DATA_DIR)
        self.history_dir = os.path.join(self.data_dir, "monthly_history")
        self.old_history_file = os.path.join(self.data_dir, "portfolio_history.json")
        self._lock = threading.RLock()
        self._ensure_data_dir()
        self._migrate_old_history()

    def _ensure_data_dir(self) -> None:
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.history_dir, exist_ok=True)

    def _migrate_old_history(self) -> None:
        """Migrate legacy portfolio_history.json into monthly files."""
        with self._lock:
            if os.path.exists(self.old_history_file) and not os.listdir(self.history_dir):
                logger.info("Migrating old portfolio history to monthly files...")
                try:
                    data = load_json(Path(self.old_history_file), list)
                    if isinstance(data, list) and data:
                        self.save_history(data)
                    backup_path = self.old_history_file + ".backup"
                    os.replace(self.old_history_file, backup_path)
                    logger.info("Migration complete. Old file backed up to %s", backup_path)
                except Exception as exc:
                    logger.error("Error migrating old history: %s", exc)

    def import_ibkr_csv(self, filepath: str) -> bool:
        """Import NAV history from an IBKR CSV Activity Statement / Flex export."""
        try:
            logger.info("Importing history from %s...", filepath)
            extracted_data: List[Dict[str, Any]] = []

            with open(filepath, "r", encoding="utf-8-sig", newline="") as fh:
                reader = csv.reader(fh)
                rows = list(reader)

            for parts in rows:
                row_text = " ".join(parts)
                if "Net Liquidation Value" in row_text and "Total" in row_text:
                    date_dt: Optional[datetime] = None
                    value: Optional[float] = None
                    for raw_part in parts:
                        part = raw_part.strip()
                        if not part:
                            continue
                        if date_dt is None and len(part) in (8, 10) and part.startswith("20"):
                            parsed = _parse_iso_date(part)
                            if parsed is not None:
                                date_dt = parsed
                                continue
                        if value is None:
                            cleaned_num = part.replace(",", "")
                            try:
                                candidate = float(cleaned_num)
                                if 0.0 <= candidate < 1e9 and "." in cleaned_num:
                                    value = candidate
                                elif 0.0 <= candidate < 1e9 and date_dt is not None and cleaned_num.lstrip("-").isdigit():
                                    value = candidate
                            except ValueError:
                                continue

                    if date_dt is not None and value is not None:
                        formatted_date = date_dt.strftime("%Y-%m-%d")
                        extracted_data.append({
                            "date": formatted_date,
                            "value": value,
                            "timestamp": int(date_dt.timestamp() * 1000),
                            "source": "ibkr_csv",
                        })

            if not extracted_data:
                logger.warning("No 'Net Liquidation Value' rows found in %s", filepath)
                return False

            unique_data = {item["date"]: item for item in extracted_data}
            final_list = sorted(unique_data.values(), key=lambda x: x["date"])
            self.save_history(final_list)
            logger.info("Successfully imported %d CSV data points.", len(final_list))
            return True

        except Exception as exc:
            logger.error("Error importing CSV: %s", exc)
            return False

    def import_ibkr_xml(self, filepath: str) -> bool:
        """Import NAV history from an IBKR Flex Query XML file.

        Handles arbitrary root nesting (``FlexQueryResponse`` or ``FlexStatements``)
        and strips XML namespaces when locating ``EquitySummaryByReportDateInBase``.
        """
        try:
            logger.info("Importing XML history from %s...", filepath)
            tree = ET.parse(filepath)
            root = tree.getroot()

            extracted_data: List[Dict[str, Any]] = []

            for elem in root.iter():
                local_tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
                if local_tag == "EquitySummaryByReportDateInBase" or (
                    "reportDate" in elem.attrib and "total" in elem.attrib
                ):
                    date_str = elem.attrib.get("reportDate", "")
                    val_str = elem.attrib.get("total", "")
                    if not date_str or not val_str:
                        continue
                    try:
                        date_dt = _parse_iso_date(date_str)
                        if date_dt is None:
                            continue
                        val = float(val_str.replace(",", ""))
                        extracted_data.append({
                            "date": date_dt.strftime("%Y-%m-%d"),
                            "value": val,
                            "timestamp": int(date_dt.timestamp() * 1000),
                            "source": "ibkr_xml",
                        })
                    except Exception as exc:
                        logger.error("Parsing XML row failed: %s", exc)

            if not extracted_data:
                logger.warning("No 'EquitySummaryByReportDateInBase' elements found with reportDate/total.")
                return False

            unique_data = {item["date"]: item for item in extracted_data}
            self.save_history(sorted(unique_data.values(), key=lambda x: x["date"]))
            logger.info("Successfully imported %d XML data points.", len(unique_data))
            return True

        except Exception as exc:
            logger.error("Error importing XML: %s", exc)
            return False

    def _should_replace(self, existing: Dict[str, Any], incoming: Dict[str, Any]) -> bool:
        existing_prio = _SOURCE_PRIORITY.get(str(existing.get("source", "")), 0)
        incoming_prio = _SOURCE_PRIORITY.get(str(incoming.get("source", "")), 0)
        # Official imports overwrite snapshots; equal priority allows re-import corrections
        if incoming_prio > existing_prio:
            return True
        if incoming_prio < existing_prio:
            return False
        inc_ts = incoming.get("timestamp")
        ext_ts = existing.get("timestamp")
        if inc_ts is not None and ext_ts is not None:
            return inc_ts >= ext_ts
        return True

    def save_history(self, history: List[Dict[str, Any]]) -> bool:
        """Save history list into monthly JSON shards using validated YYYY-MM keys."""
        if not history:
            return True
        try:
            grouped_data: Dict[str, List[Dict[str, Any]]] = {}
            for item in history:
                if not isinstance(item, dict) or "date" not in item:
                    continue
                parsed = _parse_iso_date(str(item["date"]))
                if parsed is None:
                    logger.warning("Skipping history record with invalid date: %r", item.get("date"))
                    continue
                normalized_item = dict(item)
                normalized_item["date"] = parsed.strftime("%Y-%m-%d")
                month_key = parsed.strftime("%Y_%m")
                grouped_data.setdefault(month_key, []).append(normalized_item)

            all_ok = True
            with self._lock:
                for month_key, new_records in grouped_data.items():
                    file_path = Path(self.history_dir) / f"portfolio_history_{month_key}.json"
                    existing_data = load_json(file_path, list)
                    if not isinstance(existing_data, list):
                        existing_data = []

                    merged_dict: Dict[str, Dict[str, Any]] = {
                        item["date"]: item for item in existing_data if isinstance(item, dict) and "date" in item
                    }
                    for item in new_records:
                        date_key = item["date"]
                        if date_key not in merged_dict or self._should_replace(merged_dict[date_key], item):
                            merged_dict[date_key] = item

                    sorted_records = sorted(merged_dict.values(), key=lambda x: x.get("date", ""))
                    if not save_json_atomic(file_path, sorted_records):
                        all_ok = False
            return all_ok

        except Exception as exc:
            logger.error("Error saving history: %s", exc)
            return False

    def get_history(self) -> List[Dict[str, Any]]:
        """Return sorted history records from all monthly JSON files."""
        if not os.path.exists(self.history_dir):
            return []

        all_data: List[Dict[str, Any]] = []
        try:
            with self._lock:
                for filename in sorted(os.listdir(self.history_dir)):
                    if filename.startswith("portfolio_history_") and filename.endswith(".json") and ".corrupt." not in filename:
                        filepath = Path(self.history_dir) / filename
                        month_data = load_json(filepath, list)
                        if isinstance(month_data, list):
                            all_data.extend(month_data)

            logger.info("Loaded %d total history records from monthly files", len(all_data))
            return sorted(all_data, key=lambda x: x.get("date", ""))
        except Exception as exc:
            logger.error("Error reading history: %s", exc)
            return []

    def add_snapshot(self, value: float) -> bool:
        """Add an intraday snapshot for today."""
        now = datetime.now()
        new_point = {
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "value": float(value),
            "timestamp": int(now.timestamp() * 1000),
            "source": "snapshot",
        }
        return self.save_history([new_point])


# Thread-safe singleton helper
_history_manager: Optional[HistoryManager] = None
_history_manager_lock = threading.Lock()


def get_history_manager() -> HistoryManager:
    global _history_manager
    if _history_manager is None:
        with _history_manager_lock:
            if _history_manager is None:
                _history_manager = HistoryManager()
    return _history_manager
