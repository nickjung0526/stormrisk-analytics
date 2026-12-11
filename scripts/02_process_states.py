
from pathlib import Path
import json
import pandas as pd
import geopandas as gpd

# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CENSUS_FILE = (
    PROJECT_ROOT
    / "data/raw/census/tl_2023_us_state.zip"
)

NOAA_FILE = (
    PROJECT_ROOT
    / "data/processed/annual_state_losses.json"
)

WEB_DIR = PROJECT_ROOT / "web/data"
WEB_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD CENSUS STATE GEOMETRY
# --------------------------------------------------

states = gpd.read_file(CENSUS_FILE)

print("Census fields:")
print(states.columns.tolist())

# Only keep states + DC
valid_fips = {
    "01", "02", "04", "05", "06", "08", "09",
    "10", "11", "12", "13", "15", "16", "17",
    "18", "19", "20", "21", "22", "23", "24",
    "25", "26", "27", "28", "29", "30", "31",
    "32", "33", "34", "35", "36", "37", "38",
    "39", "40", "41", "42", "44", "45", "46",
    "47", "48", "49", "50", "51", "53", "54",
    "55", "56"
}

states["GEOID"] = states["GEOID"].astype(str).str.zfill(2)

states = states[
    states["GEOID"].isin(valid_fips)
].copy()

states = states[["GEOID", "NAME", "STUSPS", "geometry"]]

print("State polygons:", len(states))

assert len(states) == 51, "Expected 50 states and DC."


# --------------------------------------------------
# 3. PREPARE GEOMETRY FOR MAPBOX
# --------------------------------------------------

# Convert to Web Mercator for geometry simplification
states = states.to_crs(epsg=3857)

# Simplify polygon boundaries to reduce GeoJSON size
states["geometry"] = states.geometry.simplify(
    tolerance=3000,
    preserve_topology=True
)

# Convert back to standard GeoJSON coordinates
states = states.to_crs(epsg=4326)

states.to_file(
    WEB_DIR / "us_states.geojson",
    driver="GeoJSON"
)


# --------------------------------------------------
# 4. LOAD NOAA YEARLY STATE METRICS
# --------------------------------------------------

annual_state = pd.read_json(
    NOAA_FILE,
    dtype={"STATE_FIPS": "string"}
)

annual_state["STATE_FIPS"] = (
    annual_state["STATE_FIPS"].str.zfill(2)
)

# Rename to match Census identifier
annual_state = annual_state.rename(
    columns={"STATE_FIPS": "GEOID"}
)

# Validate geographic keys
assert annual_state["GEOID"].isin(states["GEOID"]).all()

assert not annual_state.duplicated(
    ["YEAR", "GEOID"]
).any()


# --------------------------------------------------
# 5. CREATE MAPBOX METRICS
# --------------------------------------------------

metrics = annual_state[
    [
        "YEAR",
        "GEOID",
        "STATE",
        "event_count",
        "property_damage_usd",
        "damage_estimates_present",
        "events_with_positive_damage"
    ]
].copy()

# Add a coverage percentage
metrics["damage_reporting_pct"] = (
    100
    * metrics["damage_estimates_present"]
    / metrics["event_count"]
).round(2)

metrics.to_json(
    WEB_DIR / "state_year_metrics.json",
    orient="records"
)

# Also copy hazard data for state-specific charts
hazard = pd.read_json(
    PROJECT_ROOT / "data/processed/state_hazard.json",
    dtype={"STATE_FIPS": "string"}
)

hazard["STATE_FIPS"] = hazard["STATE_FIPS"].str.zfill(2)

hazard.to_json(
    WEB_DIR / "state_hazard.json",
    orient="records"
)


# --------------------------------------------------
# 6. VALIDATE OUTPUTS
# --------------------------------------------------

print("\nMapbox geographic data ready!")
print(f"State polygons: {len(states)}")
print(f"State-year records: {len(metrics)}")
print(f"Available years: {sorted(metrics['YEAR'].unique())}")

print("\n2023 Hawaii:")
print(
    metrics[
        (metrics["YEAR"] == 2023) &
        (metrics["GEOID"] == "15")
    ].to_string(index=False)
)

print("\nFiles created:")
for file in WEB_DIR.glob("*"):
    print(file.name)
