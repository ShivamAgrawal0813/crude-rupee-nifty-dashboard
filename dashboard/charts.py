"""Focused, restrained Plotly charts aligned with the obsidian design system."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from dashboard.calculations import RETURN_COLS, VAR_LABELS
from dashboard.design_system import COLORS

BASE_LAYOUT = dict(
    template="plotly_dark",
    font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", color=COLORS["text_primary"], size=12),
    paper_bgcolor=COLORS["surface"],
    plot_bgcolor=COLORS["surface"],
    margin=dict(l=52, r=24, t=40, b=44),
    hoverlabel=dict(bgcolor="#0B0E14", bordercolor=COLORS["accent"], font_color="#F3F5F8", font_size=12),
)

AXIS_STYLE = dict(
    tickfont=dict(color=COLORS["text_secondary"], size=11),
    title_font=dict(color=COLORS["text_primary"], size=12),
    gridcolor=COLORS["grid"],
    linecolor=COLORS["border"],
)


def make_focused_driver_heatmap(
    matrix: pd.DataFrame,
    n_obs: int,
    freq_label: str,
) -> go.Figure:
    """3 Drivers x 2 Equity Indices diverging heatmap for immediate comparison."""
    drivers = ["brent_usd_log_return", "brent_inr_log_return", "usdinr_log_return"]
    equities = ["nifty50_tri_log_return", "nifty500_tri_log_return"]
    x_labels = [VAR_LABELS[c] for c in equities]
    y_labels = [VAR_LABELS[c] for c in drivers]

    z_vals = matrix.loc[drivers, equities].to_numpy(dtype=float)
    colorscale = [
        [0.0, "#B84747"],
        [0.5, "#1E2532"],
        [1.0, "#176E65"],
    ]

    text_vals = [[f"{val:+.4f}" for val in row] for row in z_vals]
    hover_text = [
        [
            f"{y_labels[i]} → {x_labels[j]}<br>Pearson r: {z_vals[i, j]:+.4f}<br>n = {n_obs:,} ({freq_label} log returns)"
            for j in range(len(x_labels))
        ]
        for i in range(len(y_labels))
    ]

    fig = go.Figure(
        data=go.Heatmap(
            z=z_vals,
            x=x_labels,
            y=y_labels,
            zmin=-0.65,
            zmax=0.65,
            zmid=0.0,
            colorscale=colorscale,
            xgap=3,
            ygap=3,
            text=text_vals,
            texttemplate="%{text}",
            textfont=dict(size=14, color="#F3F5F8"),
            customdata=hover_text,
            hovertemplate="%{customdata}<extra></extra>",
            colorbar=dict(
                title=dict(text="r", font=dict(color=COLORS["text_secondary"], size=11)),
                tickfont=dict(color=COLORS["text_secondary"], size=10),
                tickvals=[-0.6, -0.3, 0.0, 0.3, 0.6],
                tickformat="+.1f",
                thickness=10,
            ),
        )
    )
    fig.update_layout(
        **{**BASE_LAYOUT, "margin": dict(l=92, r=24, t=24, b=36)},
        height=290,
        xaxis=dict(side="bottom", showgrid=False, tickfont=dict(color=COLORS["text_primary"], size=12)),
        yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(color=COLORS["text_primary"], size=12)),
    )
    return fig


def make_correlation_heatmap(
    matrix: pd.DataFrame,
    n_obs: int,
    freq_label: str,
) -> go.Figure:
    """Full 5x5 correlation matrix heatmap (used in progressive statistical details)."""
    labels = [VAR_LABELS[c] for c in RETURN_COLS]
    z_vals = matrix.loc[RETURN_COLS, RETURN_COLS].to_numpy(dtype=float)

    colorscale = [
        [0.0, "#B84747"],
        [0.5, "#1E2532"],
        [1.0, "#176E65"],
    ]

    text_vals = [[f"{val:+.3f}" for val in row] for row in z_vals]
    hover_text = [
        [
            f"{labels[i]} vs {labels[j]}<br>Pearson r: {z_vals[i, j]:+.4f}<br>n = {n_obs:,} ({freq_label} log returns)"
            for j in range(len(labels))
        ]
        for i in range(len(labels))
    ]

    fig = go.Figure(
        data=go.Heatmap(
            z=z_vals,
            x=labels,
            y=labels,
            zmin=-1.0,
            zmax=1.0,
            zmid=0.0,
            colorscale=colorscale,
            xgap=2,
            ygap=2,
            text=text_vals,
            texttemplate="%{text}",
            textfont=dict(size=12, color="#F3F5F8"),
            customdata=hover_text,
            hovertemplate="%{customdata}<extra></extra>",
            colorbar=dict(
                title=dict(text="r", font=dict(color=COLORS["text_secondary"], size=11)),
                tickfont=dict(color=COLORS["text_secondary"], size=10),
                tickvals=[-1.0, -0.5, 0.0, 0.5, 1.0],
                tickformat="+.1f",
                thickness=10,
            ),
        )
    )
    fig.update_layout(
        **{**BASE_LAYOUT, "margin": dict(l=92, r=24, t=24, b=40)},
        height=340,
        xaxis=dict(side="bottom", showgrid=False, tickfont=dict(color=COLORS["text_primary"], size=11)),
        yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(color=COLORS["text_primary"], size=11)),
    )
    return fig


def make_rolling_correlation_chart(
    rolling_df: pd.DataFrame,
    events_df: pd.DataFrame,
    equity_key: str,
    equity_label: str,
    show_events: bool = True,
    selected_driver: str = "all",
) -> go.Figure:
    """Plot discontinuous 60-session rolling correlations across exact NSE session windows."""
    fig = go.Figure()

    specs = [
        ("usdinr", f"roll60_usdinr_vs_{equity_key}", f"USD/INR vs {equity_label}", COLORS["negative"], 2.2, "solid"),
        ("brent_usd", f"roll60_brent_usd_vs_{equity_key}", f"Brent USD vs {equity_label}", COLORS["accent"], 2.0, "solid"),
        ("brent_inr", f"roll60_brent_inr_vs_{equity_key}", f"Brent INR vs {equity_label}", COLORS["blue_series"], 1.7, "dot"),
    ]

    for key, col, name, color, width, dash in specs:
        if selected_driver != "all" and key != selected_driver:
            continue
        y_vals = rolling_df[col].to_numpy(dtype=float)
        fig.add_trace(
            go.Scatter(
                x=rolling_df["date"],
                y=y_vals,
                name=name,
                mode="lines+markers",
                connectgaps=False,
                line=dict(color=color, width=width, dash=dash),
                marker=dict(size=3.5, color=color),
                customdata=np.column_stack(
                    [
                        rolling_df["win60_start_date"].dt.strftime("%Y-%m-%d").fillna("N/A"),
                        rolling_df["nse_session_index"],
                    ]
                ),
                hovertemplate=(
                    "<b>%{fullData.name}</b><br>"
                    "End: %{x|%Y-%m-%d} (NSE #%{customdata[1]})<br>"
                    "Start: %{customdata[0]} (60 sessions)<br>"
                    "r = %{y:+.4f}<extra></extra>"
                ),
            )
        )

    fig.add_hline(y=0.0, line_width=1.1, line_dash="dash", line_color="#6E7B8F")

    if show_events and not events_df.empty and not rolling_df.empty:
        dmin = rolling_df["date"].min()
        dmax = rolling_df["date"].max()
        vis_events = events_df[(events_df["event_date"] >= dmin) & (events_df["event_date"] <= dmax)].copy()
        if not vis_events.empty:
            fig.add_trace(
                go.Scatter(
                    x=vis_events["event_date"],
                    y=[0.74] * len(vis_events),
                    mode="markers",
                    name="Verified Events",
                    marker=dict(symbol="diamond", size=7, color=COLORS["warning"], line=dict(width=1, color="#0F131A")),
                    customdata=np.column_stack([vis_events["event_title"], vis_events["event_category"]]),
                    hovertemplate="<b>%{customdata[0]}</b><br>Event Date: %{x|%Y-%m-%d}<br>%{customdata[1]}<extra></extra>",
                )
            )

    fig.update_layout(
        **BASE_LAYOUT,
        height=380,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0, font=dict(size=11, color=COLORS["text_primary"])),
        xaxis=dict(**AXIS_STYLE, title="NSE Trading Date (60-Session Rolling End)", showline=True),
        yaxis=dict(**AXIS_STYLE, title="Pearson r (60 Sessions)", range=[-0.85, 0.85], zeroline=False, tickformat="+.2f"),
    )
    return fig


def make_lead_lag_chart(
    ll_df: pd.DataFrame,
    series_label: str,
    equity_label: str,
) -> go.Figure:
    """Plot cross-correlations Corr(r_X,t, r_Equity,t+k) across NSE session lags k=-20..+20."""
    fig = go.Figure()

    colors = [
        COLORS["warning"] if k == 0 else (COLORS["accent"] if k > 0 else COLORS["blue_series"])
        for k in ll_df["lag_k"]
    ]

    fig.add_trace(
        go.Bar(
            x=ll_df["lag_k"],
            y=ll_df["pearson_r"],
            marker_color=colors,
            name=f"{series_label} vs {equity_label}",
            customdata=np.column_stack([ll_df["n_pairs"], ll_df["lag_direction"]]),
            hovertemplate=(
                "<b>Lag k = %{x:+d} NSE sessions</b><br>"
                "r = %{y:+.4f} (n = %{customdata[0]:,})<br>"
                "%{customdata[1]}<extra></extra>"
            ),
        )
    )

    fig.add_vline(x=0, line_width=1.2, line_dash="dash", line_color=COLORS["warning"])
    fig.add_hline(y=0.0, line_width=1.0, line_color="#6E7B8F")

    row0 = ll_df[ll_df["lag_k"] == 0]
    if not row0.empty and pd.notna(row0["pearson_r"].iloc[0]):
        r0 = float(row0["pearson_r"].iloc[0])
        fig.add_annotation(
            x=0,
            y=r0,
            text=f"k=0 ({r0:+.4f})",
            showarrow=True,
            arrowhead=2,
            arrowcolor=COLORS["warning"],
            ax=30,
            ay=-24 if r0 >= 0 else 24,
            font=dict(size=11, color=COLORS["text_primary"]),
            bgcolor=COLORS["bg"],
            bordercolor=COLORS["warning"],
            borderwidth=1,
        )

    y_abs_max = max(0.36, float(ll_df["pearson_r"].abs().max()) * 1.25)
    fig.update_layout(
        **BASE_LAYOUT,
        height=325,
        xaxis=dict(**AXIS_STYLE, title="Session Offset k (k < 0: Equity precedes · k = 0 · k > 0: X leads Equity)", dtick=5),
        yaxis=dict(**AXIS_STYLE, title="Pearson r", range=[-y_abs_max, y_abs_max], tickformat="+.2f"),
        showlegend=False,
    )
    return fig


def make_index_comparison_chart(
    comp_df: pd.DataFrame,
    freq_label: str,
) -> go.Figure:
    """Compare Nifty 50 TRI vs Nifty 500 TRI correlations for the active frequency."""
    sub = comp_df[comp_df["Frequency"] == freq_label].copy()
    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            name="Nifty 50 TRI",
            x=sub["Explanatory Series"],
            y=sub["Nifty 50 TRI (r)"],
            marker_color=COLORS["accent"],
            text=[f"{v:+.4f}" for v in sub["Nifty 50 TRI (r)"]],
            textposition="outside",
            textfont=dict(color=COLORS["text_primary"], size=11),
            hovertemplate="<b>Nifty 50 TRI vs %{x}</b><br>r = %{y:+.4f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Nifty 500 TRI",
            x=sub["Explanatory Series"],
            y=sub["Nifty 500 TRI (r)"],
            marker_color=COLORS["blue_series"],
            text=[f"{v:+.4f}" for v in sub["Nifty 500 TRI (r)"]],
            textposition="outside",
            textfont=dict(color=COLORS["text_primary"], size=11),
            hovertemplate="<b>Nifty 500 TRI vs %{x}</b><br>r = %{y:+.4f}<extra></extra>",
        )
    )

    fig.add_hline(y=0.0, line_width=1.0, line_color="#6E7B8F")
    y_max = max(0.62, float(max(sub["Nifty 50 TRI (r)"].abs().max(), sub["Nifty 500 TRI (r)"].abs().max())) * 1.28)

    fig.update_layout(
        **BASE_LAYOUT,
        height=330,
        barmode="group",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0, font=dict(color=COLORS["text_primary"])),
        xaxis=dict(title=f"Driver ({freq_label})", showgrid=False, tickfont=dict(color=COLORS["text_primary"]), title_font=dict(color=COLORS["text_primary"])),
        yaxis=dict(**AXIS_STYLE, title="Pearson r", range=[-y_max, y_max], tickformat="+.2f"),
    )
    return fig


def make_coefficient_plot(reg_df: pd.DataFrame) -> go.Figure:
    """Dot-and-whisker OLS coefficient plot (M1-M6) with 95% HC3 robust CIs."""
    slopes = reg_df[reg_df["term"] != "intercept"].copy()
    slopes["driver_lbl"] = slopes["term"].map(VAR_LABELS)
    slopes["eq_lbl"] = slopes["dependent_var"].map({"nifty50_tri_log_return": "Nifty 50", "nifty500_tri_log_return": "Nifty 500"})
    slopes["row_lbl"] = slopes["model_id"] + " · " + slopes["eq_lbl"] + " ~ " + slopes["driver_lbl"]
    slopes = slopes.iloc[::-1].reset_index(drop=True)

    colors = [COLORS["negative"] if val < 0 else COLORS["positive"] for val in slopes["estimate"]]
    err_plus = slopes["hc3_ci_95_high"] - slopes["estimate"]
    err_minus = slopes["estimate"] - slopes["hc3_ci_95_low"]

    fig = go.Figure(
        go.Scatter(
            x=slopes["estimate"],
            y=slopes["row_lbl"],
            mode="markers+text",
            text=[f"  {b:+.4f} (R² {r2:.3f})" for b, r2 in zip(slopes["estimate"], slopes["r_squared"])],
            textposition="middle right",
            textfont=dict(color=COLORS["text_secondary"], size=11),
            marker=dict(size=9, color=colors),
            error_x=dict(type="data", symmetric=False, array=err_plus, arrayminus=err_minus, color=COLORS["text_muted"], thickness=1.5, width=4),
            customdata=np.column_stack(
                [slopes["r_squared"], slopes["hc3_p_value"], slopes["hac_nw5_p_value"], slopes["n_obs"]]
            ),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Beta: %{x:+.4f}<br>"
                "R² = %{customdata[0]:.4f} | n = %{customdata[3]:,}<br>"
                "HC3 p = %{customdata[1]:.4f} | HAC p = %{customdata[2]:.4f}<extra></extra>"
            ),
        )
    )
    fig.add_vline(x=0.0, line_width=1.1, line_dash="dash", line_color="#6E7B8F")
    x_min = float(slopes["hc3_ci_95_low"].min()) - 0.12
    x_max = max(0.32, float(slopes["hc3_ci_95_high"].max()) + 0.25)

    fig.update_layout(
        **{**BASE_LAYOUT, "margin": dict(l=235, r=24, t=24, b=42)},
        height=345,
        xaxis=dict(**AXIS_STYLE, title="Estimated Daily Return Beta (± 95% HC3 Confidence Interval)", range=[x_min, x_max], tickformat="+.2f"),
        yaxis=dict(showgrid=False, tickfont=dict(color=COLORS["text_primary"], size=11)),
        showlegend=False,
    )
    return fig


def make_scenario_bar_chart(scenario: dict[str, object]) -> go.Figure:
    """Visualize component contributions of an illustrative crude & FX stress scenario."""
    labels = ["Crude contribution", "Currency contribution", "Combined model estimate"]
    vals = [scenario["oil_component_pct"], scenario["fx_component_pct"], scenario["total_equity_pct"]]
    colors = [
        COLORS["positive"] if v >= 0 else COLORS["negative"]
        for v in vals
    ]

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=vals,
            marker_color=colors,
            text=[f"{v:+.2f}%" for v in vals],
            textposition="outside",
            textfont=dict(color=COLORS["text_primary"], size=12),
            hovertemplate="<b>%{x}</b><br>Illustrative return: %{y:+.2f}%<extra></extra>",
        )
    )
    fig.add_hline(y=0.0, line_width=1.0, line_color="#6E7B8F")
    y_abs = max(4.0, max(abs(v) for v in vals) * 1.35)

    fig.update_layout(
        **{**BASE_LAYOUT, "margin": dict(l=52, r=20, t=26, b=36)},
        height=300,
        xaxis=dict(showgrid=False, tickfont=dict(color=COLORS["text_primary"], size=11)),
        yaxis=dict(**AXIS_STYLE, title="Illustrative Equity Move (%)", range=[-y_abs, y_abs], ticksuffix="%"),
        showlegend=False,
    )
    return fig
