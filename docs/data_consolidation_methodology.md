# Data Consolidation Methodology

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Stage:** Day 2, Activity 4 — Consolidate the Dataset  
**Study Period:** `2016-04-01` to `2026-03-31` (latest NSE observation: `2026-03-30`)  
**Production Scripts:** [`src/load_raw.py`](../src/load_raw.py), [`src/build_dataset.py`](../src/build_dataset.py)  
**Pipeline Notebook:** [`notebooks/05_source_cleaning_and_price_consolidation.ipynb`](../notebooks/05_source_cleaning_and_price_consolidation.ipynb)

This document records how the raw EIA Brent, RBI USD/INR, FBIL reference-rate, Nifty 50, and Nifty 500 datasets were cleaned, validated, and consolidated into interim price datasets (`data/interim/`) and the final compiled dataset ([`data/processed/crude_rupee_nifty_compiled.csv`](../data/processed/crude_rupee_nifty_compiled.csv)) prior to return calculation and correlation modeling.

---

## 1. Transformation Record

### Transformation 1: Raw Data Loading and Source-Specific Parsing
- **What was done:** Each raw file under `data/raw/` was read using a parser matched to its true physical file format rather than its filename extension:
  - EIA Brent (`data/raw/RBRTEd.xls`): loaded worksheet `Data 1` with `skiprows=2` using `engine="xlrd"`.
  - RBI USD/INR (`data/raw/BankWise.xls`): loaded the single HTML `<table>` disguised as `.xls` via `pd.read_html(..., flavor="lxml", header=0)[0]`.
  - FBIL Reference Rates (`data/raw/Reference Rates.csv`): skipped two introductory text lines (`skiprows=2`), trimmed and standardized spaces around `/` in `Currency Pairs` (uniting `'INR / 1 USD'` and the 12 `'INR/1 USD'` rows in Jan–Feb 2021), and filtered strictly to `'INR / 1 USD'`.
  - Nifty 50 & Nifty 500 (`data/raw/nifty50/*.csv`, `data/raw/nifty500/*.csv`): loaded all 10 financial-year CSVs per index and attached each row's source filename as `source_provenance`.
- **Why it was done:** Naive `pd.read_excel()` or `pd.read_csv()` calls fail on `BankWise.xls` (HTML format), misread metadata header lines in `RBRTEd.xls` and `Reference Rates.csv`, or silently drop the 12 `'INR/1 USD'` rows and non-USD currencies (`INR / 1 GBP`, `INR / 1 EUR`, `INR / 100 JPY`) if not normalized and filtered explicitly.
- **Source columns / datasets involved:** `Date`, `Europe Brent Spot Price FOB (Dollars per Barrel)` (`RBRTEd.xls`); `Date`, `USD (INR / 1 USD)` (`BankWise.xls`); `Date`, `Currency Pairs`, `Rate` (`Reference Rates.csv`); `IndexName`, `Date`, `Total Returns Index` (`nifty50/*.csv`, `nifty500/*.csv`).
- **Output files created:** Loaded into standardized in-memory raw frames and subsequently exported to `data/interim/cleaned_*.csv`.
- **Relevant limitation:** Automated NSE downloads were blocked by website anti-bot controls, so the 20 NSE CSVs are static manual browser exports ending on `2026-03-30`.

### Transformation 2: Date Standardisation and Numeric Type Enforcement
- **What was done:** Converted every source's `date` column into `datetime64` using explicit format strings (`%d/%m/%Y` for RBI, `%d %b %Y` for FBIL and NSE, native Excel datetime for Brent), coerced financial values to `float64`, sorted every dataset ascending by `date`, and formatted exported CSV dates consistently as ISO `YYYY-MM-DD`.
- **Why it was done:** Raw files used mixed date strings (`DD/MM/YYYY` vs. `DD Mon YYYY` vs. Excel serial dates) and mixed sort orders (Brent ascending; RBI, FBIL, and yearly NSE files descending). Explicit parsing prevents `DD/MM` vs. `MM/DD` swaps, and ISO `YYYY-MM-DD` ordering enables unambiguous joins.
- **Source columns / datasets involved:** `date` and value columns across all five raw sources.
- **Output files created:** `data/interim/cleaned_brent.csv`, `data/interim/cleaned_usdinr.csv`, `data/interim/cleaned_nifty50.csv`, `data/interim/cleaned_nifty500.csv`.
- **Relevant limitation:** Date standardization aligns calendar dates (`YYYY-MM-DD`) only; it does not adjust for intraday clock-time differences between European Brent spot pricing, FBIL's `1:30 PM` IST fixing, and NSE's `3:30 PM` IST close.

### Transformation 3: Study-Period Filtering (1 April 2016 to 31 March 2026)
- **What was done:** Filtered each cleaned source to `2016-04-01 <= date <= 2026-03-31` inclusive, retaining `2,539` Brent rows, `1,509` RBI rows, `1,307` FBIL USD/INR rows, `2,477` Nifty 50 rows, and `2,477` Nifty 500 rows.
- **Why it was done:** Both NSE indices span `FY 2016–17` through `FY 2025–26` (`2016-04-01` to `2026-03-30`), whereas Brent (`1987-05-20` to `2026-12-08`) and RBI (`2006-01-02` to `2026-12-01`) extend outside that 10-year window. Filtering guarantees a consistent 10-financial-year study horizon across all sources.
- **Source columns / datasets involved:** `date` across all five sources (`6,608` Brent rows and `2,639` RBI rows outside `[2016-04-01, 2026-03-31]` excluded from the study slice).
- **Output files created:** All four `data/interim/cleaned_*.csv` files.
- **Relevant limitation:** Because NSE markets were closed on `2026-03-31`, the effective matched equity end date is `2026-03-30` even though Brent includes `2026-03-31`.

### Transformation 4: Selection of Total Returns Index (TRI) Over NTRI
- **What was done:** Selected `Total Returns Index` as `nifty50_tri` and `nifty500_tri` and excluded `Net Total Return Index` (`NTRI`) from the cleaned interim datasets while keeping raw NSE CSVs unchanged.
- **Why it was done:** TRI assumes gross dividends are reinvested into the index without deducting dividend withholding taxes, making it the standard benchmark representation for domestic Indian equity total-return correlation studies (`TRI >= NTRI` held on 100% of rows).
- **Source columns / datasets involved:** `Total Returns Index` in `data/raw/nifty50/*.csv` and `data/raw/nifty500/*.csv`.
- **Output files created:** `data/interim/cleaned_nifty50.csv`, `data/interim/cleaned_nifty500.csv`.
- **Relevant limitation:** Results reflect gross pre-tax total returns rather than after-tax investor returns (NTRI).

### Transformation 5: RBI-Primary and FBIL-Bridge USD/INR Construction
- **What was done:** Retained all `1,509` valid RBI USD/INR observations (`source_provenance = 'RBI'`), verified `0` rate discrepancies across all `400` overlapping dates with FBIL, and appended `907` FBIL USD/INR observations (`source_provenance = 'FBIL'`) strictly on dates missing from RBI (`2018-07-10` to `2022-04-11` plus `2022-08-12`), producing `2,416` unique USD/INR dates (`2016-04-04` to `2026-03-30`).
- **Why it was done:** RBI's `BankWise.xls` contains a `1,358`-day publication gap (`2018-07-24` to `2022-04-12`) and a `15`-day gap (`2018-07-09` to `2018-07-24`). Because FBIL officially administers the benchmark from July 2018 onward and matches RBI identically on all `400` shared dates, using FBIL strictly as a bridge restores continuous FX coverage without overwriting any RBI record.
- **Source columns / datasets involved:** `cleaned_rbi` (`usdinr`), `cleaned_fbil` (`usdinr`), `date`, `source_provenance`.
- **Output file created:** `data/interim/cleaned_usdinr.csv`.
- **Relevant limitation:** FBIL data ends `2023-12-01`, so `2023-12-04` onward relies solely on RBI (`BankWise.xls`), and both sources omit Indian bank-only holidays (`51` weekdays plus `10` NSE weekend sessions).

### Transformation 6: Strict Four-Way Inner Join on Date
- **What was done:** Inner-joined `cleaned_brent.csv`, `cleaned_usdinr.csv`, `cleaned_nifty50.csv`, and `cleaned_nifty500.csv` on `date`, keeping only the `2,367` dates (`2016-04-04` to `2026-03-30`) where all four original series simultaneously have observations (`1,476` RBI-sourced and `891` FBIL-sourced FX dates).
- **Why it was done:** Contemporaneous multi-market analysis requires observed prices across all variables on the same calendar date without synthetic forward-filling or interpolation that would manufacture artificial zero-return days.
- **Source columns / datasets involved:** `date`, `brent_usd`, `usdinr`, `source_provenance`, `nifty50_tri`, `nifty500_tri`.
- **Output file created:** `data/interim/matched_price_dataset.csv`.
- **Relevant limitation:** Excludes `172` Brent dates, `49` USD/INR dates, and `110` NSE trading sessions (`2,477 - 2,367`).

### Transformation 7: Calculation of Brent Crude in INR (`brent_inr`)
- **What was done:** Computed `brent_inr = brent_usd * usdinr` after the four-way inner join while preserving both `brent_usd` and `usdinr` unmodified (`max |brent_inr - brent_usd * usdinr| = 0.000e+00`).
- **Why it was done:** Expressing crude oil in Indian Rupees separates global USD oil price movements from the domestic INR import-cost shock (where a rising USD/INR amplifies crude prices for Indian firms and consumers).
- **Source columns / datasets involved:** `brent_usd` and `usdinr` in `data/interim/matched_price_dataset.csv`.
- **Output files created:** `data/interim/matched_price_dataset.csv`, `data/interim/matched_price_dataset_with_session_index.csv`, `data/processed/crude_rupee_nifty_compiled.csv`.
- **Relevant limitation:** `brent_inr` is a derived daily proxy multiplying an international spot price by a `1:30 PM` IST FX reference rate, not an observed intraday domestic crude futures contract.

### Transformation 8: Creation of the Actual NSE Trading-Session Calendar
- **What was done:** Verified that `cleaned_nifty50.csv` and `cleaned_nifty500.csv` share the exact same `2,477` dates, sorted them ascending, and assigned a sequential zero-based integer `nse_session_index` (`0` for `2016-04-01` through `2,476` for `2026-03-30`).
- **Why it was done:** Weekday calendars miscount Indian trading intervals because of NSE market holidays and `10` legitimate special weekend trading sessions (e.g., Diwali Muhurat trading and Union Budget Saturdays). Anchoring to actual NSE dates provides an exact session counter.
- **Source columns / datasets involved:** `date` from `data/interim/cleaned_nifty50.csv` (verified identical to `cleaned_nifty500.csv`).
- **Output file created:** `data/interim/nse_session_calendar.csv`.
- **Relevant limitation:** Specific to the NSE equity calendar; international Brent or FX holidays are captured indirectly when those dates drop out of the inner join.

### Transformation 9: Addition of `nse_session_index` and Calculation of `nse_session_gap`
- **What was done:** Joined `nse_session_index` onto `matched_price_dataset.csv` (`100%` one-to-one match) and computed `nse_session_gap = current_nse_session_index - previous_nse_session_index` and `missing_nse_sessions = nse_session_gap - 1` for all `2,366` consecutive matched pairs. Out of `2,366` intervals, `2,265` have `gap = 1`, `93` have `gap = 2`, and `8` have `gap = 3` (`101` multi-session intervals totaling `109` interior missing NSE sessions, plus `1` leading session on `2016-04-01` = `110` missing NSE sessions).
- **Why it was done:** Explicitly flags every matched pair where one or more NSE trading sessions were skipped because Brent or USD/INR was closed, preventing downstream stages from confusing multi-session price changes with single-session returns.
- **Source columns / datasets involved:** `date`, `nse_session_index` from `matched_price_dataset.csv` and `nse_session_calendar.csv`.
- **Output files created:** `data/interim/matched_price_dataset_with_session_index.csv`, `reports/data_quality/matched_dataset_session_gaps.csv`.
- **Relevant limitation:** Records session gaps only; deciding whether downstream returns use strict `nse_session_gap == 1` filtering or annualized/multi-day scaling is deferred to the return-construction stage.

### Transformation 10: Treatment of Missing Dates, Multi-Session Gaps, and Outliers
- **What was done:** Missing non-overlapping dates were excluded strictly via inner join (`0` forward-filling or interpolation), all `101` multi-session gaps were logged in `matched_dataset_session_gaps.csv`, and all `99` statistical `3 × IQR` outlier observations identified in Activity 3.4 (including the `21` Brent moves `> 10%` during March–May 2020, March 2022, and March 2026) were preserved unmodified.
- **Why it was done:** Artificial imputation introduces spurious zero-return spikes, and deleting or winsorising genuine crisis shocks (such as COVID-19 oil and equity crashes) would bias volatility and tail-correlation measurements.
- **Source columns / datasets involved:** All price/index columns across `matched_price_dataset_with_session_index.csv`.
- **Output files created:** `data/interim/matched_price_dataset_with_session_index.csv`, `reports/data_quality/consolidation_summary.csv`, `reports/data_quality/matched_dataset_session_gaps.csv`.
- **Relevant limitation:** Retaining genuine market shocks increases sample kurtosis and means correlation estimates should later be evaluated alongside crisis/regime checks and outlier sensitivity tests.

---

## 2. Final Interim Dataset Structure (`matched_price_dataset_with_session_index.csv`)

- **Rows:** `2,367` | **Columns:** `8` | **Date range:** `2016-04-04` to `2026-03-30`

| Column Name | Data Type | Units | Definition | Source |
|---|---|---|---|---|
| `date` | `datetime64` (`YYYY-MM-DD` in CSV) | Calendar date | Contemporaneous trading/reference date present across all four original series | Inner join across EIA, RBI/FBIL, and NSE |
| `brent_usd` | `float64` | USD per barrel | Europe Brent Spot Price FOB | EIA (`RBRTEd.xls`, `Data 1`) |
| `usdinr` | `float64` | INR per 1 USD | Official daily USD/INR reference exchange rate | RBI (`BankWise.xls`) primary; FBIL (`Reference Rates.csv`) bridge |
| `brent_inr` | `float64` | INR per barrel | Derived INR-denominated Brent crude proxy (`brent_usd * usdinr`) | Derived from `brent_usd` and `usdinr` |
| `nifty50_tri` | `float64` | Index points | Nifty 50 Total Returns Index (gross dividend reinvestment) | NSE Indices (`nifty50/*.csv`) |
| `nifty500_tri` | `float64` | Index points | Nifty 500 Total Returns Index (gross dividend reinvestment) | NSE Indices (`nifty500/*.csv`) |
| `source_provenance` | `str` | Categorical label | Origin of the `usdinr` observation (`'RBI'` for 1,476 rows; `'FBIL'` for 891 rows) | RBI / FBIL provenance tracking |
| `nse_session_index` | `int64` | Sequential integer (`1` to `2,476` in matched rows) | Zero-based chronological counter of actual NSE equity trading sessions (`0` = `2016-04-01`) | `nse_session_calendar.csv` |

---

## 3. Important Limitations

1. **Strict inner join excludes partial-coverage dates:** Any date missing an observation from at least one of the four original sources is excluded (`172` Brent dates, `49` FX dates, and `110` NSE dates).
2. **First matched date is 4 April 2016, not 1 April 2016:** NSE traded on `2016-04-01` (`nse_session_index = 0`), but RBI had no USD/INR quote on April 1 (annual bank closing), so the matched dataset starts on `2016-04-04` (`nse_session_index = 1`).
3. **110 NSE trading sessions are absent:** `1` leading session (`2016-04-01`) plus `109` interior sessions (`10` special weekend sessions and `99` weekday Brent/FX holiday mismatches) are absent from `matched_price_dataset_with_session_index.csv`.
4. **101 consecutive matched intervals span more than one NSE session:** `93` intervals have `nse_session_gap = 2` (1 missing NSE session) and `8` intervals have `nse_session_gap = 3` (2 missing NSE sessions).
5. **Multi-session changes are not one-session returns:** Price changes across `nse_session_gap > 1` intervals accumulate over multiple equity sessions and must not automatically be treated as single-session returns in downstream modeling.
6. **Intraday timing mismatch:** FBIL reference rates are fixed at `1:30 PM` IST (RBI republishes this benchmark post-2018), whereas NSE closes at `3:30 PM` IST and EIA Europe Brent spot prices reflect European market assessments.
7. **`brent_inr` is a derived proxy:** Multiplying EIA Brent USD by the `1:30 PM` IST reference rate gives a useful analytical INR proxy rather than a synchronously traded domestic crude price.
8. **Statistical outliers remain intact:** All `99` `3 × IQR` outlier observations flagged in Activity 3.4 were retained without deletion or winsorisation.

---

## 4. Programmatic Validation Summary

Independent verification from disk (`reports/data_quality/activity_4_final_validation.csv`) and clean-room reproducibility tests (`python -m src.verify_reproducibility`) confirmed **PASS** across all 7 interim CSVs, `data/processed/crude_rupee_nifty_compiled.csv`, and 2 consolidation reports (`0` missing values, `0` duplicate dates, `0.000e+00` `brent_inr` formula error, `100%` match with cleaned sources and NSE session indices).
