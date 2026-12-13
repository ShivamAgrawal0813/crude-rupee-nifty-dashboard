# Final Project-Wide Audit & Submission Readiness Report

**Project:** Crude, Rupee and Nifty Correlation Dashboard  
**Audit Date:** 14 December 2026 | **Agreed Study Horizon:** `2016-04-01` to `2026-03-31` *(latest NSE date: `2026-03-30`)*  
**Verdict:** **READY FOR SUBMISSION**

---

## 1. Executive Verdict

The analytical, data-engineering, documentation, and verification pipeline for the **Crude, Rupee and Nifty Correlation Dashboard** is complete, internally consistent, and cleanly reproducible from unmodified raw sources. All five core analytical questions, all five methodological stages (Compile/Align, Transform, Analyse, AI-Assisted Context, Communicate), and all expected deliverables satisfy project standards. Remaining gaps—most notably **zero valid `180`-session rolling windows**, **`72` discontinuous `60`-session windows**, **a `9`-observation annual sample**, and **no Streamlit dashboard code** (explicitly deferred outside scope)—are empirical data properties or agreed scope boundaries that are transparently disclosed rather than concealed. Minor documentation staleness identified during this audit (`11` vs. `14` analysis CSV counts in [`README.md`](../README.md), `17/17` vs. `28/28` verifier counts in two Day 2–3 methodology docs, and omission of Day 5 CSVs in [`docs/data_dictionary.md`](../docs/data_dictionary.md)) was corrected without modifying any raw, interim, return, or validated analysis CSV.

---

## 2. Original Problem Statement Coverage

| Controlling Question | Status | Audit Evidence & Assessment |
|---|---|---|
| **Q1. Correlation across frequencies** | **Satisfied** | [`daily_correlation_matrix.csv`](analysis/daily_correlation_matrix.csv) (`n=2,265`), [`weekly_correlation_matrix.csv`](analysis/weekly_correlation_matrix.csv) (`n=520`), [`monthly_correlation_matrix.csv`](analysis/monthly_correlation_matrix.csv) (`n=119`), [`annual_correlation_matrix.csv`](analysis/annual_correlation_matrix.csv) (`n=9`), and [`correlation_sample_counts.csv`](analysis/correlation_sample_counts.csv). Uses log returns only; all 5×5 matrices symmetric with `1.0` diagonals; annual `small_sample_caution=True` explicitly flagged. |
| **Q2. Relationship changes & anomalies** | **Partially satisfied** *(transparently constrained)* | [`rolling_correlations.csv`](analysis/rolling_correlations.csv) (`72` valid `60`-session windows across 5 discontinuous stretches; **`0` valid `180`-session windows**), [`regime_comparison.csv`](analysis/regime_comparison.csv), [`outlier_summary.csv`](data_quality/outlier_summary.csv) (`99` `3×IQR` flags retained), [`verified_event_timeline.csv`](analysis/verified_event_timeline.csv), and [`one_page_insight_brief.md`](analysis/one_page_insight_brief.md). Demonstrates instability (`60`-session Brent–Nifty flips from `-0.1473` to `+0.3725` to `-0.0859`) and honestly explains why `180`-session stability cannot be established. |
| **Q3. Lead-lag behaviour** | **Satisfied** | [`lead_lag_correlations.csv`](analysis/lead_lag_correlations.csv) (`246` rows covering `k=-20..+20` across 6 pairs). Shifts strictly by `nse_session_index` on the `0..2476` NSE calendar (`k=+1..+20` `n_pairs=2,054..2,164`). Max `|r|` for `k=1..20` is `0.0800`, supporting the conclusion of negligible short-term predictive power; multiple-testing caveat disclosed in [`docs/analysis_methodology.md`](../docs/analysis_methodology.md#L80). |
| **Q4. Nifty 50 vs. Nifty 500** | **Satisfied** | Both `nifty50_tri` and `nifty500_tri` appear across all correlation matrices (`r >= 0.976` across daily/weekly/monthly/annual), rolling/lead-lag pairs, regimes, and OLS models (`M1`/`M3`, `M2`/`M4`, `M5`/`M6`). Similar behaviour (near-identical crude/FX co-movements) is accurately preserved without invented divergence ([`README.md`](../README.md)). |
| **Q5. Brent USD vs. Brent INR** | **Satisfied** | `brent_inr = brent_usd * usdinr` verified to `1e-12` tolerance. Comparing `M1`/`M3` (Brent USD) vs. `M2`/`M4` (Brent INR) and `M5`/`M6` (+ USD/INR) shows Brent INR has weaker equity correlation/beta in this sample (`+0.1086` vs. `+0.1382` daily; `M2` HAC `p=0.0932`), explained accurately without claiming mechanical determination by FX correlation alone. |

---

## 3. Dataset and Source Integrity

- **Study period & boundaries:** Filter strictly enforces `2016-04-01 <= date <= 2026-03-31` ([`src/load_raw.py`](../src/load_raw.py#L13-L14)). Actual matched span is `2016-04-04` to `2026-03-30` (`2,367` rows) because `2016-04-01` lacked an RBI FX quote and NSE was closed on `2026-03-31` (`2026-03-30` is explicitly preserved without fabricating a month-end quote).
- **Public sources & FX provenance:** `23` read-only files in `data/raw/` cover U.S. EIA Brent (`RBRTEd.xls`), RBI USD/INR (`BankWise.xls`, HTML table), FBIL (`Reference Rates.csv`, `INR / 1 USD` normalized), and 20 NSE yearly TRI files (`nifty50/`, `nifty500/`). FX construction retains all `1,509` RBI rows (`1,476` matched) plus `907` FBIL bridge rows (`891` matched) with `0` discrepancies across `400` overlaps (`fx_source_construction_audit.csv`).
- **Alignment, TRI convention & dictionary:** Strict 4-way inner join with `0` forward-filling; `110` absent NSE sessions (`1` leading + `109` interior across `101` multi-session gaps, preserving `10` weekend NSE sessions); uses supplied NSE `Total Returns Index` (`TRI >= NTRI` verified on all rows); all `99` statistical outliers retained. [`docs/data_dictionary.md`](../docs/data_dictionary.md) documents fields, types, units, sources, derivations, and limitations across all pipeline outputs.

---

## 4. Five-Stage Methodology Audit

1. **Stage 1 — Compile and Align (`Satisfied`):** [`src/load_raw.py`](../src/load_raw.py), [`src/build_dataset.py`](../src/build_dataset.py), and notebooks `01`–`05` execute cleanly from `data/raw/` to produce interim datasets, `crude_rupee_nifty_compiled.csv`, and audit reports.
2. **Stage 2 — Transform (`Satisfied`):** [`src/build_returns.py`](../src/build_returns.py) and notebook `06` enforce `ln(P_t / P_{t-1})` strictly on `nse_session_gap == 1` (`2,265` daily rows; `101` multi-session intervals logged separately in [`daily_excluded_multigap_intervals.csv`](data_quality/daily_excluded_multigap_intervals.csv)), plus period-end `W-FRI` (`520`), `M` (`119`), and Indian FY `Y-MAR` (`9`, anchored on `FY 2016-17` ending `2017-03-31`) returns.
3. **Stage 3 — Analyse (`Satisfied`, rolling window constrained):** [`src/analyse_returns.py`](../src/analyse_returns.py) and notebook `07` compute all 5 statistical modules cleanly without external `scipy`/`statsmodels` bloat (custom incomplete beta/chi-squared helpers verified identically by notebook 07 checks).
4. **Stage 4 — Use AI Meaningfully (`Satisfied`):** [`docs/ai_usage_note.md`](../docs/ai_usage_note.md), [`docs/event_research_plan.md`](../docs/event_research_plan.md), [`event_research_shortlist.csv`](analysis/event_research_shortlist.csv) (`9` periods), [`verified_event_timeline.csv`](analysis/verified_event_timeline.csv) (`24` events: `21` primary official + `3` corroborated secondary), and [`event_research_sources.csv`](analysis/event_research_sources.csv) (`30` canonical `HTTP 200` URLs) document AI discovery prompts, redirect resolution, rejected links/claims, and distinct event vs. publication dates.
5. **Stage 5 — Communicate Findings (`Satisfied`):** [`one_page_insight_brief.md`](analysis/one_page_insight_brief.md) (`36` lines, `769` raw tokens / ~600 visible words) answers the central question directly, cites verified episodes accurately without causal claims, and gives proportionate risk-monitoring recommendations.

---

## 5. Statistical and Analytical Quality

- **Robust regression inference:** All 6 OLS models (`n = 2,265` identical complete-case unit-gap sample) report conventional, HC3, and Newey-West HAC (`maxlags=5`) SEs alongside Jarque-Bera, Durbin-Watson, Ljung-Box Q(10), and Breusch-Pagan diagnostics ([`regression_diagnostics.csv`](analysis/regression_diagnostics.csv)), cleanly showing fat tails (excess kurtosis `18.4`–`22.8`) and heteroskedasticity (`p < 1e-6`).
- **Regime uncertainty:** Pre-`t` `[t-20..t-1]` regime definitions prevent look-ahead bias, and 20-session moving-block bootstrap tests (`p = 0.074` crude regime; `p = 0.1945` rupee regime) appropriately temper over-confident naive Fisher-$z$ `p`-values (`4e-5` crude regime).
- **Economic vs. statistical significance:** Tiny daily bivariate `R^2` (`1.91%` in `M1`) and lagged correlations (`|r| <= 0.0800`) are explicitly framed as statistically detectable at `n = 2,265` yet economically insufficient for short-term trading rules.

---

## 6. Anomaly & Historical Event Research Assessment

All `99` `3 × IQR` outliers were audited (`04_final_validation_outlier_audit.ipynb`), traced to genuine crisis/policy sessions (e.g., `2019-09-16` Brent `+0.1107`, `2019-09-20` Nifty 50 `+0.0518`, `2020-03`/`04` pandemic shock), and retained intact. Every historical episode in [`one_page_insight_brief.md`](analysis/one_page_insight_brief.md) matches [`verified_event_timeline.csv`](analysis/verified_event_timeline.csv) and [`event_research_sources.csv`](analysis/event_research_sources.csv) (resolved canonical `HTTP 200` URLs), separates `event_date` from `publication_date`, and avoids causal attribution.

---

## 7. Investment-Committee Interpretation

The brief accurately informs the committee that: (i) USD/INR depreciation correlates more consistently with equity drawdowns (`-0.31` daily to `-0.53` monthly; `M5` FX beta `-1.0807`) than crude alone; (ii) full-sample positive crude–equity averages break down across shocks (`2020-03` demand crash vs. `2026-03` supply-spike divergence); (iii) Nifty 50 and Nifty 500 react almost identically; (iv) weak lead-lag results rule out short-term timing signals; and (v) scenario testing and multi-regime monitoring should replace static correlation rules without recommending specific securities or trades.

---

## 8. Expected Deliverables Checklist

See [`reports/final_submission_checklist.csv`](final_submission_checklist.csv) for full row-level status, paths, limitations, and actions across `18` structured assignment requirements. Key repository deliverables verified present: `23` unmodified raw files, compiled price CSV + `4` return CSVs, `7` interim CSVs, `13` data-quality CSVs, `14` analysis CSVs, `7` executed notebooks, `5` `src/` modules, `6` `docs/*.md` guides, [`README.md`](../README.md), [`one_page_insight_brief.md`](analysis/one_page_insight_brief.md), and empty `dashboard/` reserved for next phase.

---

## 9. Reproducibility and Technical Validation

Executed directly inside the `.venv` environment (`Python 3.12`, `pandas 3.1.2`, `numpy 2.5.5`, `matplotlib 3.11.2`, `lxml 6.2.1`, `xlrd 2.0.2`) after final documentation edits:
1. **Clean-room reproducibility (`.\.venv\Scripts\python.exe -m src.verify_reproducibility`):** **PASSED (`28/28` Day 2–4 CSVs matched identically)** from `data/raw/`.
2. **Sequential notebook execution (`notebooks/01` through `07` in clean temp copy via `IPython.InteractiveShell`):** **PASSED (`54/54` code cells executed cleanly, `0` errors; notebook 07 verified exact parity with `reports/analysis/*.csv`)**. *(Note: `nbconvert` is absent from `requirements.txt`, so programmatic cell execution used `IPython` + `traitlets` already in `.venv`.)*
3. **Python imports check:** **PASSED** (`numpy`, `pandas`, `matplotlib`, `lxml`, `xlrd`, `ipykernel`, and all `src.*` modules).
4. **Cross-document link & numerical audit (`audit_all_checks.py`):** **PASSED (`0` broken relative links across `README.md`, `docs/*.md`, `one_page_insight_brief.md`; all brief numbers verified against CSVs)**.
5. **External URL verification:** `30/30` canonical source URLs in `event_research_sources.csv` were verified `HTTP 200` and inspected for titles/dates during Activity 2, with `13` verified episode links checked in `one_page_insight_brief.md`.

---

## 10. Baseline Integrity

SHA-256 hashes captured across all **63 baseline files** (`23` `data/raw/`, `7` `data/interim/`, `5` `data/processed/`, `13` `reports/data_quality/`, `15` pre-existing `reports/analysis/` files) before this audit matched **63/63 (`100%`)** after all checks and non-baseline documentation updates. During the audit, stale counts in [`README.md`](../README.md), [`docs/data_consolidation_methodology.md`](../docs/data_consolidation_methodology.md), [`docs/return_construction_methodology.md`](../docs/return_construction_methodology.md), and [`docs/data_dictionary.md`](../docs/data_dictionary.md) were updated strictly without touching any script, notebook, or validated CSV.

---

## 11. Outstanding Limitations or Issues

1. **Zero valid `180`-session rolling windows** (and only `72` discontinuous `60`-session windows) due to real US/Indian trading calendar mismatches (`100`-session max unbroken streak).
2. **Small annual sample (`n = 9` FY observations)** with wide confidence intervals strongly shaped by `FY 2019-20` / `FY 2020-21` COVID-19 extremes.
3. **Asynchronous daily observation timestamps** (European Brent spot vs. `1:30 PM` IST FX vs. `3:30 PM` IST NSE close) and non-normal, heteroskedastic daily OLS residuals (`excess kurtosis 18.4`–`22.8`).

---

## 12. Final Submission-Readiness Verdict

### Strongest Three Findings
1. **USD/INR is the most consistent concurrent risk link to Indian equities** across daily (`-0.3140`), weekly (`-0.3402`), monthly (`-0.5317`), and all `72` valid `60`-session rolling windows (`-0.6926` to `-0.2065`), with a robust multivariate equity beta (`-1.0807`, HAC `p < 1e-6`).
2. **Average Brent correlations mask sign instability and INR dilution:** Weak positive full-sample Brent USD co-movement (`+0.1382` daily) drops in INR terms (`+0.1086`), flips sign across valid rolling windows (`-0.1473` to `+0.3725`), and breaks down sharply during supply-driven oil spikes (`2026-03`).
3. **Short-term lead-lag predictability is negligible (`|r| <= 0.0800` at lags `1–20`),** showing daily crude or FX moves do not justify short-horizon equity timing strategies.

### Three Most Important Limitations
1. **Discontinuous rolling coverage:** US/Indian holiday calendars leave `72` discontinuous `60`-session windows and **zero** valid `180`-session windows.
2. **Small annual sample & serial dependence:** Only `9` financial-year returns exist, and overlapping 20-session regime spells leave block-bootstrap regime differences statistically weak (`p >= 0.0555`).
3. **Non-causal association & asynchronous markets:** Correlations, OLS betas, and historical events contextualize co-movement without proving causation, and `brent_inr` combines asynchronous intraday benchmarks.

### Changes Required Before Submission
**None.** All minor documentation cross-references identified during the audit were updated and verified cleanly; `dashboard/` remains untouched pending future Streamlit development.

**Final Verdict:** **READY FOR SUBMISSION**
