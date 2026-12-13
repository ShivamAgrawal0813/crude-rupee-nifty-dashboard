"""Scenario & Stress Testing view grounded strictly in validated regression sensitivities and verified events."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from dashboard.calculations import calculate_scenario_sensitivity, explain_scenario_output
from dashboard.charts import make_scenario_bar_chart
from dashboard.design_system import COLORS, render_html, status_badge_html


def _section_head(title: str, sub: str) -> None:
    render_html(
        f'<div class="sec-head"><span class="sec-title">{html.escape(title)}</span>'
        f'<span class="sec-sub">{html.escape(sub)}</span></div>'
    )


def _render_chart_explain(exp: dict[str, str]) -> None:
    render_html(
        f"""
        <div class="chart-explain">
            <div class="chart-explain-col">
                <div class="chart-explain-head">What am I looking at?</div>
                <div class="chart-explain-body">{html.escape(exp['what'])}</div>
            </div>
            <div class="chart-explain-col">
                <div class="chart-explain-head">What does the result mean?</div>
                <div class="chart-explain-body">{html.escape(exp['result'])}</div>
            </div>
            <div class="chart-explain-col">
                <div class="chart-explain-head">Why does it matter?</div>
                <div class="chart-explain-body">{html.escape(exp['why'])}</div>
            </div>
        </div>
        """
    )


def render_stress_tests_page(data: dict[str, pd.DataFrame]) -> None:
    """Render plain-English hypothetical shock explorer + readable historical stress episodes."""
    _section_head(
        "What happens under hypothetical market shocks?",
        "Scenario & Stress Testing — Illustrative historical sensitivity only, not a market prediction",
    )

    render_html(
        f"""
        <div class="quiet-note">
            {status_badge_html("CAUTION")} &nbsp;
            <strong>Illustrative stress check — not a forecast or proof of cause:</strong> These numbers apply historical daily statistical averages (2016–2026) to hypothetical oil and rupee shocks. Actual market outcomes may differ substantially—real supply shocks (such as March 2026) have inverted historical averages, and nearly 89% of daily stock variance comes from other factors.
        </div>
        """
    )

    ctl1, ctl2, ctl3, ctl4 = st.columns([1.0, 1.0, 1.05, 1.25], gap="small")
    with ctl1:
        oil_shock = st.selectbox(
            "Hypothetical Oil Move (Brent USD)",
            options=[-20.0, -10.0, 0.0, 10.0, 20.0, 30.0],
            index=4,
            format_func=lambda v: f"{v:+.0f}%",
            key="scen_oil",
        )
    with ctl2:
        fx_shock = st.selectbox(
            "Hypothetical Rupee Move (USD/INR)",
            options=[-2.0, 0.0, 2.0, 5.0, 10.0],
            index=3,
            format_func=lambda v: f"{v:+.0f}% ({'INR weaker' if v > 0 else ('INR stronger' if v < 0 else 'No change')})",
            key="scen_fx",
        )
    with ctl3:
        eq_choice = st.selectbox(
            "Stock Benchmark",
            options=["nifty50", "nifty500"],
            format_func=lambda k: "Nifty 50 TRI" if k == "nifty50" else "Nifty 500 TRI",
            key="scen_eq",
        )
    with ctl4:
        model_mode = st.selectbox(
            "Estimation Model",
            options=["multivariate", "bivariate_crude"],
            format_func=lambda k: "Combined Model (Brent USD + USD/INR)" if k == "multivariate" else "Crude-Only Model (Brent USD Only)",
            key="scen_mode",
        )

    scen = calculate_scenario_sensitivity(data["regression_results"], oil_shock, fx_shock, eq_choice, model_mode)
    eq_name = "Nifty 50 TRI" if eq_choice == "nifty50" else "Nifty 500 TRI"

    left_col, right_col = st.columns([7, 5], gap="medium")
    with left_col:
        st.plotly_chart(make_scenario_bar_chart(scen), width="stretch", theme=None)

    with right_col:
        total_color = COLORS["positive"] if scen["total_equity_pct"] >= 0 else COLORS["negative"]
        fx_note = (
            f"{scen['fx_component_pct']:+.2f}% (sensitivity {scen['beta_fx']:+.4f}; 95% confidence range: {scen['fx_ci_pct'][0]:+.2f}% to {scen['fx_ci_pct'][1]:+.2f}%)"
            if scen["fx_supported"]
            else "Not included in crude-only model; switch to Combined Model above to include currency moves."
        )
        render_html(
            f"""
            <div style="background:#161B24;border:1px solid #262F3F;border-radius:6px;padding:1.1rem 1.2rem;">
                <div style="font-size:11px;font-weight:600;color:#9AA5B5;letter-spacing:0.06em;">COMBINED MODEL ESTIMATE ({html.escape(scen['model_id'])})</div>
                <div style="font-size:32px;font-weight:600;color:{total_color};font-variant-numeric:tabular-nums;margin:0.25rem 0;">{scen['total_equity_pct']:+.2f}%</div>
                <div style="font-size:13px;color:#B4BECB;margin-bottom:0.85rem;">Illustrative {html.escape(eq_name)} move under hypothetical {oil_shock:+.0f}% Brent &amp; {fx_shock:+.0f}% USD/INR (model explains {scen['r_squared']*100:.2f}% of daily variance, n = {scen['n_obs']:,}).</div>
                <div style="border-top:1px solid #262F3F;padding-top:0.7rem;font-size:13px;color:#B4BECB;line-height:1.5;">
                    <div><strong style="color:#F3F5F8;">Crude contribution:</strong> {scen['oil_component_pct']:+.2f}% (sensitivity {scen['beta_oil']:+.4f}; 95% range: {scen['oil_ci_pct'][0]:+.2f}% to {scen['oil_ci_pct'][1]:+.2f}%)</div>
                    <div style="margin-top:0.35rem;"><strong style="color:#F3F5F8;">Currency contribution:</strong> {html.escape(fx_note)}</div>
                </div>
            </div>
            """
        )
        if not scen["fx_supported"] and fx_shock != 0.0:
            render_html(
                '<div class="quiet-note">Note: Crude-only model excludes USD/INR, so your currency shock setting is omitted unless Combined Model is selected.</div>'
            )

    _render_chart_explain(explain_scenario_output(scen, eq_name))

    # Verified Historical Stress Episodes (Readable cards first; full archive in expander)
    _section_head(
        "Real Historical Market Episodes for Context",
        "Verified events from verified_event_timeline.csv showing why real shocks can differ from 10-year averages",
    )
    render_html(
        '<p style="margin:0 0 0.7rem 0;">These verified events occurred during notable oil, rupee, and equity market swings between 2017 and 2026. '
        'Dates mark when each event happened (separate from news publication dates) and provide context rather than proof of cause.</p>'
    )
    events_df = data["events"].sort_values("event_date")
    cats = ["All Categories"] + sorted(events_df["event_category"].unique().tolist())
    sel_cat = st.selectbox("Filter real-world episodes by topic", cats, index=0, key="stress_ev_cat")
    ev_sub = events_df if sel_cat == "All Categories" else events_df[events_df["event_category"] == sel_cat]

    cards_html = []
    for _, row in ev_sub.iterrows():
        ev_d = row["event_date"].strftime("%d %b %Y")
        pub_d = row["publication_date"].strftime("%d %b %Y")
        cards_html.append(
            f"""
            <div class="episode-card">
                <div class="episode-top">
                    <span class="episode-title">{html.escape(ev_d)} — {html.escape(str(row['event_title']))}</span>
                    <span class="episode-meta">{html.escape(str(row['event_category']))} · Source published: {html.escape(pub_d)}</span>
                </div>
                <div class="episode-summary">{html.escape(str(row['event_description']))} Context: {html.escape(str(row['potential_market_channel']))}</div>
            </div>
            """
        )
    render_html("".join(cards_html))

    with st.expander("View structured event log, verification status, and original public links"):
        view_df = pd.DataFrame(
            {
                "Event Date": ev_sub["event_date"].dt.strftime("%Y-%m-%d"),
                "Publication Date": ev_sub["publication_date"].dt.strftime("%Y-%m-%d"),
                "Event": ev_sub["event_title"],
                "Category": ev_sub["event_category"],
                "Market Channel Context (Non-Causal)": ev_sub["potential_market_channel"],
                "Source": ev_sub["primary_source_url"],
            }
        )
        st.dataframe(
            view_df,
            width="stretch",
            hide_index=True,
            column_config={"Source": st.column_config.LinkColumn("Source", display_text="Open Source")},
        )
