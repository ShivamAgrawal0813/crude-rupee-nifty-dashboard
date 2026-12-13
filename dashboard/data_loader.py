"""Read-only data loader for validated compiled, return, and analysis CSVs."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import streamlit as st


def get_repo_root(start_path: Path | None = None) -> Path:
    """Locate repository root cleanly using relative parent discovery."""
    current = (start_path or Path(__file__)).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "data" / "processed" / "crude_rupee_nifty_compiled.csv").is_file():
            return candidate
    raise FileNotFoundError(
        "Could not find repository root containing 'data/processed/crude_rupee_nifty_compiled.csv'."
    )


def load_all_datasets_raw(root: Path | None = None) -> dict[str, pd.DataFrame]:
    """Load all validated datasets read-only from data/interim, data/processed, and reports/analysis."""
    base = get_repo_root(root)
    proc = base / "data" / "processed"
    interim = base / "data" / "interim"
    analysis = base / "reports" / "analysis"

    return {
        "compiled": pd.read_csv(proc / "crude_rupee_nifty_compiled.csv", parse_dates=["date"]),
        "nse_calendar": pd.read_csv(interim / "nse_session_calendar.csv", parse_dates=["date"]),
        "daily_returns": pd.read_csv(proc / "daily_returns.csv", parse_dates=["date", "prev_date"]),
        "weekly_returns": pd.read_csv(
            proc / "weekly_returns.csv",
            parse_dates=["date", "prev_date", "period_first_date"],
            dtype={"period": str, "prev_period": str},
        ),
        "monthly_returns": pd.read_csv(
            proc / "monthly_returns.csv",
            parse_dates=["date", "prev_date", "period_first_date"],
            dtype={"period": str, "prev_period": str},
        ),
        "annual_returns": pd.read_csv(
            proc / "annual_returns.csv",
            parse_dates=["date", "prev_date", "period_first_date"],
            dtype={"period": str, "prev_period": str},
        ),
        "corr_daily": pd.read_csv(analysis / "daily_correlation_matrix.csv", index_col=0),
        "corr_weekly": pd.read_csv(analysis / "weekly_correlation_matrix.csv", index_col=0),
        "corr_monthly": pd.read_csv(analysis / "monthly_correlation_matrix.csv", index_col=0),
        "corr_annual": pd.read_csv(analysis / "annual_correlation_matrix.csv", index_col=0),
        "corr_counts": pd.read_csv(analysis / "correlation_sample_counts.csv"),
        "rolling": pd.read_csv(
            analysis / "rolling_correlations.csv",
            parse_dates=["date", "win60_start_date", "win180_start_date"],
        ),
        "lead_lag": pd.read_csv(analysis / "lead_lag_correlations.csv"),
        "regime_comparison": pd.read_csv(analysis / "regime_comparison.csv"),
        "regression_results": pd.read_csv(analysis / "sensitivity_regression_results.csv"),
        "regression_diagnostics": pd.read_csv(analysis / "regression_diagnostics.csv"),
        "events": pd.read_csv(
            analysis / "verified_event_timeline.csv",
            parse_dates=["event_date", "publication_date"],
        ),
        "sources": pd.read_csv(analysis / "event_research_sources.csv"),
    }


@st.cache_data(show_spinner=False)
def load_dashboard_data() -> dict[str, pd.DataFrame]:
    """Cached wrapper around read-only dataset loading for responsive Streamlit interactions."""
    return load_all_datasets_raw()
