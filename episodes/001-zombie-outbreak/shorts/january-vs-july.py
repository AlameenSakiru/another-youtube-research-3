"""Short 2: the same outbreak started on two dates, stacked. Opens on the difference, then rewinds to show how it happened."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import skia
META = meta("Same zombie outbreak. Two start dates.", 202)
HH = 610; Y = (262, 1010)                                              # map height, and where the two maps start (labels sit above each map)


def draw(S):
    t = S.t; day = along(t, (0, 43), (S.e(1), 59), (S.s(2) + .05, 59), (S.s(2) + 1.5, 0), (S.s(3), 1), (S.e(3), 31), (S.e(4) + .5, 56), (S.s(5) - .1, 62), (S.w(5, "later") + .5, 364), (S.T, 364))
    im = np.zeros((H, W, 3), np.uint8); im[:] = (6, 9, 15); cam = dict(x=lerp(-40, 40, S.u), y=1590, w=lerp(4850, 4600, S.u), tilt=20); wi = (day < 105) * 1.0
    for tag, run, y, w in (("vA", R, Y[0], 1.0), ("vB", J, Y[1], 0.0)): im[y:y + HH] = vst(tag, HH, run).frame(cam, day=day, t=t, winter=w, line=w * 1.15 * wi, gold=1.35, red=1.15, border=.25, bloom=.6, vignette=.35)
    u = Ui(im)
    for run, y, lab, col in ((R, Y[0], "JANUARY 1", ICE), (J, Y[1], "JULY 4", GOLD)):
        for y0, a0, a1 in ((y, 1, 0), (y + HH - 80, 0, 1)): u.c.save(); u.c.clipRect(skia.Rect.MakeXYWH(0, y0, W, 80)); u.shade(0, y0, 0, y0 + 80, a0, a1, "#06090F"); u.c.restore()      # soft top and bottom edge, this map only
        u.text(56, y - 4, lab, 70, col, "black"); u.text(W - 56, y - 4, mill(stat(run, "alive", day)), 78, INK, "black", "r", tab=True); u.text(W - 56, y - 74, "STILL ALIVE", 25, INK, "text", "r", track=3); u.text(56, y - 74, f"STARTED ON", 25, MUTE, "text", track=3)
    u.box(W / 2 - 96, Y[1] - 72, 192, 70, 16, .9); u.text(W / 2, Y[1] - 22, f"Day {int(day)}", 44, INK, "black", "c", tab=True); captions(u, S, 1500, 84); return u


SCENES = [Scene("two", ["Same zombies. Same city. Same first bite.", "The only difference is the date.", "Top, January first. Bottom, the fourth of July.", "For a month, you can't tell them apart.", "Then winter draws a line.", "One year later. Sixty-nine million alive. Or five.", "So if it ever starts, hope for snow."], draw, pre=.08, post=1.0, gap=.16, gaps={3: .1, 4: 1.2, 5: .3}, fx=[(0, 0, "hit", -5), (2, 0, "whoosh:1.4", -4), (4, .3, "freeze", -2), (5, 0, "boom", -5), (5, 2.9, "hit", -4)])]
MUSIC = [dict(**{"from": "two", "to": "two"}, tail=0, gain=0, bpm=124, prog=["Em", "C", "Am", "B"], ost=[(0, .7), (.5, .9), (1, 1)], tick=.7, sub=.8, taiko=[(0, .7), (.2, .3), (.45, .8), (1, 1)], strings=[(0, .5), (.25, 0), (.6, .7), (1, .9)], hold=1, fade=.35)]
