"""Production pipeline to construct logarithmic return datasets from compiled prices.

Reads ``data/processed/crude_rupee_nifty_compiled.csv`` without modifying it,
generates daily (strict consecutive NSE sessions only), weekly, monthly, and
annual logarithmic return datasets in ``data/processed/``, and writes gap and
summary audit reports to ``reports/data_quality/``.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import pandas as pd

from src.load_raw import get_project_root


PRICE_COLS = ["brent_usd", "usdinr", "brent_inr", "nifty50_tri", "nifty500_tri"]
RETURN_COLS = [f"{col}_log_return" for col in PRICE_COLS]
COMPILED_REL_PATH = Path("data/processed/crude_rupee_nifty_compiled.csv")


@dataclass(frozen=True)
class PeriodConfig:
    """Configuration for constructing period-end logarithmic returns."""

    name: str
    pandas_freq: str
    output_filename: str
    trailing_min_obs: int
    require_end_month: bool = False


PERIOD_CONFIGS = [
    PeriodConfig(
        name="weekly",
        pandas_freq="W-FRI",
        output_filename="weekly_returns.csv",
        trailing_min_obs=2,
    ),
    PeriodConfig(
        name="monthly",
        pandas_freq="M",
        output_filename="monthly_returns.csv",
        trailing_min_obs=10,
        require_end_month=True,
    ),
    PeriodConfig(
        name="annual",
        pandas_freq="Y-MAR",
        output_filename="annual_returns.csv",
        trailing_min_obs=180,
        require_end_month=True,
    ),
]


def load_compiled_prices(compiled_path: Path) -> pd.DataFrame:
    """Load and validate the compiled price dataset prior to return construction."""
    df = pd.read_csv(compiled_path, parse_dates=["date"])
    df = df.sort_values("date").reset_index(drop=True)

    assert not df.empty, "Compiled price dataset is empty"
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert df["date"].is_monotonic_increasing, "Compiled dates must be sorted ascending"
    assert int(df["date"].duplicated().sum()) == 0, "Compiled dates must be unique"
    assert int(df[PRICE_COLS + ["date", "nse_session_index"]].isna().sum().sum()) == 0, (
        "Null values found in compiled dataset"
    )
    assert df["nse_session_index"].is_monotonic_increasing, (
        "nse_session_index must be strictly increasing"
    )
    assert int(df["nse_session_index"].duplicated().sum()) == 0, (
        "nse_session_index must be unique"
    )
    for col in PRICE_COLS:
        assert pd.api.types.is_numeric_dtype(df[col]), f"{col} must be numeric"
        assert (df[col] > 0).all(), f"{col} must be strictly positive"
    return df


def _compute_log_returns(df: pd.DataFrame) -> pd.DataFrame:
    """Compute ln(current / previous) for all five price series on an ordered table."""
    out = df.copy()
    for col in PRICE_COLS:
        prev_vals = out[col].shift(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            out[f"{col}_log_return"] = np.log(out[col] / prev_vals)
    return out


def build_daily_returns(compiled_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build consecutive-session daily log returns and separate multi-session exclusions.

    Only intervals where ``nse_session_gap == 1`` are retained in ``daily_returns``.
    Multi-session intervals (``nse_session_gap > 1``) are excluded from the daily return
    series and returned in ``excluded_multigap`` for audit traceability.
    """
    ordered = compiled_df.sort_values("date").reset_index(drop=True)
    with_prev = _compute_log_returns(ordered)
    with_prev["prev_date"] = with_prev["date"].shift(1)
    with_prev["prev_nse_session_index"] = with_prev["nse_session_index"].shift(1)
    with_prev["nse_session_gap"] = (
        with_prev["nse_session_index"] - with_prev["prev_nse_session_index"]
    )
    with_prev["missing_nse_sessions"] = with_prev["nse_session_gap"] - 1

    # Row 0 has no prior observation; rows with gap > 1 span missing NSE sessions.
    consecutive_mask = with_prev["nse_session_gap"] == 1
    multigap_mask = with_prev["nse_session_gap"] > 1

    daily_cols = (
        ["date", "prev_date", "nse_session_index", "prev_nse_session_index", "nse_session_gap"]
        + PRICE_COLS
        + RETURN_COLS
        + ["source_provenance"]
    )
    daily_returns = with_prev.loc[consecutive_mask, daily_cols].copy().reset_index(drop=True)
    daily_returns["prev_nse_session_index"] = daily_returns["prev_nse_session_index"].astype("int64")
    daily_returns["nse_session_gap"] = daily_returns["nse_session_gap"].astype("int64")

    excluded_cols = [
        "prev_date",
        "date",
        "prev_nse_session_index",
        "nse_session_index",
        "nse_session_gap",
        "missing_nse_sessions",
    ] + [f"{col}_log_return" for col in PRICE_COLS]
    excluded_multigap = (
        with_prev.loc[multigap_mask, excluded_cols]
        .rename(
            columns={
                "date": "current_date",
                "nse_session_index": "current_nse_session_index",
                **{f"{col}_log_return": f"excluded_{col}_multigap_log_change" for col in PRICE_COLS},
            }
        )
        .copy()
        .reset_index(drop=True)
    )
    excluded_multigap["prev_nse_session_index"] = (
        excluded_multigap["prev_nse_session_index"].astype("int64")
    )
    excluded_multigap["nse_session_gap"] = excluded_multigap["nse_session_gap"].astype("int64")
    excluded_multigap["missing_nse_sessions"] = (
        excluded_multigap["missing_nse_sessions"].astype("int64")
    )

    return daily_returns, excluded_multigap


def _format_period_label(period: pd.Period, pandas_freq: str) -> str:
    """Format period identifiers cleanly, labeling Y-MAR as Indian FY YYYY-YY."""
    if pandas_freq == "Y-MAR":
        end_year = int(period.end_time.year)
        return f"FY {end_year - 1}-{str(end_year)[-2:]}"
    return str(period)


def build_period_returns(
    compiled_df: pd.DataFrame,
    config: PeriodConfig,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Build period-end log returns using the last available observation per calendar period.

    Consecutive available period-end prices are used directly; daily returns are never
    averaged. Incomplete trailing periods truncated by the study horizon are excluded
    and recorded in the returned audit metadata dictionary.
    """
    ordered = compiled_df.sort_values("date").reset_index(drop=True).copy()
    ordered["period"] = ordered["date"].dt.to_period(config.pandas_freq)

    grouped = ordered.groupby("period", sort=True)
    period_ends = grouped.tail(1).copy().reset_index(drop=True)
    period_stats = grouped["date"].agg(
        obs_in_period="count",
        period_first_date="min",
    ).reset_index()

    period_table = pd.merge(period_ends, period_stats, on="period", how="left")
    period_table = period_table.sort_values("date").reset_index(drop=True)

    # Check whether the trailing period is truncated by the study cutoff.
    last_row = period_table.iloc[-1]
    expected_end_month = int(last_row["period"].end_time.month)
    trailing_incomplete = int(last_row["obs_in_period"]) < config.trailing_min_obs or (
        config.require_end_month and int(last_row["date"].month) != expected_end_month
    )

    excluded_trailing_info = "none"
    if trailing_incomplete:
        last_label = _format_period_label(last_row["period"], config.pandas_freq)
        excluded_trailing_info = (
            f"{last_label} (obs={int(last_row['obs_in_period'])}, "
            f"{last_row['period_first_date'].strftime('%Y-%m-%d')} to "
            f"{last_row['date'].strftime('%Y-%m-%d')})"
        )
        period_table = period_table.iloc[:-1].copy().reset_index(drop=True)

    period_table["period"] = period_table["period"].apply(
        lambda p: _format_period_label(p, config.pandas_freq)
    )
    first_anchor_info = (
        f"{period_table.iloc[0]['period']} (obs={int(period_table.iloc[0]['obs_in_period'])}, "
        f"anchor_date={period_table.iloc[0]['date'].strftime('%Y-%m-%d')})"
    )

    period_table = _compute_log_returns(period_table)
    period_table["prev_period"] = period_table["period"].shift(1)
    period_table["prev_date"] = period_table["date"].shift(1)

    # Drop the initial base-anchor period row which has no preceding period price.
    returns_df = period_table.iloc[1:].copy().reset_index(drop=True)
    out_cols = (
        ["period", "prev_period", "date", "prev_date", "period_first_date", "obs_in_period"]
        + PRICE_COLS
        + RETURN_COLS
        + ["source_provenance"]
    )
    returns_df = returns_df[out_cols].copy()

    audit_info: dict[str, object] = {
        "frequency": config.name,
        "pandas_freq": config.pandas_freq,
        "total_periods_in_compiled": int(len(period_stats)),
        "complete_periods_used": int(len(period_table)),
        "valid_return_count": int(len(returns_df)),
        "first_period_anchor": first_anchor_info,
        "excluded_trailing_period": excluded_trailing_info,
        "excluded_trailing_count": 1 if trailing_incomplete else 0,
    }
    return returns_df, audit_info


def validate_return_dataset(
    name: str,
    df: pd.DataFrame,
    require_unit_session_gap: bool = False,
) -> None:
    """Assert schema, positivity, finiteness, ordering, and exact log-return identity."""
    assert not df.empty, f"{name}: return dataset must not be empty"
    assert pd.api.types.is_datetime64_any_dtype(df["date"]), f"{name}: date must be datetime"
    assert pd.api.types.is_datetime64_any_dtype(df["prev_date"]), f"{name}: prev_date must be datetime"
    assert df["date"].is_monotonic_increasing, f"{name}: dates must be sorted ascending"
    assert int(df["date"].duplicated().sum()) == 0, f"{name}: duplicate dates present"
    assert (df["date"] > df["prev_date"]).all(), f"{name}: date must strictly follow prev_date"
    assert int(df.isna().sum().sum()) == 0, f"{name}: unexpected null values"

    if require_unit_session_gap:
        assert (df["nse_session_gap"] == 1).all(), f"{name}: non-unit session gap in daily returns"
        assert ((df["nse_session_index"] - df["prev_nse_session_index"]) == 1).all()

    for price_col in PRICE_COLS:
        ret_col = f"{price_col}_log_return"
        assert (df[price_col] > 0).all(), f"{name}: non-positive price in {price_col}"
        assert np.isfinite(df[ret_col]).all(), f"{name}: non-finite values in {ret_col}"


def verify_log_return_identities(
    compiled_df: pd.DataFrame,
    daily_df: pd.DataFrame,
    period_dfs: dict[str, pd.DataFrame],
) -> None:
    """Cross-check every calculated log return directly against compiled prices."""
    price_lookup = compiled_df.set_index("date")[PRICE_COLS]

    datasets = {"daily": daily_df, **period_dfs}
    for name, rdf in datasets.items():
        curr_prices = price_lookup.loc[rdf["date"]].reset_index(drop=True)
        prev_prices = price_lookup.loc[rdf["prev_date"]].reset_index(drop=True)
        for col in PRICE_COLS:
            assert np.allclose(rdf[col].to_numpy(), curr_prices[col].to_numpy(), rtol=1e-12, atol=1e-12), (
                f"{name}: current price mismatch for {col}"
            )
            expected_ret = np.log(curr_prices[col].to_numpy() / prev_prices[col].to_numpy())
            actual_ret = rdf[f"{col}_log_return"].to_numpy()
            assert np.allclose(actual_ret, expected_ret, rtol=1e-12, atol=1e-12), (
                f"{name}: log return formula mismatch for {col}"
            )


def build_summary_report(
    compiled_df: pd.DataFrame,
    daily_df: pd.DataFrame,
    excluded_multigap_df: pd.DataFrame,
    period_results: dict[str, tuple[pd.DataFrame, dict[str, object]]],
) -> pd.DataFrame:
    """Create a per-frequency and per-variable audit summary DataFrame."""
    rows: list[dict[str, object]] = []
    compiled_count = int(len(compiled_df))
    first_anchor_excluded = 1
    multigap_excluded = int(len(excluded_multigap_df))

    for col in PRICE_COLS:
        ret_col = f"{col}_log_return"
        rows.append(
            {
                "frequency": "daily",
                "variable": col,
                "return_column": ret_col,
                "input_observation_count": compiled_count,
                "valid_return_count": int(len(daily_df)),
                "missing_or_excluded_count": first_anchor_excluded + multigap_excluded,
                "first_return_date": daily_df["date"].min().strftime("%Y-%m-%d"),
                "last_return_date": daily_df["date"].max().strftime("%Y-%m-%d"),
                "min_log_return": round(float(daily_df[ret_col].min()), 6),
                "max_log_return": round(float(daily_df[ret_col].max()), 6),
                "calculation_method": "ln(current_price / previous_price) where nse_session_gap == 1",
                "exclusions_and_notes": (
                    f"1 initial anchor row ({compiled_df['date'].min().strftime('%Y-%m-%d')}) + "
                    f"{multigap_excluded} multi-session intervals (nse_session_gap > 1) excluded"
                ),
            }
        )

    for cfg in PERIOD_CONFIGS:
        rdf, info = period_results[cfg.name]
        # Excluded periods = initial anchor (1) + any incomplete trailing period (0 or 1).
        excluded_period_count = 1 + int(info["excluded_trailing_count"])
        for col in PRICE_COLS:
            ret_col = f"{col}_log_return"
            rows.append(
                {
                    "frequency": cfg.name,
                    "variable": col,
                    "return_column": ret_col,
                    "input_observation_count": int(info["total_periods_in_compiled"]),
                    "valid_return_count": int(len(rdf)),
                    "missing_or_excluded_count": excluded_period_count,
                    "first_return_date": rdf["date"].min().strftime("%Y-%m-%d"),
                    "last_return_date": rdf["date"].max().strftime("%Y-%m-%d"),
                    "min_log_return": round(float(rdf[ret_col].min()), 6),
                    "max_log_return": round(float(rdf[ret_col].max()), 6),
                    "calculation_method": (
                        f"ln(period_end_price / prev_period_end_price) using pandas '{cfg.pandas_freq}' "
                        "last available observation"
                    ),
                    "exclusions_and_notes": (
                        f"Base anchor: {info['first_period_anchor']}; "
                        f"excluded trailing incomplete period: {info['excluded_trailing_period']}"
                    ),
                }
            )

    return pd.DataFrame(rows)


def run_return_pipeline(
    project_root: Path | None = None,
    output_root: Path | None = None,
) -> dict[str, object]:
    """Execute the full Day 3 Activity 1 return construction pipeline."""
    root = Path(project_root) if project_root is not None else get_project_root()
    out_root = Path(output_root) if output_root is not None else root

    compiled_path = root / COMPILED_REL_PATH
    compiled_df = load_compiled_prices(compiled_path)

    daily_df, excluded_multigap_df = build_daily_returns(compiled_df)
    validate_return_dataset("daily_returns", daily_df, require_unit_session_gap=True)
    assert len(daily_df) + len(excluded_multigap_df) + 1 == len(compiled_df), (
        "Daily returns + multi-gap exclusions + initial anchor must partition compiled rows"
    )

    period_results: dict[str, tuple[pd.DataFrame, dict[str, object]]] = {}
    period_dfs: dict[str, pd.DataFrame] = {}
    for cfg in PERIOD_CONFIGS:
        rdf, info = build_period_returns(compiled_df, cfg)
        validate_return_dataset(f"{cfg.name}_returns", rdf, require_unit_session_gap=False)
        period_results[cfg.name] = (rdf, info)
        period_dfs[cfg.name] = rdf

    verify_log_return_identities(compiled_df, daily_df, period_dfs)
    summary_df = build_summary_report(compiled_df, daily_df, excluded_multigap_df, period_results)

    processed_dir = out_root / "data" / "processed"
    quality_dir = out_root / "reports" / "data_quality"
    processed_dir.mkdir(parents=True, exist_ok=True)
    quality_dir.mkdir(parents=True, exist_ok=True)

    daily_df.to_csv(processed_dir / "daily_returns.csv", index=False)
    for cfg in PERIOD_CONFIGS:
        period_dfs[cfg.name].to_csv(processed_dir / cfg.output_filename, index=False)
    excluded_multigap_df.to_csv(quality_dir / "daily_excluded_multigap_intervals.csv", index=False)
    summary_df.to_csv(quality_dir / "return_construction_summary.csv", index=False)

    return {
        "compiled_rows": len(compiled_df),
        "daily_rows": len(daily_df),
        "excluded_multigap_rows": len(excluded_multigap_df),
        "period_audit": {name: info for name, (_, info) in period_results.items()},
        "summary_rows": len(summary_df),
    }


def main() -> None:
    """CLI entry point for building processed return datasets."""
    parser = argparse.ArgumentParser(
        description="Build daily, weekly, monthly, and annual log return datasets."
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help="Optional root directory for writing generated outputs (default: project root).",
    )
    args = parser.parse_args()
    summary = run_return_pipeline(output_root=args.output_root)
    print(f"Return construction pipeline complete: {summary}")


if __name__ == "__main__":
    main()
