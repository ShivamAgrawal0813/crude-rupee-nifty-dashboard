# Data Dictionary

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Study Period:** `2016-04-01` to `2026-03-31` *(effective matched span: `2016-04-04` to `2026-03-30`; latest NSE date: `2026-03-30`)*  
**Methodology:** [`docs/data_consolidation_methodology.md`](data_consolidation_methodology.md)

> **Key Conventions**
> - **Dates:** Stored as ISO `YYYY-MM-DD` strings in CSVs and parsed as `datetime64` in pandas.
> - **No Imputation:** Strict inner join across all 4 sources; zero forward-filling or interpolation.
> - **Equity Benchmark:** `nifty50_tri` and `nifty500_tri` are gross **Total Returns Index (TRI)** values, **not** NTRI.
> - **USD/INR Construction:** **RBI primary** (`1,509` rows) + **FBIL bridge** (`907` rows); `400` overlapping dates match identically (`0` discrepancies).

---

## 1. File Inventory

| File Path | Role | Rows | Cols | Date Span |
|---|---|---:|---:|---|
| **`data/processed/crude_rupee_nifty_compiled.csv`** | **Final Compiled Dataset** | **2,367** | **8** | `2016-04-04` to `2026-03-30` |
| `data/interim/matched_price_dataset_with_session_index.csv` | Matched + Session Index *(interim copy)* | 2,367 | 8 | `2016-04-04` to `2026-03-30` |
| `data/interim/matched_price_dataset.csv` | Strict 4-Way Matched Prices | 2,367 | 7 | `2016-04-04` to `2026-03-30` |
| `data/interim/nse_session_calendar.csv` | NSE Trading-Session Reference | 2,477 | 2 | `2016-04-01` to `2026-03-30` |
| `data/interim/cleaned_brent.csv` | Cleaned EIA Brent USD | 2,539 | 3 | `2016-04-01` to `2026-03-31` |
| `data/interim/cleaned_usdinr.csv` | Cleaned RBI + FBIL USD/INR | 2,416 | 3 | `2016-04-04` to `2026-03-30` |
| `data/interim/cleaned_nifty50.csv` | Cleaned NSE Nifty 50 TRI | 2,477 | 3 | `2016-04-01` to `2026-03-30` |
| `data/interim/cleaned_nifty500.csv` | Cleaned NSE Nifty 500 TRI | 2,477 | 3 | `2016-04-01` to `2026-03-30` |
| `reports/data_quality/matched_dataset_session_gaps.csv` | Multi-Session Gap Diagnostics | 101 | 6 | `2016-04-07` to `2026-03-20` |
| `reports/data_quality/consolidation_summary.csv` | Source vs. Matched Summary | 9 | 10 | `2016-04-01` to `2026-03-31` |
| `reports/data_quality/final_validation_summary.csv` | Pre-Cleaning Raw Audit Summary | 5 | 18 | Raw & study window |
| `reports/data_quality/fx_source_construction_audit.csv` | RBI + FBIL Bridge Audit | 1 | 11 | `2016-04-01` to `2026-03-31` |

---

## 2. Final Compiled & Matched Datasets

Applies to **`data/processed/crude_rupee_nifty_compiled.csv`** (`8` cols), **`data/interim/matched_price_dataset_with_session_index.csv`** (`8` cols), and **`data/interim/matched_price_dataset.csv`** (`7` cols, without `nse_session_index`).

| Field | Kind | Type | Unit | Original Source | Definition / Formula | Notes & Limitations |
|---|---|---|---|---|---|---|
| `date` | Original (key) | `str` / `datetime64` | Calendar date | 4-way inner join | Common date where Brent, FX, Nifty 50, and Nifty 500 all have observations (`2016-04-04` to `2026-03-30`). | Same calendar date, **not** identical intraday timestamps across markets. |
| `brent_usd` | Original | `float64` | USD / barrel | EIA `RBRTEd.xls` (`Data 1`) | Europe Brent Spot Price FOB (`9.12` to `133.18`). | Excludes `172` Brent dates lacking NSE/FX match; retains COVID-19/2022/2026 spikes. |
| `usdinr` | Original (consolidated) | `float64` | INR / 1 USD | RBI `BankWise.xls` + FBIL `Reference Rates.csv` | Daily USD/INR reference rate (`63.3482` to `94.6543`), RBI primary + FBIL bridge. | Excludes `49` FX dates lacking Brent quote; omits Indian bank holidays & weekends. |
| **`brent_inr`** | **Derived** | `float64` | INR / barrel | `brent_usd` & `usdinr` | **`brent_inr = brent_usd * usdinr`** (`699.0626` to `11,536.4661`). | Analytical INR proxy (`1:30 PM` IST FX × Europe spot), not a synchronized domestic crude quote. |
| `nifty50_tri` | Original | `float64` | Index points | NSE `nifty50/*.csv` (`Total Returns Index`) | Nifty 50 Total Returns Index (`10,069.36` to `39,632.99`). | Gross dividend-reinvested **TRI** (not NTRI); `110` NSE sessions excluded by inner join. |
| `nifty500_tri` | Original | `float64` | Index points | NSE `nifty500/*.csv` (`Total Returns Index`) | Nifty 500 Total Returns Index (`9,064.79` to `38,658.58`). | Gross dividend-reinvested **TRI** (not NTRI); identical dates to Nifty 50. |
| `source_provenance` | Metadata | `str` | Label | FX construction | Origin of `usdinr` on matched rows: `'RBI'` (`1,476` rows) or `'FBIL'` (`891` rows). | Tracks FX provenance only. |
| `nse_session_index` | Derived index *(8-col files only)* | `int64` | Session ID (`1..2476`) | `nse_session_calendar.csv` | Zero-based NSE equity session counter mapped 1:1 by `date`. | Starts at `1` (`2016-04-04`); session `0` (`2016-04-01`) lacked RBI FX; `109` interior sessions skipped. |

---

## 3. Cleaned Individual Datasets & NSE Session Calendar (`data/interim/`)

All four `cleaned_*.csv` files are sorted ascending, filtered to `[2016-04-01, 2026-03-31]`, and have `0` nulls, `0` duplicates, and strictly positive values.

| Dataset (Rows) | Columns | Type | Unit | Original Source & Transformation | Notes & `source_provenance` Meaning |
|---|---|---|---|---|---|
| `cleaned_brent.csv` (`2,539`) | `date`, `brent_usd`, `source_provenance` | `str`/`datetime64`, `float64`, `str` | Date, USD/bbl, label | EIA `RBRTEd.xls` (`Data 1`, `skiprows=2`), Excel dates parsed, filtered `[2016-04-01, 2026-03-31]`. | `source_provenance` = `'EIA RBRTEd.xls'`. Includes `172` dates outside matched set. |
| `cleaned_usdinr.csv` (`2,416`) | `date`, `usdinr`, `source_provenance` | `str`/`datetime64`, `float64`, `str` | Date, INR/1 USD, label | RBI (`%d/%m/%Y`, `1,509` rows) + FBIL (`skiprows=2`, `%d %b %Y`, normalized `'INR/1 USD'`→`'INR / 1 USD'`, `907` bridge rows). | `source_provenance` = `'RBI'` or `'FBIL'`. Excludes `GBP`/`EUR`/`100 JPY`; `400` overlaps match `100%`. |
| `cleaned_nifty50.csv` (`2,477`) | `date`, `nifty50_tri`, `source_provenance` | `str`/`datetime64`, `float64`, `str` | Date, index pts, filename | 10 yearly NSE CSVs (`%d %b %Y`), `Total Returns Index` (`TRI`, not `NTRI`). | `source_provenance` = exact yearly CSV filename; includes `10` NSE weekend sessions. |
| `cleaned_nifty500.csv` (`2,477`) | `date`, `nifty500_tri`, `source_provenance` | `str`/`datetime64`, `float64`, `str` | Date, index pts, filename | 10 yearly NSE CSVs (`%d %b %Y`), `Total Returns Index` (`TRI`, not `NTRI`). | `source_provenance` = exact yearly CSV filename; `100%` identical dates to Nifty 50. |
| `nse_session_calendar.csv` (`2,477`) | `date`, `nse_session_index` | `str`/`datetime64`, `int64` | Date, `0..2476` | Sequential counter (`0..2476`) over actual `cleaned_nifty50.csv` dates (`2016-04-01` to `2026-03-30`). | Built from observed NSE sessions (preserving `10` weekend sessions), not weekday rules. |

---

## 4. Data-Quality & Audit Reports (`reports/data_quality/`)

### 4.1 `matched_dataset_session_gaps.csv` (`101` rows × `6` columns)
Logs every consecutive matched interval where `nse_session_gap > 1` (`93` with `gap = 2`, `8` with `gap = 3`; `2,265` consecutive intervals with `gap = 1` are omitted).

> [!NOTE]
> **Session Gaps ≠ Calendar-Day Gaps:** `nse_session_gap` counts **actual NSE trading sessions** (weekends and NSE holidays are already excluded from `nse_session_index`). A `missing_nse_sessions = 1` row means NSE traded once while Brent or USD/INR had no quote. Total skipped interior sessions (`109`) + `1` leading session (`2016-04-01`) = `110` missing NSE sessions.

| Field | Type | Unit | Definition / Formula |
|---|---|---|---|
| `previous_matched_date` | `str` / `datetime64` | Calendar date | Matched date immediately preceding the gap. |
| `current_matched_date` | `str` / `datetime64` | Calendar date | Matched date immediately following the gap. |
| `previous_nse_session_index` | `int64` | Session ID | `nse_session_index` on `previous_matched_date`. |
| `current_nse_session_index` | `int64` | Session ID | `nse_session_index` on `current_matched_date`. |
| `nse_session_gap` | `int64` | NSE sessions | `current_nse_session_index - previous_nse_session_index` (`2` or `3`). |
| `missing_nse_sessions` | `int64` | NSE sessions | `nse_session_gap - 1` (`1` or `2`; sums to `109`). |

### 4.2 Other Core Audit Summaries

- **`consolidation_summary.csv` (`9` rows × `10` cols):** Compares cleaned sources vs. matched columns via `dataset_name`, `value_column`, `observation_count`, `min_date`, `max_date`, `missing_values`, `duplicate_dates`, `min_value`, `max_value`, and `dates_excluded_by_inner_join`.
- **`final_validation_summary.csv` (`5` rows × `18` cols):** Records raw vs. `[2016-04-01, 2026-03-31]` validation checks (`04_final_validation_outlier_audit.ipynb`): `dataset`, `raw_rows`, `raw_min_date`, `raw_max_date`, `outside_before_2016_04_01`, `outside_after_2026_03_31`, `total_outside_study_period`, `study_rows`, `study_min_date`, `study_max_date`, `date_dtype`, `value_dtype`, `missing_essential_fields`, `duplicate_dates`, `duplicate_date_currency_pairs`, `non_positive_values`, `study_min_value`, `study_max_value`.
- **`fx_source_construction_audit.csv` (`1` row × `11` cols):** Verifies FX bridge counts inside `[2016-04-01, 2026-03-31]`: `study_period_start` (`2016-04-01`), `study_period_end` (`2026-03-31`), `rbi_observations` (`1509`), `fbil_observations` (`1307`), `dates_supplied_by_rbi` (`1509`), `dates_supplied_by_fbil` (`907`), `overlapping_dates` (`400`), `overlapping_dates_with_different_rates` (`0`), `final_unique_date_count` (`2416`), `fx_min_date` (`2016-04-04`), `fx_max_date` (`2026-03-30`).

---

## 5. Key Interpretation & Calendar Limitations

1. **Strict inner join (`2,367` dates):** Drops `172` Brent, `49` FX, and `110` NSE dates with partial coverage.
2. **No forward-filling:** Prevents synthetic zero-return days.
3. **Distinct market calendars:** International Brent, Indian bank/FX, and NSE equity (including `10` weekend sessions) follow separate holiday schedules (`101` intervals have `nse_session_gap > 1`).
4. **`brent_inr` is a derived proxy:** Combines EIA spot USD prices with `1:30 PM` IST FX rates, not synchronized domestic crude quotes.
5. **TRI ≠ NTRI:** `nifty50_tri` and `nifty500_tri` reflect gross reinvested dividends before tax.
6. **Boundary dates:** Study scope is `2016-04-01` to `2026-03-31`; matched data starts `2016-04-04` and ends `2026-03-30`.
7. **Outliers retained:** All `99` `3 × IQR` outliers remain unmodified.
