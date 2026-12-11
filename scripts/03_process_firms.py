"""Convert NASA FIRMS archived VIIRS CSVs into a Maui Aug 2023 point GeoJSON.

Place CSV files or original ZIP downloads in data/raw/firms/.
Requested archive period: 2023-08-07 to 2023-08-16 (UTC), so the
2023-08-07 to 2023-08-15 local Hawaiian dates are covered.

Run from anywhere: python scripts/03_process_firms.py
"""

from __future__ import annotations

from pathlib import Path
import json
import zipfile
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "data" / "raw" / "firms"
OUTPUT = ROOT / "web" / "data" / "maui_hotspots.geojson"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

frames = []
for csv_path in sorted(INPUT.glob("*.csv")):
    frames.append(pd.read_csv(csv_path, low_memory=False))
    print("Loaded CSV:", csv_path.name)

for zip_path in sorted(INPUT.glob("*.zip")):
    with zipfile.ZipFile(zip_path) as archive:
        for filename in archive.namelist():
            if filename.lower().endswith(".csv") and not filename.startswith("__MACOSX/"):
                with archive.open(filename) as item:
                    frames.append(pd.read_csv(item, low_memory=False))
                print("Loaded from ZIP:", zip_path.name, filename)

if not frames:
    raise FileNotFoundError(
        f"No FIRMS CSV/ZIP files found in {INPUT}. Download the 2023 archive first."
    )

fires = pd.concat(frames, ignore_index=True)
fires.columns = fires.columns.str.strip().str.lower()
required = {"latitude", "longitude", "acq_date", "acq_time"}
missing = required - set(fires.columns)
if missing:
    raise ValueError(f"FIRMS files lack required columns: {sorted(missing)}")

fires["latitude"] = pd.to_numeric(fires["latitude"], errors="coerce")
fires["longitude"] = pd.to_numeric(fires["longitude"], errors="coerce")
# Maui bounding box. A bounding box is not an island polygon; data may contain
# nearby offshore thermal anomalies, and nearby islands may not be included.
fires = fires.loc[
    fires["longitude"].between(-156.75, -155.90)
    & fires["latitude"].between(20.55, 21.08)
].copy()

# NASA FIRMS acq_date and acq_time are UTC. Filter by local Hawaiian day.
fires["time_utc"] = pd.to_datetime(
    fires["acq_date"].astype(str) + " "
    + fires["acq_time"].astype(str).str.split(".").str[0].str.zfill(4),
    format="%Y-%m-%d %H%M", utc=True, errors="coerce"
)
fires = fires.dropna(subset=["time_utc"]).copy()
fires["local_date"] = (
    fires["time_utc"].dt.tz_convert("Pacific/Honolulu").dt.strftime("%Y-%m-%d")
)
fires = fires[fires["local_date"].between("2023-08-07", "2023-08-15")].copy()

# Safeguard against downloading overlapping archive requests.
dedup_cols = ["latitude", "longitude", "time_utc"]
if "frp" in fires:
    dedup_cols.append("frp")
fires = fires.drop_duplicates(subset=dedup_cols).sort_values("time_utc")

if fires.empty:
    raise ValueError(
        "No detections remain after filtering to Maui and Aug 7–15 local dates. "
        "Check that your NASA archive covers 2023-08-07 through 2023-08-16 UTC."
    )

features = []
for row in fires.to_dict("records"):
    frp = pd.to_numeric(row.get("frp"), errors="coerce")
    features.append({
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [float(row["longitude"]), float(row["latitude"])]
        },
        "properties": {
            "local_date": row["local_date"],
            "time_utc": row["time_utc"].isoformat(),
            "frp": float(frp) if pd.notna(frp) else None,
            "confidence": str(row.get("confidence", "")),
            "satellite": str(row.get("satellite", "")),
        }
    })

OUTPUT.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
print(f"Saved {len(features):,} hotspot points to: {OUTPUT}")
print("Local Hawaiian date counts:")
print(fires.groupby("local_date").size().to_string())
print("Note: Hotspots represent satellite detections, not fire perimeter/spread.")
