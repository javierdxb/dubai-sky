"""Dusty, episode 3: New Year's Eve. Dusty talks to camera. Usage: python3 nye.py [--stills]
The ending follows the live forecast for 31 December (data/verdicts/dubai.json)."""
import sys, os, math, random, json, subprocess
stills = "--stills" in sys.argv; sys.argv = ["x", "am_michael"]
import ep1 as E
from ep1 import *
FC = next((d for d in json.load(open("/home/claude/dubai-sky/data/verdicts/dubai.json"))["days"] if d["date"] == "2026-12-31"), {"level": 2, "verdict": "Milky", "reason": "Moderate haze"})
COMING = FC["level"] >= 2; TAG = "yes" if COMING else "no"
LINES = [("a", "You paid seventeen hundred and fifty dirhams for New Year's Eve?"), ("b", "Cute. I'm coming for free."),
         ("c", "They close the roads at four."), ("d", "I don't use roads."), ("e", "And my seat? Right in front of yours."),
         ("f" + TAG, "Check the app. I'm on the list." if COMING else "Check the app. Oh. I'm not on the list."),
         ("g", "Now warn whoever bought the tickets.") if COMING else ("h", "Send this to whoever bought the tickets.")]
GAP = [.12, .22, .06, .22, .5, .3, .55]
def voices():
    todo = [l for l in LINES if not os.path.exists(f"nye-{l[0]}.wav")]
    if todo:
        from kokoro_onnx import Kokoro
        k = Kokoro("kokoro.onnx", "voices.bin")
        for key, s in todo:
            a, sr = k.create(s, voice="am_michael", speed=1.12, lang="en-us"); nz = np.where(np.abs(a) > .012)[0]; sf.write(f"nye-{key}.wav", a[max(0, nz[0] - 300):nz[-1] + 1200], sr)
    t = .04; at = []; clips = []
    for (key, s), g in zip(LINES, GAP):
        a, _ = sf.read(f"nye-{key}.wav"); clips.append(a / np.abs(a).max()); at.append((t, t + len(a) / SR)); t += len(a) / SR + g
    return clips, at, t
CL, AT, TOTAL = voices()
C2, C3, C4, C5 = AT[2][0] - .1, AT[4][0] - .12, AT[5][0] - .12, AT[6][0] - .1
ENV = np.zeros(int(TOTAL * FPS) + 2)
for a, (t0, t1) in zip(CL, AT):
    for i in range(int(t0 * FPS), min(len(ENV), int(t1 * FPS) + 1)):
        j = int((i / FPS - t0) * SR); w = a[max(0, j - 500):j + 500]; ENV[i] = min(1, 4.2 * float(np.sqrt(np.mean(w ** 2)))) if len(w) else 0
def mouth(t):
    i = int(t * FPS); return float(np.mean(ENV[max(0, i - 1):i + 2]))

DUSK, GLOW, DARK = (0x14, 0x20, 0x45), (0xC9, 0x7B, 0x5A), (0x0B, 0x14, 0x26)
def night(cr, haze=0.0):
    sky(cr, DUSK, GLOW)
    rnd = random.Random(3)
    for i in range(40): cr.arc(rnd.random() * W, rnd.random() * 800, 1.5 + rnd.random() * 2, 0, 6.29); cr.set_source_rgba(1, 1, 1, .55 * (1 - haze)); cr.fill()
    city(cr, DARK, -250); cr.rectangle(0, 1660, W, 400); cr.fill()
    rnd = random.Random(8)                                              # lit windows
    for i in range(150):
        x, y = rnd.random() * W, 1520 + rnd.random() * 330; cr.rectangle(x, y, 8, 11); cr.set_source_rgba(1, .84, .5, .55); cr.fill()
def firework(cr, x, y, t, t0, color, size=230):
    q = (t - t0) / 1.1
    if not 0 < q < 1: return
    e = 1 - (1 - q) ** 3
    for i in range(16):
        a = i / 16 * 6.283; x0, y0 = math.cos(a) * size * e * .55, math.sin(a) * size * e * .55; x1, y1 = math.cos(a) * size * e, math.sin(a) * size * e + 60 * q * q
        cr.move_to(x + x0, y + y0); cr.line_to(x + x1, y + y1); cr.set_source_rgba(*rgb(color, 1 - q)); cr.set_line_width(9 * (1 - q) + 2); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
def crowd(cr, t, phones=False):
    rnd = random.Random(5); cols = [(0x2B, 0x3A, 0x57), (0x35, 0x2F, 0x4E), (0x24, 0x33, 0x4B)]
    for row in range(2):
        for i in range(8):
            x = 30 + i * 150 + row * 70; y = 1640 + row * 130 + rnd.random() * 40 + math.sin(t * 3 + i + row) * 6; c = cols[(i + row) % 3]
            if phones and (i + row) % 3 == 0:
                cr.set_line_width(26); cr.set_source_rgba(*rgb(c)); cr.move_to(x + 40, y + 70); cr.line_to(x + 56, y - 130); cr.stroke(); rrect(cr, x + 22, y - 235, 70, 118, 12); cr.set_source_rgba(*rgb((8, 12, 20))); cr.fill(); rrect(cr, x + 28, y - 228, 58, 104, 8); cr.set_source_rgba(*rgb(BODY)); cr.fill()
            cr.arc(x, y, 62, 0, 6.29); cr.set_source_rgba(*rgb(c)); cr.fill(); rrect(cr, x - 95, y + 50, 190, 400, 70); cr.fill()
def ticket(cr, x, y, a, s=1):
    cr.save(); cr.translate(x, y); cr.rotate(a); cr.scale(s, s); rrect(cr, -205, -115, 410, 230, 24); cr.set_source_rgba(*rgb((0xFB, 0xF4, 0xE2))); cr.fill()
    rrect(cr, -205, -115, 410, 58, 24); cr.set_source_rgba(*rgb(BLUE)); cr.fill(); cr.rectangle(-205, -85, 410, 28); cr.fill()
    text(cr, "NYE TICKET", 0, -72, 34, WHITE, 1, bold=True, anchor="center"); text(cr, "AED 1,750", 0, 30, 72, NAVY, 1, face="Inter Display", bold=True, anchor="center"); text(cr, "31 Dec, admit one", 0, 80, 30, (0x4A, 0x5A, 0x70), 1, anchor="center"); cr.restore()
def hook(cr, lines, color=WHITE, size=112):
    hs = min(fit(cr, l, size, 830) for l in lines)
    for i, l in enumerate(lines): text(cr, l, 90, 340 + i * hs * 1.1, hs, color, 1, face="Inter Display", bold=True)
def cap(cr, t):
    for (key, s), (a, b) in zip(LINES, AT):
        if a - .03 <= t < b + .1:
            w = s.split(); parts = [w[i:i + 4] for i in range(0, len(w), 4)]
            if len(parts) > 1 and len(parts[-1]) == 1: tail = parts.pop(); parts[-1] = parts[-1] + tail
            n = [sum(len(q) + 1 for q in p) for p in parts]; f = clamp((t - a) / (b - a)) * sum(n); i = 0
            while i < len(parts) - 1 and f > sum(n[:i + 1]): i += 1
            line = " ".join(parts[i]); cr.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(56); wd = cr.text_extents(line)[4]
            rrect(cr, W / 2 - wd / 2 - 34, 1362, wd + 68, 100, 32); cr.set_source_rgba(*rgb((0x0A, 0x14, 0x24), .9)); cr.fill(); text(cr, line, W / 2, 1431, 56, SUN if key in ("b", "d") else WHITE, 1, bold=True, anchor="center"); return
def s1(cr, t):
    night(cr); crowd(cr, t); lean = span(t, AT[1][0] - .1, AT[1][0] + .25)
    dusty(cr, 620 - lean * 50, 985, 262 + lean * 26, t, 1, look=(-.8 + lean * .8, .5 - lean * .4), wave=0, talk=mouth(t), hat=True)
    ticket(cr, 250, 1195 + lean * 20 + math.sin(t * 5) * 6, -.12 + lean * .1, .92)
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(44); cr.set_source_rgba(*rgb((0xC8, 0x8E, 0x66))); cr.move_to(190, 1660); cr.line_to(225, 1305 + lean * 20); cr.stroke()
    hook(cr, ["1,750 AED for", "New Year's Eve?"])
def s2(cr, t):
    night(cr); cr.rectangle(0, 1290, W, 700); cr.set_source_rgba(*rgb((0x2A, 0x30, 0x3C))); cr.fill()
    for i in range(6): cr.rectangle(i * 210 - 40, 1610, 120, 14); cr.set_source_rgba(1, 1, 1, .5); cr.fill()
    for i, c in enumerate(((0xD8, 0x4A, 0x3A), (0xF0, 0xF0, 0xF0), (0x3F, 0x7F, 0xC1))):   # queue of cars
        x = -40 + i * 215 - 25 * math.sin(t * 9 + i) * .1; rrect(cr, x + 40, 1475, 120, 70, 26); cr.set_source_rgba(*rgb(c)); cr.fill(); rrect(cr, x, 1520, 200, 74, 24); cr.fill()
        for wx in (48, 152): cr.arc(x + wx, 1596, 23, 0, 6.29); cr.set_source_rgba(*rgb((12, 14, 20))); cr.fill()
        cr.arc(x + 194, 1550, 9, 0, 6.29); cr.set_source_rgba(1, .9, .5, 1); cr.fill()
    bx = 770
    for lx in (bx - 90, bx + 170): cr.rectangle(lx, 1230, 22, 370); cr.set_source_rgba(.85, .86, .9, 1); cr.fill()
    cr.save(); rrect(cr, bx - 140, 1240, 370, 88, 14); cr.set_source_rgb(1, 1, 1); cr.fill_preserve(); cr.clip()
    for i in range(7): cr.move_to(bx - 180 + i * 90, 1328); cr.line_to(bx - 130 + i * 90, 1328); cr.line_to(bx - 85 + i * 90, 1240); cr.line_to(bx - 135 + i * 90, 1240); cr.close_path(); cr.set_source_rgba(.86, .22, .18, 1); cr.fill()
    cr.restore(); rrect(cr, bx - 140, 1080, 370, 130, 18); cr.set_source_rgba(*rgb(SUN)); cr.fill(); text(cr, "ROAD CLOSED", bx + 45, 1135, 46, NAVY, 1, bold=True, anchor="center"); text(cr, "from 4 pm", bx + 45, 1185, 38, NAVY, 1, anchor="center")
    q = ease(clamp((t - C2) / (C3 - C2))); dusty(cr, 250 + q * 470, 850 - math.sin(q * 3.14) * 45, 182, t, 1, look=(.5 - q, .5), wave=span(t, AT[3][0], AT[3][0] + .2), talk=mouth(t), hat=True)
    hook(cr, ["1,750 AED for", "New Year's Eve?"])
COLS = [(0xFF, 0xC2, 0x4A), (0xFF, 0x6B, 0x5E), (0x7F, 0xC4, 0xF0), (0xC7, 0x8B, 0xFF)]
def s3(cr, t):
    k = t - C3; night(cr, .7)
    for i, (x, y) in enumerate(((140, 760), (930, 700), (200, 1060), (940, 1090), (540, 560), (120, 620), (900, 880))): firework(cr, x, y, t, C3 + .05 + i * .24, COLS[i % 4], 260)
    g = cairo.LinearGradient(0, 500, 0, 1700); g.add_color_stop_rgba(0, *rgb(BODY, .12)); g.add_color_stop_rgba(1, *rgb(BODY, .55)); cr.set_source(g); cr.paint()
    dusty(cr, 540, 1020, 300 * pop(t, C3 - .05, .4) + .1, t, 1, look=(0, .1), wave=1, talk=mouth(t), hat=True); crowd(cr, t, True)
    hook(cr, ["1,750 AED for", "this view."], SUN)
def s4(cr, t):
    sky(cr, *((GRAY_SKY, GRAY_LOW) if COMING else (BLUE, BLUE_LOW))); city(cr, (0x55, 0x62, 0x70) if COMING else NAVY, 150, spire=False); k = pop(t, C4 + .02, .4); hit = span(t, AT[5][0] + .75, AT[5][0] + 1.0)
    grin = 1 if COMING else 1 - hit
    dusty(cr, 780, 1195, 146, t, grin, look=(-.6, -.6), arms=False, talk=mouth(t) if grin > .5 else None, hat=True)
    y = 330 + (1 - k) * 1400; rrect(cr, 90, y, 800, 610, 60); cr.set_source_rgba(1, 1, 1, 1); cr.fill()
    text(cr, "Dubai", 150, y + 100, 60, NAVY, 1, face="Inter Display", bold=True); text(cr, "Thu 31 Dec, daytime", 150, y + 158, 42, (0x4A, 0x5A, 0x70), 1)
    c = R.SQUARE[FC["level"]]; z = 1 + .06 * math.sin(clamp(hit) * 3.14); cr.save(); cr.translate(490, y + 350); cr.scale(z, z); cr.translate(-490, -(y + 350)); rrect(cr, 140, y + 215, 700, 250, 44); cr.set_source_rgba(*rgb(c)); cr.fill()
    text(cr, FC["verdict"], 490, y + 345, fit(cr, FC["verdict"], 130, 620), WHITE, 1, face="Inter Display", bold=True, anchor="center"); text(cr, FC["reason"], 490, y + 415, 46, WHITE, 1, anchor="center"); cr.restore()
    text(cr, "Forecast can still change", 490, y + 545, 38, (0x4A, 0x5A, 0x70), 1, anchor="center")
def s5(cr, t):
    lv = R.LEVELS[0]; sky(cr, BLUE, BLUE_LOW); cr.arc(80 * S, Y(57), 11 * S, 0, 6.29); cr.set_source_rgba(*rgb(SUN)); cr.fill(); cr.rectangle(0, Y(64), W, H); cr.set_source_rgba(*rgb(lv["band"])); cr.fill(); city(cr, NAVY)
    hook(cr, ["Who bought", "the tickets?"], WHITE, 150); e = pop(t, C5 + .25)
    if e > 0: cr.save(); cr.translate(W / 2 - 60, 720); cr.scale(e, e); rrect(cr, -330, -56, 660, 112, 56); cr.set_source_rgba(1, 1, 1, 1); cr.fill(); text(cr, "thegulfskyline.com", 0, 17, 50, NAVY, 1, bold=True, anchor="center"); cr.restore()
    text(cr, "Beta. Link in bio.", W / 2 - 60, 845, 40, WHITE, clamp(e), anchor="center"); dusty(cr, 250, 1150, 152, t, 1 if COMING else 0, look=(.6, -.5), wave=1, talk=mouth(t) if COMING else None, hat=True)
def draw(cr, t):
    (s1 if t < C2 else s2 if t < C3 else s3 if t < C4 else s4 if t < C5 else s5)(cr, t)
    wipe(cr, t, C4, BODY, 1); wipe(cr, t, C5, BLUE, 2); cap(cr, t)
def sound(out):
    n = int(TOTAL * SR); v = np.zeros(n); m = np.zeros(n); fx = np.zeros(n); rng = np.random.default_rng(2)
    for a, (t0, _) in zip(CL, AT): i = int(t0 * SR); a = a[:n - i]; v[i:i + len(a)] += a * .82
    def tone(buf, at, f, d, g, dec=6):
        i = int(at * SR); L = min(int(d * SR), n - i)
        if L > 0: x = np.arange(L) / SR; buf[i:i + L] += g * (np.sin(6.283 * f * x) + .3 * np.sin(12.566 * f * x) * np.exp(-x * 9)) * np.exp(-x * dec) * np.minimum(1, x * 250)
    def kick(at, g=.3):
        i = int(at * SR); L = min(int(.18 * SR), n - i)
        if L > 0: x = np.arange(L) / SR; m[i:i + L] += g * np.sin(6.283 * (50 * x + 6 * (1 - np.exp(-x * 30)))) * np.exp(-x * 20)
    beat = 60 / 118
    for b in range(int(TOTAL / beat * 2)):
        at = b * beat / 2; root = [220, 261.6, 174.6, 196][int(at / (beat * 4)) % 4]
        if b % 2 == 0: kick(at)
        else: L = min(900, n - int(at * SR)); m[int(at * SR):int(at * SR) + L] += .05 * rng.standard_normal(L) * np.exp(-np.arange(L) / 180)
        tone(m, at, root * [1, 1.5, 2, 1.5][b % 4], .4, .08)
    def boom(at, g=.5): i = int(at * SR); L = min(int(.7 * SR), n - i); w = np.convolve(rng.standard_normal(L), np.ones(60) / 60, "same"); fx[i:i + L] += g * w * 3 * np.exp(-np.arange(L) / SR * 6)
    def whoosh(at, d=.45, g=.2): i = max(0, int((at - d / 2) * SR)); L = min(int(d * SR), n - i); fx[i:i + L] += g * np.convolve(rng.standard_normal(L), np.ones(14) / 14, "same") * np.sin(np.linspace(0, np.pi, L)) ** 2
    for i in range(6): boom(C3 + .05 + i * .24, .32)
    for c in (C2, C4, C5): whoosh(c)
    tone(fx, AT[5][0] + .8, 784 if COMING else 392, .7, .13, 3); tone(fx, AT[5][0] + .9, 1046 if COMING else 330, .7, .13, 3)
    env = np.convolve(np.abs(v), np.ones(2400) / 2400, "same"); duck = 1 - .5 * np.clip(env / .08, 0, 1); x = v + m * duck * .8 + fx * .8; f = int(.35 * SR); x[-f:] *= np.linspace(1, 0, f); sf.write(out, np.clip(x / np.abs(x).max() * .93, -1, 1), SR)
if __name__ == "__main__":
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    def frame(t): cr = cairo.Context(surf); draw(cr, t); surf.flush()
    print("31 Dec:", FC["verdict"], "| total", round(TOTAL, 2), [round(a, 2) for a, _ in AT])
    if stills:
        os.makedirs("st2", exist_ok=True)
        for i, t in enumerate([0, AT[0][0] + 1.6, AT[1][0] + .6, AT[2][0] + .5, AT[3][0] + .5, AT[4][0] + .7, AT[4][0] + 1.5, AT[5][0] + 1.3, AT[6][0] + 1.4]): frame(t); surf.write_to_png(f"st2/{i:02d}.png")
        subprocess.run("ffmpeg -v error -y -i st2/%02d.png -vf scale=380:-1,tile=5x2 -frames:v 1 sheet2.png", shell=True, check=True); sys.exit()
    sound("mix2.wav"); final = "Dusty episode 3 New Years Eve.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "mix2.wav", "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", "nye.part.mp4"], stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)): frame(i / FPS); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); assert ff.wait() == 0; os.replace("nye.part.mp4", final); print(final)
