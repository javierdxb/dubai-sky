"""Measured haze (AOD) from NASA AERONET sun photometers near each city.

Modes:
  probe   find AERONET sites within RADIUS_KM of each city and check which are reporting
          recently -> data/aeronet/probe.json
  log     daily: fetch the last few days for the chosen sites (data/aeronet/sites.json)
          -> data/aeronet/<site>.csv (daily mean of the 10:00-16:00 local window)

AOD at 550 nm is interpolated from 500 nm using the 440-870 Angstrom exponent,
to compare with the CAMS forecast (which is at 550 nm).
Needs CITIES_JSON (from score.js). No key needed.
"""
import csv, io, json, math, os, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BASE = "https://aeronet.gsfc.nasa.gov"
ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "aeronet")
UA = "gulf-skyline-calibration (github.com/javierdxb/dubai-sky)"
RADIUS_KM = 250


def get_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def km(a_lat, a_lon, b_lat, b_lon):
    p = math.pi / 180
    d = (math.sin((b_lat - a_lat) * p / 2) ** 2 +
         math.cos(a_lat * p) * math.cos(b_lat * p) * math.sin((b_lon - a_lon) * p / 2) ** 2)
    return 12742 * math.asin(math.sqrt(d))


def sites_list():
    txt = get_text(f"{BASE}/aeronet_locations_v3.txt")
    out = []
    for line in txt.splitlines():
        parts = line.strip().split(",")
        if len(parts) < 4:
            continue
        try:
            out.append({"site": parts[0], "lon": float(parts[1]), "lat": float(parts[2]), "elev": float(parts[3])})
        except ValueError:
            continue
    return out


def fetch(site, start, end, level="AOD15"):
    """All points (AVG=10) between two dates; returns list of dicts with utc, aod500, alpha, aod550."""
    q = {"site": site, "year": start.year, "month": start.month, "day": start.day,
         "year2": end.year, "month2": end.month, "day2": end.day,
         level: 1, "AVG": 10, "if_no_html": 1}
    txt = get_text(f"{BASE}/cgi-bin/print_web_data_v3?" + urllib.parse.urlencode(q))
    lines = txt.splitlines()
    hdr = next((i for i, l in enumerate(lines) if "Date(dd:mm:yyyy)" in l), None)
    if hdr is None:
        return []
    rows = []
    for r in csv.DictReader(io.StringIO("\n".join(lines[hdr:]))):
        try:
            a500 = float(r.get("AOD_500nm", -999))
            alpha = float(r.get("440-870_Angstrom_Exponent", -999))
            d, m, y = r["Date(dd:mm:yyyy)"].split(":")
            t = r["Time(hh:mm:ss)"]
        except (KeyError, ValueError, AttributeError):
            continue
        if a500 < 0:
            continue
        a550 = a500 * (550 / 500) ** (-alpha) if alpha > -10 else a500
        rows.append({"utc": f"{y}-{m}-{d}T{t}Z", "aod500": a500, "alpha": alpha if alpha > -10 else None,
                     "aod550": round(a550, 4)})
    return rows


def cities():
    return json.loads(os.environ["CITIES_JSON"])


def probe():
    os.makedirs(ROOT, exist_ok=True)
    allsites = sites_list()
    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=30)
    result = {"generated_at": datetime.now(timezone.utc).isoformat(), "radius_km": RADIUS_KM, "cities": {}}
    checked = {}
    for c in cities():
        near = sorted(({**s, "km": round(km(c["lat"], c["lon"], s["lat"], s["lon"]))} for s in allsites),
                      key=lambda s: s["km"])
        near = [s for s in near if s["km"] <= RADIUS_KM]
        entries = []
        for s in near:
            if s["site"] not in checked:
                info = {}
                for level in ("AOD15", "AOD10"):
                    try:
                        pts = fetch(s["site"], start, end, level)
                    except Exception as e:  # noqa: BLE001
                        info[level] = {"error": str(e)[:150]}
                        continue
                    days = sorted({p["utc"][:10] for p in pts})
                    info[level] = {"points": len(pts), "days": len(days), "last": days[-1] if days else None,
                                   "recent_days": days[-5:]}
                checked[s["site"]] = info
            entries.append({**s, **checked[s["site"]]})
        result["cities"][c["slug"]] = entries
        print(c["slug"], [(e["site"], e["km"], e.get("AOD15", {}).get("last"), e.get("AOD10", {}).get("last")) for e in entries])
    with open(os.path.join(ROOT, "probe.json"), "w") as f:
        json.dump(result, f, indent=1)


def log():
    path = os.path.join(ROOT, "sites.json")
    if not os.path.exists(path):
        print("No sites.json yet; run probe first.")
        return
    chosen = json.load(open(path))
    tz_of = {c["slug"]: c["timezone"] for c in cities()}
    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=int(os.environ.get("AERONET_DAYS", "4")))
    for slug, sites in chosen.items():
        if slug.startswith("_"):
            continue
        tz = ZoneInfo(tz_of[slug])
        for site in sites:
            for level in ("AOD15", "AOD10"):
                try:
                    pts = fetch(site, start, end, level)
                except Exception as e:  # noqa: BLE001
                    print(site, level, "error", e)
                    continue
                days = {}
                for p in pts:
                    lt = datetime.fromisoformat(p["utc"].replace("Z", "+00:00")).astimezone(tz)
                    if 10 <= lt.hour < 16:
                        days.setdefault(lt.date().isoformat(), []).append(p)
                out = os.path.join(ROOT, f"{site}.csv")
                existing = {}
                if os.path.exists(out):
                    for r in csv.DictReader(open(out)):
                        existing[(r["date"], r["level"])] = r
                for d, ps in days.items():
                    a = [p["aod550"] for p in ps]
                    al = [p["alpha"] for p in ps if p["alpha"] is not None]
                    existing[(d, level)] = {"date": d, "level": level, "city": slug, "points": len(ps),
                                            "aod550_mean": round(sum(a) / len(a), 3),
                                            "aod550_min": round(min(a), 3), "aod550_max": round(max(a), 3),
                                            "angstrom_mean": round(sum(al) / len(al), 2) if al else ""}
                with open(out, "w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=["date", "level", "city", "points", "aod550_mean",
                                                      "aod550_min", "aod550_max", "angstrom_mean"])
                    w.writeheader()
                    for k in sorted(existing):
                        w.writerow(existing[k])
                print(site, level, "days", sorted(days))


if __name__ == "__main__":
    {"probe": probe, "log": log}[sys.argv[1] if len(sys.argv) > 1 else "log"]()
