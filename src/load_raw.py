"""Reusable raw-data discovery and source-specific readers.

All functions treat ``data/raw/`` strictly as read-only and parse dates and
numeric values explicitly according to each provider's native format.
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd


STUDY_START = pd.Timestamp("2016-04-01")
STUDY_END = pd.Timestamp("2026-03-31")

EXPECTED_FBIL_CURRENCIES = {
    "INR / 1 USD",
    "INR / 1 GBP",
    "INR / 1 EUR",
    "INR / 100 JPY",
}


def get_project_root(start_path: Path | None = None) -> Path:
    """Locate the repository root by walking up until ``data/raw`` is found."""
    current = (start_path or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "data" / "raw").is_dir():
            return candidate
    raise FileNotFoundError("Could not locate project root containing 'data/raw'.")


def normalize_currency_pair(series: pd.Series) -> pd.Series:
    """Trim whitespace and standardize spacing around '/' in FBIL currency labels."""
    return series.astype(str).str.strip().str.replace(r"\s*/\s*", " / ", regex=True)


def load_brent_raw(raw_dir: Path) -> pd.DataFrame:
    """Load EIA Europe Brent Spot Price FOB (USD/barrel) from ``RBRTEd.xls``."""
    path = raw_dir / "RBRTEd.xls"
    df = pd.read_excel(path, sheet_name="Data 1", skiprows=2, engine="xlrd")
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(df["Date"], errors="coerce"),
            "brent_usd": pd.to_numeric(
                df["Europe Brent Spot Price FOB (Dollars per Barrel)"], errors="coerce"
            ),
            "source_provenance": "EIA RBRTEd.xls",
        }
    )
    _assert_raw_integrity("Brent (EIA)", out, "brent_usd")
    return out


def load_rbi_raw(raw_dir: Path) -> pd.DataFrame:
    """Load RBI USD/INR reference rates from HTML-formatted ``BankWise.xls``."""
    path = raw_dir / "BankWise.xls"
    tables = pd.read_html(path, flavor="lxml", header=0)
    if len(tables) != 1:
        raise ValueError(f"Expected 1 HTML table in {path.name}, found {len(tables)}")
    df = tables[0]
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(
                df["Date"].astype(str).str.strip(), format="%d/%m/%Y", errors="coerce"
            ),
            "usdinr": pd.to_numeric(df["USD (INR / 1 USD)"], errors="coerce"),
            "source_provenance": "RBI",
        }
    )
    _assert_raw_integrity("USD/INR (RBI)", out, "usdinr")
    return out


def load_fbil_all_raw(raw_dir: Path) -> pd.DataFrame:
    """Load all currencies from FBIL ``Reference Rates.csv`` with normalized labels."""
    path = raw_dir / "Reference Rates.csv"
    df = pd.read_csv(path, skiprows=2)
    df["parsed_date"] = pd.to_datetime(
        df["Date"].astype(str).str.strip(), format="%d %b %Y", errors="coerce"
    )
    df["normalized_currency"] = normalize_currency_pair(df["Currency Pairs"])
    df["rate_numeric"] = pd.to_numeric(df["Rate"], errors="coerce")

    assert set(df["normalized_currency"].unique()) == EXPECTED_FBIL_CURRENCIES, (
        "Unexpected currency pairs in FBIL Reference Rates.csv"
    )
    assert int(df["parsed_date"].isna().sum()) == 0, "FBIL contains unparsed dates"
    assert int(df["rate_numeric"].isna().sum()) == 0, "FBIL contains invalid/missing rates"
    assert (df["rate_numeric"] > 0).all(), "FBIL contains non-positive rates"
    assert int(df.duplicated(subset=["parsed_date", "normalized_currency"]).sum()) == 0, (
        "FBIL contains duplicate (date, normalized_currency) pairs"
    )
    return df


def load_fbil_raw(raw_dir: Path, currency_pair: str = "INR / 1 USD") -> pd.DataFrame:
    """Load and filter FBIL reference rates to a single normalized currency pair."""
    df_all = load_fbil_all_raw(raw_dir)
    sub = df_all[df_all["normalized_currency"] == currency_pair].copy()
    out = pd.DataFrame(
        {
            "date": sub["parsed_date"],
            "usdinr": sub["rate_numeric"],
            "source_provenance": "FBIL",
        }
    ).reset_index(drop=True)
    _assert_raw_integrity(f"FBIL ({currency_pair})", out, "usdinr")
    return out


def load_nse_raw(
    folder: Path,
    expected_index: str,
    value_col_out: str,
    include_ntri: bool = False,
) -> pd.DataFrame:
    """Load yearly NSE Historical TR CSV files using Total Returns Index (TRI)."""
    csv_files = sorted(folder.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {folder}")

    frames: list[pd.DataFrame] = []
    for csv_path in csv_files:
        part = pd.read_csv(csv_path)
        assert part["IndexName"].eq(expected_index).all(), (
            f"Unexpected IndexName in {csv_path.name}"
        )
        data = {
            "date": pd.to_datetime(
                part["Date"].astype(str).str.strip(), format="%d %b %Y", errors="coerce"
            ),
            value_col_out: pd.to_numeric(part["Total Returns Index"], errors="coerce"),
            "source_provenance": csv_path.name,
        }
        if include_ntri:
            data["ntri"] = pd.to_numeric(part["Net Total Return Index"], errors="coerce")
        frames.append(pd.DataFrame(data))

    out = pd.concat(frames, ignore_index=True)
    _assert_raw_integrity(expected_index, out, value_col_out)
    if include_ntri:
        assert int(out["ntri"].isna().sum()) == 0, f"{expected_index}: invalid NTRI values"
        assert (out[value_col_out] >= out["ntri"]).all(), f"{expected_index}: found TRI < NTRI"
    return out


def _assert_raw_integrity(name: str, df: pd.DataFrame, value_col: str) -> None:
    """Verify basic parsing integrity immediately after reading raw source data."""
    assert not df.empty, f"{name}: loaded empty DataFrame"
    assert int(df["date"].isna().sum()) == 0, f"{name}: unparsed/missing dates"
    assert int(df[value_col].isna().sum()) == 0, f"{name}: missing/non-numeric values"
    assert int(df["date"].duplicated().sum()) == 0, f"{name}: duplicate dates in raw source"
    assert (df[value_col] > 0).all(), f"{name}: non-positive values in raw source"
