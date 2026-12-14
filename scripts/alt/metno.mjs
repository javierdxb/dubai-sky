// Fetch humidity, cloud, rain and wind from the MET Norway Locationforecast API (free, commercial use
// allowed under CC BY 4.0 / NLOD; requires an identifying User-Agent). Tested in parallel with Open-Meteo.
//
// Writes data/alt/<city>/metno/<run_date>.json with hourly local-time arrays in Open-Meteo's `hourly` shape:
// time, relative_humidity_2m, cloud_cover, cloud_cover_low_mid, precipitation, wind_speed_10m (km/h), fog.

import { mkdir, writeFile } from "node:fs/promises";
import { CITIES, todayIn } from "../../score.js";

const UA = "dubai-sky/1.0 github.com/javierdxb/dubai-sky";

const localHour = (iso, tz) => {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {
    timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23",
  }).formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day}T${p.hour}:00`;
};

export function toHourly(json, tz) {
  const out = { time: [], relative_humidity_2m: [], cloud_cover: [], cloud_cover_low_mid: [], precipitation: [], wind_speed_10m: [], fog: [] };
  for (const step of json.properties.timeseries) {
    const d = step.data.instant.details;
    const next = step.data.next_1_hours?.details ?? step.data.next_6_hours?.details ?? {};
    out.time.push(localHour(step.time, tz));
    out.relative_humidity_2m.push(d.relative_humidity ?? null);
    out.cloud_cover.push(d.cloud_area_fraction ?? null);
    const low = d.cloud_area_fraction_low, mid = d.cloud_area_fraction_medium;
    out.cloud_cover_low_mid.push(low === undefined && mid === undefined ? null : Math.max(low ?? 0, mid ?? 0));
    out.precipitation.push(next.precipitation_amount ?? 0);
    out.wind_speed_10m.push(d.wind_speed === undefined ? null : d.wind_speed * 3.6);
    out.fog.push(d.fog_area_fraction ?? null);
  }
  return out;
}

async function main() {
  let failed = 0;
  for (const city of CITIES) {
    try {
      const url = `https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=${city.lat.toFixed(4)}&lon=${city.lon.toFixed(4)}`;
      const res = await fetch(url, { headers: { "User-Agent": UA } });
      if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
      const json = await res.json();
      const hourly = toHourly(json, city.timezone);
      const dir = `data/alt/${city.slug}/metno`;
      await mkdir(dir, { recursive: true });
      await writeFile(`${dir}/${todayIn(city.timezone)}.json`, JSON.stringify({ source: "MET Norway Locationforecast 2.0", updated: json.properties.meta?.updated_at, hourly }));
      console.log(`MET Norway: ${city.slug}: ${hourly.time.length} steps`);
    } catch (err) { failed++; console.error(`MET Norway: ${city.slug}: FAILED`, err); }
    await new Promise((r) => setTimeout(r, 300)); // stay well under the rate limit
  }
  if (failed === CITIES.length) process.exit(1);
}

if (import.meta.url === `file://${process.argv[1]}`) main();
