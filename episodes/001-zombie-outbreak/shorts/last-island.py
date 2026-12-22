"""Short 4: where the last Californians are."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
META = meta("The last people in California live here", 204)


def draw(S):
    t = S.t; s = vst(); cat, lbi, key = at_city(-118.42, 33.38, 44, 48, 12), at_city(-74.17, 39.66, 34, 46, -8), at_city(-81.62, 24.69, 46, 44, 60); c1, c2, c3 = S.w(3, "new"), S.w(3, "florida") - .05, S.s(4) - .05
    if t < c1: cam = fly(t, (0, at_city(-119.6, 36.6, 1000, 34, 6)), (S.s(1), at_city(-118.9, 34.6, 520, 44, 0)), (S.w(1, "one") + .5, dict(cat, w=60)), (c1, dict(cat, w=42, turn=34))); p = "cat"
    elif t < c2: cam = fly(t, (c1, dict(lbi, w=62, turn=-14)), (c1 + 1.0, lbi), (c2, dict(lbi, w=31, turn=0))); p = "lbi"
    elif t < c3: cam = fly(t, (c2, dict(key, w=74, turn=50)), (c2 + 1.0, key), (c3, dict(key, w=42, turn=66))); p = "keys"
    else: cam = fly(t, (c3, dict(cat, w=54, turn=40)), (S.T, dict(cat, w=95, turn=62))); p = "cat"
    w = cam["w"]; k = ramp(math.log(w), math.log(420), math.log(130)); im = s.frame(cam, day=364, t=t, sim=k < .5, patch=p if w < 700 else None, gold=lerp(1.1, .30, k), dim=lerp(.9, 1.12, k), border=lerp(.5, 0, k), exag=lerp(9, 1.4, k) if w > 70 else 1.4, red=.6 * (1 - k), bloom=.45, vignette=.6); u = Ui(im)
    head(u, ["CALIFORNIA,", "ONE YEAR LATER"], a=1 - S.on(1, -.1, .25), cols=["#FFFFFF", GOLD])
    for nme, sub, a, b in (("Catalina Island", "about 3,900 survivors", S.w(1, "one") + .2, c1), ("Long Beach Island, NJ", "about 3,800 survivors", c1 + .1, c2), ("The Florida Keys", "about 22,500 survivors", c2 + .1, c3)):
        q = pulse(t, a, b, .2, .12)
        if q: u.shade(0, 0, 0, 560, .8 * q, 0); u.text(W / 2, 300, nme, 84 if len(nme) < 18 else 76, INK, "black", "c", q, track=-1); u.text(W / 2, 356, sub, 42, GOLD, "bold", "c", q)
    captions(u, S, 1400); return u


SCENES = [Scene("isle", ["A year after the outbreak, about forty-four hundred people are left in all of California.", "And almost all of them are on one island.", "Catalina. About twenty miles of ocean, and no bridge.", "New Jersey's last survivors are on a sandbar. Florida's are in the Keys.", "Zombies can't swim. Turns out, that's the whole plan."], draw, pre=.08, post=1.2, gap=.18, gaps={1: .3}, fx=[(0, 0, "boom", -5), (1, -.2, "whoosh:1.6", -4), (3, 0, "whoosh", -7), (3, 2.3, "whoosh", -7), (4, 0, "hit", -6)])]
MUSIC = [dict(**{"from": "isle", "to": "isle"}, tail=0, gain=-1, bpm=84, prog=["Am", "F", "C", "G"], piano=.8, pad=.8, air=.6, sub=.6, strings=[(0, .1), (.5, .5), (1, .9)], ost=[(0, 0), (.4, .4), (1, .6)], bells=.4, fade=.35)]
