"""
Whole-Wallet Aggregation & Look-Through Engine
Combines IBKR live positions/cash with manual assets, separating Investable Wealth
from Ring-Fenced/Earmarked buckets (Emergency Fund, House Reserve, India Earmarked),
computing true Currency, Asset-Class, and Single-Company look-through exposure,
and tracking commission drag & life milestones.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from .manual_assets import _infer_lookthrough, _infer_purpose, manual_asset_manager
from .portfolio_schema import (
    CANONICAL_COMPANY_NAME,
    CHSPI_LOOKTHROUGH_SECTORS,
    CHSPI_LOOKTHROUGH_TOP_WEIGHTS,
    GLOBAL_ETF_LOOKTHROUGH,
    LOOKTHROUGH_PROFILES,
    convert_to_chf,
    normalize_portfolio_data,
    to_chf,
)
from .wealth_profile import get_wealth_profile_manager

logger = logging.getLogger(__name__)

_RING_FENCED_PURPOSES = {"emergency_fund", "house_reserve", "india_earmarked"}


def _months_until(date_str: str) -> Optional[int]:
    try:
        target = datetime.strptime(date_str, "%Y-%m-%d").date()
        today = date.today()
        return max(0, (target.year - today.year) * 12 + (target.month - today.month))
    except Exception:
        return None


def _add_weighted(bucket: Dict[str, float], key: str, value: float) -> None:
    if value <= 0:
        return
    bucket[key] = bucket.get(key, 0.0) + value


def _to_pct_dict(totals: Dict[str, float], denom: float) -> Dict[str, float]:
    if denom <= 0:
        return {}
    return {
        k: round((v / denom) * 100.0, 2)
        for k, v in sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
        if v > 0
    }


def get_whole_wallet_snapshot(
    portfolio_data: Optional[Dict[str, Any]],
    manual_assets: Optional[List[Dict[str, Any]]] = None,
    profile: Optional[Dict[str, Any]] = None,
    fx_rates: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Build complete whole-wallet view including look-through exposures & rules."""
    prof_mgr = get_wealth_profile_manager()
    prof = profile if profile is not None else prof_mgr.get_profile()
    assets = manual_assets if manual_assets is not None else manual_asset_manager.get_all_assets()
    norm = normalize_portfolio_data(portfolio_data, fx_rates=fx_rates)

    bucket_totals: Dict[str, float] = {}
    currency_totals: Dict[str, float] = {}
    asset_class_totals: Dict[str, float] = {}
    sector_totals: Dict[str, float] = {}
    direct_company_chf: Dict[str, float] = {}
    lookthrough_company_chf: Dict[str, float] = {}

    # 1. IBKR positions & cash
    ibkr_invested_chf = norm["total_value_chf"]
    ibkr_cash_chf = norm["total_cash_chf"]
    ibkr_total_chf = ibkr_invested_chf + ibkr_cash_chf
    _add_weighted(bucket_totals, "investable_wealth", ibkr_total_chf)
    _add_weighted(currency_totals, "CHF", ibkr_cash_chf)
    _add_weighted(asset_class_totals, "Cash", ibkr_cash_chf)

    for pos in norm["positions"]:
        mv = pos["market_value_chf"]
        if mv <= 0:
            continue
        sym = pos["symbol"].upper()

        if sym in GLOBAL_ETF_LOOKTHROUGH:
            lt_etf = GLOBAL_ETF_LOOKTHROUGH[sym]
            _add_weighted(asset_class_totals, "Equities", mv)
            for lccy, w in lt_etf.get("currencies", {}).items():
                _add_weighted(currency_totals, lccy, mv * w)
            for sec_name, w in lt_etf.get("sectors", {}).items():
                _add_weighted(sector_totals, sec_name, mv * w)
            continue

        _add_weighted(currency_totals, pos["currency"], mv)

        if pos["asset_class"] == "commodity" or sym == "ZGLD":
            _add_weighted(asset_class_totals, "Gold & Commodities", mv)
            _add_weighted(sector_totals, "Gold & Commodities", mv)
        else:
            _add_weighted(asset_class_totals, "Equities", mv)

        if sym == "CHSPI":
            # Look through CHSPI into top Swiss mega-caps & sectors
            for comp_sym, w in CHSPI_LOOKTHROUGH_TOP_WEIGHTS.items():
                comp_name = CANONICAL_COMPANY_NAME.get(comp_sym, comp_sym)
                _add_weighted(lookthrough_company_chf, comp_name, mv * w)
            for sec_name, w in CHSPI_LOOKTHROUGH_SECTORS.items():
                _add_weighted(sector_totals, sec_name, mv * w)
        else:
            comp_name = CANONICAL_COMPANY_NAME.get(sym, pos["corporate_name"])
            _add_weighted(direct_company_chf, comp_name, mv)
            _add_weighted(lookthrough_company_chf, comp_name, mv)
            _add_weighted(sector_totals, pos["sector"], mv)

    # 2. Manual assets (with look-through for VIAC Global 80 / UBS World 100)
    manual_total_chf = 0.0
    emergency_fund_chf = 0.0
    pillar_3a_assets_chf = 0.0
    education_fund_chf = 0.0
    ulip_assets_chf = 0.0
    india_earmarked_chf = 0.0
    house_reserve_chf = 0.0
    ring_fenced_chf = 0.0
    investable_manual_chf = 0.0
    has_gold_in_3a = False

    for asset in assets or []:
        if not isinstance(asset, dict):
            continue
        ccy = str(asset.get("currency") or "CHF").strip().upper()
        bal = float(asset.get("balance") or 0.0)
        val_chf, _ = convert_to_chf(bal, ccy, fx_rates=fx_rates)
        if val_chf <= 0:
            continue
        manual_total_chf += val_chf

        purpose = str(asset.get("purpose") or "").strip().lower()
        if not purpose:
            purpose = _infer_purpose(asset.get("category", ""), asset.get("region", ""))
        _add_weighted(bucket_totals, purpose, val_chf)

        if purpose in _RING_FENCED_PURPOSES:
            ring_fenced_chf += val_chf
        else:
            investable_manual_chf += val_chf

        if purpose == "emergency_fund":
            emergency_fund_chf += val_chf
        elif purpose == "pillar_3a":
            pillar_3a_assets_chf += val_chf
        elif purpose == "education_fund":
            education_fund_chf += val_chf
        elif purpose == "ulip_locked":
            ulip_assets_chf += val_chf
        elif purpose == "india_earmarked":
            india_earmarked_chf += val_chf
        elif purpose == "house_reserve":
            house_reserve_chf += val_chf

        lt_key = str(asset.get("lookthrough_profile") or "").strip().lower()
        if not lt_key:
            lt_key = _infer_lookthrough(
                asset.get("category", ""),
                asset.get("institution", ""),
                asset.get("name", ""),
            )
        lt = LOOKTHROUGH_PROFILES.get(lt_key)
        if lt:
            for ac, w in lt.get("asset_classes", {}).items():
                _add_weighted(asset_class_totals, ac, val_chf * w)
                if purpose == "pillar_3a" and ac == "Gold & Commodities" and val_chf * w > 0:
                    has_gold_in_3a = True
            if "currencies" in lt:
                for lccy, w in lt["currencies"].items():
                    _add_weighted(currency_totals, lccy, val_chf * w)
            else:
                _add_weighted(currency_totals, ccy, val_chf)
        else:
            _add_weighted(currency_totals, ccy, val_chf)
            fallback_ac = "Real Estate" if purpose == "illiquid_real_estate" else ("Cash" if purpose in ("emergency_fund", "house_reserve", "india_earmarked") else "Other")
            _add_weighted(asset_class_totals, fallback_ac, val_chf)

    total_net_worth_chf = ibkr_total_chf + manual_total_chf
    investable_wealth_chf = ibkr_total_chf + investable_manual_chf

    # 3. Single-company look-through vs IBKR invested portfolio
    rules = prof.get("execution_rules", {})
    max_stock_pct = float(rules.get("max_single_stock_pct", 15.0))
    lookthrough_companies: List[Dict[str, Any]] = []
    concentration_warnings: List[Dict[str, Any]] = []
    for comp_name, lt_chf in sorted(lookthrough_company_chf.items(), key=lambda kv: kv[1], reverse=True):
        dir_chf = direct_company_chf.get(comp_name, 0.0)
        dir_pct = (dir_chf / ibkr_invested_chf * 100.0) if ibkr_invested_chf > 0 else 0.0
        lt_pct = (lt_chf / ibkr_invested_chf * 100.0) if ibkr_invested_chf > 0 else 0.0
        over_cap = lt_pct > max_stock_pct
        row = {
            "company": comp_name,
            "direct_chf": round(dir_chf, 2),
            "direct_pct_ibkr": round(dir_pct, 2),
            "lookthrough_chf": round(lt_chf, 2),
            "lookthrough_pct_ibkr": round(lt_pct, 2),
            "exceeds_cap": over_cap,
        }
        lookthrough_companies.append(row)
        if over_cap:
            concentration_warnings.append(row)

    # 4. Pillar 3a YTD status
    pillar_3a_status = prof_mgr.get_pillar_3a_status()

    # 5. Commission efficiency analysis
    monthly_ibkr = float(prof.get("cashflow", {}).get("ibkr_monthly_contribution_chf", 500.0))
    flat_fee = float(rules.get("ibkr_flat_commission_chf", 5.0))
    max_fee_pct = float(rules.get("max_commission_pct", 0.5))
    min_ticket_chf = round(flat_fee / (max_fee_pct / 100.0), 2) if max_fee_pct > 0 else 1000.0
    monthly_fee_pct = round((flat_fee / monthly_ibkr) * 100.0, 2) if monthly_ibkr > 0 else 0.0
    commission_efficiency = {
        "flat_commission_chf": flat_fee,
        "monthly_contribution_chf": monthly_ibkr,
        "single_ticket_fee_pct": monthly_fee_pct,
        "split_two_ticket_fee_pct": round((flat_fee * 2.0 / monthly_ibkr) * 100.0, 2) if monthly_ibkr > 0 else 0.0,
        "max_target_fee_pct": max_fee_pct,
        "recommended_min_ticket_chf": min_ticket_chf,
        "below_efficiency_threshold": monthly_fee_pct > max_fee_pct,
    }

    # 6. Milestones
    ms_cfg = prof.get("milestones", {})
    ef_target = float(ms_cfg.get("emergency_fund", {}).get("target_chf", 30000.0))
    ef_pct = round(min(100.0, (emergency_fund_chf / ef_target) * 100.0), 1) if ef_target > 0 else 0.0

    ulip_cfg = ms_cfg.get("ulip_maturity", {})
    ulip_expected_chf = to_chf(float(ulip_cfg.get("expected_inr", 4070000.0)), "INR", fx_rates=fx_rates)
    ulip_months_left = _months_until(str(ulip_cfg.get("maturity_date", "2029-12-01")))

    edu_cfg = ms_cfg.get("son_education", {})
    edu_target = float(edu_cfg.get("target_chf", 100000.0))
    edu_pct = round(min(100.0, (education_fund_chf / edu_target) * 100.0), 1) if edu_target > 0 else 0.0

    ret_cfg = ms_cfg.get("retirement", {})
    ret_target = float(ret_cfg.get("target_chf", 500000.0))
    ret_current = ibkr_total_chf + pillar_3a_assets_chf
    ret_pct = round(min(100.0, (ret_current / ret_target) * 100.0), 1) if ret_target > 0 else 0.0

    return {
        "connected": norm["connected"],
        "totals": {
            "total_net_worth_chf": round(total_net_worth_chf, 2),
            "investable_wealth_chf": round(investable_wealth_chf, 2),
            "ring_fenced_chf": round(ring_fenced_chf, 2),
            "ibkr_total_chf": round(ibkr_total_chf, 2),
            "ibkr_invested_chf": round(ibkr_invested_chf, 2),
            "ibkr_cash_chf": round(ibkr_cash_chf, 2),
            "manual_total_chf": round(manual_total_chf, 2),
            "india_earmarked_chf": round(india_earmarked_chf, 2),
            "house_reserve_chf": round(house_reserve_chf, 2),
            "has_gold_in_3a": has_gold_in_3a,
        },
        "bucket_breakdown_chf": {k: round(v, 2) for k, v in bucket_totals.items()},
        "currency_exposure_pct": _to_pct_dict(currency_totals, total_net_worth_chf),
        "asset_class_exposure_pct": _to_pct_dict(asset_class_totals, total_net_worth_chf),
        "ibkr_lookthrough_sectors_pct": _to_pct_dict(sector_totals, ibkr_invested_chf),
        "lookthrough_companies": lookthrough_companies[:10],
        "concentration_warnings": concentration_warnings,
        "pillar_3a": pillar_3a_status,
        "commission_efficiency": commission_efficiency,
        "milestones": {
            "emergency_fund": {
                "title": ms_cfg.get("emergency_fund", {}).get("title", "Emergency Fund"),
                "current_chf": round(emergency_fund_chf, 2),
                "target_chf": ef_target,
                "pct": ef_pct,
                "is_ring_fenced_tracked": emergency_fund_chf > 0,
            },
            "son_education": {
                "title": edu_cfg.get("title", "Son's Higher Education"),
                "target_year": edu_cfg.get("target_year", 2041),
                "current_chf": round(education_fund_chf, 2),
                "target_chf": edu_target,
                "pct": edu_pct,
            },
            "ulip_maturity": {
                "title": ulip_cfg.get("title", "Kotak ULIP Maturity -> CHF"),
                "maturity_date": ulip_cfg.get("maturity_date", "2029-12-01"),
                "months_remaining": ulip_months_left,
                "tracked_value_chf": round(ulip_assets_chf, 2),
                "expected_value_chf_est": round(ulip_expected_chf, 2),
            },
            "retirement": {
                "title": ret_cfg.get("title", "Retirement Target"),
                "target_year": ret_cfg.get("target_year", 2055),
                "current_chf": round(ret_current, 2),
                "target_chf": ret_target,
                "pct": ret_pct,
            },
        },
        "profile_summary": {
            "age": prof.get("personal", {}).get("age", 36),
            "municipality": prof.get("personal", {}).get("municipality", "Bonstetten"),
            "canton": prof.get("personal", {}).get("canton", "ZH"),
            "ordinary_tax_assessment": prof.get("personal", {}).get("ordinary_tax_assessment", True),
            "retirement_location": prof.get("personal", {}).get("retirement_location", "open_ch_or_india"),
        },
    }
