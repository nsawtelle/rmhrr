# app/ingest.py
# load and clean data

import pandas as pd
from pathlib import Path


DATE_COLS = [
"(Arrival) Date In", "Date of Birth", "Date of S/N",
"RHDV2 Vaccination Date", "Tuneup Date", "Grooming Date",
"Date Out", "Date Returned", "Date Died"
]


CATEGORY_COLS = ["Sex", "Breed", "Coloring", "Out How Adopted RTO Died Sanctuary", "Partner Name"]


RENAME = {
"Out How Adopted RTO Died Sanctuary": "Outcome",
"(Arrival) Date In": "date_in",
"Date Out": "date_out",
"Date of Birth": "dob",
"Partner Name": "partner_name",
}




def load_raw(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.rename(columns=RENAME)
    for c in [RENAME.get(x, x) for x in DATE_COLS]:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df