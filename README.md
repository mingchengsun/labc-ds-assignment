# Senior Data Strategist — Take-Home Submission

Start with `ASSIGNMENT.md`. The sensitivity-label deck (`INFORMATION_PROTECTION.pptx`) is provided alongside this repository.

## How to run my work

The completed dashboard is available at:

```
output/dashboard.html
```

Simply open the file in any modern web browser.

To reproduce the analysis from the source data:

```bash
pip install pandas

python src/data_cleaning.py
python src/build_dashboard.py
```

## Assumptions

- The source data was treated as a working draft and validated before analysis.
- Unlabelled content is considered a governance gap.
- Restricted content is assumed to be excluded from Copilot.
- Risk scores are intended to prioritize remediation rather than represent absolute security risk.

## What I'd do with more time

- Validate findings against Microsoft Purview.
- Replace heuristic label recommendations with Purview auto-labelling.
- Add historical trend analysis and remediation tracking.
- Build the dashboard in Power BI for operational reporting.