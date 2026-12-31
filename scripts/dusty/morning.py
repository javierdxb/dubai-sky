"""Dusty's morning shift: why 6 am photos come out gray. Usage: python3 morning.py [--stills]. Does not depend on a dated forecast."""
import sys, os, math, random, subprocess
stills = "--stills" in sys.argv
import nye as N
from nye import *
LINES = [("ma", "Six a.m. alarm for a Dubai photo?"), ("mb", "Adorable. I start at five."), ("mc", "Cool nights keep me low."), ("md", "Then the sun shows up,"),
         ("me", "and some days, by eleven, I'm gone."), ("mf", "Which days? Ask the app."), ("mg", "Now warn your friend with the six a.m. alarm.")]
N.LINES = LINES; N.GAP = [.12, .25, .3, .12, .4, .35, .6]
CL, AT, TOTAL = N.voices(); N.AT = AT
C2, C3, C4, C5 = AT[2][0] - .1, AT[3][0] - .12, AT[5][0] - .12, AT[6][0] - .1
ENV = np.zeros(int(TOTAL * FPS) + 2)
for a, (t0, t1) in zip(CL, AT):
    for i in range(int(t0 * FPS), min(len(ENV), int(t1 * FPS) + 1)):
        j = int((i / FPS - t0) * SR); w = a[max(0, j - 500):j + 500]; ENV[i] = min(1, 4.2 * float(np.sqrt(np.mean(w ** 2)))) if len(w) else 0
N.ENV = ENV
DAWN, DAWN_LOW = (0x7E, 0x8E, 0xA6), (0xD9, 0xBC, 0x9E); FAR = (0x74, 0x7F, 0x90); SAND = (0x5B, 0x58, 0x60)
def mixc(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
def town(cr, color, dy=-528):
    cr.save(); cr.translate(330, 0); city(cr, color, dy); cr.restore(); cr.save(); cr.translate(-750, 0); city(cr, color, dy, spire=False); cr.restore()
def ground(cr, c=SAND):
    cr.rectangle(0, 1290, W, 700); cr.set_source_rgba(*rgb(c)); cr.fill(); cr.rectangle(0, 1290, W, 12); cr.set_source_rgba(1, 1, 1, .16); cr.fill()
def phone(cr, x, y, label, shake=0.0, t=0, s=1.0):
    cr.save(); cr.translate(x + shake * 7 * math.sin(t * 46), y); cr.rotate(-.06 + shake * .05 * math.sin(t * 41)); cr.scale(s, s)
    if shake > 0:                                                      # ringing arcs
        cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(9); cr.set_source_rgba(1, 1, 1, .85 * shake)
        for sgn in (-1, 1):
            for k in (0, 1): cr.new_path(); cr.arc(sgn * 96, -120, 34 + k * 26, *((-.7, .7) if sgn > 0 else (math.pi - .7, math.pi + .7))); cr.stroke()
    rrect(cr, -105, -190, 210, 380, 34); cr.set_source_rgba(*rgb((0x0A, 0x10, 0x1A))); cr.fill(); rrect(cr, -92, -177, 184, 354, 24); cr.set_source_rgba(*rgb((0x1C, 0x2C, 0x48))); cr.fill()
    text(cr, label, 0, -58, 66, WHITE, 1, face="Inter Display", bold=True, anchor="center"); text(cr, "Alarm", 0, -14, 30, WHITE, .8, anchor="center")
    rrect(cr, -66, 52, 132, 58, 29); cr.set_source_rgba(*rgb(SUN)); cr.fill(); text(cr, "Snooze", 0, 91, 30, NAVY, 1, bold=True, anchor="center"); cr.restore()
def mug(cr, x, y, t):
    cr.save(); cr.translate(x, y + 5 * math.sin(t * 2.6)); cr.set_line_width(13); cr.set_source_rgb(1, 1, 1); cr.arc(48, 0, 26, -1.4, 1.4); cr.stroke(); rrect(cr, -48, -46, 96, 96, 16); cr.set_source_rgb(1, 1, 1); cr.fill()
    rrect(cr, -48, -14, 96, 26, 0); cr.set_source_rgba(*rgb(BLUE)); cr.fill(); cr.set_line_width(7); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_source_rgba(1, 1, 1, .7)
    for k in (-18, 14): cr.move_to(k, -62); cr.curve_to(k + 14, -80, k - 14, -96, k + 8 * math.sin(t * 3 + k), -116); cr.stroke()
    cr.restore()
def sun(cr, x, y, r, t):
    g = cairo.RadialGradient(x, y, r * .8, x, y, r * 2.6); g.add_color_stop_rgba(0, 1, .84, .45, .5); g.add_color_stop_rgba(1, 1, .84, .45, 0); cr.set_source(g); cr.arc(x, y, r * 2.6, 0, 6.29); cr.fill()
    cr.arc(x, y, r, 0, 6.29); cr.set_source_rgba(*rgb(SUN)); cr.fill()
def s1(cr, t):
    sky(cr, DAWN, DAWN_LOW); town(cr, FAR); ground(cr); lean = span(t, AT[1][0], AT[1][0] + .3)
    dusty(cr, 500, 760, 212, t, 1, look=(-.6 + lean * .6, .7 - lean * .6), talk=N.mouth(t)); mug(cr, 745, 800, t); phone(cr, 215, 1130, "06:00", 1 - .8 * lean, t); hook(cr, ["6 am alarm", "for a photo?"], size=128)
def s2(cr, t):
    sky(cr, (0x55, 0x66, 0x82), (0xB9, 0xA6, 0x98)); town(cr, FAR); k = span(t, C2, C2 + .4)
    y = 745 + 30 * math.sin(t * 2); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(12); cr.set_source_rgba(.80, .92, 1, .9 * k)   # cool air pressing down
    for i in range(5):
        x = 130 + i * 195; cr.move_to(x, y - 70); cr.line_to(x, y + 30); cr.stroke(); cr.move_to(x - 28, y + 2); cr.line_to(x, y + 32); cr.line_to(x + 28, y + 2); cr.stroke()
    text(cr, "cool night air", 490, 580, 52, (0xDD, 0xEE, 0xFF), k, bold=True, anchor="center"); dusty(cr, 500, 1090, 290, t, 1, look=(0, -.3), squash=.30 * k, talk=N.mouth(t)); ground(cr); hook(cr, ["Cool nights", "keep me low."], size=128)
def s3(cr, t):
    k = clamp((t - C3) / (AT[4][1] - .35 - C3)); q = ease(k); sky(cr, mixc(DAWN, BLUE, q), mixc(DAWN_LOW, BLUE_LOW, q)); sun(cr, 250 + 90 * q, 1180 - 560 * q, 92, t); town(cr, mixc(FAR, NAVY, q)); ground(cr, mixc(SAND, (0x3E, 0x4A, 0x5C), q))
    a = 1 - span(t, AT[4][0] + .55, AT[4][1] - .1)
    if a > .02: dusty(cr, 560, 1000 - 170 * q, 215 + 75 * q, t, 1 if t < C3 + .25 else 0, look=(-.9, -.1 - .5 * q), alpha=min(.999, a * (1 - .25 * q)) if a * (1 - .25 * q) < 1 else 1, talk=None)
    m = int(6 * 60 + 5 * 60 * q); text(cr, f"{m // 60}:{m // 10 % 6}0", 90, 450, 190, SUN if q > .98 else WHITE, 1, face="Inter Display", bold=True)
    cr.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(190); wd = cr.text_extents(f"{m // 60}:{m // 10 % 6}0")[4]
    text(cr, "am", 90 + wd + 24, 450, 80, SUN if q > .98 else WHITE, 1, face="Inter Display", bold=True)
def s4(cr, t):
    sky(cr, BLUE, BLUE_LOW); city(cr, NAVY, 150, spire=False); k = pop(t, C4 + .02, .4); hit = span(t, AT[5][0] + .5, AT[5][0] + .8); dusty(cr, 770, 1195, 138, t, 1, look=(-.6, -.6), arms=False, talk=N.mouth(t)); y = 330 + (1 - k) * 1400
    rrect(cr, 90, y, 800, 640, 60); cr.set_source_rgba(1, 1, 1, 1); cr.fill(); text(cr, "Dubai", 150, y + 100, 60, NAVY, 1, face="Inter Display", bold=True); text(cr, "Example day, 10:00 to 16:00", 150, y + 158, 42, (0x4A, 0x5A, 0x70), 1)
    c = R.SQUARE[1]; rrect(cr, 140, y + 205, 700, 210, 44); cr.set_source_rgba(*rgb(c)); cr.fill(); text(cr, "Blue", 490, y + 345, 130, WHITE, 1, face="Inter Display", bold=True, anchor="center")
    z = 1 + .07 * math.sin(hit * 3.14); cr.save(); cr.translate(490, y + 505); cr.scale(z, z); cr.translate(-490, -(y + 505)); rrect(cr, 140, y + 445, 700, 120, 34); cr.set_source_rgba(*rgb((0xFF, 0xE3, 0xA8))); cr.fill(); text(cr, "Morning gray, clears by 11:00", 490, y + 521, fit(cr, "Morning gray, clears by 11:00", 46, 640), NAVY, 1, bold=True, anchor="center"); cr.restore()
    text(cr, "Beta", 490, y + 610, 34, (0x4A, 0x5A, 0x70), 1, anchor="center")
def s5(cr, t):
    sky(cr, BLUE, BLUE_LOW); town(cr, NAVY); ground(cr, (0x3E, 0x4A, 0x5C)); phone(cr, 215, 1110, "06:00", 1, t); dusty(cr, 520, 1090, 160, t, 1, look=(-.5, .1), wave=1, talk=N.mouth(t)); hook(cr, ["Who sets", "a 6 am alarm?"], WHITE, 128); e = pop(t, C5 + .25)
    if e > 0: cr.save(); cr.translate(420, 640); cr.scale(e, e); rrect(cr, -330, -56, 660, 112, 56); cr.set_source_rgba(1, 1, 1, 1); cr.fill(); text(cr, "thegulfskyline.com", 0, 17, 50, NAVY, 1, bold=True, anchor="center"); cr.restore()
    text(cr, "Beta. Link in bio.", 420, 755, 40, WHITE, clamp(e), anchor="center")
def draw(cr, t):
    (s1 if t < C2 else s2 if t < C3 else s3 if t < C4 else s4 if t < C5 else s5)(cr, t); wipe(cr, t, C4, BODY, 1); wipe(cr, t, C5, BLUE, 2); N.cap(cr, t)
def sound(out):
    n = int(TOTAL * SR); v = np.zeros(n); m = np.zeros(n); fx = np.zeros(n); rng = np.random.default_rng(2)
    for a, (t0, _) in zip(CL, AT): i = int(t0 * SR); a = a[:n - i]; v[i:i + len(a)] += a * .82
    def tone(buf, at, f, d, g, dec=6):
        i = int(at * SR); L = min(int(d * SR), n - i)
        if L > 0: x = np.arange(L) / SR; buf[i:i + L] += g * (np.sin(6.283 * f * x) + .3 * np.sin(12.566 * f * x) * np.exp(-x * 9)) * np.exp(-x * dec) * np.minimum(1, x * 250)
    beat = 60 / 108
    for b in range(int(TOTAL / beat * 2)):
        at = b * beat / 2; root = [220, 174.6, 196, 261.6][int(at / (beat * 4)) % 4]
        if b % 2 == 0: i = int(at * SR); L = min(int(.18 * SR), n - i); x = np.arange(L) / SR; m[i:i + L] += .28 * np.sin(6.283 * (50 * x + 6 * (1 - np.exp(-x * 30)))) * np.exp(-x * 20)
        tone(m, at, root * [1, 1.5, 2, 1.5][b % 4], .4, .08)
    for t0, g in ((0, .10), (.5, .06), (1.0, .05), (C5 + .1, .07)):     # alarm beeps
        for k in range(3): tone(fx, t0 + k * .1, 1568, .08, g, 8)
    for k in range(9): tone(fx, C3 + .1 + k * .2, 440 * 2 ** (k / 8), .3, .05, 8)
    tone(fx, AT[4][1] - .3, 1046, .8, .12, 3); tone(fx, AT[5][0] + .55, 784, .7, .12, 3); tone(fx, AT[5][0] + .65, 1175, .7, .12, 3)
    for c in (C2, C4, C5): i = max(0, int((c - .22) * SR)); L = min(int(.45 * SR), n - i); fx[i:i + L] += .2 * np.convolve(rng.standard_normal(L), np.ones(14) / 14, "same") * np.sin(np.linspace(0, np.pi, L)) ** 2
    env = np.convolve(np.abs(v), np.ones(2400) / 2400, "same"); duck = 1 - .5 * np.clip(env / .08, 0, 1); x = v + m * duck * .8 + fx * .8; f = int(.35 * SR); x[-f:] *= np.linspace(1, 0, f); sf.write(out, np.clip(x / np.abs(x).max() * .93, -1, 1), SR)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
def frame(t): cr = cairo.Context(surf); draw(cr, t); surf.flush()
print("total", round(TOTAL, 2), [round(a, 2) for a, _ in AT])
if stills:
    os.makedirs("st4", exist_ok=True); [os.remove("st4/" + f) for f in os.listdir("st4")]
    for i, t in enumerate([0, AT[1][0] + .7, AT[2][0] + .6, AT[3][0] + .3, AT[4][0] + .2, AT[4][0] + 1.0, AT[4][1] + .1, AT[5][0] + .9, AT[6][0] + .5, AT[6][0] + 1.6]): frame(t); surf.write_to_png(f"st4/{i:02d}.png")
    subprocess.run("ffmpeg -v error -y -i st4/%02d.png -vf scale=380:-1,tile=5x2 -frames:v 1 sheet4.png", shell=True, check=True); sys.exit()
sound("mix4.wav"); final = "Dusty morning shift.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "mix4.wav", "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", "morning.part.mp4"], stdin=subprocess.PIPE)
for i in range(int(TOTAL * FPS)): frame(i / FPS); ff.stdin.write(bytes(surf.get_data()))
ff.stdin.close(); assert ff.wait() == 0; os.replace("morning.part.mp4", final); print(final)
