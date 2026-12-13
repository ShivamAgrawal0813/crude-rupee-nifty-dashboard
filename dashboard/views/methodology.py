"""Methodology & Limitations view: quiet, structured, collapsed by default."""

from __future__ import annotations

import streamlit as st

from dashboard.design_system import render_html


def render_methodology_page() -> None:
    """Render plain-English Methodology & Limitations workspace with collapsible technical details."""
    render_html(
        """
        <div class="sec-head">
            <span class="sec-title">How did we reach these findings?</span>
            <span class="sec-sub">Plain-English guide to our data sources, rules, statistical checks, and boundaries</span>
        </div>
        <div class="quiet-info">
            <strong>Core Principle:</strong> Every chart and estimate summarizes how crude oil, USD/INR, and Indian stocks moved together historically. They <strong>do not prove cause and effect</strong> or guarantee future market moves.
        </div>
        """
    )

    sections = [
        (
            "1. Data sources & period covered",
            """
            - **Study window:** `1 April 2016` to `31 March 2026` (matched common market dates span `4 April 2016` to `30 March 2026`, totaling `2,367` common trading days).
            - **Brent Crude (`brent_usd`):** U.S. Energy Information Administration (EIA) Europe Brent Spot Price (`USD/barrel`, `data/raw/RBRTEd.xls`, `2,539` observations).
            - **USD/INR (`usdinr`):** Official RBI reference rate (`BankWise.xls`, `1,509` rows) filled on RBI coverage gaps using official FBIL reference rates (`Reference Rates.csv`, `907` rows); all `400` overlapping dates match 100%.
            - **Brent in Rupees (`brent_inr`):** Calculated directly as `brent_usd * usdinr` (`INR/barrel`).
            - **Indian Stocks (`nifty50_tri`, `nifty500_tri`):** Official NSE Total Returns Index (`TRI`, including reinvested dividends; verified `TRI >= NTRI` across all `2,477` NSE trading sessions).
            """,
        ),
        (
            "2. Why daily percentage changes (returns) are used instead of prices",
            """
            - Comparing raw price levels over 10 years can look correlated just because prices grow over time. Instead, we measure **period-to-period returns** (`ln(P_t / P_{t-1})`, continuous log returns) for every correlation and sensitivity test.
            - **Daily returns (`2,265` rows):** Calculated only between back-to-back NSE trading days (`nse_session_gap == 1`); `101` multi-day holiday gaps are excluded cleanly and logged in `reports/data_quality/daily_excluded_multigap_intervals.csv`.
            - **Longer horizons:** Weekly (`W-FRI`, `520` rows), Monthly (`M`, `119` rows), and Indian Financial Year (`Y-MAR`, April–March, `9` rows) returns compare consecutive period-end closes.
            """,
        ),
        (
            "3. Why there are missing days and why no prices were guessed",
            """
            - International oil markets and Indian currency/stock markets observe different national holidays (and NSE held 10 special weekend sessions).
            - Rather than **forward-filling** (copying yesterday's price onto a closed market) or inventing numbers, we strictly match only days when **all four markets had real prices** (`2,367` common days; `110` unmatched NSE sessions omitted).
            - Preserving real trading calendars keeps zero-change holiday days from artificially distorting correlations.
            """,
        ),
        (
            "4. How rolling 60-day and 180-day comparisons work",
            """
            - Rolling windows test whether market relationships stayed steady over unbroken **60-trading-day (~3 months)** and **180-trading-day (~9 months)** stretches anchored on the official NSE session calendar.
            - Because no prices are guessed across missing days, any holiday gap inside a window pauses that streak—resulting in **72 valid 60-session windows** across five stretches (`2017, 2019, 2020, 2024, 2025`) and **0 valid 180-session windows** (longest unbroken streak is `100` consecutive sessions).
            """,
        ),
        (
            "5. How we test whether one market leads another",
            """
            - Lead-lag tests check correlations across trading-day offsets from `k = -20` to `k = +20` sessions (`Corr(r_X,t, r_Equity,t+k)`), anchored strictly on NSE session positions without skipping holiday gaps.
            - **Positive lags (`k > 0`)** ask whether oil or rupee moves show up **before** stock returns 1–20 trading days later; **`k = 0`** measures same-day movement.
            - Across all six pairs, same-day movement (`k = 0`) is strongest while every 1–20 day lead remains tiny (`|r| <= 0.0800`).
            """,
        ),
        (
            "6. How sensitivity and reliability are estimated",
            """
            - **Statistical estimation (OLS regression):** Measures average same-day stock percentage movement per 1% move in crude oil alone (`M1`–`M4`) or crude oil and USD/INR together (`M5`–`M6`, `n = 2,265`). Because `ln(brent_inr) = ln(brent_usd) + ln(usdinr)` mathematically, `Brent INR` is evaluated separately rather than alongside both components.
            - **Statistical reliability checks (HC3 & HAC):** Stock swings cluster during crises (non-normal fat tails, changing volatility, and short-run autocorrelation verified via Jarque-Bera, Breusch-Pagan, and Ljung-Box tests). Conservative **HC3** and **Newey–West HAC (`maxlags = 5`)** checks protect against false precision.
            - **Market environment checks:** Backward-looking 20-day regimes (`pre-t [t-20..t-1]`) are re-tested with **20-session moving-block bootstraps (`2,000` reps)** (`p >= 0.0555`) to ensure clustering over time is not overstated.
            """,
        ),
        (
            "7. How to interpret these numbers safely",
            """
            - **USD/INR (`r = -0.3140` daily)** shows a clear historical tendency for rupee weakness to accompany lower Indian stock returns, and it stays negative across all 72 valid 60-session windows.
            - **Brent crude (`r = +0.1382` USD, `+0.1086` INR daily)** explains under 2% of daily Nifty swings (`R² = 1.91%`) and flips direction depending on whether oil moves come from weak global demand (like 2020) or physical supply shocks (like March 2026).
            - **Verified historical episodes (`24` events, `30` public links documented in `docs/ai_usage_note.md`)** explain real-world context without claiming simple cause and effect.
            """,
        ),
        (
            "8. Key limitations to keep in mind",
            """
            - **Not causal and not a forecast:** Descriptive correlations and hypothetical scenario sensitivities cannot guarantee future equity returns.
            - **89% unexplained daily variance:** Even combining Brent USD and USD/INR explains `11.49%` of daily Nifty 50 swings (`R² = 0.1149`), meaning nearly `89%` comes from earnings, domestic liquidity, rates, and other equity forces.
            - **Small annual sample (`n = 9`):** Financial-year results carry wide uncertainty heavily shaped by extreme years.
            - **Different daily fixing times & retained extremes:** FBIL FX fixes at `1:30 PM` IST, European Brent spot updates later, and NSE closes at `3:30 PM` IST; all `99` extreme `3 × IQR` daily market shocks are preserved honestly in the dataset.
            """,
        ),
    ]

    for title, body in sections:
        with st.expander(title, expanded=False):
            st.markdown(body)

    st.caption(
        "Repository guides: `docs/data_dictionary.md` · `docs/data_consolidation_methodology.md` · "
        "`docs/return_construction_methodology.md` · `docs/analysis_methodology.md` · `docs/ai_usage_note.md` · `reports/final_submission_audit.md`"
    )
