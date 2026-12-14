# Crude, Rupee and Nifty Correlation Dashboard

10-Minute Dashboard Presentation: [Watch Presentation](https://drive.google.com/file/d/1OYW1eA1tMya_iXxaikrctoPn7WPUa9Ri/view?usp=drive_link)

Financial-data project preparing and transforming daily Brent crude spot prices, USD/INR reference exchange rates, and Nifty 50 / Nifty 500 Total Returns Indices (TRI) for correlation analysis in Python and Streamlit.

- **Study Period:** 01 Apr 2016 to 31 Mar 2026 *(matched window: `2016-04-04` to `2026-03-30`; latest NSE close: 30 Mar 2026)*
- **Compiled Price Dataset:** [`data/processed/crude_rupee_nifty_compiled.csv`](data/processed/crude_rupee_nifty_compiled.csv) (`2,367` matched rows × `8` columns)
- **Return Datasets:** `daily_returns.csv` (`2,265` rows), `weekly_returns.csv` (`520` rows), `monthly_returns.csv` (`119` rows), `annual_returns.csv` (`9` Indian FY rows) in `data/processed/`
- **Analysis & Insight Deliverables:** `14` CSV tables (`reports/analysis/*.csv`), executive brief [`reports/analysis/one_page_insight_brief.md`](reports/analysis/one_page_insight_brief.md), and the interactive Streamlit dashboard ([`dashboard/README.md`](dashboard/README.md))
- **Documentation & Audits:** [`docs/data_consolidation_methodology.md`](docs/data_consolidation_methodology.md) | [`docs/return_construction_methodology.md`](docs/return_construction_methodology.md) | [`docs/analysis_methodology.md`](docs/analysis_methodology.md) | [`docs/data_dictionary.md`](docs/data_dictionary.md) | [`docs/event_research_plan.md`](docs/event_research_plan.md) | [`docs/ai_usage_note.md`](docs/ai_usage_note.md) | [`reports/final_submission_audit.md`](reports/final_submission_audit.md) | [`reports/documentation_quality_audit.md`](reports/documentation_quality_audit.md)

### Main Analytical Questions
1. How do Brent crude (USD and INR) and USD/INR returns correlate with Nifty 50 TRI and Nifty 500 TRI across daily, weekly, monthly, and Indian financial-year horizons?
2. How stable are those relationships over time in continuous `60`- and `180`-session rolling windows?
3. Do daily crude or USD/INR moves happen before Indian stock returns (`1`–`20` trading sessions ahead), or during the same session?
4. Do equity correlations differ across rising/falling crude, weaker/stronger rupee, and high/low volatility market conditions once clustering across days is accounted for?
5. How sensitive are Nifty 50 and Nifty 500 returns to Brent crude priced in USD versus INR, and how does USD/INR affect that comparison?

---

## 1. Financial Series & Public Data Sources

| Series | Unit / Measure | Raw Source Files (`data/raw/`) | Cleaned Rows | Matched Rows |
|---|---|---|---:|---:|
| **Brent Crude (`brent_usd`)** | USD per barrel | U.S. EIA — Europe Brent Spot Price FOB (`RBRTEd.xls`, `Data 1`) | 2,539 | 2,367 |
| **USD/INR (`usdinr`)** | INR per 1 USD | RBI (`BankWise.xls`, primary) + FBIL (`Reference Rates.csv`, bridge) | 2,416 (`1,509` + `907`) | 2,367 (`1,476` + `891`) |
| **Nifty 50 (`nifty50_tri`)** | Index points (TRI, not NTRI) | NSE Indices (`https://www.niftyindices.com/reports/historical-data`, `nifty50/*.csv`, 10 files) | 2,477 | 2,367 |
| **Nifty 500 (`nifty500_tri`)** | Index points (TRI, not NTRI) | NSE Indices (`https://www.niftyindices.com/reports/historical-data`, `nifty500/*.csv`, 10 files) | 2,477 | 2,367 |
| **Brent in INR (`brent_inr`)** | INR per barrel | Derived proxy: `brent_usd * usdinr` | — | 2,367 |

All `23` files inside `data/raw/` are strictly read-only.

---

## 2. Project Structure

```text
crude-rupee-nifty-dashboard/
│
├── data/
│   ├── raw/                  # Unmodified downloaded source files (23 files)
│   ├── interim/              # Cleaned per-source CSVs, NSE calendar, matched prices (7 CSVs)
│   └── processed/            # Compiled price dataset + 4 log-return CSVs (5 CSVs)
│
├── notebooks/                # Audit, consolidation, return, and analysis notebooks (01 through 07)
├── src/                      # Reusable raw readers, pipelines, analysis, and reproducibility verifier
├── dashboard/                # Interactive Streamlit + Plotly financial research dashboard
├── reports/
│   ├── data_quality/         # Coverage, calendar, outlier, gap, and validation CSVs (13 CSVs)
│   ├── analysis/             # Correlation, rolling, lead-lag, regime, OLS, event CSVs (14) + insight brief
│   └── *.md & *.csv          # Submission, documentation QA, and dashboard validation reports
├── docs/                     # Consolidation, return, analysis, AI usage docs & data dictionary
├── requirements.txt          # Pinned Python dependencies
├── README.md
└── .gitignore
```

---

## 3. Environment Setup

```powershell
# 1. Create and activate virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install pinned dependencies
pip install -r requirements.txt
```

To deactivate later: `deactivate`.

---

## 4. Reproducing All Compiled & Return Datasets

### Option A — Production Python Pipeline (Recommended)
Run from the repository root using `.venv`:

```powershell
# 1. Rebuild interim datasets, data/processed/crude_rupee_nifty_compiled.csv, and consolidation reports
.\.venv\Scripts\python.exe -m src.build_dataset

# 2. Rebuild daily, weekly, monthly, and annual log-return CSVs and return summaries
.\.venv\Scripts\python.exe -m src.build_returns

# 3. Rebuild Day 4 correlation, rolling, lead-lag, regime, and sensitivity reports
.\.venv\Scripts\python.exe -m src.analyse_returns

# 4. Run clean-room end-to-end reproducibility & acceptance checks (verifies 28/28 CSVs)
.\.venv\Scripts\python.exe -m src.verify_reproducibility
```

### Interactive Streamlit Dashboard

See [`dashboard/README.md`](dashboard/README.md), [`reports/dashboard_validation.md`](reports/dashboard_validation.md), and [`reports/dashboard_usability_review.md`](reports/dashboard_usability_review.md). Run from the repository root:

```powershell
# Optional if Streamlit & Plotly are not yet installed in .venv:
pip install -r dashboard/requirements.txt

# Launch dashboard:
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

### Option B — Step-by-Step Audit & Transformation Notebooks
Run notebooks in chronological order from the repository root:

1. [`notebooks/01_data_quality_audit.ipynb`](notebooks/01_data_quality_audit.ipynb) — Initial structure, types, duplicates, and date inspection.
2. [`notebooks/02_fx_date_coverage_audit.ipynb`](notebooks/02_fx_date_coverage_audit.ipynb) — RBI vs. FBIL coverage, `400`-date exact overlap, and `2018–2022` gap bridge.
3. [`notebooks/03_cross_source_calendar_audit.ipynb`](notebooks/03_cross_source_calendar_audit.ipynb) — Cross-market calendar mismatches and `10` NSE weekend sessions.
4. [`notebooks/04_final_validation_outlier_audit.ipynb`](notebooks/04_final_validation_outlier_audit.ipynb) — Pre-cleaning assertions and `3 × IQR` daily log-return screening (`99` statistical flags retained).
5. [`notebooks/05_source_cleaning_and_price_consolidation.ipynb`](notebooks/05_source_cleaning_and_price_consolidation.ipynb) — Runs `src.build_dataset` to generate interim datasets and `crude_rupee_nifty_compiled.csv`.
6. [`notebooks/06_return_construction.ipynb`](notebooks/06_return_construction.ipynb) — Demonstrates `src.build_returns` for daily, weekly (`W-FRI`), monthly (`M`), and Indian FY annual (`Y-MAR`) log returns.
7. [`notebooks/07_correlation_and_financial_analysis.ipynb`](notebooks/07_correlation_and_financial_analysis.ipynb) — Runs and visualizes Day 4 correlations, rolling windows, lead-lag, regime comparisons, and OLS sensitivity regressions (`src.analyse_returns`).

---

## 5. Key Methodological Boundaries & Limitations

- **Equity index convention (`TRI`):** Uses the `Total Returns Index` (`TRI`) fields consistently for both Nifty 50 and Nifty 500 (`TRI >= NTRI` verified on 100% of rows), because TRI reflects dividends reinvested and represents equity total returns more appropriately than a price-only index.
- **Strict inner join (`2,367` rows, no forward-filling):** Source-specific non-matched counts (`172` Brent, `49` FX, `110` NSE sessions) are source differences that can overlap and must not be summed as unique dates. The `110` absent NSE sessions consist of `1` leading session (`2016-04-01`, missing RBI FX) + `109` interior sessions (`10` valid special weekend NSE sessions + `99` weekday mismatches).
- **Consecutive-session daily returns (`2,265` rows):** Excludes `1` base anchor row and `101` multi-session intervals (`nse_session_gap > 1`), which are logged in [`reports/data_quality/daily_excluded_multigap_intervals.csv`](reports/data_quality/daily_excluded_multigap_intervals.csv).
- **Period-end & FY conventions:** Weekly (`W-FRI`) excludes the incomplete 1-observation trailing week (`2026-03-30`); annual (`Y-MAR`) uses `FY 2016-17` (`2017-03-31`) as the anchor and yields `9` returns (`FY 2017-18` through `FY 2025-26`, ending on actual observation `2026-03-30`).
- **Derived `brent_inr` proxy & retained outliers:** `brent_inr` pairs `1:30 PM` IST FX with European Brent spot prices (not a synchronized domestic contract), and all `99` `3 × IQR` statistical outliers remain unmodified.

---

## 6. Key Empirical Findings & Submission Deliverables

- **USD/INR vs. Equities:** Negative across daily (`-0.3140` Nifty 50 / `-0.3174` Nifty 500), weekly (`-0.3402` / `-0.3355`), and monthly (`-0.5317` / `-0.5319`) horizons, and consistently negative (`-0.6926` to `-0.2065`) across all `72` discontinuous `60`-session rolling windows (**zero** valid `180`-session windows exist).
- **Brent USD vs. Brent INR:** Full-sample Brent USD equity correlations (`+0.1382` daily, `+0.3574` monthly for Nifty 50) are weaker in INR terms (`+0.1086` daily, `+0.3109` monthly) and flip sign across rolling windows (`-0.1473` to `+0.3725`) and shocks.
- **Nifty 50 vs. Nifty 500:** Large-cap and broader-market indices behave almost identically (`r >= 0.976` across all frequencies) with closely aligned regression sensitivities (`M1`/`M3` and `M5`/`M6`).
- **Lead-Lag, Regimes & Committee Takeaway:** Lagged correlations (`k = +1..+20`) are negligible (`|r| <= 0.0800`). See [`reports/analysis/one_page_insight_brief.md`](reports/analysis/one_page_insight_brief.md) and [`reports/analysis/verified_event_timeline.csv`](reports/analysis/verified_event_timeline.csv) for full evidence, shock scenarios, and [`reports/final_submission_audit.md`](reports/final_submission_audit.md) for the complete submission audit.
