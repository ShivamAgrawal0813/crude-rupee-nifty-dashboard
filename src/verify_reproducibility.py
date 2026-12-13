"""Automated reproducibility and acceptance test suite for Day 2, Day 3, and Day 4 pipelines."""

from __future__ import annotations

import tempfile
from pathlib import Path
import numpy as np
import pandas as pd

from src.analyse_returns import run_analysis_pipeline
from src.build_dataset import run_pipeline
from src.build_returns import run_return_pipeline
from src.load_raw import STUDY_END, STUDY_START, get_project_root


EXPECTED_OUTPUT_FILES = [
    "data/interim/cleaned_brent.csv",
    "data/interim/cleaned_usdinr.csv",
    "data/interim/cleaned_nifty50.csv",
    "data/interim/cleaned_nifty500.csv",
    "data/interim/matched_price_dataset.csv",
    "data/interim/nse_session_calendar.csv",
    "data/interim/matched_price_dataset_with_session_index.csv",
    "data/processed/crude_rupee_nifty_compiled.csv",
    "reports/data_quality/consolidation_summary.csv",
    "reports/data_quality/matched_dataset_session_gaps.csv",
    "reports/data_quality/activity_4_final_validation.csv",
]

EXPECTED_RETURN_FILES = [
    "data/processed/daily_returns.csv",
    "data/processed/weekly_returns.csv",
    "data/processed/monthly_returns.csv",
    "data/processed/annual_returns.csv",
    "reports/data_quality/daily_excluded_multigap_intervals.csv",
    "reports/data_quality/return_construction_summary.csv",
]

EXPECTED_ANALYSIS_FILES = [
    "reports/analysis/daily_correlation_matrix.csv",
    "reports/analysis/weekly_correlation_matrix.csv",
    "reports/analysis/monthly_correlation_matrix.csv",
    "reports/analysis/annual_correlation_matrix.csv",
    "reports/analysis/correlation_sample_counts.csv",
    "reports/analysis/rolling_correlations.csv",
    "reports/analysis/lead_lag_correlations.csv",
    "reports/analysis/regime_classification.csv",
    "reports/analysis/regime_comparison.csv",
    "reports/analysis/sensitivity_regression_results.csv",
    "reports/analysis/regression_diagnostics.csv",
]

EXPECTED_RAW_FILES = [
    "data/raw/RBRTEd.xls",
    "data/raw/BankWise.xls",
    "data/raw/Reference Rates.csv",
    "data/raw/nifty50",
    "data/raw/nifty500",
]


def verify_reproducibility() -> None:
    """Rebuild into a clean temp directory and verify exact equality and acceptance criteria."""
    root = get_project_root()

    # 1. Verify raw inputs exist
    for rel in EXPECTED_RAW_FILES:
        assert (root / rel).exists(), f"Missing required raw path: {rel}"

    # 2. Verify all expected outputs exist in workspace
    all_expected = EXPECTED_OUTPUT_FILES + EXPECTED_RETURN_FILES + EXPECTED_ANALYSIS_FILES
    for rel in all_expected:
        assert (root / rel).exists(), f"Missing workspace output: {rel}"

    # 3. Clean-room reproducibility run in temp directory
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        run_pipeline(project_root=root, output_root=tmp_path)
        run_return_pipeline(project_root=tmp_path, output_root=tmp_path)
        run_analysis_pipeline(project_root=tmp_path, output_root=tmp_path)

        for rel in all_expected:
            df_live = pd.read_csv(root / rel, dtype={"period": str, "prev_period": str})
            df_repro = pd.read_csv(tmp_path / rel, dtype={"period": str, "prev_period": str})
            pd.testing.assert_frame_equal(df_live, df_repro, check_exact=False, rtol=1e-12, atol=1e-12)

    # 4. Validate compiled dataset acceptance assertions
    compiled = pd.read_csv(root / "data/processed/crude_rupee_nifty_compiled.csv", parse_dates=["date"])
    nse_cal = pd.read_csv(root / "data/interim/nse_session_calendar.csv", parse_dates=["date"])

    assert len(compiled) == 2367, f"Expected 2367 compiled rows, got {len(compiled)}"
    assert len(nse_cal) == 2477, f"Expected 2477 NSE sessions, got {len(nse_cal)}"
    assert list(compiled.columns) == [
        "date",
        "brent_usd",
        "usdinr",
        "brent_inr",
        "nifty50_tri",
        "nifty500_tri",
        "source_provenance",
        "nse_session_index",
    ]
    assert int(compiled.isna().sum().sum()) == 0
    assert int(compiled["date"].duplicated().sum()) == 0
    assert compiled["date"].is_monotonic_increasing
    assert (compiled["date"] >= STUDY_START).all() and (compiled["date"] <= STUDY_END).all()
    assert compiled["date"].min() == pd.Timestamp("2016-04-04")
    assert compiled["date"].max() == pd.Timestamp("2026-03-30")
    assert np.allclose(compiled["brent_inr"], compiled["brent_usd"] * compiled["usdinr"], rtol=1e-12, atol=1e-12)
    assert compiled["source_provenance"].value_counts().to_dict() == {"RBI": 1476, "FBIL": 891}

    # Verify session index maps 1:1 to calendar
    mapped = compiled.merge(nse_cal, on="date", how="left", suffixes=("_c", "_cal"))
    assert (mapped["nse_session_index_c"] == mapped["nse_session_index_cal"]).all()

    # 5. Validate return outputs (Day 3 Activity 1 + Y-MAR annual adjustment)
    daily_ret = pd.read_csv(root / "data/processed/daily_returns.csv", parse_dates=["date", "prev_date"])
    weekly_ret = pd.read_csv(root / "data/processed/weekly_returns.csv", parse_dates=["date", "prev_date"])
    monthly_ret = pd.read_csv(root / "data/processed/monthly_returns.csv", parse_dates=["date", "prev_date"])
    annual_ret = pd.read_csv(
        root / "data/processed/annual_returns.csv",
        parse_dates=["date", "prev_date"],
        dtype={"period": str, "prev_period": str},
    )
    assert len(daily_ret) == 2265 and (daily_ret["nse_session_gap"] == 1).all()
    assert len(weekly_ret) == 520 and weekly_ret["date"].max() == pd.Timestamp("2026-03-27")
    assert len(monthly_ret) == 119 and monthly_ret["date"].max() == pd.Timestamp("2026-03-30")
    assert len(annual_ret) == 9
    assert annual_ret["period"].tolist() == [f"FY {y}-{str(y + 1)[-2:]}" for y in range(2017, 2026)]
    assert annual_ret["prev_period"].iloc[0] == "FY 2016-17"
    assert annual_ret["prev_date"].iloc[0] == pd.Timestamp("2017-03-31")
    assert annual_ret["date"].iloc[0] == pd.Timestamp("2018-03-28")
    assert annual_ret["date"].iloc[-1] == pd.Timestamp("2026-03-30")

    # 6. Validate Day 4 session-continuous rolling correlation invariants
    roll_df = pd.read_csv(
        root / "reports/analysis/rolling_correlations.csv",
        parse_dates=["date", "win60_start_date", "win180_start_date"],
        dtype={
            "win60_start_nse_session_index": "Int64",
            "win60_nse_session_span": "Int64",
            "win180_start_nse_session_index": "Int64",
            "win180_nse_session_span": "Int64",
        },
    )
    assert len(roll_df) == 2477
    assert int(roll_df["win60_is_valid"].sum()) == 72
    assert int(roll_df["win180_is_valid"].sum()) == 0
    assert (roll_df.loc[roll_df["win60_is_valid"], "win60_nse_session_span"] == 60).all()

    ll_df = pd.read_csv(root / "reports/analysis/lead_lag_correlations.csv")
    reg_df = pd.read_csv(root / "reports/analysis/sensitivity_regression_results.csv")
    assert len(ll_df) == 246
    assert int(ll_df[(ll_df["pair_name"] == "brent_usd_vs_nifty50") & (ll_df["lag_k"] == 0)]["n_pairs"].iloc[0]) == 2265
    assert int(ll_df[(ll_df["pair_name"] == "brent_usd_vs_nifty50") & (ll_df["lag_k"] == 1)]["n_pairs"].iloc[0]) == 2164
    assert int(ll_df[(ll_df["pair_name"] == "brent_usd_vs_nifty50") & (ll_df["lag_k"] == 20)]["n_pairs"].iloc[0]) == 2056
    assert (reg_df["n_obs"] == 2265).all() and len(reg_df["model_id"].unique()) == 6

    # 7. Verify documentation references existing files
    for doc_rel in [
        "README.md",
        "docs/data_consolidation_methodology.md",
        "docs/return_construction_methodology.md",
        "docs/analysis_methodology.md",
        "docs/data_dictionary.md",
    ]:
        assert (root / doc_rel).exists(), f"Missing documentation file: {doc_rel}"

    print(
        f"ALL ACCEPTANCE & CLEAN-ROOM REPRODUCIBILITY CHECKS PASSED "
        f"({len(all_expected)}/{len(all_expected)} CSVs matched identically)."
    )


if __name__ == "__main__":
    verify_reproducibility()
