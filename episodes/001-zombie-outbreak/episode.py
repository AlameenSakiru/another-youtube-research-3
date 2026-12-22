"""Episode 1: I Simulated 365 Days of a Zombie Apocalypse in All 50 States.

Narration and shots. Every number spoken here is recomputed from the simulation logs by check_facts.py.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(HERE)), "studio"), HERE]
from shots import *
from episode import Scene
from ranking import RANK_SCENES, RANK_MUSIC, tint
R, J, JF = "hero_jan", "hero_jul", "hero_julfast"
META = dict(title="I Simulated 365 Days of a Zombie Apocalypse in All 50 States", seed=101, size=(1920, 1080), seg_crf=15,
            chapters=dict(open="One bite", layers="What's real, and the rules", zero="Day zero, Atlanta", fall="The South falls", line="The line they can't cross", thaw="Spring", hunger="What the zombies don't kill",
                          july="Same outbreak, in July", thousand="1,000 outbreaks", rank_intro="All 50 states, ranked", top_KS="The top ten", learn="The one number that changes everything", end="Your state"))
EAST = dict(x=1000, y=1480, w=1750, tilt=54, turn=-16)
USA = dict(US, tilt=27); LOW = dict(x=60, y=1560, w=3500, tilt=47, turn=5)
ATL = (-84.40, 33.75)
BIG = ["Atlanta", "Miami", "Dallas", "Houston", "Los Angeles", "San Francisco", "Seattle", "Denver", "Chicago", "Minneapolis", "New York", "Boston", "Phoenix", "Nashville", "Charlotte", ("Washington, D.C.", 1)]


def mix(a, b, k): return a if k <= 0 else b if k >= 1 else cv2.addWeighted(a, 1 - k, b, k, 0)


# ------------------------------------------------------------------ cold open
def d_open(S):
    t = S.t; s = st(run=R); a, b = S.s(3), S.e(3) + .5
    cam = fly(t, (-1, dict(EAST, w=1500)), (S.e(1) + .1, USA), (S.s(2) + .15, dict(USA)), (S.s(2) + 1.5, at_city(*ATL, 1500, 42, -8)), (a + .2, at_city(*ATL, 1650, 42, -8)), (b - .4, dict(USA, tilt=24)), (S.s(4) + .4, dict(USA, tilt=24)), (S.e(5) + .6, dict(LOW, w=3250)), (S.s(7) + .2, dict(USA, tilt=30)), (S.T + 1, dict(USA, tilt=30, w=5000)))
    day = along(t, (0, 0), (a, 8), (a + .8, 16), (b, 51), (S.T, 51)); night = 1 - S.on(3, -.3, .8); ln = S.on(4, .35, 1.1) * (1 - S.on(7, .9, 1.2))
    im = s.frame(cam, day=day, t=t, dim=lerp(1, .42, night), gold=lerp(1, 1.5, night), winter=.25 + .75 * ln, line=ln, border=.22, red=ramp(t, a - .1, a + .4), hl=None)
    k7 = S.on(7, 1.0, 1.3)
    if k7 > 0: q = st("jul", run=J); im = mix(im, q.frame(cam, day=51, t=t, winter=.0, border=.22), k7)
    k6 = S.on(6, -.15, .35) * (1 - S.on(7, -.25, .35))
    if k6 > 0: im = mix(im, wall(t - S.s(6) + 1.2, im.shape), k6)
    u = Ui(im)
    if 0 < S.on(0) and t < S.s(2) + .1:
        n = 340.1e6 * out(ramp(t, S.w(1, "three") - .1, S.e(1) - .7)); u.shade(0, 1080, 0, 700, .75 * S.on(1), 0); u.text(64, 960, f"{int(n):,}", 118, INK, "black", a=S.on(1) * (1 - S.on(2, -.2, .3)), tab=True, track=-2); u.text(70, 1016, "PEOPLE", 30, GOLD, "text", a=S.on(1) * (1 - S.on(2, -.2, .3)), track=6)
    if S.s(2) < t < a + 1.2: x, y, ok = s.to_screen(*ll(*ATL)); g = pulse(t, S.w(2, "one"), a + 1.0, .15, .5); u.ping(x, y, t, RED, 150, g)
    if t > a and k6 <= 0: hud(u, R if k7 < .5 else J, day, S.on(3) * (1 - .0 * k7))
    if S.on(5) > 0:
        for w, x0 in (("NO WALL.", 64), ("NO ARMY.", 520), ("NO CURE.", 985)): u.text(x0, 965, w, 84, INK, "black", a=S.at(5, w.split()[1][:4].lower(), .2) * (1 - S.on(6, -.3, .3)), track=-1)
    return u


_wall = {}
def wall(t, shape, cols=6, rows=6, speed=26):
    """Many recorded outbreaks from the 1,000, playing side by side."""
    import glob, geo
    H, W = shape[:2]; fs = sorted(glob.glob(os.path.join(geo.CACHE, "many", "wall_*.npz")))[:cols * rows]; o = np.zeros((H, W, 3), np.uint8); o[:] = (6, 10, 16); cw, chh = W // cols, H // rows
    for i, f in enumerate(fs):
        if f not in _wall: q = np.load(f, allow_pickle=True); _wall[f] = q["f"]
        F = _wall[f]; d = min(len(F) - 1.001, max(0, t * speed / 3 * (1 + .0 * i))); a = int(d); k = d - a; P = F[a].astype(np.float32) * (1 - k) + F[a + 1] * k; P0 = F[0, 0].astype(np.float32); us = P0 > 0
        alive = np.clip((P[0] - P0) / 40 + 1, 0, 1.6); g = (P0 / 255) ** 1.35 * alive * 1.75; z = np.clip((P[1] - 14) / 150, 0, 1) ** .8; c = np.stack([30 * us + 255 * g + 250 * z, 36 * us + 186 * g * (1 - z) + 52 * z, 46 * us + 86 * g * (1 - z) + 26 * z], -1)
        c = cv2.resize(np.clip(c, 0, 255), (int((chh - 14) * P0.shape[1] / P0.shape[0]), chh - 14), interpolation=cv2.INTER_LINEAR).astype(np.uint8); y, x = (i // cols) * chh + 7, (i % cols) * cw + (cw - c.shape[1]) // 2; o[y:y + c.shape[0], x:x + c.shape[1]] = c
    return o


# ------------------------------------------------------------------ the idea, the map, the rules
def d_cornell(S):
    s = st(run=R); t = S.t; im = s.frame(fly(t, (0, dict(x=300, y=1500, w=4300, tilt=34, turn=-6)), (S.T, dict(x=-350, y=1750, w=3300, tilt=44, turn=6))), day=0, dim=.62, gold=.8, hl=[log(R)["six"][q] for q in ("MT", "ID", "WY")], hlA=S.at(1, "northern", .6) * (1 - S.on(3)), others=.55)
    u = Ui(im); a = S.on(0, .1, .5) * (1 - S.on(1, -.1, .5)); y0 = 250 + 40 * (1 - a)
    if a > .01:
        u.c.saveLayerAlpha(None, int(255 * a)); u.box(520, y0, 880, 560, 10, 1, "#F4F1EA", 0); u.text(580, y0 + 70, "PHYSICAL REVIEW E  92, 052801 (2015)", 22, "#7A736A", "text", shadow=0, track=1.5)
        for i, l in enumerate(("You can run, you can hide:", "The epidemiology and statistical", "mechanics of zombies")): u.text(580, y0 + 146 + i * 58, l, 47, "#17191D", "black", shadow=0, track=-.8)
        u.text(580, y0 + 322, "Alexander A. Alemi, Matthew Bierbaum,", 25, "#55504A", "med", shadow=0); u.text(580, y0 + 356, "Christopher R. Myers, James P. Sethna", 25, "#55504A", "med", shadow=0); u.text(580, y0 + 392, "Cornell University", 25, "#8A837A", "med", shadow=0)
        for i, w in enumerate((760, 730, 750, 420)): u.c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(580, y0 + 432 + i * 26, w, 9), 4, 4), u.p("#17191D", .13))
        u.c.restore()
    k = S.on(2, 0, .3)
    if k: u.title("No cars. No planes.", None, k * (1 - S.on(3, -.1, .3)))
    return u


def d_layers(S):
    s = st(run=R); t = S.t; cam = fly(t, (0, dict(x=300, y=1600, w=4900, tilt=36, turn=-7)), (S.T, dict(x=-250, y=1700, w=4300, tilt=42, turn=7)))
    seg = [("rivers", S.w(1, "rivers") - .3, S.s(2)), ("roads", S.s(2), S.s(4)), ("temp", S.s(4), S.T + 1)]; ov, A = None, 0
    for n, a, b in seg:
        q = pulse(t, a, b + .15, .45, .3)
        if q > A: ov, A = n, q
    im = s.frame(cam, day=0, dim=lerp(.36, .95, S.on(1, -.1, .6)), gold=lerp(1.6, .5, S.on(1, -.1, .6)), over=ov, overA=A * dict(rivers=1, roads=.85, temp=.82).get(ov, 0), t=t); u = Ui(im)
    if S.on(3) > 0:
        import sims.outbreak as o
        a = S.on(3, 0, .3) * (1 - S.on(4, -.2, .3))
        for i, (n, lo, la, w) in enumerate(o.AIR):
            if la > 50 or lo < -150: continue
            x, y, ok = s.to_screen(*ll(lo, la)); g = a * ease(ramp(t, S.s(3) + i * .012, S.s(3) + .25 + i * .012)); u.dot(x, y, 5 + 5 * w / 6.6, "#FFFFFF", g, glow=9)
    T = [("Every person", "Kontur population map, 400 m hexagons"), ("Every mountain and river", "terrain and water that slow a walker"), ("The highway network", "where people will run"), ("68 airports", "where it gets a head start"), ("January temperature", "1991 to 2020 averages, NOAA")]
    for i, (a_, b_) in enumerate(T): u.title(a_, b_, S.on(i, 0, .3) * (1 - (S.on(i + 1, -.25, .25) if i < 4 else 0)))
    if S.on(4) > 0:
        a = S.on(4, .4, .5); x0, w0 = 1380, 420
        import overlays
        g = overlays.ramp(np.linspace(-16, 18, w0), [(-16, "#EAF6FF"), (-9, "#7CC4F5"), (-3, "#2E86C9"), (1, "#1C3E63"), (5, "#4A2B24"), (10, "#A8452B"), (18, "#F08A3C")])
        for i in range(0, w0, 3): u.c.drawRect(skia.Rect.MakeXYWH(x0 + i, 948, 3.4, 16), u.p(tuple(int(v) for v in g[i]), a))
        for v, l in ((-16, "3°F"), (0, "32°F"), (18, "64°F")): u.text(x0 + (v + 16) / 34 * w0, 1000, l, 24, INK, "med", "c", a)
    return u


RULES = ["You turn in about a day", "They walk. You drive and fly.", "They stay where the food is", "People learn, slowly", "Water and mountains stop them", "Below freezing, they freeze", "?"]
def d_rules(S):
    t = S.t; i = max([k for k in range(8) if t >= S.s(k) - .12] or [0]); u = None; a, b = S.s(i) - .12, (S.s(i + 1) - .12 if i < 7 else S.T); v = (t - a) / (b - a)
    if i in (0, 7): s = st(run=R); im = s.frame(dict(x=lerp(200, -100, v), y=1650, w=4600, tilt=40, turn=lerp(-6, 0, v)), day=0, dim=.5, gold=.9); u = Ui(im)
    elif i == 1:
        s = st(run=R); im = s.frame(at_city(-84.40, 33.765, lerp(17, 13, v), 46, lerp(0, 9, v)), day=5, patch="atl", sim=False, gold=.10, dim=.92, border=0, exag=1.1, bloom=.3); u = Ui(im); Q = crowd(-84.39, 33.765, 240, 4, 5); px = many(s, Q + .10 * np.c_[np.sin(t * .8 + np.arange(240)), np.cos(t * .7 + np.arange(240) * 2)]); u.dots(px[1:], "#FFE0A6", 9, .9); k = S.at(1, "bitten", .15); g = S.at(1, "turn", .25, nth=0); x, y = px[0]
        if k: u.ping(x, y, t, RED, 95, k * (1 - g)); u.dot(x, y, 9 + 7 * g, "#FFB347" if g < .5 else RED, 1, glow=10 + 16 * g)
        else: u.dot(x, y, 5, "#FFE0A6")
    elif i == 2:
        s = st(run=R); im = s.frame(at_city(-84.4, 33.9, lerp(900, 1150, v), 46, lerp(-10, -2, v)), day=0, dim=.7, gold=.55, over="roads", overA=.26); u = Ui(im); traffic(u, s, ll(*ATL), 700, t, 0, 1500, speed=26, size=6.5); f = S.at(2, "fly", .3)
        if f:
            for n, (lo, la) in enumerate(((-71, 42.4), (-87.9, 42), (-80.3, 25.8), (-97, 32.9), (-104.7, 39.9), (-73.8, 40.6))): plane(u, s, ATL, (lo, la), ramp(t, S.w(2, "fly") - .1 + n * .12, S.w(2, "fly") + 1.5 + n * .12), f)
    elif i == 3: s = st(run=R); d = lerp(17, 36, ease(v)); im = s.frame(at_city(-84.4, 33.6, 620, 44, lerp(6, -4, v)), day=d, gold=.8, dim=.9, t=t, border=.3); u = Ui(im); cities(u, s, R, d, ["Atlanta", "Birmingham", "Chattanooga", "Macon", "Columbus"])
    elif i == 4:
        s = st(run=R); im = s.frame(dict(x=lerp(-300, 0, v), y=1650, w=4200, tilt=36, turn=4), day=0, dim=.30, gold=.55); u = Ui(im); u.box(1010, 250, 800, 560, 18, .72); f = plot(u, 1120, 330, 630, 380, (0, 120), (0, 1), ((0, "alarm"), (45, "45 days"), (90, "90"), (120, "")), ((0, "0%"), (.5, "50%"), (1, "100%")), 1); g = ease(ramp(t, S.w(4, "slowly") - .3, S.w(4, "two") + .3)) * 120
        q = np.linspace(0, max(.5, g), 90); u.line([f(x, 1 - math.exp(-x / 45)) for x in q], GOLD, 1, 6, glow=10); u.text(1120, 296, "HOW GOOD PEOPLE ARE AT STOPPING ONE", 22, MUTE, "text", track=1.5)
        if g > 45: x, y = f(45, 1 - math.exp(-1)); u.c.drawLine(x, y, x, 710, u.p(INK, .5, w=2)); u.dot(x, y, 10, INK, 1, glow=8); u.text(x + 22, y + 34, "about two thirds", 34, INK, "bold", a=ease(ramp(g, 45, 52)))
    elif i == 5:
        s = st(run=R); d = lerp(24, 34, ease(v)); im = s.frame(at_city(-89.9, 35.4, 560, 48, lerp(-14, -4, v)), day=d, dim=.95, gold=.7, over="rivers_fine", overA=.95, t=t, border=.15); u = Ui(im); cities(u, s, R, d, ["Memphis", "Little Rock", "Nashville"])
    elif i == 6:
        s = st(run=R); k = S.at(6, "freezing", .9, off=-.25); im = s.frame(dict(x=lerp(500, 350, v), y=1850, w=lerp(2500, 2900, v), tilt=44, turn=-4), day=46, winter=k, line=k, dim=1, t=t); u = Ui(im)
    if i >= 1:
        n = min(i, 7); k = ease(ramp(t, a, a + .3)); u.shade(0, 1080, 0, 640, .8, 0); u.text(64, 968, str(n), 150, GOLD if n < 7 else RED, "black", a=k); u.text(64 + (118 if n != 1 else 92), 952, RULES[n - 1] if n < 7 else "Not yet.", 66, INK, "black", a=k, track=-1)
        for q in range(7): u.c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(66 + q * 58, 1012, 46, 6), 3, 3), u.p(GOLD if q < n else "#FFFFFF", 1 if q < n else .22))
    else: u.title("The rules", None, S.at(0, "rules", .3))
    return u


def plane(u, s, a, b, k, al=1.0, h=.17, col="#FFFFFF"):
    """One flight between two lon/lat points, k = 0..1 along the way."""
    if k <= 0 or al <= 0: return
    A, B = np.array(ll(*a)), np.array(ll(*b)); q = np.linspace(0, k, 40); d = np.hypot(*(B - A)); X = A + (B - A) * q[:, None]; Z = 4 * h * d * q * (1 - q); p = np.c_[X, Z, np.ones(40)] @ s.M.T; x, y = (p[:, 0] / p[:, 3] * .5 + .5) * u.W, (.5 - p[:, 1] / p[:, 3] * .5) * u.H
    u.line(np.c_[x, y], col, .75 * al, 2.6, glow=5); u.dot(x[-1], y[-1], 5, "#FFFFFF", al, glow=8)


# ------------------------------------------------------------------ act 1: nobody knows
def d_zero(S):
    t = S.t; s = st(run=R); city0 = at_city(-84.40, 33.72, 46, 50, 10); ap = at_city(-84.43, 33.66, 24, 44, 4)
    cam = fly(t, (0, dict(USA, w=4700)), (S.e(0) + .2, at_city(-84.40, 33.75, 62, 47, 0)), (S.s(1) + 1.6, ap), (S.e(1), dict(ap, w=21)), (S.s(2) + .6, at_city(-84.39, 33.76, 15, 46, 14)), (S.s(3), at_city(-84.39, 33.76, 16, 46, 16)), (S.s(4), city0), (S.e(4) + .1, dict(city0, w=52)), (S.T, dict(city0, w=58, turn=20)))
    w = cam["w"]; k = ramp(math.log(w), math.log(400), math.log(120)); im = s.frame(cam, day=0, sim=False, patch="atl2" if w < 900 else None, gold=lerp(1, .22, k), dim=lerp(.8, .85, k), border=.25 * (1 - k), exag=lerp(24, 1.2, k) if w > 60 else 1.2, bloom=.4); u = Ui(im)
    if t < S.s(1): u.title("January 1", "Atlanta, Georgia", S.on(0, .2, .4) * (1 - S.on(1, -.35, .3)))
    k1 = S.on(1, .6, .4) * (1 - S.on(2, -.3, .3))
    if k1: x, y, _ = s.to_screen(*ll(-84.427, 33.640)); u.ping(x, y, t, "#FFFFFF", 80, k1 * .8); u.label(x, y, "Hartsfield-Jackson Atlanta International", k1, 32, sub="busiest airport on Earth, 106.3M passengers in 2025", dot=INK)
    Q = crowd(-84.39, 33.765, 4000, 6, 5); D = [(S.w(2, "bitten"), 1), (S.w(3, "fourteen"), 14), (S.s(4), 26), (S.w(5, "three"), 327), (S.T, 327)]; n = 0
    for (a, m), (b, q) in zip(D[:-1], D[1:]):
        if a <= t: n = m + (q - m) * ease(ramp(t, max(a, b - 1.4), b))
    if n >= 1: people(u, s, Q, int(n), t, size=lerp(14, 6, ramp(w, 16, 50)), wander=.10)
    if S.s(2) < t < S.s(3): x, y = many(s, Q[:1])[0]; u.ping(x, y, t, RED, 130, S.at(2, "bitten", .2))
    if S.on(4) > 0 and t < S.s(5) + .5: a = S.w(4, "boards"); q = ramp(t, a, a + 2.6); A = np.array(ll(-84.43, 33.64)); p = A + (np.array(ll(-71, 42.36)) - A) / 1500 * 75 * ease(q); m = np.r_[p, 9 * q, 1] @ s.M.T; x, y = (m[0] / m[3] * .5 + .5) * u.W, (.5 - m[1] / m[3] * .5) * u.H; x0, y0, _ = s.to_screen(*A); u.line([(x0, y0), (x, y)], "#FFFFFF", .5, 2.5); u.dot(x, y, 7, RED, 1, glow=12); u.label(x, y, "Flight to Boston", 1 - S.on(5, 0, .4), 32, dot=RED)
    if t > S.s(2): dd = along(t, (S.s(2), 0), (S.s(3), 3), (S.s(4), 4), (S.s(5), 7), (S.T, 7)); u.hud(round(dd), date(R, round(dd)), None, None, S.on(2)); u.text(1856, 78, "BITTEN", 24, MUTE, "text", "r", S.on(2), track=3); u.text(1856, 132, f"{int(n):,}", 60, INK, "black", "r", S.at(2, "bitten", .2), tab=True)
    return u


def d_flights(S):
    t = S.t; s = st(run=R); day = along(t, (0, 4.9), (S.e(0) + .2, 8.4), (S.s(1) + .4, 9.6), (S.s(1) + 1.6, 11), (S.e(2), 11.9), (S.w(3, "every"), 14), (S.T, 14.2)); cl = S.at(3, "closes", .25)
    cam = fly(t, (0, dict(x=60, y=1760, w=4900, tilt=32, turn=-4)), (S.s(3), dict(USA, w=5200)), (S.T, dict(x=0, y=1650, w=4700, tilt=34, turn=5))); im = s.frame(cam, day=day, t=t, dim=.72, gold=.8, border=.2, winter=.3); u = Ui(im)
    arcs(u, s, R, day, 1 - .55 * cl, fade=3.4, life=.42); seen = {b for f, a, b in log(R)["flights"] if f <= day - .3}
    import sims.outbreak as o
    for n, lo, la, w in o.AIR:
        if la > 50 or lo < -150: continue
        x, y, _ = s.to_screen(*ll(lo, la)); hit = n in seen; u.dot(x, y, 6 if hit else 4, RED if hit else "#FFFFFF", .95 if hit else .5, glow=8 if hit else 0)
        if cl and hit: r = 11; u.c.drawLine(x - r, y - r, x + r, y + r, u.p(INK, cl, w=3)); u.c.drawLine(x - r, y + r, x + r, y - r, u.p(INK, cl, w=3))
    names = {"Phoenix": "phoenix", "Portland": "portland", "Houston": "houston", "Chicago": "chicago", "Miami": "miami"}
    for n, w in names.items():
        a = S.at(0, w, .2) * (1 - S.on(3, 0, .4)); x, y, _ = s.to_screen(*ll(*[(q[1], q[2]) for q in o.AIR if q[0] == n][0]))
        if a: u.label(x, y, n, a, 30, dot=RED, side=-1 if n == "Portland" and False else 1); u.ping(x, y, t, RED, 60, a * (1 - ramp(t, S.w(0, w) + .8, S.w(0, w) + 1.4)))
    x, y, _ = s.to_screen(*ll(*ATL)); u.label(x, y, "Atlanta", 1, 30, dot=RED); hud(u, R, day, 1)
    if S.on(1) > 0: u.title("Day 11: the alarm", "7,693 people already bitten", S.at(1, "day", .3) * (1 - S.on(3, -.2, .3)))
    if S.on(4) > 0: n = 696 * out(ramp(t, S.w(4, "six"), S.w(4, "passengers"))); u.title(f"{int(n)} infected passengers", "already landed, at 57 airports", S.at(4, "six", .25) * (1 - S.on(5, -.1, .3)))
    return u


# ------------------------------------------------------------------ act 2: the fall
def d_atlanta(S):
    t = S.t; s = st(run=R); day = along(t, (0, 14.3), (S.w(0, "nineteen") + .2, 19), (S.s(3), 21), (S.T, 26.6)); x, y = ll(*ATL)
    cam = fly(t, (0, dict(x=x, y=y, w=330, tilt=44, turn=-14)), (S.s(1), dict(x=x, y=y + 10, w=420, tilt=48, turn=-8)), (S.s(3), dict(x=x + 40, y=y + 40, w=760, tilt=50, turn=-2)), (S.T, dict(x=x + 40, y=y + 90, w=1250, tilt=48, turn=8)))
    ro = S.on(1, 0, .6); im = s.frame(cam, day=day, t=t, border=.3, gold=.85, red=.95, over="roads", overA=.32 * ro); u = Ui(im)
    if ro: traffic(u, s, (x, y), 640, t, bad=.24 * S.on(2, 0, .8), n=1900, a=ro * .95, speed=17, size=lerp(5, 3.4, ramp(cam["w"], 400, 1200)))
    cities(u, s, R, day, ["Atlanta", "Birmingham", "Charlotte", "Nashville", "Chattanooga", "Columbia", "Knoxville", "Macon", "Jacksonville", "Montgomery"], 1); hud(u, R, day)
    return u


def d_fall(S):
    t = S.t; s = st(run=R); day = along(t, (0, 26), (S.e(0) + .1, 29.6), (S.w(1, "thirty-one"), 31), (S.w(1, "thirty-three"), 33), (S.w(1, "thirty-four"), 34), (S.w(1, "thirty-five") + .2, 35.4), (S.s(2) + .2, 36), (S.s(3), 38), (S.w(3, "forty") + .1, 40), (S.w(4, "fifty-one") + .3, 51), (S.T, 51.4))
    cam = fly(t, (0, dict(x=500, y=1350, w=3500, tilt=40, turn=-6)), (S.s(1), dict(x=0, y=1450, w=4300, tilt=36, turn=2)), (S.s(3), dict(USA)), (S.T, dict(USA, w=4950, tilt=25))); im = s.frame(cam, day=day, t=t, border=.25, winter=.45); u = Ui(im)
    k = S.on(3, 0, .6); west = ("Las Vegas", "Los Angeles")                                        # the Alaska and Hawaii boxes cover this corner
    names = [n for n in BIG + [("Birmingham", -1), ("Las Vegas", 1), "New Orleans", ("Kansas City", -1), "St. Louis"] if (n if isinstance(n, str) else n[0]) != "Seattle"]                    # Seattle sits under the day counter
    cities(u, s, R, day, [n for n in names if (n if isinstance(n, str) else n[0]) not in west], 1, 26); cities(u, s, R, day, [n for n in names if (n if isinstance(n, str) else n[0]) in west], 1 - k, 26); hud(u, R, day); insets(u, R, day, t, k)
    if S.on(2) > 0: u.title("1 in 10 gone", "Remember this. A clock just started.", S.at(2, "one", .25, nth=1) * (1 - S.on(3, -.2, .3)))
    return u


# ------------------------------------------------------------------ the line
def d_line(S):
    t = S.t; s = st(run=R); day = along(t, (0, 51.4), (S.s(1) - .1, 51.4), (S.s(1) + 1.3, 30), (S.s(5), 30), (S.s(6) + .5, 51), (S.T, 51)); msp = at_city(-93.262, 44.975, 34, 48, -8)
    cam = fly(t, (0, dict(USA, w=4950, tilt=25)), (S.s(1) - .1, dict(x=250, y=1900, w=3900, tilt=38, turn=0)), (S.s(2), at_city(-93.26, 44.97, 120, 46, -14)), (S.s(3) - .2, msp), (S.e(5) - .4, dict(msp, w=24, turn=4)), (S.s(6) + 1.2, dict(LOW, y=1700, w=3900, tilt=42)), (S.T, dict(USA, tilt=30, w=4900)))
    w = cam["w"]; k = ramp(math.log(w), math.log(500), math.log(140)); wi = .5 + .5 * S.on(1); ln = S.on(6, .3, 1.0)
    im = s.frame(cam, day=day, t=t, sim=k < .5, patch="msp" if w < 700 else None, gold=lerp(1, .20, k), dim=lerp(1, .88, k), border=.25 * (1 - k), winter=wi, line=ln, exag=lerp(20, 1.4, k) if w > 60 else 1.4, bloom=lerp(.55, .4, k)); u = Ui(im)
    if k > .5: snow(u, t, .75 * ramp(k, .5, 1)); u.shade(0, 0, 0, 1080, .1, .35)
    c = 1 - S.on(5, 0, .8)
    if S.s(3) - .1 < t < S.s(6) + .3: x, y, _ = s.to_screen(*ll(-93.262, 44.975)); a = S.on(3, 0, .15) * (1 - S.on(6, -.4, .4)); col = RED if S.at(5, "froze", .4) < .5 else ICE; u.ping(x, y, t, col, 110, a * (1 - S.at(5, "froze", .4))); u.dot(x, y, 12, col, a, glow=16); u.label(x + 20, y, "1 zombie", a, 50, dot=col)
    if S.on(1) > 0: hud(u, R, day, 1)
    if S.on(4) > 0: u.title("15°F  /  −9°C", "average January day in Minneapolis", S.at(4, "fifteen", .25) * (1 - S.on(6, -.4, .3)))
    a = S.at(7, "ninety", .3); b = S.at(7, "hundred", .3)
    if a: x, y, _ = s.to_screen(350, 960); u.text(x, y, "94.6M zombies", 74, "#FFFFFF", "black", "c", a, .95, -1); u.text(x, y + 42, "SOUTH OF THE LINE", 24, "#FFC9BE", "text", "c", a, .95, 3)
    if b: x, y, _ = s.to_screen(150, 2420); u.text(x, y, "132M people", 74, "#FFFFFF", "black", "c", b, .95, -1); u.text(x, y + 42, "NORTH OF THE LINE", 24, "#BFE4FF", "text", "c", b, .95, 3)
    return u


_sn = None
def snow(u, t, a):
    """Light snowfall for close shots."""
    global _sn
    if _sn is None: r = np.random.default_rng(2); _sn = (r.random((520, 2)), r.uniform(.4, 1.6, 520))
    p, z = _sn; y = (p[:, 1] + t * .075 * z) % 1.05; x = (p[:, 0] + .012 * np.sin(t * .8 + z * 9) + t * .012 * z) % 1
    for lo, hi, sz in ((.4, .8, 3), (.8, 1.2, 4.6), (1.2, 1.7, 6.6)): m = (z >= lo) & (z < hi); u.dots(np.c_[x[m] * u.W, y[m] * u.H], "#FFFFFF", sz, a * .75)


@functools.lru_cache(None)
def centre(code): c = {c: q for c, _, q in usa.states()}[code].representative_point(); return ll(c.x, c.y)


def statelab(u, s, code, lines, a, size=44):
    """Two-line label centred on a state."""
    if a <= .01: return
    x, y, _ = s.to_screen(*centre(code)); u.text(x, y - 6, lines[0], size * .56, INK, "text", "c", a, 1.0, 3); u.text(x, y + size * .86, lines[1], size, INK, "black", "c", a, .95, tab=True)


def d_north(S):
    t = S.t; s = st(run=R); L = log(R); day = along(t, (0, 51), (S.e(1), 60), (S.e(2), 60), (S.T, 61)); cam = fly(t, (0, dict(USA, tilt=30, w=4900)), (S.s(1), dict(x=-500, y=2150, w=2700, tilt=46, turn=-4)), (S.e(2) + .4, dict(x=-800, y=2350, w=1900, tilt=48, turn=4)), (S.T, dict(x=-300, y=1850, w=4300, tilt=36, turn=0)))
    h = S.on(1, 0, .5) * (1 - S.on(3, 0, .6)); im = s.frame(cam, day=day, t=t, winter=1, line=.9, gold=1.25, border=.3, hl=[L["six"]["WY"], L["six"]["MT"]] if h > .01 else None, hlA=h, others=.72); u = Ui(im)
    traffic(u, s, np.array([-100., 700.]), 2300, t, 0, 2600, a=.95 * (1 - S.on(3, 0, .8)), speed=60, size=3.6); f = lambda c: float(np.interp(day, L["day"], L["state_alive"][:, L["six"][c]]))
    statelab(u, s, "WY", ("WYOMING", f"{f('WY') / 1e6:.2f}M"), S.on(1, .2, .4) * (1 - S.on(3, 0, .4)), 58); statelab(u, s, "MT", ("MONTANA", f"{f('MT') / 1e6:.2f}M"), S.on(2, 0, .3) * (1 - S.on(3, 0, .4)), 58); hud(u, R, day)
    u.fade(.0 + 1.0 * S.at(4, "ends", .3) * 0); return u


def d_thaw(S):
    t = S.t; s = st(run=R); day = along(t, (0, 60), (S.s(1), 62), (S.e(1) + .3, 100), (S.s(2) - .05, 100), (S.s(2) + .7, 40), (S.e(2), 40.5), (S.w(3, "sixty") + .2, 60), (S.s(4) - .1, 60), (S.e(4), 66.5), (S.s(5) + .9, 40), (S.w(5, "fourteen") + .7, 62), (S.s(8), 63), (S.w(8, "may"), 120), (S.T, 120))
    ny = at_city(-73.95, 40.75, 420, 44, -8); msp = at_city(-93.26, 44.97, 560, 44, 0)
    cam = fly(t, (0, dict(USA, tilt=32, w=4700)), (S.s(2) - .2, dict(x=100, y=1950, w=4300, tilt=38, turn=4)), (S.s(2) + 1.1, ny), (S.e(3) + .1, dict(ny, w=330, turn=4)), (S.s(4) + .9, dict(x=200, y=2000, w=3900, tilt=38, turn=0)), (S.e(4), dict(x=100, y=2000, w=3700, tilt=38, turn=2)), (S.s(5) + 1.2, msp), (S.T, dict(msp, w=700, turn=12)))
    im = s.frame(cam, day=day, t=t, winter=1, line=.95, border=.28, gold=lerp(1, .85, ramp(cam["w"], 900, 400))); u = Ui(im); hud(u, R, day, 1); a = S.on(2, .5, .4) * (1 - S.on(4, -.2, .4))
    if a:
        v = city(R, "New York", day); x, y, _ = s.to_screen(*ll(-73.95, 40.75)); u.shade(0, 1080, 0, 640, .8 * a, 0); u.text(64, 930, f"{100 * v:.0f}%", 150, INK if v > .5 else RED, "black", a=a, tab=True); u.text(64, 990, "of New York City still there", 38, MUTE, "semi", a=a); u.label(x, y, "New York City", a, 32, dot=GOLD if v > .5 else RED); cities(u, s, R, day, ["Philadelphia", "Hartford", "Trenton", "New Haven", "Albany"], a, 24)
    b = S.on(4, .2, .3) * (1 - S.on(5, 0, .4))
    for n, w in (("Salt Lake City", "salt"), ("Cleveland", "cleveland"), ("Omaha", "omaha")):
        x, y, _ = s.to_screen(*ll(*lonlat(R, n))); q = S.at(4, w, .2); u.label(x, y, n, b * max(.35, q), 34, dot=RED if q > .5 else GOLD, strike=q)
    c = S.on(5, .7, .4)
    if c:                                                                # they ride in with refugees while it is still far below freezing, then thaw into a city that has learned to fight
        L = log(R); z = float(np.interp(day, np.arange(len(L["city"])), L["city"][:, L["ix"]["Minneapolis"], 1])); traffic(u, s, np.array([250., 1350.]), 1500, t, .06, 2600, a=.9 * c * (1 - S.on(8, 0, .6)), speed=26, size=4.2)
        ice = S.at(6, "frozen", .3) * (1 - S.on(8, 0, .4)); x, y, _ = s.to_screen(*ll(-93.26, 44.97)); u.label(x, y, "Minneapolis", c, 38, dot=GOLD); u.shade(0, 1080, 0, 640, .8 * c, 0); u.text(64, 930, f"{int(z):,}", 150, ICE if ice > .5 else INK, "black", a=c, tab=True); u.text(64, 990, "zombies in Minneapolis" + (", all frozen" if ice > .5 else ""), 38, MUTE, "semi", a=c)
    return u


# ------------------------------------------------------------------ hunger, one year later
def d_hunger(S):
    t = S.t; s = st(run=R); day = along(t, (0, 60), (S.w(1, "two"), 200), (S.s(3), 200), (S.s(3) + .9, 31), (S.s(4), 31), (S.w(4, "after"), 61), (S.s(5), 70), (S.T, 200)); bos = at_city(-71.06, 42.355, 40, 50, 10)
    cam = fly(t, (0, at_city(-71.2, 42.4, 420, 46, -6)), (S.s(1) + .8, bos), (S.e(2) + .2, dict(bos, w=30, turn=24)), (S.s(3) + 1.3, dict(x=300, y=1650, w=4700, tilt=34, turn=-4)), (S.T, dict(x=-150, y=1750, w=4100, tilt=40, turn=6))); w = cam["w"]; k = ramp(math.log(w), math.log(300), math.log(120))
    fm = S.on(5, -.2, .6); im = s.frame(cam, day=day, t=t, sim=k < .5, patch="bos" if w < 700 else None, gold=lerp(1, .22, k), dim=lerp(.92, .85, k), border=.25 * (1 - k), winter=.5, exag=lerp(12, 1.4, k) if w > 60 else 1.4, over="farm" if fm > .01 else None, overA=fm * .62, bloom=.45); u = Ui(im); L = log(R); j = L["ix"]["Boston"]; v = city(R, "Boston", day); z = float(np.interp(day, np.arange(len(L["city"])), L["city"][:, j, 1])); a = S.on(0, .2, .4) * (1 - S.on(3, -.2, .4))
    if a: x, y, _ = s.to_screen(*ll(-71.06, 42.355)); u.shade(0, 1080, 0, 560, .85 * a, 0); u.text(64, 930, f"{int(z):,}", 130, INK, "black", a=a, tab=True); u.text(64, 990, "zombies in Boston", 36, MUTE, "semi", a=a); u.text(760, 930, f"{100 * v:.0f}%", 130, INK if v > .5 else RED, "black", a=a * S.on(1, 0, .5), tab=True); u.text(760, 990, "of its people left", 36, MUTE, "semi", a=a * S.on(1, 0, .5)); u.label(x, y, "Boston", a * (1 - k * .4), 34, dot=GOLD)
    b = S.on(3, .1, .3) * (1 - S.on(4, 0, .4))
    if b: u.shade(0, 1080, 0, 640, .8 * b, 0); u.text(64, 968, "7", 150, RED, "black", a=b); u.text(176, 952, "When 1 in 10 is gone, the trucks stop", 66, INK, "black", a=b, track=-1)
    if S.on(4) > 0: d = max(0, 61 - day); g = S.on(4, .2, .4) * (1 - S.on(5, -.1, .4)); u.title(f"{int(round(d))} days of food left" if d > .5 else "Food now has to grow within about 70 miles", None, g)
    if fm: u.title("Farmland", "Green is where the food is", fm * (1 - S.on(6, -.1, .3)))
    if S.on(6) > 0: n = 60.2 * out(ramp(t, S.s(6), S.w(6, "zombies") + .2)); u.title(f"{n:.1f}M starved", "after surviving the zombies", S.on(6, 0, .3))
    hud(u, R, day, 1 - k); return u


def d_year(S):
    t = S.t; s = st(run=R); e = np.array([v for v in log(R)["state_alive"][-1]]); r = e / np.maximum(log(R)["state0"], 1); tint("year1", r); day = 364
    cat, lbi, key = at_city(-118.42, 33.38, 62, 46, 8), at_city(-74.17, 39.66, 50, 46, -10), at_city(-81.62, 24.67, 70, 44, 6)
    cam = fly(t, (0, dict(USA, tilt=22)), (S.s(2), dict(USA, tilt=26, w=5000)), (S.s(2) + 1, dict(x=-750, y=2350, w=1900, tilt=44, turn=0)), (S.s(3) + .6, dict(USA, tilt=24)), (S.s(4) - .1, dict(USA, tilt=24)), (S.w(4, "one") + .2, cat), (S.s(5) - .1, dict(cat, w=54, turn=14)))
    c1, c2 = S.w(5, "long") - .35, S.w(5, "florida") - .1                                             # hard cuts between the islands
    if t >= c2: cam = fly(t, (c2, dict(key, w=120, turn=0)), (c2 + 1.6, dict(key, w=74)), (S.T, dict(key, w=62, turn=13)))
    elif t >= c1: cam = fly(t, (c1, dict(lbi, w=88, turn=-16)), (c1 + 1.5, dict(lbi, w=52)), (c2, dict(lbi, w=46, turn=-4)))
    w = cam["w"]; k = ramp(math.log(w), math.log(420), math.log(130)); p = None if w > 900 else "cat" if t < c1 else "lbi" if t < c2 else "keys"; im = s.frame(cam, day=day, t=t, sim=k < .5, patch=p, gold=lerp(1, .22, k), live=1, dim=lerp(.9, 1.0, k), border=lerp(.5, 0, k), over="year1", overA=.62 * (1 - k) * S.on(1, .2, .6), exag=lerp(24, 1.3, k) if w > 70 else 1.3, red=.6 * (1 - k)); u = Ui(im)
    if t < S.s(2): u.title("One year later", None, S.on(0, 0, .3) * (1 - S.on(1, -.1, .3))); n = 68.8 * out(ramp(t, S.s(1), S.w(1, "million"))); u.title(f"{n:.1f}M alive", "1 in 5", S.on(1, 0, .3) * (1 - S.on(2, -.2, .3)))
    statelab(u, s, "WY", ("WYOMING", "427%"), S.on(2, .5, .4) * (1 - S.on(3, 0, .3)), 74); u.title("17 states have fewer than 10 people", None, S.at(3, "fewer", .3) * (1 - S.on(4, -.1, .3)), size=70)
    for (lo, la), nme, sub, a, b in (((-118.42, 33.385), "Catalina Island", "about 3,900 of California's last 4,400 people", S.w(4, "catalina") - .3, S.s(5)), ((-74.17, 39.66), "Long Beach Island", "nearly all of New Jersey's last 4,200", S.w(5, "long") + .2, S.w(5, "florida")), ((-81.6, 24.66), "The Florida Keys", "most of Florida's last 25,000", S.w(5, "keys") - .1, S.T + 1)):
        q = pulse(t, a, b - .05, .3, .2)
        if q: u.title(nme, sub, q)
    hud(u, R, day, 1 - k); return u


# ------------------------------------------------------------------ one number changed
def half(tag, run, cam, day, t, **k): s = st(tag, 956, 1080, run=run); return s, s.frame(cam, day=day, t=t, **k)


def d_july(S):
    t = S.t; day = along(t, (0, 0), (S.e(2), 0), (S.s(3) + .2, 6), (S.e(3), 30), (S.w(4, "boston") + .2, 31), (S.w(4, "minneapolis"), 35), (S.w(4, "new york") + .4, 38.4), (S.s(5) + .3, 51), (S.w(6, "sixty"), 60), (S.e(6), 62), (S.w(7, "later") + .4, 364), (S.T, 364)); sp = S.on(2, .2, .7)
    if S.on(7, 1.0, .1) < 1 or True:
        cam = dict(x=lerp(560, 640, S.u), y=1700, w=lerp(3550, 3350, S.u), tilt=17); Q = []
        for tag, run, wi in (("hL", R, 1.0), ("hR", J, 0.0)): s, im = half(tag, run, cam, day, t, border=.22, winter=wi if run == R else 0, line=.0 if run == J else S.on(5, 0, .6) * float(day < 105), bloom=.5); Q.append((s, im))
        im = np.zeros((1080, 1920, 3), np.uint8); im[:, :956] = Q[0][1]; im[:, 964:] = Q[1][1]; u = Ui(im)
        for i, (s, _) in enumerate(Q):
            run = (R, J)[i]; ox = 964 * i; u.c.save(); u.c.translate(ox, 0); u.shade(0, 0, 0, 300, .7, 0); u.shade(0, 1080, 0, 780, .8, 0); u.text(48, 84, ("STARTED JAN 1", "STARTED JUL 4")[i], 26, (ICE, GOLD)[i], "text", a=max(sp, float(i == 0)), track=3); u.text(48, 150, f"Day {int(day)}", 64, INK, "black", a=1, tab=True)
            W0 = u.W; u.W = 956; cities(u, s, run, day, [("Boston", -1), "Denver", "Minneapolis", "Chicago", ("New York", -1), "Atlanta", "Dallas", ("Miami", -1), ("Washington, D.C.", -1), "Nashville", "Kansas City", "Fargo"], 1, 26); u.W = W0
            a_, z_ = stat(run, "alive", day), stat(run, "zombies", day); u.text(48, 980, mill(a_), 74, INK, "black", tab=True); u.text(48, 1024, "ALIVE", 22, MUTE, "text", track=3); u.text(430, 980, mill(z_), 74, INK, "black", tab=True); u.text(430, 1024, "ZOMBIES", 22, MUTE, "text", track=3); u.dot(48 + u.width("ALIVE", 22, "text", 3) + 18, 1016, 6, GOLD); u.dot(430 + u.width("ZOMBIES", 22, "text", 3) + 18, 1016, 6, RED); u.c.restore()
        if sp < 1: u.c.drawRect(skia.Rect.MakeXYWH(964, 0, 956, 1080), u.p("#05080D", (1 - sp)))
    if S.on(5) > 0 and t < S.s(6): u.text(964 + 478, 560, "NO LINE", 96, INK, "black", "c", S.on(5, 0, .25) * (1 - S.on(6, -.3, .3)), .95)
    if t < S.s(3): d = S.at(2, "fourth", .3); u.fade(.0); u.text(960, 560, "JANUARY 1", 130, INK, "black", "c", S.on(1, .5, .4) * (1 - d) * (1 - S.on(3, -.4, .3))); u.text(960, 560, "JULY 4", 130, GOLD, "black", "c", d * (1 - S.on(3, -.4, .3)))
    return u


def d_months(S):
    """Survivors over the year for both start dates."""
    t = S.t; u = Ui(); f = plot(u, 200, 250, 1380, 600, (0, 364), (0, 350), ((0, "day 0"), (100, "100"), (200, "200"), (300, "300"), (364, "")), ((0, "0"), (100, "100M"), (200, "200M"), (300, "300M")), 1); u.text(200, 150, "People alive in the US", 50, INK, "black"); u.text(200, 196, "Same virus, same city, same first bite", 28, MUTE, "semi"); g = 364 * ease(ramp(t, .2, max(1.6, S.T * .55)))
    for run, col, lab, dy in ((R, "#3F95D3", "Started Jan 1: 68.8M", -18), (J, "#D08A1E", "Started Jul 4: 5.1M", -22)):
        L = log(run); q = L["day"] <= max(1, g); P = [f(x, y / 1e6) for x, y in zip(L["day"][q], L["alive"][q])]; u.line(P, col, 1, 6); u.dot(*P[-1], 9, col, 1, glow=8); u.text(P[-1][0] - (0 if g > 300 else 0) + 22, P[-1][1] + 10, lab.split(": ")[1] if g > 360 else "", 40, INK, "black")
        k = ramp(g, 120, 170); x, y = f(150, float(np.interp(150, L["day"], L["alive"])) / 1e6); u.text(x, y + dy, lab.split(":")[0], 28, INK, "text", a=k)
    return u


# ------------------------------------------------------------------ a thousand runs
def results(): 
    if not hasattr(results, "d"): results.d = json.load(open(os.path.join(HERE, "results.json")))
    return results.d


def d_thousand(S):
    t = S.t; im = np.zeros((1080, 1920, 3), np.uint8); im[:] = (8, 12, 19); a = 1 - S.on(2, -.2, .5)
    if a > 0: q = wall(.2 + t * .62, im.shape); im = mix(im, (q * lerp(.55, 1, S.on(1, -.3, .4))).astype(np.uint8), a)
    u = Ui(im)
    if t < S.s(2): n = int(1000 * out(ramp(t, S.w(1, "thousand") - .4, S.w(1, "times") + .2))); k = S.on(1, 0, .3) * a; u.shade(0, 1080, 0, 520, .92 * k, 0); u.text(64, 960, f"{max(1, n):,} outbreaks", 110, INK, "black", a=k, tab=True, track=-1); u.text(68, 1016, "random person, random day of the year", 34, MUTE, "semi", a=k)
    b = S.on(2, 0, .4)
    if b:
        D = results(); mo = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(); f = plot(u, 210, 250, 1560, 610, (0, 365), (0, 350), [(15 + i * 30.42, m) for i, m in enumerate(mo)], ((0, "0"), (100, "100M"), (200, "200M"), (300, "300M")), b); u.text(210, 130, "People alive one year later", 50, INK, "black", a=b); u.text(210, 176, "Each dot is one outbreak, placed by the day it started", 28, MUTE, "semi", a=b); n = int(len(D["dots"]) * ease(ramp(t, S.s(2), S.e(2) + 1.2))); fz = S.on(3, 0, .4); P = np.array(D["dots"], float); xy = np.array([f(x, y) for x, y, _ in P]); big = P[:, 2] > 0; late = P[:, 2] == 2
        up = xy.copy(); up[:, 1] = f(0, 340)[1] + 11 * np.sin(np.arange(len(P)) * 2.4); xy[~big, 1] = up[~big, 1]; fall = ease(ramp(t, S.w(4, "spring") + .1, S.w(4, "spring") + 1.3)) if t > S.s(4) else 0; xy[late] = up[late] + (xy[late] - up[late]) * fall      # the twelve sit with the finished ones until spring
        m = np.arange(len(P)) < n; c12 = S.at(4, "twelve", .3); u.dots(xy[m & big & ~late], "#D08A1E", 9.5, b * .85 * lerp(1, .35, fz * (1 - S.on(5, -.1, .4)))); u.dots(xy[m & ~big], "#A9B4C0", 9.5, b * .8 * lerp(1, .35, c12)); u.dots(xy[m & late], "#A9B4C0" if c12 < .5 else "#3F95D3" if fall < .5 else "#D08A1E", 9.5 + 5 * c12 * (1 - S.on(5, 0, .4)), b * .95)
        if fz: u.text(1770, f(0, 340)[1] - 36, f"{D['fizzled']} died out" if c12 < .5 else f"{D['frozen']} only looked finished", 34, INK, "bold", "r", fz * abs(1 - 2 * c12) * (1 - S.on(5, -.2, .3)))
        k = S.on(5, 0, .8); Q = [f(15 + i * 30.42, q["median"] / 1e6) for i, q in enumerate(D["months"])]
        if k: c = max(2, int(round(12 * k))); u.line(Q[:c], INK, 1, 5); [u.dot(*q, 8, INK, 1, ring=2) for q in Q[:c]]; hi, lo = max(range(12), key=lambda i: D["months"][i]["median"]), min(range(12), key=lambda i: D["months"][i]["median"]); [u.text(Q[i][0], Q[i][1] - 26, f"{D['months'][i]['median'] / 1e6:.0f}M", 38, INK, "black", "c", S.at(5, "best", .3) if i == hi else S.at(5, "march", .3)) for i in (hi, lo)]; u.text(f(168, 0)[0], f(0, 172)[1], "white line: the typical outbreak that month", 26, INK, "semi", "c", S.on(5, .8, .4))
    return u


# ------------------------------------------------------------------ the last number
def heap(v, base, x0=180, w=1560, bins=34, per=4):
    """One dot per outbreak, stacked into ten-million-wide columns."""
    b = np.minimum(bins - 1, (np.asarray(v) / 10).astype(int)); n = np.zeros(bins, int); P = np.zeros((len(b), 2))
    for i in np.argsort(v): j = n[b[i]]; n[b[i]] += 1; P[i] = x0 + (b[i] + (j % per + .5) / per) * w / bins, base - 9 - (j // per) * 11.4
    return P


def pairs(u, S, a):
    """The same outbreaks twice: slow learning on top, fast below. Every dot falls from its first result to its second."""
    D = np.array(results()["pairs"]); t = S.t; X = lambda v: 180 + v / 340 * 1560; T, B = 440, 850; A, C = heap(D[:, 0], T), heap(D[:, 1], B); r = np.argsort(np.argsort(D[:, 0])) / len(D); k = np.array([ease(ramp(t, S.w(8, "change") - .2 + .9 * q, S.w(8, "change") + 1.0 + .9 * q)) for q in r])[:, None]
    u.fade(.80 * a); u.text(180, 150, "The same outbreaks, run twice", 50, INK, "black", a=a); u.text(180, 196, "Each dot is one outbreak, placed by how many people are alive a year later", 28, MUTE, "semi", a=a)
    u.line([(180, T), (1740, T)], MUTE, .35 * a, 2); u.line([(180, B), (1740, B)], MUTE, .35 * a, 2); [u.text(X(v), B + 44, f"{v}M" if v else "0", 28, MUTE, "semi", "c", a) for v in (0, 100, 200, 300)]
    u.dots(A, "#A9B4C0", 9.4, a * .85); f = A + (C - A) * k; go = k[:, 0] > 0
    if go.any(): u.dots(f[go], "#D08A1E", 9.4, a)
    m0, m1 = np.median(D, 0); p, q = S.at(8, "thirty-seven", .3) * a, S.at(8, "eleven", .3) * a; u.text(1740, T - 74, "45 days to learn", 40, INK, "black", "r", a); u.text(180, B - 74, "25 days to learn", 40, INK, "black", a=a * S.at(8, "again", .3))
    if p > 0: u.line([(X(m0), T + 6), (X(m0), T - 150)], INK, p, 4); u.text(X(m0) + 16, T - 118, f"typical: {m0:.0f}M", 38, INK, "black", a=p)
    if q > 0: u.line([(X(m1), B + 6), (X(m1), B - 176)], INK, q, 4); u.text(X(m1) - 16, B - 146, f"typical: {m1:.0f}M", 38, INK, "black", "r", q)
    u.text(180, B + 100, f"{results()['pairs_run'] - len(D)} more died out on their own, both times.", 26, MUTE, "semi", a=a * S.at(8, "worse", .3))


def d_learn(S):
    t = S.t; day = along(t, (0, 0), (S.s(4), 0), (S.e(4), 20), (S.s(6) - .1, 46), (S.w(6, "seventy-four") + .2, 74), (S.e(6), 75), (S.w(7, "later") - .1, 364), (S.T, 364)); s = st("jul", run=JF); im = s.frame(fly(t, (0, dict(USA, w=5000)), (S.s(5), dict(x=300, y=1550, w=4400, tilt=34)), (S.T, dict(USA, w=5100, tilt=24))), day=day, t=t, border=.25, dim=lerp(.5, 1, S.on(4, -.2, .5))); u = Ui(im); a = 1 - S.on(4, -.3, .4)
    if a > 0: k = S.at(2, "twenty-five", .3); n = 45 - 20 * k; u.fade(.45 * a); u.text(960, 600, f"{n:.0f}", 330, INK if k < .5 else GOLD, "black", "c", a * S.at(1, "forty-five", .25), tab=True); u.text(960, 690, "DAYS TO LEARN", 34, MUTE, "text", "c", a * S.at(1, "forty-five", .25), track=6)
    if S.on(4) > 0: hud(u, JF, day, S.on(4, 0, .4) * (1 - S.on(8, -.3, .4))); cities(u, s, JF, day, ["Atlanta", ("Birmingham", -1), "Charlotte", "Boston", "New York", "Chicago", "Dallas", "Los Angeles", "Denver", "Minneapolis", "Miami"], S.on(4, 0, .4) * (1 - S.on(7, 0, .4)), 26)
    if S.on(6) > 0: u.title("Trucks running: day 74", "food would have run out: day 75", S.at(6, "seventy-four", .3) * (1 - S.on(7, -.2, .3)))
    if S.on(7) > 0: v = 298.6 * out(ramp(t, S.w(7, "two") - .2, S.w(7, "million"))); u.title(f"{v:.1f}M alive", "it was 5.1M", S.at(7, "two", .3) * (1 - S.on(8, 0, .3)))
    q = S.on(8, -.1, .5) * (1 - S.on(9, -.4, .5))
    if q > 0: pairs(u, S, q)
    return u


def d_close(S):
    s = st(run=R); t = S.t; im = s.frame(fly(t, (0, dict(USA, tilt=30, w=5000)), (S.T, dict(EAST, w=2600, tilt=48))), day=0, dim=lerp(.8, .42, S.u), gold=lerp(1, 1.5, S.u)); u = Ui(im)
    return u


def d_end(S):
    """End screen: calm map with room for YouTube's two video boxes and the subscribe button."""
    s = st(run=R); t = S.t; q = t - S.e(1) - .05      # the power goes out right after the word "power": two flickers, then dark
    g = 1.0 if q < 0 else .25 if q < .07 else .85 if q < .15 else .1 if q < .22 else .55 if q < .30 else .55 * (1 - ease((q - .3) / .7))
    im = s.frame(dict(x=lerp(300, -200, S.u), y=1650, w=5600, tilt=34, turn=lerp(-5, 5, S.u)), day=0, dim=.3 + .12 * ease((q - .8) / 2), gold=1.1 * g, border=.12); u = Ui(im); a = S.on(0, .3, .5); u.fade(.35); u.text(960, 150, "EARTH UNPAUSED", 54, INK, "black", "c", a, track=8)
    b = ease((q - .9) / .6); u.text(960, 206, "Real Earth. One change. Press play.", 30, MUTE, "semi", "c", a * (1 - b)); u.text(960, 206, "NEXT: 90 DAYS WITHOUT POWER", 30, GOLD, "bold", "c", b, track=3)
    for x in (150, 1000): u.c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, 330, 770, 433), 16, 16), u.p("#FFFFFF", .22 * a, w=2.5))
    return u


SCENES = [
    Scene("open", ["This is every person in America.", "Three hundred and forty million people, mapped down to the neighborhood.", "I infected one.", "Fifty-one days later, there are a hundred million zombies.", "And then, they stop. Right here.",
                   "No wall. No army. No cure.", "So I ran this outbreak a thousand times, to find out which states survive, and which ones never had a chance.", "Then I changed one number. And this line disappeared."],
          d_open, pre=.15, gaps={1: .25, 2: .9, 3: .75, 4: .8, 5: .3}, fx=[(2, .55, "hit", -2), (3, -1.5, "riser:3.6", -7), (3, 2.6, "boom", -3), (4, .3, "freeze", 0), (6, -.2, "whoosh", -4), (7, 1.0, "boom", -5)]),
    Scene("cornell", ["In 2015, physicists at Cornell published a real paper on this. A zombie outbreak, across the entire United States.", "In theirs, the big cities fell fast, and the northern mountains held out for months.", "But nobody in their version could travel. No cars. No planes.", "So I built a new one, and put all of that back in."], d_cornell, fx=[(0, 0, "whoosh", -6)]),
    Scene("layers", ["The people are real.", "So are the mountains, and the rivers.", "This is the real highway network.", "These are sixty-eight real airports.", "And this is the real average temperature, for every month of the year.", "Remember that one."], d_layers, gaps={0: .2, 1: .2, 2: .3, 3: .3, 4: .3}, fx=[(i, -.05, "tick", 0) for i in range(5)]),
    Scene("rules", ["The zombies, I had to make up. So here are the rules.", "One. Get bitten, and about a day later, you turn.", "Two. Zombies walk. People drive. And until the airports close, people fly.", "Three. Zombies stay where there's somebody to bite. When a place runs out, they wander.",
                    "Four. People learn, but slowly. Forty-five days after the alarm, they're about two thirds of the way to knowing how to stop one.", "Five. Mountains, water and wide rivers stop a zombie. Bridges don't.", "Six. Zombies make no body heat. So below freezing, they freeze.", "There is a seventh rule. It doesn't matter yet. It will."],
          d_rules, gaps={i: .22 for i in range(7)}, fx=[(i, -.1, "blip", -2) for i in range(1, 7)] + [(6, 1.9, "freeze", -5), (7, 0, "hit", -6)]),
    Scene("zero", ["January first. Atlanta, Georgia.", "Home of the busiest airport on Earth. A hundred and six million passengers in a single year.", "One person gets bitten.", "Day three. Fourteen people.", "On day four, one of them boards a flight to Boston.", "Day seven. Three hundred and twenty-seven. And nobody has noticed."],
          d_zero, gaps={0: .5, 1: .4, 2: .9, 3: .3, 4: .6}, post=.6, fx=[(0, -.2, "whoosh:2.0", -5), (2, .8, "hit", -3), (4, 1.2, "jet", 0)]),
    Scene("flights", ["Then one lands in Phoenix. One in Portland. Houston. Chicago. Miami.", "It takes until day eleven for the country to understand what this is.", "By then, almost eight thousand people have been bitten.", "Three days later, every airport in America closes.", "Too late. Six hundred and ninety-six infected passengers have already landed. At fifty-seven different airports.", "They locked the doors with the zombies already inside."],
          d_flights, gaps={0: .3, 2: .3, 3: .5, 4: .4}, fx=[(1, 1.2, "alarm", 0), (3, 2.4, "hit", -2), (0, .2, "jet", -3)]),
    Scene("atlanta", ["Atlanta is the first city to fall. Day nineteen.", "And the survivors do exactly what you would do. They get in the car.", "But some of those cars have somebody in the back seat with a bite.", "Watch the highways.", "A zombie walks about twenty miles a day. This isn't walking. This is people, driving it to the next city."], d_atlanta, gaps={0: .4, 3: 1.2}, fx=[(0, 1.6, "boom", -5), (0, 0, "whoosh", -8)]),
    Scene("fall", ["Birmingham. Charlotte. Phoenix. Nashville.", "San Francisco, day thirty-one. Dallas, thirty-three. Miami, thirty-four. Los Angeles, thirty-five.", "On day thirty-one, one American in ten was gone. Remember that. A clock just started.", "Day forty. A hundred and thirty-four million gone.", "Day fifty-one. There are now two zombies for every three people still alive."], d_fall, gaps={1: .5, 2: .5, 3: .4}, post=.9, fx=[(0, .1, "hit", -7), (2, 1.8, "hit", -4), (3, .6, "boom", -6), (4, .8, "boom", -4)]),
    Scene("line", ["But look at the top of the map.", "Go back to day thirty. Infected passengers started landing in Minneapolis three weeks ago.", "So how many zombies does Minneapolis have?", "One.", "Because the average January day in Minneapolis is about fifteen degrees.", "They got off the plane, they turned, and they froze.", "That's what this line is. It's where America freezes.", "South of it, ninety-five million zombies. North of it, a hundred and thirty-two million people."],
          d_line, gaps={0: .3, 2: .5, 3: 1.1, 5: .6, 6: .4}, post=1.2, fx=[(1, 0, "whoosh:1.4", -4), (3, 0, "hit", -5), (5, 2.2, "freeze", 0), (6, .3, "boom", -8)]),
    Scene("north", ["So everyone who can does the obvious thing. They go north.", "By day sixty, Wyoming has gone from under six hundred thousand people to more than two million.", "Montana has almost tripled.", "And if this was a movie, this is where the credits roll. Winter saves America.", "Except, winter ends."], d_north, gaps={2: .5, 3: .7}, post=.9, fx=[(1, -.2, "whoosh", -6), (4, .7, "boom", -6)]),
    Scene("thaw", ["March. The line is on the move.", "About fifteen miles a day, all the way to Canada.", "On day forty, New York City still had ninety-seven percent of its people.", "By day sixty, it has five percent.", "Salt Lake City. Cleveland. Omaha. All gone within a week of that.", "And Minneapolis? That one zombie has company now. Fourteen hundred of them. They came in with everyone who ran north.", "Right now, they're frozen. But the thaw is coming.", "The thing is, it's been seven weeks since the alarm. And remember rule four.", "By now, people know what they're doing. Fourteen hundred is as bad as it ever gets. By May, there are none.", "The cold didn't save Minneapolis. It bought Minneapolis time."],
          d_thaw, gaps={1: .5, 2: .3, 3: 1.0, 4: .4, 5: .3, 6: .3, 8: .5}, post=.9, fx=[(2, -.3, "whoosh", -6), (3, 1.0, "boom", -5), (4, 0, "hit", -8), (5, -.1, "whoosh", -6), (6, .7, "freeze", -5)]),
    Scene("hunger", ["Which brings me to Boston.", "Boston beats the zombies too. By day two hundred, there are none left in the city.", "And four out of five people are gone anyway.", "Rule seven. When one American in ten is gone, the trucks stop coming.", "That was day thirty-one. There's about a month of food in the stores and the cupboards. After that, you eat what grows near you.", "And this is where it grows.", "Sixty million Americans survive the zombies, and then starve."], d_hunger, gaps={1: .4, 2: 1.0, 3: .4, 5: .9}, post=1.3, fx=[(0, 0, "whoosh", -8), (3, .1, "hit", -3), (6, 1.4, "boom", -7)]),
    Scene("year", ["One year later.", "Sixty-nine million people are alive. One in five.", "Wyoming has more than four times the people it started with.", "And seventeen states have fewer than ten. Not ten percent. Ten people.", "Almost everyone left in California is on one island. Catalina.", "In New Jersey, they're on Long Beach Island. In Florida, the Keys.", "It turns out the best wall is water."], d_year, gaps={0: .4, 1: .5, 3: .7, 4: .4, 5: .5}, post=1.0, fx=[(0, 0, "boom", -9), (2, -.1, "whoosh", -8), (4, .4, "whoosh:1.6", -7), (5, .3, "whoosh:1.4", -8)]),
    Scene("july", ["Now, watch what happens when I change one number.", "Not the virus. Not the city. Just the date.", "January first, becomes the fourth of July.", "For the first month, you can barely tell them apart.", "Then Boston falls. Then Denver. Minneapolis. Chicago. New York.", "There is no line.", "By day sixty, there are fifteen zombies for every living person.", "One year later, five million people are left. And about half of them are in North Dakota."], d_july, gaps={2: .6, 3: .3, 4: .4, 5: .6, 6: .4}, post=1.4, fx=[(2, 1.3, "hit", -3), (4, .3, "hit", -8), (5, 0, "boom", -3)]),
    Scene("months", ["Same virus. Same city. Same first bite. The only thing that changed is the weather."], d_months, post=2.2, fx=[(0, -.1, "whoosh", -10)]),
    Scene("thousand", ["But that's two outbreaks, and both of them started in Atlanta. Maybe Atlanta's just unlucky.", "So I ran it a thousand times. A random person, anywhere in the country, on a random day of the year.", "Every dot here is one whole outbreak. Higher means more people alive a year later.", "Ninety-nine of them just die out. The first zombie gets stopped, and the country never even finds out.", "Twelve more look finished too. No alarm. No news. Just a few zombies, frozen in the snow. And then spring comes.", "The worst month to start is March. Nine million people left. The best is December. Eighty-eight million. Same rules. Almost ten times the survivors."], d_thousand, gaps={0: .3, 1: .8, 2: .6, 3: .4, 4: 1.1}, post=1.2, fx=[(1, .4, "riser:2.0", -10), (2, -.2, "whoosh", -8), ("e4", -.25, "hit", -5)]),
    *RANK_SCENES,
    Scene("learn", ["But there's one number I still haven't touched.", "Forty-five. That's how long it takes people to learn.", "So I took the July outbreak, and let people learn faster. Twenty-five days, instead of forty-five.", "Everything else stays the same.", "Atlanta still falls. Day twenty.", "The airports still close too late. But this time, watch what happens to the red.", "The trucks start running again on day seventy-four. The food would have run out on day seventy-five.", "One year later, two hundred and ninety-nine million people are alive.", "Was that one just lucky? I took two hundred of the thousand outbreaks, and ran them again with only that change. The typical result went from thirty-seven million people alive, to three hundred and eleven million. Not one of them got worse.", "No wall. No winter. No cure. They just worked it out sooner, and told each other."],
          d_learn, gaps={1: .5, 2: .5, 3: .4, 4: .3, 5: 1.4, 6: .5, 7: 1.0, 8: .5}, post=1.4, fx=[(1, .1, "hit", -6), (2, 3.2, "blip", 0), (4, .2, "hit", -7), (7, .8, "boom", -6)]),
    Scene("close", ["The zombies aren't real. But everything they walked across is."], d_close, post=.6),
    Scene("end", ["So, how long does your state last? And do you agree with where I ranked it? Tell me in the comments.", "Next time. Same map. Same people. No zombies. I just turn off the power.", "Subscribe, so you're here when the lights go out."], d_end, gaps={0: .5, 1: 1.7}, post=9.0, fx=[("e1", .05, "powerdown", 1)]),
]
MUSIC = [   # every cue is composed by studio/score.py; numbers <= 1 in ramps are fractions of the cue
    dict(**{"from": "open", "to": "open"}, tail=.6, gain=1, bpm=78, prog=["Dm", "Dm", "Bb", "Gm"], heart=[(0, .9), (.55, 1), (1, .3)], sub=.8, pad=[(0, .25), (.35, .8), (1, .9)], trem=[(0, 0), (.18, 0), (.36, .7), (.46, .1), (1, .3)], bells=[(0, 0), (.44, 0), (.47, .8), (.62, .3), (1, .2)], taiko=[(0, 0), (.70, 0), (.74, .8), (1, .9)], ost=[(0, 0), (.66, 0), (.76, .7), (1, .8)], fade=.8),
    dict(**{"from": "cornell", "to": "layers"}, gain=-2, bpm=96, prog=["F", "Dm7", "Bb", "Csus4"], ost=.55, pizz=1, pad=.45, bells=[(0, .2), (.5, .55), (1, .5)], sub=.35, tick=[(0, 0), (.45, 0), (.6, .3), (1, .3)]),
    dict(**{"from": "rules", "to": "rules"}, gain=-2, bpm=104, prog=["Gm", "Eb", "Bb", "F"], ost=[(0, .4), (.2, .7), (1, .8)], pizz=1, pat=[0, 1, 2, 1, 3, 1, 2, 1], pad=.35, sub=.6, tick=.4, bells=[(0, 0), (.75, 0), (.82, .8), (1, .4)], taiko=[(0, 0), (.3, .35), (.9, .5), (1, .2)]),
    dict(**{"from": "zero", "to": "zero"}, gain=-3, bpm=60, prog=["Dm", "Dm", "Bb", "Bb"], heart=[(0, 0), (.35, 0), (.42, 1), (1, .9)], pad=.7, air=.9, piano=[(0, .7), (.4, .5), (.5, .1), (1, .3)], sub=.5, tick=[(0, 0), (.5, 0), (.6, .5), (1, .7)], fade=1.0),
    dict(**{"from": "flights", "to": "flights"}, gain=-1, bpm=112, prog=["Dm", "Bb", "Gm", "A"], ost=[(0, .55), (.5, .8), (1, .9)], tick=.7, sub=.7, trem=[(0, 0), (.3, .4), (.8, .8), (1, .6)], taiko=[(0, 0), (.45, .3), (.62, .9), (1, .8)], strings=[(0, 0), (.6, .2), (1, .6)]),
    dict(**{"from": "atlanta", "to": "fall"}, gain=1, bpm=126, prog=["Dm", "Dm", "Bb", "C", "Gm", "Gm", "Bb", "A"], taiko=[(0, .6), (.1, .9), (1, 1)], ost=[(0, .6), (.4, .9), (1, 1)], strings=[(0, .3), (.5, .7), (1, 1)], sub=.9, choir=[(0, 0), (.55, 0), (.7, .6), (1, .9)], trem=.35, hold=1, fade=1.2),
    dict(**{"from": "line", "to": "line"}, gain=-1, bpm=66, prog=["Bbmaj7", "F", "Gm7", "Dm"], bells=[(0, .2), (.3, .6), (1, .8)], pad=.8, air=[(0, .2), (.3, 1), (1, .8)], choir=[(0, 0), (.55, .1), (.72, .8), (1, 1)], sub=[(0, .2), (.7, .5), (1, .9)], piano=[(0, 0), (.25, .5), (.6, .5), (1, .3)], fade=2.0),
    dict(**{"from": "north", "to": "north"}, gain=-1, bpm=84, prog=["F", "C", "Dm", "Bb"], strings=[(0, .3), (.7, .9), (.88, .9), (.9, 0), (1, 0)], ost=[(0, .3), (.5, .7), (.88, .7), (.9, 0), (1, 0)], piano=[(0, .6), (.88, .6), (.9, 0), (1, 0)], pad=[(0, .6), (.88, .6), (.9, .15), (1, .1)], sub=[(0, .5), (.88, .5), (.9, 1), (1, .8)], fade=.8),
    dict(**{"from": "thaw", "to": "thaw"}, gain=0, bpm=118, prog=["Gm", "Eb", "Cm", "D"], ost=[(0, .5), (.45, .9), (.56, .9), (.62, .35), (1, .45)], taiko=[(0, .2), (.3, .6), (.45, 1), (.55, .9), (.6, 0), (1, 0)], strings=[(0, .2), (.45, .8), (.6, .3), (1, .7)], tick=.5, sub=.7, trem=[(0, .5), (.55, .7), (.62, 0), (1, 0)], bells=[(0, 0), (.6, 0), (.7, .5), (1, .6)], pad=[(0, .2), (.6, .3), (1, .7)], fade=2.0),
    dict(**{"from": "hunger", "to": "hunger"}, gain=-2, bpm=58, prog=["Am", "F", "C", "Em"], piano=.9, strings=[(0, 0), (.3, .4), (1, .7)], pad=.5, sub=.35, air=.4, motif=[(0, 3), (1, 2), (2, 1), (3.5, 2), (5, 0), (6, 1)], fade=2.4),
    dict(**{"from": "year", "to": "year"}, gain=-3, bpm=64, prog=["Cadd9", "Am7", "Fmaj7", "G"], pad=.8, bells=.45, air=.6, piano=[(0, 0), (.3, .5), (1, .6)], sub=.35, choir=[(0, 0), (.6, .3), (1, .5)], fade=2.0),
    dict(**{"from": "july", "to": "july"}, gain=1, bpm=132, prog=["Em", "C", "Am", "B"], tick=[(0, .8), (1, .6)], ost=[(0, 0), (.22, .1), (.36, .7), (1, 1)], taiko=[(0, 0), (.34, 0), (.42, .8), (1, 1)], sub=[(0, .3), (.3, .7), (1, 1)], strings=[(0, 0), (.4, .4), (.7, 1), (1, .9)], choir=[(0, 0), (.6, 0), (.68, .8), (1, .9)], trem=[(0, .4), (.35, .6), (1, .4)], hold=1, fade=1.0),
    dict(**{"from": "months", "to": "thousand"}, gain=-2, bpm=100, prog=["Em", "G", "D", "C"], ost=[(0, .2), (.25, .5), (1, .75)], pizz=1, pad=.6, sub=.5, tick=[(0, 0), (.25, .2), (.45, .5), (1, .5)], bells=[(0, .5), (.4, .2), (1, .5)], fade=1.6),
    *RANK_MUSIC,
    dict(**{"from": "learn", "to": "learn"}, gain=0, bpm=88, prog=["Dm", "Bb", "F", "C"], heart=[(0, .8), (.22, .9), (.3, 0), (1, 0)], piano=[(0, .3), (.4, .6), (1, .8)], pad=.6, ost=[(0, 0), (.3, .4), (.6, .7), (1, .8)], sub=.55, strings=[(0, 0), (.45, .3), (.68, .8), (1, 1)], taiko=[(0, 0), (.38, 0), (.5, .5), (.68, .8), (1, .6)], choir=[(0, 0), (.64, 0), (.72, .7), (1, .8)], fade=1.6),
    dict(**{"from": "close", "to": ("end", "e1", .35)}, gain=-1, bpm=88, prog=["Bb", "F", "C", "Dm"], piano=.7, pad=.7, strings=[(0, .4), (.4, .7), (1, .6)], ost=[(0, 0), (.25, .5), (1, .5)], sub=.4, bells=.3, fade=3.0, fout=.12),
    dict(**{"from": ("end", "e1", .7), "to": "end"}, gain=-5, bpm=54, prog=["Dm", "Bb"], air=1, sub=.8, pad=[(0, 0), (.3, .5), (1, .5)], piano=[(0, 0), (.25, .5), (1, .4)], tail=0, fade=2.0),
]
