# streamlit_app.py

import streamlit as st
import altair as alt
import pandas as pd
from io import BytesIO
from zipfile import ZipFile

from app.ingest import load_raw, RENAME, DATE_COLS
from app.derive import derive

st.set_page_config(page_title="RMHRR Viz", layout="wide")

DEFAULT_PATH = "rmhrr/data/raw/bunnydata_anon.zip"  # <— your path

@st.cache_data
def load_processed_from_path(path: str):
    df = load_raw(path)
    return derive(df)

@st.cache_data
def load_processed_from_upload(uploaded_file):
    name = uploaded_file.name.lower()
    if name.endswith(".zip"):
        with ZipFile(BytesIO(uploaded_file.read())) as zf:
            csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
            with zf.open(csv_name) as f:
                df = pd.read_csv(f, low_memory=False)
    elif name.endswith(".csv"):
        df = pd.read_csv(uploaded_file, low_memory=False)
    else:
        st.error("Please upload a .zip with one CSV, or a .csv.")
        return None

    # Normalize columns to match ingest.py behavior
    df = df.rename(columns=RENAME)
    for c in [RENAME.get(x, x) for x in DATE_COLS]:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return derive(df)

uploaded = st.file_uploader(
    "Upload RMHRR data (.zip containing one CSV, or .csv)",
    type=["zip", "csv"]
)

if uploaded is not None:
    df = load_processed_from_upload(uploaded)
else:
    # Fallback to your local ZIP path for dev
    df = load_processed_from_path(DEFAULT_PATH)

if df is None or df.empty:
    st.warning("No data loaded. Please upload a .zip/.csv or check the default path.")
    st.stop()

# Sidebar filters
min_year = int(pd.to_numeric(df["year"], errors="coerce").min()) if "year" in df.columns else 2000
max_year = int(pd.to_numeric(df["year"], errors="coerce").max()) if "year" in df.columns else 2025
years = st.sidebar.slider("Year range (intake)", min_year, max_year, (min_year, max_year))

sex_opts = sorted([x for x in df.get("Sex", pd.Series(dtype=object)).dropna().unique()])
sex = st.sidebar.multiselect("Sex", options=sex_opts, default=None)

bonded = st.sidebar.selectbox("Bonded", ["All", "Bonded only", "Not bonded"])

mask = pd.Series(True, index=df.index)
if "year" in df.columns:
    mask &= df["year"].between(*years)
if sex:
    if "Sex" in df.columns:
        mask &= df["Sex"].isin(sex)
if bonded != "All":
    mask &= (df["bonded"] if bonded == "Bonded only" else ~df["bonded"])

view = df[mask]

st.metric("Rabbits in view", int(len(view)))

# A. LOS histogram faceted by sex x bonded
if "los_days" in view.columns:
    base = alt.Chart(view).transform_bin("los_b", field="los_days").properties(height=150)
    hist = base.mark_bar().encode(
        x=alt.X("los_b:Q", title="Length of stay (days)"),
        y=alt.Y("count()"),
        color=alt.Color("Sex:N", title="Sex"),
        tooltip=["count()", alt.Tooltip("mean(los_days):Q", title="Mean LOS")]
    )
    # Use bonded facet only if the column exists
    if "bonded" in view.columns:
        faceted = hist.facet(row="Sex:N", column=alt.Column("bonded:N", title="Bonded"))
    else:
        faceted = hist
    st.altair_chart(faceted, use_container_width=True)

# C. Age vs LOS scatter
if {"age_at_intake", "los_days"}.issubset(view.columns):
    tooltip_cols = []
    if "ID #:" in view.columns:  # optional column may not exist
        tooltip_cols.append("ID #:N")
    tooltip_cols += ["age_at_intake:Q", "los_days:Q"]
    if "Outcome" in view.columns:
        tooltip_cols.append("Outcome:N")
    if "Weight kg" in view.columns:
        tooltip_cols.append("Weight kg:Q")

    scatter = alt.Chart(view).mark_circle(opacity=0.6).encode(
        x=alt.X("age_at_intake:Q", title="Age at intake (years)"),
        y=alt.Y("los_days:Q", title="LOS (days)"),
        color=alt.Color("Outcome:N", title="Outcome") if "Outcome" in view.columns else alt.value(None),
        tooltip=tooltip_cols,
    ).properties(height=350)
    st.altair_chart(scatter, use_container_width=True)

# D. Seasonal arrivals/adoptions
if {"date_in", "date_out"}.issubset(view.columns):
    ts = view.copy()
    ts["month_in"] = pd.to_datetime(ts["date_in"]).dt.to_period("M").dt.to_timestamp()
    ts["month_out"] = pd.to_datetime(ts["date_out"]).dt.to_period("M").dt.to_timestamp()
    arrivals = ts.groupby("month_in").size().reset_index(name="arrivals")
    adopts = ts[ts.get("Outcome", pd.Series(index=ts.index)) == "Adopted"].groupby("month_out").size().reset_index(name="adoptions")

    arr_line = alt.Chart(arrivals).mark_line().encode(x="month_in:T", y="arrivals:Q")
    adopt_line = alt.Chart(adopts).mark_line().encode(x="month_out:T", y="adoptions:Q")
    st.altair_chart(arr_line + adopt_line, use_container_width=True)

# Selection table
with st.expander("Show data table"):
    st.dataframe(view.head(500))
