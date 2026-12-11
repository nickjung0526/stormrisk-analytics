# Weather Risk Explorer

Nicholas Jung  
University of Washington  
GEOG 458 Final Project

## Project purpose

How have the frequency, geographic distribution, and reported property losses of severe weather events changed across the United States from 2015 through 2025?

I built Weather Risk Explorer to answer this question through maps, charts, and historical records. You can compare reported losses across states, watch national losses accumulate over time, and investigate individual states. A separate Maui wildfire map shows how satellite observations add local detail to a national view.

My original proposal combined historical storm records, projected risk, and housing values. Those sources measured different concepts and used inconsistent geography. I narrowed the study to NOAA records. This project describes historical losses, not your personal financial risk or future disasters.

## Audience and design

I designed this project for students and people interested in weather damage. You can select a year or hazard and click a state to investigate its history without GIS experience.

I used Sanzo Wada inspired colors. Deep slate frames the application, cream through red represents property damage, and blue shades represent event counts. The legend explains the color scale.

My design sketch organizes the application around one main map, supporting charts, and detail views.

```text
+==========================+====================================+
| Title and author         | National state map                 |
| Year and hazard controls |                                    |
| National findings        | Map scale and legend               |
| Event and loss metrics   |                                    |
| Historical trends        | Playable timeline                  |
|                          | Top five state ranking             |
+==========================+====================================+
                 State profile popup
                 Disaster catalog popup
                 Maui satellite point map
```

The national map uses state polygons. The supplementary Maui map uses points. Together, they show both national differences and observations from one major wildfire.

## Data

I used three main geographic and weather sources.

NOAA Storm Events Details provides event type, year, state, and reported property damage. I used records from 2015 through 2025 and limited my summaries to the 50 states and Washington, D.C. The NOAA data comes from the National Centers for Environmental Information at https://www.ncei.noaa.gov/stormevents/.

The United States Census Bureau provides state boundaries through its 2023 TIGER/Line files. I used those polygons throughout the study because the historical comparison needs a consistent set of boundaries. The source is https://www.census.gov/.

NASA FIRMS provides VIIRS satellite thermal observations. I downloaded historical observations from August 2023 and processed the records for the Maui study area. The archive is available at https://firms.modaps.eosdis.nasa.gov/download/.

The Disaster Catalog includes 22 selected historical events. It is not a complete inventory, and its entries do not represent the full state loss totals.

## Data processing and workflow

I explored NOAA records in notebooks, then wrote Python scripts to process annual CSV files, convert damage values to dollars, exclude other reporting regions, and summarize events and losses by year, state, and hazard.

I used GeoPandas to simplify Census boundaries into GeoJSON and matched NOAA identifiers to Census identifiers, preserving leading zeros.

For Maui, I filtered archived FIRMS observations geographically, converted timestamps to Hawaiian local dates, removed duplicates, and exported 265 GeoJSON points. The dates contain 31 detections on August 8, 222 on August 9, and 12 on August 10, 2023. These do not represent 265 individual fires.

I used Mapbox GL JS for both maps, JavaScript for the controls, and SVG charts for historical trends and rankings. The national map updates its GeoJSON properties as you change the year. The connected chart, ranking, and explanatory text respond to the same selection. This dynamic update uses the Mapbox `setData()` method.

## How to use the maps

Use the national playback control to compare annual or cumulative losses from 2015 through 2025. The top five state chart updates with the map. Choose a hazard, open a state profile to inspect trends, or search the Disaster Catalog by year, hazard, and state.

On Maui, choose a date or a cumulative view. Click a point to see its detection date, confidence, and fire radiative power. Circle size represents fire radiative power, not area burned or damage costs.

## Findings

The processed national series contains 679,559 NOAA event records and approximately $225.23 billion in reported property losses. The largest annual total occurs in 2017, at approximately $61.37 billion. Texas has the highest cumulative state total, about $69.48 billion. Florida, Louisiana, California, and North Carolina complete the five highest state totals.

Losses concentrate in particular states and years, while event frequency follows a different pattern. Cumulative totals always rise as values accumulate, so they cannot prove that annual disaster risk increased.

These figures use nominal dollars without inflation adjustments. NOAA records can contain missing loss estimates or values of zero. Reporting practices and preliminary records also affect comparisons. The Maui satellite observations provide geographic context, but they cannot establish a wildfire boundary or measure destroyed property.

## Challenges and reflection

My main challenge was choosing a measurable question. Narrowing the project gave me one consistent national measure and a focused Maui case study.

I also ran into practical problems. I had to convert NOAA damage suffixes, correct file paths when notebooks used a different working directory, and troubleshoot Mapbox token setup. The Maui page initially returned an HTTP 404 error because I placed the HTML file inside the data folder. Moving it alongside the national page fixed the relative path. I learned to test source files directly in the browser before changing processing code.

The application also grew too large as I added features. Next, I would separate its code into smaller files, remove duplicate controls, and adjust losses for inflation.

