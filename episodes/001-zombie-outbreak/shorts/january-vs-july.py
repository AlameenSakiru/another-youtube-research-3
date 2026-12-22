"""Short 2: the same outbreak started on two dates, stacked."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
META = meta("Same zombie outbreak. Two start dates.", 202)
CAM = dict(x=330, y=1640, w=3850, tilt=24); HH = 700


def draw(S):
    t = S.t; day = along(t, (0, 0), (S.s(3), 0), (S.e(3), 30), (S.e(4) + .2, 51), (S.s(5) - .1, 60), (S.w(5, "later") + .3, 364), (S.T, 364)); im = np.zeros((H, W, 3), np.uint8); im[:] = (6, 9, 15); Y = (205, 940); Q = []
    for tag, run, y, wi in (("vA", R, Y[0], 1.0), ("vB", J, Y[1], 0.0)): s = vst(tag, HH, run); im[y:y + HH] = s.frame(dict(CAM, w=lerp(3950, 3650, S.u)), day=day, t=t, winter=wi, line=wi * 1.0 * (day < 105) * S.on(4, 0, .5), gold=1.3, red=1.1, border=.25, bloom=.6, vignette=.5); Q.append(s)
    u = Ui(im)
    for run, y, lab, col, w, v in ((R, Y[0], "JANUARY 1", ICE, "january", "68.8M"), (J, Y[1], "JULY 4", GOLD, "fourth", "5.1M")):
        a = 1; u.c.drawRect(skia.Rect.MakeXYWH(0, y, W, 190), u.p("#05080D", .50)); u.text(60, y + 78, lab, 62, col, "black", a=a); u.text(60, y + 122, f"Day {int(day)}", 36, INK, "bold", a=.9, tab=True); u.text(W - 60, y + 78, mill(stat(run, "alive", day)), 62, INK, "black", "r", 1, tab=True); u.text(W - 60, y + 122, "ALIVE", 26, MUTE, "text", "r", 1, track=3)
    u.c.drawRect(skia.Rect.MakeXYWH(0, 905, W, 35), u.p("#05080D", 1)); captions(u, S, 935, 80); return u


SCENES = [Scene("two", ["Same zombies. Same city. Same first bite.", "The only difference is the date.", "Top, January first. Bottom, the fourth of July.", "For a month, you can't tell them apart.", "Then winter draws a line.", "One year later. Sixty-nine million alive. Or five.", "So if it ever starts, hope for snow."], draw, pre=.08, post=1.0, gap=.16, gaps={3: .1, 4: 1.2, 5: .3}, fx=[(0, 0, "hit", -5), (2, 0, "whoosh", -8), (4, .3, "freeze", -2), (5, 0, "boom", -5), (5, 2.9, "hit", -4)])]
MUSIC = [dict(**{"from": "two", "to": "two"}, tail=0, gain=0, bpm=124, prog=["Em", "C", "Am", "B"], ost=[(0, .5), (.5, .9), (1, 1)], tick=.7, sub=.8, taiko=[(0, .3), (.45, .8), (1, 1)], strings=[(0, 0), (.6, .7), (1, .9)], hold=1, fade=.35)]
