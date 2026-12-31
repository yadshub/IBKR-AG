"""
Swiss Tax & Export Integration Module
Handles exports for Swiss tax reporting (DA-1 draft), consolidated wealth statement,
performance reports, and goal progress summaries with accurate CHF currency handling.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import xml.etree.ElementTree as ET
import pandas as pd

from .portfolio_schema import COUNTRY_BY_CURRENCY, clean_symbol, get_estv_fx_rates, get_security_info, to_chf
from .storage import DATA_DIR, EXPORTS_DIR, load_json, save_json_atomic
from .wealth_profile import get_wealth_profile_manager

logger = logging.getLogger(__name__)


def _sanitize_filename(filename: str) -> str:
    """Strip directory components so exports cannot traverse outside EXPORTS_DIR."""
    name = Path(str(filename)).name
    if not name or name in (".", ".."):
        raise ValueError(f"Invalid export filename: {filename!r}")
    return name


class SwissTaxExporter:
    """Handle export functionality for Swiss tax reporting and performance analysis."""

    def __init__(self, export_dir: Optional[Path] = None):
        self.export_dir = (Path(export_dir) if export_dir is not None else EXPORTS_DIR).resolve()
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def _tax_flex_file(self, year: int) -> Path:
        return DATA_DIR / f"tax_flex_{int(year)}.json"

    def import_flex_tax_xml(self, xml_content: str | bytes, year: Optional[int] = None) -> Dict[str, Any]:
        """Parse IBKR Flex Query XML for annual dividends, withholding tax, and real ISINs."""
        if isinstance(xml_content, str):
            xml_bytes = xml_content.encode("utf-8")
        else:
            xml_bytes = xml_content
        root = ET.fromstring(xml_bytes)

        dividends_by_symbol: Dict[str, float] = {}
        withholding_by_symbol: Dict[str, float] = {}
        isin_by_symbol: Dict[str, str] = {}
        detected_year: Optional[int] = None

        for elem in root.iter():
            tag = elem.tag.split("}", 1)[-1] if "}" in elem.tag else elem.tag
            attrib = elem.attrib
            if tag == "OpenPosition":
                sym = clean_symbol(attrib.get("symbol", ""))
                isin = str(attrib.get("isin") or "").strip()
                if sym and isin:
                    isin_by_symbol[sym] = isin
            elif tag == "CashTransaction":
                tx_type = str(attrib.get("type") or "").strip().lower()
                sym = clean_symbol(attrib.get("symbol", ""))
                ccy = str(attrib.get("currency") or "CHF").upper()
                amt_raw = attrib.get("amount", "0")
                date_str = str(attrib.get("dateTime") or attrib.get("reportDate") or "")
                if date_str[:4].isdigit() and detected_year is None:
                    detected_year = int(date_str[:4])
                try:
                    amt_local = float(str(amt_raw).replace(",", ""))
                except ValueError:
                    continue
                target_year = year or detected_year or datetime.now().year
                if date_str[:4].isdigit() and int(date_str[:4]) != target_year:
                    continue
                fx = get_estv_fx_rates(target_year)
                amt_chf = to_chf(amt_local, ccy, fx)
                if not sym:
                    continue
                if "dividend" in tx_type or "payment in lieu" in tx_type:
                    dividends_by_symbol[sym] = round(dividends_by_symbol.get(sym, 0.0) + amt_chf, 2)
                elif "withholding tax" in tx_type:
                    withholding_by_symbol[sym] = round(withholding_by_symbol.get(sym, 0.0) + abs(amt_chf), 2)

        final_year = int(year or detected_year or datetime.now().year)
        payload = {
            "tax_year": final_year,
            "imported_at": datetime.now().isoformat(),
            "isin_by_symbol": isin_by_symbol,
            "dividends_chf_by_symbol": dividends_by_symbol,
            "withholding_tax_chf_by_symbol": withholding_by_symbol,
        }
        if not save_json_atomic(self._tax_flex_file(final_year), payload):
            raise RuntimeError(f"Failed to persist Flex tax data for {final_year}.")
        return payload

    def _load_flex_tax_data(self, year: int) -> Dict[str, Any]:
        path = self._tax_flex_file(year)
        if not path.exists():
            return {}
        data = load_json(path, dict)
        return data if isinstance(data, dict) else {}

    def generate_da1_report(
        self,
        positions: List[Dict[str, Any]],
        account_info: Dict[str, Any],
        year: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Generate Swiss DA-1 draft data for FOREIGN securities only.

        Automatically merges imported IBKR Flex Query tax XML data (dividends,
        withholding tax, and real ISINs) when available for ``year``.
        """
        if year is None:
            year = datetime.now().year

        logger.info("Generating DA-1 draft report for year %s", year)
        fx_rates = get_estv_fx_rates(year)
        flex = self._load_flex_tax_data(year)
        isin_map = flex.get("isin_by_symbol", {})
        div_map = flex.get("dividends_chf_by_symbol", {})
        wht_map = flex.get("withholding_tax_chf_by_symbol", {})

        da1_data: Dict[str, Any] = {
            "tax_year": year,
            "report_date": datetime.now().strftime("%Y-%m-%d"),
            "account_holder": account_info.get("account_id", "Unknown"),
            "fx_rates_used": fx_rates,
            "flex_data_imported": bool(flex),
            "positions": [],
            "domestic_positions_excluded": [],
            "notes": [
                f"FX reference table: ESTV year-end {year} reference rates (verify official ESTV list before filing).",
                "Domestic Swiss securities belong on Wertschriftenverzeichnis (35% Verrechnungssteuer), not DA-1.",
            ],
            "totals": {
                "total_securities_value_chf": 0.0,
                "total_dividends_chf": 0.0 if flex else None,
                "total_withholding_tax_chf": 0.0 if flex else None,
                "total_interest_chf": 0.0,
                "total_capital_gains_chf": 0.0,
            },
        }
        if not flex:
            da1_data["notes"].append(
                "No Flex Query tax XML imported for this year yet. Upload one via Reports -> Import Flex Tax XML to populate real dividends, withholding, and ISINs."
            )

        for pos in positions or []:
            symbol = str(pos.get("Symbol") or pos.get("symbol") or "Unknown")
            base_sym = clean_symbol(symbol)
            currency = str(pos.get("Currency") or pos.get("currency") or "CHF").strip().upper()
            sec_info = get_security_info(base_sym, currency)
            corporate_name = str(pos.get("CorporateName") or pos.get("Description") or sec_info.get("name") or symbol)
            shares = float(pos.get("Position") or 0.0)
            market_price = float(pos.get("Market Price") or 0.0)
            market_value = float(pos.get("Market Value") or 0.0)
            avg_cost = float(pos.get("Average Cost") or 0.0)
            unrealized_pnl = float(pos.get("Unrealized PnL") or 0.0)

            market_value_chf = to_chf(market_value, currency, fx_rates)
            cost_basis_local = shares * avg_cost
            cost_basis_chf = to_chf(cost_basis_local, currency, fx_rates)
            unrealized_pnl_chf = to_chf(unrealized_pnl, currency, fx_rates)
            isin = str(pos.get("isin") or pos.get("ISIN") or isin_map.get(base_sym) or "N/A")
            country = sec_info.get("country") or COUNTRY_BY_CURRENCY.get(currency, "UNKNOWN")
            name_display = f"{symbol} - {corporate_name}" if symbol.upper() != corporate_name.upper() else corporate_name

            div_chf = div_map.get(base_sym) if flex else None
            wht_chf = wht_map.get(base_sym) if flex else None

            entry = {
                "security_name": name_display,
                "symbol": base_sym,
                "isin": isin,
                "quantity": shares,
                "currency": currency,
                "price_original": round(market_price, 4),
                "value_original": round(market_value, 2),
                "value_chf": round(market_value_chf, 2),
                "cost_basis_original": round(cost_basis_local, 2),
                "cost_basis_chf": round(cost_basis_chf, 2),
                "unrealized_gain_original": round(unrealized_pnl, 2),
                "unrealized_gain_chf": round(unrealized_pnl_chf, 2),
                "country_of_issue": country,
                "dividends_chf": div_chf,
                "withholding_tax_chf": wht_chf,
            }

            if sec_info.get("is_swiss"):
                da1_data["domestic_positions_excluded"].append(entry)
            else:
                da1_data["positions"].append(entry)
                da1_data["totals"]["total_securities_value_chf"] += market_value_chf
                if flex:
                    da1_data["totals"]["total_dividends_chf"] = round(
                        (da1_data["totals"]["total_dividends_chf"] or 0.0) + (div_chf or 0.0), 2
                    )
                    da1_data["totals"]["total_withholding_tax_chf"] = round(
                        (da1_data["totals"]["total_withholding_tax_chf"] or 0.0) + (wht_chf or 0.0), 2
                    )

        da1_data["totals"]["total_securities_value_chf"] = round(
            da1_data["totals"]["total_securities_value_chf"], 2
        )
        return da1_data

    def generate_performance_report(
        self,
        positions: List[Dict[str, Any]],
        account_info: Dict[str, Any],
        period: str = "SNAPSHOT",
    ) -> Dict[str, Any]:
        """Generate portfolio snapshot performance report in CHF."""
        logger.info("Generating performance report for period: %s", period)

        total_cash_chf = float(account_info.get("total_cash") or 0.0)
        position_details: List[Dict[str, Any]] = []
        total_value_chf = 0.0
        total_invested_chf = 0.0
        total_unrealized_pnl_chf = 0.0

        for pos in positions or []:
            symbol = str(pos.get("Symbol") or "")
            currency = str(pos.get("Currency") or "CHF").upper()
            shares = float(pos.get("Position") or 0.0)
            avg_cost = float(pos.get("Average Cost") or 0.0)
            market_value = float(pos.get("Market Value") or 0.0)
            unrealized_pnl = float(pos.get("Unrealized PnL") or 0.0)

            mv_chf = to_chf(market_value, currency)
            cost_chf = to_chf(shares * avg_cost, currency)
            pnl_chf = to_chf(unrealized_pnl, currency)
            total_value_chf += mv_chf
            total_invested_chf += cost_chf
            total_unrealized_pnl_chf += pnl_chf

            pos_return = ((mv_chf - cost_chf) / cost_chf * 100.0) if cost_chf > 0 else 0.0
            position_details.append({
                "symbol": symbol,
                "currency": currency,
                "shares": shares,
                "avg_cost": round(avg_cost, 4),
                "current_price": round(float(pos.get("Market Price") or 0.0), 4),
                "market_value": round(mv_chf, 2),
                "cost_basis": round(cost_chf, 2),
                "unrealized_pnl": round(pnl_chf, 2),
                "return_pct": round(pos_return, 2),
                "portfolio_weight": 0.0,
            })

        if total_value_chf > 0:
            for item in position_details:
                item["portfolio_weight"] = round((item["market_value"] / total_value_chf) * 100.0, 2)

        position_details.sort(key=lambda x: x["market_value"], reverse=True)
        total_return_pct = (
            ((total_value_chf - total_invested_chf) / total_invested_chf * 100.0)
            if total_invested_chf > 0
            else 0.0
        )

        return {
            "report_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "period": period,
            "note": "Computed from current IBKR snapshot unrealized P&L (CHF converted).",
            "account_summary": {
                "account_id": account_info.get("account_id", "Unknown"),
                "total_value": round(total_value_chf, 2),
                "total_cash": round(total_cash_chf, 2),
                "invested_capital": round(total_invested_chf, 2),
                "unrealized_pnl": round(total_unrealized_pnl_chf, 2),
                "total_return_pct": round(total_return_pct, 2),
                "positions_count": len(position_details),
            },
            "positions": position_details,
            "statistics": {
                "largest_position": position_details[0]["symbol"] if position_details else None,
                "best_performer": max(position_details, key=lambda x: x["return_pct"])["symbol"] if position_details else None,
                "worst_performer": min(position_details, key=lambda x: x["return_pct"])["symbol"] if position_details else None,
                "avg_position_return": (
                    round(sum(p["return_pct"] for p in position_details) / len(position_details), 2)
                    if position_details
                    else 0.0
                ),
            },
        }

    def generate_goal_progress_report(self, goals_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate goal progress summary report using live computed goals data."""
        logger.info("Generating goal progress report")

        report: Dict[str, Any] = {
            "report_date": datetime.now().strftime("%Y-%m-%d"),
            "user_profile": goals_data.get("user_profile", {}),
            "goals_summary": [],
            "overall_progress": {
                "total_goals": 0,
                "completed_goals": 0,
                "in_progress_goals": 0,
                "total_target": 0.0,
                "total_current": 0.0,
                "overall_completion_pct": 0.0,
            },
        }

        monthly_total = float(goals_data.get("monthly_breakdown", {}).get("total_investment") or 0.0)
        for goal_key, goal in (goals_data.get("goals") or {}).items():
            if not isinstance(goal, dict) or not goal.get("enabled", True):
                continue

            target = float(goal.get("target") or 0.0)
            current = float(goal.get("current", goal.get("current_allocation", 0.0)) or 0.0)
            monthly = float(goal.get("monthly_allocation", monthly_total) or 0.0)
            progress_pct = float(
                goal.get("progress_pct", goal.get("progress", (current / target * 100.0) if target > 0 else 0.0))
            )
            remaining = max(0.0, target - current)
            months_to_goal = goal.get("months_to_goal")
            if months_to_goal is None and monthly > 0 and remaining > 0:
                months_to_goal = round(remaining / monthly, 1)

            report["goals_summary"].append({
                "goal_key": goal_key,
                "title": goal.get("title", goal_key),
                "target": round(target, 2),
                "current": round(current, 2),
                "monthly_allocation": round(monthly, 2),
                "progress_pct": round(progress_pct, 2),
                "remaining": round(remaining, 2),
                "months_to_goal": months_to_goal if months_to_goal is not None else "N/A",
                "status": "Completed" if progress_pct >= 100.0 else "In Progress",
            })
            report["overall_progress"]["total_goals"] += 1
            report["overall_progress"]["total_target"] += target
            report["overall_progress"]["total_current"] += current
            if progress_pct >= 100.0:
                report["overall_progress"]["completed_goals"] += 1
            else:
                report["overall_progress"]["in_progress_goals"] += 1

        total_target = report["overall_progress"]["total_target"]
        total_current = report["overall_progress"]["total_current"]
        report["overall_progress"]["total_target"] = round(total_target, 2)
        report["overall_progress"]["total_current"] = round(total_current, 2)
        report["overall_progress"]["overall_completion_pct"] = round(
            (total_current / total_target * 100.0) if total_target > 0 else 0.0, 2
        )
        return report

    def export_to_csv(self, data: pd.DataFrame, filename: str) -> str:
        safe_name = _sanitize_filename(filename)
        filepath = self.export_dir / safe_name
        data.to_csv(filepath, index=False, encoding="utf-8")
        logger.info("Exported CSV to %s", filepath)
        return str(filepath)

    def export_to_excel(self, data_dict: Dict[str, pd.DataFrame], filename: str) -> str:
        safe_name = _sanitize_filename(filename)
        filepath = self.export_dir / safe_name
        with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
            for sheet_name, df in data_dict.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        logger.info("Exported Excel to %s", filepath)
        return str(filepath)

    def format_da1_for_print(self, da1_data: Dict[str, Any]) -> str:
        lines = [
            "=" * 80,
            "SWISS TAX DECLARATION - DA-1 DRAFT REPORT",
            "Declaration of Foreign Securities (withholding tax reclaim)",
            "=" * 80,
            f"\nTax Year: {da1_data['tax_year']}",
            f"Report Date: {da1_data['report_date']}",
            f"Account Holder: {da1_data['account_holder']}",
            f"Flex Tax XML Imported: {'Yes' if da1_data.get('flex_data_imported') else 'No'}",
            "\n" + "-" * 80,
            "FOREIGN SECURITIES HOLDINGS (DA-1 ELIGIBLE)",
            "-" * 80,
        ]

        if not da1_data["positions"]:
            lines.append("  No foreign securities held.")
        else:
            for i, pos in enumerate(da1_data["positions"], 1):
                ccy = pos["currency"]
                lines.append(f"\n{i}. {pos['security_name']}")
                lines.append(f"   ISIN: {pos['isin']}   Country: {pos['country_of_issue']}")
                lines.append(f"   Quantity: {pos['quantity']}")
                lines.append(f"   Value: {ccy} {pos['value_original']:,.2f} / CHF {pos['value_chf']:,.2f}")
                lines.append(f"   Cost Basis: {ccy} {pos['cost_basis_original']:,.2f} / CHF {pos['cost_basis_chf']:,.2f}")
                lines.append(f"   Unrealized Gain/Loss: {ccy} {pos['unrealized_gain_original']:,.2f} / CHF {pos['unrealized_gain_chf']:,.2f}")
                if pos.get("dividends_chf") is not None or pos.get("withholding_tax_chf") is not None:
                    lines.append(
                        f"   Dividends: CHF {(pos.get('dividends_chf') or 0.0):,.2f}   Withholding Tax: CHF {(pos.get('withholding_tax_chf') or 0.0):,.2f}"
                    )

        excluded = da1_data.get("domestic_positions_excluded", [])
        if excluded:
            lines.append("\n" + "-" * 80)
            lines.append(f"DOMESTIC SWISS HOLDINGS EXCLUDED FROM DA-1 ({len(excluded)} positions)")
            lines.append("Declare under Wertschriftenverzeichnis (35% Verrechnungssteuer).")
            lines.append("-" * 80)
            for pos in excluded:
                lines.append(f"  - {pos['security_name']}: CHF {pos['value_chf']:,.2f}")

        lines.extend([
            "\n" + "=" * 80,
            f"Total Foreign Securities (DA-1): CHF {da1_data['totals']['total_securities_value_chf']:,.2f}",
        ])
        if da1_data.get("flex_data_imported"):
            lines.extend([
                f"Total Foreign Dividends (DA-1): CHF {(da1_data['totals'].get('total_dividends_chf') or 0.0):,.2f}",
                f"Total Foreign Withholding Tax (DA-1): CHF {(da1_data['totals'].get('total_withholding_tax_chf') or 0.0):,.2f}",
            ])
        lines.extend([
            "=" * 80,
            "NOTE: Draft only. Use official ESTV year-end FX rates and import IBKR dividend",
            "and withholding statements before filing.",
            "=" * 80,
        ])
        return "\n".join(lines)

    def generate_wealth_statement(
        self,
        positions: List[Dict[str, Any]],
        manual_assets: List[Dict[str, Any]],
        account_info: Dict[str, Any],
        year: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Generate Consolidated Wealth Statement in CHF.

        IBKR ``account_info['total_cash']`` is already denominated in CHF (per ``ibkr_connector.py``)
        unless ``cash_currency`` explicitly specifies otherwise.
        """
        if year is None:
            year = datetime.now().year

        logger.info("Generating Wealth Statement for %s", year)
        statement_data: Dict[str, Any] = {
            "tax_year": year,
            "report_date": datetime.now().strftime("%Y-%m-%d"),
            "account_holder": account_info.get("account_id", "Unknown"),
            "assets": {
                "securities": [],
                "bank_accounts": [],
                "real_estate": [],
                "other": [],
            },
            "summary": {
                "total_net_wealth_chf": 0.0,
                "total_securities_chf": 0.0,
                "total_bank_chf": 0.0,
                "total_real_estate_chf": 0.0,
                "total_other_chf": 0.0,
            },
        }

        # 1. IBKR Securities
        for pos in positions or []:
            symbol = str(pos.get("Symbol") or "Unknown")
            corporate_name = str(pos.get("CorporateName") or pos.get("Description") or symbol)
            market_value = float(pos.get("Market Value") or 0.0)
            currency = str(pos.get("Currency") or "CHF").upper()
            market_value_chf = to_chf(market_value, currency)
            name_display = f"{symbol} - {corporate_name}" if symbol.upper() != corporate_name.upper() else corporate_name

            statement_data["assets"]["securities"].append({
                "description": f"IBKR: {name_display}",
                "isin": str(pos.get("isin") or pos.get("ISIN") or "N/A"),
                "quantity": pos.get("Position", 0),
                "value_original": round(market_value, 2),
                "currency": currency,
                "value_chf": round(market_value_chf, 2),
                "type": "Security",
            })
            statement_data["summary"]["total_securities_chf"] += market_value_chf

        # 2. IBKR Cash (already CHF from ibkr_connector.py!)
        ibkr_cash = float(account_info.get("total_cash") or 0.0)
        cash_currency = str(account_info.get("currency") or account_info.get("cash_currency") or "CHF").upper()
        ibkr_cash_chf = to_chf(ibkr_cash, cash_currency)
        statement_data["assets"]["bank_accounts"].append({
            "description": f"IBKR Cash Balance ({account_info.get('account_id', 'IBKR')})",
            "value_original": round(ibkr_cash, 2),
            "currency": cash_currency,
            "value_chf": round(ibkr_cash_chf, 2),
            "type": "Cash",
        })
        statement_data["summary"]["total_bank_chf"] += ibkr_cash_chf

        # 3. Manual Assets
        pillar_3a_exempt_chf = 0.0
        for asset in manual_assets or []:
            currency = str(asset.get("currency") or "CHF").upper()
            balance = float(asset.get("balance") or 0.0)
            value_chf = to_chf(balance, currency)
            category = str(asset.get("category") or "other").lower()
            purpose = str(asset.get("purpose") or "").lower()
            is_pillar_3a = category == "pension_pillar_3a" or purpose == "pillar_3a"
            if is_pillar_3a:
                pillar_3a_exempt_chf += value_chf
            entry = {
                "description": f"{asset.get('institution', '')} - {asset.get('name', '')}",
                "value_original": round(balance, 2),
                "currency": currency,
                "value_chf": round(value_chf, 2),
                "type": "Pillar 3a (Wealth-Tax Exempt)" if is_pillar_3a else asset.get("category", "Other"),
            }
            if category in ("cash", "bank"):
                statement_data["assets"]["bank_accounts"].append(entry)
                statement_data["summary"]["total_bank_chf"] += value_chf
            elif category in ("real_estate", "property"):
                statement_data["assets"]["real_estate"].append(entry)
                statement_data["summary"]["total_real_estate_chf"] += value_chf
            elif category in ("securities", "investment"):
                statement_data["assets"]["securities"].append(entry)
                statement_data["summary"]["total_securities_chf"] += value_chf
            else:
                statement_data["assets"]["other"].append(entry)
                statement_data["summary"]["total_other_chf"] += value_chf

        total_net_wealth_chf = (
            statement_data["summary"]["total_securities_chf"]
            + statement_data["summary"]["total_bank_chf"]
            + statement_data["summary"]["total_real_estate_chf"]
            + statement_data["summary"]["total_other_chf"]
        )
        statement_data["summary"]["total_net_wealth_chf"] = total_net_wealth_chf
        statement_data["summary"]["pillar_3a_exempt_chf"] = pillar_3a_exempt_chf
        statement_data["summary"]["taxable_net_wealth_chf"] = max(0.0, total_net_wealth_chf - pillar_3a_exempt_chf)
        for key in statement_data["summary"]:
            statement_data["summary"][key] = round(statement_data["summary"][key], 2)

        # ZH Ordinary Tax Summary (Pillar 3a deduction + Flex withholding totals if imported)
        p3a = get_wealth_profile_manager().get_pillar_3a_status(year)
        flex = self._load_flex_tax_data(year)
        wht_map = flex.get("withholding_tax_chf_by_symbol", {})
        swiss_vst_reclaim = 0.0
        da1_credit = 0.0
        for sym, wht_val in wht_map.items():
            if get_security_info(sym).get("is_swiss"):
                swiss_vst_reclaim += float(wht_val or 0.0)
            else:
                da1_credit += float(wht_val or 0.0)

        statement_data["zh_ordinary_tax_summary"] = {
            "tax_year": year,
            "pillar_3a_deduction_chf": min(p3a["total_contributed_chf"], p3a["annual_limit_chf"]),
            "pillar_3a_by_provider": p3a["by_provider"],
            "pillar_3a_max_limit_chf": p3a["annual_limit_chf"],
            "estimated_3a_tax_savings_chf": p3a["estimated_tax_savings_chf"],
            "swiss_verrechnungssteuer_reclaimable_chf": round(swiss_vst_reclaim, 2) if flex else None,
            "da1_foreign_withholding_credit_chf": round(da1_credit, 2) if flex else None,
            "flex_data_imported": bool(flex),
        }

        return statement_data

    def format_wealth_statement_for_print(self, data: Dict[str, Any]) -> str:
        lines = [
            "=" * 80,
            "GLOBAL WEALTH STATEMENT - SWISS TAX REPORT",
            f"Tax Year: {data['tax_year']}",
            f"Date: {data['report_date']}",
            "=" * 80,
            "",
            "A. BANKABLE ASSETS (Cash & Accounts)",
            "-" * 80,
        ]
        for asset in data["assets"]["bank_accounts"]:
            lines.append(f"{asset['description']:<50} CHF {asset['value_chf']:>15,.2f}")
        lines.append("-" * 80)
        lines.append(f"Total Bankable Assets:{' ' * 28} CHF {data['summary']['total_bank_chf']:>15,.2f}")
        lines.append("")

        lines.append("B. SECURITIES (Shares, Funds, Bonds)")
        lines.append("-" * 80)
        for asset in data["assets"]["securities"]:
            lines.append(f"{asset['description']:<50} CHF {asset['value_chf']:>15,.2f}")
        lines.append("-" * 80)
        lines.append(f"Total Securities:{' ' * 33} CHF {data['summary']['total_securities_chf']:>15,.2f}")
        lines.append("")

        if data["assets"]["real_estate"]:
            lines.append("C. REAL ESTATE")
            lines.append("-" * 80)
            for asset in data["assets"]["real_estate"]:
                lines.append(f"{asset['description']:<50} CHF {asset['value_chf']:>15,.2f}")
            lines.append("-" * 80)
            lines.append(f"Total Real Estate:{' ' * 32} CHF {data['summary']['total_real_estate_chf']:>15,.2f}")
            lines.append("")

        if data["assets"]["other"]:
            lines.append("D. OTHER ASSETS")
            lines.append("-" * 80)
            for asset in data["assets"]["other"]:
                lines.append(f"{asset['description']:<50} CHF {asset['value_chf']:>15,.2f}")
            lines.append("-" * 80)
            lines.append(f"Total Other Assets:{' ' * 31} CHF {data['summary']['total_other_chf']:>15,.2f}")
            lines.append("")

        lines.extend([
            "=" * 80,
            f"TOTAL NET WEALTH (Worldwide):{' ' * 21} CHF {data['summary']['total_net_wealth_chf']:>15,.2f}",
        ])
        pillar_3a_exempt = float(data["summary"].get("pillar_3a_exempt_chf") or 0.0)
        if pillar_3a_exempt > 0:
            lines.append(
                f"Less Pillar 3a (Wealth-Tax Exempt):{' ' * 15} CHF {pillar_3a_exempt:>15,.2f}"
            )
            lines.append(
                f"Taxable Net Wealth (excl. Pillar 3a):{' ' * 13} CHF {data['summary'].get('taxable_net_wealth_chf', data['summary']['total_net_wealth_chf'] - pillar_3a_exempt):>15,.2f}"
            )
        lines.append("=" * 80)

        zh = data.get("zh_ordinary_tax_summary")
        if isinstance(zh, dict) and zh:
            lines.extend([
                "",
                "E. ZURICH ORDINARY TAX SUMMARY",
                "-" * 80,
                f"Pillar 3a Deduction:{' ' * 30} CHF {zh.get('pillar_3a_deduction_chf', 0.0):>15,.2f} / CHF {zh.get('pillar_3a_max_limit_chf', 0.0):,.2f}",
            ])
            for provider, amt in (zh.get("pillar_3a_by_provider") or {}).items():
                lines.append(f"  - {provider:<46} CHF {float(amt or 0.0):>15,.2f}")
            lines.append(
                f"Estimated ZH Tax Savings:{' ' * 25} CHF {zh.get('estimated_3a_tax_savings_chf', 0.0):>15,.2f}"
            )
            flex_imported = bool(zh.get("flex_data_imported"))
            lines.append(f"Flex Tax XML Imported: {'Yes' if flex_imported else 'No'}")
            if flex_imported:
                lines.append(
                    f"Swiss Verrechnungssteuer Reclaimable (35%):{' ' * 7} CHF {float(zh.get('swiss_verrechnungssteuer_reclaimable_chf') or 0.0):>15,.2f}"
                )
                lines.append(
                    f"DA-1 Foreign Withholding Credit:{' ' * 18} CHF {float(zh.get('da1_foreign_withholding_credit_chf') or 0.0):>15,.2f}"
                )
            lines.append("=" * 80)

        return "\n".join(lines)


_swiss_tax_exporter: Optional[SwissTaxExporter] = None


def get_swiss_tax_exporter() -> SwissTaxExporter:
    global _swiss_tax_exporter
    if _swiss_tax_exporter is None:
        _swiss_tax_exporter = SwissTaxExporter()
    return _swiss_tax_exporter
