# Gulf Skyline

Forecasts whether the daytime sky (10:00–16:00 local time) will look **Clear blue**, **Blue**, **Milky** or **Gray** over the next 5 days.

Live page: https://javierdxb.github.io/dubai-sky/

## Cities

| City | Status in the app | How it is checked |
| --- | --- | --- |
| Dubai | Live | Daily score by eye from the DIFC skyline, plus Dubai airport reports |
| Abu Dhabi | Beta | Airport reports (OMAA), Dubai's calibration |
| Doha | Beta | Airport reports (OTHH), Dubai's calibration |
| Muscat | Beta | Airport reports (OOMS), Dubai's calibration |
| Riyadh | Hidden | Model overstates dust there; logged until corrected |

## How it works

1. **The page** asks Open-Meteo for the forecast each time it opens: aerosol optical depth (AOD, haze in the whole air column), dust and particles from the Copernicus CAMS model, plus humidity, cloud, rain and wind.
2. **The rules** (v1, first draft) turn those numbers into one word per day:
   - AOD < 0.12 Clear blue · 0.12–0.20 Blue · 0.20–0.40 Milky · > 0.40 Gray
   - one step grayer if dust > 150 µg/m³ or humidity > 70%
   - one step bluer if > 2 mm of rain fell in the previous 24 h and AOD < 0.30
   - Cloudy flag if cloud cover > 60%
3. **A daily job** (GitHub Actions, 06:00 Dubai) saves every city's 5-day forecast, the raw data, and the last 24 h of airport weather reports (METAR: visibility, haze and dust codes).
4. **Free-source test:** the same job also builds the forecast from free sources that allow commercial use, the Copernicus Atmosphere Data Store (CAMS haze) and MET Norway (weather), so they can replace Open-Meteo before launch.
5. **Calibration** compares saved forecasts with what was actually seen and retunes the thresholds.

## Files

- `index.html` — the page; `score.js` — rules and city list, shared by the page and the logger
- `scripts/log.mjs` — daily forecast log; `scripts/metar.mjs` — airport reports
- `scripts/alt/` — free-source test (CAMS via ADS, MET Norway)
- `data/forecast-log.csv`, `data/cities/<city>/` — Open-Meteo forecasts
- `data/alt/<city>/` — free-source forecasts; `data/metar/` — airport reports
- `data/observations.csv` — daily sky scores by eye (Dubai)

## Data credits

Weather data by Open-Meteo.com (CC BY 4.0). Contains modified Copernicus Atmosphere Monitoring Service information. Weather data from MET Norway (CC BY 4.0). Airport reports from NOAA's Aviation Weather Center. Non-commercial personal project.
