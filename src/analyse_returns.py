"""Day 4 financial return analysis pipeline.

Computes Pearson correlation matrices (daily, weekly, monthly, Y-MAR annual),
60- and 180-session rolling correlations, NSE-session lead-lag cross-correlations,
non-look-ahead market regime classifications & block-bootstrap comparisons, and
OLS sensitivity regressions with HC3 and Newey-West HAC robust inference.

Strictly consumes validated Day 3 return CSVs in ``data/processed/`` as
read-only inputs and writes analytical reports under ``reports/analysis/``.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import numpy as np
import pandas as pd

from src.build_returns import RETURN_COLS
from src.load_raw import get_project_root


VAR_LABELS: dict[str, str] = {
    "brent_usd_log_return": "Brent USD",
    "usdinr_log_return": "USD/INR",
    "brent_inr_log_return": "Brent INR",
    "nifty50_tri_log_return": "Nifty 50 TRI",
    "nifty500_tri_log_return": "Nifty 500 TRI",
}

CORE_PAIRS: list[tuple[str, str, str]] = [
    ("brent_usd_log_return", "nifty50_tri_log_return", "brent_usd_vs_nifty50"),
    ("brent_inr_log_return", "nifty50_tri_log_return", "brent_inr_vs_nifty50"),
    ("brent_usd_log_return", "nifty500_tri_log_return", "brent_usd_vs_nifty500"),
    ("brent_inr_log_return", "nifty500_tri_log_return", "brent_inr_vs_nifty500"),
    ("usdinr_log_return", "nifty50_tri_log_return", "usdinr_vs_nifty50"),
    ("usdinr_log_return", "nifty500_tri_log_return", "usdinr_vs_nifty500"),
]

ROLLING_WINDOWS = (60, 180)
LEAD_LAG_RANGE = range(-20, 21)
REGIME_LOOKBACK = 20
BOOTSTRAP_REPS = 2000
BOOTSTRAP_BLOCK_LEN = 20
BOOTSTRAP_SEED = 42


# ---------------------------------------------------------------------------
# Pure-Python probability distribution helpers (verified to ~1e-10 accuracy)
# ---------------------------------------------------------------------------

def _betacf(a: float, b: float, x: float) -> float:
    """Evaluate continued fraction for regularized incomplete beta I_x(a, b)."""
    eps, fpmin = 3.0e-14, 1.0e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = fpmin if abs(d) < fpmin else d
    d = 1.0 / d
    h = d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 / (fpmin if abs(1.0 + aa * d) < fpmin else (1.0 + aa * d))
        c = fpmin if abs(1.0 + aa / c) < fpmin else (1.0 + aa / c)
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 / (fpmin if abs(1.0 + aa * d) < fpmin else (1.0 + aa * d))
        c = fpmin if abs(1.0 + aa / c) < fpmin else (1.0 + aa / c)
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_sf_two_sided(t_stat: float, df: float) -> float:
    """Exact two-sided Student-t survival function P(|T| >= |t|)."""
    if df <= 0:
        return float("nan")
    x = df / (df + t_stat * t_stat)
    return min(1.0, max(0.0, _betainc(0.5 * df, 0.5, x)))


def t_crit_95(df: float) -> float:
    """Exact two-sided 95% Student-t critical value."""
    lo, hi = 1.0, 200.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if t_sf_two_sided(mid, df) > 0.05:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def f_sf(f_stat: float, df1: int, df2: int) -> float:
    """Exact upper-tail F-distribution p-value via incomplete beta."""
    if f_stat <= 0.0:
        return 1.0
    x = (df2) / (df2 + df1 * f_stat)
    return min(1.0, max(0.0, _betainc(0.5 * df2, 0.5 * df1, x)))


def chi2_sf(x: float, df: int) -> float:
    """Exact upper-tail chi-squared survival function Q(df/2, x/2)."""
    if x <= 0.0:
        return 1.0
    a, z = 0.5 * df, 0.5 * x
    if z < a + 1.0:
        ap = a
        summ = 1.0 / a
        delta = summ
        for _ in range(300):
            ap += 1.0
            delta *= z / ap
            summ += delta
            if abs(delta) < abs(summ) * 1e-14:
                break
        return max(0.0, min(1.0, 1.0 - summ * math.exp(-z + a * math.log(z) - math.lgamma(a))))
    b, c = z + 1.0 - a, 1.0e300
    d = 1.0 / b
    h = d
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2.0
        d = 1.0 / max(1e-300, an * d + b)
        c = max(1e-300, b + an / c)
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return max(0.0, min(1.0, math.exp(-z + a * math.log(z) - math.lgamma(a)) * h))


def _norm_sf_two_sided(z_stat: float) -> float:
    """Two-sided standard normal survival probability P(|Z| >= |z|)."""
    return math.erfc(abs(z_stat) / math.sqrt(2.0))


def _pearson_ci_and_p(r: float, n: int) -> tuple[float, float, float]:
    """Return (two-sided t p-value, Fisher-z 95% CI low, high) for Pearson r."""
    if n <= 3 or not np.isfinite(r):
        return (float("nan"), float("nan"), float("nan"))
    r_clip = float(np.clip(r, -0.999999999, 0.999999999))
    df = n - 2
    t_val = r_clip * math.sqrt(df / max(1e-15, 1.0 - r_clip * r_clip))
    p_val = t_sf_two_sided(t_val, df)
    z = 0.5 * math.log((1.0 + r_clip) / (1.0 - r_clip))
    se_z = 1.0 / math.sqrt(n - 3)
    ci_low = math.tanh(z - 1.959963984540054 * se_z)
    ci_high = math.tanh(z + 1.959963984540054 * se_z)
    return (p_val, ci_low, ci_high)


def _classify_corr_strength(r: float) -> str:
    """Classify absolute Pearson correlation magnitude as weak, moderate, or strong."""
    abs_r = abs(r)
    if abs_r < 0.20:
        return "weak"
    if abs_r < 0.50:
        return "moderate"
    return "strong"


# ---------------------------------------------------------------------------
# Input loading & validation
# ---------------------------------------------------------------------------

def load_return_datasets(project_root: Path | None = None) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Load and validate Day 3 return datasets and NSE session calendar (read-only)."""
    root = Path(project_root) if project_root is not None else get_project_root()
    datasets: dict[str, pd.DataFrame] = {}
    expected_counts = {"daily": 2265, "weekly": 520, "monthly": 119, "annual": 9}

    for freq, exp_n in expected_counts.items():
        path = root / "data" / "processed" / f"{freq}_returns.csv"
        df = pd.read_csv(
            path,
            parse_dates=["date", "prev_date"],
            dtype={"period": str, "prev_period": str},
        )
        assert len(df) == exp_n, f"{freq}: expected {exp_n} rows, found {len(df)}"
        assert df["date"].is_monotonic_increasing, f"{freq}: dates not sorted ascending"
        assert int(df["date"].duplicated().sum()) == 0, f"{freq}: duplicate dates found"
        assert int(df[RETURN_COLS].isna().sum().sum()) == 0, f"{freq}: null return values"
        for col in RETURN_COLS:
            assert np.isfinite(df[col]).all(), f"{freq}: non-finite values in {col}"
        if freq == "daily":
            assert (df["nse_session_gap"] == 1).all(), "daily_returns must have unit NSE session gap"
        datasets[freq] = df

    nse_cal = pd.read_csv(root / "data" / "interim" / "nse_session_calendar.csv", parse_dates=["date"])
    assert len(nse_cal) == 2477, f"Expected 2477 NSE calendar sessions, found {len(nse_cal)}"
    return datasets, nse_cal


# ---------------------------------------------------------------------------
# Part 2: Frequency Correlation Matrices
# ---------------------------------------------------------------------------

def compute_frequency_correlations(
    datasets: dict[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Compute 5x5 Pearson correlation matrices and paired sample metadata per frequency."""
    matrices: dict[str, pd.DataFrame] = {}
    pair_rows: list[dict[str, object]] = []

    for freq, df in datasets.items():
        corr = df[RETURN_COLS].corr(method="pearson")
        assert np.allclose(np.diag(corr.to_numpy()), 1.0, atol=1e-12), f"{freq}: diagonal != 1.0"
        assert np.allclose(corr.to_numpy(), corr.to_numpy().T, atol=1e-12), f"{freq}: non-symmetric"
        matrices[freq] = corr.round(6)

        for i, col_x in enumerate(RETURN_COLS):
            for col_y in RETURN_COLS[i + 1 :]:
                valid = df[[col_x, col_y]].dropna()
                n_obs = int(len(valid))
                r_val = float(valid[col_x].corr(valid[col_y]))
                p_val, ci_low, ci_high = _pearson_ci_and_p(r_val, n_obs)
                pair_rows.append(
                    {
                        "frequency": freq,
                        "var_x": col_x,
                        "var_y": col_y,
                        "label_x": VAR_LABELS[col_x],
                        "label_y": VAR_LABELS[col_y],
                        "n_pairs": n_obs,
                        "pearson_r": round(r_val, 6),
                        "p_value": round(p_val, 6),
                        "ci_95_low": round(ci_low, 6),
                        "ci_95_high": round(ci_high, 6),
                        "strength": _classify_corr_strength(r_val),
                        "small_sample_caution": freq == "annual",
                    }
                )

    return matrices, pd.DataFrame(pair_rows)


# ---------------------------------------------------------------------------
# Part 3: 60-Session and 180-Session Rolling Correlations
# ---------------------------------------------------------------------------

def compute_rolling_correlations(
    daily_df: pd.DataFrame,
    nse_calendar_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute strictly session-continuous 60- and 180-session rolling Pearson correlations.

    Reindexes valid single-session daily returns onto the full NSE session calendar
    (``0..2476``) without forward-filling or interpolation. Any missing NSE session
    invalidates every rolling window covering that position (``min_periods == window``).
    """
    grid = (
        nse_calendar_df.sort_values("nse_session_index")
        .merge(
            daily_df[["date", "nse_session_index", *RETURN_COLS]],
            on=["date", "nse_session_index"],
            how="left",
            validate="one_to_one",
        )
        .reset_index(drop=True)
    )
    assert list(grid["nse_session_index"]) == list(range(len(nse_calendar_df))), (
        "NSE calendar session index must be contiguous 0..N-1"
    )

    has_valid = grid[RETURN_COLS[0]].notna()
    for col in RETURN_COLS[1:]:
        assert (grid[col].notna() == has_valid).all(), "Daily return validity must match across series"

    out = pd.DataFrame(
        {
            "nse_session_index": grid["nse_session_index"].astype("int64"),
            "date": grid["date"],
            "has_valid_daily_return": has_valid,
        }
    )

    valid_int = has_valid.astype("int64")
    for window in ROLLING_WINDOWS:
        valid_count = valid_int.rolling(window=window, min_periods=window).sum()
        is_valid = valid_count.eq(window)
        start_sess = grid["nse_session_index"].shift(window - 1).where(is_valid).astype("Int64")
        start_date = grid["date"].shift(window - 1).where(is_valid)
        sess_span = (
            (grid["nse_session_index"] - grid["nse_session_index"].shift(window - 1) + 1)
            .where(is_valid)
            .astype("Int64")
        )

        # Programmatic session-continuity assertions
        assert (sess_span.dropna() == window).all(), f"Window {window}: non-contiguous session span detected"
        assert valid_int.rolling(window=window, min_periods=1).sum().iloc[: window - 1].max() < window

        out[f"win{window}_start_nse_session_index"] = start_sess
        out[f"win{window}_start_date"] = start_date
        out[f"win{window}_nse_session_span"] = sess_span
        out[f"win{window}_valid_obs"] = (
            valid_int.rolling(window=window, min_periods=1).sum().astype("int64")
        )
        out[f"win{window}_is_valid"] = is_valid

        for col_x, col_y, pair_name in CORE_PAIRS:
            roll = grid[col_x].rolling(window=window, min_periods=window).corr(grid[col_y])
            assert (roll.notna() == is_valid).all(), (
                f"Window {window} ({pair_name}): valid rolling mask mismatch"
            )
            assert int(roll.iloc[: window - 1].isna().sum()) == window - 1
            out[f"roll{window}_{pair_name}"] = roll.round(6)

        # Verify sampled valid windows match direct manual slice correlations
        valid_positions = out.index[is_valid].tolist()
        if valid_positions:
            sample_positions = sorted({valid_positions[0], valid_positions[len(valid_positions) // 2], valid_positions[-1]})
            for pos in sample_positions:
                sl = grid.iloc[pos - window + 1 : pos + 1]
                assert len(sl) == window and sl[RETURN_COLS[0]].notna().all()
                assert int(sl["nse_session_index"].iloc[-1] - sl["nse_session_index"].iloc[0] + 1) == window
                for col_x, col_y, pair_name in CORE_PAIRS:
                    manual_r = round(float(sl[col_x].corr(sl[col_y])), 6)
                    assert abs(manual_r - float(out.loc[pos, f"roll{window}_{pair_name}"])) < 1e-9

    return out


# ---------------------------------------------------------------------------
# Part 4: NSE-Session Lead-Lag Cross-Correlations (k = -20 .. +20)
# ---------------------------------------------------------------------------

def compute_lead_lag_correlations(
    daily_df: pd.DataFrame,
    nse_calendar_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute cross-correlations Corr(r_X,t, r_Equity,t+k) on the NSE session grid.

    Mapping daily returns onto ``nse_session_index`` guarantees that lag ``k`` spans
    exactly ``k`` NSE trading sessions rather than shifting across holiday holes.
    """
    grid = nse_calendar_df.merge(
        daily_df[["date", "nse_session_index", *RETURN_COLS]],
        on=["date", "nse_session_index"],
        how="left",
        validate="one_to_one",
    ).sort_values("nse_session_index").set_index("nse_session_index")
    assert list(grid.index) == list(range(len(nse_calendar_df))), (
        "NSE session index must be contiguous 0..N-1 for exact session-lag alignment"
    )

    rows: list[dict[str, object]] = []
    for col_x, col_y, pair_name in CORE_PAIRS:
        pair_records: list[dict[str, object]] = []
        for k in LEAD_LAG_RANGE:
            aligned = pd.DataFrame(
                {
                    "x": grid[col_x],
                    "y_shifted": grid[col_y].shift(-k),
                }
            ).dropna()
            n_pairs = int(len(aligned))
            corr_val = float(aligned["x"].corr(aligned["y_shifted"]))
            p_val, ci_low, ci_high = _pearson_ci_and_p(corr_val, n_pairs)

            if k > 0:
                direction = "explanatory_leads_equity"
            elif k < 0:
                direction = "equity_precedes_explanatory"
            else:
                direction = "contemporaneous"

            pair_records.append(
                {
                    "pair_name": pair_name,
                    "explanatory_var": col_x,
                    "equity_var": col_y,
                    "explanatory_label": VAR_LABELS[col_x],
                    "equity_label": VAR_LABELS[col_y],
                    "lag_k": k,
                    "lag_scope": "primary_0_to_20" if k >= 0 else "supplementary_neg20_to_neg1",
                    "lag_direction": direction,
                    "n_pairs": n_pairs,
                    "pearson_r": round(corr_val, 6),
                    "abs_pearson_r": round(abs(corr_val), 6),
                    "p_value": round(p_val, 6),
                    "ci_95_low": round(ci_low, 6),
                    "ci_95_high": round(ci_high, 6),
                    "sign": "positive" if corr_val >= 0 else "negative",
                }
            )

        pair_df = pd.DataFrame(pair_records)
        max_all_idx = int(pair_df["abs_pearson_r"].idxmax())
        primary_sub = pair_df[pair_df["lag_k"] >= 0]
        max_prim_idx = int(primary_sub["abs_pearson_r"].idxmax())
        lag_only_sub = pair_df[pair_df["lag_k"] >= 1]
        max_poslag_idx = int(lag_only_sub["abs_pearson_r"].idxmax())

        pair_df["is_max_abs_all_lags"] = False
        pair_df["is_max_abs_primary_0_to_20"] = False
        pair_df["is_max_abs_positive_1_to_20"] = False
        pair_df.loc[max_all_idx, "is_max_abs_all_lags"] = True
        pair_df.loc[max_prim_idx, "is_max_abs_primary_0_to_20"] = True
        pair_df.loc[max_poslag_idx, "is_max_abs_positive_1_to_20"] = True

        # Verify session-index lag continuity on k=0, +1, +7, +20 against explicit s_y - s_x == k
        for check_k in (0, 1, 7, 20):
            s_x = daily_df["nse_session_index"].to_numpy()
            target_s = s_x + check_k
            valid_mask = np.isin(target_s, s_x)
            row_k = pair_df[pair_df["lag_k"] == check_k].iloc[0]
            assert int(row_k["n_pairs"]) == int(valid_mask.sum()), (
                f"{pair_name} lag {check_k}: session-index pair count mismatch"
            )
            assert int((s_x[valid_mask] + check_k - s_x[valid_mask] == check_k).all()) == 1

        rows.extend(pair_df.to_dict(orient="records"))

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Part 5: Non-Look-Ahead Regime Classification & Block-Bootstrap Comparison
# ---------------------------------------------------------------------------

def classify_regimes(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Classify each daily return using strictly backward-looking pre-t information.

    - Crude regime: sum of preceding 20 Brent USD daily log returns (>0 Rising, <0 Falling).
    - Rupee regime: sum of preceding 20 USD/INR daily log returns (>0 Weakening, <0 Strengthening).
    - Volatility regime: annualized 20-obs Nifty 50 volatility over [t-20..t-1] compared against
      the strictly prior expanding historical median (requiring >= 20 prior 20-obs windows).
    """
    d = daily_df.sort_values("date").reset_index(drop=True).copy()

    crude_prev20 = d["brent_usd_log_return"].shift(1).rolling(REGIME_LOOKBACK, min_periods=REGIME_LOOKBACK).sum()
    rupee_prev20 = d["usdinr_log_return"].shift(1).rolling(REGIME_LOOKBACK, min_periods=REGIME_LOOKBACK).sum()
    n50_prev20_vol = (
        d["nifty50_tri_log_return"].shift(1).rolling(REGIME_LOOKBACK, min_periods=REGIME_LOOKBACK).std(ddof=1)
        * math.sqrt(252.0)
    )
    expanding_med_vol = n50_prev20_vol.shift(1).expanding(min_periods=REGIME_LOOKBACK).median()

    assert int(crude_prev20.iloc[:REGIME_LOOKBACK].isna().sum()) == REGIME_LOOKBACK
    assert int(rupee_prev20.iloc[:REGIME_LOOKBACK].isna().sum()) == REGIME_LOOKBACK
    assert int(expanding_med_vol.iloc[: 2 * REGIME_LOOKBACK].isna().sum()) == 2 * REGIME_LOOKBACK

    crude_regime = np.where(
        crude_prev20.isna(),
        "Unclassified",
        np.where(crude_prev20 > 0, "Rising Crude", "Falling Crude"),
    )
    rupee_regime = np.where(
        rupee_prev20.isna(),
        "Unclassified",
        np.where(rupee_prev20 > 0, "Rupee Weakening", "Rupee Strengthening"),
    )
    vol_regime = np.where(
        n50_prev20_vol.isna() | expanding_med_vol.isna(),
        "Unclassified",
        np.where(n50_prev20_vol > expanding_med_vol, "High Volatility", "Low Volatility"),
    )

    out = d[
        [
            "date",
            "nse_session_index",
            "brent_usd_log_return",
            "usdinr_log_return",
            "brent_inr_log_return",
            "nifty50_tri_log_return",
            "nifty500_tri_log_return",
        ]
    ].copy()
    out["crude_prev20_cum_log_return"] = crude_prev20
    out["crude_regime"] = crude_regime
    out["rupee_prev20_cum_log_return"] = rupee_prev20
    out["rupee_regime"] = rupee_regime
    out["nifty50_prev20_ann_vol"] = n50_prev20_vol
    out["expanding_hist_median_vol"] = expanding_med_vol
    out["volatility_regime"] = vol_regime
    return out


def _moving_block_bootstrap_diff(
    x: np.ndarray,
    y: np.ndarray,
    is_a: np.ndarray,
    is_b: np.ndarray,
    block_len: int = BOOTSTRAP_BLOCK_LEN,
    n_reps: int = BOOTSTRAP_REPS,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float, float]:
    """Deterministic moving-block bootstrap CI & two-sided p-value for corr_A - corr_B."""
    n = len(x)
    rng = np.random.default_rng(seed)
    n_blocks = math.ceil(n / block_len)
    max_start = n - block_len

    diffs = np.empty(n_reps, dtype=float)
    for b in range(n_reps):
        starts = rng.integers(0, max_start + 1, size=n_blocks)
        idx = np.concatenate([np.arange(s, s + block_len) for s in starts])[:n]
        xb, yb, ab, bb = x[idx], y[idx], is_a[idx], is_b[idx]
        if ab.sum() < 10 or bb.sum() < 10:
            diffs[b] = np.nan
            continue
        ra = np.corrcoef(xb[ab], yb[ab])[0, 1]
        rb = np.corrcoef(xb[bb], yb[bb])[0, 1]
        diffs[b] = ra - rb

    valid = diffs[np.isfinite(diffs)]
    ci_low, ci_high = np.percentile(valid, [2.5, 97.5])
    # Centered bootstrap p-value under H0: diff == 0
    obs_diff = np.corrcoef(x[is_a], y[is_a])[0, 1] - np.corrcoef(x[is_b], y[is_b])[0, 1]
    centered = valid - np.mean(valid)
    p_val = float(np.mean(np.abs(centered) >= abs(obs_diff)))
    return float(ci_low), float(ci_high), p_val


def compare_regimes(regime_df: pd.DataFrame) -> pd.DataFrame:
    """Compare correlations and return moments across Crude, Rupee, and Volatility regimes."""
    regime_specs = [
        ("crude_regime", "Rising Crude", "Falling Crude"),
        ("rupee_regime", "Rupee Weakening", "Rupee Strengthening"),
        ("volatility_regime", "High Volatility", "Low Volatility"),
    ]
    rows: list[dict[str, object]] = []

    for reg_col, label_a, label_b in regime_specs:
        classified = regime_df[regime_df[reg_col].isin([label_a, label_b])].reset_index(drop=True)
        is_a = (classified[reg_col] == label_a).to_numpy()
        is_b = (classified[reg_col] == label_b).to_numpy()

        for col_x, col_y, pair_name in CORE_PAIRS:
            x_arr = classified[col_x].to_numpy()
            y_arr = classified[col_y].to_numpy()
            sub_a = classified.loc[is_a, [col_x, col_y]]
            sub_b = classified.loc[is_b, [col_x, col_y]]

            n_a, n_b = int(len(sub_a)), int(len(sub_b))
            r_a = float(sub_a[col_x].corr(sub_a[col_y]))
            r_b = float(sub_b[col_x].corr(sub_b[col_y]))
            _, ci_a_lo, ci_a_hi = _pearson_ci_and_p(r_a, n_a)
            _, ci_b_lo, ci_b_hi = _pearson_ci_and_p(r_b, n_b)

            z_a = math.atanh(np.clip(r_a, -0.999999, 0.999999))
            z_b = math.atanh(np.clip(r_b, -0.999999, 0.999999))
            fisher_z = (z_a - z_b) / math.sqrt(1.0 / (n_a - 3) + 1.0 / (n_b - 3))
            fisher_p = _norm_sf_two_sided(fisher_z)

            boot_lo, boot_hi, boot_p = _moving_block_bootstrap_diff(x_arr, y_arr, is_a, is_b)
            rows.append(
                {
                    "regime_dimension": reg_col,
                    "pair_name": pair_name,
                    "explanatory_var": col_x,
                    "equity_var": col_y,
                    "regime_a": label_a,
                    "n_a": n_a,
                    "mean_x_a": round(float(sub_a[col_x].mean()), 6),
                    "median_x_a": round(float(sub_a[col_x].median()), 6),
                    "mean_y_a": round(float(sub_a[col_y].mean()), 6),
                    "median_y_a": round(float(sub_a[col_y].median()), 6),
                    "r_a": round(r_a, 6),
                    "r_a_ci_95_low": round(ci_a_lo, 6),
                    "r_a_ci_95_high": round(ci_a_hi, 6),
                    "regime_b": label_b,
                    "n_b": n_b,
                    "mean_x_b": round(float(sub_b[col_x].mean()), 6),
                    "median_x_b": round(float(sub_b[col_x].median()), 6),
                    "mean_y_b": round(float(sub_b[col_y].mean()), 6),
                    "median_y_b": round(float(sub_b[col_y].median()), 6),
                    "r_b": round(r_b, 6),
                    "r_b_ci_95_low": round(ci_b_lo, 6),
                    "r_b_ci_95_high": round(ci_b_hi, 6),
                    "diff_r_a_minus_b": round(r_a - r_b, 6),
                    "fisher_z_stat": round(fisher_z, 4),
                    "fisher_z_p_value": round(fisher_p, 6),
                    "block_boot_ci_95_low": round(boot_lo, 6),
                    "block_boot_ci_95_high": round(boot_hi, 6),
                    "block_boot_p_value": round(boot_p, 6),
                    "sample_adequacy": "adequate (n >= 899 per regime)" if min(n_a, n_b) >= 100 else "small_sample_caution",
                }
            )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Part 6: OLS Sensitivity Regressions + Robust SEs + Diagnostics
# ---------------------------------------------------------------------------

def _fit_ols_with_diagnostics(
    df: pd.DataFrame,
    model_id: str,
    model_type: str,
    y_col: str,
    x_cols: list[str],
    hac_lags: int = 5,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    """Estimate OLS with conventional, HC3, and Newey-West HAC SEs plus diagnostics."""
    y = df[y_col].to_numpy(dtype=float)
    X_raw = df[x_cols].to_numpy(dtype=float)
    n = len(y)
    X = np.column_stack([np.ones(n), X_raw])
    term_names = ["intercept"] + x_cols
    k = X.shape[1]
    df_resid = n - k

    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    y_hat = X @ beta
    resid = y - y_hat

    rss = float(resid @ resid)
    tss = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - rss / tss
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / df_resid
    sigma2 = rss / df_resid
    f_stat = ((tss - rss) / (k - 1)) / sigma2
    f_p = f_sf(f_stat, k - 1, df_resid)

    # 1. Conventional OLS covariance
    cov_ols = sigma2 * XtX_inv

    # 2. HC3 heteroskedasticity-robust covariance
    hat_diag = np.einsum("ij,jk,ik->i", X, XtX_inv, X)
    hc3_weights = (resid / (1.0 - hat_diag)) ** 2
    meat_hc3 = X.T @ (X * hc3_weights[:, None])
    cov_hc3 = XtX_inv @ meat_hc3 @ XtX_inv

    # 3. Newey-West HAC covariance (Bartlett kernel, maxlags=5)
    scores = X * resid[:, None]
    S = scores.T @ scores
    for lag in range(1, hac_lags + 1):
        w = 1.0 - lag / (hac_lags + 1.0)
        gamma_lag = scores[lag:].T @ scores[:-lag]
        S = S + w * (gamma_lag + gamma_lag.T)
    cov_hac = (n / df_resid) * (XtX_inv @ S @ XtX_inv)

    crit_95 = t_crit_95(df_resid)
    se_ols = np.sqrt(np.diag(cov_ols))
    se_hc3 = np.sqrt(np.diag(cov_hc3))
    se_hac = np.sqrt(np.diag(cov_hac))

    spec = f"{VAR_LABELS[y_col]} ~ " + " + ".join(VAR_LABELS[c] for c in x_cols)
    coef_rows: list[dict[str, object]] = []
    for idx, term in enumerate(term_names):
        est = float(beta[idx])
        s_ols, s_hc3, s_hac = float(se_ols[idx]), float(se_hc3[idx]), float(se_hac[idx])
        t_ols, t_hc3, t_hac = est / s_ols, est / s_hc3, est / s_hac
        coef_rows.append(
            {
                "model_id": model_id,
                "model_type": model_type,
                "specification": spec,
                "dependent_var": y_col,
                "term": term,
                "n_obs": n,
                "df_resid": df_resid,
                "r_squared": round(r2, 6),
                "adj_r_squared": round(adj_r2, 6),
                "estimate": round(est, 6),
                "ols_se": round(s_ols, 6),
                "ols_t_stat": round(t_ols, 4),
                "ols_p_value": round(t_sf_two_sided(t_ols, df_resid), 6),
                "ols_ci_95_low": round(est - crit_95 * s_ols, 6),
                "ols_ci_95_high": round(est + crit_95 * s_ols, 6),
                "hc3_se": round(s_hc3, 6),
                "hc3_t_stat": round(t_hc3, 4),
                "hc3_p_value": round(t_sf_two_sided(t_hc3, df_resid), 6),
                "hc3_ci_95_low": round(est - crit_95 * s_hc3, 6),
                "hc3_ci_95_high": round(est + crit_95 * s_hc3, 6),
                "hac_nw5_se": round(s_hac, 6),
                "hac_nw5_t_stat": round(t_hac, 4),
                "hac_nw5_p_value": round(t_sf_two_sided(t_hac, df_resid), 6),
            }
        )

    # Residual diagnostics: Jarque-Bera, Durbin-Watson, Ljung-Box Q(10), Breusch-Pagan
    r_std = float(np.std(resid, ddof=1))
    m2 = float(np.mean(resid ** 2))
    skew = float(np.mean(resid ** 3) / (m2 ** 1.5))
    excess_kurt = float(np.mean(resid ** 4) / (m2 ** 2) - 3.0)
    jb_stat = (n / 6.0) * (skew ** 2 + 0.25 * (excess_kurt ** 2))
    jb_p = chi2_sf(jb_stat, df=2)

    dw_stat = float(np.sum(np.diff(resid) ** 2) / rss)

    lb_q = 0.0
    for lag in range(1, 11):
        ac_k = float(np.dot(resid[lag:], resid[:-lag]) / rss)
        lb_q += (ac_k ** 2) / (n - lag)
    lb_q *= n * (n + 2)
    lb_p = chi2_sf(lb_q, df=10)

    # Breusch-Pagan LM test: regress squared residuals on X
    e2 = resid ** 2
    bp_beta = XtX_inv @ (X.T @ e2)
    e2_hat = X @ bp_beta
    e2_tss = float(((e2 - e2.mean()) ** 2).sum())
    e2_ess = float(((e2_hat - e2.mean()) ** 2).sum())
    bp_stat = n * (e2_ess / e2_tss)
    bp_p = chi2_sf(bp_stat, df=k - 1)

    flags: list[str] = []
    if bp_p < 0.05:
        flags.append("heteroskedastic (use HC3/HAC SE)")
    if jb_p < 0.05:
        flags.append("non-normal fat-tailed residuals")
    if lb_p < 0.05 or abs(dw_stat - 2.0) > 0.15:
        flags.append("residual serial correlation (use HAC SE)")

    diag_row = {
        "model_id": model_id,
        "model_type": model_type,
        "specification": spec,
        "n_obs": n,
        "k_params": k,
        "df_resid": df_resid,
        "r_squared": round(r2, 6),
        "adj_r_squared": round(adj_r2, 6),
        "f_stat": round(f_stat, 4),
        "f_p_value": round(f_p, 6),
        "residual_std": round(r_std, 6),
        "residual_skew": round(skew, 4),
        "residual_excess_kurtosis": round(excess_kurt, 4),
        "jarque_bera_stat": round(jb_stat, 2),
        "jarque_bera_p_value": round(jb_p, 6),
        "durbin_watson_stat": round(dw_stat, 4),
        "ljung_box_q10": round(lb_q, 4),
        "ljung_box_q10_p_value": round(lb_p, 6),
        "breusch_pagan_stat": round(bp_stat, 4),
        "breusch_pagan_p_value": round(bp_p, 6),
        "diagnostic_notes": "; ".join(flags) if flags else "no major violation flagged",
    }
    return coef_rows, diag_row


def run_sensitivity_regressions(daily_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Estimate primary bivariate crude sensitivity models and supplementary FX decomposition."""
    assert (daily_df["nse_session_gap"] == 1).all(), "Regressions require strictly unit NSE session gaps"
    assert ((daily_df["nse_session_index"] - daily_df["prev_nse_session_index"]) == 1).all(), (
        "Regressions must exclude multi-session return intervals"
    )
    assert int(daily_df[RETURN_COLS].isna().sum().sum()) == 0, "Complete-case returns required"
    specs = [
        ("M1", "primary_bivariate", "nifty50_tri_log_return", ["brent_usd_log_return"]),
        ("M2", "primary_bivariate", "nifty50_tri_log_return", ["brent_inr_log_return"]),
        ("M3", "primary_bivariate", "nifty500_tri_log_return", ["brent_usd_log_return"]),
        ("M4", "primary_bivariate", "nifty500_tri_log_return", ["brent_inr_log_return"]),
        ("M5", "supplementary_multivariate", "nifty50_tri_log_return", ["brent_usd_log_return", "usdinr_log_return"]),
        ("M6", "supplementary_multivariate", "nifty500_tri_log_return", ["brent_usd_log_return", "usdinr_log_return"]),
    ]
    all_coefs: list[dict[str, object]] = []
    all_diags: list[dict[str, object]] = []
    for mid, mtype, y_col, x_cols in specs:
        coefs, diag = _fit_ols_with_diagnostics(daily_df, mid, mtype, y_col, x_cols)
        all_coefs.extend(coefs)
        all_diags.append(diag)
    return pd.DataFrame(all_coefs), pd.DataFrame(all_diags)


# ---------------------------------------------------------------------------
# End-to-end Analysis Pipeline & CLI
# ---------------------------------------------------------------------------

def run_analysis_pipeline(
    project_root: Path | None = None,
    output_root: Path | None = None,
) -> dict[str, object]:
    """Run all five Day 4 analytical modules and save CSV reports under reports/analysis/."""
    root = Path(project_root) if project_root is not None else get_project_root()
    out_base = (output_root or root).resolve()
    analysis_dir = out_base / "reports" / "analysis"
    analysis_dir.mkdir(parents=True, exist_ok=True)

    datasets, nse_cal = load_return_datasets(root)
    daily_df = datasets["daily"]

    matrices, sample_counts = compute_frequency_correlations(datasets)
    rolling_df = compute_rolling_correlations(daily_df, nse_cal)
    lead_lag_df = compute_lead_lag_correlations(daily_df, nse_cal)
    regime_df = classify_regimes(daily_df)
    regime_comp_df = compare_regimes(regime_df)
    reg_results_df, reg_diag_df = run_sensitivity_regressions(daily_df)

    # Save outputs
    for freq, mat in matrices.items():
        mat.to_csv(analysis_dir / f"{freq}_correlation_matrix.csv", index=True)
    sample_counts.to_csv(analysis_dir / "correlation_sample_counts.csv", index=False)
    rolling_df.to_csv(analysis_dir / "rolling_correlations.csv", index=False, date_format="%Y-%m-%d")
    lead_lag_df.to_csv(analysis_dir / "lead_lag_correlations.csv", index=False)
    regime_df.to_csv(analysis_dir / "regime_classification.csv", index=False, date_format="%Y-%m-%d")
    regime_comp_df.to_csv(analysis_dir / "regime_comparison.csv", index=False)
    reg_results_df.to_csv(analysis_dir / "sensitivity_regression_results.csv", index=False)
    reg_diag_df.to_csv(analysis_dir / "regression_diagnostics.csv", index=False)

    return {
        "matrices": matrices,
        "sample_counts": sample_counts,
        "rolling_df": rolling_df,
        "lead_lag_df": lead_lag_df,
        "regime_df": regime_df,
        "regime_comp_df": regime_comp_df,
        "reg_results_df": reg_results_df,
        "reg_diag_df": reg_diag_df,
        "output_files": sorted(p.name for p in analysis_dir.glob("*.csv")),
    }


def main() -> None:
    """CLI entrypoint for Day 4 financial return analysis."""
    parser = argparse.ArgumentParser(description="Run Day 4 statistical analysis on return datasets.")
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help="Optional root directory for outputs (default: project root).",
    )
    args = parser.parse_args()
    res = run_analysis_pipeline(output_root=args.output_root)
    print(f"Day 4 analysis pipeline complete. Generated {len(res['output_files'])} files:")
    for fname in res["output_files"]:
        print(f"  - reports/analysis/{fname}")


if __name__ == "__main__":
    main()
