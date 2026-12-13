# Dashboard Visual QA & Product Re-Architecture Report

**Project:** Crude, Rupee and Nifty — Investment Risk Monitor  
**Entrypoint:** [`dashboard/app.py`](../dashboard/app.py) (`streamlit==1.68.0`, `plotly==7.2.0`)  
**Status:** **Re-Architected & Programmatically Validated** *(Chrome DevTools `127.0.0.1:9222` unavailable locally; validated via `AppTest`, WCAG contrast checks, and live HTTP probe — see [dashboard_usability_review.md](dashboard_usability_review.md))*

---

## 1. Root Cause of Raw HTML Rendering Defect & Structural Fixes

- **Raw HTML leak root cause:** In the prior `render_committee_takeaways()` implementation, multi-line HTML f-strings (``<div class="takeaway-card">...``) carried `8` leading spaces of Python indentation inside `st.markdown(..., unsafe_allow_html=True)`. Under CommonMark, `>= 4` leading spaces define an indented code block (`<pre><code>`), causing Streamlit to display raw HTML markup to users.
- **Permanent fix (`dashboard/design_system.py`):** Replaced all prior card markup with `render_html()`, which strips leading indentation from every line (`line.lstrip()`) before rendering, and redesigned the Investment Committee View (`dashboard/views/overview.py`) as clean horizontal hairline editorial rows (`01`..`05`) with zero bloated boxes or raw HTML leaks (verified across all 5 views via automated `_assert_no_raw_html_leak()` assertions in `AppTest`).

---

## 2. Information Architecture & Product Hierarchy

Re-architected from a single scrolling research page into five focused institutional workspaces (`st.segmented_control` navigation under ``<AppShell />``):

1. **Overview (`WHAT? → SO WHAT? → Guide → Snapshot → Five Findings → Presenter Notes`):**
   - Integrated compact header (`CRUDE × FX × INDIAN EQUITIES · Investment Risk Monitor`) with top-right metadata (`Study Period: 1 Apr 2016 – 31 Mar 2026`, `Latest Snapshot: 30 Mar 2026`, `Data Status: Validated / Latest Available`).
   - Borderless editorial Executive Summary, 4-module Analytical KPI Strip (`-0.3140` USD/INR, `+0.1382` Brent USD, `+0.1086` Brent INR, `+0.9817` Nifty 50 ↔ 500 monthly) with "Why it matters", compact **How to Read This Dashboard** (`A`–`F`), **Market Snapshot** with 90-session sparklines, **Five findings in plain English**, and **How to Present These Findings** (`1`–`6`).
2. **Relationships (`Plain-English Questions + Filter-Dynamic Explanations`):**
   - `7 + 5` desktop layout centering the focused **3 Drivers × 2 Equity Indices** heatmap + summary table, discontinuous `60`-session rolling correlation chart (`72` valid windows; `0` valid `180`-session windows disclosed), NSE-session `k=-20..+20` Lead-Lag panel, Nifty 50 vs. Nifty 500 comparison, and 3-part dynamic chart explanations (`What / Result / Why`), with full `5×5` stats tucked inside **View statistical details**.
3. **Sensitivity (`Coefficient Plot + 4 Progressive Technical Expanders`):**
   - Primary dot-and-whisker OLS Coefficient Plot (`M1`–`M6`, `beta ± 95% HC3 CI`), plain-English beta/`R²`/`HC3`/`HAC` summary, 3-part chart explanation, and 4 focused technical expanders (model estimates, reliability checks, diagnostics, and market regimes).
4. **Stress Tests (`Hypothetical Shocks + Readable Historical Stress Cards`):**
   - Interactive hypothetical shock controls (`Brent USD` `-20%..+30%`, `USD/INR` `-2%..+10%`) backed strictly by validated OLS models (`M5`/`M6` combined or `M1`/`M3` crude-only), labeled as non-forecast illustrative stress estimates, paired with readable event cards (separating event dates from publication dates) and full structured log expander.
5. **Methodology (`How did we reach these findings?`):**
   - Visible non-causation principle paired with 8 collapsed plain-English numbered panels (`1.`–`8.`).

---

## 3. Restrained Obsidian Design System & Contrast

- **Palette ([`.streamlit/config.toml`](../.streamlit/config.toml), [`dashboard/design_system.py`](../dashboard/design_system.py)):** Neutral obsidian canvas (`#0F131A`), elevated slate surface (`#161B24`), hairline borders (`#262F3F`), crisp off-white primary text (`#F3F5F8`), muted slate secondary text (`#B4BECB` / `#8491A4`), restrained teal accent (`#2EA89C`), sage positive (`#3FB68B`), coral negative (`#D96B6B`), and amber warning (`#D99B38`).
- **WCAG Contrast Verification (`verify_visual_qa.py`):** `12/12` color pairings exceed `4.5:1` (`17.04:1` primary text on obsidian, `15.81:1` on surface, `9.18:1` secondary, `5.40:1` muted metadata, `4.77:1–14.08:1` heatmap annotations).

---

## 4. Verification & Baseline Integrity

- **`test_dashboard.py`:** Calculation/chart unit tests, all `5` workspace views, interactive filter changes, tight edge date windows, and zero-raw-HTML leak checks passed (`0` exceptions, `0` `st.code` blocks).
- **`probe_streamlit_http.py`:** Verified `streamlit run dashboard/app.py` returned `HTTP 200 (ok)` on `/_stcore/health` and `HTTP 200` on `/`.
- **`audit_all_checks.py` & `src.verify_reproducibility`:** `0` broken links across docs, **`62/62` baseline data/CSV SHA-256 hashes unchanged**, and **`28/28` CSVs matched identically**.
