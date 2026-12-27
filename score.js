// Gulf Skyline — scoring rules. Haze thresholds unchanged since version 1; checked on 27 Dec 2026 against
// 18 scored days and frozen until 10 Jan 2027. Only the Cloudy flag changed that day (thin high cloud ignored).
// Shared by the web page and, later, the daily logger.

export const CONFIG = {
  location: { name: "Central Dubai (DIFC)", lat: 25.21, lon: 55.28 },
  timezone: "Asia/Dubai",
  windowStart: 10, // first hour included (10:00)
  windowEnd: 16,   // first hour excluded (16:00)
  morningStart: 7, // morning outlook window, 07:00–10:00
  morningEnd: 10,
  days: 5,
  // AOD thresholds (dimensionless, 550 nm), averaged over the window
  aod: { clearBlue: 0.12, blue: 0.20, milky: 0.40 },
  dustHigh: 150,        // µg/m³ near the surface
  humidityHigh: 70,     // % relative humidity
  rainWash: 2,          // mm in the 24 h before the window
  rainWashMaxAod: 0.30, // rain only helps if AOD is not already high
  cloudy: 60,           // % cloud cover for the Cloudy flag
};

export const VERDICTS = ["Clear blue", "Blue", "Milky", "Gray"];

// Cities logged for calibration. Dubai is the reference city (scored daily by eye);
// the others start with Dubai's thresholds and are checked against airport reports.
// `icao` = the airport whose METAR reports are logged alongside the forecast.
// `status`: live = calibrated; beta = shown in the app with a warning; hidden = logged only.
export const CITIES = [
  { slug: "dubai",     name: "Central Dubai (DIFC)",      lat: 25.21, lon: 55.28, timezone: "Asia/Dubai",  icao: "OMDB", status: "live" },
  { slug: "abu-dhabi", name: "Abu Dhabi (Corniche)",      lat: 24.47, lon: 54.37, timezone: "Asia/Dubai",  icao: "OMAA", status: "beta" },
  { slug: "doha",      name: "Doha (West Bay)",           lat: 25.32, lon: 51.53, timezone: "Asia/Qatar",  icao: "OTHH", status: "beta" },
  { slug: "riyadh",    name: "Riyadh (Olaya)",            lat: 24.71, lon: 46.67, timezone: "Asia/Riyadh", icao: "OERK", status: "hidden" }, // model overstates dust; hidden until corrected
  { slug: "muscat",    name: "Muscat (Qurum)",            lat: 23.61, lon: 58.48, timezone: "Asia/Muscat", icao: "OOMS", status: "beta" },
];

// The scoring config for one city: Dubai's rules with that city's place and time zone.
export const cityConfig = (city) => ({
  ...CONFIG,
  location: { name: city.name, lat: city.lat, lon: city.lon },
  timezone: city.timezone,
});

const mean = (xs) => {
  const v = xs.filter((x) => typeof x === "number" && !Number.isNaN(x));
  return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
};
const sum = (xs) => xs.filter((x) => typeof x === "number").reduce((a, b) => a + b, 0);
const hourOf = (t) => Number(t.slice(11, 13));
const dateOf = (t) => t.slice(0, 10);

// air, weather: the `hourly` objects returned by the Open-Meteo APIs.
// Returns one entry per day from `from` (default: first day in the data), up to `count` days.
// dayIndex = days after `today` (negative for past days), used for labels and confidence.
export function scoreDays(air, weather, cfg = CONFIG, opts = {}) {
  const first = dateOf(air.time[0]);
  const from = opts.from ?? first;
  const today = opts.today ?? from;
  const count = opts.count ?? cfg.days;
  const dates = [...new Set(air.time.map(dateOf))].filter((d) => d >= from).slice(0, count);
  const daysAfter = (d) => Math.round((Date.parse(`${d}T00:00Z`) - Date.parse(`${today}T00:00Z`)) / 864e5);

  // Index weather by timestamp so the two APIs line up even if their ranges differ.
  const wIdx = new Map(weather.time.map((t, i) => [t, i]));

  return dates.map((date) => {
    const n = daysAfter(date);
    const aIdx = air.time
      .map((t, i) => [t, i])
      .filter(([t]) => dateOf(t) === date && hourOf(t) >= cfg.windowStart && hourOf(t) < cfg.windowEnd)
      .map(([, i]) => i);
    const wWin = aIdx.map((i) => wIdx.get(air.time[i])).filter((i) => i !== undefined);

    const aod = mean(aIdx.map((i) => air.aerosol_optical_depth[i]));
    const dust = mean(aIdx.map((i) => air.dust[i]));
    const pm25 = mean(aIdx.map((i) => air.pm2_5[i]));
    const pm10 = mean(aIdx.map((i) => air.pm10[i]));
    const humidity = mean(wWin.map((i) => weather.relative_humidity_2m[i]));
    const cloud = mean(wWin.map((i) => weather.cloud_cover[i]));
    // Low and mid cloud darken the sky; thin high cloud does not. Use them alone when the source has them.
    const lowMid = weather.cloud_cover_low_mid ? mean(wWin.map((i) => weather.cloud_cover_low_mid[i])) : null;
    const wind = mean(wWin.map((i) => weather.wind_speed_10m[i]));

    // Rain in the 24 hours before the window starts.
    const start = Date.parse(`${date}T${String(cfg.windowStart).padStart(2, "0")}:00Z`);
    const rain = sum(
      weather.time
        .map((t, i) => [Date.parse(`${t}Z`), weather.precipitation[i]])
        .filter(([ts]) => ts >= start - 24 * 3600e3 && ts < start)
        .map(([, p]) => p)
    );

    if (aod === null) {
      return { date, dayIndex: n, level: null, verdict: "No data", reason: "Forecast unavailable", cloudy: false, values: {} };
    }

    let level = aod < cfg.aod.clearBlue ? 0 : aod < cfg.aod.blue ? 1 : aod < cfg.aod.milky ? 2 : 3;
    const base = level;
    let reason;

    const dusty = dust !== null && dust > cfg.dustHigh;
    const humid = humidity !== null && humidity > cfg.humidityHigh;
    const washed = rain > cfg.rainWash && aod < cfg.rainWashMaxAod;

    if (dusty || humid) {
      level = Math.min(3, level + 1);
      reason = dusty && humid ? "Dusty and humid" : dusty ? "High dust" : "Humid air thickens the haze";
    } else if (washed) {
      level = Math.max(0, level - 1);
      reason = "Rain has washed the air";
    } else {
      reason = ["Very little haze", "Light haze", "Moderate haze", "Heavy haze"][base];
    }

    const confidence = n < 0 ? "Past" : n <= 1 ? "High" : n === 2 ? "Medium" : "Low";

    // Morning outlook (07:00–10:00): nights often trap humid, hazy air near the ground, which
    // clears as the sun mixes the air. Same rules, applied to the morning hours.
    const levelFor = (a, d, h) => {
      if (a === null || a === undefined) return null;
      let l = a < cfg.aod.clearBlue ? 0 : a < cfg.aod.blue ? 1 : a < cfg.aod.milky ? 2 : 3;
      if ((d !== null && d !== undefined && d > cfg.dustHigh) || (h !== null && h !== undefined && h > cfg.humidityHigh)) l = Math.min(3, l + 1);
      else if (washed) l = Math.max(0, l - 1);
      return l;
    };
    const hourIdx = (h0, h1) => air.time.map((t, i) => [t, i]).filter(([t]) => dateOf(t) === date && hourOf(t) >= h0 && hourOf(t) < h1).map(([, i]) => i);
    const mIdx = hourIdx(cfg.morningStart, cfg.morningEnd);
    const mW = mIdx.map((i) => wIdx.get(air.time[i])).filter((i) => i !== undefined);
    const mHumidity = mean(mW.map((i) => weather.relative_humidity_2m[i]));
    const mLevel = levelFor(mean(mIdx.map((i) => air.aerosol_optical_depth[i])), mean(mIdx.map((i) => air.dust[i])), mHumidity);
    let morning = null;
    if (mLevel !== null) {
      // First hour from the morning start at which the hourly level is no worse than midday's.
      let clearsBy = null;
      if (mLevel > level) {
        for (const i of hourIdx(cfg.morningStart, cfg.windowEnd)) {
          const w = wIdx.get(air.time[i]);
          const l = levelFor(air.aerosol_optical_depth[i], air.dust[i], w === undefined ? null : weather.relative_humidity_2m[w]);
          if (l !== null && l <= level) { clearsBy = hourOf(air.time[i]); break; }
        }
      }
      morning = {
        level: mLevel,
        verdict: VERDICTS[mLevel],
        humidity: mHumidity,
        clearsBy,
        trend: mLevel > level ? "hazier" : mLevel < level ? "clearer" : "same",
      };
    }

    return {
      date,
      dayIndex: n,
      level,
      verdict: VERDICTS[level],
      reason,
      cloudy: (lowMid ?? cloud) !== null && (lowMid ?? cloud) > cfg.cloudy,
      confidence,
      morning,
      values: { aod, dust, pm25, pm10, humidity, cloud, wind, rain },
    };
  });
}

// pastDays > 0 also returns the previous days (used by the logger to backfill).
export function apiUrls(cfg = CONFIG, pastDays = 0) {
  const common = `latitude=${cfg.location.lat}&longitude=${cfg.location.lon}&timezone=${encodeURIComponent(cfg.timezone)}`;
  const airPast = pastDays > 0 ? `&past_days=${pastDays}` : "";
  return {
    air: `https://air-quality-api.open-meteo.com/v1/air-quality?${common}&hourly=aerosol_optical_depth,dust,pm2_5,pm10&forecast_days=${cfg.days}${airPast}`,
    // One extra past day so the first day's "rain in the previous 24 h" is complete.
    weather: `https://api.open-meteo.com/v1/forecast?${common}&hourly=relative_humidity_2m,cloud_cover,precipitation,wind_speed_10m&forecast_days=${cfg.days}&past_days=${pastDays + 1}`,
  };
}

// Today's date in Dubai, as YYYY-MM-DD.
export function todayIn(tz = CONFIG.timezone, now = new Date()) {
  return new Intl.DateTimeFormat("en-CA", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit" }).format(now);
}
