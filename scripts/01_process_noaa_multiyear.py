
from pathlib import Path
import re
import pandas as pd

# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data/raw/noaa"
OUTPUT_DIR = PROJECT_ROOT / "data/processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

START_YEAR = 2015
END_YEAR = 2025

# 50 US states + Washington, DC.
# Excludes territories and marine reporting regions.
STATE_FIPS = {
    "01", "02", "04", "05", "06", "08", "09",
    "10", "11", "12", "13", "15", "16", "17",
    "18", "19", "20", "21", "22", "23", "24",
    "25", "26", "27", "28", "29", "30", "31",
    "32", "33", "34", "35", "36", "37", "38",
    "39", "40", "41", "42", "44", "45", "46",
    "47", "48", "49", "50", "51", "53", "54",
    "55", "56"
}


# --------------------------------------------------
# 2. DAMAGE CONVERSION FUNCTION
# --------------------------------------------------

def convert_damage(value):
    if pd.isna(value):
        return float("nan")

    value = str(value).strip().upper()

    if not value:
        return float("nan")

    multipliers = {
        "K": 1_000,
        "M": 1_000_000,
        "B": 1_000_000_000
    }

    if value[-1] in multipliers:
        return float(value[:-1]) * multipliers[value[-1]]

    return float(value)


# --------------------------------------------------
# 3. SELECT LATEST NOAA FILE FOR EACH YEAR
# --------------------------------------------------

pattern = re.compile(
    r"StormEvents_details-ftp_v1\.0_d(\d{4})_c(\d{8})\.csv\.gz"
)

latest_files = {}

for file in RAW_DIR.glob("StormEvents_details*.csv.gz"):
    match = pattern.fullmatch(file.name)

    if not match:
        continue

    year = int(match.group(1))
    created = match.group(2)

    if START_YEAR <= year <= END_YEAR:
        if year not in latest_files or created > latest_files[year][0]:
            latest_files[year] = (created, file)

missing_years = (
    set(range(START_YEAR, END_YEAR + 1))
    - set(latest_files)
)

if missing_years:
    raise FileNotFoundError(
        f"Missing NOAA files for years: {sorted(missing_years)}"
    )


# --------------------------------------------------
# 4. LOAD AND COMBINE DATASETS
# --------------------------------------------------

frames = []

for year in sorted(latest_files):
    file = latest_files[year][1]
    print(f"Loading {year}: {file.name}")

    df = pd.read_csv(
        file,
        dtype={"STATE_FIPS": "string"},
        low_memory=False
    )

    df = df[df["YEAR"] == year].copy()
    frames.append(df)

storms = pd.concat(frames, ignore_index=True)

storms["STATE_FIPS"] = (
    storms["STATE_FIPS"].astype("string").str.zfill(2)
)

# Restrict to states + DC
storms = storms[
    storms["STATE_FIPS"].isin(STATE_FIPS)
].copy()

# Prevent counting repeated event IDs twice
duplicates = storms["EVENT_ID"].duplicated().sum()

if duplicates:
    print(f"Warning: removing {duplicates} duplicate EVENT_ID records.")
    storms = storms.drop_duplicates(subset=["EVENT_ID"]).copy()

print(f"Total event records: {len(storms):,}")


# --------------------------------------------------
# 5. CONVERT PROPERTY AND CROP DAMAGE
# --------------------------------------------------

storms["PROPERTY_DAMAGE_USD"] = (
    storms["DAMAGE_PROPERTY"].apply(convert_damage)
)

storms["CROP_DAMAGE_USD"] = (
    storms["DAMAGE_CROPS"].apply(convert_damage)
)

# Track whether property damage estimates were supplied
storms["HAS_PROPERTY_ESTIMATE"] = (
    storms["PROPERTY_DAMAGE_USD"].notna().astype(int)
)

# Track positive reported damage
storms["POSITIVE_PROPERTY_DAMAGE"] = (
    storms["PROPERTY_DAMAGE_USD"].gt(0).astype(int)
)


# --------------------------------------------------
# 6. GENERATE ANALYTICAL SUMMARIES
# --------------------------------------------------

metrics = {
    "event_count": ("EVENT_ID", "nunique"),
    "property_damage_usd": ("PROPERTY_DAMAGE_USD", "sum"),
    "damage_estimates_present": ("HAS_PROPERTY_ESTIMATE", "sum"),
    "events_with_positive_damage": ("POSITIVE_PROPERTY_DAMAGE", "sum")
}

annual_national = (
    storms.groupby("YEAR")
    .agg(**metrics)
    .reset_index()
)

annual_state = (
    storms.groupby(["YEAR", "STATE_FIPS", "STATE"])
    .agg(**metrics)
    .reset_index()
)

annual_hazard = (
    storms.groupby(["YEAR", "EVENT_TYPE"])
    .agg(**metrics)
    .reset_index()
)

state_hazard = (
    storms.groupby(
        ["YEAR", "STATE_FIPS", "STATE", "EVENT_TYPE"]
    )
    .agg(**metrics)
    .reset_index()
)


# --------------------------------------------------
# 7. EXPORT DATASETS
# --------------------------------------------------

outputs = {
    "annual_national.json": annual_national,
    "annual_state_losses.json": annual_state,
    "annual_hazard.json": annual_hazard,
    "state_hazard.json": state_hazard
}

for filename, dataframe in outputs.items():
    dataframe.to_json(
        OUTPUT_DIR / filename,
        orient="records"
    )
    print(f"Saved {filename}: {len(dataframe):,} rows")

# Save cleaned event-level records for later analysis
storms.to_parquet(
    OUTPUT_DIR / "noaa_events_clean.parquet",
    index=False
)


# --------------------------------------------------
# 8. VALIDATION
# --------------------------------------------------

print("\nAnnual NOAA Summary:")
print(annual_national.to_string(index=False))

print("\nHawaii 2023:")
print(
    annual_state[
        (annual_state["YEAR"] == 2023) &
        (annual_state["STATE_FIPS"] == "15")
    ].to_string(index=False)
)

assert (
    annual_national["event_count"].sum()
    == annual_state["event_count"].sum()
)

assert (
    annual_national["event_count"].sum()
    == annual_hazard["event_count"].sum()
)

assert (
    annual_national["event_count"].sum()
    == state_hazard["event_count"].sum()
)

print("\nProcessing and validation complete.")
