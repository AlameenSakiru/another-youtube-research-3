"""The 50-state ranking: four groups of ten, then the top ten one at a time. Order and scores come from results.json (made by outbreak_rank.py)."""
import os, sys, json, functools
HERE = os.path.dirname(os.path.abspath(__file__))
from shots import *
from episode import Scene
R = "hero_jan"; DATA = json.load(open(os.path.join(HERE, "results.json"))); ST = {q["code"]: q for q in DATA["states"]}; BY = {q["rank"]: q for q in DATA["states"]}


def tint(name, ratio):
    """Bake a state-by-state colour layer once. ratio is indexed by state id (0 = nothing)."""
    import geo, basemap, overlays
    f = os.path.join(geo.CACHE, f"over_{name}.png")
    if os.path.exists(f): return
    st = basemap.usa_states_fine(overlays.W, overlays.H); stops = [(0, "#6E1410"), (.02, "#A3231A"), (.15, "#C4482A"), (.4, "#C98A3A"), (.8, "#E2B34E"), (1.0, "#F2D27A"), (4.3, "#FFF6D8")]; lut = overlays.ramp(np.clip(np.nan_to_num(ratio), 0, 4.3), stops)
    overlays.save(name + f".tmp{os.getpid()}", lut[st], (st > 0) * 255); os.replace(os.path.join(geo.CACHE, f"over_{name}.tmp{os.getpid()}.png"), f)


@functools.lru_cache(None)
def geom(code):
    i, g = next((i, q) for i, (c, _, q) in enumerate(usa.states()) if c == code); reg = "ak" if code == "AK" else "hi" if code == "HI" else "l48"
    if code == "HI": import shapely; g = g.intersection(shapely.box(-161, 18, -154, 23))
    if code == "AK": import shapely; g = g.intersection(shapely.box(-170, 54, -129, 72))
    p = usa.project(g, usa.REG[reg]["crs"]); b = [v / 1000 for v in p.bounds]; c = max(p.geoms, key=lambda q: q.area).representative_point() if hasattr(p, "geoms") else p.representative_point(); return i + 1, reg, b, (c.x / 1000, c.y / 1000)


def cam_state(code, pad=1.75, tilt=42, turn=0, dy=0.0):
    _, reg, b, c = geom(code); w = max(b[2] - b[0], (b[3] - b[1]) * 1.6, 260 if reg == "l48" else 0) * pad; return dict(x=(b[0] + b[2]) / 2, y=(b[1] + b[3]) / 2 - w * .055 + dy, w=w, tilt=tilt, turn=turn)


pct = lambda v: f"{100 * v:.0f}%" if v >= .095 else f"{100 * v:.1f}%"
REDC, GOLDC = (1.7, .42, .26), (1.0, .74, .32)


def d_group(S, hi, lo, show, calls):
    """Ten states: a strip of cards along the bottom, the map above. show = {line: [codes]} in reveal order; calls = {code: caption} get a close-up."""
    t = S.t; order = [(c, S.s(i) + k * max(.32, (S.e(i) - S.s(i)) / max(1, len(cs)) if i not in calls else .3)) for i, cs in show.items() for k, c in enumerate(cs)]; on = [c for c, a in order if t >= a]; keys = [(0, dict(US, w=5400, y=1520, tilt=26))]
    for i, (code, cap) in calls.items():
        if geom(code)[1] != "l48": continue
        c = dict(cam_state(code, 2.6, 36)); c["w"] = max(1500, c["w"]); c["y"] -= c["w"] * .05; keys += [(S.s(i) + .1, keys[-1][1]), (S.s(i) + 1.3, c), (S.e(i) + .15, dict(c, w=c["w"] * .95))]
        nx = min([S.s(j) for j in range(i + 1, len(S.L))] or [S.T]); keys += [(max(nx + .9, S.e(i) + 1.0), dict(US, w=5400, y=1520, tilt=26))] if not any(j in calls for j in (i + 1,)) else []
    keys = [k for n, k in enumerate(keys) if n == 0 or k[0] > keys[n - 1][0] + .02]; s = st(run=R); ids = [geom(c)[0] for c in on if geom(c)[1] == "l48"]
    im = s.frame(fly(t, *keys) if len(keys) > 1 else keys[0][1], day=0, dim=.78, gold=.55, border=.38, hl=ids or None, hlA=1.0, hlC=REDC if lo >= 21 else GOLDC, others=.55, bloom=.4); u = Ui(im); u.shade(0, 1080, 0, 720, .92, 0)
    cw = 1792 / 10
    for k, r in enumerate(range(hi, lo - 1, -1)):
        q = BY[r]; a0 = dict(order).get(q["code"], 1e9); a = ease(ramp(t, a0 - .05, a0 + .25)); x = 64 + k * cw; u.box(x + 4, 884, cw - 8, 132, 10, .55 + .3 * a, "#0B121C", .10); u.text(x + 18, 924, str(r), 34, MUTE if a < .5 else INK, "black", a=.5 + .5 * a)
        if a: n = q["name"]; z = 25 if u.width(n, 25, "bold") < cw - 32 else 25 * (cw - 32) / u.width(n, 25, "bold"); u.text(x + 18, 960, n, z, INK, "bold", a=a, shadow=0); u.text(x + cw - 18, 924, pct(q["odds"]), 26, INK, "semi", "r", a, 0); u.bar(x + 18, 982, cw - 36, 9, q["odds"], "#D08A1E" if lo < 21 else "#E0492F", a)
        fresh = pulse(t, a0, a0 + 1.0, .1, .7)
        if fresh > .02: u.c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 4, 884, cw - 8, 132), 10, 10), u.p(GOLD, fresh, w=3))
    for i, (code, cap) in calls.items():
        g = pulse(t, S.s(i) + .5, S.e(i) + .35, .3, .3)
        if g <= 0: continue
        if geom(code)[1] == "l48": x, y, _ = s.to_screen(*geom(code)[3]); u.text(x, y - 4, ST[code]["name"].upper(), 30, INK, "text", "c", g, .95, 3); u.text(x, y + 44, cap, 40, INK, "black", "c", g, .95)
        else: region_card(u, code, cap, g, t)
    u.text(64, 1056, "average share of people alive one year later", 21, MUTE, "med", a=.9); return u


def region_card(u, code, cap, a, t, x=110, y=250, w=820, h=500):
    reg = geom(code)[1]; s = st("card_" + reg, w, h, reg, R); im = s.frame(dict(cam_state(code, 1.35, 40), turn=3 * math.sin(t * .3)), day=0, gold=1.0, dim=.95, border=.2, vignette=.5); r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 18, 18); u.fade(.35 * a)
    q = skia.Image.fromarray(np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType); u.c.save(); u.c.clipRRect(r, True); u.c.drawImage(q, x, y, skia.SamplingOptions(), skia.Paint(Alphaf=a)); u.c.restore(); u.c.drawRRect(r, u.p("#FFFFFF", .2 * a, w=1.6)); u.text(x + 36, y + h - 74, ST[code]["name"].upper(), 28, INK, "text", a=a, track=3); u.text(x + 36, y + h - 30, cap, 38, INK, "black", a=a)


def d_top(S, code, sub, prev=None):
    """One state, full screen."""
    t = S.t; q = ST[code]; idn, reg, b, c = geom(code); s = st("main" if reg == "l48" else "full_" + reg, 1920, 1080, reg, R); c1 = cam_state(code, 1.9, 44, -5); c2 = dict(cam_state(code, 1.65, 46, 5))
    c0 = dict(cam_state(prev, 1.65, 46, 5)) if prev and geom(prev)[1] == reg else dict(US, w=5000, tilt=26) if reg == "l48" else dict(c1, w=c1["w"] * 1.5); mid = dict(x=(c0["x"] + c1["x"]) / 2, y=(c0["y"] + c1["y"]) / 2, w=max(c0["w"], c1["w"], 1.25 * math.hypot(c1["x"] - c0["x"], c1["y"] - c0["y"])) * 1.08, tilt=36, turn=0)
    cam = fly(t, (-.25, c0), (.45, mid), (1.35, c1), (S.T + .4, c2)); im = s.frame(cam, day=0, dim=.95, gold=1.05, border=.35, hl=[idn], hlA=ease(ramp(t, .5, 1.2)), hlC=GOLDC, others=.42, t=t); u = Ui(im); u.shade(0, 1080, 0, 560, .92, 0); a = ease(ramp(t, .35, .75)); n = str(q["rank"])
    u.text(64, 980, n, 250, GOLD, "black", a=a, track=-6); x = 64 + u.width(n, 250, "black", -6) + 44; u.text(x, 880, q["name"], 92, INK, "black", a=a, track=-1.5); u.text(x, 940, sub, 36, MUTE, "semi", a=ease(ramp(t, .8, 1.3)))
    k = out(ramp(t, .6, 1.9)); u.bar(x, 968, 620, 14, q["odds"] * k, "#D08A1E", a); u.text(x + 644, 984, pct(q["odds"] * k) if q["odds"] * k > .095 else "0%", 42, INK, "black", a=a, tab=True); return u


def d_map(S):
    """The whole ranking on one map: the frame people pause on."""
    t = S.t; s = st(run=R); r = np.zeros(len(usa.states()) + 1)
    for i, (c, _, _) in enumerate(usa.states()): r[i + 1] = ST[c]["odds"] if c in ST else 0
    tint(f"odds_{DATA['runs']}", r); im = s.frame(dict(x=60, y=1700, w=5560, tilt=0), day=0, sim=False, dim=.6, gold=0, border=.75, over=f"odds_{DATA['runs']}", overA=.88 * S.on(0, -.2, .5), bloom=.1); u = Ui(im); nud = dict(MI=(75, 190), FL=(120, 0), LA=(-60, 0), ID=(0, -60), MD=(-10, 38), NJ=(8, -8), DE=(26, -6), RI=(14, -8), CT=(0, 4), MA=(-12, 10), NH=(4, -30), VT=(-6, 16), WV=(-26, -20), HI=(0, 0))
    for k, q in enumerate(sorted(DATA["states"], key=lambda q: -q["rank"])):
        c = q["code"]; a = ease(ramp(t, .15 + k * .02, .4 + k * .02)); i, reg, b, p = geom(c)
        if reg != "l48": continue
        d = nud.get(c, (0, 0)); x, y, _ = s.to_screen(p[0] + d[0], p[1] + d[1], lift=False); small = c in ("RI", "CT", "NJ", "DE", "MD", "MA", "NH", "VT"); col = "#10151D" if q["odds"] > .3 else "#FFFFFF"
        if small and c in ("RI", "NJ", "DE", "MD", "CT"):
            ex, ey = dict(RI=(1790, 372), CT=(1790, 420), NJ=(1790, 468), DE=(1790, 516), MD=(1790, 564))[c]; u.line([(x, y), (ex - 14, ey - 9)], "#FFFFFF", .35 * a, 1.4); u.text(ex, ey, f"{c} {q['rank']}", 30, INK, "black", a=a)
        else: u.text(x, y + 6, str(q["rank"]), 24 if small else 42, col, "black", "c", a, 0 if col != "#FFFFFF" else .5); u.text(x, y + 28, c if not small else "", 18, col, "text", "c", a * .85, 0 if col != "#FFFFFF" else .5)
    for c, x, y in (("AK", 130, 850), ("HI", 300, 850)): q = ST[c]; u.box(x - 66, y - 62, 150, 104, 12, .8); u.text(x + 8, y, str(q["rank"]), 46, INK, "black", "c"); u.text(x + 8, y + 28, ST[c]["name"], 19, MUTE, "text", "c")
    u.text(64, 984, "Your odds after a year", 54, INK, "black"); u.text(64, 1026, f"average of {DATA['took_off']} outbreaks", 28, MUTE, "semi"); return u


GROUPS = [
    ("rank_a", 50, 41, ["Last place, New Jersey. A thousand people on every square mile, and almost nowhere to grow food.", "Connecticut, Rhode Island and Massachusetts have the same problem. The cold holds the zombies off for a while. Then the food runs out.", "Florida is forty-eighth. It never freezes, and there's only one way out.", "Then Georgia, Maryland, West Virginia, South Carolina, and Virginia."],
     {0: ["NJ"], 1: ["CT", "RI", "MA"], 2: ["FL"], 3: ["GA", "MD", "WV", "SC", "VA"]}, {0: ("NJ", "1,025 people per sq mile"), 2: ("FL", "0 freezing days")}),
]
TOP = [("MT", "8 people per square mile", "Number one. Montana.")]
RANK_SCENES = [Scene("rank_intro", ["So, here it is. All fifty states, ranked."], lambda S: d_map(S) if False else d_group(S, 50, 41, {}, {}), post=.3)]
RANK_SCENES += [Scene(i, L, (lambda hi, lo, sh, ca: lambda S: d_group(S, hi, lo, sh, ca))(hi, lo, sh, ca), post=.5) for i, hi, lo, L, sh, ca in GROUPS]
RANK_SCENES += [Scene(f"top_{c}", [L], (lambda c, s, p: lambda S: d_top(S, c, s, p))(c, sub, TOP[i - 1][0] if i else None), pre=.55, post=.35) for i, (c, sub, L) in enumerate(TOP)]
RANK_SCENES += [Scene("rank_map", ["That's the whole map. Pause it if you need to."], d_map, post=2.0)]
RANK_MUSIC = [
    dict(**{"from": "rank_intro", "to": "rank_a"}, gain=-1, bpm=122, prog=["Am", "F", "C", "G"], ost=.8, pizz=1, sub=.7, tick=.6, taiko=[(0, .3), (.3, .6), (1, .7)], pad=.4, hold=1),
]
