# app/ingest.py
# load and clean data

import pandas as pd
from pathlib import Path
from zipfile import ZipFile

DATE_COLS = [
    "(Arrival) Date In", "Date of Birth", "Date of S/N",
    "RHDV2 Vaccination Date", "Tuneup Date", "Grooming Date",
    "Date Out", "Date Returned", "Date Died"
]

CATEGORY_COLS = [
    "Sex", "Breed", "Coloring",
    "Out How Adopted RTO Died Sanctuary",  # no extra spaces variant
    "Partner Name"
]

# Support both common header variants for Outcome and Weight
RENAME = {
    "Out How Adopted RTO Died Sanctuary": "Outcome",
    "(Arrival) Date In": "date_in",
    "Date Out": "date_out",
    "Date of Birth": "dob",
    "Partner Name": "partner_name",
    "Weight\n kg": "Weight kg",  # sometimes appears with newline
}

# Fallback mapping for the spaced variant you might see in other files
ALT_OUTCOME_HEADER = "Out How  Adopted     RTO Died  Sanctuary"

def _read_csv_from_zip(zip_path: Path) -> pd.DataFrame:
    with ZipFile(zip_path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with zf.open(csv_name) as f:
            return pd.read_csv(f, low_memory=False)

def _read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)

def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    # First, handle the alternate outcome header if present
    if ALT_OUTCOME_HEADER in df.columns and "Out How Adopted RTO Died Sanctuary" not in df.columns:
        df = df.rename(columns={ALT_OUTCOME_HEADER: "Out How Adopted RTO Died Sanctuary"})
    # Then apply the standard rename map
    df = df.rename(columns=RENAME)
    # Parse dates
    for c in [RENAME.get(x, x) for x in DATE_COLS]:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df

def load_raw(path: str | Path) -> pd.DataFrame:
    """
    Load a CSV file OR a .zip that contains exactly one CSV.
    Examples:
      load_raw("rmhrr/data/raw/bunnydata_anon.zip")
      load_raw("rmhrr/data/raw/rabbits.csv")
    """
    path = Path(path)
    if str(path).lower().endswith(".zip"):
        df = _read_csv_from_zip(path)
    elif str(path).lower().endswith(".csv"):
        df = _read_csv(path)
    else:
        # Let pandas try reading (it can handle some zip cases), but normalize after
        df = pd.read_csv(path, low_memory=False)

    return _normalize_columns(df)
