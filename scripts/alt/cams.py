"""Fetch the CAMS global aerosol forecast straight from the Copernicus Atmosphere Data Store (ADS).

Free source that allows commercial use (Copernicus data policy), tested in parallel with Open-Meteo.
Needs the ADS personal access token in the environment variable ADS_API_KEY; without it, skips cleanly.

Writes data/alt/<city>/cams/<run_date>.json with hourly local-time arrays in the same shape as
Open-Meteo's `hourly` object: time, aerosol_optical_depth, dust_aod, pm2_5, pm10.
"""
import json, os, sys, zipfile, glob, tempfile, datetime as dt
from zoneinfo import ZoneInfo

CITIES = json.loads(os.environ.get("CITIES_JSON", "[]"))
KEY = os.environ.get("ADS_API_KEY", "").strip()
SHORT = {"aod550": "aerosol_optical_depth", "duaod550": "dust_aod", "pm2p5": "pm2_5", "pm10": "pm10"}
PM_SCALE = 1e9  # kg/m3 -> ug/m3

def main():
    if not KEY:
        print("CAMS: no ADS_API_KEY set; skipping.")
        return
    if not CITIES:
        sys.exit("CAMS: CITIES_JSON missing")
    import cdsapi, numpy as np, xarray as xr

    now = dt.datetime.now(dt.timezone.utc)
    # The 12 UTC run of the previous day is complete by the 02 UTC logger run.
    run = (now - dt.timedelta(days=1)).date()
    lats = [c["lat"] for c in CITIES]; lons = [c["lon"] for c in CITIES]
    area = [max(lats) + 1, min(lons) - 1, min(lats) - 1, max(lons) + 1]  # N, W, S, E
    request = {
        "variable": ["total_aerosol_optical_depth_550nm", "dust_aerosol_optical_depth_550nm",
                     "particulate_matter_2.5um", "particulate_matter_10um"],
        "date": [f"{run}/{run}"],
        "time": ["12:00"],
        "leadtime_hour": [str(h) for h in range(0, 121)],
        "type": ["forecast"],
        "data_format": "netcdf_zip",
        "area": area,
    }
    client = cdsapi.Client(url="https://ads.atmosphere.copernicus.eu/api", key=KEY, quiet=True)
    tmp = tempfile.mkdtemp()
    target = os.path.join(tmp, "cams.download")
    client.retrieve("cams-global-atmospheric-composition-forecasts", request).download(target)

    files = []
    if zipfile.is_zipfile(target):
        with zipfile.ZipFile(target) as z:
            z.extractall(tmp)
        files = glob.glob(os.path.join(tmp, "*.nc"))
    else:
        files = [target]
    ds = xr.merge([xr.open_dataset(f) for f in files], compat="override")

    for city in CITIES:
        tz = ZoneInfo(city["timezone"])
        lon = city["lon"] % 360 if float(ds["longitude"].max()) > 180 else city["lon"]
        series = {}
        for short, name in SHORT.items():
            if short not in ds.data_vars:
                continue
            da = ds[short].sel(latitude=city["lat"], longitude=lon, method="nearest")
            vals = np.asarray(da.values, dtype=float).ravel()
            # Valid time for every value, in the same order as da.values (dimension order varies by file).
            if "valid_time" in da.coords:
                vt_da = da["valid_time"]
            else:
                ref = next(c for c in ("forecast_reference_time", "time") if c in da.coords)
                per = next((c for c in ("forecast_period", "step") if c in da.coords), None)
                vt_da = da[ref] + da[per] if per else da[ref]
            vt = xr.broadcast(vt_da, da)[0].transpose(*da.dims).values.ravel()
            for t, v in zip(vt, vals):
                ts = dt.datetime.fromtimestamp(int(np.datetime64(t, "s").astype("int64")), dt.timezone.utc).astimezone(tz)
                key = ts.strftime("%Y-%m-%dT%H:00")
                val = None if np.isnan(v) else (v * PM_SCALE if short.startswith("pm") else v)
                series.setdefault(key, {})[name] = val
        times = sorted(series)
        hourly = {"time": times}
        for name in SHORT.values():
            hourly[name] = [series[t].get(name) for t in times]
        out_dir = f"data/alt/{city['slug']}/cams"
        os.makedirs(out_dir, exist_ok=True)
        run_date = now.astimezone(ZoneInfo(city["timezone"])).date().isoformat()
        with open(f"{out_dir}/{run_date}.json", "w") as f:
            json.dump({"source": "CAMS global forecast via ADS", "run": f"{run}T12:00Z", "hourly": hourly}, f)
        print(f"CAMS: {city['slug']}: {len(times)} hours")

if __name__ == "__main__":
    main()
