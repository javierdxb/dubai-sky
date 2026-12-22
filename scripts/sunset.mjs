// Sunset score (v0): how colourful tonight's sunset should be, 1 (dull) to 5 (fiery), for each city, 5 days.
//
// What it reads, at the hour of sunset:
//  - haze: CAMS aerosol optical depth from data/latest/<city>.json (written by log.mjs);
//  - the "canvas": mid and high cloud over the city (MET Norway), which catches the colour;
//  - the "blocker": low cloud about 60 km out along the line to the setting sun, which stops the light;
//  - humidity at the city.
// Clean air plus 20-70% mid/high cloud with a clear horizon toward the sun scores highest. Heavy low-level
// haze mutes colours (sun fades before it reaches the horizon); a clear, clean sky is a pleasant 3.
//
// Writes data/sunset/<city>.json (next 5 evenings) and appends data/sunset/forecast-log.csv.

import { mkdir, readFile, writeFile, appendFile, access } from "node:fs/promises";
import { CITIES, todayIn } from "../score.js";

const UA = "dubai-sky/1.0 github.com/javierdxb/dubai-sky";
const DAYS = 5;
const WEST_KM = 60;

// ---------- Sun position (NOAA approximation, good to about a minute) ----------
const rad = (d) => (d * Math.PI) / 180, deg = (r) => (r * 180) / Math.PI;
export function sunsetUTC(dateISO, lat, lon) {
  const d = new Date(`${dateISO}T12:00:00Z`);
  const jd = d.getTime() / 86400000 + 2440587.5, n = jd - 2451545.0 + 0.0008;
  const Js = n - lon / 360, M = (357.5291 + 0.98560028 * Js) % 360;
  const C = 1.9148 * Math.sin(rad(M)) + 0.02 * Math.sin(rad(2 * M)) + 0.0003 * Math.sin(rad(3 * M));
  const L = (M + C + 180 + 102.9372) % 360;
  const Jt = 2451545.0 + Js + 0.0053 * Math.sin(rad(M)) - 0.0069 * Math.sin(rad(2 * L));
  const dec = Math.asin(Math.sin(rad(L)) * Math.sin(rad(23.44)));
  const cosH = (Math.sin(rad(-0.833)) - Math.sin(rad(lat)) * Math.sin(dec)) / (Math.cos(rad(lat)) * Math.cos(dec));
  const H = deg(Math.acos(cosH));
  const jset = Jt + H / 360;
  const azimuth = deg(Math.acos(Math.sin(dec) / Math.cos(rad(lat)))); // sunrise bearing from north; sunset mirrors it
  return { time: new Date((jset - 2440587.5) * 86400000), azimuth: 360 - azimuth };
}

export function pointAlong(lat, lon, bearingDeg, km) {
  const R = 6371, d = km / R, b = rad(bearingDeg), p1 = rad(lat), l1 = rad(lon);
  const p2 = Math.asin(Math.sin(p1) * Math.cos(d) + Math.cos(p1) * Math.sin(d) * Math.cos(b));
  const l2 = l1 + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(p1), Math.cos(d) - Math.sin(p1) * Math.sin(p2));
  return { lat: deg(p2), lon: deg(l2) };
}

const localHourKey = (date, tz) => {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" })
    .formatToParts(date).map((x) => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day}T${p.hour}:00`;
};
const localClock = (date, tz) => new Intl.DateTimeFormat("en-GB", { timeZone: tz, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(date);

// ---------- The score ----------
// x: {aod, high, mid, low (city), westLow, westMid, westHigh, rh}; cloud in %, missing values allowed.
export function scoreSunset(x) {
  const v = (k, dflt = 0) => (typeof x[k] === "number" ? x[k] : dflt);
  const aod = v("aod", 0.25), canvas = Math.max(v("high"), v("mid")), cityLow = v("low");
  const westLow = v("westLow"), westAll = Math.max(v("westLow"), v("westMid"), v("westHigh")), rh = v("rh", 50);
  const notes = [];

  // 1. Clarity of the air sets the base.
  let s = aod < 0.15 ? 3 : aod < 0.25 ? 2.75 : aod < 0.35 ? 2.25 : aod < 0.5 ? 1.75 : 1.25;
  if (typeof x.aod !== "number") notes.push("no haze forecast yet for this evening");
  else if (aod >= 0.35) notes.push("hazy: the sun fades before it reaches the horizon");
  else if (aod >= 0.2) notes.push("light haze softens the colours");
  else notes.push("clean air");

  // 2. Clouds to catch the colour, damped by haze.
  const damp = aod < 0.3 ? 1 : aod < 0.5 ? 0.7 : 0.4;
  let bonus = 0;
  if (canvas >= 20 && canvas <= 70) { bonus = 1.5; notes.push("mid/high clouds to catch the colour"); }
  else if ((canvas >= 10 && canvas < 20) || (canvas > 70 && canvas <= 85)) { bonus = 0.7; notes.push("some clouds to catch the colour"); }
  else if (canvas > 85) {
    if (westAll < 40) { bonus = 1.5; notes.push("cloud deck that can light up from below"); }
    else { bonus = -0.7; notes.push("overcast"); }
  }
  s += bonus > 0 ? bonus * damp : bonus;

  // 3. What blocks the light on the way to the sun.
  if (westLow > 60) { s -= 1.5; notes.unshift("low cloud toward the sun"); }
  else if (westLow > 30) { s -= 0.7; notes.unshift("some low cloud toward the sun"); }
  if (cityLow > 70) { s -= 0.5; notes.push("low cloud overhead"); }

  // 4. Damp air mutes colours.
  if (rh > 80) { s -= 0.3; notes.push("humid"); }

  const score = Math.max(1, Math.min(5, Math.round(s * 2) / 2));
  const label = score >= 4.5 ? "Fiery" : score >= 3.5 ? "Colourful" : score >= 2.5 ? "Clean" : score >= 1.75 ? "Pale" : "Dull";
  return { score, label, reason: notes.length ? notes[0][0].toUpperCase() + notes.join(", ").slice(1) : "" };
}

// ---------- Data ----------
async function metno(lat, lon, tz) {
  const url = `https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=${lat.toFixed(4)}&lon=${lon.toFixed(4)}`;
  const res = await fetch(url, { headers: { "User-Agent": UA } });
  if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
  const json = await res.json(), byHour = {};
  for (const step of json.properties.timeseries) {
    const d = step.data.instant.details;
    byHour[localHourKey(new Date(step.time), tz)] = {
      low: d.cloud_area_fraction_low, mid: d.cloud_area_fraction_medium, high: d.cloud_area_fraction_high, rh: d.relative_humidity,
    };
  }
  return byHour;
}

// Nearest available hour at or around the key (MET Norway goes 6-hourly after a few days).
const near = (byHour, key) => {
  if (byHour[key]) return byHour[key];
  const t = new Date(`${key}:00Z`).getTime();
  let best = null, bestD = Infinity;
  for (const k of Object.keys(byHour)) { const dd = Math.abs(new Date(`${k}:00Z`).getTime() - t); if (dd < bestD) { bestD = dd; best = k; } }
  return bestD <= 3 * 3600000 ? byHour[best] : {};
};

const LOG = "data/sunset/forecast-log.csv";
const COLS = ["run_date", "city", "date", "sunset_local", "aod", "low", "mid", "high", "west_low", "west_mid", "west_high", "rh", "score", "label", "reason"];

async function main() {
  await mkdir("data/sunset", { recursive: true });
  try { await access(LOG); } catch { await writeFile(LOG, COLS.join(",") + "\n"); }
  let failed = 0;
  for (const city of CITIES.filter((c) => c.status !== "hidden")) {
    try {
      const tz = city.timezone, today = todayIn(tz);
      const latest = JSON.parse(await readFile(`data/latest/${city.slug}.json`, "utf8"));
      const aodAt = Object.fromEntries(latest.air.time.map((t, i) => [t, latest.air.aerosol_optical_depth[i]]));
      const { azimuth } = sunsetUTC(today, city.lat, city.lon);
      const west = pointAlong(city.lat, city.lon, azimuth, WEST_KM);
      const [here, there] = [await metno(city.lat, city.lon, tz), await metno(west.lat, west.lon, tz)];
      const days = [];
      for (let i = 0; i < DAYS; i++) {
        const date = new Date(new Date(`${today}T12:00:00Z`).getTime() + i * 86400000).toISOString().slice(0, 10);
        const sun = sunsetUTC(date, city.lat, city.lon);
        const key = localHourKey(sun.time, tz);
        const h = near(here, key), w = near(there, key);
        const x = { aod: aodAt[key] ?? null, high: h.high, mid: h.mid, low: h.low, rh: h.rh, westLow: w.low, westMid: w.mid, westHigh: w.high };
        const r = scoreSunset(x);
        days.push({ date, sunset: localClock(sun.time, tz), ...r, inputs: x });
        const f = (n, p = 0) => (typeof n === "number" ? n.toFixed(p) : "");
        await appendFile(LOG, [today, city.slug, date, localClock(sun.time, tz), f(x.aod, 3), f(x.low), f(x.mid), f(x.high), f(x.westLow), f(x.westMid), f(x.westHigh), f(x.rh), r.score, r.label, `"${r.reason}"`].join(",") + "\n");
      }
      await writeFile(`data/sunset/${city.slug}.json`, JSON.stringify({ generated_at: new Date().toISOString(), city: city.slug, name: city.name, version: "v0", west_point: west, days }, null, 1));
      console.log(`Sunset: ${city.slug}: ` + days.map((d) => `${d.date} ${d.score} ${d.label}`).join(" | "));
    } catch (err) { failed++; console.error(`Sunset: ${city.slug}: FAILED`, err); }
    await new Promise((r) => setTimeout(r, 300));
  }
  if (failed && failed === CITIES.filter((c) => c.status !== "hidden").length) process.exit(1);
}

if (import.meta.url === `file://${process.argv[1]}`) main();
