# Data Dictionary

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Study Period:** `2016-04-01` to `2026-03-31` *(effective matched span: `2016-04-04` to `2026-03-30`; latest NSE date: `2026-03-30`)*  
**Consolidation Methodology:** [`docs/data_consolidation_methodology.md`](data_consolidation_methodology.md)  
**Return Methodology:** [`docs/return_construction_methodology.md`](return_construction_methodology.md)  
**Analysis Methodology:** [`docs/analysis_methodology.md`](analysis_methodology.md)

> **Key Conventions**
> - **Dates:** Stored as ISO `YYYY-MM-DD` strings in CSVs and parsed as `datetime64` in pandas.
> - **No Imputation:** Strict inner join across all 4 sources; zero forward-filling or interpolation.
> - **Equity Benchmark:** Both `nifty50_tri` and `nifty500_tri` use the supplied NSE `Total Returns Index` (`TRI`) fields—**not** `NTRI` or a price-only index—because TRI reflects dividends reinvested (`TRI >= NTRI` verified across 100% of observations).
> - **USD/INR Construction:** **RBI primary** (`1,509` rows) + **FBIL bridge** (`907` rows); `400` overlapping dates match identically (`0` discrepancies).

---

## 1. File Inventory

| File Path | Role | Rows | Cols | Date Span |
|---|---|---:|---:|---|
| **`data/processed/crude_rupee_nifty_compiled.csv`** | **Final Compiled Price Dataset** | **2,367** | **8** | `2016-04-04` to `2026-03-30` |
| `data/processed/daily_returns.csv` | Consecutive-Session Daily Log Returns | 2,265 | 16 | `2016-04-05` to `2026-03-30` |
| `data/processed/weekly_returns.csv` | Friday-Ending Weekly Log Returns (`W-FRI`) | 520 | 17 | `2016-04-13` to `2026-03-27` |
| `data/processed/monthly_returns.csv` | Calendar Month-End Log Returns (`M`) | 119 | 17 | `2016-05-31` to `2026-03-30` |
| `data/processed/annual_returns.csv` | Indian FY Log Returns (`Y-MAR`) | 9 | 17 | `2018-03-28` to `2026-03-30` |
| `data/interim/matched_price_dataset_with_session_index.csv` | Matched + Session Index *(interim copy)* | 2,367 | 8 | `2016-04-04` to `2026-03-30` |
| `data/interim/matched_price_dataset.csv` | Strict 4-Way Matched Prices | 2,367 | 7 | `2016-04-04` to `2026-03-30` |
| `data/interim/nse_session_calendar.csv` | NSE Trading-Session Reference | 2,477 | 2 | `2016-04-01` to `2026-03-30` |
| `data/interim/cleaned_brent.csv` | Cleaned EIA Brent USD | 2,539 | 3 | `2016-04-01` to `2026-03-31` |
| `data/interim/cleaned_usdinr.csv` | Cleaned RBI + FBIL USD/INR | 2,416 | 3 | `2016-04-04` to `2026-03-30` |
| `data/interim/cleaned_nifty50.csv` | Cleaned NSE Nifty 50 TRI | 2,477 | 3 | `2016-04-01` to `2026-03-30` |
| `data/interim/cleaned_nifty500.csv` | Cleaned NSE Nifty 500 TRI | 2,477 | 3 | `2016-04-01` to `2026-03-30` |
| `reports/data_quality/matched_dataset_session_gaps.csv` | Multi-Session Gap Diagnostics | 101 | 6 | `2016-04-07` to `2026-03-20` |
| `reports/data_quality/consolidation_summary.csv` | Source vs. Matched Summary | 9 | 10 | `2016-04-01` to `2026-03-31` |
| `reports/data_quality/activity_4_final_validation.csv` | Consolidation Programmatic Validation | 10 | 8 | `2016-04-01` to `2026-03-31` |
| `reports/data_quality/daily_excluded_multigap_intervals.csv` | Excluded Multi-Session Daily Intervals | 101 | 11 | `2016-04-07` to `2026-03-20` |
| `reports/data_quality/return_construction_summary.csv` | Return Construction Summary | 20 | 12 | `2016-04-05` to `2026-03-30` |
| `reports/data_quality/final_validation_summary.csv` | Pre-Cleaning Raw Audit Summary | 5 | 18 | Raw & study window |
| `reports/data_quality/fx_source_construction_audit.csv` | RBI + FBIL Bridge Audit | 1 | 11 | `2016-04-01` to `2026-03-31` |
| `reports/data_quality/cross_source_coverage_summary.csv` | Calendar Coverage Summary (`03`) | 6 | 7 | Full raw & `2016-04-01`+ |
| `reports/data_quality/cross_source_date_comparison.csv` | Pairwise Date Intersections (`03`) | 12 | 10 | `2016-04-01`+ & shared NSE |
| `reports/data_quality/cross_source_calendar_gaps.csv` | Source Calendar Gaps `> 4` Days (`03`) | 46 | 8 | `2016-04-01`+ |
| `reports/data_quality/nse_weekend_sessions.csv` | Special NSE Weekend Trading Dates (`03`) | 10 | 11 | `2016-10-30` to `2026-02-01` |
| `reports/data_quality/outlier_summary.csv` | `3 × IQR` Return Screening Summary (`04`) | 4 | 18 | `2016-04-01` to `2026-03-31` |
| `reports/data_quality/outlier_flags.csv` | `3 × IQR` Flagged Daily Returns (`04`) | 99 | 12 | `2016-04-01` to `2026-03-31` |
| `reports/analysis/*_correlation_matrix.csv` *(4 files)* | 5×5 Pearson Correlation Matrices | 5 | 6 | Daily, Weekly, Monthly, Annual |
| `reports/analysis/correlation_sample_counts.csv` | Pairwise Correlations, CIs & Counts | 40 | 12 | All 4 return frequencies |
| `reports/analysis/rolling_correlations.csv` | Session-Continuous 60/180 Rolling Corr. | 2,477 | 23 | `2016-04-01` to `2026-03-30` |
| `reports/analysis/lead_lag_correlations.csv` | NSE-Session Lag Cross-Correlations | 246 | 18 | Lags `-20..+20`, 6 core pairs |
| `reports/analysis/regime_classification.csv` | Daily Pre-`t` Regime Classifications | 2,265 | 14 | `2016-04-05` to `2026-03-30` |
| `reports/analysis/regime_comparison.csv` | Regime Correlation & Bootstrap Tests | 18 | 29 | Crude, Rupee, Volatility regimes |
| `reports/analysis/sensitivity_regression_results.csv` | OLS, HC3 & HAC Regression Estimates | 14 | 23 | Models `M1`–`M6` (`n = 2,265`) |
| `reports/analysis/regression_diagnostics.csv` | Residual & Heteroskedasticity Tests | 6 | 21 | Models `M1`–`M6` (`n = 2,265`) |
| `reports/analysis/event_research_shortlist.csv` | Day 5 Shortlisted Event Periods | 9 | 8 | `2017-05-12` to `2026-03-30` |
| `reports/analysis/verified_event_timeline.csv` | Verified Historical Event Timeline | 24 | 15 | `2017-05-25` to `2026-03-11` |
| `reports/analysis/event_research_sources.csv` | Verified Source Register (`SRC-01`–`30`) | 30 | 7 | `2017-05-25` to `2026-04-07` |

---

## 2. Final Compiled & Matched Datasets

Applies to **`data/processed/crude_rupee_nifty_compiled.csv`** (`8` cols), **`data/interim/matched_price_dataset_with_session_index.csv`** (`8` cols), and **`data/interim/matched_price_dataset.csv`** (`7` cols, without `nse_session_index`).

| Field | Kind | Type | Unit | Original Source | Definition / Formula | Notes & Limitations |
|---|---|---|---|---|---|---|
| `date` | Original (key) | `str` / `datetime64` | Calendar date | 4-way inner join | Common date where Brent, FX, Nifty 50, and Nifty 500 all have observations (`2016-04-04` to `2026-03-30`). | Same calendar date, **not** identical intraday timestamps across markets. |
| `brent_usd` | Original | `float64` | USD / barrel | EIA `RBRTEd.xls` (`Data 1`) | Europe Brent Spot Price FOB (`9.12` to `133.18`). | Excludes `172` Brent dates lacking NSE/FX match; retains COVID-19/2022/2026 spikes. |
| `usdinr` | Original (consolidated) | `float64` | INR / 1 USD | RBI `BankWise.xls` + FBIL `Reference Rates.csv` | Daily USD/INR reference rate (`63.3482` to `94.6543`), RBI primary + FBIL bridge. | Excludes `49` FX dates lacking Brent quote; omits Indian bank holidays & weekends. |
| **`brent_inr`** | **Derived** | `float64` | INR / barrel | `brent_usd` & `usdinr` | **`brent_inr = brent_usd * usdinr`** (`699.0626` to `11,536.4661`). | Analytical INR proxy (`1:30 PM` IST FX × Europe spot), not a synchronized domestic crude quote. |
| `nifty50_tri` | Original | `float64` | Index points | NSE `nifty50/*.csv` (`Total Returns Index`) | Nifty 50 Total Returns Index (`10,069.36` to `39,632.99`). | Dividends-reinvested **TRI** (not `NTRI` or price-only); `110` NSE sessions absent from matched set. |
| `nifty500_tri` | Original | `float64` | Index points | NSE `nifty500/*.csv` (`Total Returns Index`) | Nifty 500 Total Returns Index (`9,064.79` to `38,658.58`). | Dividends-reinvested **TRI** (not `NTRI` or price-only); identical dates to Nifty 50. |
| `source_provenance` | Metadata | `str` | Label | FX construction | Origin of `usdinr` on matched rows: `'RBI'` (`1,476` rows) or `'FBIL'` (`891` rows). | Tracks FX provenance only. |
| `nse_session_index` | Derived index *(8-col files only)* | `int64` | Session ID (`1..2476`) | `nse_session_calendar.csv` | Zero-based NSE equity session counter mapped 1:1 by `date`. | Starts at `1` (`2016-04-04`); session `0` (`2016-04-01`) lacked RBI FX; `109` interior sessions skipped. |

---

## 3. Return Datasets (`data/processed/*_returns.csv`)

Generated by `src/build_returns.py` from `data/processed/crude_rupee_nifty_compiled.csv`. All return columns use natural logarithmic returns (`ln(P_t / P_{t-1})`) and preserve `brent_usd`, `usdinr`, `brent_inr`, `nifty50_tri`, `nifty500_tri`, and `source_provenance` as defined in Section 2.

### 3.1 `daily_returns.csv` (`2,265` rows × `16` columns)
Retains only consecutive NSE sessions (`nse_session_gap == 1`); `1` anchor row (`2016-04-04`) and `101` multi-session intervals are excluded.

| Field | Kind | Type | Unit | Source / Derivation |
|---|---|---|---|---|
| `date`, `prev_date` | Keys | `str` / `datetime64` | Calendar date | Current (`2016-04-05..2026-03-30`) and immediately preceding matched date. |
| `nse_session_index`, `prev_nse_session_index` | Indices | `int64` | Session ID | Current and previous `nse_session_index` from `crude_rupee_nifty_compiled.csv`. |
| `nse_session_gap` | Diagnostic | `int64` | NSE sessions | `nse_session_index - prev_nse_session_index` (filtered strictly to `1`). |
| `<series>_log_return` *(5 cols)* | Derived | `float64` | Log return (dimensionless) | `ln(series[date] / series[prev_date])` for `brent_usd`, `usdinr`, `brent_inr`, `nifty50_tri`, `nifty500_tri`. |

### 3.2 Period-End Returns (`weekly_returns.csv`, `monthly_returns.csv`, `annual_returns.csv`, `17` columns each)
Each file retains the last available matched observation per period (`W-FRI` `520` rows; `M` `119` rows; `Y-MAR` `9` rows for `FY 2017-18`..`FY 2025-26` using `FY 2016-17` anchor ending `2017-03-31`).

| Field | Kind | Type | Unit | Source / Derivation |
|---|---|---|---|---|
| `period`, `prev_period` | Keys | `str` | Period label | Period identifier and prior period identifier (e.g., `2016-04-09/2016-04-15`, `2016-05`, or `FY 2017-18`). |
| `date`, `prev_date` | Keys | `str` / `datetime64` | Calendar date | Actual last matched observation date of `period` and `prev_period`. |
| `period_first_date` | Metadata | `str` / `datetime64` | Calendar date | Earliest matched observation date falling inside `period`. |
| `obs_in_period` | Metadata | `int64` | Observations | Count of matched daily observations inside `period`. |
| `<series>_log_return` *(5 cols)* | Derived | `float64` | Log return (dimensionless) | `ln(series[date] / series[prev_date])` between consecutive period-end closing levels. |

---

## 4. Cleaned Individual Datasets & NSE Session Calendar (`data/interim/`)

All four `cleaned_*.csv` files are sorted ascending, filtered to `[2016-04-01, 2026-03-31]`, and have `0` nulls, `0` duplicates, and strictly positive values.

| Dataset (Rows) | Columns | Type | Unit | Original Source & Transformation | Notes & `source_provenance` Meaning |
|---|---|---|---|---|---|
| `cleaned_brent.csv` (`2,539`) | `date`, `brent_usd`, `source_provenance` | `str`/`datetime64`, `float64`, `str` | Date, USD/bbl, label | EIA `RBRTEd.xls` (`Data 1`, `skiprows=2`), Excel dates parsed, filtered `[2016-04-01, 2026-03-31]`. | `source_provenance` = `'EIA RBRTEd.xls'`. Includes `172` dates outside matched set. |
| `cleaned_usdinr.csv` (`2,416`) | `date`, `usdinr`, `source_provenance` | `str`/`datetime64`, `float64`, `str` | Date, INR/1 USD, label | RBI (`%d/%m/%Y`, `1,509` rows) + FBIL (`skiprows=2`, `%d %b %Y`, normalized `'INR/1 USD'`→`'INR / 1 USD'`, `907` bridge rows). | `source_provenance` = `'RBI'` or `'FBIL'`. Excludes `GBP`/`EUR`/`100 JPY`; `400` overlaps match `100%`. |
| `cleaned_nifty50.csv` (`2,477`) | `date`, `nifty50_tri`, `source_provenance` | `str`/`datetime64`, `float64`, `str` | Date, index pts, filename | 10 yearly NSE CSVs (`%d %b %Y`), `Total Returns Index` (`TRI`, not `NTRI`). | `source_provenance` = exact yearly CSV filename; includes `10` NSE weekend sessions. |
| `cleaned_nifty500.csv` (`2,477`) | `date`, `nifty500_tri`, `source_provenance` | `str`/`datetime64`, `float64`, `str` | Date, index pts, filename | 10 yearly NSE CSVs (`%d %b %Y`), `Total Returns Index` (`TRI`, not `NTRI`). | `source_provenance` = exact yearly CSV filename; `100%` identical dates to Nifty 50. |
| `nse_session_calendar.csv` (`2,477`) | `date`, `nse_session_index` | `str`/`datetime64`, `int64` | Date, `0..2476` | Sequential counter (`0..2476`) over actual `cleaned_nifty50.csv` dates (`2016-04-01` to `2026-03-30`). | Built from observed NSE sessions (preserving `10` weekend sessions), not weekday rules. |

---

## 5. Data-Quality & Audit Reports (`reports/data_quality/`)

### 5.1 `matched_dataset_session_gaps.csv` (`101` rows × `6` columns)
Logs every consecutive matched interval where `nse_session_gap > 1` (`93` with `gap = 2`, `8` with `gap = 3`; `2,265` consecutive intervals with `gap = 1` are omitted).

> [!NOTE]
> **Session Gaps ≠ Calendar-Day Gaps:** `nse_session_gap` counts **actual NSE trading sessions** (weekends and NSE holidays are already excluded from `nse_session_index`). A `missing_nse_sessions = 1` row means NSE traded once while Brent or USD/INR had no quote. Total skipped interior sessions (`109`: `10` special weekend NSE sessions + `99` weekday mismatches) + `1` leading session (`2016-04-01`) = `110` NSE sessions absent from the matched dataset.

| Field | Type | Unit | Definition / Formula |
|---|---|---|---|
| `previous_matched_date` | `str` / `datetime64` | Calendar date | Matched date immediately preceding the gap. |
| `current_matched_date` | `str` / `datetime64` | Calendar date | Matched date immediately following the gap. |
| `previous_nse_session_index` | `int64` | Session ID | `nse_session_index` on `previous_matched_date`. |
| `current_nse_session_index` | `int64` | Session ID | `nse_session_index` on `current_matched_date`. |
| `nse_session_gap` | `int64` | NSE sessions | `current_nse_session_index - previous_nse_session_index` (`2` or `3`). |
| `missing_nse_sessions` | `int64` | NSE sessions | `nse_session_gap - 1` (`1` or `2`; sums to `109`). |

### 5.2 `daily_excluded_multigap_intervals.csv` (`101` rows × `11` columns)
Audits the `101` consecutive matched intervals excluded from `daily_returns.csv` because `nse_session_gap > 1`. Fields: `prev_date`, `current_date`, `prev_nse_session_index`, `current_nse_session_index`, `nse_session_gap`, `missing_nse_sessions`, plus `excluded_<series>_multigap_log_change` for all five series (computed over the 2–3 session gap solely for audit traceability).

### 5.3 `return_construction_summary.csv` (`20` rows × `12` columns)
Summarizes return counts, exclusions, and extremes for all 4 frequencies × 5 series: `frequency`, `variable`, `return_column`, `input_observation_count`, `valid_return_count`, `missing_or_excluded_count`, `first_return_date`, `last_return_date`, `min_log_return`, `max_log_return`, `calculation_method`, `exclusions_and_notes`.

### 5.4 Other Core Audit Summaries

- **`activity_4_final_validation.csv` (`10` rows × `8` cols):** Final Day-2 pipeline assertions across interim/compiled/report CSVs (`dataset_name`, `row_count`, `min_date`, `max_date`, `missing_values`, `duplicate_dates`, `validation_status`, `notes`).

- **`consolidation_summary.csv` (`9` rows × `10` cols):** Compares cleaned sources vs. matched columns via `dataset_name`, `value_column`, `observation_count`, `min_date`, `max_date`, `missing_values`, `duplicate_dates`, `min_value`, `max_value`, and `dates_excluded_by_inner_join`.
- **`final_validation_summary.csv` (`5` rows × `18` cols):** Records raw vs. `[2016-04-01, 2026-03-31]` validation checks (`04_final_validation_outlier_audit.ipynb`): `dataset`, `raw_rows`, `raw_min_date`, `raw_max_date`, `outside_before_2016_04_01`, `outside_after_2026_03_31`, `total_outside_study_period`, `study_rows`, `study_min_date`, `study_max_date`, `date_dtype`, `value_dtype`, `missing_essential_fields`, `duplicate_dates`, `duplicate_date_currency_pairs`, `non_positive_values`, `study_min_value`, `study_max_value`.
- **`fx_source_construction_audit.csv` (`1` row × `11` cols):** Verifies FX bridge counts inside `[2016-04-01, 2026-03-31]`: `study_period_start` (`2016-04-01`), `study_period_end` (`2026-03-31`), `rbi_observations` (`1509`), `fbil_observations` (`1307`), `dates_supplied_by_rbi` (`1509`), `dates_supplied_by_fbil` (`907`), `overlapping_dates` (`400`), `overlapping_dates_with_different_rates` (`0`), `final_unique_date_count` (`2416`), `fx_min_date` (`2016-04-04`), `fx_max_date` (`2026-03-30`).
- **Exploratory audit reports (`03_cross_source_calendar_audit.ipynb` & `04_final_validation_outlier_audit.ipynb`):** `cross_source_coverage_summary.csv` (`6` rows), `cross_source_date_comparison.csv` (`12` rows), `cross_source_calendar_gaps.csv` (`46` rows), `nse_weekend_sessions.csv` (`10` rows), `outlier_summary.csv` (`4` rows), and `outlier_flags.csv` (`99` rows) provide diagnostic support for calendar-alignment and outlier-retention decisions.

---

## 6. Statistical Analysis Outputs (`reports/analysis/`)

Generated deterministically by `src/analyse_returns.py` from `data/processed/*_returns.csv` and `nse_session_calendar.csv`:

| File(s) | Key Fields | Unit / Type | Derivation & Scope Notes |
|---|---|---|---|
| `*_correlation_matrix.csv` *(4 files)* | `daily`, `weekly`, `monthly`, `annual` 5×5 matrices | `float64` (dimensionless) | Symmetric Pearson `r` across all 5 log-return series (`n = 2,265`, `520`, `119`, `9`). |
| `correlation_sample_counts.csv` | `frequency`, `var_x`, `var_y`, `n_pairs`, `pearson_r`, `p_value`, `ci_95_low`, `ci_95_high`, `strength`, `small_sample_caution` | `str`, `int64`, `float64`, `bool` | Pairwise Fisher-$z$ 95% CIs and two-sided $t$-test $p$-values (`small_sample_caution=True` for `n=9` annual). |
| `rolling_correlations.csv` | `nse_session_index`, `date`, `has_valid_daily_return`, `win{60,180}_start_*`, `win{60,180}_nse_session_span`, `win{60,180}_valid_obs`, `win{60,180}_is_valid`, `roll{60,180}_<pair>` | `int64`/`Int64`, date, `bool`, `float64` | Mapped to full `0..2476` NSE calendar; `min_periods == window` (`72` valid 60-session windows; `0` valid 180-session windows). |
| `lead_lag_correlations.csv` | `pair_name`, `lag_k`, `lag_scope`, `lag_direction`, `n_pairs`, `pearson_r`, `p_value`, `ci_95_low`, `ci_95_high`, `is_max_abs_*` | `str`, `int64`, `float64`, `bool` | Exact session-index lag `Corr(r_X,t, r_Equity,t+k)` for `k = -20..+20` (`n_pairs = 2,054..2,265`). |
| `regime_classification.csv` | `date`, `nse_session_index`, 5 returns, `crude_prev20_cum_log_return`, `crude_regime`, `rupee_prev20_cum_log_return`, `rupee_regime`, `nifty50_prev20_ann_vol`, `expanding_hist_median_vol`, `volatility_regime` | Date, `int64`, `float64`, `str` | Zero-look-ahead `[t-20..t-1]` classifications (`Unclassified` during initial 20/40 warm-up rows). |
| `regime_comparison.csv` | `regime_dimension`, `pair_name`, `n_a`, `r_a`, `n_b`, `r_b`, `diff_r_a_minus_b`, `fisher_z_p_value`, `block_boot_ci_95_low`, `block_boot_ci_95_high`, `block_boot_p_value` | `str`, `int64`, `float64` | Compares regime correlations via Fisher-$z$ and 20-session moving-block bootstrap (`2,000` reps, `seed=42`). |
| `sensitivity_regression_results.csv` | `model_id`, `model_type`, `specification`, `term`, `n_obs`, `r_squared`, `estimate`, `ols_se`, `hc3_se`, `hac_nw5_se`, `*_p_value`, `*_ci_95_*` | `str`, `int64`, `float64` | OLS regressions `M1`–`M4` (bivariate) and `M5`–`M6` (`Brent USD + USD/INR`), `n = 2,265` unit-gap rows. |
| `regression_diagnostics.csv` | `model_id`, `f_stat`, `residual_skew`, `residual_excess_kurtosis`, `jarque_bera_*`, `durbin_watson_stat`, `ljung_box_q10*`, `breusch_pagan_*`, `diagnostic_notes` | `str`, `float64` | Residual normality, autocorrelation, and heteroskedasticity diagnostics for `M1`–`M6`. |
| `event_research_shortlist.csv` | `period_start`, `period_end`, `variable_relationship`, `observed_statistical_pattern`, `supporting_metric`, `reason_for_research`, `research_priority`, `research_question` | Date/`str` | `9` statistical periods shortlisted from Day 4 metrics for historical verification. |
| `verified_event_timeline.csv` | `event_date`, `publication_date`, `event_title`, `event_category`, `country_or_region`, `event_description`, `relevant_variables`, `potential_market_channel`, `related_research_period`, `verification_status`, `primary_source_*`, `corroborating_source_*`, `verification_notes` | Date/`str` | `24` verified macro, oil, FX, and geopolitical events (`21` primary official, `3` corroborated secondary). |
| `event_research_sources.csv` | `source_id`, `source_name`, `source_type`, `source_url`, `publication_date`, `events_supported`, `source_reliability_notes` | Date/`str` | `30` live-verified canonical `https://` URLs supporting the verified event timeline. |

---

## 7. Key Interpretation & Calendar Limitations

1. **Source-specific excluded-date counts (`2,367` matched rows):** Relative to the matched set, `consolidation_summary.csv` records `172` Brent-only/non-matched dates, `49` FX-only/non-matched dates, and `110` NSE sessions absent (`1` leading on `2016-04-01` + `109` interior: `10` valid special weekend NSE sessions + `99` weekday mismatches). Because source differences can overlap, `172`, `49`, and `110` must **not** be summed as unique dates.
2. **No forward-filling:** Prevents synthetic zero-return days.
3. **Distinct market calendars:** International Brent, Indian bank/FX, and NSE equity (including `10` weekend sessions) follow separate holiday schedules (`101` intervals have `nse_session_gap > 1`).
4. **`brent_inr` is a derived proxy:** Combines EIA spot USD prices with `1:30 PM` IST FX rates, not synchronized domestic crude quotes.
5. **TRI vs. NTRI / price-only:** `nifty50_tri` and `nifty500_tri` use the supplied NSE TRI fields consistently across both indices to capture dividends reinvested rather than price-only levels or `NTRI` (`TRI >= NTRI` verified on all rows).
6. **Boundary dates:** Study scope is `2016-04-01` to `2026-03-31`; matched data starts `2016-04-04` and ends `2026-03-30`.
7. **Outliers retained:** All `99` `3 × IQR` outliers remain unmodified.
