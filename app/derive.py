# app/derive.py
# derived fields

import numpy as np
import pandas as pd  # <-- needed for pd.cut

EASTER_MONTHS = {3, 4}  # Mar/Apr window

def derive(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # Length of stay (days)
    if {"date_out", "date_in"}.issubset(df.columns):
        df["los_days"] = (df["date_out"] - df["date_in"]).dt.days
    else:
        df["los_days"] = pd.NA

    # Age at intake and outcome (years)
    for col, new in [("date_in", "age_at_intake"), ("date_out", "age_at_outcome")]:
        if {"dob", col}.issubset(df.columns):
            df[new] = (df[col] - df["dob"]).dt.days.div(365.25)
        else:
            df[new] = pd.NA

    # Bonded flag
    if "partner_name" in df.columns:
        df["bonded"] = df["partner_name"].notna() & (df["partner_name"].astype(str).str.len() > 0)
    else:
        df["bonded"] = False

    # Seasonality
    if "date_in" in df.columns:
        df["month"] = df["date_in"].dt.month
        df["year"] = df["date_in"].dt.year
        df["is_easter_window"] = df["month"].isin(EASTER_MONTHS)
    else:
        df["month"] = pd.NA
        df["year"] = pd.NA
        df["is_easter_window"] = False

    # Buckets
    bins = [-np.inf, 1, 3, 6, 10, np.inf]
    labels = ["<1y", "1–3y", "3–6y", "6–10y", ">10y"]
    if "age_at_intake" in df.columns:
        df["age_band"] = pd.cut(df["age_at_intake"], bins=bins, labels=labels)

    wbins = [-np.inf, 1.5, 2.5, 3.5, 4.5, np.inf]
    wlabels = ["<1.5kg", "1.5–2.5", "2.5–3.5", "3.5–4.5", ">4.5"]
    if "Weight kg" in df.columns:
        df["weight_band"] = pd.cut(df["Weight kg"], bins=wbins, labels=wlabels)

    # Data quality flags
    df["dob_approx"] = df["dob"].isna() if "dob" in df.columns else True
    return df
