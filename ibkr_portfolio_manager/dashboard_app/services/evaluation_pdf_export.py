"""
Evaluation PDF Export Service
Generates a professionally formatted PDF report containing the AI portfolio evaluation
and current portfolio summary. Chat history is excluded.
"""

import io
import re
import logging
from datetime import datetime
from typing import Dict, Any, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics import renderPDF

logger = logging.getLogger(__name__)

# ─── Color Palette ───────────────────────────────────────
BRAND_DARK = colors.HexColor('#1a1a2e')
BRAND_PRIMARY = colors.HexColor('#0f3460')
BRAND_ACCENT = colors.HexColor('#16213e')
BRAND_HIGHLIGHT = colors.HexColor('#e94560')
COLOR_SUCCESS = colors.HexColor('#198754')
COLOR_DANGER = colors.HexColor('#dc3545')
COLOR_MUTED = colors.HexColor('#6c757d')
COLOR_LIGHT_BG = colors.HexColor('#f8f9fa')
COLOR_WHITE = colors.white
COLOR_BLACK = colors.black


class EvaluationPDFExporter:
    """Generates a PDF report for the portfolio evaluation."""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._register_custom_styles()

    def _register_custom_styles(self):
        """Register custom paragraph styles for the report."""

        self.styles.add(ParagraphStyle(
            name='ReportTitle',
            parent=self.styles['Title'],
            fontSize=22,
            leading=26,
            textColor=BRAND_DARK,
            spaceAfter=4,
            alignment=TA_LEFT,
            fontName='Helvetica-Bold',
        ))

        self.styles.add(ParagraphStyle(
            name='ReportSubtitle',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=COLOR_MUTED,
            spaceAfter=16,
            alignment=TA_LEFT,
        ))

        self.styles.add(ParagraphStyle(
            name='SectionHeading',
            parent=self.styles['Heading2'],
            fontSize=14,
            leading=18,
            textColor=BRAND_PRIMARY,
            spaceBefore=20,
            spaceAfter=8,
            fontName='Helvetica-Bold',
        ))

        self.styles.add(ParagraphStyle(
            name='SubHeading',
            parent=self.styles['Heading3'],
            fontSize=11,
            leading=14,
            textColor=BRAND_ACCENT,
            spaceBefore=12,
            spaceAfter=6,
            fontName='Helvetica-Bold',
        ))

        self.styles.add(ParagraphStyle(
            name='EvalBody',
            parent=self.styles['Normal'],
            fontSize=9.5,
            leading=14,
            textColor=COLOR_BLACK,
            spaceAfter=6,
            alignment=TA_JUSTIFY,
        ))

        self.styles.add(ParagraphStyle(
            name='BulletItem',
            parent=self.styles['Normal'],
            fontSize=9.5,
            leading=13,
            textColor=COLOR_BLACK,
            leftIndent=16,
            spaceAfter=3,
        ))

        self.styles.add(ParagraphStyle(
            name='QuoteText',
            parent=self.styles['Normal'],
            fontSize=10,
            leading=14,
            textColor=BRAND_ACCENT,
            leftIndent=12,
            rightIndent=12,
            spaceBefore=6,
            spaceAfter=12,
            fontName='Helvetica-Oblique',
        ))

        self.styles.add(ParagraphStyle(
            name='FooterText',
            parent=self.styles['Normal'],
            fontSize=7.5,
            textColor=COLOR_MUTED,
            alignment=TA_CENTER,
            spaceBefore=16,
        ))

        self.styles.add(ParagraphStyle(
            name='TableHeader',
            parent=self.styles['Normal'],
            fontSize=8.5,
            textColor=COLOR_WHITE,
            fontName='Helvetica-Bold',
            alignment=TA_CENTER,
        ))

        self.styles.add(ParagraphStyle(
            name='TableCell',
            parent=self.styles['Normal'],
            fontSize=8.5,
            textColor=COLOR_BLACK,
            alignment=TA_CENTER,
        ))

        self.styles.add(ParagraphStyle(
            name='TableCellLeft',
            parent=self.styles['Normal'],
            fontSize=8.5,
            textColor=COLOR_BLACK,
            alignment=TA_LEFT,
        ))

    def generate_pdf(self, evaluation_data: Dict[str, Any], portfolio_data: Dict[str, Any]) -> io.BytesIO:
        """
        Generate a complete evaluation PDF report.

        Args:
            evaluation_data: The evaluation object containing executive_summary, detailed_analysis, etc.
            portfolio_data: Current portfolio data with account and positions.

        Returns:
            BytesIO buffer containing the generated PDF.
        """
        buffer = io.BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=20 * mm,
            rightMargin=20 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
            title='Portfolio Evaluation Report',
            author='IBKR Portfolio Dashboard',
        )

        elements = []

        # Extract nested evaluation if present
        eval_obj = evaluation_data.get('evaluation', evaluation_data)
        model_used = evaluation_data.get('ai_model_used', 'Unknown')

        # ── Header ──
        elements.extend(self._build_header(eval_obj, model_used))

        # ── Portfolio Summary ──
        elements.extend(self._build_portfolio_summary(portfolio_data))

        # ── Positions Table ──
        elements.extend(self._build_positions_table(portfolio_data))

        # ── Health Score & Risk Banner ──
        elements.extend(self._build_score_banner(eval_obj))

        # ── Executive Summary ──
        elements.extend(self._build_executive_summary(eval_obj))

        # ── Strengths & Areas for Improvement ──
        elements.extend(self._build_strengths_weaknesses(eval_obj))

        # ── Detailed Analysis ──
        elements.extend(self._build_detailed_analysis(eval_obj))

        # ── Strategic Outlook ──
        elements.extend(self._build_strategic_outlook(eval_obj))

        # ── Footer / Disclaimer ──
        elements.extend(self._build_footer())

        doc.build(elements)
        buffer.seek(0)
        return buffer

    # ─── Section Builders ────────────────────────────────

    def _build_header(self, eval_obj: Dict, model_used: str) -> List:
        """Build the report header with title and metadata."""
        elements = []

        elements.append(Paragraph('Portfolio Evaluation Report', self.styles['ReportTitle']))

        eval_date = eval_obj.get('evaluation_date', datetime.now().strftime('%Y-%m-%d'))
        risk_profile = eval_obj.get('risk_profile', 'N/A')
        subtitle = f"Generated: {eval_date}  •  Risk Profile: {risk_profile}  •  AI Model: {model_used}"
        elements.append(Paragraph(subtitle, self.styles['ReportSubtitle']))

        elements.append(HRFlowable(
            width='100%', thickness=1.5,
            color=BRAND_PRIMARY, spaceBefore=0, spaceAfter=12
        ))

        return elements

    def _build_portfolio_summary(self, portfolio_data: Dict) -> List:
        """Build the portfolio summary section with key metrics."""
        elements = []

        elements.append(Paragraph('Portfolio Summary', self.styles['SectionHeading']))

        account = portfolio_data.get('account', {})
        total_value = account.get('total_value', 0)
        total_cash = account.get('total_cash', 0)
        unrealized_pnl = account.get('unrealized_pnl', 0)
        positions = portfolio_data.get('positions', [])

        # Calculate invested value
        invested = sum(p.get('Average Cost', 0) * p.get('Position', 0) for p in positions)

        data = [
            ['Total Portfolio Value', f'CHF {total_value:,.2f}'],
            ['Invested (Cost Basis)', f'CHF {invested:,.2f}'],
            ['Cash Available', f'CHF {total_cash:,.2f}'],
            ['Unrealized P&L', f'CHF {unrealized_pnl:,.2f}'],
            ['Number of Positions', str(len(positions))],
        ]

        table = Table(data, colWidths=[200, 200])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), COLOR_LIGHT_BG),
            ('TEXTCOLOR', (0, 0), (0, -1), BRAND_ACCENT),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9.5),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1), [COLOR_WHITE, COLOR_LIGHT_BG]),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 12))

        return elements

    def _build_positions_table(self, portfolio_data: Dict) -> List:
        """Build the positions table."""
        elements = []
        positions = portfolio_data.get('positions', [])

        if not positions:
            elements.append(Paragraph('<i>No positions available.</i>', self.styles['EvalBody']))
            return elements

        elements.append(Paragraph('Current Holdings', self.styles['SectionHeading']))

        # Header row
        header = ['Symbol', 'Company Name', 'Shares', 'Avg Cost', 'Market Price', 'Market Value', 'P&L']
        rows = [header]

        for pos in positions:
            symbol = pos.get('Symbol', 'N/A')
            company_name = pos.get('CorporateName', pos.get('Description', symbol))
            shares = pos.get('Position', 0)
            avg_cost = pos.get('Average Cost', 0)
            mkt_price = pos.get('Market Price', 0)
            mkt_value = pos.get('Market Value', 0)
            pnl = pos.get('Unrealized PnL', 0)

            pnl_str = f'CHF {pnl:,.2f}'

            rows.append([
                symbol,
                company_name,
                str(int(shares)) if shares == int(shares) else f'{shares:.2f}',
                f'CHF {avg_cost:,.2f}',
                f'CHF {mkt_price:,.2f}',
                f'CHF {mkt_value:,.2f}',
                pnl_str,
            ])

        col_widths = [45, 120, 45, 60, 60, 70, 70]
        table = Table(rows, colWidths=col_widths)

        style_cmds = [
            # Header styling
            ('BACKGROUND', (0, 0), (-1, 0), BRAND_PRIMARY),
            ('TEXTCOLOR', (0, 0), (-1, 0), COLOR_WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8.5),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            # Body styling
            ('FONTSIZE', (0, 1), (-1, -1), 8.5),
            ('ALIGN', (0, 1), (1, -1), 'LEFT'),  # Symbol and Company Name left-aligned
            ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),  # Numbers right-aligned
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [COLOR_WHITE, COLOR_LIGHT_BG]),
        ]

        # Color P&L values
        for i, pos in enumerate(positions, start=1):
            pnl = pos.get('Unrealized PnL', 0)
            if pnl >= 0:
                style_cmds.append(('TEXTCOLOR', (-1, i), (-1, i), COLOR_SUCCESS))
            else:
                style_cmds.append(('TEXTCOLOR', (-1, i), (-1, i), COLOR_DANGER))

        table.setStyle(TableStyle(style_cmds))
        elements.append(table)
        elements.append(Spacer(1, 12))

        return elements

    def _build_score_banner(self, eval_obj: Dict) -> List:
        """Build the health score and risk profile banner."""
        elements = []

        score = eval_obj.get('overall_health_score', 0)
        risk = eval_obj.get('risk_profile', 'N/A')

        if score >= 80:
            score_color = COLOR_SUCCESS
        elif score >= 60:
            score_color = colors.HexColor('#fd7e14')
        else:
            score_color = COLOR_DANGER

        elements.append(Paragraph('Health Assessment', self.styles['SectionHeading']))

        data = [
            ['Overall Health Score', 'Risk Profile'],
            [f'{score} / 100', risk],
        ]

        table = Table(data, colWidths=[220, 220])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), BRAND_PRIMARY),
            ('TEXTCOLOR', (0, 0), (-1, 0), COLOR_WHITE),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9.5),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 1), (-1, 1), 16),
            ('TEXTCOLOR', (0, 1), (0, 1), score_color),
            ('TEXTCOLOR', (1, 1), (1, 1), BRAND_ACCENT),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
            ('BACKGROUND', (0, 1), (-1, 1), COLOR_LIGHT_BG),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 12))

        return elements

    def _build_executive_summary(self, eval_obj: Dict) -> List:
        """Build the executive summary quote block."""
        elements = []

        summary = eval_obj.get('executive_summary', '')
        if not summary:
            return elements

        elements.append(Paragraph('Executive Summary', self.styles['SectionHeading']))
        elements.append(Paragraph(f'"{self._escape_html(summary)}"', self.styles['QuoteText']))

        return elements

    def _build_strengths_weaknesses(self, eval_obj: Dict) -> List:
        """Build the strengths and areas for improvement section."""
        elements = []

        strengths = eval_obj.get('strengths', [])
        weaknesses = eval_obj.get('areas_for_improvement', [])

        if not strengths and not weaknesses:
            return elements

        if strengths:
            elements.append(Paragraph('✅ Strengths', self.styles['SectionHeading']))
            for item in strengths:
                elements.append(Paragraph(
                    f'<font color="{COLOR_SUCCESS.hexval()}">●</font>  {self._escape_html(item)}',
                    self.styles['BulletItem']
                ))
            elements.append(Spacer(1, 8))

        if weaknesses:
            elements.append(Paragraph('⚠️ Areas for Improvement', self.styles['SectionHeading']))
            for item in weaknesses:
                elements.append(Paragraph(
                    f'<font color="{COLOR_DANGER.hexval()}">●</font>  {self._escape_html(item)}',
                    self.styles['BulletItem']
                ))
            elements.append(Spacer(1, 8))

        return elements

    def _build_detailed_analysis(self, eval_obj: Dict) -> List:
        """Build the detailed analysis section, converting markdown to styled paragraphs."""
        elements = []

        analysis = eval_obj.get('detailed_analysis', '')
        if not analysis:
            return elements

        elements.append(Paragraph('Detailed Analysis', self.styles['SectionHeading']))

        # Convert markdown headings and paragraphs
        lines = analysis.split('\n')
        current_paragraph = []

        for line in lines:
            stripped = line.strip()

            if not stripped:
                # Flush current paragraph
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    elements.append(Paragraph(self._escape_html(text), self.styles['BodyText']))
                    current_paragraph = []
                continue

            # Detect markdown headings
            heading_match = re.match(r'^(#{1,4})\s+(.*)', stripped)
            if heading_match:
                # Flush current paragraph first
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    elements.append(Paragraph(self._escape_html(text), self.styles['BodyText']))
                    current_paragraph = []

                level = len(heading_match.group(1))
                heading_text = heading_match.group(2).strip()

                if level <= 2:
                    elements.append(Paragraph(self._escape_html(heading_text), self.styles['SubHeading']))
                else:
                    elements.append(Paragraph(
                        f'<b>{self._escape_html(heading_text)}</b>',
                        self.styles['BodyText']
                    ))
                continue

            # Detect bullet points
            bullet_match = re.match(r'^[-*•]\s+(.*)', stripped)
            if bullet_match:
                if current_paragraph:
                    text = ' '.join(current_paragraph)
                    elements.append(Paragraph(self._escape_html(text), self.styles['BodyText']))
                    current_paragraph = []

                bullet_text = bullet_match.group(1).strip()
                # Process inline markdown (bold/italic)
                bullet_text = self._process_inline_markdown(bullet_text)
                elements.append(Paragraph(f'●  {bullet_text}', self.styles['BulletItem']))
                continue

            # Regular text — accumulate into paragraph
            current_paragraph.append(stripped)

        # Flush remaining paragraph
        if current_paragraph:
            text = ' '.join(current_paragraph)
            elements.append(Paragraph(self._escape_html(text), self.styles['BodyText']))

        elements.append(Spacer(1, 8))
        return elements

    def _build_strategic_outlook(self, eval_obj: Dict) -> List:
        """Build the strategic outlook conclusion section."""
        elements = []

        outlook = eval_obj.get('strategic_outlook', '')
        if not outlook:
            return elements

        elements.append(Paragraph('Strategic Outlook', self.styles['SectionHeading']))
        elements.append(HRFlowable(
            width='100%', thickness=1,
            color=colors.HexColor('#e0e0e0'),
            spaceBefore=0, spaceAfter=8
        ))
        elements.append(Paragraph(self._escape_html(outlook), self.styles['BodyText']))
        elements.append(Spacer(1, 12))

        return elements

    def _build_footer(self) -> List:
        """Build the footer disclaimer."""
        elements = []

        elements.append(HRFlowable(
            width='100%', thickness=0.5,
            color=COLOR_MUTED, spaceBefore=20, spaceAfter=8
        ))

        disclaimer = (
            'This report is generated by the IBKR Portfolio Dashboard AI Advisor and is intended '
            'for informational purposes only. It does not constitute financial advice. '
            'Past performance is not indicative of future results. '
            f'Report generated on {datetime.now().strftime("%Y-%m-%d at %H:%M:%S")}.'
        )
        elements.append(Paragraph(disclaimer, self.styles['FooterText']))

        return elements

    # ─── Utilities ───────────────────────────────────────

    @staticmethod
    def _escape_html(text: str) -> str:
        """Escape HTML special characters for ReportLab Paragraph safety."""
        if not text:
            return ''
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        return text

    @staticmethod
    def _process_inline_markdown(text: str) -> str:
        """Convert inline markdown (bold, italic) to ReportLab XML tags."""
        # Escape HTML first
        text = EvaluationPDFExporter._escape_html(text)
        # Bold: **text** or __text__
        text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
        text = re.sub(r'__(.*?)__', r'<b>\1</b>', text)
        # Italic: *text* or _text_
        text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
        text = re.sub(r'_(.*?)_', r'<i>\1</i>', text)
        return text


# ─── Singleton Accessor ─────────────────────────────────
_exporter_instance = None

def get_evaluation_pdf_exporter() -> EvaluationPDFExporter:
    """Get or create the singleton EvaluationPDFExporter instance."""
    global _exporter_instance
    if _exporter_instance is None:
        _exporter_instance = EvaluationPDFExporter()
    return _exporter_instance
