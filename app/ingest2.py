# app/ingest.py
import pandas as pd
from pathlib import Path
from zipfile import ZipFile

DATE_COLS = [
    "(Arrival) Date In","Date Out","Date of Birth","Date of S/N",
    "RHDV2 Vaccination Date","Tuneup Date","Grooming Date",
    "Date Returned","Date Died"
]

RENAME = {
    "(Arrival) Date In": "date_in",
    "Date Out": "date_out",
    "Date of Birth": "dob",
    "Out How  Adopted     RTO Died  Sanctuary": "Outcome",
    "Partner Name": "partner_name",
    "Weight\n kg": "Weight kg",  # handles linebreak variant if present
}

def _read_csv_from_zip(zip_path: Path) -> pd.DataFrame:
    with ZipFile(zip_path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with zf.open(csv_name) as f:
            return pd.read_csv(f, low_memory=False)

def _read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)

def load_raw(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if str(path).lower().endswith(".zip"):
        df = _read_csv_from_zip(path)
    elif str(path).lower().endswith(".csv"):
        df = _read_csv(path)
    else:
        # Pandas can read zip directly if it contains one CSV
        df = pd.read_csv(path, compression="zip", low_memory=False)

    # normalize columns
    df = df.rename(columns=RENAME)
    for col in [RENAME.get(x, x) for x in DATE_COLS]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df
