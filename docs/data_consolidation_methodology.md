# Data Consolidation Methodology

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Study Period:** `2016-04-01` to `2026-03-31` *(effective matched window: `2016-04-04` to `2026-03-30`; latest NSE date: `2026-03-30`)*  
**Primary Output:** [`data/processed/crude_rupee_nifty_compiled.csv`](../data/processed/crude_rupee_nifty_compiled.csv) (`2,367` rows × `8` columns)  
**Reproducible Pipeline:** [`src/load_raw.py`](../src/load_raw.py) → [`src/build_dataset.py`](../src/build_dataset.py) → [`notebooks/05_source_cleaning_and_price_consolidation.ipynb`](../notebooks/05_source_cleaning_and_price_consolidation.ipynb)

---

> **Core Methodological Decisions**
> - **Equity Measure:** Uses the supplied NSE **Total Returns Index (TRI)** fields for both Nifty 50 and Nifty 500 (not `NTRI`), because TRI reflects dividends reinvested and represents equity total returns more appropriately than a price-only index. Programmatic checks also verified `TRI >= NTRI` across 100% of observations.
> - **USD/INR Policy:** **RBI (`BankWise.xls`) is primary** (`1,509` rows); **FBIL (`Reference Rates.csv`) bridges missing dates only** (`907` rows). All `400` overlapping dates match identically (`0` discrepancies).
> - **Alignment Policy:** **Strict 4-way inner join on `date`** (`2,367` dates)—**no forward-filling or interpolation**.
> - **Outlier Policy:** All **`99` statistical `3 × IQR` outliers** (including `21` Brent daily moves `> 10%` in 2020–2026) are **retained unmodified**.

---

## 1. Key Formulas

- **Derived INR Crude Proxy:** `brent_inr = brent_usd * usdinr`
- **NSE Session Gap:** `nse_session_gap = current_nse_session_index - previous_nse_session_index` (`missing_nse_sessions = nse_session_gap - 1`)

---

## 2. Transformations Summary

| # | Transformation | What Was Done & Source Columns | Why It Was Done | Output File(s) | Key Limitation |
|---:|---|---|---|---|---|
| **1** | **Source-specific loading** | Read `RBRTEd.xls` (`Data 1`, `skiprows=2`, `xlrd`), HTML `BankWise.xls` (`pd.read_html`), `Reference Rates.csv` (`skiprows=2`, normalized `'INR/1 USD'` → `'INR / 1 USD'`), and 20 NSE CSVs (`Total Returns Index` + filename provenance). | Prevents HTML/`.xls` read errors, metadata row corruption, and dropping 12 unspaced Jan–Feb 2021 FBIL USD rows or including `GBP`/`EUR`/`100 JPY`. | In-memory raw frames → `cleaned_*.csv` | Automated NSE downloads were blocked by anti-bot controls; NSE CSVs are static exports through `2026-03-30`. |
| **2** | **Date & numeric standardisation** | Parsed `Date` explicitly (`%d/%m/%Y` RBI; `%d %b %Y` FBIL/NSE; Excel date Brent), cast values to `float64`, sorted ascending, exported ISO `YYYY-MM-DD`. | Prevents `DD/MM` vs. `MM/DD` ambiguity and standardizes descending raw files into ascending chronological order. | `data/interim/cleaned_*.csv` | Aligns calendar dates only; does not synchronize intraday market timestamps. |
| **3** | **Study-period filter** | Filtered all sources to `2016-04-01 <= date <= 2026-03-31` (excluded `6,608` Brent and `2,639` RBI rows outside bounds). | Matches the 10-FY NSE horizon (`2016-17` to `2025-26`) consistently across all variables. | `data/interim/cleaned_*.csv` | NSE was closed on `2026-03-31`, so equity/matched coverage ends `2026-03-30`. |
| **4** | **TRI selection** | Selected the `Total Returns Index` (`TRI`) field consistently for both Nifty 50 (`nifty50_tri`) and Nifty 500 (`nifty500_tri`); omitted `Net Total Return Index` (`NTRI`) from cleaned tables. | TRI reflects index performance with dividends reinvested, representing equity total returns more appropriately than a price-only index under a consistent convention across both NSE indices (validation check: `TRI >= NTRI` on 100% of rows). | `cleaned_nifty50.csv`, `cleaned_nifty500.csv` | Both indices use the supplied NSE TRI series rather than NTRI or price-only series. |
| **5** | **RBI + FBIL FX construction** | Kept all `1,509` RBI rows (`source_provenance='RBI'`), verified `0` mismatches across `400` overlaps, appended `907` FBIL-only rows (`'FBIL'`). | Bridges RBI's `1,358`-day (`2018-07-24 → 2022-04-12`) and `15`-day (`2018-07-09 → 2018-07-24`) outages without altering official RBI quotes. | `data/interim/cleaned_usdinr.csv` (`2,416` rows) | FBIL ends `2023-12-01` (post-2023 relies solely on RBI); omits bank-only holidays and weekends. |
| **6** | **Strict 4-way inner join** | Inner-joined `cleaned_brent`, `cleaned_usdinr`, `cleaned_nifty50`, `cleaned_nifty500` on `date`. | Ensures contemporaneous observations across all 4 markets without artificial zero-return imputation. | `data/interim/matched_price_dataset.csv` (`2,367` rows) | Source-specific non-matched counts (`172` Brent, `49` FX, `110` NSE) overlap and cannot be summed as unique dates. |
| **7** | **Derived `brent_inr`** | Computed `brent_inr = brent_usd * usdinr` while preserving both inputs (`max error = 0.000e+00`). | Captures domestic INR crude cost shocks alongside global USD crude prices. | `matched_price_dataset.csv`, `crude_rupee_nifty_compiled.csv` | Analytical daily proxy (`1:30 PM` IST FX × Europe spot), not a live domestic crude contract. |
| **8** | **NSE session calendar** | Assigned `nse_session_index` (`0..2476`) sequentially to all `2,477` actual Nifty 50/500 dates. | Captures Indian equity holidays and `10` valid weekend trading sessions accurately. | `data/interim/nse_session_calendar.csv` | Specific to NSE equity trading days; oil/FX holidays drop out via inner join. |
| **9** | **Session-gap tracking** | Joined `nse_session_index` onto matched prices; logged all `101` intervals with `nse_session_gap > 1` (`93` gap=`2`, `8` gap=`3`). | Prevents downstream return calculations from treating 2–3-session cumulative moves as single-session returns. | `matched_price_dataset_with_session_index.csv`, `crude_rupee_nifty_compiled.csv`, `matched_dataset_session_gaps.csv` | Flags gaps only; applied in `src/build_returns.py` (`nse_session_gap == 1` filter for daily returns). |
| **10** | **Gap & outlier retention** | Left non-overlapping dates absent (`0` fill) and preserved all `99` `3 × IQR` outliers intact. | Prevents synthetic zero returns and avoids biasing crisis-period volatility/tail correlations (e.g., COVID-19). | `crude_rupee_nifty_compiled.csv`, `consolidation_summary.csv` | Retains fat tails; later modeling requires outlier/regime sensitivity checks. |

---

## 3. Compiled Dataset Structure (`crude_rupee_nifty_compiled.csv`)

Identical schema to `data/interim/matched_price_dataset_with_session_index.csv` (`2,367` rows, `2016-04-04` to `2026-03-30`):

| Column | Type | Unit | Definition | Source |
|---|---|---|---|---|
| `date` | `datetime64` (`YYYY-MM-DD`) | Calendar date | Common trading/reference date across all 4 series | 4-way inner join |
| `brent_usd` | `float64` | USD / barrel | Europe Brent Spot Price FOB | EIA `RBRTEd.xls` |
| `usdinr` | `float64` | INR / 1 USD | Official USD/INR reference rate | RBI (`1,476`) + FBIL (`891`) |
| **`brent_inr`** | `float64` | INR / barrel | **Derived:** `brent_usd * usdinr` | Derived proxy |
| `nifty50_tri` | `float64` | Index points | Nifty 50 Total Returns Index (`TRI`, dividends reinvested) | NSE `nifty50/*.csv` |
| `nifty500_tri` | `float64` | Index points | Nifty 500 Total Returns Index (`TRI`, dividends reinvested) | NSE `nifty500/*.csv` |
| `source_provenance` | `str` | Label | Origin of `usdinr` (`'RBI'` or `'FBIL'`) | FX bridge tracking |
| `nse_session_index` | `int64` | Session ID (`1..2476`) | Sequential NSE trading session index (`0` = `2016-04-01`) | `nse_session_calendar.csv` |

---

## 4. Key Limitations & Programmatic Validation

> [!WARNING]
> **Critical Limitations for Downstream Analysis**
> 1. **Source-specific excluded-date counts (`consolidation_summary.csv`):** Relative to the `2,367` matched dates, the inner join excludes `172` Brent dates, `49` FX dates, and `110` NSE sessions. These are **source-specific differences** (non-matched dates overlap across sources) and must **not** be added together as mutually exclusive unique dates.
> 2. **Effective start is `2016-04-04` (not `2016-04-01`):** NSE session `0` (`2016-04-01`) lacked an RBI FX rate.
> 3. **Breakdown of the `110` missing NSE sessions (`matched_dataset_session_gaps.csv` & `nse_weekend_sessions.csv`):** `1` leading session (`2016-04-01`) + `109` interior missing sessions (`10` valid special weekend NSE sessions + `99` other weekday calendar mismatches) across `101` gaps (`93` with `gap = 2`, `8` with `gap = 3`).
> 4. **Multi-session changes ≠ 1-session returns:** Intervals with `nse_session_gap > 1` span 2–3 equity sessions.
> 5. **Intraday timing mismatch & `brent_inr` proxy:** FBIL rates fix at `1:30 PM` IST vs. NSE `3:30 PM` IST close and European Brent spot assessment, so `brent_inr` is an analytical proxy rather than a synchronized domestic quote.
> 6. **Outliers retained:** All `99` statistical outliers flagged in Activity 3.4 remain unmodified.

**Validation Status:** `python -m src.verify_reproducibility` passed **100%** across all `11` consolidation CSVs (plus `6` Day-3 return CSVs, `17/17` total) with `0` missing values, `0` duplicate dates, `0.000e+00` `brent_inr` error, and exact clean-room parity from `data/raw/`. See [`docs/return_construction_methodology.md`](return_construction_methodology.md) for the downstream logarithmic return transformations.
