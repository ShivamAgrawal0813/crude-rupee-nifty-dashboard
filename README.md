# Crude, Rupee and Nifty Correlation Dashboard

Academic financial-data project analyzing relationships between Brent crude oil spot prices, USD/INR reference exchange rates, and Nifty 50 / Nifty 500 Total Returns Indices (TRI) using Python and Streamlit.

- **Study Period:** `2016-04-01` to `2026-03-31` (effective matched window: `2016-04-04` to `2026-03-30`; latest NSE observation: `2026-03-30`)
- **Primary Compiled Dataset:** [`data/processed/crude_rupee_nifty_compiled.csv`](data/processed/crude_rupee_nifty_compiled.csv) (`2,367` matched rows × `8` columns)
- **Methodology:** [`docs/data_consolidation_methodology.md`](docs/data_consolidation_methodology.md)
- **Data Dictionary:** [`docs/data_dictionary.md`](docs/data_dictionary.md)

---

## 1. Financial Series & Public Data Sources

| Series | Unit / Measure | Raw Source Files (`data/raw/`) | Cleaned Study Rows |
|---|---|---|---:|
| **Brent Crude (`brent_usd`)** | USD per barrel | EIA Europe Brent Spot Price FOB (`RBRTEd.xls`, `Data 1`) | 2,539 |
| **USD/INR (`usdinr`)** | INR per 1 USD | RBI (`BankWise.xls`, primary) + FBIL (`Reference Rates.csv`, bridge) | 2,416 (`1,509` RBI + `907` FBIL) |
| **Nifty 50 (`nifty50_tri`)** | Index points (TRI, not NTRI) | NSE Indices (`nifty50/NIFTY 50_Historical_TR_01042016to31032017.csv` … `2025to2026.csv`, 10 files) | 2,477 |
| **Nifty 500 (`nifty500_tri`)** | Index points (TRI, not NTRI) | NSE Indices (`nifty500/NIFTY 500_Historical_TR_01042016to31032017.csv` … `2025to2026.csv`, 10 files) | 2,477 |
| **Brent in INR (`brent_inr`)** | INR per barrel | Derived: `brent_usd * usdinr` (on matched dates) | 2,367 |

All `23` files in `data/raw/` are strictly read-only. Source URLs, download constraints (NSE's 365-day query limit), and schema details are documented in [`docs/data_consolidation_methodology.md`](docs/data_consolidation_methodology.md) and [`docs/data_dictionary.md`](docs/data_dictionary.md).

---

## 2. Project Structure

```text
crude-rupee-nifty-dashboard/
│
├── data/
│   ├── raw/                  # Unmodified downloaded source files (23 files)
│   ├── interim/              # Cleaned per-source CSVs, NSE calendar, matched prices
│   └── processed/            # Final compiled dataset (crude_rupee_nifty_compiled.csv)
│
├── notebooks/                # Audit and consolidation notebooks (01 through 05)
├── src/                      # Reusable loading, consolidation, and verification modules
├── dashboard/                # Reserved for Streamlit dashboard (Day 3+)
├── reports/data_quality/     # Audit CSV reports (coverage, gaps, outliers, validation)
├── docs/                     # Consolidation methodology and data dictionary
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

## 4. Reproducing the Compiled Dataset

### Option A — Production Python Pipeline (Recommended)
Run from the repository root with `.venv` activated:

```powershell
# Rebuild all interim CSVs, data/processed/crude_rupee_nifty_compiled.csv, and validation reports
python -m src.build_dataset

# Run clean-room reproducibility & acceptance checks (rebuilds into a temp dir and verifies exact equality)
python -m src.verify_reproducibility
```

### Option B — Step-by-Step Audit & Consolidation Notebooks
Execute the notebooks in chronological order from the repository root (or inside `notebooks/`):

1. `notebooks/01_data_quality_audit.ipynb` — Initial structural, type, duplicate, and date inspection.
2. `notebooks/02_fx_date_coverage_audit.ipynb` — RBI vs. FBIL USD/INR coverage, `400`-date exact overlap, and `2018–2022` bridge audit.
3. `notebooks/03_cross_source_calendar_audit.ipynb` — Cross-market calendar alignment, holiday mismatches, and `10` NSE weekend sessions.
4. `notebooks/04_final_validation_outlier_audit.ipynb` — Final pre-cleaning assertions and `3 × IQR` daily log-return outlier screening (`99` flagged observations retained).
5. `notebooks/05_source_cleaning_and_price_consolidation.ipynb` — Executes `src.load_raw` and `src.build_dataset` to generate interim datasets, `data/processed/crude_rupee_nifty_compiled.csv`, and consolidation reports.

---

## 5. Key Limitations Summary

- **Strict inner join (`2,367` rows):** Excludes dates missing any of the four original series (`172` Brent dates, `49` FX dates, and `110` NSE sessions). No forward-filling or interpolation is used.
- **Effective start date (`2016-04-04`):** `2016-04-01` (NSE session `0`) lacks an RBI FX quote and is excluded from matched prices.
- **Multi-session intervals (`101` gaps):** `93` consecutive matched intervals skip `1` NSE session (`nse_session_gap = 2`) and `8` skip `2` NSE sessions (`nse_session_gap = 3`); multi-session price changes must not be treated blindly as single-session returns.
- **Intraday timing & derived `brent_inr`:** FBIL's `1:30 PM` IST fixing differs from NSE's `3:30 PM` IST close and European Brent spot assessment, making `brent_inr` an analytical proxy.
- **Outliers intact:** All `99` `3 × IQR` statistical outlier observations flagged in `reports/data_quality/outlier_flags.csv` are retained unmodified.
