"""On-screen graphics (Skia): type, counters, labels, cards, arcs and charts, drawn over a rendered frame."""
import os, math
import numpy as np, skia
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
GOLD, RED, ICE, INK, MUTE, BG = "#E8AE45", "#F04A32", "#62B8F0", "#F2F5F8", "#A9B4C0", "#0A0F18"
_tf, _fn = {}, {}
FACES = dict(black="InterDisplay-Black.otf", bold="InterDisplay-Bold.otf", semi="InterDisplay-SemiBold.otf", med="Inter-Medium.otf", text="Inter-SemiBold.otf", reg="Inter-Regular.otf", poster="Anton-Regular.ttf", cond="BarlowCondensed-SemiBold.ttf", condb="BarlowCondensed-Bold.ttf")


def font(face, size):
    k = (face, round(size, 1))
    if k not in _fn:
        if face not in _tf: _tf[face] = skia.Typeface.MakeFromFile(os.path.join(F, FACES[face]))
        f = skia.Font(_tf[face], size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); _fn[k] = f
    return _fn[k]


def rgb(c, a=1.0):
    if isinstance(c, str): c = tuple(int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(255 * max(0, min(1, a))))


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ramp(t, a, b): return clamp((t - a) / (b - a)) if b != a else float(t >= a)      # also works for falling ranges (a > b)
def pulse(t, a, b, fi=.35, fo=.35): return ease(ramp(t, a, a + fi)) * (1 - ease(ramp(t, b - fo, b)))      # fade in, hold, fade out
def lerp(a, b, k): return a + (b - a) * k
def mill(n): return f"{n / 1e6:.0f}M" if n >= 1e8 else f"{n / 1e6:.1f}M" if n >= 1e6 else f"{int(n):,}"


class Ui:
    """Wraps an RGB frame. Draw, then .rgba() gives the bytes for ffmpeg."""
    def __init__(self, img=None, W=1920, H=1080):
        if img is None: img = np.zeros((H, W, 3), np.uint8); img[:] = (8, 12, 19)
        self.H, self.W = img.shape[:2]; self.a = np.empty((self.H, self.W, 4), np.uint8); self.a[..., :3] = img; self.a[..., 3] = 255
        self.s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(self.W, self.H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), self.a); self.c = self.s.getCanvas()

    def rgba(self): return self.a

    def p(self, col, a=1.0, w=0, blur=0, cap=True):
        q = skia.Paint(AntiAlias=True, Color=rgb(col, a))
        if w: q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(w); q.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap); q.setStrokeJoin(skia.Paint.kRound_Join)
        if blur: q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        return q

    def width(self, s, size, face="bold", track=0): return font(face, size).measureText(s) + track * max(0, len(s) - 1)

    def text(self, x, y, s, size=40, col=INK, face="bold", align="l", a=1.0, shadow=.75, track=0.0, tab=False):
        """Baseline text. tab=True keeps digits in fixed columns so counters do not jitter."""
        if a <= .003 or not s: return 0
        f = font(face, size); adv = None
        if tab or track:
            dw = max(f.measureText(c) for c in "0123456789"); adv = [(dw if tab and ch.isdigit() else f.measureText(ch)) + track for ch in s]; w = sum(adv) - track
        else: w = f.measureText(s)
        x0 = x - (w if align == "r" else w / 2 if align == "c" else 0)
        def go(paint, dx=0, dy=0):
            if adv is None: self.c.drawString(s, x0 + dx, y + dy, f, paint)
            else:
                q = x0
                for ch, d in zip(s, adv):
                    cw = f.measureText(ch); self.c.drawString(ch, q + dx + ((d - track - cw) / 2 if tab and ch.isdigit() else 0), y + dy, f, paint); q += d
        if shadow: go(self.p("#000000", shadow * a, blur=max(2, size * .13)), 0, size * .03); go(self.p("#000000", shadow * .5 * a, blur=1.5), 0, 1.5)
        go(self.p(col, a)); return w

    def wrap(self, s, size, face, width):
        L, cur = [], ""
        for w in s.split():
            if cur and self.width(cur + " " + w, size, face) > width: L.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        return L + [cur]

    def para(self, x, y, s, size, width, col=INK, face="semi", lh=1.28, align="l", a=1.0, shadow=.75):
        for i, l in enumerate(self.wrap(s, size, face, width)): self.text(x, y + i * size * lh, l, size, col, face, align, a, shadow)

    def box(self, x, y, w, h, r=14, a=.62, col="#070B12", line=.10):
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r); self.c.drawRRect(rr, self.p(col, a))
        if line: self.c.drawRRect(rr, self.p("#FFFFFF", line * min(1, a * 1.6), w=1.4))

    def bar(self, x, y, w, h, k, col, a=1.0, back=.16):
        self.c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), h / 2, h / 2), self.p("#FFFFFF", back * a))
        if k > 0: self.c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, max(h, w * clamp(k)), h), h / 2, h / 2), self.p(col, a))

    def line(self, pts, col, a=1.0, w=3, glow=0, blur=0):
        p = skia.Path(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]
        if glow: self.c.drawPath(p, self.p(col, a * .55, w=w * 3.2, blur=glow))
        self.c.drawPath(p, self.p(col, a, w=w, blur=blur))

    def dot(self, x, y, r, col, a=1.0, glow=0, ring=0):
        if glow: self.c.drawCircle(x, y, r * 1.8, self.p(col, a * .6, blur=glow))
        self.c.drawCircle(x, y, r, self.p(col, a))
        if ring: self.c.drawCircle(x, y, r + ring, self.p("#05080D", a * .9, w=ring))

    def dots(self, pts, col, size=3.0, a=1.0):
        if len(pts):
            q = self.p(col, a, w=size); self.c.drawPoints(skia.Canvas.kPoints_PointMode, [skia.Point(float(x), float(y)) for x, y in pts], q)

    def ping(self, x, y, t, col=RED, r=70, a=1.0):
        """Radar rings spreading from a point."""
        for k in range(3):
            u = (t * .75 + k / 3) % 1; self.c.drawCircle(x, y, 6 + r * out(u), self.p(col, a * (1 - u) ** 1.6, w=3.2))
        self.dot(x, y, 7, col, a, glow=10)

    def label(self, x, y, s, a=1.0, size=27, col=INK, sub=None, subcol="#D3DAE2", side=1, dot=None, strike=0.0):
        """City label with a marker."""
        if a <= .01: return
        self.dot(x, y, 5.5, dot or INK, a, glow=6, ring=2); f = "text"; tx = x + 15 * side; al = "l" if side > 0 else "r"
        w = self.text(tx, y + size * .34, s, size, col, f, al, a, .95)
        if sub: self.text(tx, y + size * .34 + size * 1.05, sub, size * .8, subcol, "text", al, a, .95, tab=True)
        if strike > 0: x0 = tx if side > 0 else tx - w; self.c.drawLine(x0 - 3, y + 1, x0 - 3 + (w + 6) * strike, y + 1, self.p(RED, a, w=3.4))

    def shade(self, x0, y0, x1, y1, a0, a1, col="#04070C"):
        """Gradient scrim (from (x0,y0) alpha a0 to (x1,y1) alpha a1) so type stays readable on bright terrain."""
        g = skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], [rgb(col, a0), rgb(col, a1)]); q = skia.Paint(Shader=g); self.c.drawRect(skia.Rect.MakeWH(self.W, self.H), q)

    def fade(self, a, col="#04070C"):
        if a > .003: self.c.drawRect(skia.Rect.MakeWH(self.W, self.H), self.p(col, a))

    # ---- channel furniture ----
    def hud(self, day, date, alive=None, zombies=None, a=1.0, note="SIMULATION"):
        if a <= .01: return
        self.shade(0, 0, 0, 270, .84 * a, 0); x = 64
        self.text(x, 78, "DAY", 26, MUTE, "text", a=a, track=3); w = self.text(x, 152, f"{int(day)}", 84, INK, "black", a=a, tab=True); self.text(x + w + 20, 152, date, 32, "#D3DAE2", "bold", a=a, shadow=.95)
        if alive is not None:
            self.text(1856, 78, "ALIVE", 24, MUTE, "text", "r", a, track=3); self.text(1856, 132, mill(alive), 56, INK, "black", "r", a, tab=True); self.dot(1856 - self.width("ALIVE", 24, "text", 3) - 20, 70, 7, GOLD, a)
        if zombies is not None:
            self.text(1590, 78, "ZOMBIES", 24, MUTE, "text", "r", a, track=3); self.text(1590, 132, mill(zombies), 56, INK, "black", "r", a, tab=True); self.dot(1590 - self.width("ZOMBIES", 24, "text", 3) - 20, 70, 7, RED, a)
        if note: self.text(64, 1040, note, 19, MUTE, "text", a=a * .75, track=4)

    def title(self, s, sub=None, a=1.0, y=930, size=76, col=INK):
        """Big lower-left statement."""
        if a <= .01: return
        self.shade(0, 1080, 0, 660, .78 * a, 0); self.text(64, y, s, size, col, "black", a=a, track=-1.2)
        if sub: self.text(64, y + size * .74, sub, size * .44, MUTE, "semi", a=a)
