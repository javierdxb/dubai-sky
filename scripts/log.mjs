// Daily forecast logger. Run by GitHub Actions each morning (see .github/workflows/log.yml).
//
//   node scripts/log.mjs              -> log today's 5-day forecast
//   node scripts/log.mjs --past-days 7 -> also backfill the previous 7 days
//
// Writes:
//   data/forecast-log.csv        one row per (run, target day)
//   data/raw/<date>.json         the raw API responses, so days can be re-scored with new rules

import { mkdir, writeFile, readFile, access } from "node:fs/promises";
import { CONFIG, scoreDays, apiUrls, todayIn } from "../score.js";

const args = process.argv.slice(2);
const pastIdx = args.indexOf("--past-days");
const pastDays = pastIdx >= 0 ? Math.max(0, Math.min(92, Number(args[pastIdx + 1]) || 0)) : 0;

const LOG = "data/forecast-log.csv";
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

async function main() {
  const now = new Date();
  const runDate = todayIn(CONFIG.timezone, now);
  const urls = apiUrls(CONFIG, pastDays);
  const [air, weather] = await Promise.all([getJson(urls.air), getJson(urls.weather)]);

  await mkdir("data/raw", { recursive: true });
  await writeFile(`data/raw/${runDate}.json`, JSON.stringify({ run_at_utc: now.toISOString(), urls, air, weather }));

  const from = new Date(Date.parse(`${runDate}T00:00Z`) - pastDays * 864e5).toISOString().slice(0, 10);
  const days = scoreDays(air.hourly, weather.hourly, CONFIG, {
    from, today: runDate, count: pastDays + CONFIG.days,
  });

  const rows = days.map((d) => [
    now.toISOString(), runDate, d.date, d.dayIndex, d.dayIndex < 0 ? "backfill" : "forecast", RULES_VERSION,
    d.verdict, d.level ?? "", d.reason, d.cloudy,
    round(d.values.aod, 3), round(d.values.dust, 1), round(d.values.pm25, 1), round(d.values.pm10, 1),
    round(d.values.humidity, 0), round(d.values.cloud, 0), round(d.values.wind, 1), round(d.values.rain, 1),
  ].map(csvCell).join(","));

  const header = (await exists(LOG)) ? "" : COLUMNS.join(",") + "\n";
  const previous = header ? "" : await readFile(LOG, "utf8");
  const sep = previous && !previous.endsWith("\n") ? "\n" : "";
  await writeFile(LOG, previous + sep + header + rows.join("\n") + "\n");

  console.log(`Logged ${rows.length} rows for run ${runDate} (past days: ${pastDays}).`);
  for (const d of days) console.log(`  ${d.date}  ${String(d.dayIndex).padStart(2)}  ${d.verdict.padEnd(10)} AOD ${round(d.values.aod, 2)}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
