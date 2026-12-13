# Dashboard Visual QA & Product Re-Architecture Report

**Project:** Crude, Rupee and Nifty — Investment Risk Monitor  
**Entrypoint:** [`dashboard/app.py`](../dashboard/app.py) (`streamlit==1.68.0`, `plotly==7.2.0`)  
**Status:** **Re-Architected & Programmatically Validated** *(live Chrome screenshot inspection pending local server restart; Chrome DevTools remote debugging `127.0.0.1:9222` unavailable)*

---

## 1. Root Cause of Raw HTML Rendering Defect & Structural Fixes

- **Raw HTML leak root cause:** In the prior `render_committee_takeaways()` implementation, multi-line HTML f-strings (`<div class="takeaway-card">...`) carried `8` leading spaces of Python indentation inside `st.markdown(..., unsafe_allow_html=True)`. Under CommonMark, `>= 4` leading spaces define an indented code block (`<pre><code>`), causing Streamlit to display raw HTML markup to users.
- **Permanent fix (`dashboard/design_system.py`):** Replaced all prior card markup with `render_html()`, which strips leading indentation from every line (`line.lstrip()`) before rendering, and redesigned the Investment Committee View (`dashboard/views/overview.py`) as clean horizontal hairline editorial rows (`01`..`05`) with zero bloated boxes or raw HTML leaks (verified across all 5 views via automated `_assert_no_raw_html_leak()` assertions in `AppTest`).

---

## 2. Information Architecture & Product Hierarchy

Re-architected from a single scrolling research page into five focused institutional workspaces (`st.segmented_control` navigation under `<AppShell />`):

1. **Overview (`WHAT? → SO WHAT? → Snapshot → Committee View`):**
   - Integrated compact header (`CRUDE × FX × INDIAN EQUITIES · Investment Risk Monitor`) with top-right metadata (`Study Period: 1 Apr 2016 – 31 Mar 2026`, `Latest Snapshot: 30 Mar 2026`, `Data Status: Validated / Latest Available`).
   - Borderless editorial Executive Summary (`The rupee shows a stronger observed relationship with Indian equities than crude oil does.`), 4-module Analytical KPI Strip (`-0.3140` USD/INR, `+0.1382` Brent USD, `+0.1086` Brent INR, `+0.9817` Nifty 50 ↔ 500 monthly), **Market Snapshot** table with inline 90-session sparklines (`LineChartColumn`), and 5-row **Investment Committee View**.
2. **Relationships (`Correlation Explorer · Rolling · Lead-Lag · Large-Cap vs Broad Market`):**
   - `7 + 5` desktop layout centering the focused **3 Drivers × 2 Equity Indices** heatmap + concise summary table, with full `5×5` matrix, `p`-values, and 95% CIs tucked inside **View statistical details**.
   - Discontinuous `60`-session rolling correlation chart (`72` valid windows across 5 stretches; `0` valid `180`-session windows disclosed concisely), NSE-session `k=-20..+20` Lead-Lag panel, and Nifty 50 vs. Nifty 500 comparison.
3. **Sensitivity (`Coefficient Plot + Progressive Statistical Details`):**
   - Primary dot-and-whisker OLS Coefficient Plot (`M1`–`M6`, `beta ± 95% HC3 CI` + inline `R²` labels) paired with a compact summary table and collapsed **Statistical Details** (OLS/HC3/HAC SEs, Jarque-Bera/Breusch-Pagan/Ljung-Box diagnostics, and regime block-bootstrap tests).
4. **Stress Tests (`Scenario & Stress Testing + Verified Events`):**
   - Interactive hypothetical shock controls (`Brent USD` `-20%..+30%`, `USD/INR` `-2%..+10%`) backed strictly by validated OLS models (`M5`/`M6` multivariate or `M1`/`M3` crude-only), explicitly labeled **"Illustrative sensitivity — not a forecast"** with HC3 component intervals and verified historical crisis timelines.
5. **Methodology (`Quiet, Collapsed by Default`):**
   - Visible non-causation statement paired with 8 collapsed research panels (`Data`, `Return Construction`, `Sample`, `Correlation Method`, `Regression Method`, `Robust Inference`, `Interpretation`, `Limitations`).

---

## 3. Restrained Obsidian Design System & Contrast

- **Palette ([`.streamlit/config.toml`](../.streamlit/config.toml), [`dashboard/design_system.py`](../dashboard/design_system.py)):** Neutral obsidian canvas (`#0F131A`), elevated slate surface (`#161B24`), hairline borders (`#262F3F`), crisp off-white primary text (`#F3F5F8`), muted slate secondary text (`#B4BECB` / `#8491A4`), restrained teal accent (`#2EA89C`), sage positive (`#3FB68B`), coral negative (`#D96B6B`), and amber warning (`#D99B38`).
- **WCAG Contrast Verification (`verify_visual_qa.py`):** `12/12` color pairings exceed `4.5:1` (`17.04:1` primary text on obsidian, `15.81:1` on surface, `9.18:1` secondary, `5.40:1` muted metadata, `4.77:1–14.08:1` heatmap annotations).

---

## 4. Verification & Baseline Integrity

- **`test_dashboard.py`:** Calculation/chart unit tests, all `5` workspace views, interactive filter changes, tight edge date windows, and zero-raw-HTML leak checks passed (`0` exceptions, `0` `st.code` blocks).
- **`probe_streamlit_http.py`:** Verified `streamlit run dashboard/app.py` returned `HTTP 200 (ok)` on `/_stcore/health` and `HTTP 200` on `/`.
- **`audit_all_checks.py` & `src.verify_reproducibility`:** `0` broken links across docs, **`62/62` baseline data/CSV SHA-256 hashes unchanged**, and **`28/28` CSVs matched identically**.
