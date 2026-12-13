"""Relationships workspace: Correlation Explorer, Rolling Relationships, Lead-Lag, and Index Alignment."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from dashboard.calculations import (
    FREQ_META,
    build_index_comparison_table,
    explain_correlation_chart,
    explain_index_comparison_chart,
    explain_lead_lag_chart,
    explain_rolling_chart,
    get_correlation_matrix_and_meta,
    get_lead_lag_data,
    get_rolling_window_slice,
)
from dashboard.charts import (
    make_correlation_heatmap,
    make_focused_driver_heatmap,
    make_index_comparison_chart,
    make_lead_lag_chart,
    make_rolling_correlation_chart,
)
from dashboard.design_system import render_html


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


def render_relationships_page(data: dict[str, pd.DataFrame]) -> None:
    """Render plain-English relationship charts with filter-dynamic interpretations."""
    compiled_df = data["compiled"]
    min_dt = compiled_df["date"].min().date()
    max_dt = compiled_df["date"].max().date()

    if "rel_dates" not in st.session_state:
        st.session_state["rel_dates"] = (min_dt, max_dt)

    # Focused inline filter strip
    c1, c2, c3, c4, c5 = st.columns([1.2, 0.9, 0.9, 1.35, 0.65], gap="small")
    with c1:
        freq_choice = st.selectbox(
            "Time Horizon (Frequency)",
            options=["daily", "weekly", "monthly", "annual"],
            format_func=lambda k: FREQ_META[k]["label"],
            key="rel_freq",
        )
    with c2:
        equity_choice = st.selectbox(
            "Stock Benchmark",
            options=["nifty50", "nifty500"],
            format_func=lambda k: "Nifty 50 TRI" if k == "nifty50" else "Nifty 500 TRI",
            key="rel_equity",
        )
    with c3:
        driver_choice = st.selectbox(
            "Market Driver",
            options=["usdinr", "brent_usd", "brent_inr"],
            format_func=lambda k: {"usdinr": "USD/INR", "brent_usd": "Brent USD", "brent_inr": "Brent INR"}[k],
            key="rel_driver",
        )
    with c4:
        date_sel = st.date_input("Date Window", min_value=min_dt, max_value=max_dt, key="rel_dates")
    with c5:
        st.markdown('<div style="height:24px;"></div>', unsafe_allow_html=True)
        if st.button("Reset", key="rel_reset", width="stretch"):
            st.session_state["rel_dates"] = (min_dt, max_dt)
            st.rerun()

    if isinstance(date_sel, tuple) and len(date_sel) == 2:
        s_dt, e_dt = date_sel
    else:
        s_dt = date_sel[0] if isinstance(date_sel, (list, tuple)) else date_sel
        e_dt = max_dt
    if s_dt > e_dt:
        s_dt, e_dt = e_dt, s_dt
    start_ts, end_ts = pd.Timestamp(s_dt), pd.Timestamp(e_dt)

    freq_lbl = FREQ_META[freq_choice]["label"]
    equity_lbl = "Nifty 50 TRI" if equity_choice == "nifty50" else "Nifty 500 TRI"
    driver_lbl = {"usdinr": "USD/INR", "brent_usd": "Brent USD", "brent_inr": "Brent INR"}[driver_choice]
    driver_col = f"{driver_choice}_log_return"
    equity_col = f"{equity_choice}_tri_log_return"

    # A — How are these markets connected? (Correlation Explorer)
    _section_head(
        "How are these markets connected?",
        f"Return correlations across {FREQ_META[freq_choice]['plain_label']} ({s_dt} to {e_dt})",
    )
    render_html(
        '<p style="margin:0 0 0.7rem 0;">Correlation measures whether two markets usually rise and fall together (positive, up to +1) or move in opposite directions (negative, down to -1) over the same period.</p>'
    )
    corr_res = get_correlation_matrix_and_meta(data, freq_choice, start_ts, end_ts)

    if not corr_res["available"]:
        render_html(
            f'<div class="quiet-note">Only {corr_res["n_obs"]} matched periods fall inside {s_dt}–{e_dt} for {freq_lbl}. Select at least 4 periods to compute correlations.</div>'
        )
    else:
        if corr_res["low_sample"]:
            render_html(
                f'<div class="quiet-note">Small-sample note: only n = {corr_res["n_obs"]} observations fall in this view ({corr_res["date_min"]} to {corr_res["date_max"]}). Small counts show rough context, not firm averages.</div>'
            )

        left_col, right_col = st.columns([7, 5], gap="medium")
        with left_col:
            st.plotly_chart(make_focused_driver_heatmap(corr_res["matrix"], corr_res["n_obs"], freq_lbl), width="stretch", theme=None)
        with right_col:
            mat = corr_res["matrix"]
            concise_df = pd.DataFrame(
                [
                    {
                        "Market Driver": d_lbl,
                        "Nifty 50": float(mat.loc[d_col, "nifty50_tri_log_return"]),
                        "Nifty 500": float(mat.loc[d_col, "nifty500_tri_log_return"]),
                        "Direction": "Moves opposite (negative)" if float(mat.loc[d_col, "nifty50_tri_log_return"]) < 0 else "Moves slightly together (+)",
                    }
                    for d_col, d_lbl in [
                        ("usdinr_log_return", "USD/INR"),
                        ("brent_usd_log_return", "Brent USD"),
                        ("brent_inr_log_return", "Brent INR"),
                    ]
                ]
            )
            st.dataframe(
                concise_df.style.format({"Nifty 50": "{:+.4f}", "Nifty 500": "{:+.4f}"}),
                width="stretch",
                hide_index=True,
            )
            st.caption(
                f"Sample size: {corr_res['n_obs']:,} matched observations ({corr_res['date_min']} to {corr_res['date_max']})."
            )

        _render_chart_explain(
            explain_correlation_chart(
                corr_res["matrix"],
                int(corr_res["n_obs"]),
                str(corr_res["date_min"]),
                str(corr_res["date_max"]),
                freq_choice,
                bool(corr_res["is_filtered"]),
            )
        )

        with st.expander("View statistical details (5×5 Correlation Explorer matrix, p-values, and 95% confidence intervals)"):
            st.plotly_chart(make_correlation_heatmap(corr_res["matrix"], corr_res["n_obs"], freq_lbl), width="stretch", theme=None)
            counts_sub = data["corr_counts"][data["corr_counts"]["frequency"] == freq_choice][
                ["label_x", "label_y", "n_pairs", "pearson_r", "p_value", "ci_95_low", "ci_95_high", "strength", "small_sample_caution"]
            ]
            st.dataframe(counts_sub, width="stretch", hide_index=True)

    # B — Has the relationship changed over time? (Rolling Relationships)
    _section_head(
        "Has the relationship changed over time?",
        f"Rolling 60-trading-session (~3-month) windows for {equity_lbl} · 72 valid 60-session windows; 0 valid 180-session windows",
    )
    render_html(
        '<p style="margin:0 0 0.7rem 0;">Instead of relying on one 10-year average, this chart checks continuous 60-trading-day (~3-month) stretches. Gaps appear whenever US or Indian holidays interrupt consecutive trading streaks—we leave those gaps blank rather than inventing prices, which is why zero unbroken 180-session windows exist.</p>'
    )
    roll_ctl1, roll_ctl2 = st.columns([2, 1])
    with roll_ctl1:
        roll_mode = st.radio(
            "Lines Shown",
            options=["all", driver_choice],
            format_func=lambda k: "All Three Drivers" if k == "all" else f"{driver_lbl} Only",
            horizontal=True,
            key="rel_roll_mode",
        )
    with roll_ctl2:
        show_ev = st.checkbox("Show verified historical events", value=True, key="rel_show_ev")

    roll_slice = get_rolling_window_slice(data["rolling"], start_ts, end_ts)
    if roll_slice["valid_60_count"] == 0:
        render_html(
            f'<div class="quiet-note">No unbroken 60-session windows fall inside {s_dt}–{e_dt}. Valid windows occur during May–Aug stretches in 2017, 2019, 2020, 2024, and 2025.</div>'
        )
        _render_chart_explain(explain_rolling_chart(roll_slice, equity_lbl, roll_mode, str(s_dt), str(e_dt)))
    else:
        fig_roll = make_rolling_correlation_chart(
            roll_slice["df"], data["events"], equity_choice, equity_lbl, show_events=show_ev, selected_driver=roll_mode
        )
        st.plotly_chart(fig_roll, width="stretch", theme=None)
        _render_chart_explain(explain_rolling_chart(roll_slice, equity_lbl, roll_mode, str(s_dt), str(e_dt)))

    # C & D — Does one market move before another? & Large-Cap vs Broad Market
    c_ll, c_idx = st.columns([6, 6], gap="medium")
    with c_ll:
        _section_head(
            "Does one market move before another?",
            f"Lead-lag test: {driver_lbl} vs {equity_lbl} (up to 20 sessions ahead or behind)",
        )
        render_html(
            '<p style="margin:0 0 0.65rem 0;">Negative bars on the right (k &gt; 0) test whether crude or rupee moves help predict stocks 1–20 trading days later; k = 0 shows same-day movement.</p>'
        )
        ll_res = get_lead_lag_data(data, f"{driver_choice}_vs_{equity_choice}", driver_col, equity_col, start_ts, end_ts)
        if not ll_res["available"]:
            render_html('<div class="quiet-note">Too few matched trading days in this slice for a 20-day lead-lag check.</div>')
        else:
            st.plotly_chart(make_lead_lag_chart(ll_res["df"], driver_lbl, equity_lbl), width="stretch", theme=None)
        _render_chart_explain(explain_lead_lag_chart(ll_res, driver_lbl, equity_lbl))

    with c_idx:
        _section_head(
            "Do large-cap and broader-market stocks behave differently?",
            f"Nifty 50 TRI vs Nifty 500 TRI ({freq_lbl} · Monthly co-movement r = +0.9817)",
        )
        render_html(
            '<p style="margin:0 0 0.65rem 0;">Compares large-cap companies (Nifty 50) with the broader Indian market (Nifty 500) to see if either benchmark offers shelter from oil or currency swings.</p>'
        )
        comp_df, inter_corr = build_index_comparison_table(data, start_ts, end_ts)
        if comp_df.empty or comp_df[comp_df["Frequency"] == freq_lbl].empty:
            render_html('<div class="quiet-note">Insufficient observations inside selected dates for side-by-side comparison.</div>')
        else:
            st.plotly_chart(make_index_comparison_chart(comp_df, freq_lbl), width="stretch", theme=None)
        _render_chart_explain(explain_index_comparison_chart(comp_df, inter_corr, freq_choice))
