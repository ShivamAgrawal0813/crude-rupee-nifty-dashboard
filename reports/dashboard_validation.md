# Dashboard Validation Report

**Project:** Crude, Rupee and Nifty — Investment Risk Monitor  
**Entrypoint:** [`dashboard/app.py`](../dashboard/app.py) (`streamlit==1.68.0`, `plotly==7.2.0`)  
**Snapshot Coverage:** `2016-04-04` to `2026-03-30` (within `2016-04-01`–`2026-03-31` study period; latest NSE close: **30 March 2026**)

---

## 1. Architecture & Workspace Coverage

| Workspace | Modules | Key Capabilities & Data Parity Verified |
|---|---|---|
| **AppShell & Design System** | `dashboard/app.py`, `dashboard/design_system.py` | Compact `CRUDE × FX × INDIAN EQUITIES` top header, 5-page `st.segmented_control` navigation, obsidian palette (`#0F131A` / `#161B24` / `#2EA89C`), 1280px max width, and CommonMark-safe `render_html()`. |
| **Overview** | `dashboard/views/overview.py` | Executive finding (`USD/INR -0.3140`, `Brent USD +0.1382`, `Brent INR +0.1086`, `Nifty 50 ↔ 500 +0.9817` monthly), Market Snapshot table with 90-session sparklines (`2 Jan – 30 Mar 2026` YTD), and 5 editorial Investment Committee insights. |
| **Relationships** | `dashboard/views/relationships.py` | Focused 3×2 Correlation Explorer + progressive 5×5 / CI disclosure, discontinuous `60`-session rolling correlation chart (`72` valid windows; `0` valid `180`-session windows disclosed), `k=-20..+20` NSE-session Lead-Lag chart (`k=0` peak), and Nifty 50 vs. 500 comparison. |
| **Sensitivity** | `dashboard/views/sensitivity.py` | Primary OLS Coefficient Plot (`M1`–`M6`, `± 95% HC3 CI`, `n = 2,265`) paired with progressive **Statistical Details** (OLS/HC3/HAC SEs, kurtosis/BP/Ljung-Box diagnostics, and regime block-bootstrap tests). |
| **Stress Tests** | `dashboard/views/stress_tests.py` | Strictly model-backed illustrative shock sensitivity (`M5`/`M6` multivariate or `M1`/`M3` crude-only) with HC3 marginal parameter bands, non-forecast disclosures, and source-backed historical stress timeline (`24` events). |
| **Methodology** | `dashboard/views/methodology.py` | Visible non-causation statement plus 8 collapsed technical panels (`Data`, `Return Construction`, `Sample`, `Correlation Method`, `Regression Method`, `Robust Inference`, `Interpretation`, `Limitations`). |

---

## 2. Automated Validation & Integrity Results

1. **WCAG Contrast & Theme (`verify_visual_qa.py`):** `12/12` obsidian palette pairings `>= 4.5:1`.
2. **Unit, Chart & Multi-Page `AppTest` (`test_dashboard.py`):** Passed all calculation checks (`get_executive_kpis`, `build_market_snapshot_table`, `build_committee_insights`, `calculate_scenario_sensitivity`), all 7 Plotly chart builders, all 5 workspace tabs, interactive filters, edge date ranges, and zero-raw-HTML assertions (`0` `st.code` blocks, `0` exceptions).
3. **Live HTTP Probe (`probe_streamlit_http.py`):** `HTTP 200 (ok)` on `/_stcore/health` and `HTTP 200` on `/`.
4. **Baseline Integrity & Reproducibility (`audit_all_checks.py`, `src.verify_reproducibility`):** `0` broken relative links across docs, **`62/62` baseline data/CSV SHA-256 hashes unchanged**, and **`28/28` CSVs matched identically**.
