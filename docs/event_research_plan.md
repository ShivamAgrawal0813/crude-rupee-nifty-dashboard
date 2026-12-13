# AI-Assisted Event Research Plan (Day 5, Activity 1)

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Primary Output:** [`reports/analysis/event_research_shortlist.csv`](../reports/analysis/event_research_shortlist.csv) (`9` shortlisted periods)  
**Scope Note:** Planning document only. Event dates and historical explanations have **not** been researched or asserted yet.

---

## 1. Purpose of Event Research

Day 4 statistical outputs show that **USD/INR** maintains a persistent negative correlation with Indian equities across horizons (`-0.31` daily, `-0.53` monthly, `100%` negative across valid `60`-session rolling windows), whereas **Brent crude vs. Indian equities** changes sign over time (`-0.1473` to `+0.3725` in valid `60`-session rolling windows; `+0.1382` daily vs. `+0.3574` monthly) and exhibits sharp inverse divergences in specific months such as `2018-11`, `2020-05`, and `2026-03`.

The purpose of subsequent AI-assisted event research is to contextualize **verified statistical anomalies, regime transitions, and rolling extremes** with verifiable public economic, policy, and geopolitical timelines—strictly distinguishing observed market co-movements from causal claims.

---

## 2. Period Selection Methodology

Shortlisted periods in [`reports/analysis/event_research_shortlist.csv`](../reports/analysis/event_research_shortlist.csv) were identified strictly from completed Day 3–4 outputs (`2016-04-01` to `2026-03-31` study horizon):

1. **Strict session-continuous 60-session rolling windows** ([`rolling_correlations.csv`](../reports/analysis/rolling_correlations.csv)): Inspected all `5` unbroken clusters totaling `72` valid windows (`2017` [8], `2019` [41], `2020` [19], `2024` [1], `2025` [3]). **Zero** `180`-session windows or invalid/`NaN` rolling windows were used.
2. **Monthly & Indian FY divergences and extremes** ([`monthly_returns.csv`](../data/processed/monthly_returns.csv), [`annual_returns.csv`](../data/processed/annual_returns.csv)): Screened the largest single-month moves in `brent_usd` and `usdinr`, and identified inverse Brent-vs-Nifty months by **first requiring opposite return signs** (`brent_usd_log_return * nifty50_tri_log_return < 0`) and then ranking those opposite-direction months by joint magnitude (`|brent_usd_log_return * nifty50_tri_log_return|`). This cleanly captures episodes outside the `5` valid rolling clusters (e.g., `2018-08..11`, `2020-02..04`, `2022-01..07`, `2026-01..03`).
3. **Backward-looking regime spells** ([`regime_classification.csv`](../reports/analysis/regime_classification.csv), [`regime_comparison.csv`](../reports/analysis/regime_comparison.csv)): Identified the longest continuous `Rising Crude`, `Rupee Weakening`, and `High Volatility` spells plus the sample's volatility peak (`86.60%` annualized 20-session Nifty 50 volatility on `2020-04-20`).
4. **Daily statistical outlier clusters** ([`outlier_flags.csv`](../reports/data_quality/outlier_flags.csv)): Highlighted months with concentrated `3 × IQR` daily flags (`2018-09` [3 FX flags], `2019-09` [3 flags], `2020-03..04` [47 combined flags]).

---

## 3. Financial Relationships Prioritised for Investigation

| Relationship | Observed Pattern Requiring Context | Relevant Shortlisted Periods |
|---|---|---|
| **Brent USD & Brent INR vs. Nifty 50/500** | Weak positive daily correlation (`+0.1382`), switching sign from negative (`-0.1473` in Aug 2017; `-0.0859` in Aug 2025) to strongly positive (`+0.3725` in Aug 2020), and reversing sharply in `2018-11`, `2020-05`, and `2026-03`. | `2017-05..08`, `2018-08..11`, `2019-05..10`, `2020-05..08`, `2026-01..03` |
| **USD/INR vs. Nifty 50/500** | Consistently negative across horizons (`-0.3140` daily, `-0.5317` monthly) and `100%` negative in valid `60`-session windows, tightening to `-0.6926` in Aug 2024 and experiencing sharp spikes in `2018-08..11` and `2024-10..2025-02`. | `2018-08..11`, `2024-05..08`, `2024-10..2025-08` |
| **Joint Crude–FX–Volatility Stress** | Coinciding extreme drawdowns, high volatility (`2020-02..04`, `2022-01..07`), and `2026-03` simultaneous Brent surge, INR weakening, and equity selloff. | `2020-02..04`, `2022-01..07`, `2026-01..03` |

---

## 4. Candidate Event Categories to Research

During the next activity, research will inspect verifiable public sources across five categories aligned to each shortlisted period's statistical question:

1. **OPEC / OPEC+ production and supply decisions** *(especially around `2017-05..08`, `2020-02..08`, `2022-01..07`)*.
2. **RBI monetary policy, liquidity, and foreign-exchange measures** *(especially around `2018-08..11`, `2020-02..04`, `2022-04..08`, `2024-10..2025-02`)*.
3. **Geopolitical and energy-supply developments** *(especially around `2019-09`, `2022-01..07`, `2026-01..03`)*.
4. **Global economic, demand, and financial-market shocks** *(e.g., `2020-02..04` synchronized drawdown, `2024-05..08` global FX/flow dynamics)*.
5. **Major domestic policy, fiscal, or capital-flow developments** *(e.g., `2019-09` equity outlier dates, mid-2024 domestic cycle)*.

---

## 5. Evidence Standards: Verified Observations vs. Possible Explanations

> [!IMPORTANT]
> **Strict Analytical Boundary**
> - **Verified Statistical Observations (from CSVs):** Exact dates, log returns, `60`-session rolling correlation extremes (`72` valid windows only), regime spell durations, and `3 × IQR` outlier flags.
> - **Possible Explanations (Hypotheses to Verify):** Any candidate macro, OPEC+, RBI, or geopolitical event identified in subsequent research. Coincidence in timing does **not** prove that an event caused a correlation change or market move; all researched events must cite primary/credible public records before appearing in the timeline or insight brief.

---

## 6. Selection Limitations

- **Discontinuous rolling coverage:** Because `0` valid `180`-session and only `72` valid `60`-session windows exist without bridging missing NSE sessions, periods outside the `5` May–August rolling clusters (such as `2020-02..04`, `2022-01..07`, and `2026-01..03`) rely on monthly/annual returns, regime spells, and daily outlier clusters rather than rolling correlation metrics.
- **No causal attribution:** Selecting periods with extreme statistics risks post-hoc narrative bias unless competing/null explanations and cross-period consistency are checked during event research.
