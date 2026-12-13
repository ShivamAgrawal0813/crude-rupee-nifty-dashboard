# Dashboard Usability Review — Plain-English Upgrade

**Project:** Crude, Rupee and Nifty Correlation Dashboard — Investment Risk Monitor  
**Scope:** UI copy, progressive technical disclosure, filter-dynamic chart explanations, presentation walkthrough, and preservation verification across all five Streamlit workspaces (`Overview`, `Relationships`, `Sensitivity`, `Stress Tests`, `Methodology`).

---

## 1. Plain-English Overview & Navigation Design

- **Executive clarity first:** `Overview` now pairs the core finding (*"The rupee shows a stronger observed relationship with Indian equities than crude oil does."*) with an immediate plain-English sub-headline, four KPI cards enriched with **"Why it matters:"** explanations, and a compact 6-part **"How to Read This Dashboard"** (`A`–`F`) reference grid.
- **Plain-English conclusions & presentation support:** Renamed *"Investment Committee View"* to **"Five findings in plain English"** and added a collapsible 6-step **"How to Present These Findings"** guide providing spoken-style talking points aligned directly with each workspace.
- **Consistent non-analyst labeling:** Technical section headings were converted to question-led English (`How are these markets connected?`, `Has the relationship changed over time?`, `Does one market move before another?`, `Do large-cap and broader-market stocks behave differently?`, `How strongly are equities associated with crude oil and currency movements?`, `What happens under hypothetical market shocks?`, `How did we reach these findings?`).

## 2. Dynamic Plain-English Chart Explanations

Every major visualization (`Relationships` heatmap, 60-session rolling chart, lead-lag bar chart, Nifty 50 vs 500 comparison bar chart, `Sensitivity` coefficient plot, and `Stress Tests` scenario output) renders a dynamic three-column explanation box generated from the active filtered slice in `dashboard/calculations.py`:

- **What am I looking at?** — Plain definition of the active view, series, and sample window.
- **What does the result mean?** — Recalculated from the live filtered sample (`n_obs`, date span, valid rolling counts, active `k=0` / `k=1..20` values, or live shock components) without static stale text.
- **Why does it matter?** — Practical portfolio risk interpretation highlighting limitations and non-causality.

## 3. Progressive Technical Disclosure

Technical terminology was retained accurately for academic and quantitative scrutiny inside clearly labeled collapsible expanders:

- `Relationships`: *"View statistical details (5×5 Correlation Explorer matrix, p-values, and 95% confidence intervals)"*.
- `Sensitivity`: Separated into four plain-English expandable sections:
  1. *Detailed model estimates (OLS regression table & confidence intervals)*
  2. *How reliable are these estimates? (HC3 & HAC statistical reliability checks)*
  3. *Does the model have statistical weaknesses? (Residual diagnostics)*
  4. *How do relationships differ across market environments? (Market regime checks)*
- `Stress Tests`: Individual event cards place **Event Date**, **Event Title**, plain-English summary, and **Source Publication Date** upfront, while preserving the full verified log and links inside an expander.
- `Methodology`: Reorganised into eight plain-English numbered expanders (`1`–`8`) under *"How did we reach these findings?"*.

## 4. Analytical & Data Preservation Verification

- **Baseline immutability verified:** Zero changes made to raw (`data/raw/`), interim (`data/interim/`), processed (`data/processed/`), or Day 2–5 validated analysis outputs (`reports/analysis/`). Clean-room pipeline verification (`python -m src.verify_reproducibility`) confirms all 28 tracked CSV files and 62 baseline SHA-256 hashes remain untouched.
- **Key numerical baselines preserved exactly:**
  - `USD/INR` vs `Nifty 50` daily correlation: `-0.3140` (`n = 2,265`)
  - `Brent USD` vs `Nifty 50` daily correlation: `+0.1382` (`n = 2,265`)
  - `Brent INR` vs `Nifty 50` daily correlation: `+0.1086` (`n = 2,265`)
  - `Nifty 50` vs `Nifty 500` monthly correlation: `+0.9817` (`n = 119`)
  - Combined model `M5` `R²`: `0.1149` (`11.49%`), `USD/INR` slope `-1.0807`, `Brent USD` only `M1` `R²`: `0.0191` (`1.91%`)
  - Default `+20%` Brent / `+5%` USD/INR stress test (`M5`, Nifty 50): crude contribution `+0.76%`, currency contribution `-5.14%`, combined estimate `-4.41%`
  - Session-continuous rolling windows: `72` valid 60-session windows and `0` valid 180-session windows.

## 5. Validation & Test Results

All checks executed against the final dashboard code:

- **Automated Dashboard & AppTest Suite (`test_dashboard.py`):** Exit code `0` — calculation checks, Plotly chart builds, all five Streamlit workspaces (`Overview`, `Relationships`, `Sensitivity`, `Stress Tests`, `Methodology`), interactive filters, narrow edge-case slicing, dynamic chart explanations, and raw-HTML leak assertions (`0` leaks) passed.
- **Visual QA & WCAG Contrast Audit (`verify_visual_qa.py`):** Exit code `0` — verified `.streamlit/config.toml` obsidian dark theme settings and `12/12` text-background contrast pairs at `>= 4.5:1`.
- **Live Server Probe (`probe_streamlit_http.py`):** Exit code `0` — verified live Streamlit server health check (`HTTP HEALTH: 200 (ok)`) and root page load (`HTTP ROOT: 200`, body length `7,863`).
- **Baseline Hash & Documentation Audit (`audit_all_checks.py`):** Exit code `0` — verified `0` broken Markdown links, `0` notebook control characters, brief-to-CSV exact alignment, `18` valid submission checklist rows, and `62/62` unchanged baseline data/CSV SHA-256 hashes.
- **Clean-Room Reproducibility (`python -m src.verify_reproducibility`):** Exit code `0` — confirmed `ALL ACCEPTANCE & CLEAN-ROOM REPRODUCIBILITY CHECKS PASSED (28/28 CSVs matched identically)`.

## 6. Remaining Constraints & Honest Boundaries

- Chrome DevTools (`127.0.0.1:9222`) was unavailable in this headless verification environment; visual and functional checks were performed via Streamlit `AppTest` across all five pages, WCAG color-contrast verification on all CSS tokens (`>= 4.5:1`), and live HTTP probing of the running Streamlit server.
- Because linear sensitivity estimates explain `11.49%` of daily equity variance at most and real-world supply shocks can reverse historical correlations (e.g., March 2026), all scenario outputs remain explicitly labeled as illustrative historical associations rather than forecasts.

