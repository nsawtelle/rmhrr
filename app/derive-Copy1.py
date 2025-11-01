# app/derive.py
# derived fields

import numpy as np

EASTER_MONTHS = {3, 4} # Mar/Apr window


def derive(df):
    df = df.copy()
    # Length of stay (days)
    df["los_days"] = (df["date_out"] - df["date_in"]).dt.days
    # Age at intake and outcome (years)
    for col, new in [("date_in", "age_at_intake"), ("date_out", "age_at_outcome")]:
        df[new] = (df[col] - df["dob"]).dt.days.div(365.25)
    # Bonded flag
    df["bonded"] = df["partner_name"].notna() & (df["partner_name"].astype(str).str.len() > 0)
    # Seasonality
    df["month"] = df["date_in"].dt.month
    df["year"] = df["date_in"].dt.year
    df["is_easter_window"] = df["month"].isin(EASTER_MONTHS)
    # Buckets
    bins = [-np.inf, 1, 3, 6, 10, np.inf]
    labels = ["<1y", "1–3y", "3–6y", "6–10y", ">10y"]
    df["age_band"] = pd.cut(df["age_at_intake"], bins=bins, labels=labels)
    wbins = [-np.inf, 1.5, 2.5, 3.5, 4.5, np.inf]
    wlabels = ["<1.5kg", "1.5–2.5", "2.5–3.5", "3.5–4.5", ">4.5"]
    if "Weight kg" in df.columns:
        df["weight_band"] = pd.cut(df["Weight kg"], bins=wbins, labels=wlabels)
    # Data quality flags
    df["dob_approx"] = df["dob"].isna()
    return df