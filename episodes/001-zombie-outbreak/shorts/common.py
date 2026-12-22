"""Shared bits for the vertical cuts of episode 1. Keep text between y=230 and y=1480: YouTube's own buttons cover the rest."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EP)); sys.path[:0] = [os.path.join(ROOT, "studio"), EP]
from shots import *
from episode import Scene
R, J, JF = "hero_jan", "hero_jul", "hero_julfast"; W, H = 1080, 1920
def meta(title, seed): return dict(title=title, seed=seed, size=(W, H), fps=30, short=True, seg_crf=15)
def vst(tag="v", h=H, run=R): return st(tag, W, h, run=run)
def day_tag(u, run, day, a=1.0, y=300, x=70, zombies=True):
    u.shade(0, 0, 0, 560, .80 * a, 0); u.text(x, y, f"Day {int(day)}", 92, INK, "black", a=a, tab=True); u.text(x, y + 48, date(run, day), 34, "#D3DAE2", "bold", a=a, shadow=.95)
    if zombies: u.text(W - x, y - 46, "ZOMBIES", 26, MUTE, "text", "r", a, track=3); u.text(W - x, y + 14, mill(stat(run, "zombies", day)), 66, INK, "black", "r", a, tab=True); u.dot(W - x - u.width("ZOMBIES", 26, "text", 3) - 22, y - 55, 8, RED, a)
def head(u, lines, y=330, size=128, a=1.0, cols=None):
    """Poster headline for the first seconds."""
    if a <= .01: return
    u.shade(0, 0, 0, 760, .78 * a, 0)
    for i, l in enumerate(lines):
        f = font("poster", size); w = f.measureText(l); z = min(1, 940 / w); f = font("poster", size * z); w *= z; x = W / 2 - w / 2; yy = y + i * size * 1.06
        for c, sw in (("#000000", size * .20),): u.c.drawString(l, x, yy, f, u.p(c, a, w=sw))
        u.c.drawString(l, x, yy, f, u.p((cols or ["#FFFFFF"] * 9)[i], a))
