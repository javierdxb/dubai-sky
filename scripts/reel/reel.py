"""Daily Gulf Skyline reel: a 10 s, 1080x1920 drawn video of today's sky verdict.

Usage: python3 scripts/reel/reel.py [city] [--stills]
Reads data/verdicts/<city>.json, writes out/reel/<city>-today.mp4 and a cover PNG.
--stills writes a few full-size frames to look at instead of the video.
"""
import json, os, re, subprocess, sys, datetime, math
import cairocffi as cairo

W, H, FPS, SECS = 1080, 1920, 30, 10.0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAVY = (0x0E, 0x1C, 0x2E); SUN = (0xFF, 0xC2, 0x4A); NEUTRAL = (0x7C, 0x88, 0x96); NEUTRAL_BAND = (0xA9, 0xB3, 0xBE)
# sky, horizon band, haze veil over the towers, dark ink?
LEVELS = [
    {"sky": (0x16, 0x67, 0xD0), "band": (0x6E, 0xA9, 0xEC), "veil": 0.00, "sun": 1.0, "ink": (255, 255, 255)},
    {"sky": (0x3F, 0x7F, 0xC1), "band": (0x8D, 0xB6, 0xDE), "veil": 0.12, "sun": 0.9, "ink": (255, 255, 255)},
    {"sky": (0xA9, 0xBE, 0xD2), "band": (0xD9, 0xE2, 0xEB), "veil": 0.38, "sun": 0.45, "ink": NAVY},
    {"sky": (0xA4, 0xA8, 0xAC), "band": (0xC4, 0xC6, 0xC8), "veil": 0.45, "sun": 0.0, "ink": NAVY},
]
SQUARE = [(0x16, 0x67, 0xD0), (0x3F, 0x7F, 0xC1), (0x8F, 0xA9, 0xC2), (0x9A, 0x9E, 0xA2)]

# Logo skyline (viewBox 0..100), drawn at 10.8 px a unit with y=100 at the bottom edge + 180 px.
BASE = "M0 100 L0 72.6 L7.0 72.6 L7.0 67.5 L12.0 67.5 L12.0 75.0 L19.0 75.0 L19.0 64.8 L23.0 64.8 L23.0 70.8 L30.0 70.8 L30.0 62.4 L34.0 62.4 L34.0 69.0 L42.0 69.0 L42.0 66.0 L50.0 66.0 L50.0 72.0 L56.0 72.0 L56.0 63.0 L61.0 63.0 L61.0 69.6 L68.0 69.6 L68.0 60.6 L72.0 60.6 L72.0 68.4 L79.0 68.4 L79.0 73.2 L84.0 73.2 L84.0 65.4 L90.0 65.4 L90.0 71.4 L95.0 71.4 L95.0 67.8 L100 67.8 L100 100 Z"
SPIRE = "M42 100 L42 62 L43.5 62 L43.5 50 L45 50 L45 39 L46.2 39 L46.2 29 L47 29 L47 10 L47.6 10 L47.6 29 L48.4 29 L48.4 42 L49.8 42 L49.8 54 L51.5 54 L51.5 100 Z"
S = W / 100.0
def Y(v): return H + 180 - (100 - v) * S

def rgb(c, a=1.0): return (c[0] / 255, c[1] / 255, c[2] / 255, a)
def mix(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def clamp(x): return max(0.0, min(1.0, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def span(t, a, b): return ease((t - a) / (b - a))

def path(cr, d, dy=0.0):
    pts = re.findall(r"([MLZ])\s*([\d.]*)\s*([\d.]*)", d)
    for cmd, x, y in pts:
        if cmd == "Z": cr.close_path()
        elif cmd == "M": cr.move_to(float(x) * S, Y(float(y)) + dy)
        else: cr.line_to(float(x) * S, Y(float(y)) + dy)

def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()

def text(cr, s, x, y, size, color, alpha=1.0, face="Inter", bold=False, anchor="left", scale=1.0):
    cr.save()
    cr.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    ext = cr.text_extents(s)
    if anchor == "center": x -= ext[4] / 2
    if scale != 1.0:
        cx = x + ext[4] / 2
        cr.translate(cx, y); cr.scale(scale, scale); cr.translate(-cx, -y)
    cr.set_source_rgba(*rgb(color, alpha)); cr.move_to(x, y); cr.show_text(s)
    cr.restore()
    return ext[4]

def shrink(cr, s, size, maxw):
    """Largest size up to `size` at which the line fits maxw."""
    cr.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); cr.set_font_size(size)
    return min(size, size * maxw / max(1, cr.text_extents(s)[4]))


def fit(cr, s, size, maxw, face="Inter Display", bold=True):
    cr.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    while size > 60:
        cr.set_font_size(size)
        if cr.text_extents(s)[4] <= maxw: break
        size -= 6
    return size

def day_label(iso, fmt):
    return datetime.date.fromisoformat(iso).strftime(fmt).replace(" 0", " ")

def hook_lines(data):
    """The opening line. It must be true to the forecast and readable on the very first frame."""
    today = data["days"][0]; nxt = data["days"][1:5]
    name = lambda d: day_label(d["date"], "%A")
    if today["level"] <= 1 and today.get("cloudy"): return ["Clear air", "today. Shame", "about the clouds."]
    if today["level"] <= 1:
        worse = [d for d in nxt if d["level"] >= 2]
        if worse: return ["See the view", "today, not", name(worse[0]) + "."]
        return ["Is Dubai's sky", "blue today?"]
    better = [d for d in nxt if d["level"] <= 1 and not d.get("cloudy")]
    if better: return ["Don't book", "the view today.", "Try " + name(better[0]) + "."]
    return ["Where did", "the skyline go?"]

def hhmm(v):
    return v if isinstance(v, str) and ":" in v else f"{int(v):02d}:00"

def draw(cr, t, data):
    today = data["days"][0]; nxt = data["days"][1:5]
    lv = dict(LEVELS[today["level"]])
    if today.get("cloudy") and today["level"] <= 1:     # clear air under a covered sky
        lv["sky"] = mix(lv["sky"], (0x9A, 0xA4, 0xAE), 0.6); lv["sun"] = lv["sun"] * 0.3
    c = span(t, 1.7, 2.6)                      # colour change from neutral to today's sky
    sky = mix(NEUTRAL, lv["sky"], c); band = mix(NEUTRAL_BAND, lv["band"], c)
    ink = lv["ink"] if c > 0.5 else (255, 255, 255)
    cr.set_source_rgba(*rgb(sky)); cr.paint()
    # sun rises behind the band
    if lv["sun"] > 0:
        sy = (1 - span(t, 1.8, 3.0)) * 300
        cr.set_source_rgba(*rgb(SUN, lv["sun"] * span(t, 1.8, 2.3)))
        cr.arc(80 * S, Y(57) + sy, 11 * S, 0, 2 * math.pi); cr.fill()
    rise = (1 - span(t, -0.5, 0.7)) * 200   # already standing on frame 1
    cr.set_source_rgba(*rgb(band)); cr.rectangle(0, Y(64) + rise, W, H); cr.fill()
    cr.set_source_rgba(*rgb(NAVY)); path(cr, BASE, rise); cr.fill(); path(cr, SPIRE, rise); cr.fill()
    if lv["veil"] > 0:                          # the haze laid over the towers
        g = cairo.LinearGradient(0, Y(5) + rise, 0, Y(85) + rise)
        g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(0.55, 1, 1, 1, lv["veil"] * c); g.add_color_stop_rgba(1, 1, 1, 1, lv["veil"] * c * 0.6)
        cr.set_source(g); cr.rectangle(0, 0, W, H); cr.fill()

    out = 1 - span(t, 7.9, 8.4)                # forecast leaves, end card comes
    x0 = 90
    h = 1 - span(t, 1.75, 2.05)
    if h > 0:
        lines = hook_lines(data); hs = min(fit(cr, l, 138, 830) for l in lines)
        for i, l in enumerate(lines):
            text(cr, l, x0, 400 + i * hs * 1.12, hs, (255, 255, 255), h, face="Inter Display", bold=True)
    a = span(t, 2.0, 2.4) * out
    text(cr, "DUBAI SKY TODAY", x0, 300, 40, ink, a, bold=True)
    text(cr, day_label(today["date"], "%a %d %b") + " · 10:00–16:00", x0, 356, 40, ink, a * 0.85)
    word = today["verdict"]
    size = fit(cr, word, 210, W - 2 * x0)
    pa = span(t, 2.1, 2.5) * out
    text(cr, word, x0, 558, size, ink, pa, face="Inter Display", bold=True, scale=0.9 + 0.1 * pa if out == 1 else 1.0)
    why = today["reason"] + ((", but cloudy" if today["level"] <= 1 else ", clouds") if today.get("cloudy") else "")
    text(cr, why, x0, 636, shrink(cr, why, 56, 860), ink, span(t, 2.5, 3.0) * out)
    m = today.get("morning") or {}
    if m.get("verdict") and m["verdict"] != word:
        line = "Morning: " + m["verdict"].lower() + (", clears by " + hhmm(m["clearsBy"]) if m.get("clearsBy") else "")
        text(cr, line, x0, 696, 40, ink, span(t, 3.0, 3.5) * out * 0.9)

    # next days panel
    p = span(t, 4.6, 5.3) * out
    if p > 0:
        py = 730 + (1 - p) * 60; ph = 4 * 86 + 110
        cr.set_source_rgba(1, 1, 1, p); rrect(cr, x0 - 30, py, W - 2 * x0 + 60, ph, 36); cr.fill()
        text(cr, "Next days", x0 + 10, py + 66, 38, NAVY, p, bold=True)
        for i, d in enumerate(nxt):
            ry = py + 140 + i * 86; ra = clamp((t - 5.0 - i * 0.18) / 0.35) * out
            text(cr, day_label(d["date"], "%a"), x0 + 10, ry, 42, NAVY, ra, bold=True)
            cr.set_source_rgba(*rgb(SQUARE[d["level"]], ra)); rrect(cr, x0 + 130, ry - 34, 42, 42, 11); cr.fill()
            text(cr, d["verdict"], x0 + 194, ry, 42, NAVY, ra, bold=True)
            clouds = ", clouds" if d.get("cloudy") else ""
            why = d["reason"].replace("Humid air thickens the haze", "Humid, thicker haze") + clouds
            text(cr, why, x0 + 440, ry, shrink(cr, why, 36, 415), (0x4A, 0x5A, 0x70), ra)

    # end card
    e = span(t, 8.3, 8.9)
    if e > 0:
        ey = 340 + (1 - e) * 40; tile = 220
        cr.save(); rrect(cr, W / 2 - tile / 2, ey, tile, tile, 52); cr.clip()
        k = tile / 100.0
        cr.translate(W / 2 - tile / 2, ey); cr.scale(k, k)
        cr.set_source_rgba(*rgb(LEVELS[0]["sky"], e)); cr.paint()
        cr.set_source_rgba(*rgb(SUN, e)); cr.arc(80, 59, 10, 0, 2 * math.pi); cr.fill()
        cr.set_source_rgba(*rgb(LEVELS[0]["band"], e)); cr.rectangle(0, 64, 100, 36); cr.fill()
        cr.set_source_rgba(*rgb(NAVY, e))
        for d in (BASE, SPIRE):
            for cmd, x, y in re.findall(r"([MLZ])\s*([\d.]*)\s*([\d.]*)", d):
                if cmd == "Z": cr.close_path()
                elif cmd == "M": cr.move_to(float(x), float(y))
                else: cr.line_to(float(x), float(y))
            cr.fill()
        cr.restore()
        cr.set_source_rgba(1, 1, 1, 0.9 * e); cr.set_line_width(6); rrect(cr, W / 2 - tile / 2, ey, tile, tile, 52); cr.stroke()
        text(cr, "Gulf Skyline", W / 2, ey + tile + 110, 84, ink, e, face="Inter Display", bold=True, anchor="center")
        text(cr, "Tomorrow's sky, every morning", W / 2, ey + tile + 180, 40, ink, e * 0.9, anchor="center")
        cr.set_source_rgba(*rgb(NAVY, 0.92 * e)); rrect(cr, W / 2 - 300, ey + tile + 240, 600, 96, 48); cr.fill()
        text(cr, "thegulfskyline.com", W / 2, ey + tile + 302, 42, (255, 255, 255), e, bold=True, anchor="center")

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    city = args[0] if args else "dubai"
    data = json.load(open(os.path.join(ROOT, "data", "verdicts", city + ".json")))
    outdir = os.path.join(ROOT, "out", "reel"); os.makedirs(outdir, exist_ok=True)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    def frame(t):
        cr = cairo.Context(surf); cr.set_antialias(cairo.ANTIALIAS_BEST); draw(cr, t, data); surf.flush()
    if "--stills" in sys.argv:
        for t in (0.0, 1.5, 2.3, 3.6, 6.5, 9.5):
            frame(t); surf.write_to_png(os.path.join(outdir, f"still-{t:.1f}.png"))
        return
    frame(6.5); surf.write_to_png(os.path.join(outdir, city + "-cover.png"))
    final = os.path.join(outdir, city + "-today.mp4"); tmp = final[:-4] + ".part.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           # Instagram can stall on a video with no audio track, so add a silent one
                           "-f", "lavfi", "-t", str(SECS), "-i", "anullsrc=r=48000:cl=stereo",
                           "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    for i in range(int(SECS * FPS)):
        frame(i / FPS); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close()
    if ff.wait() != 0: sys.exit("ffmpeg failed")
    os.replace(tmp, final); print(final)

if __name__ == "__main__":
    main()
