"""Sensitivity Analysis view: Coefficient plot primary, full statistical details progressive."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from dashboard.calculations import explain_coefficient_chart
from dashboard.charts import make_coefficient_plot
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


def render_sensitivity_page(data: dict[str, pd.DataFrame]) -> None:
    """Render plain-English market sensitivity view with four focused collapsible technical sections."""
    reg_df = data["regression_results"]
    diag_df = data["regression_diagnostics"]
    regime_df = data["regime_comparison"]

    _section_head(
        "How strongly are equities associated with crude oil and currency movements?",
        "Estimated market relationships across 2,265 single-session daily returns (statistical estimation method: OLS regression)",
    )
    render_html(
        '<p style="margin:0 0 0.75rem 0;">'
        '<strong>Sensitivity (beta)</strong> estimates how much stock returns moved, on average, for a 1% move in crude oil or USD/INR on the same day. '
        '<strong>Explanatory share (R²)</strong> tells us what percentage of daily stock ups and downs the model explains—and '
        '<strong>statistical reliability checks (HC3 and HAC)</strong> adjust for volatile market periods.'
        '</p>'
    )

    left_col, right_col = st.columns([7, 5], gap="medium")
    with left_col:
        st.plotly_chart(make_coefficient_plot(reg_df), width="stretch", theme=None)

    with right_col:
        slopes = reg_df[reg_df["term"] != "intercept"].copy()
        concise = pd.DataFrame(
            {
                "Model": slopes["model_id"],
                "Market Driver": slopes["term"].str.replace("_log_return", "").str.upper(),
                "Sensitivity (Beta)": slopes["estimate"],
                "Explained (R²)": slopes["r_squared"] * 100.0,
                "Reliability (HAC p)": slopes["hac_nw5_p_value"],
            }
        )
        st.dataframe(
            concise.style.format({"Sensitivity (Beta)": "{:+.4f}", "Explained (R²)": "{:.2f}%", "Reliability (HAC p)": "{:.4f}"}),
            width="stretch",
            hide_index=True,
        )
        render_html(
            f"""
            <div class="quiet-info">
                {status_badge_html("CAUTION")}
                <div style="margin-top:0.45rem;">
                    <strong>Plain-English takeaway:</strong> Brent crude alone explains less than <strong>2%</strong> of daily Nifty variation (1.91% in M1), and Brent INR slopes fail conservative reliability checks (HAC p = 0.093–0.102). Adding USD/INR raises explained variation to <strong>11.49%</strong> (M5), with currency sensitivity (−1.0807) carrying the main observed risk association—still descriptive, not causal.
                </div>
            </div>
            """
        )

    _render_chart_explain(explain_coefficient_chart(reg_df))

    # Progressive disclosure: Four distinct, plain-English technical expanders
    with st.expander("1. Detailed model estimates (OLS regression table & confidence intervals)"):
        st.markdown(
            "Complete regression output across all six daily models (`M1`–`M6`). "
            "Bivariate models (`M1`–`M4`) test crude alone; multivariate models (`M5`–`M6`) measure Brent USD and USD/INR side by side."
        )
        full_tbl = reg_df[
            [
                "model_id",
                "specification",
                "term",
                "n_obs",
                "r_squared",
                "estimate",
                "ols_se",
                "hc3_se",
                "hc3_p_value",
                "hac_nw5_se",
                "hac_nw5_p_value",
                "hc3_ci_95_low",
                "hc3_ci_95_high",
            ]
        ]
        st.dataframe(
            full_tbl.style.format(
                {
                    "r_squared": "{:.4f}",
                    "estimate": "{:+.4f}",
                    "ols_se": "{:.4f}",
                    "hc3_se": "{:.4f}",
                    "hc3_p_value": "{:.4f}",
                    "hac_nw5_se": "{:.4f}",
                    "hac_nw5_p_value": "{:.4f}",
                    "hc3_ci_95_low": "{:+.4f}",
                    "hc3_ci_95_high": "{:+.4f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )

    with st.expander("2. How reliable are these estimates? (HC3 & HAC statistical reliability checks)"):
        st.markdown(
            "Because financial volatility clusters during crises, simple standard errors can appear overly confident. "
            "**HC3** adjusts for uneven volatility across time, while **HAC (Newey–West)** adjusts for short-run clustering across consecutive days. "
            "A **p-value** below `0.05` indicates statistical consistency; here, **USD/INR passes easily (`p < 0.0001`)** while **Brent INR does not (`p = 0.093–0.102`)**."
        )
        rel_tbl = reg_df[reg_df["term"] != "intercept"][
            ["model_id", "specification", "term", "estimate", "hc3_p_value", "hac_nw5_p_value", "hc3_ci_95_low", "hc3_ci_95_high"]
        ]
        st.dataframe(
            rel_tbl.style.format(
                {
                    "estimate": "{:+.4f}",
                    "hc3_p_value": "{:.4f}",
                    "hac_nw5_p_value": "{:.4f}",
                    "hc3_ci_95_low": "{:+.4f}",
                    "hc3_ci_95_high": "{:+.4f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )

    with st.expander("3. Does the model have statistical weaknesses? (Residual diagnostics)"):
        st.markdown(
            "Diagnostic checks test model leftovers (**residuals**): extreme market days cause non-normal fat tails (**Jarque–Bera**) "
            "and changing volatility over time (**Breusch–Pagan**). Those known market traits do not invalidate the slopes, "
            "but they explain why we report conservative HC3 and HAC intervals instead of relying on textbook OLS errors alone."
        )
        st.dataframe(
            diag_df[
                [
                    "model_id",
                    "residual_std",
                    "residual_skew",
                    "residual_excess_kurtosis",
                    "jarque_bera_p_value",
                    "durbin_watson_stat",
                    "ljung_box_q10_p_value",
                    "breusch_pagan_p_value",
                    "diagnostic_notes",
                ]
            ],
            width="stretch",
            hide_index=True,
        )

    with st.expander("4. How do relationships differ across market environments? (Market regime checks)"):
        st.markdown(
            "Compares correlations during rising vs falling oil trends, strengthening vs weakening rupee phases, and calm vs volatile markets. "
            "Because market moods cluster across overlapping 20-day windows, conservative **block-bootstrap p-values (`>= 0.0555`)** show that "
            "apparent differences between environments could partly reflect random clustering rather than permanent structural shifts."
        )
        reg_eq = st.radio(
            "Select Stock Benchmark for Regime Comparison",
            options=["nifty50_tri_log_return", "nifty500_tri_log_return"],
            format_func=lambda k: "Nifty 50 TRI" if "nifty50_" in k else "Nifty 500 TRI",
            horizontal=True,
            key="sens_reg_eq",
        )
        reg_view = regime_df[regime_df["equity_var"] == reg_eq][
            [
                "regime_dimension",
                "pair_name",
                "regime_a",
                "n_a",
                "r_a",
                "regime_b",
                "n_b",
                "r_b",
                "fisher_z_p_value",
                "block_boot_ci_95_low",
                "block_boot_ci_95_high",
                "block_boot_p_value",
            ]
        ]
        st.dataframe(
            reg_view.style.format(
                {
                    "r_a": "{:+.4f}",
                    "r_b": "{:+.4f}",
                    "fisher_z_p_value": "{:.4f}",
                    "block_boot_ci_95_low": "{:+.4f}",
                    "block_boot_ci_95_high": "{:+.4f}",
                    "block_boot_p_value": "{:.4f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )
