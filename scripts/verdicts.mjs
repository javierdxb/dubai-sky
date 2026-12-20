// Small verdict files for the iPhone widget: data/verdicts/<slug>.json
// Built from the free-source forecast in data/latest/<slug>.json, with the same rules as the page.
import fs from "node:fs";
import path from "node:path";
import { CITIES, cityConfig, scoreDays, todayIn } from "../score.js";

const root = path.join(path.dirname(new URL(import.meta.url).pathname), "..", "data");
fs.mkdirSync(path.join(root, "verdicts"), { recursive: true });

for (const city of CITIES) {
  const src = path.join(root, "latest", `${city.slug}.json`);
  if (!fs.existsSync(src)) continue;
  const f = JSON.parse(fs.readFileSync(src, "utf8"));
  const cfg = cityConfig(city);
  const today = todayIn(cfg.timezone);
  const days = scoreDays(f.air, f.weather, cfg, { from: today, today }).map((d) => ({
    date: d.date,
    verdict: d.verdict,
    level: d.level,
    reason: d.reason,
    cloudy: !!d.cloudy,
    aod: d.values?.aod != null ? Math.round(d.values.aod * 1000) / 1000 : null,
    morning: d.morning ? { verdict: d.morning.verdict, level: d.morning.level, clearsBy: d.morning.clearsBy ?? null, trend: d.morning.trend } : null,
  }));
  const out = { generated_at: f.generated_at, city: city.slug, name: city.name, status: city.status, timezone: cfg.timezone, window: "10:00-16:00", days };
  fs.writeFileSync(path.join(root, "verdicts", `${city.slug}.json`), JSON.stringify(out, null, 1));
  console.log(city.slug, days.map((d) => `${d.date} ${d.verdict}`).join(" | "));
}
