# Financial Return Analysis Methodology (Day 4)

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Inputs (read-only):** [`data/processed/daily_returns.csv`](../data/processed/daily_returns.csv) (`2,265` rows), [`weekly_returns.csv`](../data/processed/weekly_returns.csv) (`520` rows), [`monthly_returns.csv`](../data/processed/monthly_returns.csv) (`119` rows), [`annual_returns.csv`](../data/processed/annual_returns.csv) (`9` Indian FY rows), and [`data/interim/nse_session_calendar.csv`](../data/interim/nse_session_calendar.csv) (`2,477` sessions)  
**Reproducible Pipeline:** [`src/analyse_returns.py`](../src/analyse_returns.py) → [`notebooks/07_correlation_and_financial_analysis.ipynb`](../notebooks/07_correlation_and_financial_analysis.ipynb)

---

> **Core Analytical Principles**
> - All statistical analyses use logarithmic returns (`ln(P_t / P_{t-1})`), never price levels.
> - Multi-session intervals (`nse_session_gap > 1`) remain excluded from `daily_returns.csv` and are never treated as single-day returns.
> - Zero forward-filling, zero outlier deletion, zero look-ahead bias, and no causal claims from correlation or regression.

---

## 1. Variables Analysed

1. `brent_usd_log_return` — Europe Brent Spot FOB (USD/barrel) log return
2. `usdinr_log_return` — RBI-primary / FBIL-bridge USD/INR log return
3. `brent_inr_log_return` — Derived Brent INR proxy log return (`ln(brent_inr_t / brent_inr_{t-1})`)
4. `nifty50_tri_log_return` — Nifty 50 Total Returns Index (TRI) log return
5. `nifty500_tri_log_return` — Nifty 500 Total Returns Index (TRI) log return

---

## 2. Analytical Specifications

### A. Frequency Correlation Matrices
- **Method:** Pairwise Pearson correlation across all 5 return series using valid paired observations (`daily` `n=2,265`, `weekly` `W-FRI` `n=520`, `monthly` `M` `n=119`, `annual` `Y-MAR` `n=9` covering `FY 2017-18` through `FY 2025-26`).
- **Reporting:** Symmetric matrices with `1.0` diagonal, Fisher-$z$ 95% confidence intervals, two-sided $t$-test $p$-values, and paired sample counts in `reports/analysis/correlation_sample_counts.csv`.
- **Small-sample caution:** Annual correlations (`n=9`) have very wide confidence intervals and are heavily influenced by single-year COVID-19 swings (`FY 2019-20`, `FY 2020-21`).

### B. Rolling Correlations (`60`- and `180`-Session Windows)
- Valid single-session daily returns (`2,265` rows) are mapped onto the complete `0..2476` NSE session calendar (`2,477` sessions) without forward-filling or interpolation, preserving missing NSE session returns as `NaN`.
- Any missing session inside a window invalidates that window (`min_periods == window`):
  - **60-session rolling:** Yields **`72` valid windows** across 5 unbroken stretches (`2017`, `2019`, `2020`, `2024`, `2025`), each spanning **exact** `60` consecutive NSE sessions (`0` bridged missing sessions).
  - **180-session rolling:** Yields **`0` valid windows** because international crude (EIA) and Indian FX (RBI/FBIL) holiday mismatches cap the longest unbroken daily-return streak on the NSE calendar at `100` consecutive sessions (`< 180`).
- Evaluated across six core pairs (`Brent USD`, `Brent INR`, and `USD/INR` against `Nifty 50 TRI` and `Nifty 500 TRI`), recorded by ending `nse_session_index` and `date`.

### C. Lead-Lag Cross-Correlations
- **Convention:** $\text{Corr}(r_{X,t}, r_{\text{Equity}, t+k})$ evaluated by mapping `daily_returns.csv` onto the true NSE session grid (`nse_session_index` `0..2476`) so lag `k` shifts by exact NSE trading sessions (`k > 0`: explanatory series leads equity; `k = 0`: same-session movement; `k < 0`: supplementary equity-first check).
- Covers `k = 0..+20` (primary assignment requirement) plus `k = -20..-1` (supplementary diagnostic), reporting `n_pairs` (`2,054`–`2,265`; e.g., `2,265` at `k=0`, `2,164` at `k=+1`, `2,056` at `k=+20`), Pearson $r$, 95% CI, $p$-value, direction, and peak `|r|` indicators. Missing NSE sessions remain `NaN` so lags never jump across holiday gaps.

### D. Backward-Looking Market Regimes (No Future Look-Ahead)
All regimes for date `t` are classified using only pre-`t` data (`[t-20..t-1]`):
- **Crude Regimes:** Cumulative sum of preceding 20 `brent_usd_log_return` values (`> 0` Rising Crude, `n=1,191`; `< 0` Falling Crude, `n=1,054`; `20` initial rows `Unclassified`).
- **Rupee Regimes:** Cumulative sum of preceding 20 `usdinr_log_return` values (`> 0` Rupee Weakening, `n=1,346`; `< 0` Rupee Strengthening, `n=899`; `20` initial rows `Unclassified`).
- **Volatility Regimes:** Annualized 20-session Nifty 50 realised volatility (`std(ddof=1) * sqrt(252)` over `[t-20..t-1]`) compared against the strictly prior expanding historical median (requiring `>= 20` prior 20-session windows; `High Volatility` `n=1,076`, `Low Volatility` `n=1,149`, `40` initial rows `Unclassified`).
- **Comparison inference:** Reports both naive Fisher-$z$ tests and a deterministic 20-session moving-block bootstrap (`2,000` replications, `seed=42`) to account for serial persistence across overlapping 20-session regime spells.

### E. Sensitivity Regressions & Diagnostics
- **Primary Bivariate OLS (`M1`–`M4`, `n=2,265`):** `Equity_Return = alpha + beta * Crude_Return + error` for `Nifty 50` and `Nifty 500` against `Brent USD` (`M1`, `M3`) and `Brent INR` (`M2`, `M4`).
- **Supplementary Multivariate Decomposition (`M5`–`M6`):** `Equity_Return = alpha + beta1 * Brent_USD_Return + beta2 * USDINR_Return + error`. Because `brent_inr_log_return = brent_usd_log_return + usdinr_log_return` identically, `Brent INR` cannot enter simultaneously with both components.
- **Sample Continuity & Complete-Case Parity:** All six OLS models (`M1`–`M6`) are estimated on the exact same `n = 2,265` unit-gap single-session daily return observations (`2016-04-05` to `2026-03-30`, excluding `1` initial anchor + `101` multi-session intervals). Row-ordered residual serial correlation diagnostics (Durbin-Watson, Ljung-Box $Q(10)$) and Newey-West HAC SEs operate over ordered valid daily-return rows without inserting synthetic gap rows.
- **Robust Inference & Diagnostics:** Daily financial return residuals fail tests for normal distribution (Jarque-Bera `p < 1e-6`, excess kurtosis `18.4`–`22.8`), constant variance across time / heteroskedasticity (Breusch-Pagan `p < 1e-6`), and zero autocorrelation (Ljung-Box Q(10) `p <= 0.0103`), so conventional OLS SEs, HC3 (volatility-adjusted) SEs, and Newey-West HAC (`maxlags=5`, clustering-adjusted) SEs are all reported.

---

## 3. Output Files (`reports/analysis/`)

| File | Description |
|---|---|
| `daily_correlation_matrix.csv`, `weekly_correlation_matrix.csv`, `monthly_correlation_matrix.csv`, `annual_correlation_matrix.csv` | 5×5 Pearson correlation matrices by return frequency |
| `correlation_sample_counts.csv` | Paired counts, correlations, 95% CIs, $p$-values, and strength labels (`40` rows) |
| `rolling_correlations.csv` | Session-continuous 60- (`72` valid) and 180-session (`0` valid) rolling correlations (`2,477` NSE calendar rows) |
| `lead_lag_correlations.csv` | Cross-correlations for lags `-20..+20` across 6 pairs (`246` rows) |
| `regime_classification.csv` | Daily regime indicators and backward-looking state variables (`2,265` rows) |
| `regime_comparison.csv` | Regime correlations, differences, Fisher-$z$, and block-bootstrap tests (`18` rows) |
| `sensitivity_regression_results.csv` | OLS, HC3, and Newey-West HAC coefficient tables (`M1`–`M6`, `14` term rows) |
| `regression_diagnostics.csv` | Goodness-of-fit, Jarque-Bera, Durbin-Watson, Ljung-Box Q(10), and Breusch-Pagan diagnostics (`6` rows) |

---

## 4. Methodological Limitations & Potential Biases

1. **Missing sessions & calendar mismatches:** Strict 4-way alignment excludes `110` NSE sessions, and daily return filtering excludes `101` multi-session intervals, restricting strict session-continuous rolling analysis to `72` `60`-session windows and `0` `180`-session windows.
2. **Small annual sample (`n = 9`):** Indian FY correlations carry wide confidence intervals (`[0.48, 0.97]` for Brent USD vs Nifty 50) and are strongly influenced by `FY 2019-20` / `FY 2020-21` COVID-19 extremes.
3. **Serial dependence in rolling regimes:** Overlapping 20-session lookback definitions cluster regime labels over time; block-bootstrap CIs (`p >= 0.0555`) are substantially wider than naive i.i.d. Fisher-$z$ tests (`p = 0.00004` for Crude regimes).
4. **Heteroskedasticity & fat-tailed daily residuals:** Volatility clustering and excess kurtosis (`18.4`–`22.8`) invalidate standard OLS standard errors; HC3 and Newey-West HAC inference must be used instead.
5. **Multiple-testing bias in lead-lag scans:** Evaluating `41` lags (`-20..+20`) across `6` pairs (`246` tests) inflates spurious extreme-$|r|$ probability; isolated lag peaks (e.g., `k = +7` or `k = -17`) are not predictive proof.
6. **Intraday timing & proxy effect:** `brent_inr` combines European Brent spot prices with `1:30 PM` IST FX rates against `3:30 PM` IST NSE closes, creating asynchronous timing effects at daily horizons.
7. **Association vs. causation:** All Pearson correlations and OLS betas capture historical linear co-movement/sensitivity only and do not establish causal or forecasting relationships.
