// Daily forecast logger. Run by GitHub Actions each morning (see .github/workflows/log.yml).
//
//   node scripts/log.mjs                          -> log today's 5-day forecast for every city
//   node scripts/log.mjs --past-days 14           -> also backfill the previous 14 days
//   node scripts/log.mjs --only doha,riyadh       -> only these cities (slugs from CITIES)
//
// Writes, per city:
//   Dubai:  data/forecast-log.csv and data/raw/<date>.json   (original paths, unchanged)
//   Others: data/cities/<slug>/forecast-log.csv and data/cities/<slug>/raw/<date>.json

import { mkdir, writeFile, readFile, access } from "node:fs/promises";
import { CITIES, cityConfig, scoreDays, apiUrls, todayIn } from "../score.js";

const args = process.argv.slice(2);
const argVal = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined; };
const pastDays = Math.max(0, Math.min(92, Number(argVal("--past-days")) || 0));
const only = (argVal("--only") || "").split(",").map((s) => s.trim()).filter(Boolean);

const COLUMNS = [
  "run_at_utc", "run_date", "target_date", "lead_days", "source", "rules",
  "verdict", "level", "reason", "cloudy",
  "aod", "dust", "pm2_5", "pm10", "humidity", "cloud", "wind", "rain_24h",
];
const RULES_VERSION = "v1";

const exists = (p) => access(p).then(() => true, () => false);
const round = (x, d) => (x === null || x === undefined ? "" : Number(x.toFixed(d)));
const csvCell = (v) => {
  const s = String(v ?? "");
  return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};

async function getJson(url, tries = 3) {
  for (let i = 1; ; i++) {
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
      return await res.json();
    } catch (err) {
      if (i >= tries) throw err;
      await new Promise((r) => setTimeout(r, 5000 * i));
    }
  }
}

const paths = (city) => city.slug === "dubai"
  ? { dir: "data", log: "data/forecast-log.csv", raw: "data/raw" }
  : { dir: `data/cities/${city.slug}`, log: `data/cities/${city.slug}/forecast-log.csv`, raw: `data/cities/${city.slug}/raw` };

async function logCity(city, now) {
  const cfg = cityConfig(city);
  const p = paths(city);
  const runDate = todayIn(cfg.timezone, now);
  const urls = apiUrls(cfg, pastDays);
  const [air, weather] = await Promise.all([getJson(urls.air), getJson(urls.weather)]);

  await mkdir(p.raw, { recursive: true });
  await writeFile(`${p.raw}/${runDate}.json`, JSON.stringify({ run_at_utc: now.toISOString(), city: city.slug, urls, air, weather }));

  const from = new Date(Date.parse(`${runDate}T00:00Z`) - pastDays * 864e5).toISOString().slice(0, 10);
  const days = scoreDays(air.hourly, weather.hourly, cfg, { from, today: runDate, count: pastDays + cfg.days });

  const rows = days.map((d) => [
    now.toISOString(), runDate, d.date, d.dayIndex, d.dayIndex < 0 ? "backfill" : "forecast", RULES_VERSION,
    d.verdict, d.level ?? "", d.reason, d.cloudy,
    round(d.values.aod, 3), round(d.values.dust, 1), round(d.values.pm25, 1), round(d.values.pm10, 1),
    round(d.values.humidity, 0), round(d.values.cloud, 0), round(d.values.wind, 1), round(d.values.rain, 1),
  ].map(csvCell).join(","));

  const had = await exists(p.log);
  const previous = had ? await readFile(p.log, "utf8") : "";
  const sep = previous && !previous.endsWith("\n") ? "\n" : "";
  await writeFile(p.log, previous + sep + (had ? "" : COLUMNS.join(",") + "\n") + (rows.length ? rows.join("\n") + "\n" : ""));

  console.log(`${city.slug}: logged ${rows.length} rows for run ${runDate} (past days: ${pastDays}).`);
  for (const d of days) console.log(`  ${d.date}  ${String(d.dayIndex).padStart(3)}  ${d.verdict.padEnd(10)} AOD ${round(d.values.aod, 2)}`);
}

async function main() {
  const now = new Date();
  const cities = only.length ? CITIES.filter((c) => only.includes(c.slug)) : CITIES;
  if (!cities.length) throw new Error(`No city matches --only ${only.join(",")}`);
  let failed = 0;
  for (const city of cities) {
    try { await logCity(city, now); }
    catch (err) { failed++; console.error(`${city.slug}: FAILED`, err); }
  }
  // One city failing should not lose the others; fail the run only if every city failed.
  if (failed === cities.length) process.exit(1);
}

main();
