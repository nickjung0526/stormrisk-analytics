import requests
from bs4 import BeautifulSoup
from pathlib import Path
import re

BASE_URL = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
OUTPUT_DIR = Path("data/raw/noaa")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Get NOAA directory listing
response = requests.get(BASE_URL, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

# Identify annual Storm Events details files
pattern = re.compile(
    r"StormEvents_details-ftp_v1\.0_d(20\d{2})_c(\d{8})\.csv\.gz"
)

latest_files = {}

for link in soup.find_all("a", href=True):
    filename = link["href"].split("/")[-1]
    match = pattern.fullmatch(filename)

    if not match:
        continue

    year = int(match.group(1))
    created = match.group(2)

    if 2015 <= year <= 2025:
        if year not in latest_files or created > latest_files[year][0]:
            latest_files[year] = (created, filename)

# Download one latest file per year
for year, (_, filename) in sorted(latest_files.items()):
    destination = OUTPUT_DIR / filename

    if destination.exists():
        print(f"Already downloaded: {year}")
        continue

    print(f"Downloading {year}...")

    with requests.get(BASE_URL + filename, stream=True, timeout=120) as r:
        r.raise_for_status()

        with open(destination, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)

    print(f"Completed {year}")

print(f"\nDownloaded or found {len(latest_files)} annual files.")