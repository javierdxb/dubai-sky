# Dubai Sky

Forecasts whether Dubai's daytime sky (10:00–16:00) will look **Clear blue**, **Blue**, **Milky** or **Gray** over the next 5 days.

Live page: https://javierdxb.github.io/dubai-sky/

## How it works

The page calls two free [Open-Meteo](https://open-meteo.com/) APIs each time it opens:

- **Air Quality API** (CAMS model): aerosol optical depth (AOD), dust, PM2.5, PM10
- **Forecast API**: relative humidity, cloud cover, rain, wind

Rules (v1, first draft — to be calibrated against daily observations), all averaged over 10:00–16:00:

1. AOD < 0.12 Clear blue · 0.12–0.20 Blue · 0.20–0.40 Milky · > 0.40 Gray
2. One step grayer if dust > 150 µg/m³ or humidity > 70%
3. One step bluer if > 2 mm of rain fell in the previous 24 h and AOD < 0.30
4. Cloudy flag if cloud cover > 60%

Thresholds live in `CONFIG` in `score.js`.

## Files

- `index.html` — the page
- `score.js` — scoring rules, shared with the future daily logger
- `manifest.json`, `icon-*.png` — home-screen app icon

## Data credits

Weather data by Open-Meteo.com (CC BY 4.0). Air quality data from the Copernicus Atmosphere Monitoring Service (CAMS). Non-commercial personal project.
