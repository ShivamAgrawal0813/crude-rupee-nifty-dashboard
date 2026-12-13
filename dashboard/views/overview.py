"""Overview workspace: WHAT -> SO WHAT -> Market Snapshot -> Investment Committee View."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from dashboard.calculations import (
    build_committee_insights,
    build_market_snapshot_table,
    get_executive_kpis,
)
from dashboard.design_system import COLORS, render_html, status_badge_html


def _render_section_divider(title: str, subtitle: str) -> None:
    render_html(
        f"""
        <div class="sec-head">
            <span class="sec-title">{html.escape(title)}</span>
            <span class="sec-sub">{html.escape(subtitle)}</span>
        </div>
        """
    )


def render_overview_page(data: dict[str, pd.DataFrame]) -> None:
    """Render the Overview page answering 'What should I know right now?' in 5–10 seconds."""
    # 01 — Executive Summary (WHAT + SO WHAT)
    render_html(
        """
        <div class="exec-hero">
            <h1 class="exec-headline">The rupee shows a stronger observed relationship with Indian equities than crude oil does.</h1>
            <p class="exec-sowhat" style="margin-bottom:0.45rem;">
                Across the study period, changes in USD/INR had a stronger observed relationship with Nifty 50 returns than changes in Brent crude oil prices (in USD or INR).
            </p>
            <p class="exec-qual">
                Based on matched daily returns from April 2016 to March 2026 (2,265 trading sessions).
                These numbers summarize how markets moved together historically—they do not prove cause and effect or forecast future prices.
            </p>
        </div>
        """
    )

    # Executive KPI Strip (4 restrained analytical modules with "Why it matters")
    kpis = get_executive_kpis(data)
    tone_colors = {
        "positive": COLORS["positive"],
        "negative": COLORS["negative"],
        "accent": COLORS["accent"],
    }
    cells_html = []
    for item in kpis:
        val_color = tone_colors.get(item["tone"], COLORS["text_primary"])
        badge = status_badge_html(item["badge"])
        cells_html.append(
            f"""
            <div class="kpi-cell">
                <div class="kpi-cell-top">
                    <span class="kpi-cell-label">{html.escape(item['label'])}</span>
                    {badge}
                </div>
                <div class="kpi-cell-val" style="color:{val_color};">{html.escape(item['value'])}</div>
                <div class="kpi-cell-period">{html.escape(item['period'])}</div>
                <div class="kpi-cell-interp">{html.escape(item['interpretation'])}</div>
                <div class="kpi-cell-why"><strong style="color:#F3F5F8;">Why it matters:</strong> {html.escape(item['why'])}</div>
            </div>
            """
        )
    render_html(f'<div class="kpi-strip">{"".join(cells_html)}</div>')

    # 01b — Compact Plain-English Reader Guide (A–F)
    _render_section_divider(
        "How to Read This Dashboard",
        "Six plain-English definitions behind every metric and chart (A–F)",
    )
    render_html(
        """
        <div class="guide-grid">
            <div class="guide-item">
                <div class="guide-term">A. Correlation (-1 to +1)</div>
                <div class="guide-desc">Measures how often two returns move together. Near +1 means they move up together; near -1 means one drops when the other rises; near 0 means little consistent link.</div>
            </div>
            <div class="guide-item">
                <div class="guide-term">B. What USD/INR means</div>
                <div class="guide-desc">USD/INR is the number of rupees needed to buy 1 US dollar. When USD/INR rises, the rupee has weakened; when it falls, the rupee has strengthened.</div>
            </div>
            <div class="guide-item">
                <div class="guide-term">C. Brent in USD vs INR</div>
                <div class="guide-desc">Global oil trades in USD, while India pays in rupees. Checking both tests whether exchange rates alter crude oil's relationship with Indian stocks.</div>
            </div>
            <div class="guide-item">
                <div class="guide-term">D. Sensitivity (Beta)</div>
                <div class="guide-desc">Estimates how much Indian stock returns moved, on average, when oil or USD/INR changed by 1% on the same day.</div>
            </div>
            <div class="guide-item">
                <div class="guide-term">E. Explanatory share (R²)</div>
                <div class="guide-desc">Shows what percentage of daily stock ups and downs can be explained by oil or USD/INR together. Low R² means most stock swings come from other factors.</div>
            </div>
            <div class="guide-item">
                <div class="guide-term">F. What this does NOT tell us</div>
                <div class="guide-desc">A historical relationship does not prove one market causes the other, nor does it turn stress tests or past correlations into guarantees or market forecasts.</div>
            </div>
        </div>
        """
    )

    # 02 — Market Snapshot (Compact institutional monitoring table + 90-session sparklines)
    snap_df, snap_meta = build_market_snapshot_table(data["compiled"], spark_len=90)
    _render_section_divider(
        "Market Snapshot",
        f"Latest matched close: {snap_meta['latest_date']} (research snapshot, not live quotes) · 2026 YTD window: {snap_meta['ytd_start']} – {snap_meta['latest_date']}",
    )
    st.dataframe(
        snap_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Instrument": st.column_config.TextColumn("Market series", width="medium"),
            "Current": st.column_config.TextColumn("Latest close"),
            "YTD (%)": st.column_config.NumberColumn("2026 YTD", format="%+.2f%%"),
            "Direction": st.column_config.TextColumn("2026 Direction"),
            "90-Session Trend": st.column_config.LineChartColumn("Recent 90-session trend", width="medium"),
            "Why it matters": st.column_config.TextColumn("Why it matters", width="large"),
        },
    )

    # 03 — Five findings in plain English
    _render_section_divider(
        "Five findings in plain English",
        "Key conclusions from the 10-year study and what they mean for risk monitoring",
    )
    insights = build_committee_insights(data)
    row_blocks = []
    for ins in insights:
        badge = status_badge_html(ins["badge"])
        row_blocks.append(
            f"""
            <div class="insight-row">
                <div class="insight-num">{html.escape(ins['num'])}</div>
                <div>
                    <div class="insight-title">{html.escape(ins['title'])}</div>
                    {badge}
                </div>
                <div class="insight-evidence">
                    <div class="insight-col-head">SUPPORTING EVIDENCE</div>
                    <div class="insight-stat">{html.escape(ins['stat'])}</div>
                    <div class="insight-text">{html.escape(ins['evidence'])}</div>
                </div>
                <div class="insight-implication">
                    <div class="insight-col-head">WHAT THIS MEANS IN PRACTICE</div>
                    <div class="insight-text">{html.escape(ins['implication'])}</div>
                </div>
            </div>
            """
        )
    render_html(f'<div class="insight-list">{"".join(row_blocks)}</div>')

    # 04 — How to Present These Findings (1–6 Presentation Walkthrough)
    _render_section_divider(
        "How to Present These Findings",
        "Recommended 6-step sequence and spoken talking points for presenting this research",
    )
    with st.expander("Open step-by-step presentation sequence and speaker notes", expanded=False):
        render_html(
            """
            <div class="present-list">
                <div class="present-row">
                    <div class="present-num">01</div>
                    <div>
                        <div class="present-title">Open with the main question and headline conclusion (Overview)</div>
                        <div class="present-say">"Over ten years of matched daily market data from April 2016 to March 2026, changes in the rupee-dollar exchange rate moved far more closely with Indian stocks than crude oil prices did. When the rupee weakened, stocks generally fell on the same day."</div>
                    </div>
                </div>
                <div class="present-row">
                    <div class="present-num">02</div>
                    <div>
                        <div class="present-title">Compare currency and oil correlations across horizons (Relationships)</div>
                        <div class="present-say">"On a daily basis, USD/INR correlation with Nifty 50 is -0.3140, more than twice the size of Brent USD at +0.1382. Notice also that converting oil into rupees drops the correlation to +0.1086, so mixing the two blurs the risk picture, and Nifty 50 behaves almost identically to Nifty 500."</div>
                    </div>
                </div>
                <div class="present-row">
                    <div class="present-num">03</div>
                    <div>
                        <div class="present-title">Show why averages are unstable and why timing rules fail (Relationships)</div>
                        <div class="present-say">"Looking at 60-session rolling stretches, crude's relationship flipped from negative to positive depending on whether the shock was a pandemic collapse or an inflation/supply shock—and USD/INR stayed negative across all 72 valid windows. Meanwhile, yesterday's oil or currency move shows near-zero link to future stock days, ruling out short-term timing."</div>
                    </div>
                </div>
                <div class="present-row">
                    <div class="present-num">04</div>
                    <div>
                        <div class="present-title">Explain how much variation models actually explain (Sensitivity)</div>
                        <div class="present-say">"Using statistical sensitivity estimates, crude oil alone explains less than 2% of daily Nifty swings (R² = 1.91%). Including USD/INR lifts explained variation to 11.49%, showing currency carries most of the measurable link—yet nearly 89% of stock volatility still comes from other equity drivers."</div>
                    </div>
                </div>
                <div class="present-row">
                    <div class="present-num">05</div>
                    <div>
                        <div class="present-title">Walk through a hypothetical stress scenario and real history (Stress Tests)</div>
                        <div class="present-say">"If Brent crude hypothetically jumped 20% alongside a 5% rupee weakening, our historical model points to an illustrative -4.41% equity move—mostly driven by the -5.14% currency component rather than crude (+0.76%). Comparing real episodes like 2020 and March 2026 reminds us these are scenario guides, not predictions."</div>
                    </div>
                </div>
                <div class="present-row">
                    <div class="present-num">06</div>
                    <div>
                        <div class="present-title">Close with data discipline and transparent limitations (Methodology)</div>
                        <div class="present-say">"Every figure rests on verified public sources without artificial forward-filling across US and Indian holidays, which is why we also report zero continuous 180-day windows transparently. The practical takeaway for risk monitoring is clear: watch the rupee closely, scenario-test oil by shock type, and never rely on one static average correlation."</div>
                    </div>
                </div>
            </div>
            """
        )
