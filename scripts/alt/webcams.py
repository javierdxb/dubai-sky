"""Sky colour from public webcams (Windy Webcams API), for remote calibration.

Modes:
  discover  list webcams near each city, measure each one's current image once,
            write data/webcams/candidates/<slug>.json (metadata + numbers only)
  measure   measure the selected webcams (data/webcams/selected.json) and append
            to data/webcams/<slug>/log.csv

Windy's terms: images are used only through the URLs the API returns, never stored.
The image is read in memory, reduced to a few colour numbers, and discarded.

Needs WINDY_WEBCAMS_KEY (GitHub secret) and CITIES_JSON (from score.js).
"""
import csv, io, json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from PIL import Image

API = "https://api.windy.com/webcams/api/v3/webcams"
KEY = os.environ.get("WINDY_WEBCAMS_KEY", "").strip()
ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "webcams")
UA = "gulf-skyline-calibration (github.com/javierdxb/dubai-sky)"
RADIUS_KM = 40


def get(url, headers=None, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = r.read()
    return data if raw else json.loads(data)


def api(params):
    return get(API + "?" + urllib.parse.urlencode(params), {"x-windy-api-key": KEY})


def bands(img, n=10):
    """Per horizontal band (top to bottom): brightness, saturation, blueness, texture."""
    img = img.convert("RGB")
    w, h = img.size
    px = img.load()
    out = []
    step = max(1, w // 120)
    for b in range(n):
        y0, y1 = int(h * b / n), int(h * (b + 1) / n)
        R = G = B = S = BL = 0.0
        grays = []
        cnt = 0
        for y in range(y0, y1, max(1, (y1 - y0) // 12)):
            for x in range(0, w, step):
                r, g, bb = px[x, y]
                mx, mn = max(r, g, bb), min(r, g, bb)
                R += r; G += g; B += bb
                S += 0 if mx == 0 else (mx - mn) / mx
                BL += (bb - r) / 255.0
                grays.append(0.299 * r + 0.587 * g + 0.114 * bb)
                cnt += 1
        mean_g = sum(grays) / cnt
        tex = (sum((v - mean_g) ** 2 for v in grays) / cnt) ** 0.5
        out.append({
            "bright": round((R + G + B) / (3 * cnt), 1),
            "sat": round(S / cnt, 3),
            "blue": round(BL / cnt, 3),   # (B - R) / 255: >0 bluish, ~0 white/gray
            "tex": round(tex, 1),         # low = smooth (sky), high = buildings/detail
        })
    return out


def measure_image(url):
    img = Image.open(io.BytesIO(get(url, raw=True)))
    return {"size": list(img.size), "bands": bands(img)}


def preview_url(cam):
    imgs = cam.get("images") or {}
    cur = imgs.get("current") or {}
    return cur.get("preview") or cur.get("thumbnail")


def cities():
    return json.loads(os.environ["CITIES_JSON"])


def discover():
    os.makedirs(os.path.join(ROOT, "candidates"), exist_ok=True)
    for c in cities():
        res = api({
            "nearby": f"{c['lat']},{c['lon']},{RADIUS_KM}",
            "limit": 50,
            "include": "categories,images,location,urls",
        })
        cams = []
        for cam in res.get("webcams", []):
            loc = cam.get("location") or {}
            entry = {
                "id": cam.get("webcamId"),
                "title": cam.get("title"),
                "status": cam.get("status"),
                "lastUpdatedOn": cam.get("lastUpdatedOn"),
                "categories": [k.get("id") for k in cam.get("categories") or []],
                "lat": loc.get("latitude"), "lon": loc.get("longitude"),
                "city": loc.get("city"),
                "page": (cam.get("urls") or {}).get("detail"),
            }
            url = preview_url(cam)
            if url:
                try:
                    entry["now"] = measure_image(url)
                except Exception as e:  # noqa: BLE001
                    entry["error"] = str(e)[:200]
            cams.append(entry)
            time.sleep(0.3)
        out = {"generated_at": datetime.now(timezone.utc).isoformat(), "city": c["slug"],
               "radius_km": RADIUS_KM, "total": res.get("total"), "webcams": cams}
        with open(os.path.join(ROOT, "candidates", f"{c['slug']}.json"), "w") as f:
            json.dump(out, f, indent=1)
        print(c["slug"], "found", len(cams), "of", res.get("total"))

    # Country-wide listing too, in case the nearest webcams sit outside the radius.
    for cc in ["AE", "QA", "OM", "SA"]:
        allc, offset = [], 0
        while offset < 200:
            r = api({"countries": cc, "limit": 50, "offset": offset, "include": "categories,location,urls"})
            got = r.get("webcams", [])
            for cam in got:
                loc = cam.get("location") or {}
                allc.append({"id": cam.get("webcamId"), "title": cam.get("title"), "status": cam.get("status"),
                             "lastUpdatedOn": cam.get("lastUpdatedOn"),
                             "categories": [k.get("id") for k in cam.get("categories") or []],
                             "city": loc.get("city"), "region": loc.get("region"),
                             "lat": loc.get("latitude"), "lon": loc.get("longitude"),
                             "page": (cam.get("urls") or {}).get("detail")})
            offset += 50
            if len(got) < 50:
                break
        with open(os.path.join(ROOT, "candidates", f"_country_{cc}.json"), "w") as f:
            json.dump({"total": r.get("total"), "webcams": allc}, f, indent=1)
        print(cc, "total", r.get("total"), "listed", len(allc))


FIELDS = ["run_at_utc", "local_time", "webcam_id", "status", "image_updated",
          "sky_bright", "sky_sat", "sky_blue", "hz_bright", "hz_sat", "hz_blue", "bands_json"]


def measure():
    sel_path = os.path.join(ROOT, "selected.json")
    if not os.path.exists(sel_path):
        print("No selected.json yet; run discover first.")
        return
    selected = json.load(open(sel_path))
    now = datetime.now(timezone.utc)
    for c in cities():
        picks = selected.get(c["slug"], [])
        if not picks:
            continue
        rows = []
        for p in picks:
            row = {"run_at_utc": now.isoformat(timespec="seconds"),
                   "local_time": now.astimezone(ZoneInfo(c["timezone"])).strftime("%Y-%m-%d %H:%M"),
                   "webcam_id": p["id"]}
            try:
                cam = get(f"{API}/{p['id']}?include=images", {"x-windy-api-key": KEY})
                row["status"] = cam.get("status")
                row["image_updated"] = cam.get("lastUpdatedOn")
                m = measure_image(preview_url(cam))
                b = m["bands"]
                sky = b[p.get("sky_band", 0)]
                hz = b[p.get("horizon_band", 4)]
                row.update(sky_bright=sky["bright"], sky_sat=sky["sat"], sky_blue=sky["blue"],
                           hz_bright=hz["bright"], hz_sat=hz["sat"], hz_blue=hz["blue"],
                           bands_json=json.dumps(b, separators=(",", ":")))
            except Exception as e:  # noqa: BLE001
                row["status"] = "error: " + str(e)[:120]
            rows.append(row)
        d = os.path.join(ROOT, c["slug"])
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, "log.csv")
        new = not os.path.exists(path)
        with open(path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                w.writeheader()
            w.writerows(rows)
        print(c["slug"], "measured", len(rows))


if __name__ == "__main__":
    if not KEY:
        print("WINDY_WEBCAMS_KEY not set; skipping.")
        sys.exit(0)
    {"discover": discover, "measure": measure}[sys.argv[1] if len(sys.argv) > 1 else "measure"]()
