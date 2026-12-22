"""Reusable shots for map simulations: camera moves, city labels, flight arcs, highway traffic, Alaska/Hawaii insets, line charts."""
import os, sys, math, datetime, functools
import numpy as np, cv2, skia
from scipy.interpolate import PchipInterpolator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, usa, ui
from ui import *
ll = stage.ll
US = dict(x=-70, y=1745, w=5350)                                       # whole lower 48
_st = {}


def st(tag="main", W=1920, H=1080, region="l48", run=None, samples=0):
    """Stages are expensive to open, so keep them for the whole render."""
    if tag not in _st: _st[tag] = stage.Stage(W, H, region=region, samples=samples)
    if run: _st[tag].sim(run)
    return _st[tag]


@functools.lru_cache(None)
def log(run):
    import pickle, geo
    L = pickle.load(open(os.path.join(geo.CACHE, run, "log.pkl"), "rb")); L["ix"] = {p[0].replace("  ", " "): i for i, p in reversed(list(enumerate(L["cities"])))}; L["six"] = {a: i + 1 for i, (a, b) in enumerate(L["states"])}; return L


@functools.lru_cache(None)
def _pch(keys):
    t = np.array([k[0] for k in keys], float); v = np.array([k[1] for k in keys], float); return PchipInterpolator(t, v, extrapolate=False), t, v


def along(t, *keys):
    """Smooth value through (time, value) keys, flat outside them."""
    keys = tuple((float(a), float(b)) for a, b in keys); f, T, V = _pch(keys); return float(V[0] if t <= T[0] else V[-1] if t >= T[-1] else f(t))


def fly(t, *keys):
    """Camera move through (time, cam) keys. Zoom is interpolated in log space so it feels constant."""
    o = {}
    for k, d in (("x", 0), ("y", 0), ("w", 5000), ("tilt", 0), ("turn", 0)):
        v = [(a, math.log(c.get(k, d)) if k == "w" else c.get(k, d)) for a, c in keys]; q = along(t, *v); o[k] = math.exp(q) if k == "w" else q
    return o


def at_city(lon, lat, w, tilt=0, turn=0, region="l48", dx=0, dy=0): x, y = ll(lon, lat, region); return dict(x=x + dx, y=y + dy, w=w, tilt=tilt, turn=turn)
def date(run, day): d = datetime.date(2027, 1, 1) + datetime.timedelta(int(day + log(run)["doy0"])); return d.strftime("%b %-d").upper()
def stat(run, key, day): L = log(run); return float(np.interp(day, L["day"], L[key]))
def hud(u, run, day, a=1.0, z=True): u.hud(day, date(run, day), stat(run, "alive", day), stat(run, "zombies", day) if z else None, a)


def city(run, name, day):
    """Share of people still alive around a city centre."""
    L = log(run); i = L["ix"][name]; k = min(int(day), len(L["city"]) - 2); f = day - k; return float((L["city"][k, i, 0] * (1 - f) + L["city"][k + 1, i, 0] * f) / max(1, L["city0"][i]))


def lonlat(run, name): p = log(run)["cities"][log(run)["ix"][name]]; return p[2], p[3]


def cities(u, s, run, day, names, a=1.0, size=27, sub=None, region="l48", show=None):
    """Labels that turn red and get struck out as each city falls. names: 'City' or ('City', side)."""
    for n in names:
        n, side = n if isinstance(n, tuple) else (n, 1); x, y = ll(*lonlat(run, n), region); px, py, ok = s.to_screen(x, y)
        if not ok or not (20 < px < u.W - 20 and 60 < py < u.H - 20): continue
        v = city(run, n, day); gone = ease(ramp(.62 - v, 0, .5)); k = a if show is None else a * show.get(n, 1); nm = {"Washington, D.C.": "Washington, D.C.", "Ft. Worth": "Fort Worth"}.get(n, n)
        u.label(px, py, nm, k * (1 - .35 * ease(ramp(.05 - v, 0, .05))), size, sub=sub(n, v) if sub else None, side=side, dot=GOLD if gone < .5 else RED, strike=ease(ramp(.14 - v, 0, .1)))


_arc = {}
def arcs(u, s, run, day, a=1.0, fade=6.0, life=.35, width=1.7, heads=True):
    """Every infected passenger flight in the run, drawn at its real time between its real airports."""
    if run not in _arc:
        import sims.outbreak as o
        P = {n: ll(lo, la) if not (la > 50 or lo < -150) else ((-2500, 2850) if la > 50 else (-2450, 330)) for n, lo, la, w in o.AIR}; F = log(run)["flights"]; rng = np.random.default_rng(1)
        _arc[run] = [(t, np.array(P[a_]), np.array(P[b_]), rng.uniform(.10, .22)) for t, a_, b_ in F if a_ != b_]
    q = np.linspace(0, 1, 26); M = s.M; ex = 1.0
    for t, A, B, h in _arc[run]:
        if t > day: break
        g = min(1.0, (day - t) / life); n = max(2, int(26 * g)); k = q[:n] * (1 if g >= 1 else g * 25 / max(1, n - 1)) if g < 1 else q; d = np.hypot(*(B - A)); X = A[None] + (B - A)[None] * k[:, None]; Z = 4 * h * d * k * (1 - k)
        p = np.c_[X, Z, np.ones(len(k))] @ M.T; sx, sy = (p[:, 0] / p[:, 3] * .5 + .5) * u.W, (.5 - p[:, 1] / p[:, 3] * .5) * u.H; al = a * (.85 if g < 1 else max(.13, .72 * math.exp(-(day - t - life) / fade)))
        u.line(np.c_[sx, sy], "#FF5A3C", al, width)
        if g < 1 and heads: u.dot(sx[-1], sy[-1], 3.4, "#FFD9C8", a, glow=6)


_road = {}
def traffic(u, s, center, radius, t, bad=.0, n=1500, a=1.0, speed=9.0, size=3.6, out_only=True, classes=("Interstate",)):
    """Cars on the real interstates, driving away from center (map km). bad = share carrying a bitten passenger."""
    center = tuple(float(v) for v in center); key = (center, radius, n, classes)
    if key not in _road:
        L = []; rng = np.random.default_rng(3)
        for c, q in usa.roads("l48")[1]:
            q = q / 1000
            if c in classes and np.hypot(*(q.mean(0) - center)) < radius:
                if np.hypot(*(q[0] - center)) > np.hypot(*(q[-1] - center)): q = q[::-1]
                d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
                if d[-1] > 1: L.append((q, d))
        w = np.array([d[-1] for _, d in L]); w = w * np.exp(-np.array([np.hypot(*(q.mean(0) - center)) for q, _ in L]) / (radius * .45)); i = rng.choice(len(L), n, p=w / w.sum()); _road[key] = (L, i, rng.random(n), rng.uniform(.7, 1.3, n), rng.random(n))
    L, ix, s0, v, r = _road[key]; P = np.empty((len(ix), 2))
    for j, i in enumerate(ix): q, d = L[i]; x = (s0[j] * d[-1] + v[j] * speed * t) % d[-1]; P[j] = np.interp(x, d, q[:, 0]), np.interp(x, d, q[:, 1])
    px = many(s, P); sick = r < bad; u.dots(px[~sick], "#FFE2AE", size, a * .9); u.dots(px[sick], "#FF3B28", size * 2.3, a * .35); u.dots(px[sick], "#FF5A40", size * 1.25, a)


def many(s, P, lift=True):
    """Project many map-km points to the screen."""
    i, j = ((s.ext[3] - P[:, 1]) / s.kmpx).astype(int).clip(0, s.elev.shape[0] - 1), ((P[:, 0] - s.ext[0]) / s.kmpx).astype(int).clip(0, s.elev.shape[1] - 1)
    h = np.maximum(s.elev[i, j], 0) / 1000 * s.exag if lift else np.zeros(len(P)); p = np.c_[P, h, np.ones(len(P))] @ s.M.T; w = np.where(p[:, 3] > 0, p[:, 3], 1e9); return np.c_[(p[:, 0] / w * .5 + .5) * s.W, (.5 - p[:, 1] / w * .5) * s.H]


def insets(u, run, day, t=0.0, a=1.0, x=64, y=560, winter=1.0):
    """Alaska and Hawaii, live, bottom left."""
    if a <= .01: return
    for tag, reg, w, h, cam, lab, xx, yy in (("ak", "ak", 330, 236, dict(x=150, y=1330, w=2750), "ALASKA", x, y), ("hi", "hi", 300, 186, dict(x=655, y=2272, w=640), "HAWAII", x + 6, y + 246)):
        s = st("inset_" + tag, w, h, reg, run); im = s.frame(cam, day=day, t=t, winter=winter, border=.35, bloom=.4, vignette=.4, gold=1.25); r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(xx, yy, w, h), 12, 12)
        q = skia.Image.fromarray(np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType); u.c.save(); u.c.clipRRect(r, True); u.c.drawImage(q, xx, yy, skia.SamplingOptions(), skia.Paint(Alphaf=a)); u.c.restore(); u.c.drawRRect(r, u.p("#FFFFFF", .16 * a, w=1.3)); u.text(xx + 14, yy + h - 13, lab, 17, MUTE, "text", a=a, track=2.5)


@functools.lru_cache(4)
def crowd(lon, lat, n, spread, seed=0):
    """n real home positions near a point (map km), closest ones first-ish, for person-level dots."""
    X, P = usa.people(); from pyproj import Transformer
    x, y = Transformer.from_crs(3857, "EPSG:5070", always_xy=True).transform(X[:, 0], X[:, 1]); c = np.array(ll(lon, lat)); q = np.c_[x, y] / 1000; d = np.hypot(*(q - c).T); m = d < spread * 4
    q, p, d = q[m], P[m], d[m]; rng = np.random.default_rng(seed); w = p * np.exp(-(d / spread) ** 1.2); i = rng.choice(len(q), n, p=w / w.sum()); q = q[i] + rng.normal(0, .45, (n, 2)); o = np.argsort(np.hypot(*(q - c).T) + rng.exponential(spread * .45, n)); return q[o]


def people(u, s, Q, k, t, col="#FF4A32", size=5.0, a=1.0, wander=.35):
    """First k of the crowd as glowing dots, shuffling around."""
    if k <= 0: return
    q = Q[:int(k)]; i = np.arange(len(q)); P = q + wander * np.c_[np.sin(t * .55 + i * 1.7) + .5 * np.sin(t * 1.1 + i), np.cos(t * .5 + i * 2.3) + .5 * np.sin(t * .9 + i * 3)]; px = many(s, P); ok = (px[:, 0] > -20) & (px[:, 0] < u.W + 20) & (px[:, 1] > -20) & (px[:, 1] < u.H + 20); px = px[ok]
    u.dots(px, col, size * 2.8, a * .22); u.dots(px, col, size, a); u.dots(px, "#FFD2C4", size * .35, a)


def plot(u, x, y, w, h, xr, yr, xt=(), yt=(), a=1.0):
    """Chart frame: recessive grid, one axis. Returns a data->pixel function."""
    f = lambda q, v: (x + (q - xr[0]) / (xr[1] - xr[0]) * w, y + h - (v - yr[0]) / (yr[1] - yr[0]) * h)
    for v, lab in yt: py = f(0, v)[1]; u.c.drawLine(x, py, x + w, py, u.p("#FFFFFF", .10 * a, w=1.2)); u.text(x - 16, py + 8, lab, 22, MUTE, "med", "r", a, 0)
    for q, lab in xt: u.text(f(q, 0)[0], y + h + 38, lab, 22, MUTE, "med", "c", a, 0)
    return f


def captions(u, S, y=1290, size=84, face="poster", hi=GOLD, width=900):
    """Word-by-word captions for Shorts: two to four words at a time, the spoken one highlighted."""
    import re
    for i, (a, b) in enumerate(S.L):
        W = S.tl.get("words", {}).get(str(i))
        if not W or not (a - .02 <= S.t <= b + .28): continue
        tok = re.sub(r"\[[^\]]*\]", "", S.sc.lines[i]).split(); G, cur = [], []
        for k, w in enumerate(tok):
            cur.append(k)
            if w[-1] in ".,?!:;" or len(" ".join(tok[q] for q in cur)) >= 15 or len(cur) == 4: G.append(cur); cur = []
        if cur: G.append(cur)
        g = next((q for q, n in zip(G, G[1:] + [None]) if n is None or S.t < a + W[n[0]][0] - .02), G[-1]); T = [tok[k].upper().strip(",;:") for k in g]; f = font(face, size); sp = size * .26; ws = [f.measureText(w) for w in T]; tw = sum(ws) + sp * (len(T) - 1); z = min(1, width / tw); f = font(face, size * z); ws = [w * z for w in ws]; x = u.W / 2 - (tw * z) / 2; pop = .9 + .1 * out(ramp(S.t, a + W[g[0]][0] - .03, a + W[g[0]][0] + .10)); u.c.save(); u.c.translate(u.W / 2, y); u.c.scale(pop, pop); u.c.translate(-u.W / 2, -y)
        for k, w, d in zip(g, T, ws):
            on = S.t >= a + W[k][0] - .03; nxt = a + (W[k + 1][0] if k + 1 < len(W) else W[k][1]); now = on and S.t < nxt
            for c, sw, bl in (("#000000", size * .30, size * .12), ("#000000", size * .20, 0)):
                q = u.p(c, .8 if bl else 1, w=sw * z); q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, bl)) if bl else None; u.c.drawString(w, x, y, f, q)
            u.c.drawString(w, x, y, f, u.p(hi if now else "#FFFFFF")); x += d + sp * z
        u.c.restore(); return
