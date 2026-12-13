# Crude, Rupee & Nifty — Investment Risk Monitor (Streamlit)

Interactive dashboard presenting the validated 10-year research findings (`1 April 2016 – 31 March 2026`, latest matched NSE close `30 March 2026`) on Brent crude oil, USD/INR exchange rates, Nifty 50 TRI, and Nifty 500 TRI.

Designed so non-technical readers, faculty reviewers, and investment committee members can grasp key conclusions in plain English first, while statistical outputs remain inspectable on demand.

## The Five Workspaces

1. **Overview (`dashboard/views/overview.py`):** Opens with the headline finding, four plain-English KPI cards (`Why it matters`), a compact **"How to Read This Dashboard"** guide (`A`–`F`), a Market Snapshot with 90-session trends, **"Five findings in plain English"**, and **"How to Present These Findings"** (`1`–`6` speaker walkthrough).
2. **Relationships (`dashboard/views/relationships.py`):** Plain-English exploration of four questions:
   - *How are these markets connected?* (Daily, weekly, monthly, and annual correlations)
   - *Has the relationship changed over time?* (`72` unbroken 60-session rolling windows; `0` valid 180-session windows)
   - *Does one market move before another?* (1–20 day lead-lag tests)
   - *Do large-cap and broader-market stocks behave differently?* (Nifty 50 vs Nifty 500 comparison)
3. **Sensitivity (`dashboard/views/sensitivity.py`):** Explains *estimated sensitivity (beta)*, *explanatory share (R²)* (`1.91%` crude-only vs `11.49%` combined), and *statistical reliability checks (HC3 and HAC)* in plain English, with four optional technical expanders underneath.
4. **Stress Tests (`dashboard/views/stress_tests.py`):** Tests hypothetical crude and rupee shocks (illustrative historical estimates, never forecasts), separating crude vs currency contributions, followed by readable real-world episodes separating event dates from source publication dates.
5. **Methodology (`dashboard/views/methodology.py`):** Eight plain-English collapsible sections (*"How did we reach these findings?"*) explaining data sources, returns vs prices, holiday-gap handling, rolling/lead-lag logic, reliability checks, and study boundaries.

## Plain-English Terminology Guide

| Plain-English Label | Underlying Statistical Term | What It Means |
|---|---|---|
| How are these markets connected? | Pearson Correlation Explorer | Whether two series typically move together (`+`) or opposite (`-`) |
| Estimated sensitivity | OLS regression slope (`beta`) | Average same-day equity move per `1%` shift in oil or USD/INR |
| Explanatory share | `R²` | Share of daily equity ups and downs explained by the model (`11.49%` max here) |
| Statistical reliability checks | `HC3` & `HAC` robust standard errors / `p`-values | Safeguards preventing false confidence when volatility clusters |
| Hypothetical market shock estimate | Scenario linear sensitivity (`ln(1 + shock)`) | Illustrative historical arithmetic—not a causal claim or forecast |

## Where Advanced Technical Details Live

- **Relationships workspace:** Expand *"View statistical details (5×5 Correlation Explorer matrix, p-values, and 95% confidence intervals)"*.
- **Sensitivity workspace:** Four clearly titled expanders covering full OLS regression tables (`M1`–`M6`), HC3/HAC reliability comparisons, residual diagnostics (`Jarque-Bera`, `Breusch-Pagan`, `Durbin-Watson`, `Ljung-Box`), and market regime comparisons (`Fisher-z` vs 20-session block bootstrap).
- **Stress Tests workspace:** Expand *"View structured event log, verification status, and original public links"*.
- **Repository documentation:** [../docs/data_dictionary.md](../docs/data_dictionary.md), [../docs/analysis_methodology.md](../docs/analysis_methodology.md), and [../reports/dashboard_usability_review.md](../reports/dashboard_usability_review.md).

## Running & Presenting Locally

From the repository root (`crude-rupee-nifty-dashboard/`):

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

For live presentations, start on **Overview**, expand *"Open step-by-step presentation sequence and speaker notes"*, and walk steps `01` through `06` across the top navigation bar without changing any validated numbers.
