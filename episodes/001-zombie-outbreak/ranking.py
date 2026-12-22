"""The 50-state ranking: four groups of ten, then the top ten one at a time.

Order and scores come from results.json (made by studio/sims/outbreak_rank.py from the 1,000 runs). A state's card appears at the moment its
name is spoken, so the narration below has to name the states in ranked order. order_problems() checks that; check_facts.py runs it.
"""
import os, re, json, functools
HERE = os.path.dirname(os.path.abspath(__file__))
from shots import *
from episode import Scene
R = "hero_jan"; DATA = json.load(open(os.path.join(HERE, "results.json"))); ST = {q["code"]: q for q in DATA["states"]}; BY = {q["rank"]: q for q in DATA["states"]}
REDC, GOLDC = (1.7, .42, .26), (1.0, .74, .32); BAR_LOW, BAR_HIGH = "#E0492F", "#D08A1E"
pct = lambda v: f"{100 * v:.0f}%" if v >= .095 else f"{100 * v:.1f}%"

# ---------------------------------------------------------------- narration
# (scene id, worst rank, best rank, lines, {line: (state to fly to, big caption, small caption)})
GROUPS = [
    ("rank_a", 50, 41, [
        "Last place, Connecticut. Then New Jersey. Too many people, and almost nothing to eat once the trucks stop.",
        "Florida is forty-eighth. It never freezes, and there's only one way out.",
        "Rhode Island and Massachusetts can feed about one person in fifty.",
        "Georgia. Maryland. South Carolina. West Virginia.",
        "And New Hampshire, where January is as cold as Wyoming. Cold stops zombies. It doesn't grow food."],
     {1: ("FL", "0 freezing days", None), 4: ("NH", "111 freezing days", "farms nearby feed 1 person in 20")}),
    ("rank_b", 40, 31, [
        "Virginia. Alabama. Pennsylvania.",
        "California. Thirty-nine million people, and where they live, it never freezes. Unless you're on Catalina. In a thousand outbreaks, Catalina never saw a single zombie.",
        "North Carolina. Arizona.",
        "New York. Nine out of ten survivors there are upstate.",
        "Tennessee. Delaware. And Nevada, which looks empty, until you notice that three quarters of it lives in Las Vegas."],
     {1: ("CA", "39 million people", None), 3: ("NY", "9 of 10 survivors: upstate", None), 4: ("NV", "74% live around Las Vegas", None)}),
    ("rank_c", 30, 21, [
        "Kentucky. Texas. Louisiana.",
        "Washington, where almost everyone who makes it is east of the mountains.",
        "Hawaii should have won this. It's got two thousand miles of ocean around it. But the planes get there first. And then nobody can leave.",
        "Mississippi. Arkansas. Utah. Ohio.",
        "And Maine. It's cold, it's empty, and it's stuck in a corner. It should be in the top ten. But the farms near its people can only feed one in four."],
     {1: ("WA", "8 of 10 survivors: east side", None), 2: ("HI", "falls in every outbreak", None), 4: ("ME", "120 freezing days", "farms nearby feed 1 person in 4")}),
    ("rank_d", 20, 11, [
        "Into the top twenty. Illinois. Missouri. And Vermont, the best state in New England.",
        "Oregon. Indiana. Oklahoma.",
        "Colorado. Michigan.",
        "New Mexico is the strange one. Most states up here need a winter. New Mexico does better without it.",
        "And just outside the top ten, Wisconsin. In a winter outbreak, seven out of ten people there live. In a summer one, about one in fifteen."],
     {3: ("NM", "winter 24%, summer 32%", "share alive a year later"), 4: ("WI", "winter 69%, summer 7%", "share alive a year later")}),
]
# (state, small line under the name, narration)
TOP = [
    ("KS", "when it falls, it falls around day 57", ["Ten. Kansas. The middle of the lower forty-eight. When the zombies do take it, they need about eight weeks to get there."]),
    ("IA", "grows enough food for 11 Iowas", ["Nine. Iowa. Nobody starves in Iowa. It can feed itself eleven times over."]),
    ("MN", "132 freezing days a year", ["Eight. Minnesota. It has the biggest metro area in the whole top ten, and it still makes it. That's what a hundred and thirty-two freezing days will do."]),
    ("NE", "26 people per square mile", ["Seven. Nebraska. An outbreak needs neighbors. Nebraska doesn't have many."]),
    ("ID", "all or nothing", ["Six. Idaho, and it's a coin flip. Forty-two percent of the time, almost everyone lives. Forty-seven percent of the time, almost everyone dies."]),
    ("AK", "falls in 1 outbreak out of 100", ["Five. Alaska. Zombies took it in one outbreak out of a hundred. But it loses about a third of its people almost every time, because it can't feed them."]),
    ("WY", "6 people per square mile", ["Four. Wyoming. Outside Alaska, it's the emptiest state there is. So everyone runs there. And in one outbreak out of three, somebody brings it with them."]),
    ("SD", "122 freezing days, 3.5 million cattle", ["Three. South Dakota. There are almost four cows for every person. I'm not saying that's why. I'm saying it helps."]),
    ("ND", "145 freezing days a year", ["Two. North Dakota. It can feed itself forty-four times over, and it spends five months of the year frozen."]),
    ("MT", "8 people per square mile", ["And number one. Montana.", "Eight people per square mile. A hundred and twenty-three freezing days. In nine outbreaks out of ten, it never falls.", "So if you live in Montana, congratulations. Everybody else is on their way."]),
]
INTRO = ["So, here it is. All fifty states, ranked.", "The score is simple. Out of everyone who lives there, how many are still alive a year later, averaged over every outbreak that took off."]


def named(line, codes):
    """States from `codes` in the order the line names them."""
    hits, used = [], []
    for c in sorted(codes, key=lambda c: -len(ST[c]["name"])):
        for m in re.finditer(r"\b" + ST[c]["name"] + r"\b", line):
            if not any(a <= m.start() < b for a, b in used): hits.append((m.start(), c)); used.append(m.span()); break
    return [c for _, c in sorted(hits)]


def group_show(hi, lo, lines):
    left = [BY[r]["code"] for r in range(hi, lo - 1, -1)]; out_ = {}
    for i, l in enumerate(lines): out_[i] = named(l, left); left = [c for c in left if c not in out_[i]]
    return out_


def order_problems():
    """Every place where the narration disagrees with the results."""
    P = []
    for i, hi, lo, L, _ in GROUPS:
        said = [c for cs in group_show(hi, lo, L).values() for c in cs]; want = [BY[r]["code"] for r in range(hi, lo - 1, -1)]
        if said != want: P.append(f"{i}: narration names {' '.join(said)}, results say {' '.join(want)}")
    said, want = [c for c, _, _ in TOP], [BY[r]["code"] for r in range(10, 0, -1)]
    return P + ([f"top ten: narration names {' '.join(said)}, results say {' '.join(want)}"] if said != want else [])


# ---------------------------------------------------------------- shapes and cameras
def tint(name, ratio):
    """Bake a state-by-state colour layer once. ratio is indexed by state id (0 = nothing)."""
    import geo, basemap, overlays
    f = os.path.join(geo.CACHE, f"over_{name}.png")
    if os.path.exists(f): return
    st_ = basemap.usa_states_fine(overlays.W, overlays.H, cut_lakes=True); stops = [(0, "#6E1410"), (.02, "#A3231A"), (.15, "#C4482A"), (.4, "#C98A3A"), (.8, "#E2B34E"), (1.0, "#F2D27A"), (4.3, "#FFF6D8")]; lut = overlays.ramp(np.clip(np.nan_to_num(ratio), 0, 4.3), stops)
    overlays.save(name + f".tmp{os.getpid()}", lut[st_], (st_ > 0) * 255); os.replace(os.path.join(geo.CACHE, f"over_{name}.tmp{os.getpid()}.png"), f)


@functools.lru_cache(None)
def geom(code):
    import shapely
    i, g = next((i, q) for i, (c, _, q) in enumerate(usa.states()) if c == code); reg = "ak" if code == "AK" else "hi" if code == "HI" else "l48"
    if code == "HI": g = g.intersection(shapely.box(-161, 18, -154, 23))
    if code == "AK": g = g.intersection(shapely.box(-170, 54, -129, 72))
    p = usa.project(g, usa.REG[reg]["crs"]); b = [v / 1000 for v in p.bounds]; c = max(p.geoms, key=lambda q: q.area).representative_point() if hasattr(p, "geoms") else p.representative_point(); return i + 1, reg, b, (c.x / 1000, c.y / 1000)


def cam_state(code, pad=1.75, tilt=42, turn=0):
    _, reg, b, c = geom(code); w = max(b[2] - b[0], (b[3] - b[1]) * 1.6, 260 if reg == "l48" else 0) * pad; return dict(x=(b[0] + b[2]) / 2, y=(b[1] + b[3]) / 2 - w * .055, w=w, tilt=tilt, turn=turn)


# ---------------------------------------------------------------- scenes
WIDE = dict(US, w=5400, y=1520, tilt=26)


def d_group(S, hi, lo, lines, calls):
    """Ten states: a strip of cards along the bottom, the map above. calls = {line: (state, caption, small caption)} fly in."""
    t = S.t; at = {c: S.w(i, ST[c]["name"]) - .06 for i, cs in group_show(hi, lo, lines).items() for c in cs}; keys = [(0, WIDE)]
    for i, (code, *_) in calls.items():
        if geom(code)[1] != "l48": continue
        c = dict(cam_state(code, 2.6, 36)); c["w"] = max(1500, c["w"]); c["y"] -= c["w"] * .05; a = max(0, at.get(code, S.s(i)) - .5); nxt = S.s(i + 1) if i + 1 < len(S.L) else S.T + 9; keys += [(a, keys[-1][1]), (a + 1.2, c), (max(a + 1.3, S.e(i) + .1), dict(c, w=c["w"] * .95))]
        if i + 1 < len(S.L) and i + 1 not in calls or (i + 1 in calls and geom(calls[i + 1][0])[1] != "l48"): keys += [(max(nxt, S.e(i)) + 1.1, WIDE)]
    K = keys[:1]
    for k in keys[1:]:
        if k[0] > K[-1][0] + .02: K.append(k)
    s = st(run=R); on = [c for c, a in at.items() if t >= a]; low = lo >= 21; A = 1.0
    for i, (code, *_) in calls.items():                                  # during a close-up only that state stays lit; the switch happens on a short fade
        if geom(code)[1] != "l48": continue
        a, b = at.get(code, S.s(i)) - .05, S.e(i) + .15 if i + 1 < len(S.L) else 1e9
        if a <= t < b: on = [code]
        A *= 1 - pulse(t, a - .18, a + .22, .18, .22) if a - .18 <= t < a + .22 else 1
        A *= 1 - pulse(t, b - .18, b + .22, .18, .22) if b - .18 <= t < b + .22 and i + 1 < len(S.L) else 1
    ids = [geom(c)[0] for c in on if geom(c)[1] == "l48"]
    im = s.frame(fly(t, *K) if len(K) > 1 else dict(WIDE, w=WIDE["w"] - 60 * S.u), day=0, dim=.78, gold=.55, border=.38, hl=ids or None, hlA=A, hlC=REDC if low else GOLDC, others=.55, bloom=.4); u = Ui(im); u.shade(0, 1080, 0, 720, .92, 0); cw = 1792 / 10
    for k, r in enumerate(range(hi, lo - 1, -1)):
        q = BY[r]; a0 = at.get(q["code"], 1e9); a = ease(ramp(t, a0 - .05, a0 + .25)); x = 64 + k * cw; u.box(x + 4, 884, cw - 8, 132, 10, .55 + .3 * a, "#0B121C", .10); u.text(x + 18, 924, str(r), 34, MUTE if a < .5 else INK, "black", a=.5 + .5 * a)
        if a: n = q["name"]; z = min(25, 25 * (cw - 32) / u.width(n, 25, "bold")); u.text(x + 18, 960, n, z, INK, "bold", a=a, shadow=0); u.text(x + cw - 18, 924, pct(q["odds"]), 26, INK, "semi", "r", a, 0); u.bar(x + 18, 982, cw - 36, 9, q["odds"], BAR_LOW if low else BAR_HIGH, a)
        fresh = pulse(t, a0, a0 + 1.0, .1, .7)
        if fresh > .02: u.c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 4, 884, cw - 8, 132), 10, 10), u.p(GOLD, fresh, w=3))
    for i, (code, cap, sub) in calls.items():
        a0 = at.get(code, S.s(i)); g = pulse(t, a0 + .15, S.e(i) + .3, .3, .3)
        if g <= 0: continue
        if geom(code)[1] != "l48": region_card(u, code, cap, g, t); continue
        x, y, _ = s.to_screen(*geom(code)[3]); x = min(max(x, 330), 1590); u.text(x, y - 10, ST[code]["name"].upper(), 30, INK, "text", "c", g, .95, 3); u.text(x, y + 40, cap, 44, INK, "black", "c", g, .95)
        if sub: u.text(x, y + 78, sub, 28, INK, "semi", "c", g, .95)
    u.text(64, 1056, "average share of people alive one year later", 21, MUTE, "med", a=.9); return u


def d_intro(S):
    """The empty scoreboard, and what the score means."""
    t = S.t; s = st(run=R); im = s.frame(dict(WIDE, w=lerp(5000, 5400, ease(ramp(t, 0, S.T)))), day=0, dim=.78, gold=.55, border=.38, bloom=.4); u = Ui(im); u.shade(0, 1080, 0, 720, .92, 0); cw = 1792 / 10
    for k in range(10): a = ease(ramp(t, .2 + k * .05, .5 + k * .05)); x = 64 + k * cw; u.box(x + 4, 884, cw - 8, 132, 10, .55 * a, "#0B121C", .10 * a); u.text(x + 18, 924, str(50 - k), 34, MUTE, "black", a=.5 * a)
    a = S.on(1, 0, .4) * (1 - ease(ramp(t, S.T - .5, S.T - .1))); u.text(960, 700, "The score", 34, MUTE, "text", "c", a, .95, 2); u.text(960, 768, "share of people alive one year later", 60, INK, "black", "c", a, .95, -1); u.text(960, 816, f"average of the {DATA['took_off']} outbreaks that took off", 34, INK, "semi", "c", S.at(1, "averaged", .35) * a, .95); return u


def region_card(u, code, cap, a, t, x=110, y=200, w=820, h=500):
    reg = geom(code)[1]; s = st("card_" + reg, w, h, reg, R); im = s.frame(dict(cam_state(code, 1.35, 40), turn=3 * math.sin(t * .3)), day=0, gold=1.0, dim=.95, border=.2, vignette=.5); r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 18, 18); u.fade(.35 * a)
    q = skia.Image.fromarray(np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType); u.c.save(); u.c.clipRRect(r, True); u.c.drawImage(q, x, y, skia.SamplingOptions(), skia.Paint(Alphaf=a)); u.c.restore(); u.c.drawRRect(r, u.p("#FFFFFF", .2 * a, w=1.6)); u.text(x + 36, y + h - 74, ST[code]["name"].upper(), 28, INK, "text", a=a, track=3); u.text(x + 36, y + h - 30, cap, 38, INK, "black", a=a)


def swarm(u, code, t, t0, x=1236, y=1000, w=600):
    """Every outbreak that took off, as dots: left = nobody lived, right = everybody lived."""
    H = ST[code].get("hist")
    if not H: return
    per = 10; bw = w / 10; r = 5.0; gap = 11.6; cols = int((bw - 6) // gap); a = ease(ramp(t, t0 - .3, t0)); tot = sum(H); pts = []
    for b, n in enumerate(H):
        for k in range(int(round(n / per))):
            q = ramp(t, t0 + .012 * k + .035 * b, t0 + .012 * k + .035 * b + .32)
            if q <= 0: continue
            cx = x + b * bw + bw / 2 + (k % cols - (cols - 1) / 2) * gap; cy = y - 12 - (k // cols) * gap; pts.append((cx, lerp(cy - 90, cy, out(q)), q))
    u.line([(x, y), (x + w, y)], "#FFFFFF", .35 * a, 1.6)
    for px, py, q in pts: u.dot(px, py, r, GOLD, a * min(1, q * 2))
    u.text(x, y + 32, "0% alive", 23, MUTE, "semi", "l", a); u.text(x + w, y + 32, "100% alive", 23, MUTE, "semi", "r", a); u.text(x + w / 2, y + 32, f"one dot = {per} outbreaks", 23, MUTE, "semi", "c", a)


def d_top(S, code, sub, prev=None):
    """One state, full screen, with every outbreak it went through."""
    t = S.t; q = ST[code]; idn, reg, b, c = geom(code); s = st("main" if reg == "l48" else "full_" + reg, 1920, 1080, reg, R); c1 = cam_state(code, 1.9, 44, -5); c2 = dict(cam_state(code, 1.65, 46, 5))
    c0 = dict(cam_state(prev, 1.65, 46, 5)) if prev and geom(prev)[1] == reg else dict(US, w=5000, tilt=26) if reg == "l48" else dict(c1, w=c1["w"] * 1.5); mid = dict(x=(c0["x"] + c1["x"]) / 2, y=(c0["y"] + c1["y"]) / 2, w=max(c0["w"], c1["w"], 1.25 * math.hypot(c1["x"] - c0["x"], c1["y"] - c0["y"])) * 1.08, tilt=36, turn=0)
    cam = fly(t, (-.25, c0), (.45, mid), (1.35, c1), (S.T + .4, c2)); im = s.frame(cam, day=0, dim=.95, gold=1.05, border=.35, hl=[idn], hlA=ease(ramp(t, .5, 1.2)), hlC=GOLDC, others=.42, t=t); u = Ui(im); u.shade(0, 1080, 0, 470, .94, 0); n = str(q["rank"]); tn = S.w(0, q["name"]) - .08; a = ease(ramp(t, .3, .6)); b_ = ease(ramp(t, tn, tn + .25))
    u.text(64, 980, n, 250, GOLD, "black", a=a, track=-6); x = 64 + u.width(n, 250, "black", -6) + 44; u.text(x, 880, q["name"], 92, INK, "black", a=b_, track=-1.5); u.text(x, 934, sub, 34, INK, "semi", a=ease(ramp(t, tn + .5, tn + .9)))
    k = out(ramp(t, tn + .2, tn + 1.4)); u.bar(x, 964, 520, 14, q["odds"] * k, BAR_HIGH, b_); u.text(x + 542, 981, pct(q["odds"] * k) if q["odds"] * k > .095 else "0%", 42, INK, "black", a=b_, tab=True); swarm(u, code, t, tn + .9); return u


def d_map(S):
    """The whole ranking on one map: the frame people pause on."""
    t = S.t; s = st(run=R); r = np.zeros(len(usa.states()) + 1)
    for i, (c, _, _) in enumerate(usa.states()): r[i + 1] = ST[c]["odds"] if c in ST else 0
    tint(f"odds_{DATA['runs']}", r); im = s.frame(dict(x=60, y=1700, w=5560, tilt=0), day=0, sim=False, dim=.6, gold=0, border=.75, over=f"odds_{DATA['runs']}", overA=.88 * S.on(0, -.2, .5), bloom=.1); u = Ui(im); put = dict(MI=(-84.65, 43.35), FL=(-81.55, 28.1)); nud = dict(LA=(-60, 0), ID=(0, -60), MD=(-10, 38), NJ=(8, -8), DE=(26, -6), RI=(14, -8), CT=(0, 4), MA=(-12, 10), NH=(4, -30), VT=(-6, 16), WV=(-26, -20), HI=(0, 0))
    for k, q in enumerate(sorted(DATA["states"], key=lambda q: -q["rank"])):
        c = q["code"]; a = ease(ramp(t, .15 + k * .02, .4 + k * .02)); i, reg, b, p = geom(c)
        if reg != "l48": continue
        d = nud.get(c, (0, 0)); p = ll(*put[c]) if c in put else p; x, y, _ = s.to_screen(p[0] + d[0], p[1] + d[1], lift=False); small = c in ("RI", "CT", "NJ", "DE", "MD", "MA", "NH", "VT"); col = "#10151D" if q["odds"] > .3 else "#FFFFFF"
        if small and c in ("RI", "NJ", "DE", "MD", "CT"):
            ex, ey = dict(RI=(1790, 372), CT=(1790, 420), NJ=(1790, 468), DE=(1790, 516), MD=(1790, 564))[c]; u.line([(x, y), (ex - 14, ey - 9)], "#FFFFFF", .35 * a, 1.4); u.text(ex, ey, f"{c} {q['rank']}", 30, INK, "black", a=a)
        else: u.text(x, y + 6, str(q["rank"]), 24 if small else 42, col, "black", "c", a, 0 if col != "#FFFFFF" else .5); u.text(x, y + 28, c if not small else "", 18, col, "text", "c", a * .85, 0 if col != "#FFFFFF" else .5)
    for c, x, y in (("AK", 130, 850), ("HI", 300, 850)): q = ST[c]; u.box(x - 66, y - 62, 150, 104, 12, .8); u.text(x + 8, y, str(q["rank"]), 46, INK, "black", "c"); u.text(x + 8, y + 28, ST[c]["name"], 19, MUTE, "text", "c")
    u.text(64, 984, "Your odds after a year", 54, INK, "black"); u.text(64, 1026, f"average of {DATA['took_off']} outbreaks", 28, MUTE, "semi"); return u


RANK_SCENES = [Scene("rank_intro", INTRO, d_intro, gap=.3, post=.45, fx=[(0, .9, "hit", -4)])]
RANK_SCENES += [Scene(i, L, (lambda hi, lo, L, ca: lambda S: d_group(S, hi, lo, L, ca))(hi, lo, L, ca), post=.5, gap=.26, fx=[(0, -.2, "whoosh", -9)]) for i, hi, lo, L, ca in GROUPS]
RANK_SCENES += [Scene(f"top_{c}", L, (lambda c, s, p: lambda S: d_top(S, c, s, p))(c, sub, TOP[i - 1][0] if i else None), pre=.5, post=.45 if c != "MT" else 1.2, gap=.4, fx=[(0, 0, "hit" if c != "MT" else "boom", -7 if c != "MT" else -2)]) for i, (c, sub, L) in enumerate(TOP)]
RANK_SCENES += [Scene("rank_map", ["That's the whole map. Pause it, and find yours."], d_map, post=2.2)]
RANK_MUSIC = [
    dict(**{"from": "rank_intro", "to": "rank_b"}, gain=-1, bpm=122, prog=["Am", "F", "C", "G"], ost=.8, pizz=1, sub=.7, tick=.6, taiko=[(0, 0), (.16, .1), (.2, .6), (1, .7)], pad=.4, hold=1),
    dict(**{"from": "rank_c", "to": "rank_d"}, gain=-1, bpm=122, prog=["Bm", "G", "D", "A"], ost=[(0, .7), (1, .9)], pat=[0, 2, 1, 2, 3, 2, 1, 2], sub=.7, tick=.6, taiko=.7, strings=[(0, .1), (1, .6)], bells=[(0, .3), (1, .5)], hold=1),
    dict(**{"from": f"top_{TOP[0][0]}", "to": f"top_{TOP[-2][0]}"}, gain=0, bpm=116, prog=["Em", "C", "G", "D"], ost=[(0, .5), (.5, .8), (1, 1)], sub=.8, taiko=[(0, .5), (.6, .8), (1, 1)], strings=[(0, .2), (.5, .5), (1, .9)], choir=[(0, 0), (.55, 0), (1, .7)], tick=.4, hold=1, fade=1.0),
    dict(**{"from": f"top_{TOP[-1][0]}", "to": "rank_map"}, gain=0, bpm=96, prog=["C", "G", "Am", "F"], strings=[(0, .9), (1, .6)], choir=[(0, .8), (.5, .4), (1, .2)], pad=.7, sub=.6, bells=.5, ost=[(0, .4), (1, .4)], taiko=[(0, .8), (.3, .3), (1, 0)], hold=1, fade=2.0),
]
