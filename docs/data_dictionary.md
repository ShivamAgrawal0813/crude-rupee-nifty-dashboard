# Data Dictionary

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Stage:** Day 2, Activity 5 — Data Dictionary  
**Methodology Reference:** [`docs/data_consolidation_methodology.md`](data_consolidation_methodology.md)  
**Study Period:** `2016-04-01` to `2026-03-31` (effective matched window: `2016-04-04` to `2026-03-30`; latest available NSE observation: `2026-03-30`)

---

## 1. File Inventory Overview

This dictionary covers the **7 interim datasets** in `data/interim/`, the **final compiled dataset** in `data/processed/crude_rupee_nifty_compiled.csv`, and **4 core data-quality audit reports** in `reports/data_quality/`. Raw inputs in `data/raw/` remain unmodified.

| File Path | Category | Rows | Columns | Date Span |
|---|---|---:|---:|---|
| `data/interim/cleaned_brent.csv` | Cleaned Source | 2,539 | 3 | `2016-04-01` to `2026-03-31` |
| `data/interim/cleaned_usdinr.csv` | Cleaned Source (RBI + FBIL) | 2,416 | 3 | `2016-04-04` to `2026-03-30` |
| `data/interim/cleaned_nifty50.csv` | Cleaned Source | 2,477 | 3 | `2016-04-01` to `2026-03-30` |
| `data/interim/cleaned_nifty500.csv` | Cleaned Source | 2,477 | 3 | `2016-04-01` to `2026-03-30` |
| `data/interim/nse_session_calendar.csv` | Calendar Reference | 2,477 | 2 | `2016-04-01` to `2026-03-30` |
| `data/interim/matched_price_dataset.csv` | Consolidated Dataset | 2,367 | 7 | `2016-04-04` to `2026-03-30` |
| `data/interim/matched_price_dataset_with_session_index.csv` | Consolidated + Session Index | 2,367 | 8 | `2016-04-04` to `2026-03-30` |
| `data/processed/crude_rupee_nifty_compiled.csv` | **Final Compiled Dataset** | 2,367 | 8 | `2016-04-04` to `2026-03-30` |
| `reports/data_quality/consolidation_summary.csv` | Diagnostic Report | 9 | 10 | `2016-04-01` to `2026-03-31` |
| `reports/data_quality/matched_dataset_session_gaps.csv` | Diagnostic Report | 101 | 6 | `2016-04-07` to `2026-03-20` |
| `reports/data_quality/final_validation_summary.csv` | Diagnostic Report | 5 | 18 | Raw & study-period audit |
| `reports/data_quality/fx_source_construction_audit.csv` | Diagnostic Report | 1 | 11 | `2016-04-01` to `2026-03-31` |

> **Data type note:** In CSV files, calendar dates are stored as ISO-8601 `YYYY-MM-DD` strings (`str` on plain `pd.read_csv()`) and parsed to `datetime64` when loaded with `parse_dates=[...]`.

---

## 2. Cleaned Individual Datasets (`data/interim/cleaned_*.csv`)

Each cleaned source file contains **3 columns**: a standardized `date`, one numeric market value column, and `source_provenance`. All four files are sorted ascending by `date`, filtered to `2016-04-01 <= date <= 2026-03-31`, and contain zero missing values, zero duplicate dates, and strictly positive numeric values.

### 2.1 `cleaned_brent.csv` (`2,539` rows)

| Field | Field Kind | Data Type | Unit | Original Source | Definition & Transformation | Notes & Limitations |
|---|---|---|---|---|---|---|
| `date` | Original (standardized) | `str` (ISO `YYYY-MM-DD`) / `datetime64` | Calendar date | EIA `RBRTEd.xls` (`Data 1`, `Date`) | Observation date parsed from Excel serial dates, sorted ascending, and filtered to `[2016-04-01, 2026-03-31]`. | European/international oil trading calendar; includes `172` dates excluded from the matched dataset (`122` on NSE holidays, `49` on FX holidays, plus `2026-03-31`). |
| `brent_usd` | Original | `float64` | USD per barrel | EIA `RBRTEd.xls` (`Europe Brent Spot Price FOB (Dollars per Barrel)`) | Daily Europe Brent Spot Price FOB in US dollars per barrel (`9.12` to `133.18`). | No forward-filling or outlier removal applied (retains March–May 2020 and 2022/2026 spikes). |
| `source_provenance` | Metadata | `str` | Text label | Assigned during cleaning | Constant string `'EIA RBRTEd.xls'` identifying the raw workbook. | Records file-level origin. |

### 2.2 `cleaned_usdinr.csv` (`2,416` rows)

| Field | Field Kind | Data Type | Unit | Original Source | Definition & Transformation | Notes & Limitations |
|---|---|---|---|---|---|---|
| `date` | Original (standardized) | `str` (ISO `YYYY-MM-DD`) / `datetime64` | Calendar date | RBI `BankWise.xls` (`%d/%m/%Y`) & FBIL `Reference Rates.csv` (`%d %b %Y`) | Observation date parsed explicitly, sorted ascending, and filtered to `[2016-04-01, 2026-03-31]`. | Starts `2016-04-04` (`2016-04-01` was an Indian bank holiday). Omits Indian bank holidays and NSE weekend sessions. |
| `usdinr` | Original (consolidated) | `float64` | INR per 1 USD | RBI `USD (INR / 1 USD)` & FBIL `Rate` (filtered to `INR / 1 USD`) | Daily reference exchange rate in Indian Rupees per 1 US Dollar (`63.3482` to `94.6543`). | Constructed via RBI-primary + FBIL-bridge policy (see Section 2.5). FBIL's `'INR/1 USD'` spacing variant (`12` rows in Jan–Feb 2021) was normalized before filtering; non-USD currencies (`GBP`, `EUR`, `100 JPY`) were excluded. |
| `source_provenance` | Metadata | `str` | Categorical label | Assigned during FX construction | Origin of each row's FX quote: `'RBI'` (`1,509` rows) or `'FBIL'` (`907` rows). | Distinguishes primary RBI records from FBIL gap-bridging records (unlike NSE files, where `source_provenance` stores CSV filenames). |

### 2.3 `cleaned_nifty50.csv` (`2,477` rows)

| Field | Field Kind | Data Type | Unit | Original Source | Definition & Transformation | Notes & Limitations |
|---|---|---|---|---|---|---|
| `date` | Original (standardized) | `str` (ISO `YYYY-MM-DD`) / `datetime64` | Calendar date | NSE `nifty50/*.csv` (`Date`, `%d %b %Y`) | Active NSE equity trading session date across 10 financial-year CSVs (`2016-04-01` to `2026-03-30`), sorted ascending. | Includes `10` legitimate special weekend trading sessions (e.g., Diwali Muhurat trading and Union Budget Saturdays). |
| `nifty50_tri` | Original | `float64` | Index points | NSE `nifty50/*.csv` (`Total Returns Index`) | Daily Nifty 50 Total Returns Index (TRI) value (`10,069.36` to `39,632.99`). | Represents **TRI** (gross dividends reinvested), **not** `Net Total Return Index` (NTRI). |
| `source_provenance` | Metadata | `str` | Filename | NSE raw filenames (`NIFTY 50_Historical_TR_*.csv`) | Exact yearly raw CSV filename from which the observation was loaded. | Enables full row-level traceability back to the 10 yearly downloads. |

### 2.4 `cleaned_nifty500.csv` (`2,477` rows)

| Field | Field Kind | Data Type | Unit | Original Source | Definition & Transformation | Notes & Limitations |
|---|---|---|---|---|---|---|
| `date` | Original (standardized) | `str` (ISO `YYYY-MM-DD`) / `datetime64` | Calendar date | NSE `nifty500/*.csv` (`Date`, `%d %b %Y`) | Active NSE equity trading session date across 10 financial-year CSVs (`2016-04-01` to `2026-03-30`), sorted ascending. | Date set is 100% identical to `cleaned_nifty50.csv` (`2,477 / 2,477` matching dates). |
| `nifty500_tri` | Original | `float64` | Index points | NSE `nifty500/*.csv` (`Total Returns Index`) | Daily Nifty 500 Total Returns Index (TRI) value (`9,064.79` to `38,658.58`). | Represents **TRI** (gross dividends reinvested), **not** NTRI. |
| `source_provenance` | Metadata | `str` | Filename | NSE raw filenames (`NIFTY 500_Historical_TR_*.csv`) | Exact yearly raw CSV filename from which the observation was loaded. | Enables row-level traceability back to the 10 yearly downloads. |

### 2.5 USD/INR Source Construction Policy (`cleaned_usdinr.csv`)
- **RBI as primary source:** All `1,509` valid RBI USD/INR observations (`data/raw/BankWise.xls`) inside `[2016-04-01, 2026-03-31]` are retained unmodified (`source_provenance = 'RBI'`).
- **FBIL as historical bridge:** RBI's `BankWise.xls` contains a `15`-day gap (`2018-07-09` to `2018-07-24`), a `1,358`-day gap (`2018-07-24` to `2022-04-12`), and `1` missing weekday (`2022-08-12`). FBIL (`data/raw/Reference Rates.csv`, `1,307` USD/INR observations from `2018-07-10` to `2023-12-01`) supplies **`907`** observations strictly for dates absent from RBI (`source_provenance = 'FBIL'`).
- **Overlap verification:** Across all **`400`** overlapping dates (`2018-07-24` plus `2022-04-12` to `2023-12-01`), RBI and FBIL rates match **100% identically** (`0` discrepancies).
- **No forward-filling:** Missing Indian bank holidays and weekend dates are left absent rather than carried forward.

---

## 3. NSE Trading-Session Calendar (`data/interim/nse_session_calendar.csv`)

This reference table defines the actual NSE trading-session sequence (`2,477` rows, `2016-04-01` to `2026-03-30`) derived from `cleaned_nifty50.csv` (verified identical to `cleaned_nifty500.csv`).

| Field | Field Kind | Data Type | Unit | Original Source | Definition & Transformation | Notes & Limitations |
|---|---|---|---|---|---|---|
| `date` | Original (standardized) | `str` (ISO `YYYY-MM-DD`) / `datetime64` | Calendar date | `cleaned_nifty50.csv` | Every actual NSE trading session date from `2016-04-01` to `2026-03-30` in ascending chronological order. | Built directly from observed NSE trading dates rather than weekday rules, preserving all `10` weekend trading sessions. |
| `nse_session_index` | Derived (reference index) | `int64` | Sequential session count (`0` to `2,476`) | Generated in `05_source_cleaning_and_price_consolidation.ipynb` | Zero-based integer counter assigned sequentially (`0, 1, 2, ..., 2476`) to each NSE trading session. | Full calendar spans `0..2476` (`2,477` sessions); the matched dataset retains `2,367` of these indices (`1..2476`, omitting `110` sessions). |

---

## 4. Consolidated & Matched Price Datasets

- `data/interim/matched_price_dataset.csv` (`2,367` rows × **7 columns**) contains the strict four-way inner join on `date` plus derived `brent_inr`.
- `data/interim/matched_price_dataset_with_session_index.csv` and `data/processed/crude_rupee_nifty_compiled.csv` (`2,367` rows × **8 columns**) add `nse_session_index` from `nse_session_calendar.csv`.

| Field | Present In | Field Kind | Data Type | Unit | Original Source | Definition & Formula / Transformation | Notes & Limitations |
|---|---|---|---|---|---|---|---|
| `date` | Both matched files | Original (key) | `str` (ISO `YYYY-MM-DD`) / `datetime64` | Calendar date | Inner join of EIA, RBI/FBIL, and NSE | Calendar date on which all four original financial series have valid observations (`2016-04-04` to `2026-03-30`). | Represents a common calendar date, **not** identical intraday timestamps across London/Europe oil markets, `1:30 PM` IST FX fixing, and `3:30 PM` IST NSE close. |
| `brent_usd` | Both matched files | Original | `float64` | USD per barrel | `cleaned_brent.csv` (EIA `RBRTEd.xls`) | Europe Brent Spot Price FOB in US dollars per barrel (`9.12` to `133.18`). | `172` Brent dates in `[2016-04-01, 2026-03-31]` are excluded by the inner join. |
| `usdinr` | Both matched files | Original (consolidated) | `float64` | INR per 1 USD | `cleaned_usdinr.csv` (RBI & FBIL) | Official daily USD/INR reference rate (`63.3482` to `94.6543`). | `49` FX dates are excluded because Brent had no spot quote on those dates. |
| `brent_inr` | Both matched files | **Derived** | `float64` | INR per barrel | Derived from `brent_usd` & `usdinr` | Calculated row-by-row as: `brent_inr = brent_usd * usdinr` (`699.0626` to `11,536.4661`). | Analytical INR-denominated oil proxy, not a live synchronized domestic Indian crude futures quote. |
| `nifty50_tri` | Both matched files | Original | `float64` | Index points | `cleaned_nifty50.csv` (NSE) | Nifty 50 Total Returns Index (`10,069.36` to `39,632.99`). | Gross dividend-reinvested TRI (not NTRI); `110` NSE sessions are excluded by the inner join. |
| `nifty500_tri` | Both matched files | Original | `float64` | Index points | `cleaned_nifty500.csv` (NSE) | Nifty 500 Total Returns Index (`9,064.79` to `38,658.58`). | Gross dividend-reinvested TRI (not NTRI); `110` NSE sessions are excluded by the inner join. |
| `source_provenance` | Both matched files | Metadata | `str` | Categorical label | `cleaned_usdinr.csv` (RBI / FBIL) | Identifies the source of `usdinr` on each matched row: `'RBI'` (`1,476` rows) or `'FBIL'` (`891` rows). | Tracks FX provenance only; Brent and NSE provenance are constant or stored in `cleaned_nifty*.csv`. |
| `nse_session_index` | `matched_price_dataset_with_session_index.csv` & `crude_rupee_nifty_compiled.csv` | Derived (reference index) | `int64` | Sequential session count (`1` to `2,476`) | `nse_session_calendar.csv` | Exact zero-based NSE session index mapped by `date` via one-to-one merge. | Matched rows start at `1` (`2016-04-04`) because NSE session `0` (`2016-04-01`) lacked an RBI FX quote; `109` interior sessions are also skipped. |

---

## 5. Data-Quality & Audit Reports (`reports/data_quality/`)

### 5.1 `matched_dataset_session_gaps.csv` (`101` rows × `6` columns)
Records every pair of consecutive rows in `matched_price_dataset_with_session_index.csv` where `nse_session_gap > 1` (i.e., one or more actual NSE equity sessions occurred between two matched observations without appearing in the matched dataset).

| Field | Field Kind | Data Type | Unit / Format | Definition & Formula | Notes & Limitations |
|---|---|---|---|---|---|
| `previous_matched_date` | Diagnostic | `str` (`YYYY-MM-DD`) / `datetime64` | Calendar date | Matched observation date immediately before the gap. | Always present in `matched_price_dataset.csv`. |
| `current_matched_date` | Diagnostic | `str` (`YYYY-MM-DD`) / `datetime64` | Calendar date | Matched observation date immediately after the gap. | Always present in `matched_price_dataset.csv`. |
| `previous_nse_session_index` | Diagnostic | `int64` | Session index | `nse_session_index` of `previous_matched_date`. | From `nse_session_calendar.csv`. |
| `current_nse_session_index` | Diagnostic | `int64` | Session index | `nse_session_index` of `current_matched_date`. | From `nse_session_calendar.csv`. |
| `nse_session_gap` | Diagnostic | `int64` | NSE trading sessions | `nse_session_gap = current_nse_session_index - previous_nse_session_index`. | `1` = consecutive NSE sessions (`2,265` intervals, omitted from this gap file); `2` = 1 skipped NSE session (`93` rows); `3` = 2 skipped NSE sessions (`8` rows). |
| `missing_nse_sessions` | Diagnostic | `int64` | NSE trading sessions | `missing_nse_sessions = nse_session_gap - 1`. | Sums to `109` interior missing NSE sessions (`93 * 1 + 8 * 2`). Combined with `1` leading session (`2016-04-01`), explains all `110` missing NSE sessions. |

> **Session gaps vs. missing calendar dates:** `nse_session_gap` counts **NSE equity trading sessions**, not calendar days (weekends and NSE holidays are already excluded from `nse_session_index`). A `missing_nse_sessions = 1` row means NSE was open once between `previous_matched_date` and `current_matched_date`, while Brent or USD/INR had no quote on that session.

### 5.2 `consolidation_summary.csv` (`9` rows × `10` columns)
Compares row counts, date spans, quality checks, and inner-join exclusions across the 4 cleaned source files and the 5 numeric value series in `matched_price_dataset.csv`.

| Field | Data Type | Definition |
|---|---|---|
| `dataset_name` | `str` | Source dataset or matched-dataset series label (e.g., `'cleaned_brent'`, `'matched_price_dataset (brent_inr)'`). |
| `value_column` | `str` | Name of the numeric value column summarized (`brent_usd`, `usdinr`, `brent_inr`, `nifty50_tri`, `nifty500_tri`). |
| `observation_count` | `int64` | Total rows in that dataset (`2,539` Brent, `2,416` FX, `2,477` Nifty, `2,367` matched). |
| `min_date` | `str` (`YYYY-MM-DD`) | Earliest date in the dataset (`2016-04-01` or `2016-04-04`). |
| `max_date` | `str` (`YYYY-MM-DD`) | Latest date in the dataset (`2026-03-30` or `2026-03-31`). |
| `missing_values` | `int64` | Count of null values across key analytical columns (`0` across all rows). |
| `duplicate_dates` | `int64` | Count of duplicate `date` entries (`0` across all rows). |
| `min_value` | `float64` | Minimum observed numeric value (rounded to 4 decimal places). |
| `max_value` | `float64` | Maximum observed numeric value (rounded to 4 decimal places). |
| `dates_excluded_by_inner_join` | `int64` | Count of unique dates in the cleaned dataset absent from `matched_price_dataset.csv` (`172` Brent, `49` FX, `110` Nifty, `0` matched). |

### 5.3 `final_validation_summary.csv` (`5` rows × `18` columns)
Records pre-cleaning raw vs. study-period (`[2016-04-01, 2026-03-31]`) validation counts from `04_final_validation_outlier_audit.ipynb`.

| Field | Data Type | Definition |
|---|---|---|
| `dataset` | `str` | Raw source label (`Brent Crude (EIA)`, `USD/INR (RBI)`, `USD/INR (FBIL)`, `Nifty 50 TRI (NSE)`, `Nifty 500 TRI (NSE)`). |
| `raw_rows` | `int64` | Total rows in the unmodified raw source before study-period filtering. |
| `raw_min_date` | `str` (`YYYY-MM-DD`) | Earliest date in the raw source. |
| `raw_max_date` | `str` (`YYYY-MM-DD`) | Latest date in the raw source. |
| `outside_before_2016_04_01` | `int64` | Raw rows strictly before `2016-04-01`. |
| `outside_after_2026_03_31` | `int64` | Raw rows strictly after `2026-03-31`. |
| `total_outside_study_period` | `int64` | Sum of `outside_before_2016_04_01` and `outside_after_2026_03_31`. |
| `study_rows` | `int64` | Rows inside `[2016-04-01, 2026-03-31]`. |
| `study_min_date` | `str` (`YYYY-MM-DD`) | Earliest observation inside the study period. |
| `study_max_date` | `str` (`YYYY-MM-DD`) | Latest observation inside the study period. |
| `date_dtype` | `str` | Pandas datetime dtype verified during validation (`datetime64[us]`). |
| `value_dtype` | `str` | Pandas numeric dtype verified during validation (`float64`). |
| `missing_essential_fields` | `int64` | Missing/unparsed date or value count (`0` across all sources). |
| `duplicate_dates` | `int64` | Duplicate dates inside the study period (`0`). |
| `duplicate_date_currency_pairs` | `int64` | Duplicate `(Date, normalized_currency)` pairs in FBIL (`0`; `0` placeholder for single-series sources). |
| `non_positive_values` | `int64` | Values `<= 0` inside the study period (`0`). |
| `study_min_value` | `float64` | Minimum numeric value inside the study period. |
| `study_max_value` | `float64` | Maximum numeric value inside the study period. |

### 5.4 `fx_source_construction_audit.csv` (`1` row × `11` columns)
Summarizes the RBI-primary + FBIL-bridge FX verification inside `[2016-04-01, 2026-03-31]`.

| Field | Data Type | Value | Definition |
|---|---|---|---|
| `study_period_start` | `str` (`YYYY-MM-DD`) | `'2016-04-01'` | Start of study period filter. |
| `study_period_end` | `str` (`YYYY-MM-DD`) | `'2026-03-31'` | End of study period filter. |
| `rbi_observations` | `int64` | `1509` | Valid RBI USD/INR rows inside the study period. |
| `fbil_observations` | `int64` | `1307` | Valid FBIL USD/INR rows inside the study period. |
| `dates_supplied_by_rbi` | `int64` | `1509` | Rows contributed by RBI to `cleaned_usdinr.csv`. |
| `dates_supplied_by_fbil` | `int64` | `907` | Bridge rows contributed by FBIL where RBI had no quote. |
| `overlapping_dates` | `int64` | `400` | Dates present in both RBI and FBIL inside the study period. |
| `overlapping_dates_with_different_rates` | `int64` | `0` | Overlapping dates where RBI and FBIL rates differed (`0`). |
| `final_unique_date_count` | `int64` | `2416` | Unique dates in `cleaned_usdinr.csv` (`1509 + 907`). |
| `fx_min_date` | `str` (`YYYY-MM-DD`) | `'2016-04-04'` | Earliest date in `cleaned_usdinr.csv`. |
| `fx_max_date` | `str` (`YYYY-MM-DD`) | `'2026-03-30'` | Latest date in `cleaned_usdinr.csv`. |

---

## 6. Key Interpretation & Calendar Limitations

1. **Strict inner join (`2,367` dates):** Only calendar dates with valid observations across all four original series appear in `matched_price_dataset.csv` and `matched_price_dataset_with_session_index.csv`.
2. **No forward-filling:** Missing dates from any market are never carried forward or interpolated, avoiding artificial zero-return observations.
3. **Different market calendars:** International Brent trading (`2,539` dates), Indian bank/FX reference publishing (`2,416` dates), and NSE equity trading (`2,477` dates, including `10` weekend sessions) follow distinct holiday schedules, leaving `110` NSE sessions absent from the matched dataset and `101` intervals with `nse_session_gap > 1`.
4. **`brent_inr` is a derived analytical proxy:** Calculated as `brent_usd * usdinr`, it combines an EIA European Brent spot price with a `1:30 PM` IST FX reference rate rather than representing a synchronized domestic crude quote.
5. **TRI vs. NTRI:** `nifty50_tri` and `nifty500_tri` are gross Total Returns Index series (including reinvested dividends before tax), not Net Total Return Index (NTRI) values.
6. **Study-period boundary:** The project covers `2016-04-01` to `2026-03-31`, with the latest NSE observation on `2026-03-30` (`2026-03-31` was an NSE holiday) and the earliest matched observation on `2016-04-04` (`2016-04-01` lacked an RBI FX quote).
7. **Outliers retained:** All `99` statistical `3 × IQR` outlier observations flagged in Activity 3.4 remain unmodified in the interim datasets.
