---
name: PDF Report Generator Explorer
description: Instructions on how to debug, modify, and format ReportLab PDFs for Swiss DA-1 and Evaluation Reports.
---

## Purpose
This skill guides developers and AI agents on where to find and modify PDF generation logic securely, particularly `evaluation_pdf_export.py`.

## Instructions for AI Agent
1. All PDF structural elements (colors, padding, layout) are controlled via `ReportLab` elements like `ParagraphStyle`, `Table`, and `Spacer`.
2. When adding a new column or metric to a table:
    - Locate `_build_positions_table` or `_build_portfolio_summary` in `ibkr_portfolio_manager/dashboard_app/services/evaluation_pdf_export.py`.
    - Update the `colWidths` argument proportionally to ensure it fits A4 page margins (typically summing up to ~450 for portrait).
    - Ensure the layout matches the corporate styling (e.g., `BRAND_PRIMARY` hex colors).
3. When testing UI changes to the PDF:
    - You do not need the full backend API to test styling. 
    - Build a small mock dictionary mimicking `portfolio_data` and trigger `generate_pdf()` in a scratch test file to iterate rapidly.

## File References
- `ibkr_portfolio_manager/dashboard_app/services/evaluation_pdf_export.py`
- `ibkr_portfolio_manager/dashboard_app/services/swiss_tax_export.py`
