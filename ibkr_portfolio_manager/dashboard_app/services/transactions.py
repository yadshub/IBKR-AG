"""Transaction & dividend ledger with Flex Query XML and IBKR execution sync."""

from __future__ import annotations

import hashlib
import logging
import math
import threading
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .portfolio_schema import clean_symbol, to_chf
from .storage import DATA_DIR, load_json, save_json_atomic

logger = logging.getLogger(__name__)

VALID_TX_TYPES = {
    "BUY",
    "SELL",
    "DIVIDEND",
    "WITHHOLDING_TAX",
    "DEPOSIT",
    "WITHDRAWAL",
    "FEE",
    "OTHER",
}


def _safe_finite(value: Any, field_name: str = "value", default: float = 0.0) -> float:
    if value is None or str(value).strip() == "":
        return default
    cleaned = str(value).replace(",", "").strip()
    try:
        num = float(cleaned)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid numeric {field_name}: {value!r}") from exc
    if math.isnan(num) or math.isinf(num):
        raise ValueError(f"{field_name} must be finite.")
    return num


def _normalize_date(value: Any) -> str:
    if value is None or str(value).strip() == "":
        return datetime.now().strftime("%Y-%m-%d")
    text = str(value).strip()
    # Handle IBKR formats like "20260510;123045" or "2026-05-10 12:30:45"
    date_part = text.split(";")[0].split("T")[0].split(" ")[0].strip()
    for fmt in ("%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(date_part, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"Invalid date format '{text}'. Expected YYYY-MM-DD or YYYYMMDD.")


def _deterministic_ext_id(prefix: str, *parts: Any) -> str:
    raw = "|".join(str(p or "") for p in parts)
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}:{digest}"


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


class TransactionLedgerManager:
    """Thread-safe local JSON ledger for trades, dividends, withholding tax, and cash flows."""

    def __init__(self, data_dir: Optional[str | Path] = None):
        self.data_dir = Path(data_dir) if data_dir is not None else DATA_DIR
        self.data_file = self.data_dir / "transactions.json"
        self._lock = threading.RLock()
        self.ensure_data_file()

    def ensure_data_file(self) -> None:
        with self._lock:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            if not self.data_file.exists():
                self._save_data({"transactions": []})

    def _load_data(self) -> Dict[str, Any]:
        data = load_json(self.data_file, lambda: {"transactions": []})
        if not isinstance(data, dict) or not isinstance(data.get("transactions"), list):
            return {"transactions": []}
        return data

    def _save_data(self, data: Dict[str, Any]) -> bool:
        return save_json_atomic(self.data_file, data, indent=2)

    def _build_record(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValueError("Transaction payload must be a JSON object.")

        tx_type = str(payload.get("type") or "OTHER").strip().upper()
        if tx_type not in VALID_TX_TYPES:
            raise ValueError(f"Invalid transaction type '{tx_type}'. Allowed: {sorted(VALID_TX_TYPES)}")

        tx_date = _normalize_date(payload.get("date"))
        symbol = clean_symbol(payload.get("symbol", ""))
        currency = str(payload.get("currency") or "CHF").strip().upper()
        quantity = _safe_finite(payload.get("quantity"), "quantity", 0.0)
        price = _safe_finite(payload.get("price"), "price", 0.0)
        commission = abs(_safe_finite(payload.get("commission"), "commission", 0.0))

        raw_amount = payload.get("amount")
        if raw_amount is None or str(raw_amount).strip() == "":
            amount = quantity * price
        else:
            amount = _safe_finite(raw_amount, "amount", 0.0)

        amount_chf = round(to_chf(amount, currency), 2)
        ext_id = str(payload.get("external_id") or "").strip() or None
        source = str(payload.get("source") or "manual").strip()

        return {
            "id": str(uuid.uuid4()),
            "external_id": ext_id,
            "date": tx_date,
            "symbol": symbol,
            "type": tx_type,
            "quantity": round(quantity, 6),
            "price": round(price, 4),
            "amount": round(amount, 2),
            "amount_chf": amount_chf,
            "commission": round(commission, 2),
            "currency": currency,
            "source": source,
            "notes": str(payload.get("notes") or "").strip(),
            "created_at": datetime.now().isoformat(),
        }

    def add_transaction(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Validate, deduplicate by external_id if present, and persist a transaction."""
        record = self._build_record(payload)
        with self._lock:
            data = self._load_data()
            if record["external_id"]:
                for existing in data["transactions"]:
                    if existing.get("external_id") == record["external_id"]:
                        return existing
            data["transactions"].append(record)
            data["transactions"].sort(key=lambda x: (str(x.get("date") or ""), str(x.get("created_at") or "")), reverse=True)
            if not self._save_data(data):
                raise RuntimeError("Failed to persist transaction to disk.")
        return record

    def delete_transaction(self, tx_id: str) -> bool:
        with self._lock:
            data = self._load_data()
            original = len(data["transactions"])
            data["transactions"] = [t for t in data["transactions"] if t.get("id") != tx_id]
            if len(data["transactions"]) < original:
                return self._save_data(data)
        return False

    def get_transactions(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        year: Optional[int] = None,
        symbol: Optional[str] = None,
        tx_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            txs = list(self._load_data().get("transactions", []))

        if year is not None:
            year_prefix = str(int(year))
            txs = [t for t in txs if str(t.get("date") or "").startswith(year_prefix)]
        if start_date:
            txs = [t for t in txs if str(t.get("date") or "") >= str(start_date).strip()]
        if end_date:
            txs = [t for t in txs if str(t.get("date") or "") <= str(end_date).strip()]
        if symbol:
            sym = clean_symbol(symbol)
            txs = [t for t in txs if clean_symbol(t.get("symbol", "")) == sym]
        if tx_type and str(tx_type).strip().upper() not in ("", "ALL"):
            wanted = str(tx_type).strip().upper()
            txs = [t for t in txs if str(t.get("type") or "").upper() == wanted]

        txs.sort(key=lambda x: (str(x.get("date") or ""), str(x.get("created_at") or "")), reverse=True)
        return txs

    def get_summary(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        total_buys = 0.0
        total_sells = 0.0
        total_dividends = 0.0
        total_wht = 0.0
        total_commissions = 0.0
        net_cash_flow = 0.0
        by_type: Dict[str, int] = {}

        for tx in transactions:
            t_type = str(tx.get("type") or "OTHER").upper()
            by_type[t_type] = by_type.get(t_type, 0) + 1
            amt_chf = abs(float(tx.get("amount_chf") or 0.0))
            signed_amt_chf = float(tx.get("amount_chf") or 0.0)
            comm_chf = to_chf(abs(float(tx.get("commission") or 0.0)), tx.get("currency", "CHF"))
            total_commissions += comm_chf

            if t_type == "BUY":
                total_buys += amt_chf
                net_cash_flow -= amt_chf + comm_chf
            elif t_type == "SELL":
                total_sells += amt_chf
                net_cash_flow += amt_chf - comm_chf
            elif t_type == "DIVIDEND":
                total_dividends += amt_chf
                net_cash_flow += amt_chf
            elif t_type == "WITHHOLDING_TAX":
                total_wht += amt_chf
                net_cash_flow -= amt_chf
            elif t_type == "DEPOSIT":
                net_cash_flow += amt_chf
            elif t_type in ("WITHDRAWAL", "FEE"):
                net_cash_flow -= amt_chf
            else:
                net_cash_flow += signed_amt_chf

        return {
            "count": len(transactions),
            "total_buys_chf": round(total_buys, 2),
            "total_sells_chf": round(total_sells, 2),
            "total_dividends_chf": round(total_dividends, 2),
            "total_withholding_tax_chf": round(total_wht, 2),
            "total_commissions_chf": round(total_commissions, 2),
            "net_cash_flow_chf": round(net_cash_flow, 2),
            "by_type": by_type,
        }

    def _bulk_insert(self, candidates: List[Dict[str, Any]]) -> Dict[str, int]:
        imported = 0
        skipped = 0
        with self._lock:
            data = self._load_data()
            existing_ext_ids = {
                str(t.get("external_id")) for t in data["transactions"] if t.get("external_id")
            }
            for cand in candidates:
                ext_id = cand.get("external_id")
                if ext_id and ext_id in existing_ext_ids:
                    skipped += 1
                    continue
                data["transactions"].append(cand)
                if ext_id:
                    existing_ext_ids.add(ext_id)
                imported += 1

            data["transactions"].sort(key=lambda x: (str(x.get("date") or ""), str(x.get("created_at") or "")), reverse=True)
            if imported > 0 and not self._save_data(data):
                raise RuntimeError("Failed to persist imported transactions.")
            total = len(data["transactions"])
        return {"imported": imported, "skipped_duplicates": skipped, "total": total}

    def import_flex_xml(self, xml_content: str | bytes) -> Dict[str, int]:
        """Import <Trade> and <CashTransaction> records from an IBKR Flex Query XML."""
        xml_bytes = xml_content.encode("utf-8") if isinstance(xml_content, str) else xml_content
        root = ET.fromstring(xml_bytes)

        candidates: List[Dict[str, Any]] = []
        for elem in root.iter():
            tag = _local_tag(elem.tag)
            attrib = elem.attrib

            if tag == "Trade":
                raw_side = str(attrib.get("buySell") or "").strip().upper()
                tx_type = "BUY" if raw_side.startswith("B") else ("SELL" if raw_side.startswith("S") else "OTHER")
                symbol = clean_symbol(attrib.get("symbol", ""))
                currency = str(attrib.get("currency") or "CHF").strip().upper()
                date_raw = attrib.get("tradeDate") or attrib.get("dateTime") or attrib.get("reportDate") or ""
                try:
                    tx_date = _normalize_date(date_raw)
                    qty = abs(_safe_finite(attrib.get("quantity"), "quantity", 0.0))
                    price = abs(_safe_finite(attrib.get("tradePrice") or attrib.get("price"), "price", 0.0))
                    proceeds = abs(_safe_finite(attrib.get("proceeds"), "proceeds", 0.0))
                    comm = abs(_safe_finite(attrib.get("ibCommission") or attrib.get("commission"), "commission", 0.0))
                except ValueError:
                    continue
                amount = proceeds if proceeds > 0 else qty * price
                trade_ref = attrib.get("ibExecID") or attrib.get("tradeID") or attrib.get("execID")
                ext_id = (
                    f"flex_trade:{trade_ref}"
                    if trade_ref
                    else _deterministic_ext_id("flex_trade", tx_date, symbol, tx_type, qty, price, comm)
                )
                candidates.append(
                    self._build_record(
                        {
                            "external_id": ext_id,
                            "date": tx_date,
                            "symbol": symbol,
                            "type": tx_type,
                            "quantity": qty,
                            "price": price,
                            "amount": amount,
                            "commission": comm,
                            "currency": currency,
                            "source": "ibkr_flex",
                            "notes": str(attrib.get("description") or "").strip(),
                        }
                    )
                )

            elif tag == "CashTransaction":
                raw_type = str(attrib.get("type") or "").strip().lower()
                if "dividend" in raw_type or "payment in lieu" in raw_type:
                    tx_type = "DIVIDEND"
                elif "withholding tax" in raw_type:
                    tx_type = "WITHHOLDING_TAX"
                elif "deposit" in raw_type:
                    tx_type = "DEPOSIT"
                elif "withdrawal" in raw_type:
                    tx_type = "WITHDRAWAL"
                elif "fee" in raw_type or "commission" in raw_type:
                    tx_type = "FEE"
                else:
                    tx_type = "OTHER"

                symbol = clean_symbol(attrib.get("symbol", ""))
                currency = str(attrib.get("currency") or "CHF").strip().upper()
                date_raw = attrib.get("dateTime") or attrib.get("reportDate") or attrib.get("settleDate") or ""
                try:
                    tx_date = _normalize_date(date_raw)
                    amount_raw = _safe_finite(attrib.get("amount"), "amount", 0.0)
                except ValueError:
                    continue
                if tx_type == "WITHHOLDING_TAX":
                    amount = abs(amount_raw)
                elif tx_type in ("WITHDRAWAL", "FEE"):
                    amount = abs(amount_raw)
                elif tx_type == "DEPOSIT" and amount_raw < 0:
                    tx_type = "WITHDRAWAL"
                    amount = abs(amount_raw)
                else:
                    amount = amount_raw

                tx_ref = attrib.get("transactionID")
                ext_id = (
                    f"flex_cash:{tx_ref}"
                    if tx_ref
                    else _deterministic_ext_id("flex_cash", tx_date, symbol, tx_type, amount_raw, currency, attrib.get("description", ""))
                )
                candidates.append(
                    self._build_record(
                        {
                            "external_id": ext_id,
                            "date": tx_date,
                            "symbol": symbol,
                            "type": tx_type,
                            "quantity": 0.0,
                            "price": 0.0,
                            "amount": amount,
                            "commission": 0.0,
                            "currency": currency,
                            "source": "ibkr_flex",
                            "notes": str(attrib.get("description") or attrib.get("type") or "").strip(),
                        }
                    )
                )

        return self._bulk_insert(candidates)

    def sync_ibkr_executions(self, executions: List[Dict[str, Any]]) -> Dict[str, int]:
        """Import live IBKR executions, deduplicating by ibkr_exec:<exec_id>."""
        candidates: List[Dict[str, Any]] = []
        for ex in executions or []:
            if not isinstance(ex, dict):
                continue
            exec_id = str(ex.get("exec_id") or "").strip()
            symbol = clean_symbol(ex.get("symbol", ""))
            side = str(ex.get("side") or "OTHER").strip().upper()
            tx_type = side if side in ("BUY", "SELL") else "OTHER"
            currency = str(ex.get("currency") or "CHF").strip().upper()
            qty = abs(_safe_finite(ex.get("quantity"), "quantity", 0.0))
            price = abs(_safe_finite(ex.get("price"), "price", 0.0))
            comm = abs(_safe_finite(ex.get("commission"), "commission", 0.0))
            tx_date = _normalize_date(ex.get("date"))
            ext_id = (
                f"ibkr_exec:{exec_id}"
                if exec_id
                else _deterministic_ext_id("ibkr_exec", tx_date, symbol, tx_type, qty, price, comm)
            )
            candidates.append(
                self._build_record(
                    {
                        "external_id": ext_id,
                        "date": tx_date,
                        "symbol": symbol,
                        "type": tx_type,
                        "quantity": qty,
                        "price": price,
                        "amount": qty * price,
                        "commission": comm,
                        "currency": currency,
                        "source": "ibkr_live",
                        "notes": f"IBKR {ex.get('exchange', '')}".strip(),
                    }
                )
            )
        return self._bulk_insert(candidates)

    def format_for_print(self, transactions: List[Dict[str, Any]], summary: Dict[str, Any]) -> str:
        lines = [
            "=" * 88,
            "TRANSACTION & DIVIDEND LEDGER REPORT",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 88,
            f"Transactions:     {summary.get('count', 0)}",
            f"Total Buys:       CHF {summary.get('total_buys_chf', 0.0):,.2f}",
            f"Total Sells:      CHF {summary.get('total_sells_chf', 0.0):,.2f}",
            f"Dividends:        CHF {summary.get('total_dividends_chf', 0.0):,.2f}",
            f"Withholding Tax:  CHF {summary.get('total_withholding_tax_chf', 0.0):,.2f}",
            f"Commissions:      CHF {summary.get('total_commissions_chf', 0.0):,.2f}",
            "-" * 88,
            f"{'Date':<12}{'Type':<17}{'Symbol':<10}{'Qty':>10}{'Amount (CHF)':>15}{'Comm':>10}  Source",
            "-" * 88,
        ]
        for tx in transactions:
            lines.append(
                f"{tx.get('date', ''):<12}"
                f"{tx.get('type', ''):<17}"
                f"{(tx.get('symbol') or '-'):<10}"
                f"{float(tx.get('quantity') or 0):>10.4g}"
                f"{float(tx.get('amount_chf') or 0):>15,.2f}"
                f"{float(tx.get('commission') or 0):>10,.2f}  "
                f"{tx.get('source', '')}"
            )
        lines.append("=" * 88)
        return "\n".join(lines)


_transaction_ledger: Optional[TransactionLedgerManager] = None
_transaction_ledger_lock = threading.Lock()


def get_transaction_ledger() -> TransactionLedgerManager:
    global _transaction_ledger
    if _transaction_ledger is None:
        with _transaction_ledger_lock:
            if _transaction_ledger is None:
                _transaction_ledger = TransactionLedgerManager()
    return _transaction_ledger
