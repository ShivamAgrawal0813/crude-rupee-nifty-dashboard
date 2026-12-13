"""Validated metric, correlation, rolling, lead-lag, and index-comparison helpers."""

from __future__ import annotations

import math
import numpy as np
import pandas as pd

RETURN_COLS = [
    "brent_usd_log_return",
    "usdinr_log_return",
    "brent_inr_log_return",
    "nifty50_tri_log_return",
    "nifty500_tri_log_return",
]

VAR_LABELS = {
    "brent_usd_log_return": "Brent USD",
    "usdinr_log_return": "USD/INR",
    "brent_inr_log_return": "Brent INR",
    "nifty50_tri_log_return": "Nifty 50 TRI",
    "nifty500_tri_log_return": "Nifty 500 TRI",
}

FREQ_META = {
    "daily": {"label": "Daily (1-Session)", "plain_label": "daily trading sessions", "key": "daily_returns", "corr_key": "corr_daily"},
    "weekly": {"label": "Weekly (W-FRI)", "plain_label": "weekly closes", "key": "weekly_returns", "corr_key": "corr_weekly"},
    "monthly": {"label": "Monthly (M)", "plain_label": "monthly closes", "key": "monthly_returns", "corr_key": "corr_monthly"},
    "annual": {"label": "Annual (Y-MAR)", "plain_label": "April–March financial years", "key": "annual_returns", "corr_key": "corr_annual"},
}


def compute_latest_and_ytd_metrics(compiled_df: pd.DataFrame) -> dict[str, object]:
    """Compute latest matched snapshot (30 Mar 2026) and 2026 YTD percentage changes."""
    ordered = compiled_df.sort_values("date").reset_index(drop=True)
    latest = ordered.iloc[-1]
    y2026 = ordered[ordered["date"].dt.year == 2026]
    start_2026 = y2026.iloc[0] if not y2026.empty else None

    specs = [
        ("brent_usd", "Brent Crude (USD)", "USD / barrel", "{:,.2f}"),
        ("usdinr", "USD / INR Rate", "INR per 1 USD", "{:,.4f}"),
        ("brent_inr", "Brent Crude (INR Proxy)", "INR / barrel", "{:,.2f}"),
        ("nifty50_tri", "Nifty 50 TRI", "Index points (TRI)", "{:,.2f}"),
        ("nifty500_tri", "Nifty 500 TRI", "Index points (TRI)", "{:,.2f}"),
    ]

    cards = []
    for col, title, unit, fmt in specs:
        val = float(latest[col]) if pd.notna(latest[col]) else None
        ytd_pct = None
        if val is not None and start_2026 is not None and pd.notna(start_2026[col]) and float(start_2026[col]) > 0:
            ytd_pct = (val / float(start_2026[col]) - 1.0) * 100.0
        cards.append(
            {
                "col": col,
                "title": title,
                "unit": unit,
                "value": val,
                "formatted_value": fmt.format(val) if val is not None else "Unavailable",
                "ytd_pct": ytd_pct,
            }
        )

    return {
        "latest_date": latest["date"].strftime("%d %B %Y"),
        "latest_date_iso": latest["date"].strftime("%Y-%m-%d"),
        "ytd_start_date": start_2026["date"].strftime("%d %b %Y") if start_2026 is not None else "Unavailable",
        "ytd_end_date": latest["date"].strftime("%d %b %Y"),
        "cards": cards,
    }


def _is_full_study_window(compiled_df: pd.DataFrame, start_date: pd.Timestamp, end_date: pd.Timestamp) -> bool:
    return (
        start_date <= compiled_df["date"].min()
        and end_date >= compiled_df["date"].max()
    )


def get_correlation_matrix_and_meta(
    data: dict[str, pd.DataFrame],
    freq: str,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
) -> dict[str, object]:
    """Return validated CSV correlation matrix for full sample or exact filtered recomputation."""
    meta = FREQ_META[freq]
    ret_df = data[meta["key"]]
    is_full = _is_full_study_window(data["compiled"], start_date, end_date)

    if is_full:
        matrix = data[meta["corr_key"]].copy()
        matrix = matrix.loc[RETURN_COLS, RETURN_COLS]
        n_obs = len(ret_df)
        d_min = ret_df["date"].min().strftime("%Y-%m-%d")
        d_max = ret_df["date"].max().strftime("%Y-%m-%d")
        return {
            "matrix": matrix,
            "n_obs": n_obs,
            "date_min": d_min,
            "date_max": d_max,
            "is_filtered": False,
            "available": n_obs >= 4,
            "low_sample": freq == "annual" or n_obs < 30,
        }

    sub = ret_df[(ret_df["date"] >= start_date) & (ret_df["date"] <= end_date)].copy()
    n_obs = len(sub)
    if n_obs < 4:
        return {
            "matrix": None,
            "n_obs": n_obs,
            "date_min": start_date.strftime("%Y-%m-%d"),
            "date_max": end_date.strftime("%Y-%m-%d"),
            "is_filtered": True,
            "available": False,
            "low_sample": True,
        }

    matrix = sub[RETURN_COLS].corr(method="pearson").round(6)
    return {
        "matrix": matrix,
        "n_obs": n_obs,
        "date_min": sub["date"].min().strftime("%Y-%m-%d"),
        "date_max": sub["date"].max().strftime("%Y-%m-%d"),
        "is_filtered": True,
        "available": True,
        "low_sample": freq == "annual" or n_obs < 30,
    }


def get_rolling_window_slice(
    rolling_df: pd.DataFrame,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
) -> dict[str, object]:
    """Slice pre-computed session-continuous rolling dataframe cleanly without interpolating gaps."""
    sub = rolling_df[(rolling_df["date"] >= start_date) & (rolling_df["date"] <= end_date)].copy()
    valid_60 = sub[sub["win60_is_valid"].fillna(False)]
    valid_180 = sub[sub["win180_is_valid"].fillna(False)]

    # Identify unbroken clusters inside the slice
    clusters = []
    if not valid_60.empty:
        idxs = valid_60["nse_session_index"].to_numpy()
        dates = valid_60["date"].to_numpy()
        breaks = np.where(np.diff(idxs) != 1)[0]
        starts = np.r_[0, breaks + 1]
        ends = np.r_[breaks, len(idxs) - 1]
        for s_i, e_i in zip(starts, ends):
            clusters.append(
                {
                    "start": pd.Timestamp(dates[s_i]).strftime("%Y-%m-%d"),
                    "end": pd.Timestamp(dates[e_i]).strftime("%Y-%m-%d"),
                    "count": int(e_i - s_i + 1),
                }
            )

    return {
        "df": sub,
        "valid_60_count": int(len(valid_60)),
        "valid_180_count": int(len(valid_180)),
        "clusters": clusters,
    }


def get_lead_lag_data(
    data: dict[str, pd.DataFrame],
    pair_name: str,
    explanatory_col: str,
    equity_col: str,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
) -> dict[str, object]:
    """Return validated CSV lead-lag rows on full window or exact NSE-session lag recomputation."""
    is_full = _is_full_study_window(data["compiled"], start_date, end_date)
    if is_full:
        df = data["lead_lag"][data["lead_lag"]["pair_name"] == pair_name].sort_values("lag_k").copy()
        return {"df": df, "is_filtered": False, "available": True}

    daily_sub = data["daily_returns"][
        (data["daily_returns"]["date"] >= start_date) & (data["daily_returns"]["date"] <= end_date)
    ]
    cal_sub = data["nse_calendar"][
        (data["nse_calendar"]["date"] >= start_date) & (data["nse_calendar"]["date"] <= end_date)
    ].sort_values("nse_session_index")

    if len(daily_sub) < 25 or cal_sub.empty:
        return {"df": pd.DataFrame(), "is_filtered": True, "available": False}

    # Reindex strictly onto contiguous NSE session range inside filtered slice
    full_idx = pd.RangeIndex(
        int(cal_sub["nse_session_index"].min()),
        int(cal_sub["nse_session_index"].max()) + 1,
    )
    grid = (
        daily_sub.set_index("nse_session_index")[[explanatory_col, equity_col]]
        .reindex(full_idx)
    )

    rows = []
    for k in range(-20, 21):
        aligned = pd.DataFrame(
            {"x": grid[explanatory_col], "y": grid[equity_col].shift(-k)}
        ).dropna()
        n_pairs = int(len(aligned))
        r_val = float(aligned["x"].corr(aligned["y"])) if n_pairs >= 10 else float("nan")
        direction = (
            "explanatory_leads_equity"
            if k > 0
            else ("equity_precedes_explanatory" if k < 0 else "contemporaneous")
        )
        rows.append(
            {
                "pair_name": pair_name,
                "lag_k": k,
                "lag_direction": direction,
                "n_pairs": n_pairs,
                "pearson_r": round(r_val, 6) if np.isfinite(r_val) else np.nan,
                "abs_pearson_r": round(abs(r_val), 6) if np.isfinite(r_val) else np.nan,
            }
        )

    out = pd.DataFrame(rows)
    valid_prim = out[(out["lag_k"] >= 0) & out["abs_pearson_r"].notna()]
    out["is_max_abs_primary_0_to_20"] = False
    if not valid_prim.empty:
        out.loc[int(valid_prim["abs_pearson_r"].idxmax()), "is_max_abs_primary_0_to_20"] = True
    return {"df": out, "is_filtered": True, "available": not valid_prim.empty}


def build_index_comparison_table(
    data: dict[str, pd.DataFrame],
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Build Nifty 50 TRI vs Nifty 500 TRI correlation comparison table across Daily/Weekly/Monthly."""
    rows = []
    inter_index_corr = {}
    for freq in ["daily", "weekly", "monthly", "annual"]:
        res = get_correlation_matrix_and_meta(data, freq, start_date, end_date)
        label = FREQ_META[freq]["label"]
        if not res["available"]:
            inter_index_corr[freq] = np.nan
            continue
        mat = res["matrix"]
        inter_index_corr[freq] = float(mat.loc["nifty50_tri_log_return", "nifty500_tri_log_return"])
        for x_col, x_label in [
            ("brent_usd_log_return", "Brent USD"),
            ("brent_inr_log_return", "Brent INR"),
            ("usdinr_log_return", "USD/INR"),
        ]:
            r_n50 = float(mat.loc[x_col, "nifty50_tri_log_return"])
            r_n500 = float(mat.loc[x_col, "nifty500_tri_log_return"])
            rows.append(
                {
                    "Frequency": label,
                    "Sample (n)": int(res["n_obs"]),
                    "Explanatory Series": x_label,
                    "Nifty 50 TRI (r)": r_n50,
                    "Nifty 500 TRI (r)": r_n500,
                    "Diff (N50 - N500)": round(r_n50 - r_n500, 4),
                    "Low Sample Caution": "Yes (n=9)" if freq == "annual" else ("Yes (<30)" if res["low_sample"] else "No"),
                }
            )
    return pd.DataFrame(rows), inter_index_corr


def get_executive_kpis(data: dict[str, pd.DataFrame]) -> list[dict[str, str]]:
    """Source the four Overview executive KPI metrics dynamically from validated matrices."""
    d_mat = data["corr_daily"]
    m_mat = data["corr_monthly"]

    r_fx_n50 = float(d_mat.loc["usdinr_log_return", "nifty50_tri_log_return"])
    r_usd_n50 = float(d_mat.loc["brent_usd_log_return", "nifty50_tri_log_return"])
    r_inr_n50 = float(d_mat.loc["brent_inr_log_return", "nifty50_tri_log_return"])
    r_n50_n500 = float(m_mat.loc["nifty50_tri_log_return", "nifty500_tri_log_return"])

    return [
        {
            "label": "USD/INR → NIFTY 50",
            "value": f"{r_fx_n50:+.4f}",
            "period": f"Negative daily relationship (Daily return correlation, n = {len(data['daily_returns']):,})",
            "interpretation": "When the rupee weakened (USD/INR rose), Indian stocks tended to fall on the same trading day.",
            "why": "Currency moves carry the clearest daily risk signal among the variables studied.",
            "badge": "HIGH RELEVANCE",
            "tone": "negative" if r_fx_n50 < 0 else "positive",
        },
        {
            "label": "BRENT USD → NIFTY 50",
            "value": f"{r_usd_n50:+.4f}",
            "period": f"Weak positive daily relationship (Daily return correlation, n = {len(data['daily_returns']):,})",
            "interpretation": "On a typical day, Brent crude oil and Nifty 50 drifted slightly in the same direction rather than strongly opposing each other.",
            "why": "Full-sample averages hide sharp supply shocks, making crude unreliable as a single static signal.",
            "badge": "CONTEXT",
            "tone": "positive" if r_usd_n50 >= 0 else "negative",
        },
        {
            "label": "BRENT INR → NIFTY 50",
            "value": f"{r_inr_n50:+.4f}",
            "period": f"Weak positive daily relationship (Daily return correlation, n = {len(data['daily_returns']):,})",
            "interpretation": "Measuring oil in rupees blends oil moves and exchange-rate moves, softening the linear equity relationship.",
            "why": "Track crude USD and USD/INR separately rather than relying on Brent in INR as a single gauge.",
            "badge": "CONTEXT",
            "tone": "accent",
        },
        {
            "label": "NIFTY 50 ↔ NIFTY 500",
            "value": f"{r_n50_n500:+.4f}",
            "period": f"Very strong alignment (Monthly return correlation, n = {len(data['monthly_returns']):,})",
            "interpretation": "Large-cap stocks (Nifty 50) and the broader market (Nifty 500) moved almost identically month to month.",
            "why": "Shifting between Nifty 50 and Nifty 500 does not avoid oil or currency sensitivity.",
            "badge": "HIGH ALIGNMENT",
            "tone": "positive",
        },
    ]


def build_market_snapshot_table(compiled_df: pd.DataFrame, spark_len: int = 90) -> tuple[pd.DataFrame, dict[str, str]]:
    """Build institutional Market Snapshot table with 90-session sparklines from compiled prices."""
    ordered = compiled_df.sort_values("date").reset_index(drop=True)
    latest = ordered.iloc[-1]
    y2026 = ordered[ordered["date"].dt.year == 2026]
    start_2026 = y2026.iloc[0] if not y2026.empty else None
    tail_df = ordered.tail(spark_len)

    specs = [
        ("brent_usd", "Brent Crude USD", "USD/bbl", "{:,.2f}", "Weak average equity link; sensitive to sharp supply shocks"),
        ("usdinr", "USD / INR", "INR per USD", "{:,.4f}", "Strongest same-day negative association with equity returns"),
        ("brent_inr", "Brent INR Proxy", "INR/bbl", "{:,.2f}", "Estimated rupee cost of crude (Brent USD × USD/INR)"),
        ("nifty50_tri", "Nifty 50 TRI", "Index pts", "{:,.2f}", "Large-cap benchmark including dividends reinvested"),
        ("nifty500_tri", "Nifty 500 TRI", "Index pts", "{:,.2f}", "Broad-market benchmark (r = +0.9817 monthly vs Nifty 50)"),
    ]

    rows = []
    for col, name, unit, fmt, relevance in specs:
        cur_val = float(latest[col])
        ytd_pct = (cur_val / float(start_2026[col]) - 1.0) * 100.0 if start_2026 is not None else float("nan")
        direction = "↑ Up YTD" if ytd_pct >= 0 else "↓ Down YTD"
        rows.append(
            {
                "Instrument": f"{name} ({unit})",
                "Current": fmt.format(cur_val),
                "YTD (%)": round(ytd_pct, 2),
                "Direction": direction,
                "90-Session Trend": [round(float(v), 4) for v in tail_df[col].tolist()],
                "Why it matters": relevance,
            }
        )

    meta = {
        "latest_date": latest["date"].strftime("%d %b %Y"),
        "ytd_start": start_2026["date"].strftime("%d %b %Y") if start_2026 is not None else "N/A",
    }
    return pd.DataFrame(rows), meta


def build_committee_insights(data: dict[str, pd.DataFrame]) -> list[dict[str, str]]:
    """Build five structured plain-English Investment Committee insights sourced from validated CSVs."""
    d_mat = data["corr_daily"]
    m_mat = data["corr_monthly"]
    rc = data["rolling"]
    ll_pos = data["lead_lag"][data["lead_lag"]["lag_k"].between(1, 20)]
    reg = data["regression_results"]

    r_fx_d = float(d_mat.loc["usdinr_log_return", "nifty50_tri_log_return"])
    r_fx_m = float(m_mat.loc["usdinr_log_return", "nifty50_tri_log_return"])
    r_usd_d = float(d_mat.loc["brent_usd_log_return", "nifty50_tri_log_return"])
    r_inr_d = float(d_mat.loc["brent_inr_log_return", "nifty50_tri_log_return"])
    r_n50_n500_m = float(m_mat.loc["nifty50_tri_log_return", "nifty500_tri_log_return"])

    valid60 = rc[rc["win60_is_valid"].fillna(False)]
    fx_roll_min = float(valid60["roll60_usdinr_vs_nifty50"].min())
    fx_roll_max = float(valid60["roll60_usdinr_vs_nifty50"].max())
    usd_roll_min = float(valid60["roll60_brent_usd_vs_nifty50"].min())
    usd_roll_max = float(valid60["roll60_brent_usd_vs_nifty50"].max())
    max_lag_r = float(ll_pos["abs_pearson_r"].max())

    m1_row = reg[(reg["model_id"] == "M1") & (reg["term"] == "brent_usd_log_return")].iloc[0]
    m2_row = reg[(reg["model_id"] == "M2") & (reg["term"] == "brent_inr_log_return")].iloc[0]
    m5_fx = reg[(reg["model_id"] == "M5") & (reg["term"] == "usdinr_log_return")].iloc[0]

    return [
        {
            "num": "01",
            "title": "Rupee weakness tracks equity declines more closely than crude oil does",
            "badge": "HIGH RELEVANCE",
            "stat": f"r = {r_fx_d:+.4f} daily | {r_fx_m:+.4f} monthly",
            "evidence": (
                f"USD/INR stayed negative across all {len(valid60)} valid 60-session rolling windows "
                f"({fx_roll_min:+.4f} to {fx_roll_max:+.4f}), with an estimated daily sensitivity (beta) of "
                f"{float(m5_fx['estimate']):+.4f} (statistical reliability check HAC p < 1e-6)."
            ),
            "implication": "Treat sudden rupee depreciation as a primary same-day risk indicator alongside equity exposure.",
        },
        {
            "num": "02",
            "title": "Crude oil's link to Indian stocks shifts direction over time",
            "badge": "CAUTION",
            "stat": f"{usd_roll_min:+.4f} to {usd_roll_max:+.4f} across 60-session windows",
            "evidence": (
                f"The full-sample daily correlation for Brent USD is weak ({r_usd_d:+.4f}) and changes sign across market shocks; "
                "zero continuous 180-session windows exist because US and Indian holiday calendars interrupt streaks (100-session max)."
            ),
            "implication": "Do not assume one permanent crude-equity correlation; evaluate oil shocks by what caused them.",
        },
        {
            "num": "03",
            "title": "Converting Brent oil into rupees weakens the apparent link",
            "badge": "MEDIUM RELEVANCE",
            "stat": f"r = {r_inr_d:+.4f} Brent INR vs {r_usd_d:+.4f} Brent USD",
            "evidence": (
                f"Brent INR's estimated daily sensitivity ({float(m2_row['estimate']):+.4f}, HAC p = {float(m2_row['hac_nw5_p_value']):.3f}) "
                f"is weaker and less reliable than Brent USD ({float(m1_row['estimate']):+.4f}, HAC p = {float(m1_row['hac_nw5_p_value']):.3f})."
            ),
            "implication": "Monitor global Brent USD and USD/INR separately instead of substituting Brent in INR.",
        },
        {
            "num": "04",
            "title": "Past daily oil or rupee moves do not reliably signal future stock returns",
            "badge": "CAUTION",
            "stat": f"Max lagged |r| = {max_lag_r:.4f} across lags 1–20",
            "evidence": (
                f"Same-day movement (lag k = 0) is strongest for every pair; a crude-only statistical model explains "
                f"only {float(m1_row['r_squared'])*100:.2f}% (explanatory share R²) of daily Nifty 50 movement."
            ),
            "implication": "Avoid short-term equity timing rules based on yesterday's crude oil or exchange-rate move.",
        },
        {
            "num": "05",
            "title": "Nifty 50 and Nifty 500 respond almost identically to crude and currency shifts",
            "badge": "HIGH ALIGNMENT",
            "stat": f"r = {r_n50_n500_m:+.4f} monthly alignment",
            "evidence": "Large-cap Nifty 50 TRI and broad-market Nifty 500 TRI co-move at r >= 0.976 across all frequencies with matching sensitivities.",
            "implication": "Switching between Nifty 50 and Nifty 500 does not meaningfully change crude oil or FX risk.",
        },
    ]


def calculate_scenario_sensitivity(
    reg_df: pd.DataFrame,
    oil_pct: float,
    fx_pct: float,
    equity_key: str,
    model_mode: str = "multivariate",
) -> dict[str, object]:
    """Compute strictly model-backed illustrative equity sensitivity under oil and FX shocks."""
    r_oil = math.log(1.0 + oil_pct / 100.0)
    r_fx = math.log(1.0 + fx_pct / 100.0)

    if model_mode == "multivariate":
        mid = "M5" if equity_key == "nifty50" else "M6"
        sub = reg_df[reg_df["model_id"] == mid].set_index("term")
        row_oil = sub.loc["brent_usd_log_return"]
        row_fx = sub.loc["usdinr_log_return"]
        b_oil = float(row_oil["estimate"])
        b_fx = float(row_fx["estimate"])

        oil_log_comp = b_oil * r_oil
        fx_log_comp = b_fx * r_fx
        total_log = oil_log_comp + fx_log_comp

        # Exact marginal HC3 parameter intervals (no invented cross-covariance)
        oil_ci_lo = float(row_oil["hc3_ci_95_low"]) * r_oil
        oil_ci_hi = float(row_oil["hc3_ci_95_high"]) * r_oil
        fx_ci_lo = float(row_fx["hc3_ci_95_low"]) * r_fx
        fx_ci_hi = float(row_fx["hc3_ci_95_high"]) * r_fx
        r2 = float(row_oil["r_squared"])
        spec = str(row_oil["specification"])
        n_obs = int(row_oil["n_obs"])
        fx_supported = True
    else:
        mid = "M1" if equity_key == "nifty50" else "M3"
        sub = reg_df[reg_df["model_id"] == mid].set_index("term")
        row_oil = sub.loc["brent_usd_log_return"]
        b_oil = float(row_oil["estimate"])
        b_fx = 0.0
        oil_log_comp = b_oil * r_oil
        fx_log_comp = 0.0
        total_log = oil_log_comp
        oil_ci_lo = float(row_oil["hc3_ci_95_low"]) * r_oil
        oil_ci_hi = float(row_oil["hc3_ci_95_high"]) * r_oil
        fx_ci_lo, fx_ci_hi = 0.0, 0.0
        r2 = float(row_oil["r_squared"])
        spec = str(row_oil["specification"])
        n_obs = int(row_oil["n_obs"])
        fx_supported = False

    def _to_pct(log_v: float) -> float:
        return (math.exp(log_v) - 1.0) * 100.0

    return {
        "model_id": mid,
        "specification": spec,
        "n_obs": n_obs,
        "r_squared": r2,
        "fx_supported": fx_supported,
        "oil_pct_input": oil_pct,
        "fx_pct_input": fx_pct,
        "oil_log_input": r_oil,
        "fx_log_input": r_fx,
        "beta_oil": b_oil,
        "beta_fx": b_fx,
        "oil_component_pct": _to_pct(oil_log_comp),
        "fx_component_pct": _to_pct(fx_log_comp),
        "total_equity_pct": _to_pct(total_log),
        "oil_ci_pct": (min(_to_pct(oil_ci_lo), _to_pct(oil_ci_hi)), max(_to_pct(oil_ci_lo), _to_pct(oil_ci_hi))),
        "fx_ci_pct": (min(_to_pct(fx_ci_lo), _to_pct(fx_ci_hi)), max(_to_pct(fx_ci_lo), _to_pct(fx_ci_hi))),
    }


def explain_correlation_chart(
    matrix: pd.DataFrame,
    n_obs: int,
    date_min: str,
    date_max: str,
    freq: str,
    is_filtered: bool,
) -> dict[str, str]:
    """Generate dynamic plain-English What/Result/Why captions for the active correlation view."""
    plain_freq = FREQ_META[freq]["plain_label"]
    r_fx_50 = float(matrix.loc["usdinr_log_return", "nifty50_tri_log_return"])
    r_usd_50 = float(matrix.loc["brent_usd_log_return", "nifty50_tri_log_return"])
    r_inr_50 = float(matrix.loc["brent_inr_log_return", "nifty50_tri_log_return"])
    r_fx_500 = float(matrix.loc["usdinr_log_return", "nifty500_tri_log_return"])
    r_usd_500 = float(matrix.loc["brent_usd_log_return", "nifty500_tri_log_return"])

    strongest_driver = max(
        [("USD/INR", r_fx_50), ("Brent USD", r_usd_50), ("Brent INR", r_inr_50)],
        key=lambda item: abs(item[1]),
    )
    sample_note = f"{date_min} to {date_max}, {n_obs:,} observations"
    caution = (
        " Only 9 financial-year closes exist here, so annual figures are illustrative context rather than strong proof."
        if freq == "annual"
        else (" Fewer than 30 observations fall inside this filtered window, so treat short-window patterns cautiously." if n_obs < 30 else "")
    )

    what = (
        f"Each cell shows the return correlation (-1 to +1) between Brent crude or USD/INR and Indian stocks "
        f"across {plain_freq} ({sample_note}; {'filtered slice' if is_filtered else 'full study period'})."
    )
    fx_dir = "fell when USD/INR rose (rupee weakened)" if r_fx_50 < 0 else "moved in the same direction as USD/INR"
    oil_dir = "moved mildly in the same direction as crude" if r_usd_50 > 0 else "moved opposite to crude"
    result = (
        f"{strongest_driver[0]} has the strongest Nifty 50 association in this view ({strongest_driver[1]:+.4f}). "
        f"Overall, Nifty 50 {fx_dir} ({r_fx_50:+.4f}; Nifty 500: {r_fx_500:+.4f}), while Brent USD {oil_dir} "
        f"({r_usd_50:+.4f}; Nifty 500: {r_usd_500:+.4f}) and Brent INR shows {r_inr_50:+.4f}.{caution}"
    )
    why = (
        "Comparing rows side by side shows whether currency weakness or oil moves aligned more closely with stock declines "
        "in this horizon—and confirms that converting Brent into rupees usually softens the linear signal."
    )
    return {"what": what, "result": result, "why": why}


def explain_rolling_chart(
    roll_slice: dict[str, object],
    equity_label: str,
    selected_driver: str,
    start_str: str,
    end_str: str,
) -> dict[str, str]:
    """Generate dynamic plain-English What/Result/Why captions for the rolling 60-session chart."""
    df = roll_slice["df"]
    v60 = int(roll_slice["valid_60_count"])
    clusters = roll_slice["clusters"]

    eq_key = "nifty50" if "500" not in equity_label else "nifty500"
    driver_cols = {
        "usdinr": ("USD/INR", f"roll60_usdinr_vs_{eq_key}"),
        "brent_usd": ("Brent USD", f"roll60_brent_usd_vs_{eq_key}"),
        "brent_inr": ("Brent INR", f"roll60_brent_inr_vs_{eq_key}"),
    }
    what = (
        f"Lines track how strongly market returns moved together over unbroken 60-trading-session (~3-month) stretches "
        f"against {equity_label} between {start_str} and {end_str}. Gaps appear whenever US or Indian market holidays break a streak."
    )

    if v60 == 0:
        return {
            "what": what,
            "result": (
                f"There are 0 complete 60-session rolling windows inside {start_str} to {end_str} (and 0 valid 180-session windows across the entire dataset) "
                "because holiday calendar differences interrupt continuous 60-day streaks."
            ),
            "why": "Widen the selected dates to inspect available 60-session clusters; missing stretches are left blank rather than guessed.",
        }

    valid_rows = df[df["win60_is_valid"].fillna(False)]
    if selected_driver == "all":
        fx_col = driver_cols["usdinr"][1]
        oil_col = driver_cols["brent_usd"][1]
        fx_min, fx_max = float(valid_rows[fx_col].min()), float(valid_rows[fx_col].max())
        oil_min, oil_max = float(valid_rows[oil_col].min()), float(valid_rows[oil_col].max())
        fx_sign_note = "stayed consistently negative" if fx_max < 0 else "varied across zero"
        oil_sign_note = "flipped between negative and positive" if (oil_min < 0 < oil_max) else "stayed on one side of zero"
        summary_stat = (
            f"USD/INR {fx_sign_note} ({fx_min:+.4f} to {fx_max:+.4f}), while Brent USD {oil_sign_note} "
            f"({oil_min:+.4f} to {oil_max:+.4f})."
        )
    else:
        d_label, d_col = driver_cols[selected_driver]
        d_min, d_max = float(valid_rows[d_col].min()), float(valid_rows[d_col].max())
        sign_note = "flipped between negative and positive" if (d_min < 0 < d_max) else ("stayed negative" if d_max < 0 else "stayed positive")
        summary_stat = f"{d_label} {sign_note}, ranging from {d_min:+.4f} to {d_max:+.4f}."

    result = (
        f"Inside {start_str} to {end_str}, {v60} valid 60-session windows appear across {len(clusters)} continuous cluster(s), "
        f"with 0 valid 180-session windows. {summary_stat}"
    )
    why = (
        "Because relationships shift sign or pause across market shocks, a committee should not lock in one permanent average correlation "
        "or treat oil-to-equity hedges as permanently reliable."
    )
    return {"what": what, "result": result, "why": why}


def explain_lead_lag_chart(
    ll_res: dict[str, object],
    driver_label: str,
    equity_label: str,
) -> dict[str, str]:
    """Generate dynamic plain-English What/Result/Why captions for the lead-lag bar chart."""
    what = (
        f"Bars test whether {driver_label} movements happen before, on the same day as, or after {equity_label} returns. "
        "Positive lags (k > 0) test whether crude oil or USD/INR moves k trading days ahead of stocks; k = 0 shows same-day movement."
    )
    if not ll_res["available"] or ll_res["df"].empty:
        return {
            "what": what,
            "result": "Too few consecutive trading days fall in this filtered window to measure 1–20 day lead-lag offsets reliably.",
            "why": "Widen the date range to inspect whether past oil or FX moves help time stock returns.",
        }

    ll_df = ll_res["df"]
    row0 = ll_df[ll_df["lag_k"] == 0]
    r0 = float(row0["pearson_r"].iloc[0]) if not row0.empty else float("nan")
    pos_df = ll_df[ll_df["lag_k"].between(1, 20) & ll_df["pearson_r"].notna()]
    max_pos_row = pos_df.loc[pos_df["abs_pearson_r"].idxmax()] if not pos_df.empty else None

    if max_pos_row is not None:
        best_k = int(max_pos_row["lag_k"])
        best_r = float(max_pos_row["pearson_r"])
        lag_summary = f"The largest forward lag between 1 and 20 sessions is only r = {best_r:+.4f} (at lag +{best_k}), near zero."
    else:
        lag_summary = "No valid 1–20 session forward lags are available in this slice."

    result = f"Same-day co-movement at lag k = 0 is r = {r0:+.4f}. {lag_summary}"
    why = (
        "Because lagged correlations remain tiny, yesterday's oil price or exchange-rate move cannot be used as a reliable "
        "short-term timing signal for buying or selling Indian equities."
    )
    return {"what": what, "result": result, "why": why}


def explain_index_comparison_chart(
    comp_df: pd.DataFrame,
    inter_corr: dict[str, float],
    freq: str,
) -> dict[str, str]:
    """Generate dynamic plain-English What/Result/Why captions for Nifty 50 vs Nifty 500 comparison."""
    meta = FREQ_META[freq]
    freq_label = meta["label"]
    plain_freq = meta["plain_label"]
    sub = pd.DataFrame() if comp_df.empty else comp_df[comp_df["Frequency"] == freq_label]
    r_inter = inter_corr.get(freq, float("nan"))

    what = (
        f"Side-by-side bars compare how strongly large-cap Nifty 50 TRI and broad-market Nifty 500 TRI "
        f"correlate with Brent USD, Brent INR, and USD/INR at {plain_freq}."
    )
    if sub.empty:
        return {
            "what": what,
            "result": f"Insufficient observations in the active date slice for {plain_freq} comparison.",
            "why": "Broaden the date window to check whether Nifty 50 and Nifty 500 respond similarly.",
        }

    max_diff = float(sub["Diff (N50 - N500)"].abs().max())
    inter_txt = f"{r_inter:+.4f}" if pd.notna(r_inter) else "N/A"
    caution = " Annual values come from only 9 financial-year points." if freq == "annual" else ""
    result = (
        f"Across {plain_freq}, Nifty 50 and Nifty 500 correlations differ by at most {max_diff:.4f}, "
        f"and the two stock indices move together at r = {inter_txt}.{caution}"
    )
    why = (
        "Large-cap and broad Indian equities react almost identically to crude and rupee shifts, "
        "so switching between Nifty 50 and Nifty 500 does not avoid macro currency or oil exposure."
    )
    return {"what": what, "result": result, "why": why}


def explain_coefficient_chart(reg_df: pd.DataFrame) -> dict[str, str]:
    """Generate plain-English What/Result/Why explanation for the M1-M6 sensitivity plot."""
    m1 = reg_df[(reg_df["model_id"] == "M1") & (reg_df["term"] == "brent_usd_log_return")].iloc[0]
    m5_oil = reg_df[(reg_df["model_id"] == "M5") & (reg_df["term"] == "brent_usd_log_return")].iloc[0]
    m5_fx = reg_df[(reg_df["model_id"] == "M5") & (reg_df["term"] == "usdinr_log_return")].iloc[0]
    return {
        "what": (
            "Each dot shows the estimated daily equity change linked to a 1% move in crude oil or USD/INR (estimated sensitivity / beta) "
            "across six daily models (M1–M6), with horizontal bars showing the 95% confidence range."
        ),
        "result": (
            f"Crude oil alone (M1) has a small slope ({float(m1['estimate']):+.4f}) and explains only {float(m1['r_squared'])*100:.2f}% "
            f"(explanatory share R²) of daily Nifty 50 moves. Adding USD/INR raises R² to {float(m5_fx['r_squared'])*100:.2f}% (M5), "
            f"driven by USD/INR sensitivity of {float(m5_fx['estimate']):+.4f} vs crude {float(m5_oil['estimate']):+.4f}."
        ),
        "why": (
            "Currency sensitivity is several times larger and far more consistent than crude sensitivity, yet nearly 89% of daily stock variance "
            "still comes from other equity-market drivers—so these estimates describe co-movement, not precision forecasts."
        ),
    }


def explain_scenario_output(scenario: dict[str, object], equity_label: str) -> dict[str, str]:
    """Generate dynamic plain-English What/Result/Why captions for the active stress scenario."""
    oil_in = float(scenario["oil_pct_input"])
    fx_in = float(scenario["fx_pct_input"])
    oil_c = float(scenario["oil_component_pct"])
    fx_c = float(scenario["fx_component_pct"])
    tot_c = float(scenario["total_equity_pct"])
    r2_pct = float(scenario["r_squared"]) * 100.0
    mid = str(scenario["model_id"])

    what = (
        f"Bars apply historical daily statistical estimates (model {mid}) to your hypothetical move of "
        f"{oil_in:+.1f}% in Brent crude and {fx_in:+.1f}% in USD/INR for {equity_label}."
    )
    if scenario["fx_supported"]:
        result = (
            f"Under this hypothetical scenario, the historical crude association contributes {oil_c:+.2f}%, the currency association "
            f"contributes {fx_c:+.2f}%, and the combined illustrative estimate is {tot_c:+.2f}% "
            f"(historically, the combined model explains {r2_pct:.2f}% of daily variance)."
        )
    else:
        result = (
            f"In the crude-only model ({mid}), a {oil_in:+.1f}% Brent shock maps to an illustrative move of {tot_c:+.2f}% "
            f"with currency held out (historical explanatory share R² = {r2_pct:.2f}%)."
        )
    why = (
        "This tool illustrates rough historical sensitivity—most of the downside stress in a combined oil-and-rupee shock comes through "
        "currency weakness rather than oil alone. Actual market returns can differ sharply because 89% of daily return variation comes from other factors."
    )
    return {"what": what, "result": result, "why": why}
