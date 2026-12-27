"""Dusty, episode 1. Usage: python3 ep1.py <voice> [--stills]"""
import sys, os, math, random, subprocess
import numpy as np, soundfile as sf, cairocffi as cairo
sys.path.insert(0, "/home/claude/dubai-sky/scripts/reel")
import reel as R
from reel import text, rrect, path, fit, rgb, mix, clamp, span, ease, NAVY, SUN, BASE, SPIRE, S, Y

W, H, FPS, SR = 1080, 1920, 30, 24000
WHITE = (255, 255, 255); GRAY_SKY = (0x9C, 0xA4, 0xAC); GRAY_LOW = (0xB9, 0xBE, 0xC3); BLUE = (0x16, 0x67, 0xD0); BLUE_LOW = (0x6E, 0xA9, 0xEC)
BODY = (0xDB, 0xBE, 0x92); EDGE = (0xA9, 0x85, 0x55); LIGHT = (0xF0, 0xDC, 0xB8); BROWN = (0x4A, 0x32, 0x20)
VOICE = sys.argv[1] if len(sys.argv) > 1 else "af_heart"

LINES = [("s1a", "You paid four hundred dirhams..."), ("s1b", "for this?"),
         ("s2a", "Meet Dusty."), ("s2b", "He's not a cloud."), ("s2c", "He's dust, salt and humidity,"), ("s2d", "and he's ruined more holiday photos than anyone in Dubai."),
         ("s3a", "But Dusty has one weakness."), ("s3b", "We see him coming."),
         ("s4a", "Same ticket."), ("s4b", "Different day."),
         ("s5", "Send this to whoever's flying in for New Year.")]
GAP = {"s1a": .02, "s1b": .4, "s2a": .22, "s2b": .15, "s2c": .05, "s2d": .4, "s3a": .22, "s3b": .55, "s4a": .3, "s4b": .6, "s5": 1.3}

def voices():
    clips = {}
    todo = [l for l in LINES if not os.path.exists(f"clip-{VOICE}-{l[0]}.wav")]
    if todo:
        from kokoro_onnx import Kokoro
        k = Kokoro("kokoro.onnx", "voices.bin")
        for key, s in todo:
            a, sr = k.create(s, voice=VOICE, speed=1.06, lang="en-gb" if VOICE[0] == "b" else "en-us")
            nz = np.where(np.abs(a) > .012)[0]; sf.write(f"clip-{VOICE}-{key}.wav", a[max(0, nz[0] - 300):nz[-1] + 1400], sr)
    t = .06; at = {}
    for key, s in LINES:
        a, _ = sf.read(f"clip-{VOICE}-{key}.wav"); clips[key] = a
        at[key] = (t, t + len(a) / SR); t += len(a) / SR + GAP[key]
    return clips, at, t

CLIPS, AT, TOTAL = voices()
def st(k): return AT[k][0]
def en(k): return AT[k][1]
C1, C2, C3, C4 = [st(k) - .12 for k in ("s2a", "s3a", "s4a", "s5")]    # scene changes
C3B = st("s4b") - .12                                                # hazy to clear, inside "Same ticket / Different day"

def pop(t, a, d=.35):
    x = clamp((t - a) / d)
    return 0 if x <= 0 else 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2   # small overshoot

# ---------- Dusty ----------
def dusty(cr, x, y, r, t, grin=1.0, look=(0, 0), wave=0.0, squash=0.0, alpha=1.0, arms=True, talk=None, hat=False):
    cr.save(); cr.translate(x, y + math.sin(t * 2.6) * r * .03); cr.scale(1 + squash + .012 * math.sin(t * 5.2), 1 - squash - .012 * math.sin(t * 5.2))
    if alpha < 1: cr.push_group()
    rnd = random.Random(4)
    for i in range(16):                                              # loose grains around him
        a = rnd.random() * 6.28 + t * (.25 + rnd.random() * .3); d = r * (1.12 + rnd.random() * .42); s = r * (.018 + rnd.random() * .035)
        cr.arc(math.cos(a) * d, math.sin(a) * d * .8, s, 0, 6.29); cr.set_source_rgba(*rgb(BODY, .75)); cr.fill()
    puffs = []
    for i in range(12):
        a = i / 12 * 2 * math.pi; w = math.sin(t * 3 + i * 1.9) * .025
        puffs.append((math.cos(a) * r * .66, math.sin(a) * r * .56, r * (.36 + .05 * ((i * 7) % 3) / 2 + w)))
    def arm(sign, ang):
        px, py = sign * r * .86, r * .18
        return [(px + sign * math.cos(ang) * r * k, py - math.sin(ang) * r * k, r * q) for k, q in ((.1, .15), (.27, .14), (.45, .17))]
    parts = list(puffs)
    if arms:
        parts += arm(-1, -.5 + .08 * math.sin(t * 3)); parts += arm(1, -.5 + wave * (1.45 + .4 * math.sin(t * 13)))
    def blobs(extra):
        for px, py, pr in parts: cr.new_sub_path(); cr.arc(px, py, pr + extra, 0, 6.29)
        cr.new_sub_path(); cr.arc(0, 0, r * .7 + extra, 0, 6.29)
    cr.set_fill_rule(cairo.FILL_RULE_WINDING)
    blobs(r * .035); cr.set_source_rgba(*rgb(EDGE)); cr.fill()
    blobs(0); cr.set_source_rgba(*rgb(BODY)); cr.fill_preserve()
    cr.save(); cr.clip()
    g = cairo.RadialGradient(-r * .35, -r * .5, r * .05, -r * .2, -r * .3, r * 1.45)
    g.add_color_stop_rgba(0, *rgb(LIGHT, 1)); g.add_color_stop_rgba(.55, *rgb(LIGHT, 0)); g.add_color_stop_rgba(1, *rgb(EDGE, .55))
    cr.set_source(g); cr.paint()
    for px, py, pr in puffs[::2]:                                    # soft curls that read as fluff
        cr.arc(px * .8, py * .8, pr * .62, 3.5, 5.3); cr.set_source_rgba(*rgb(LIGHT, .8)); cr.set_line_width(r * .035); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    cr.restore()
    blink = 1 - max(0, 1 - abs(((t + .6) % 2.7) - .1) / .09)
    for sx in (-1, 1):
        ex, ey = sx * r * .27, -r * .14
        cr.save(); cr.translate(ex, ey); cr.scale(1, max(.08, blink))
        cr.save(); cr.scale(r * .185, r * .235); cr.arc(0, 0, 1, 0, 6.29); cr.restore(); cr.set_source_rgb(1, 1, 1); cr.fill()
        cr.arc(look[0] * r * .08, look[1] * r * .09 + r * .02, r * .105, 0, 6.29); cr.set_source_rgba(*rgb(NAVY)); cr.fill()
        cr.arc(look[0] * r * .08 - r * .035, look[1] * r * .09 - r * .03, r * .035, 0, 6.29); cr.set_source_rgb(1, 1, 1); cr.fill()
        cr.restore()
        lift = -.36 - .05 * grin; tilt = (.05 * grin - .10 * (1 - grin)) * sx   # cheeky when grinning, worried when not
        cr.move_to(ex - r * .15, ey + r * (lift + .12 + tilt)); cr.curve_to(ex - r * .05, ey + r * (lift + .02 + tilt * .4), ex + r * .05, ey + r * (lift + .02 - tilt * .4), ex + r * .15, ey + r * (lift + .12 - tilt))
        cr.set_source_rgba(*rgb(BROWN)); cr.set_line_width(r * .055); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
        cr.save(); cr.translate(sx * r * .47, r * .16); cr.scale(1, .6); cr.arc(0, 0, r * .1, 0, 6.29); cr.restore(); cr.set_source_rgba(.87, .48, .36, .38); cr.fill()
    if grin > .45:
        k = grin; my = r * .16; op = .42 if talk is None else .13 + .42 * talk
        cr.move_to(-r * .27 * k, my); cr.curve_to(-r * .2 * k, my + r * op * k, r * .24 * k, my + r * op * k, r * .3 * k, my - r * .03)
        cr.curve_to(r * .12, my + r * .07, -r * .12, my + r * .07, -r * .27 * k, my); cr.close_path()
        cr.set_source_rgba(*rgb(BROWN)); cr.fill_preserve(); cr.save(); cr.clip()
        cr.rectangle(-r, my - r * .1, 2 * r, r * .19); cr.set_source_rgb(1, 1, 1); cr.fill(); cr.restore()
    else:
        cr.move_to(-r * .14, r * .33); cr.curve_to(-r * .06, r * .22, r * .06, r * .22, r * .14, r * .33); cr.set_source_rgba(*rgb(BROWN)); cr.set_line_width(r * .055); cr.stroke()
    if hat:                                                          # party hat
        cr.save(); cr.translate(r * .1, -r * .82); cr.rotate(.14); cr.move_to(-r * .3, 0); cr.line_to(0, -r * .72); cr.line_to(r * .3, 0); cr.close_path()
        cr.set_source_rgba(*rgb(BLUE)); cr.fill_preserve(); cr.save(); cr.clip()
        for q in range(4): cr.rectangle(-r, -r * (.14 + q * .2), 2 * r, r * .08); cr.set_source_rgba(*rgb(SUN)); cr.fill()
        cr.restore(); cr.new_path(); cr.arc(0, -r * .74, r * .1, 0, 6.29); cr.set_source_rgb(1, 1, 1); cr.fill(); cr.restore()
    if alpha < 1: cr.pop_group_to_source(); cr.paint_with_alpha(alpha)
    cr.restore()

# ---------- pieces ----------
def sky(cr, top, low):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *rgb(top)[:3]); g.add_color_stop_rgb(.78, *rgb(low)[:3]); cr.set_source(g); cr.paint()

def city(cr, color, dy=0, spire=True, alpha=1):
    cr.set_source_rgba(*rgb(color, alpha)); path(cr, BASE, dy); cr.fill()
    if spire: path(cr, SPIRE, dy); cr.fill()

def lookout(cr, blue):
    """The view from the deck: the same skyline as Dusty's entrance, hazy or clear."""
    top, low = (BLUE, BLUE_LOW) if blue else (GRAY_SKY, GRAY_LOW)
    sky(cr, top, low)
    if blue:
        cr.arc(850, 640, 95, 0, 6.29); cr.set_source_rgba(*rgb(SUN)); cr.fill()
        cr.rectangle(0, 1240, W, 300); cr.set_source_rgba(*rgb((0x2F, 0x86, 0xC9))); cr.fill()
    city(cr, NAVY if blue else (0x55, 0x62, 0x70), -400)
    cr.rectangle(0, 1500, W, 800); cr.fill()
    if not blue:
        g = cairo.LinearGradient(0, 850, 0, 1500); g.add_color_stop_rgba(0, *rgb(BODY, 0)); g.add_color_stop_rgba(1, *rgb(BODY, .55)); cr.set_source(g); cr.rectangle(0, 850, W, 1450); cr.fill()

def photo(cr, x, y, w, h, blue):
    cr.save(); rrect(cr, x, y, w, h, w * .06); cr.clip(); cr.translate(x, y); cr.scale(w / W, w / W); cr.translate(0, -(1050 - h * W / w / 2)); lookout(cr, blue); cr.restore()

def frame_window(cr):
    cr.set_source_rgba(*rgb((0x1B, 0x2C, 0x42)))
    for x in (0, 1046): cr.rectangle(x, 0, 34, H)
    cr.rectangle(0, 0, W, 60); cr.fill()
    cr.rectangle(0, 1500, W, 420); cr.fill(); cr.set_source_rgba(*rgb((0x3B, 0x52, 0x70))); cr.rectangle(0, 1488, W, 18); cr.fill()

def tourist(cr, t, blue, up=1.0, droop=0.0):
    """Seen from behind, faceless, phone held up."""
    by = 1490 + (1 - up) * 500 + math.sin(t * 2.2) * 5; x = 400
    shirt = (0xE8, 0x6A, 0x4A); skin = (0xC8, 0x8E, 0x66)
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_width(82); cr.set_source_rgba(*rgb(shirt))
    hx, hy = 735, 1085 + droop * 130 + (by - 1490)                   # hand
    cr.move_to(x + 165, by + 130); cr.line_to(x + 265, by - 95); cr.stroke()
    cr.set_line_width(58); cr.set_source_rgba(*rgb(skin)); cr.move_to(x + 262, by - 100); cr.line_to(hx - 12, hy + 95); cr.stroke()
    rrect(cr, x - 235, by + 25, 470, 600, 150); cr.set_source_rgba(*rgb(shirt)); cr.fill()
    cr.rectangle(x - 48, by - 50, 96, 120); cr.set_source_rgba(*rgb(skin)); cr.fill()
    cr.arc(x + droop * 6, by - 130 + droop * 16, 128, 0, 6.29); cr.set_source_rgba(*rgb((0x3A, 0x26, 0x1C))); cr.fill()
    cr.save(); cr.translate(x + droop * 6, by - 165 + droop * 16); cr.scale(1, .36); cr.arc(0, 0, 205, 0, 6.29); cr.restore(); cr.set_source_rgba(*rgb((0xF3, 0xE3, 0xBF))); cr.fill()
    cr.save(); cr.translate(x + droop * 6, by - 180 + droop * 16); cr.scale(1, .82); cr.arc(0, 0, 120, math.pi, 0); cr.close_path(); cr.restore(); cr.set_source_rgba(*rgb((0xF3, 0xE3, 0xBF))); cr.fill()
    cr.rectangle(x - 118 + droop * 6, by - 200 + droop * 16, 236, 24); cr.set_source_rgba(*rgb(BLUE)); cr.fill()
    pw, ph = 190, 330; px, py = hx - pw / 2 + 20, hy - ph + 110      # phone
    rrect(cr, px, py, pw, ph, 28); cr.set_source_rgba(*rgb((0x0A, 0x12, 0x1E))); cr.fill()
    photo(cr, px + 10, py + 12, pw - 20, ph - 24, blue)
    cr.set_source_rgba(*rgb(skin)); rrect(cr, px - 12, py + ph - 120, 44, 92, 22); cr.fill()

def big(cr, lines, y, size, t, a, color=WHITE, x=90):
    k = pop(t, a) if a > 0 else 1.0
    if k <= 0: return
    hs = min(fit(cr, l, size, 840) for l in lines)
    for i, l in enumerate(lines): text(cr, l, x, y + i * hs * 1.1, hs, color, min(1, k), face="Inter Display", bold=True, scale=.9 + .1 * k)

def caption(cr, t):
    for key, s in LINES:
        if key not in ("s2b", "s2c", "s2d", "s3a", "s3b"): continue      # the big words already say the rest
        a, b = AT[key]
        if a - .03 <= t < b + .12:
            words = s.replace("...", "").split(); parts = [words[i:i + 5] for i in range(0, len(words), 5)]
            if len(parts) > 1 and len(parts[-1]) == 1: parts[-2].append(parts[-1][0]); parts.pop()
            n = [sum(len(w) + 1 for w in p) for p in parts]; f = clamp((t - a) / (b - a)) * sum(n); i = 0
            while i < len(parts) - 1 and f > sum(n[:i + 1]): i += 1
            line = " ".join(parts[i]); cr.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(50); w = cr.text_extents(line)[4]
            rrect(cr, W / 2 - w / 2 - 34, 1372, w + 68, 92, 30); cr.set_source_rgba(*rgb((0x0A, 0x14, 0x24), .88)); cr.fill()
            text(cr, line, W / 2, 1435, 50, WHITE, 1, bold=True, anchor="center"); return

# ---------- scenes ----------
def s1(cr, t):
    lookout(cr, False); u = span(t, st("s1b") - .1, st("s1b") + .3)
    cr.save(); z = 1 + .03 * t; cr.translate(W / 2, 1000); cr.scale(z, z); cr.translate(-W / 2, -1000); frame_window(cr); tourist(cr, t, False, droop=u); cr.restore()
    if t < st("s1b") - .05: big(cr, ["400 AED", "for the view"], 360, 170, t, -1)
    else: big(cr, ["For THIS?"], 420, 190, t, st("s1b") - .05, SUN)

def s2(cr, t):
    k = t - C1; sky(cr, GRAY_SKY, GRAY_LOW); city(cr, (0x55, 0x62, 0x70), 0)
    rise = pop(t, C1 + .05, .55); zoom = 1 + .05 * k
    r = 262 * zoom; ph = span(t, st("s2d") - .1, st("s2d") + .35)
    x = 560 - ph * 30; y = 1500 - rise * 580 - ph * 60; wave = 1 if t < st("s2b") + .2 else max(0, 1 - (t - st("s2b") - .2) * 4)
    shake = math.sin(t * 22) * 14 * (1 if st("s2b") <= t < en("s2b") else 0)
    dusty(cr, x + shake, y, r, t, 1.0, look=(math.sin(t * 1.3) * .8, .1), wave=wave, squash=.1 * math.exp(-max(0, k - .5) * 6) * math.sin(k * 20))
    g = cairo.LinearGradient(0, 1150, 0, 1700); g.add_color_stop_rgba(0, *rgb(BODY, 0)); g.add_color_stop_rgba(1, *rgb(BODY, .55)); cr.set_source(g); cr.paint()
    city(cr, NAVY, 150, spire=False)
    if t < st("s2c") - .05: big(cr, ["This is Dusty."], 400, 150, t, st("s2a") - .03, NAVY)
    elif t < st("s2d") - .05:
        d = (en("s2c") - st("s2c")) / 3.4
        for i, (w, c) in enumerate((("dust", (0xC9, 0x9A, 0x55)), ("salt", (0xFF, 0xFF, 0xFF)), ("humidity", (0x7F, 0xC4, 0xF0)))):
            k2 = pop(t, st("s2c") + (.38 + i * 1.0) * d); cx = (185, 420, 735)[i]
            if k2 > 0:
                cr.save(); cr.translate(cx, 400); cr.scale(k2, k2); wd = (190, 190, 340)[i]; rrect(cr, -wd / 2, -58, wd, 116, 58); cr.set_source_rgba(*rgb(NAVY)); cr.fill()
                text(cr, w, 0, 21, 62, c, 1, bold=True, anchor="center"); cr.restore()
    else:
        spots = [(250, 470, -.16), (560, 380, .06), (850, 520, .15), (170, 1165, .12), (915, 1165, -.12)]; n = (en("s2d") - st("s2d")) / 6
        for i, (px, py, a) in enumerate(spots):
            q = clamp((t - st("s2d") - i * n) / .22)
            if q > 0:
                z = 1 + (1 - ease(q)) * .9; cr.save(); cr.translate(px, py); cr.rotate(a); cr.scale(z, z); cr.push_group()
                cr.rectangle(-135, -160, 270, 330); cr.set_source_rgb(1, 1, 1); cr.fill_preserve(); cr.set_source_rgba(0, 0, 0, .18); cr.set_line_width(3); cr.stroke()
                photo(cr, -118, -143, 236, 240, False)
                cr.set_line_width(15); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_source_rgba(.86, .22, .18, 1); cr.move_to(-46, -70); cr.line_to(46, 22); cr.move_to(46, -70); cr.line_to(-46, 22); cr.stroke()
                cr.pop_group_to_source(); cr.paint_with_alpha(q); cr.restore()

def s3(cr, t):
    sky(cr, BLUE, BLUE_LOW); city(cr, NAVY, 330, spire=False)
    k = pop(t, C2 + .02, .45); hit = span(t, st("s3b") - .05, st("s3b") + .3)
    dx = 640 + k * 210 + hit * 25; dusty(cr, dx, 620 - hit * 10, 165, t, 1 - hit, look=(-1, .35), arms=False, squash=-.07 * hit)
    px, py, pw, ph = 70, 330 + (1 - k) * 1500, 640, 980
    rrect(cr, px, py, pw, ph, 78); cr.set_source_rgba(*rgb((0x0A, 0x12, 0x1E))); cr.fill()
    rrect(cr, px + 18, py + 18, pw - 36, ph - 36, 62); cr.set_source_rgba(*rgb((0xF4, 0xF7, 0xFB))); cr.fill()
    text(cr, "Dubai", px + 62, py + 128, 66, NAVY, 1, face="Inter Display", bold=True); text(cr, "Next days (example)", px + 62, py + 182, 34, (0x4A, 0x5A, 0x70), 1)
    rows = [("Today", "Milky", R.SQUARE[2]), ("Tue", "Gray", R.SQUARE[3]), ("Wed", "Milky", R.SQUARE[2]), ("Thu", "Clear blue", R.SQUARE[0])]
    for i, (d, v, c) in enumerate(rows):
        ry = py + 232 + i * 172; q = span(t, C2 + .35 + i * .16, C2 + .6 + i * .16)
        last = i == 3; z = 1 + (.05 * pop(t, st("s3b") - .02) if last else 0)
        cr.save(); cr.translate(px + pw / 2, ry + 72); cr.scale(z, z); cr.translate(-(px + pw / 2), -(ry + 72))
        on = last and hit > .02
        rrect(cr, px + 44, ry, pw - 88, 146, 32); cr.set_source_rgba(*rgb(mix(WHITE, BLUE, hit) if on else WHITE, q)); cr.fill()
        rrect(cr, px + 74, ry + 40, 66, 66, 17); cr.set_source_rgba(*rgb(mix(c, SUN, hit) if on else c, q)); cr.fill()
        ink = mix(NAVY, WHITE, hit) if on else NAVY
        text(cr, d, px + 168, ry + 90, 46, ink, q); text(cr, v, px + 325, ry + 90, 50, ink, q, bold=True); cr.restore()

def s4(cr, t):
    blue = t >= C3B                                                   # same shot, first with Dusty in charge, then without him
    lookout(cr, blue); cr.save(); z = 1.02 + .02 * (t - C3); cr.translate(W / 2, 1000); cr.scale(z, z); cr.translate(-W / 2, -1000)
    if blue: dusty(cr, 905, 1395, 92, t, 0, look=(-.7, .8), arms=False)
    else: dusty(cr, 895, 1385, 122, t, 1, look=(-.7, -.5), arms=False)
    frame_window(cr); tourist(cr, t, blue, droop=0); cr.restore()
    if not blue: big(cr, ["Same ticket."], 400, 160, t, st("s4a") - .03)
    else: big(cr, ["Different day."], 400, 160, t, st("s4b") - .05, SUN)
    f = 1 - clamp((t - st("s4b") - .42) / .22)                         # camera flash
    if t > st("s4b") + .4 and f > 0: cr.set_source_rgba(1, 1, 1, .85 * f); cr.paint()

def s5(cr, t):
    lv = R.LEVELS[0]; sky(cr, BLUE, BLUE_LOW); cr.arc(80 * S, Y(57), 11 * S, 0, 6.29); cr.set_source_rgba(*rgb(SUN)); cr.fill()
    cr.rectangle(0, Y(64), W, H); cr.set_source_rgba(*rgb(lv["band"])); cr.fill(); city(cr, NAVY)
    big(cr, ["Who's flying in", "for New Year?"], 380, 132, t, C4 + .02); big(cr, ["Send them this."], 700, 100, t, C4 + .75, SUN)
    e = pop(t, C4 + 1.2)
    if e > 0:
        cr.save(); cr.translate(W / 2, 860); cr.scale(e, e); rrect(cr, -330, -56, 660, 112, 56); cr.set_source_rgba(1, 1, 1, 1); cr.fill(); text(cr, "thegulfskyline.com", 0, 17, 50, NAVY, 1, bold=True, anchor="center"); cr.restore()
    text(cr, "Beta. Link in bio.", W / 2, 985, 40, WHITE, clamp(e), anchor="center")
    dusty(cr, 215, 1230 + 0 * t, 105, t, .0 if t < C4 + 1.6 else 1, look=(.8, -.6), wave=1 if t > C4 + 1.6 else 0)

def wipe(cr, t, at, color, seed):
    """Puffs of dust (or sky) that swallow the frame at a scene change."""
    q = (t - at) / .26
    if abs(q) >= 1: return
    rnd = random.Random(seed); cr.set_source_rgba(*rgb(color))
    for i in range(46):
        x, y = (i % 6) * 216 + rnd.random() * 80 - 40, (i // 6) * 262 + rnd.random() * 80 - 20
        k = clamp((1 - abs(q)) * 1.7 - rnd.random() * .5)
        if k > 0: cr.new_sub_path(); cr.arc(x, y, 250 * k, 0, 6.29)
    cr.fill()

def draw(cr, t):
    (s1 if t < C1 else s2 if t < C2 else s3 if t < C3 else s4 if t < C4 else s5)(cr, t)
    wipe(cr, t, C1, BODY, 1); wipe(cr, t, C3, BODY, 2); wipe(cr, t, C3B, BLUE, 3)
    caption(cr, t)

# ---------- sound ----------
def sound(out):
    n = int(TOTAL * SR); v = np.zeros(n); m = np.zeros(n); fx = np.zeros(n)
    for k, a in CLIPS.items():
        i = int(st(k) * SR); a = a[:n - i]; v[i:i + len(a)] += a / max(.2, np.abs(a).max()) * .8
    def note(buf, at, f, d, g, kind="pluck"):
        i = int(at * SR); L = min(int(d * SR), n - i)
        if L <= 0 or i < 0: return
        x = np.arange(L) / SR; s = np.sin(2 * np.pi * f * x) + .35 * np.sin(4 * np.pi * f * x) * np.exp(-x * 9) + .12 * np.sin(6 * np.pi * f * x) * np.exp(-x * 14)
        buf[i:i + L] += g * s * np.exp(-x * (6 if kind == "pluck" else 2.6)) * np.minimum(1, x * 250)
    beat = 60 / 112
    for b in range(int(TOTAL / beat * 2)):                             # sly minor plucks, then major once the sky clears
        at = b * beat / 2; sunny = at >= C3B; root = [220, 220, 174.6, 196][int(at / (beat * 4)) % 4] if not sunny else [261.6, 349.2, 392, 261.6][int(at / (beat * 4)) % 4]
        arp = [1, 1.5, 1.2, 1.5, 2, 1.5, 1.2, 1.5] if not sunny else [1, 1.25, 1.5, 2, 1.5, 1.25, 1.5, 2]
        note(m, at, root * arp[b % 8], .5, .10);
        if b % 4 == 0: note(m, at, root / 2, .9, .16)
    rng = np.random.default_rng(1)
    def whoosh(at, d=.5, g=.22):
        i = max(0, int((at - d / 2) * SR)); L = min(int(d * SR), n - i); w = rng.standard_normal(L); w = np.convolve(w, np.ones(14) / 14, "same"); fx[i:i + L] += g * w * np.sin(np.linspace(0, np.pi, L)) ** 2
    def popfx(at, f=520, g=.25):
        i = int(at * SR); L = min(int(.11 * SR), n - i); x = np.arange(L) / SR; fx[i:i + L] += g * np.sin(2 * np.pi * (f * x + 2600 * x * x)) * np.exp(-x * 34)
    whoosh(C1); whoosh(C2, .4, .12); whoosh(C3, .4, .14); whoosh(C3B)
    d = (en("s2c") - st("s2c")) / 3.4
    for i in range(3): popfx(st("s2c") + (.38 + i) * d, 460 + 90 * i)
    k = (en("s2d") - st("s2d")) / 6
    for i in range(5): popfx(st("s2d") + i * k, 300, .2)
    for i, f in enumerate((783.99, 1046.5)): note(fx, st("s3b") + .02 + i * .09, f, .8, .13, "bell")
    whoosh(st("s4b") + .42, .16, .3); popfx(C4 + 1.2, 560)
    env = np.convolve(np.abs(v), np.ones(2400) / 2400, "same"); duck = 1 - .45 * np.clip(env / .08, 0, 1)
    mix_ = v + m * duck * .75 + fx * .8; f = int(.5 * SR); mix_[-f:] *= np.linspace(1, 0, f)
    sf.write(out, np.clip(mix_ / np.abs(mix_).max() * .93, -1, 1), SR)

if __name__ == "__main__":
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    def frame(t): cr = cairo.Context(surf); cr.set_antialias(cairo.ANTIALIAS_GOOD); draw(cr, t); surf.flush()
    print(VOICE, "total", round(TOTAL, 2), {k: tuple(round(x, 2) for x in v) for k, v in AT.items()})
    if "--stills" in sys.argv:
        ts = [0, st("s1b") + .45, C1 + .08, st("s2a") + .5, en("s2c") - .1, en("s2d") - .2, st("s3a") + 1, st("s3b") + .6, st("s4a") + .4, C3B, st("s4b") + .33, st("s4b") + .85, C4 + 2.2]
        os.makedirs("st", exist_ok=True)
        for i, t in enumerate(ts): frame(t); surf.write_to_png(f"st/{i:02d}.png")
        subprocess.run("ffmpeg -v error -y -i st/%02d.png -vf scale=360:-1,tile=7x2 -frames:v 1 sheet.png", shell=True, check=True); sys.exit()
    sound("mix.wav"); tmp, final = f"{VOICE}.part.mp4", f"ep1-{VOICE}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "mix.wav", "-map", "0:v", "-map", "1:a",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", tmp], stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)): frame(i / FPS); ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, final); print(final)
