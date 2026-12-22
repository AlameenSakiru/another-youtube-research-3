"""Short 3: how one bite in Atlanta reaches 57 airports."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
META = meta("One bite. 57 airports.", 203)
ATL = (-84.40, 33.75)


def draw(S):
    import sims.outbreak as o
    t = S.t; s = vst(); day = along(t, (0, 0), (S.s(1), 1), (S.w(1, "boston"), 4.4), (S.s(2), 5), (S.e(2), 8.3), (S.s(3), 11), (S.e(3), 11.9), (S.w(4, "every"), 14), (S.e(5), 14.4), (S.s(6), 15), (S.T, 44)); a0 = at_city(-84.4, 33.9, 150, 48, -6)
    cam = fly(t, (0, dict(a0, w=120)), (S.s(1) - .1, a0), (S.s(1) + 1.2, dict(x=1300, y=1500, w=1900, tilt=44, turn=-12)), (S.s(2) + .3, dict(x=235, y=1600, w=3900, tilt=24, turn=-2)), (S.e(5), dict(x=235, y=1600, w=3820, tilt=24, turn=0)), (S.T, dict(x=620, y=1500, w=2700, tilt=30, turn=5))); w = cam["w"]; k = ramp(math.log(w), math.log(900), math.log(260))
    im = s.frame(cam, day=day, t=t, sim=k < .6, patch="atl2" if w < 1200 else None, gold=lerp(1.05, .30, k), dim=lerp(.8, .9, k), border=.25 * (1 - k), exag=lerp(20, 1.6, k) if w > 170 else 1.6, bloom=.5, vignette=.7); u = Ui(im); head(u, ["ONE PERSON", "JUST GOT BITTEN"], a=1 - S.on(1, -.1, .25), cols=["#FFFFFF", "#FF5A3C"])
    if k > .1: Q = crowd(-84.39, 33.765, 900, 6, 5); people(u, s, Q, 1, t, size=20, a=1); x, y = many(s, Q[:1])[0]; u.ping(x, y, t, RED, 210, ramp(k, .1, .5))
    if day > 3.5: arcs(u, s, R, day, 1 - .6 * S.on(6, 0, .8), fade=3.4, life=.42, width=2.2)
    seen = {b for f, a, b in log(R)["flights"] if f <= day - .3}; q = S.on(1, .8, .5) * (1 - S.on(6, 0, .8))
    if q:
        for n, lo, la, z in o.AIR:
            if la > 50 or lo < -150: continue
            x, y, _ = s.to_screen(*ll(lo, la)); hit = n in seen; u.dot(x, y, 8 if hit else 5, RED if hit else "#FFFFFF", q * (.95 if hit else .5), glow=9 if hit else 0)
        for n, i, wd in (("Boston", 1, "boston"), ("Phoenix", 2, "phoenix"), ("Houston", 2, "houston"), ("Chicago", 2, "chicago"), ("Miami", 2, "miami")):
            lo, la = [(p[1], p[2]) for p in o.AIR if p[0] == n][0]; x, y, _ = s.to_screen(*ll(lo, la)); u.label(x, y, n, S.at(i, wd, .15) * (1 - S.on(5, 0, .3)) * q, 40, dot=RED, side=-1 if n in ("Boston", "Miami") else 1)
    day_tag(u, R, day, S.on(1, .1, .3), zombies=day > 14.5)
    if S.on(5) > 0: n = int(696 * out(ramp(t, S.w(5, "six"), S.w(5, "passengers")))); u.text(W / 2, 640, f"{n}", 260, INK, "black", "c", S.at(5, "six", .2) * (1 - S.on(6, -.1, .3)), .95, tab=True); u.text(W / 2, 705, "infected passengers, already landed", 40, INK, "semi", "c", S.at(5, "six", .2) * (1 - S.on(6, -.1, .3)), .95)
    captions(u, S, 1470); return u


SCENES = [Scene("bite", ["One person in Atlanta just got bitten.", "Day four. One of them boards a flight to Boston.", "Then Phoenix. Houston. Chicago. Miami.", "It takes eleven days for anyone to work out what this is.", "On day fourteen, every airport closes.", "Too late. Six hundred and ninety-six infected passengers already landed. At fifty-seven airports.", "This is what happens next."], draw, pre=.08, post=3.2, gap=.14, fx=[(0, 0, "hit", -3), (1, 0, "jet", -1), (2, .1, "jet", -4), (3, .6, "alarm", -1), (4, 1.3, "hit", -2), (6, .4, "riser:2.6", -7), (6, 3.0, "boom", -2)])]
MUSIC = [dict(**{"from": "bite", "to": "bite"}, tail=0, gain=0, bpm=112, prog=["Dm", "Bb", "Gm", "A"], heart=[(0, 1), (.16, .8), (.24, 0), (1, 0)], ost=[(0, .2), (.2, .7), (1, 1)], tick=.7, sub=.8, trem=[(0, .3), (.8, .8), (1, 1)], taiko=[(0, 0), (.42, .4), (.60, .9), (1, 1)], fade=.35)]
