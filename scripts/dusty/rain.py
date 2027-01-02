"""Dusty and the rain: rain washes the sky and dirties the car. Usage: python3 rain.py [--stills]
The app card follows the live forecast for DAY (data/verdicts/dubai.json); the joke only works on a Clear blue or Blue day."""
import sys, os, math, random, json, subprocess
stills = "--stills" in sys.argv
import nye as N
from nye import *
DAY = "2027-01-02"
FC = next(d for d in json.load(open("/home/claude/dubai-sky/data/verdicts/dubai.json"))["days"] if d["date"] == DAY)
assert FC["level"] <= 1, "The sky is not blue on " + DAY + ": this episode does not fit"
LINES = [("ra", "You washed your car for New Year?"), ("rb", "Cute. I was right above it."), ("rc", "Then it rained."), ("rd", "Clean sky."),
         ("re", "Guess where I landed."), ("rf", "Check the app. The view is back."), ("rg", "Now tell whoever just washed their car.")]
N.LINES = LINES; N.GAP = [.05, .15, .3, .4, .45, .25, .4]
CL, AT, TOTAL = N.voices(); N.AT = AT
C1 = AT[1][0] - .08
C2, C3, C4, C5 = AT[2][0] - .1, AT[4][0] - .12, AT[5][0] - .12, AT[6][0] - .1
ENV = np.zeros(int(TOTAL * FPS) + 2)
for a, (t0, t1) in zip(CL, AT):
    for i in range(int(t0 * FPS), min(len(ENV), int(t1 * FPS) + 1)):
        j = int((i / FPS - t0) * SR); w = a[max(0, j - 500):j + 500]; ENV[i] = min(1, 4.2 * float(np.sqrt(np.mean(w ** 2)))) if len(w) else 0
N.ENV = ENV
RED = (0xD8, 0x3A, 0x34); MUD = (0xA8, 0x80, 0x4E); STORM, STORM_LOW = (0x55, 0x60, 0x6E), (0x7C, 0x86, 0x91); HAZY, HAZY_LOW = (0x8F, 0xA2, 0xB4), (0xC9, 0xC2, 0xB0)
TOWN = -528
def mixc(a, b, k): return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
def town(cr, color):
    cr.save(); cr.translate(330, 0); city(cr, color, TOWN); cr.restore(); cr.save(); cr.translate(-750, 0); city(cr, color, TOWN, spire=False); cr.restore()
def road(cr, wet=0.0):
    cr.rectangle(0, 1290, W, 700); cr.set_source_rgba(*rgb(mixc((0x4A, 0x52, 0x5E), (0x2C, 0x36, 0x44), wet))); cr.fill()
    for i in range(6): cr.rectangle(i * 210 - 40, 1560, 120, 14); cr.set_source_rgba(1, 1, 1, .5); cr.fill()
def body(cr):
    cr.new_path(); cr.move_to(-330, -52); cr.curve_to(-338, -128, -300, -146, -215, -156); cr.curve_to(-160, -240, -120, -262, -20, -262)
    cr.curve_to(90, -262, 130, -236, 190, -160); cr.curve_to(290, -148, 336, -130, 334, -52); cr.close_path()
def car(cr, x, base, mud=0.0, shine=0.0, t=0):
    cr.save(); cr.translate(x, base)
    cr.save(); cr.scale(1, .06); cr.arc(0, 0, 350, 0, 6.29); cr.restore(); cr.set_source_rgba(0, 0, 0, .28); cr.fill()
    body(cr); cr.set_source_rgba(*rgb(RED)); cr.fill()
    for pts in ([(-178, -160), (-128, -232), (-28, -238), (-28, -160)], [(-4, -160), (-4, -238), (84, -230), (146, -160)]):   # windows
        cr.move_to(*pts[0]); [cr.line_to(*p) for p in pts[1:]]; cr.close_path(); cr.set_source_rgba(*rgb((0xBF, 0xDD, 0xF2))); cr.fill()
    if mud > 0:                                                        # dirt over paint and glass
        rnd = random.Random(12); cr.save(); body(cr); cr.clip(); cr.set_source_rgba(*rgb(MUD, .5 * mud)); cr.paint()
        for i in range(26):
            px, py, pr = rnd.uniform(-330, 330), rnd.uniform(-265, -60), rnd.uniform(16, 46)
            cr.arc(px, py, pr * mud, 0, 6.29); cr.set_source_rgba(*rgb(MUD, .92)); cr.fill()
            rrect(cr, px - 7, py, 14, rnd.uniform(40, 110) * mud, 7); cr.set_source_rgba(*rgb(MUD, .92)); cr.fill()
        cr.restore()
    for wx in (-205, 205):
        cr.arc(wx, -48, 60, 0, 6.29); cr.set_source_rgba(*rgb((0x16, 0x1B, 0x24))); cr.fill(); cr.arc(wx, -48, 30, 0, 6.29); cr.set_source_rgba(*rgb(mixc((0xD5, 0xDB, 0xE2), MUD, mud * .8))); cr.fill()
    cr.arc(312, -112, 15, 0, 6.29); cr.set_source_rgba(1, .93, .62, 1); cr.fill()
    for i, (sx, sy) in enumerate(((-255, -190), (30, -300), (262, -205))):   # sparkles on the clean car
        q = shine * max(0, math.sin(t * 5 + i * 2)); 
        if q > .05:
            s = 40 * q; cr.move_to(sx, sy - s); cr.curve_to(sx, sy, sx, sy, sx + s, sy); cr.curve_to(sx, sy, sx, sy, sx, sy + s); cr.curve_to(sx, sy, sx, sy, sx - s, sy); cr.curve_to(sx, sy, sx, sy, sx, sy - s); cr.set_source_rgb(1, 1, 1); cr.fill()
    cr.restore()
def raindrops(cr, t, k):
    rnd = random.Random(2); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(5); cr.set_source_rgba(.82, .91, 1, .62 * k)
    for i in range(130):
        x = rnd.random() * (W + 200); y = (rnd.random() * 2000 + t * (1500 + rnd.random() * 500)) % 2000 - 60; cr.move_to(x, y); cr.line_to(x - 13, y + 62)
    cr.stroke()
def s1(cr, t):
    if t < C1:                                                        # first frame: the payoff, readable with the sound off
        sky(cr, BLUE, BLUE_LOW); town(cr, NAVY); road(cr); car(cr, 450, 1325, 1, 0, t)
        dusty(cr, 440, 1325 - 262 - 78, 150, t, 1, look=(0, 0), wave=1, squash=.14, talk=N.mouth(t))
        hook(cr, ["You washed", "your car?"], SUN, 132); return
    sky(cr, HAZY, HAZY_LOW); town(cr, (0x6E, 0x7D, 0x8C)); road(cr); car(cr, 450, 1325, 0, 1, t); lean = span(t, C1 + .1, C1 + .4)
    dusty(cr, 470 + 30 * math.sin(t * 1.3), 745 + lean * 40, 232, t, 1, look=(0, .9 - lean * .75), wave=lean, talk=N.mouth(t))
    hook(cr, ["Earlier:", "I was above it."], size=112)
def s2(cr, t):
    k = span(t, AT[3][0] - .15, AT[3][0] + .55); wet = 1 - k; q = clamp((t - C2) / (AT[3][0] - C2)); q = q * q
    sky(cr, mixc(STORM, BLUE, k), mixc(STORM_LOW, BLUE_LOW, k)); town(cr, mixc((0x39, 0x44, 0x52), NAVY, k)); road(cr, 1)
    car(cr, 450, 1325, .9 * span(t, AT[2][0] + .5, AT[3][0] + .1), 0, t)
    if q < 1: dusty(cr, 470, 745 + q * 330, 232 - q * 110, t, 0, look=(0, -.9), squash=.05 + .3 * q, alpha=1 - .25 * q, talk=None)
    if wet > 0: raindrops(cr, t, wet)
    hook(cr, ["Then it", "rained."] if k < .5 else ["Clean", "sky."], size=132)
def s3(cr, t):
    z = 1 + .22 * span(t, C3, C3 + .35); sky(cr, BLUE, BLUE_LOW); town(cr, NAVY); road(cr); cr.save(); cr.translate(450, 1200); cr.scale(z, z); cr.translate(-450, -1200)
    car(cr, 450, 1325, 1, 0, t); p = pop(t, C3 + .15, .45)
    if p > 0: dusty(cr, 440, 1325 - 262 - 78 * p, 128 * p, t, 1, look=(0, 0), wave=1, squash=.14, talk=N.mouth(t))
    cr.restore(); hook(cr, ["Clean sky.", "Dirty car."], SUN, 132)
def s4(cr, t):
    sky(cr, BLUE, BLUE_LOW); city(cr, NAVY, 150, spire=False); k = pop(t, C4 + .02, .4); hit = span(t, AT[5][0] + .6, AT[5][0] + .9)
    dusty(cr, 770, 1185, 140, t, 1, look=(-.6, -.6), arms=False, talk=N.mouth(t)); y = 330 + (1 - k) * 1400
    rrect(cr, 90, y, 800, 610, 60); cr.set_source_rgba(1, 1, 1, 1); cr.fill(); text(cr, "Dubai", 150, y + 100, 60, NAVY, 1, face="Inter Display", bold=True)
    text(cr, R.day_label(DAY, "%a %d %b") + ", 10:00 to 16:00", 150, y + 158, 42, (0x4A, 0x5A, 0x70), 1); z = 1 + .06 * math.sin(hit * 3.14); c = R.SQUARE[FC["level"]]
    cr.save(); cr.translate(490, y + 350); cr.scale(z, z); cr.translate(-490, -(y + 350)); rrect(cr, 140, y + 215, 700, 250, 44); cr.set_source_rgba(*rgb(c)); cr.fill()
    text(cr, FC["verdict"], 490, y + 345, fit(cr, FC["verdict"], 130, 620), WHITE, 1, face="Inter Display", bold=True, anchor="center"); text(cr, FC["reason"], 490, y + 415, 46, WHITE, 1, anchor="center"); cr.restore()
    text(cr, "Beta. Forecast can still change", 490, y + 545, 38, (0x4A, 0x5A, 0x70), 1, anchor="center")
def s5(cr, t):
    sky(cr, BLUE, BLUE_LOW); town(cr, NAVY); road(cr); car(cr, 450, 1325, 1, 0, t)
    dusty(cr, 440, 1325 - 262 - 78, 128, t, 1, look=(0, 0), wave=1, squash=.14, talk=N.mouth(t)); hook(cr, ["Who just washed", "their car?"], WHITE, 130); e = pop(t, C5 + .25)
    if e > 0: cr.save(); cr.translate(420, 640); cr.scale(e, e); rrect(cr, -330, -56, 660, 112, 56); cr.set_source_rgba(1, 1, 1, 1); cr.fill(); text(cr, "thegulfskyline.com", 0, 17, 50, NAVY, 1, bold=True, anchor="center"); cr.restore()
    text(cr, "Beta. Link in bio.", 420, 755, 40, WHITE, clamp(e), anchor="center")
def draw(cr, t):
    (s1 if t < C2 else s2 if t < C3 else s3 if t < C4 else s4 if t < C5 else s5)(cr, t)
    wipe(cr, t, C1, HAZY, 1); wipe(cr, t, C4, BODY, 1); wipe(cr, t, C5, BLUE, 2); N.cap(cr, t)
def sound(out):
    n = int(TOTAL * SR); v = np.zeros(n); m = np.zeros(n); fx = np.zeros(n); rng = np.random.default_rng(2)
    for a, (t0, _) in zip(CL, AT): i = int(t0 * SR); a = a[:n - i]; v[i:i + len(a)] += a * .82
    def tone(buf, at, f, d, g, dec=6):
        i = int(at * SR); L = min(int(d * SR), n - i)
        if L > 0: x = np.arange(L) / SR; buf[i:i + L] += g * (np.sin(6.283 * f * x) + .3 * np.sin(12.566 * f * x) * np.exp(-x * 9)) * np.exp(-x * dec) * np.minimum(1, x * 250)
    beat = 60 / 112; T = np.arange(n) / SR
    for b in range(int(TOTAL / beat * 2)):
        at = b * beat / 2; root = [196, 233.1, 174.6, 220][int(at / (beat * 4)) % 4]
        if b % 2 == 0:
            i = int(at * SR); L = min(int(.18 * SR), n - i); x = np.arange(L) / SR; m[i:i + L] += .28 * np.sin(6.283 * (50 * x + 6 * (1 - np.exp(-x * 30)))) * np.exp(-x * 20)
        tone(m, at, root * [1, 1.5, 2, 1.5][b % 4], .4, .08)
    m *= 1 - .75 * ((T > C2) & (T < AT[3][0]))                          # music drops out under the rain
    r = np.convolve(rng.standard_normal(n), np.ones(5) / 5, "same"); e = np.clip((T - C2 + .15) / .2, 0, 1) * np.clip((AT[3][0] + .35 - T) / .5, 0, 1); fx += r * e * .22
    for at, g in ((C2 + .05, .6),):                                     # thunder
        i = int(at * SR); L = min(int(1.5 * SR), n - i); w = np.convolve(rng.standard_normal(L), np.ones(140) / 140, "same"); fx[i:i + L] += g * w * 4 * np.exp(-np.arange(L) / SR * 2.6)
    i = int((C3 + .15) * SR); L = min(int(.25 * SR), n - i); x = np.arange(L) / SR; fx[i:i + L] += .5 * np.sin(6.283 * (170 * x - 230 * x * x)) * np.exp(-x * 14)   # splat
    for at, f in ((AT[3][0], 784), (AT[3][0] + .1, 1046), (AT[5][0] + .65, 784), (AT[5][0] + .75, 1175)): tone(fx, at, f, .7, .13, 3)
    for c in (C1, C4, C5): i = max(0, int((c - .22) * SR)); L = min(int(.45 * SR), n - i); fx[i:i + L] += .2 * np.convolve(rng.standard_normal(L), np.ones(14) / 14, "same") * np.sin(np.linspace(0, np.pi, L)) ** 2
    env = np.convolve(np.abs(v), np.ones(2400) / 2400, "same"); duck = 1 - .5 * np.clip(env / .08, 0, 1); x = v + m * duck * .8 + fx * (.55 + .45 * duck) * .8; f = int(.35 * SR); x[-f:] *= np.linspace(1, 0, f); sf.write(out, np.clip(x / np.abs(x).max() * .93, -1, 1), SR)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
def frame(t): cr = cairo.Context(surf); draw(cr, t); surf.flush()
print(DAY, FC["verdict"], "| total", round(TOTAL, 2), [round(a, 2) for a, _ in AT])
if stills:
    os.makedirs("st3", exist_ok=True); [os.remove("st3/" + f) for f in os.listdir("st3")]
    for i, t in enumerate([0, AT[1][0] + .8, AT[2][0] + .3, AT[2][1] + .15, AT[3][0] + .5, AT[4][0] + .15, AT[4][0] + 1.0, AT[5][0] + 1.2, AT[6][0] + .4, AT[6][0] + 1.6]): frame(t); surf.write_to_png(f"st3/{i:02d}.png")
    subprocess.run("ffmpeg -v error -y -i st3/%02d.png -vf scale=380:-1,tile=5x2 -frames:v 1 sheet3.png", shell=True, check=True); sys.exit()
sound("mix3.wav"); final = "Dusty and the rain.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "mix3.wav", "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", "rain.part.mp4"], stdin=subprocess.PIPE)
for i in range(int(TOTAL * FPS)): frame(i / FPS); ff.stdin.write(bytes(surf.get_data()))
ff.stdin.close(); assert ff.wait() == 0; os.replace("rain.part.mp4", final); print(final)
