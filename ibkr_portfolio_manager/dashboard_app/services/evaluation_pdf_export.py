"""
Evaluation PDF Export Service
Generates a professionally formatted PDF report containing the AI portfolio evaluation
and current portfolio summary. Safely escapes XML/HTML, handles string/None metrics,
uses Latin-1/ASCII markers for Helvetica compatibility, and wraps table cells cleanly.
"""

from __future__ import annotations

import io
import logging
import re
from datetime import datetime
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logger = logging.getLogger(__name__)

BRAND_DARK = colors.HexColor("#1a1a2e")
BRAND_PRIMARY = colors.HexColor("#0f3460")
BRAND_ACCENT = colors.HexColor("#16213e")
COLOR_SUCCESS = colors.HexColor("#198754")
COLOR_DANGER = colors.HexColor("#dc3545")
COLOR_WARNING = colors.HexColor("#fd7e14")
COLOR_MUTED = colors.HexColor("#6c757d")
COLOR_LIGHT_BG = colors.HexColor("#f8f9fa")
COLOR_WHITE = colors.white
COLOR_BLACK = colors.black


def _safe_num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class EvaluationPDFExporter:
    """Generates a PDF report for the portfolio evaluation."""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._register_custom_styles()

    def _register_custom_styles(self) -> None:
        self.styles.add(ParagraphStyle(
            name="ReportTitle",
            parent=self.styles["Title"],
            fontSize=22,
            leading=26,
            textColor=BRAND_DARK,
            spaceAfter=4,
            alignment=TA_LEFT,
            fontName="Helvetica-Bold",
        ))
        self.styles.add(ParagraphStyle(
            name="ReportSubtitle",
            parent=self.styles["Normal"],
            fontSize=10,
            textColor=COLOR_MUTED,
            spaceAfter=16,
            alignment=TA_LEFT,
        ))
        self.styles.add(ParagraphStyle(
            name="SectionHeading",
            parent=self.styles["Heading2"],
            fontSize=14,
            leading=18,
            textColor=BRAND_PRIMARY,
            spaceBefore=18,
            spaceAfter=8,
            fontName="Helvetica-Bold",
        ))
        self.styles.add(ParagraphStyle(
            name="SubHeading",
            parent=self.styles["Heading3"],
            fontSize=11,
            leading=14,
            textColor=BRAND_ACCENT,
            spaceBefore=12,
            spaceAfter=6,
            fontName="Helvetica-Bold",
        ))
        self.styles.add(ParagraphStyle(
            name="EvalBody",
            parent=self.styles["Normal"],
            fontSize=9.5,
            leading=14,
            textColor=COLOR_BLACK,
            spaceAfter=6,
            alignment=TA_JUSTIFY,
        ))
        self.styles.add(ParagraphStyle(
            name="BulletItem",
            parent=self.styles["Normal"],
            fontSize=9.5,
            leading=13,
            textColor=COLOR_BLACK,
            leftIndent=16,
            spaceAfter=3,
        ))
        self.styles.add(ParagraphStyle(
            name="QuoteText",
            parent=self.styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=BRAND_ACCENT,
            leftIndent=12,
            rightIndent=12,
            spaceBefore=6,
            spaceAfter=12,
            fontName="Helvetica-Oblique",
        ))
        self.styles.add(ParagraphStyle(
            name="FooterText",
            parent=self.styles["Normal"],
            fontSize=7.5,
            textColor=COLOR_MUTED,
            alignment=TA_CENTER,
            spaceBefore=16,
        ))
        self.styles.add(ParagraphStyle(
            name="TableHeader",
            parent=self.styles["Normal"],
            fontSize=8,
            textColor=COLOR_WHITE,
            fontName="Helvetica-Bold",
            alignment=TA_CENTER,
        ))
        self.styles.add(ParagraphStyle(
            name="TableCell",
            parent=self.styles["Normal"],
            fontSize=8,
            textColor=COLOR_BLACK,
            alignment=TA_RIGHT,
        ))
        self.styles.add(ParagraphStyle(
            name="TableCellLeft",
            parent=self.styles["Normal"],
            fontSize=8,
            textColor=COLOR_BLACK,
            alignment=TA_LEFT,
        ))

    def _safe_paragraph(self, raw_text: str, style_name: str, use_markdown: bool = False) -> Paragraph:
        """Build a ReportLab Paragraph, falling back to escaped plain text if markup fails."""
        style = self.styles[style_name]
        markup = self._process_inline_markdown(raw_text) if use_markdown else self._escape_html(raw_text)
        try:
            return Paragraph(markup, style)
        except Exception:
            return Paragraph(self._escape_html(raw_text), style)

    def generate_pdf(self, evaluation_data: Dict[str, Any], portfolio_data: Dict[str, Any]) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
            title="Portfolio Evaluation Report",
            author="IBKR Portfolio Dashboard",
        )

        eval_obj = evaluation_data.get("evaluation", evaluation_data) if isinstance(evaluation_data, dict) else {}
        model_used = str(evaluation_data.get("ai_model_used", "Unknown")) if isinstance(evaluation_data, dict) else "Unknown"
        portfolio_data = portfolio_data if isinstance(portfolio_data, dict) else {}

        elements: List[Any] = []
        elements.extend(self._build_header(eval_obj, model_used))
        elements.extend(self._build_portfolio_summary(portfolio_data))
        elements.extend(self._build_positions_table(portfolio_data))
        elements.extend(self._build_score_banner(eval_obj))
        elements.extend(self._build_executive_summary(eval_obj))
        elements.extend(self._build_strengths_weaknesses(eval_obj))
        elements.extend(self._build_detailed_analysis(eval_obj))
        elements.extend(self._build_strategic_outlook(eval_obj))
        elements.extend(self._build_footer())

        doc.build(elements)
        buffer.seek(0)
        return buffer

    def _build_header(self, eval_obj: Dict[str, Any], model_used: str) -> List[Any]:
        eval_date = self._escape_html(str(eval_obj.get("evaluation_date", datetime.now().strftime("%Y-%m-%d"))))
        risk_profile = self._escape_html(str(eval_obj.get("risk_profile", "N/A")))
        model_escaped = self._escape_html(model_used)
        subtitle = f"Generated: {eval_date}  |  Risk Profile: {risk_profile}  |  AI Model: {model_escaped}"
        return [
            Paragraph("Portfolio Evaluation Report", self.styles["ReportTitle"]),
            Paragraph(subtitle, self.styles["ReportSubtitle"]),
            HRFlowable(width="100%", thickness=1.5, color=BRAND_PRIMARY, spaceBefore=0, spaceAfter=12),
        ]

    def _build_portfolio_summary(self, portfolio_data: Dict[str, Any]) -> List[Any]:
        account = portfolio_data.get("account", {}) or {}
        total_value = _safe_num(account.get("total_value", 0))
        total_cash = _safe_num(account.get("total_cash", 0))
        unrealized_pnl = _safe_num(account.get("unrealized_pnl", 0))
        positions = portfolio_data.get("positions", []) or []

        invested = sum(_safe_num(p.get("Average Cost", 0)) * _safe_num(p.get("Position", 0)) for p in positions)
        data = [
            ["Total Portfolio Value (IBKR)", f"CHF {total_value:,.2f}"],
            ["Invested (Cost Basis)", f"CHF {invested:,.2f}"],
            ["Cash Available", f"CHF {total_cash:,.2f}"],
            ["Unrealized P&L", f"CHF {unrealized_pnl:,.2f}"],
            ["Number of Positions", str(len(positions))],
        ]

        table = Table(data, colWidths=[210, 210])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), COLOR_LIGHT_BG),
            ("TEXTCOLOR", (0, 0), (0, -1), BRAND_ACCENT),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [COLOR_WHITE, COLOR_LIGHT_BG]),
        ]))
        return [
            Paragraph("Portfolio Summary", self.styles["SectionHeading"]),
            table,
            Spacer(1, 12),
        ]

    def _build_positions_table(self, portfolio_data: Dict[str, Any]) -> List[Any]:
        positions = portfolio_data.get("positions", []) or []
        if not positions:
            return [Paragraph("<i>No positions available.</i>", self.styles["EvalBody"])]

        elements: List[Any] = [Paragraph("Current Holdings", self.styles["SectionHeading"])]
        header = [
            Paragraph(h, self.styles["TableHeader"])
            for h in ["Symbol", "Company Name", "Shares", "Avg Cost", "Mkt Price", "Market Value", "P&L"]
        ]
        rows: List[List[Any]] = [header]

        for pos in positions:
            symbol = str(pos.get("Symbol", "N/A"))
            company = str(pos.get("CorporateName", pos.get("Description", symbol)))
            ccy = str(pos.get("Currency", "CHF")).upper()
            shares = _safe_num(pos.get("Position", 0))
            avg_cost = _safe_num(pos.get("Average Cost", 0))
            mkt_price = _safe_num(pos.get("Market Price", 0))
            mkt_value = _safe_num(pos.get("Market Value", 0))
            pnl = _safe_num(pos.get("Unrealized PnL", 0))

            shares_str = str(int(shares)) if shares == int(shares) else f"{shares:.2f}"
            pnl_color = COLOR_SUCCESS.hexval() if pnl >= 0 else COLOR_DANGER.hexval()

            rows.append([
                Paragraph(self._escape_html(symbol), self.styles["TableCellLeft"]),
                Paragraph(self._escape_html(company), self.styles["TableCellLeft"]),
                Paragraph(shares_str, self.styles["TableCell"]),
                Paragraph(f"{self._escape_html(ccy)} {avg_cost:,.2f}", self.styles["TableCell"]),
                Paragraph(f"{self._escape_html(ccy)} {mkt_price:,.2f}", self.styles["TableCell"]),
                Paragraph(f"{self._escape_html(ccy)} {mkt_value:,.2f}", self.styles["TableCell"]),
                Paragraph(f'<font color="{pnl_color}">{self._escape_html(ccy)} {pnl:,.2f}</font>', self.styles["TableCell"]),
            ])

        table = Table(rows, colWidths=[45, 130, 42, 62, 62, 72, 72], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_PRIMARY),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [COLOR_WHITE, COLOR_LIGHT_BG]),
        ]))
        elements.extend([table, Spacer(1, 12)])
        return elements

    def _build_score_banner(self, eval_obj: Dict[str, Any]) -> List[Any]:
        score_num = _safe_num(eval_obj.get("overall_health_score", 0), 0.0)
        score_display = f"{int(round(score_num))} / 100"
        risk = self._escape_html(str(eval_obj.get("risk_profile", "N/A")))

        if score_num >= 80:
            score_color = COLOR_SUCCESS
        elif score_num >= 60:
            score_color = COLOR_WARNING
        else:
            score_color = COLOR_DANGER

        data = [
            ["Overall Health Score", "Risk Profile"],
            [score_display, Paragraph(f"<b>{risk}</b>", self.styles["TableCell"])],
        ]
        table = Table(data, colWidths=[220, 220])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), COLOR_WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9.5),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 1), (0, 1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 1), (0, 1), 16),
            ("TEXTCOLOR", (0, 1), (0, 1), score_color),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
            ("BACKGROUND", (0, 1), (-1, 1), COLOR_LIGHT_BG),
        ]))
        return [
            Paragraph("Health Assessment", self.styles["SectionHeading"]),
            table,
            Spacer(1, 12),
        ]

    def _build_executive_summary(self, eval_obj: Dict[str, Any]) -> List[Any]:
        summary = str(eval_obj.get("executive_summary") or "").strip()
        if not summary:
            return []
        return [
            Paragraph("Executive Summary", self.styles["SectionHeading"]),
            self._safe_paragraph(f'"{summary}"', "QuoteText", use_markdown=True),
        ]

    def _build_strengths_weaknesses(self, eval_obj: Dict[str, Any]) -> List[Any]:
        strengths = eval_obj.get("strengths") or []
        weaknesses = eval_obj.get("areas_for_improvement") or []
        elements: List[Any] = []

        if strengths:
            elements.append(Paragraph("[+] Strengths", self.styles["SectionHeading"]))
            for item in strengths:
                elements.append(self._safe_paragraph(f"- {item}", "BulletItem", use_markdown=True))
            elements.append(Spacer(1, 8))

        if weaknesses:
            elements.append(Paragraph("[!] Areas for Improvement", self.styles["SectionHeading"]))
            for item in weaknesses:
                elements.append(self._safe_paragraph(f"- {item}", "BulletItem", use_markdown=True))
            elements.append(Spacer(1, 8))

        return elements

    def _build_detailed_analysis(self, eval_obj: Dict[str, Any]) -> List[Any]:
        analysis = str(eval_obj.get("detailed_analysis") or "").strip()
        if not analysis:
            return []

        elements: List[Any] = [Paragraph("Detailed Analysis", self.styles["SectionHeading"])]
        current_paragraph: List[str] = []

        def _flush() -> None:
            if current_paragraph:
                elements.append(self._safe_paragraph(" ".join(current_paragraph), "EvalBody", use_markdown=True))
                current_paragraph.clear()

        for line in analysis.split("\n"):
            stripped = line.strip()
            if not stripped:
                _flush()
                continue

            heading_match = re.match(r"^(#{1,4})\s+(.*)", stripped)
            if heading_match:
                _flush()
                level = len(heading_match.group(1))
                heading_text = heading_match.group(2).strip()
                if level <= 2:
                    elements.append(self._safe_paragraph(heading_text, "SubHeading", use_markdown=False))
                else:
                    elements.append(self._safe_paragraph(f"**{heading_text}**", "EvalBody", use_markdown=True))
                continue

            bullet_match = re.match(r"^[-*]\s+(.*)", stripped)
            if bullet_match:
                _flush()
                elements.append(self._safe_paragraph(f"- {bullet_match.group(1).strip()}", "BulletItem", use_markdown=True))
                continue

            current_paragraph.append(stripped)

        _flush()
        elements.append(Spacer(1, 8))
        return elements

    def _build_strategic_outlook(self, eval_obj: Dict[str, Any]) -> List[Any]:
        outlook = str(eval_obj.get("strategic_outlook") or "").strip()
        if not outlook:
            return []
        return [
            Paragraph("Strategic Outlook", self.styles["SectionHeading"]),
            HRFlowable(width="100%", thickness=1, color=colors.HexColor("#e0e0e0"), spaceBefore=0, spaceAfter=8),
            self._safe_paragraph(outlook, "EvalBody", use_markdown=True),
            Spacer(1, 12),
        ]

    def _build_footer(self) -> List[Any]:
        disclaimer = (
            "This report is generated by the IBKR Portfolio Dashboard AI Advisor and is intended "
            "for informational purposes only. It does not constitute financial advice. "
            "Past performance is not indicative of future results. "
            f"Report generated on {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}."
        )
        return [
            HRFlowable(width="100%", thickness=0.5, color=COLOR_MUTED, spaceBefore=20, spaceAfter=8),
            Paragraph(disclaimer, self.styles["FooterText"]),
        ]

    @staticmethod
    def _escape_html(text: str) -> str:
        if not text:
            return ""
        return (
            str(text)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    @staticmethod
    def _process_inline_markdown(text: str) -> str:
        escaped = EvaluationPDFExporter._escape_html(text)
        # Bold: **text** (avoid _snake_case_ corruption)
        escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
        # Italic: *text* (require non-whitespace inner boundaries)
        escaped = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", escaped)
        return escaped


_exporter_instance = None


def get_evaluation_pdf_exporter() -> EvaluationPDFExporter:
    global _exporter_instance
    if _exporter_instance is None:
        _exporter_instance = EvaluationPDFExporter()
    return _exporter_instance
