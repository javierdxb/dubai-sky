// Score each city with the free sources (CAMS via ADS + MET Norway) using the same rules as the main log,
// so the two can be compared before switching. Rain in the previous 24 h comes from the previous run's
// MET Norway file, since the forecast API has no past data.
//
// Writes data/alt/<city>/forecast-log.csv (same columns as the main log plus dust_aod and cloud_low_mid).

import { readFile, writeFile, access, mkdir } from "node:fs/promises";
import { CITIES, cityConfig, scoreDays, todayIn } from "../../score.js";

const exists = (p) => access(p).then(() => true, () => false);
const round = (x, d) => (x === null || x === undefined || Number.isNaN(x) ? "" : Number(x.toFixed(d)));
const csvCell = (v) => { const s = String(v ?? ""); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
const mean = (xs) => { const v = xs.filter((x) => typeof x === "number"); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
const COLUMNS = ["run_at_utc", "run_date", "target_date", "lead_days", "source", "rules", "verdict", "level", "reason", "cloudy",
  "aod", "dust", "pm2_5", "pm10", "humidity", "cloud", "wind", "rain_24h", "dust_aod", "cloud_low_mid"];

const prevDay = (d) => new Date(Date.parse(`${d}T00:00Z`) - 864e5).toISOString().slice(0, 10);
const readJson = async (p) => (await exists(p)) ? JSON.parse(await readFile(p, "utf8")) : null;

async function logCity(city, now) {
  const cfg = cityConfig(city);
  const runDate = todayIn(cfg.timezone, now);
  const base = `data/alt/${city.slug}`;
  const cams = await readJson(`${base}/cams/${runDate}.json`);
  const met = await readJson(`${base}/metno/${runDate}.json`);
  if (!cams || !met) { console.log(`alt: ${city.slug}: missing ${!cams ? "CAMS" : ""} ${!met ? "MET Norway" : ""}; skipped`); return; }

  // Prepend earlier hours from the previous run so "rain in the previous 24 h" is available for today.
  const prev = await readJson(`${base}/metno/${prevDay(runDate)}.json`);
  const w = structuredClone(met.hourly);
  if (prev) {
    const first = w.time[0];
    const keys = Object.keys(w);
    const idx = prev.hourly.time.map((t, i) => [t, i]).filter(([t]) => t < first);
    for (const k of keys) w[k] = idx.map(([, i]) => prev.hourly[k]?.[i] ?? null).concat(w[k]);
  }

  // scoreDays reads air.dust in ug/m3; CAMS via ADS gives dust as optical depth instead, so the dust rule
  // is off here and dust_aod is logged for calibration.
  const air = { ...cams.hourly, dust: cams.hourly.time.map(() => null) };
  const days = scoreDays(air, w, cfg, { from: runDate, today: runDate, count: cfg.days });

  // The file the page reads in "file" data mode (config.js), once the site moves off Open-Meteo.
  await mkdir("data/latest", { recursive: true });
  await writeFile(`data/latest/${city.slug}.json`, JSON.stringify({
    generated_at: now.toISOString(), city: city.slug,
    source: "CAMS global forecast (Copernicus ADS) + MET Norway Locationforecast",
    air, weather: w,
  }));

  const inWin = (t, d) => t.startsWith(d) && Number(t.slice(11, 13)) >= cfg.windowStart && Number(t.slice(11, 13)) < cfg.windowEnd;
  const rows = days.map((d) => {
    const dustAod = mean(cams.hourly.time.map((t, i) => (inWin(t, d.date) ? cams.hourly.dust_aod[i] : undefined)));
    const lowMid = mean(w.time.map((t, i) => (inWin(t, d.date) ? w.cloud_cover_low_mid[i] : undefined)));
    return [now.toISOString(), runDate, d.date, d.dayIndex, "forecast-alt", "v1", d.verdict, d.level ?? "", d.reason, d.cloudy,
      round(d.values.aod, 3), "", round(d.values.pm25, 1), round(d.values.pm10, 1), round(d.values.humidity, 0),
      round(d.values.cloud, 0), round(d.values.wind, 1), round(d.values.rain, 1), round(dustAod, 3), round(lowMid, 0)]
      .map(csvCell).join(",");
  });
  const p = `${base}/forecast-log.csv`;
  const had = await exists(p);
  const previous = had ? await readFile(p, "utf8") : "";
  const sep = previous && !previous.endsWith("\n") ? "\n" : "";
  await writeFile(p, previous + sep + (had ? "" : COLUMNS.join(",") + "\n") + (rows.length ? rows.join("\n") + "\n" : ""));
  console.log(`alt: ${city.slug}: ${rows.length} rows`);
}

const now = new Date();
for (const city of CITIES) {
  try { await logCity(city, now); } catch (err) { console.error(`alt: ${city.slug}: FAILED`, err); }
}
