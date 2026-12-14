// Logs the last 24 h of airport weather reports (METAR) for every city's airport,
// from NOAA's Aviation Weather Center (https://aviationweather.gov/data/api/, no key needed).
// Visibility and haze/dust/mist codes give an objective daily check of how hazy each city was.
//
//   node scripts/metar.mjs
//
// Writes:
//   data/metar/raw/<date>.json   the raw response
//   data/metar/metar-log.csv     one row per report (duplicates across runs are skipped)

import { mkdir, writeFile, readFile, access } from "node:fs/promises";
import { CITIES, todayIn } from "../score.js";

const LOG = "data/metar/metar-log.csv";
const COLUMNS = ["icao", "city", "obs_time_utc", "visibility", "weather_codes", "temp_c", "dewpoint_c", "wind_kt", "clouds", "raw"];
const exists = (p) => access(p).then(() => true, () => false);
const csvCell = (v) => {
  const s = String(v ?? "");
  return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};

// Visibility in metres: the 4-digit group of the raw report ("9999", "4000"), CAVOK = 9999,
// otherwise the API's field, which is in statute miles ("6+" = 6 miles or more).
const visibilityMetres = (raw, visib) => {
  if (/ CAVOK /.test(` ${raw} `)) return 9999;
  const m = / (\d{4})(?:NDV)? /.exec(` ${raw} `.replace(/ [0-9]{3}V[0-9]{3} /, " "));
  if (m) return Number(m[1]);
  const miles = parseFloat(String(visib ?? ""));
  return Number.isFinite(miles) ? Math.min(9999, Math.round(miles * 1609)) : "";
};
// Present-weather groups such as HZ, DU, BR, FG, SA, -RA.
const wxFromRaw = (raw) => (raw.match(/ (?:[-+]|VC)?(?:MI|BC|PR|DR|BL|SH|TS|FZ)?(?:DZ|RA|SN|SG|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS)+(?= )/g) || [])
  .map((s) => s.trim()).join(" ");

async function main() {
  const ids = CITIES.map((c) => c.icao).join(",");
  const url = `https://aviationweather.gov/api/data/metar?ids=${ids}&format=json&hours=24`;
  const res = await fetch(url, { headers: { "User-Agent": "dubai-sky (github.com/javierdxb/dubai-sky)" } });
  if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
  const reports = await res.json();
  if (!Array.isArray(reports)) throw new Error("Unexpected METAR response shape");

  const runDate = todayIn("Asia/Dubai");
  await mkdir("data/metar/raw", { recursive: true });
  await writeFile(`data/metar/raw/${runDate}.json`, JSON.stringify(reports));

  const had = await exists(LOG);
  const previous = had ? await readFile(LOG, "utf8") : "";
  const seen = new Set(previous.split("\n").map((l) => l.split(",").slice(0, 3).join(",")));

  const cityOf = Object.fromEntries(CITIES.map((c) => [c.icao, c.slug]));
  const rows = [];
  for (const r of reports) {
    const raw = String(r.rawOb ?? "");
    const icao = r.icaoId ?? raw.split(" ")[0];
    const obs = typeof r.obsTime === "number" ? new Date(r.obsTime * 1000).toISOString() : String(r.reportTime ?? "");
    const key = [icao, cityOf[icao] ?? "", obs].join(",");
    if (!raw || seen.has(key)) continue;
    seen.add(key);
    const clouds = Array.isArray(r.clouds) ? r.clouds.map((c) => `${c.cover}${c.base ?? ""}`).join(" ") : "";
    rows.push([icao, cityOf[icao] ?? "", obs, visibilityMetres(raw, r.visib), r.wxString ?? wxFromRaw(raw), r.temp, r.dewp, r.wspd, clouds, raw]
      .map(csvCell).join(","));
  }
  rows.sort();
  const sep = previous && !previous.endsWith("\n") ? "\n" : "";
  await writeFile(LOG, previous + sep + (had ? "" : COLUMNS.join(",") + "\n") + (rows.length ? rows.join("\n") + "\n" : ""));
  console.log(`METAR: ${reports.length} reports received, ${rows.length} new rows logged.`);
}

main().catch((err) => { console.error(err); process.exit(1); });
