# Return Construction Methodology

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Input Dataset:** [`data/processed/crude_rupee_nifty_compiled.csv`](../data/processed/crude_rupee_nifty_compiled.csv) (`2,367` rows, `2016-04-04` to `2026-03-30`)  
**Reproducible Pipeline:** [`src/build_returns.py`](../src/build_returns.py) → [`notebooks/06_return_construction.ipynb`](../notebooks/06_return_construction.ipynb)

---

> **Core Transform Decisions**
> - **Return Measure:** Logarithmic returns across all five series (`brent_usd`, `usdinr`, `brent_inr`, `nifty50_tri`, `nifty500_tri`): `log_return = ln(P_t / P_{t-1})`.
> - **Daily Frequency (`daily_returns.csv`):** Strictly retains consecutive NSE sessions (`nse_session_gap == 1`, `2,265` rows). All `101` multi-session matched intervals (`nse_session_gap > 1`) are excluded and logged separately.
> - **Period-End Frequencies:** Computed directly between consecutive period-end closing observations (never by averaging daily returns):
>   - **Weekly (`W-FRI`):** Last available observation per Friday-ending week; excludes the 1-observation trailing week (`2026-03-28/2026-04-03`, `2026-03-30` only).
>   - **Monthly (`M`):** Last available observation per calendar month (`120` complete months).
>   - **Annual (`Y-MAR`):** Last available observation per Indian financial year (`FY 2016-17` anchor ending `2017-03-31`; `9` returns for `FY 2017-18` through `FY 2025-26`, ending on actual observation `2026-03-30`).

---

## 1. Frequency Summary

| Output File | Rule / Pandas Freq | Input Units / Periods | Valid Return Rows | Base Anchor Excluded | Trailing Period Excluded | Return Date Range |
|---|---|---:|---:|---|---|---|
| [`data/processed/daily_returns.csv`](../data/processed/daily_returns.csv) | `nse_session_gap == 1` | 2,367 rows | **2,265** | `2016-04-04` (`1` row) | None (+ `101` multi-session gaps excluded) | `2016-04-05` to `2026-03-30` |
| [`data/processed/weekly_returns.csv`](../data/processed/weekly_returns.csv) | `W-FRI` period-end | 522 weeks | **520** | `2016-04-02/2016-04-08` (`4` obs, `2016-04-07`) | `2026-03-28/2026-04-03` (`1` obs, `2026-03-30`) | `2016-04-13` to `2026-03-27` |
| [`data/processed/monthly_returns.csv`](../data/processed/monthly_returns.csv) | `M` period-end | 120 months | **119** | `2016-04` (`16` obs, `2016-04-29`) | None (`2026-03` has `18` obs through `2026-03-30`) | `2016-05-31` to `2026-03-30` |
| [`data/processed/annual_returns.csv`](../data/processed/annual_returns.csv) | `Y-MAR` period-end | 10 FYs | **9** | `FY 2016-17` (`237` obs, `2017-03-31`) | None (`FY 2025-26` has `234` obs through `2026-03-30`) | `2018-03-28` to `2026-03-30` |

---

## 2. Methodological Rules & Limitations

1. **Multi-session gap filtering (`daily_returns.csv`):** From `2,367` compiled observations, `1` initial row (`2016-04-04`) lacks a prior price and `101` intervals (`93` with `nse_session_gap = 2`, `8` with `nse_session_gap = 3`, spanning `109` missing NSE sessions) are excluded so single-day return statistics are not mixed with 2- to 3-session cumulative moves. Excluded intervals are preserved in [`reports/data_quality/daily_excluded_multigap_intervals.csv`](../reports/data_quality/daily_excluded_multigap_intervals.csv) ($2{,}265 + 101 + 1 = 2{,}367$).
2. **Exact date traceability:** Every return row preserves both `date` (current observation date) and `prev_date` (prior observation date used in `ln(P_t / P_{t-1})`). No synthetic `2026-03-31` observation or forward-filling is used; `FY 2025-26` ends on the latest available NSE trading date (`2026-03-30`).
3. **Algebraic property of `brent_inr`:** Because `brent_inr = brent_usd * usdinr`, log returns satisfy $\ln(\text{brent\_inr}_t / \text{brent\_inr}_{t-1}) = \ln(\text{brent\_usd}_t / \text{brent\_usd}_{t-1}) + \ln(\text{usdinr}_t / \text{usdinr}_{t-1})$ up to floating-point precision.
4. **Summary & validation:** Per-frequency counts and min/max log returns are recorded in [`reports/data_quality/return_construction_summary.csv`](../reports/data_quality/return_construction_summary.csv) (`20` rows). `python -m src.verify_reproducibility` rebuilds from `data/raw/` into a temporary directory and checks exact parity across all `28` Day 2–4 CSVs (`11` consolidation + `6` return + `11` Day 4 analysis files).
