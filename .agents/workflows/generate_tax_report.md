---
description: End-of-year tax report and PDF generation process
---
1. Verify that the system has successfully pulled historical holdings for December 31st of the target tax year.
2. Ensure that any manual adjustments for ticker symbol confusions or missing cost basis values are resolved.
3. Run the PDF export service (using the ReportLab backend service) to generate the DA-1 report and the portfolio summary report.
4. Review the generated PDF file output to ensure layout formatting is correct, chat history is properly excluded, and all tabular data renders as expected.
