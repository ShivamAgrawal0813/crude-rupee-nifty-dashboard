# Dashboard Validation Report

**Project:** Crude, Rupee and Nifty — Investment Risk Monitor  
**Entrypoint:** [`dashboard/app.py`](../dashboard/app.py) (`streamlit==1.68.0`, `plotly==7.2.0`)  
**Snapshot Coverage:** `2016-04-04` to `2026-03-30` (within 01 Apr 2016–31 Mar 2026 study period; latest NSE close: 30 Mar 2026)

---

## 1. Architecture & Workspace Coverage

| Workspace | Modules | Key Capabilities & Data Parity Verified |
|---|---|---|
| **AppShell & Design System** | `dashboard/app.py`, `dashboard/design_system.py` | Compact `CRUDE × FX × INDIAN EQUITIES` top header, 5-page `st.segmented_control` navigation, obsidian palette (`#0F131A` / `#161B24` / `#2EA89C`), 1280px max width, and CommonMark-safe `render_html()`. |
| **Overview** | `dashboard/views/overview.py` | Executive finding (`USD/INR -0.3140`, `Brent USD +0.1382`, `Brent INR +0.1086`, `Nifty 50 ↔ 500 +0.9817` monthly) with "Why it matters" KPI context, "How to Read This Dashboard" (`A`–`F`), Market Snapshot with 90-session sparklines, "Five findings in plain English", and 6-step speaker guide. |
| **Relationships** | `dashboard/views/relationships.py` | Plain-English Q&A headings (`How are these markets connected?`, `Has the relationship changed over time?`, `Does one market move before another?`, `Do large-cap and broader-market stocks behave differently?`), filter-dynamic 3-part chart explanations, and progressive 5×5 statistical details expander. |
| **Sensitivity** | `dashboard/views/sensitivity.py` | Primary OLS Coefficient Plot (`M1`–`M6`, `± 95% HC3 CI`, `n = 2,265`), plain-English beta/`R²`/`HC3`/`HAC` summary, 3-part chart explanation, and 4 titled expanders (`Detailed model estimates`, reliability checks, residual diagnostics, and regime checks). |
| **Stress Tests** | `dashboard/views/stress_tests.py` | Model-backed hypothetical shock sensitivity (`M5`/`M6` combined or `M1`/`M3` crude-only) with non-forecast disclosures, 3-part dynamic explanation, readable historical stress episode cards (event date separated from publication date), and full log expander. |
| **Methodology** | `dashboard/views/methodology.py` | Visible non-causation statement plus 8 numbered plain-English panels (`How did we reach these findings?`, `1.`–`8.`). |

---

## 2. Automated Validation & Integrity Results

1. **WCAG Contrast & Theme (`verify_visual_qa.py`):** `12/12` obsidian palette pairings `>= 4.5:1`.
2. **Unit, Chart & Multi-Page `AppTest` (`test_dashboard.py`):** Passed all calculation checks (`get_executive_kpis`, `build_market_snapshot_table`, `build_committee_insights`, `calculate_scenario_sensitivity`), all 7 Plotly chart builders, all 5 workspace tabs, interactive filters, edge date ranges, and zero-raw-HTML assertions (`0` `st.code` blocks, `0` exceptions).
3. **Live HTTP Probe (`probe_streamlit_http.py`):** `HTTP 200 (ok)` on `/_stcore/health` and `HTTP 200` on `/`.
4. **Baseline Integrity & Reproducibility (`audit_all_checks.py`, `src.verify_reproducibility`):** `0` broken relative links across docs, **`62/62` baseline data/CSV SHA-256 hashes unchanged**, and **`28/28` CSVs matched identically**.
