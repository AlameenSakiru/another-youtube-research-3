"""Short 1: the line zombies cannot cross."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
META = meta("Zombies can't cross this line", 201)
A = dict(x=880, y=1500, w=2550, tilt=36, turn=-10); B = dict(x=950, y=1750, w=2350, tilt=42, turn=4)


def draw(S):
    t = S.t; s = vst(); day = along(t, (0, 50.6), (S.e(0) + .1, 51), (S.s(1), 1), (S.e(1), 30), (S.s(3), 50), (S.s(5), 51), (S.w(6, "spring") + .1, 60), (S.T, 101)); ln = 1 - .85 * S.on(1, 0, .3) * (1 - S.on(2, .8, .8))
    cam = fly(t, (0, A), (S.s(3), B), (S.e(4), dict(B, w=2700, y=1600)), (S.T, dict(A, y=1700, w=2650, turn=-4))); im = s.frame(cam, day=day, t=t, winter=1, line=1.25 * ln, gold=1.35, red=1.12, border=.22, bloom=.7, vignette=.7); u = Ui(im)
    head(u, ["ZOMBIES CAN'T", "CROSS THIS LINE"], a=1 - S.on(1, -.15, .25), cols=["#FFFFFF", "#8FD3FF"]); day_tag(u, R, day, S.on(1, 0, .3))
    a = S.at(4, "ninety", .25) * (1 - S.on(5, -.1, .3)); b = S.at(4, "hundred", .25) * (1 - S.on(5, -.1, .3))
    if a: x, y, _ = s.to_screen(1050, 950); u.text(x, y, "94.6M", 104, "#FFFFFF", "black", "c", a, .95, -2); u.text(x, y + 44, "ZOMBIES", 30, "#FFFFFF", "text", "c", a, 1.0, 4)
    if b: x, y, _ = s.to_screen(760, 2330); u.text(x, y, "132M", 104, "#FFFFFF", "black", "c", b, .95, -2); u.text(x, y + 44, "PEOPLE", 30, "#FFFFFF", "text", "c", b, 1.0, 4)
    captions(u, S, 1400); return u


SCENES = [Scene("line", ["A hundred million zombies. And they can't cross this line.", "I ran an outbreak on a real map of America, starting January first.", "Zombies make no body heat. So below freezing, they freeze.", "And this is where America freezes in February.", "South of it, ninety-five million zombies. North of it, a hundred and thirty-two million people.", "There's just one problem.", "Spring."], draw, pre=.08, post=1.7, gap=.14, gaps={5: .25}, fx=[(0, 0, "freeze", -3), (0, .1, "boom", -8), (1, -.1, "whoosh", -6), (2, 1.6, "freeze", -4), (6, 0.85, "boom", -3)])]
MUSIC = [dict(**{"from": "line", "to": "line"}, tail=0, gain=0, bpm=92, prog=["Dm", "Bb", "Gm", "A"], ost=[(0, .5), (.6, .8), (1, 1)], sub=.8, tick=.5, bells=[(0, .7), (.5, .4), (1, .2)], choir=[(0, .4), (.5, .6), (1, .9)], taiko=[(0, 0), (.15, .4), (.78, .5), (.84, 1), (1, 1)], fade=.35)]
