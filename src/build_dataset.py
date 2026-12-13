"""Production pipeline to clean raw sources and build the compiled price dataset.

Reproduces all interim datasets in ``data/interim/``, the final compiled
dataset in ``data/processed/crude_rupee_nifty_compiled.csv``, and consolidation
diagnostics in ``reports/data_quality/`` strictly from ``data/raw/``.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import pandas as pd

from src.load_raw import (
    STUDY_END,
    STUDY_START,
    get_project_root,
    load_brent_raw,
    load_fbil_raw,
    load_nse_raw,
    load_rbi_raw,
)


def clean_source_dataframe(
    name: str,
    df: pd.DataFrame,
    value_col: str,
    study_start: pd.Timestamp = STUDY_START,
    study_end: pd.Timestamp = STUDY_END,
) -> pd.DataFrame:
    """Sort ascending, filter to the study period, and validate one source DataFrame."""
    cleaned = df[["date", value_col, "source_provenance"]].copy()
    cleaned = (
        cleaned[(cleaned["date"] >= study_start) & (cleaned["date"] <= study_end)]
        .sort_values("date")
        .reset_index(drop=True)
    )

    assert not cleaned.empty, f"{name}: empty after study-period filter"
    assert pd.api.types.is_datetime64_any_dtype(cleaned["date"])
    assert pd.api.types.is_numeric_dtype(cleaned[value_col])
    assert cleaned["date"].is_monotonic_increasing, f"{name}: not sorted ascending"
    assert int(cleaned["date"].duplicated().sum()) == 0, f"{name}: duplicate dates"
    assert int(cleaned.isna().sum().sum()) == 0, f"{name}: null values present"
    assert (cleaned[value_col] > 0).all(), f"{name}: non-positive values present"
    return cleaned


def construct_usdinr_series(
    cleaned_rbi: pd.DataFrame,
    cleaned_fbil: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Combine RBI (primary) and FBIL (bridge for RBI gaps) without modifying RBI rates."""
    overlap = pd.merge(
        cleaned_rbi[["date", "usdinr"]].rename(columns={"usdinr": "rbi_rate"}),
        cleaned_fbil[["date", "usdinr"]].rename(columns={"usdinr": "fbil_rate"}),
        on="date",
        how="inner",
    )
    disagreements = int((overlap["rbi_rate"] != overlap["fbil_rate"]).sum())
    assert disagreements == 0, f"Found {disagreements} RBI vs FBIL rate discrepancies"

    rbi_dates = set(cleaned_rbi["date"])
    fbil_bridge = cleaned_fbil[~cleaned_fbil["date"].isin(rbi_dates)].copy()

    combined = (
        pd.concat([cleaned_rbi, fbil_bridge], ignore_index=True)
        .sort_values("date")
        .reset_index(drop=True)
    )

    assert int(combined["date"].duplicated().sum()) == 0
    assert combined["date"].is_monotonic_increasing
    assert (combined["usdinr"] > 0).all()

    # Confirm no RBI observation was altered or replaced
    rbi_check = pd.merge(
        cleaned_rbi,
        combined[combined["source_provenance"] == "RBI"],
        on="date",
        how="outer",
        suffixes=("_orig", "_final"),
    )
    assert len(rbi_check) == len(cleaned_rbi)
    assert (rbi_check["usdinr_orig"] == rbi_check["usdinr_final"]).all()

    metrics = {
        "rbi_observations": len(cleaned_rbi),
        "fbil_observations": len(cleaned_fbil),
        "overlapping_dates": len(overlap),
        "overlapping_disagreements": disagreements,
        "fbil_bridge_rows": len(fbil_bridge),
        "final_unique_dates": len(combined),
    }
    return combined, metrics


def build_matched_price_dataset(
    cleaned_brent: pd.DataFrame,
    cleaned_usdinr: pd.DataFrame,
    cleaned_nifty50: pd.DataFrame,
    cleaned_nifty500: pd.DataFrame,
) -> pd.DataFrame:
    """Build strict four-way inner-joined dataset and compute derived brent_inr."""
    matched = (
        cleaned_brent[["date", "brent_usd"]]
        .merge(cleaned_usdinr[["date", "usdinr", "source_provenance"]], on="date", how="inner")
        .merge(cleaned_nifty50[["date", "nifty50_tri"]], on="date", how="inner")
        .merge(cleaned_nifty500[["date", "nifty500_tri"]], on="date", how="inner")
        .sort_values("date")
        .reset_index(drop=True)
    )
    matched["brent_inr"] = matched["brent_usd"] * matched["usdinr"]
    matched = matched[
        ["date", "brent_usd", "usdinr", "brent_inr", "nifty50_tri", "nifty500_tri", "source_provenance"]
    ]

    assert int(matched["date"].duplicated().sum()) == 0
    assert int(matched.isna().sum().sum()) == 0
    assert matched["date"].is_monotonic_increasing
    assert (matched["date"] >= STUDY_START).all() and (matched["date"] <= STUDY_END).all()
    for col in ["brent_usd", "usdinr", "brent_inr", "nifty50_tri", "nifty500_tri"]:
        assert (matched[col] > 0).all(), f"Non-positive values in {col}"
    assert np.allclose(
        matched["brent_inr"], matched["brent_usd"] * matched["usdinr"], rtol=1e-12, atol=1e-12
    )
    return matched


def build_nse_session_calendar(
    cleaned_nifty50: pd.DataFrame,
    cleaned_nifty500: pd.DataFrame,
) -> pd.DataFrame:
    """Build zero-based sequential NSE trading-session calendar from actual Nifty dates."""
    assert set(cleaned_nifty50["date"]) == set(cleaned_nifty500["date"]), (
        "Nifty 50 and Nifty 500 dates must match identically"
    )
    cal = pd.DataFrame({"date": cleaned_nifty50["date"].sort_values().reset_index(drop=True)})
    cal["nse_session_index"] = np.arange(len(cal), dtype=int)
    assert int(cal["date"].duplicated().sum()) == 0
    return cal


def attach_session_index_and_gaps(
    matched_df: pd.DataFrame,
    nse_calendar_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Attach nse_session_index to matched prices and compute session-gap diagnostics."""
    matched_with_session = matched_df.merge(
        nse_calendar_df, on="date", how="left", validate="one_to_one"
    )
    assert int(matched_with_session["nse_session_index"].isna().sum()) == 0
    matched_with_session["nse_session_index"] = matched_with_session["nse_session_index"].astype(int)

    intervals = pd.DataFrame(
        {
            "previous_matched_date": matched_with_session["date"].shift(1),
            "current_matched_date": matched_with_session["date"],
            "previous_nse_session_index": matched_with_session["nse_session_index"].shift(1),
            "current_nse_session_index": matched_with_session["nse_session_index"],
        }
    ).iloc[1:].copy()

    intervals["previous_nse_session_index"] = intervals["previous_nse_session_index"].astype(int)
    intervals["current_nse_session_index"] = intervals["current_nse_session_index"].astype(int)
    intervals["nse_session_gap"] = (
        intervals["current_nse_session_index"] - intervals["previous_nse_session_index"]
    )
    intervals["missing_nse_sessions"] = intervals["nse_session_gap"] - 1
    assert (intervals["nse_session_gap"] >= 1).all()

    session_gaps = intervals[intervals["nse_session_gap"] > 1].copy().reset_index(drop=True)
    return matched_with_session, intervals, session_gaps


def build_consolidation_summary(
    cleaned_brent: pd.DataFrame,
    cleaned_usdinr: pd.DataFrame,
    cleaned_nifty50: pd.DataFrame,
    cleaned_nifty500: pd.DataFrame,
    matched_df: pd.DataFrame,
) -> pd.DataFrame:
    """Create dataset-level comparison metrics before and after inner-join matching."""
    matched_dates = set(matched_df["date"])

    def _row(name: str, df: pd.DataFrame, col: str) -> dict:
        return {
            "dataset_name": name,
            "value_column": col,
            "observation_count": len(df),
            "min_date": df["date"].min().date().isoformat(),
            "max_date": df["date"].max().date().isoformat(),
            "missing_values": int(df[["date", col, "source_provenance"]].isna().sum().sum()),
            "duplicate_dates": int(df["date"].duplicated().sum()),
            "min_value": round(float(df[col].min()), 4),
            "max_value": round(float(df[col].max()), 4),
            "dates_excluded_by_inner_join": len(set(df["date"]) - matched_dates),
        }

    return pd.DataFrame(
        [
            _row("cleaned_brent", cleaned_brent, "brent_usd"),
            _row("cleaned_usdinr", cleaned_usdinr, "usdinr"),
            _row("cleaned_nifty50", cleaned_nifty50, "nifty50_tri"),
            _row("cleaned_nifty500", cleaned_nifty500, "nifty500_tri"),
            _row("matched_price_dataset (brent_usd)", matched_df, "brent_usd"),
            _row("matched_price_dataset (usdinr)", matched_df, "usdinr"),
            _row("matched_price_dataset (brent_inr)", matched_df, "brent_inr"),
            _row("matched_price_dataset (nifty50_tri)", matched_df, "nifty50_tri"),
            _row("matched_price_dataset (nifty500_tri)", matched_df, "nifty500_tri"),
        ]
    )


def build_validation_report(
    cleaned_brent: pd.DataFrame,
    cleaned_usdinr: pd.DataFrame,
    cleaned_nifty50: pd.DataFrame,
    cleaned_nifty500: pd.DataFrame,
    matched_df: pd.DataFrame,
    nse_calendar_df: pd.DataFrame,
    matched_with_session: pd.DataFrame,
    consolidation_summary: pd.DataFrame,
    session_gaps: pd.DataFrame,
    fx_metrics: dict[str, int],
) -> pd.DataFrame:
    """Assemble final programmatic validation summary table."""
    specs = [
        ("cleaned_brent.csv", cleaned_brent, f"{len(cleaned_brent):,} Brent USD/bbl rows (EIA RBRTEd.xls)"),
        (
            "cleaned_usdinr.csv",
            cleaned_usdinr,
            f"{len(cleaned_usdinr):,} FX rows ({fx_metrics['rbi_observations']:,} RBI + {fx_metrics['fbil_bridge_rows']:,} FBIL bridge)",
        ),
        ("cleaned_nifty50.csv", cleaned_nifty50, f"{len(cleaned_nifty50):,} NSE trading sessions (10 yearly TRI CSVs)"),
        ("cleaned_nifty500.csv", cleaned_nifty500, f"{len(cleaned_nifty500):,} NSE trading sessions (10 yearly TRI CSVs)"),
        ("matched_price_dataset.csv", matched_df, "Strict 4-way inner join with derived brent_inr"),
        ("nse_session_calendar.csv", nse_calendar_df, f"Sequential NSE session index 0..{len(nse_calendar_df) - 1}"),
        (
            "matched_price_dataset_with_session_index.csv",
            matched_with_session,
            "Matched prices mapped to NSE session index",
        ),
        (
            "crude_rupee_nifty_compiled.csv",
            matched_with_session,
            "Final analysis-ready compiled price dataset in data/processed/",
        ),
    ]
    rows = [
        {
            "dataset_name": name,
            "row_count": len(df),
            "min_date": df["date"].min().date().isoformat(),
            "max_date": df["date"].max().date().isoformat(),
            "missing_values": int(df.isna().sum().sum()),
            "duplicate_dates": int(df["date"].duplicated().sum()),
            "validation_status": "PASS",
            "notes": note,
        }
        for name, df, note in specs
    ]

    gap_counts = session_gaps["nse_session_gap"].value_counts().sort_index().to_dict()
    gap_desc = ", ".join(f"{cnt} gap={g}" for g, cnt in gap_counts.items())
    rows.extend(
        [
            {
                "dataset_name": "consolidation_summary.csv",
                "row_count": len(consolidation_summary),
                "min_date": str(consolidation_summary["min_date"].min()),
                "max_date": str(consolidation_summary["max_date"].max()),
                "missing_values": int(consolidation_summary.isna().sum().sum()),
                "duplicate_dates": 0,
                "validation_status": "PASS",
                "notes": f"{len(consolidation_summary)} summary rows covering cleaned sources and matched dataset columns",
            },
            {
                "dataset_name": "matched_dataset_session_gaps.csv",
                "row_count": len(session_gaps),
                "min_date": session_gaps["previous_matched_date"].min().date().isoformat(),
                "max_date": session_gaps["current_matched_date"].max().date().isoformat(),
                "missing_values": int(session_gaps.isna().sum().sum()),
                "duplicate_dates": int(session_gaps["current_matched_date"].duplicated().sum()),
                "validation_status": "PASS",
                "notes": f"{len(session_gaps)} intervals with nse_session_gap > 1 ({gap_desc}; {int(session_gaps['missing_nse_sessions'].sum())} interior missing NSE sessions)",
            },
        ]
    )
    return pd.DataFrame(rows)


def run_pipeline(
    project_root: Path | None = None,
    output_root: Path | None = None,
) -> dict[str, object]:
    """Execute the full raw-to-compiled consolidation pipeline without modifying raw data."""
    root = get_project_root(project_root)
    out_base = (output_root or root).resolve()

    raw_dir = root / "data" / "raw"
    interim_dir = out_base / "data" / "interim"
    processed_dir = out_base / "data" / "processed"
    report_dir = out_base / "reports" / "data_quality"

    interim_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load raw sources
    brent_raw = load_brent_raw(raw_dir)
    rbi_raw = load_rbi_raw(raw_dir)
    fbil_raw = load_fbil_raw(raw_dir)
    n50_raw = load_nse_raw(raw_dir / "nifty50", "NIFTY 50", "nifty50_tri")
    n500_raw = load_nse_raw(raw_dir / "nifty500", "NIFTY 500", "nifty500_tri")

    # 2. Clean individual sources
    cleaned_brent = clean_source_dataframe("Brent USD", brent_raw, "brent_usd")
    cleaned_rbi = clean_source_dataframe("RBI USD/INR", rbi_raw, "usdinr")
    cleaned_fbil = clean_source_dataframe("FBIL USD/INR", fbil_raw, "usdinr")
    cleaned_nifty50 = clean_source_dataframe("Nifty 50 TRI", n50_raw, "nifty50_tri")
    cleaned_nifty500 = clean_source_dataframe("Nifty 500 TRI", n500_raw, "nifty500_tri")

    # 3. Construct consolidated USD/INR series (RBI primary + FBIL bridge)
    cleaned_usdinr, fx_metrics = construct_usdinr_series(cleaned_rbi, cleaned_fbil)

    # 4. Build strict inner-joined dataset and NSE session calendar
    matched_df = build_matched_price_dataset(
        cleaned_brent, cleaned_usdinr, cleaned_nifty50, cleaned_nifty500
    )
    nse_calendar_df = build_nse_session_calendar(cleaned_nifty50, cleaned_nifty500)
    matched_with_session, intervals_df, session_gaps = attach_session_index_and_gaps(
        matched_df, nse_calendar_df
    )

    # 5. Build consolidation & final validation reports
    consolidation_summary = build_consolidation_summary(
        cleaned_brent, cleaned_usdinr, cleaned_nifty50, cleaned_nifty500, matched_df
    )
    validation_report = build_validation_report(
        cleaned_brent,
        cleaned_usdinr,
        cleaned_nifty50,
        cleaned_nifty500,
        matched_df,
        nse_calendar_df,
        matched_with_session,
        consolidation_summary,
        session_gaps,
        fx_metrics,
    )

    # 6. Export interim, processed, and report CSVs
    exports: list[tuple[Path, pd.DataFrame]] = [
        (interim_dir / "cleaned_brent.csv", cleaned_brent),
        (interim_dir / "cleaned_usdinr.csv", cleaned_usdinr),
        (interim_dir / "cleaned_nifty50.csv", cleaned_nifty50),
        (interim_dir / "cleaned_nifty500.csv", cleaned_nifty500),
        (interim_dir / "matched_price_dataset.csv", matched_df),
        (interim_dir / "nse_session_calendar.csv", nse_calendar_df),
        (interim_dir / "matched_price_dataset_with_session_index.csv", matched_with_session),
        (processed_dir / "crude_rupee_nifty_compiled.csv", matched_with_session),
        (report_dir / "consolidation_summary.csv", consolidation_summary),
        (report_dir / "matched_dataset_session_gaps.csv", session_gaps),
        (report_dir / "activity_4_final_validation.csv", validation_report),
    ]
    for path, frame in exports:
        frame.to_csv(path, index=False, date_format="%Y-%m-%d")

    return {
        "cleaned_brent": cleaned_brent,
        "cleaned_usdinr": cleaned_usdinr,
        "cleaned_nifty50": cleaned_nifty50,
        "cleaned_nifty500": cleaned_nifty500,
        "matched_df": matched_df,
        "nse_calendar_df": nse_calendar_df,
        "matched_with_session": matched_with_session,
        "intervals_df": intervals_df,
        "session_gaps": session_gaps,
        "consolidation_summary": consolidation_summary,
        "validation_report": validation_report,
        "fx_metrics": fx_metrics,
        "output_paths": [path for path, _ in exports],
    }


def main() -> None:
    """CLI entrypoint for reproducing the consolidated dataset from raw sources."""
    parser = argparse.ArgumentParser(description="Build consolidated price dataset from raw files.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional output base directory (defaults to project root).",
    )
    args = parser.parse_args()
    result = run_pipeline(output_root=args.output_dir)

    matched = result["matched_with_session"]
    nse_cal = result["nse_calendar_df"]
    gaps = result["session_gaps"]
    print(f"Pipeline completed successfully. Generated {len(result['output_paths'])} files.")
    print(f"  NSE sessions : {len(nse_cal)} ({nse_cal['date'].min().date()} to {nse_cal['date'].max().date()})")
    print(f"  Matched rows : {len(matched)} ({matched['date'].min().date()} to {matched['date'].max().date()})")
    print(f"  Missing NSE  : {len(nse_cal) - len(matched)} sessions ({len(gaps)} interior intervals with gap > 1)")


if __name__ == "__main__":
    main()
