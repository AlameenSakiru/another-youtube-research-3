"""Channel art and thumbnails, drawn from the same maps as the videos.

    python studio/art.py avatar|banner|watermark        -> channel/
    python studio/art.py thumbs                          -> episodes/001-zombie-outbreak/thumbnails/
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shots import *
import geo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CH = os.path.join(ROOT, "channel")
YEL = "#FFD21F"


def save(img, path, q=92):
    os.makedirs(os.path.dirname(path), exist_ok=True); a = np.ascontiguousarray(img); b = cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA if path.endswith(".png") and a.shape[2] == 4 else cv2.COLOR_RGBA2BGR if a.shape[2] == 4 else cv2.COLOR_RGB2BGR); cv2.imwrite(path, b, [1, q] if path.endswith("jpg") else []); print(path, os.path.getsize(path) // 1024, "KB")


def pop(im, sat=1.25, con=1.12, bright=1.0):
    """Punchier colour for small sizes."""
    x = im[..., :3].astype(np.float32) / 255; g = x.mean(-1, keepdims=True); x = g + (x - g) * sat; x = np.clip((x - .5) * con + .5, 0, 1) * bright; return (np.clip(x, 0, 1) * 255).astype(np.uint8)


def big(u, x, y, s, size, col="#FFFFFF", a=1.0, align="l", stroke=None, face="poster", track=0):
    """Outlined headline type that survives at phone size."""
    f = font(face, size); w = u.width(s, size, face, track); x0 = x - (w if align == "r" else w / 2 if align == "c" else 0)
    for col_, wd, bl in (("#000000", (stroke or size * .16) + 14, 12), ("#000000", stroke or size * .16, 0)):
        p = skia.Paint(AntiAlias=True, Color=rgb(col_, a * (.75 if bl else 1)), Style=skia.Paint.kStroke_Style, StrokeWidth=wd, StrokeJoin=skia.Paint.kRound_Join)
        if bl: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, bl))
        q = x0
        for ch in s: u.c.drawString(ch, q, y, f, p); q += f.measureText(ch) + track
    q = x0; p = u.p(col, a)
    for ch in s: u.c.drawString(ch, q, y, f, p); q += f.measureText(ch) + track
    return w


def arrow(u, a, b, bend=.25, col=YEL, w=26):
    """Fat curved arrow from a to b."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; n = np.array([-d[1], d[0]]); c = (a + b) / 2 + n * bend; t = np.linspace(0, 1, 40)[:, None]; P = (1 - t) ** 2 * a + 2 * t * (1 - t) * c + t ** 2 * b; dr = P[-1] - P[-5]; dr /= np.hypot(*dr); nn = np.array([-dr[1], dr[0]]); h = w * 2.5; tip = b; base = b - dr * h
    for col_, ex, bl in (("#000000", 22, 10), ("#000000", 13, 0), (col, 0, 0)):
        p = skia.Path(); p.moveTo(*P[0]); [p.lineTo(*q) for q in P if np.dot(q - base, dr) < 4]; pa = u.p(col_, 1, w=w + ex, blur=bl); u.c.drawPath(p, pa); q = skia.Path(); q.moveTo(*tip); q.lineTo(*(base + nn * h * .72)); q.lineTo(*(base - nn * h * .72)); q.close(); pb = u.p(col_, 1)
        if ex: pb.setStyle(skia.Paint.kStrokeAndFill_Style); pb.setStrokeWidth(ex); pb.setStrokeJoin(skia.Paint.kRound_Join)
        if bl: pb.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, bl))
        u.c.drawPath(q, pb)


# ------------------------------------------------------------ thumbnails, episode 1
def thumbs():
    d = os.path.join(ROOT, "episodes", "001-zombie-outbreak", "thumbnails"); s = st(run="hero_jan")
    im = s.frame(dict(x=180, y=1610, w=3950, tilt=40, turn=3), day=51, winter=.8, line=1.05, gold=1.6, red=1.35, border=.10, bloom=.62, vignette=.35, t=3); u = Ui(pop(im, 1.35, 1.18, 1.08)); big(u, 70, 196, "IT STOPPED", 190); big(u, 70, 372, "HERE", 190, YEL); arrow(u, (470, 318), (985, 446), -.22, w=32); save(u.rgba(), f"{d}/A-it-stopped-here.jpg")
    im = s.frame(dict(US, x=-20, w=4900, tilt=18, y=1700), day=51, winter=.7, line=0, gold=1.5, red=1.35, border=.8, bloom=.7, vignette=.3); u = Ui(pop(im, 1.35, 1.18, 1.06)); big(u, 960, 1010, "WHICH STATE LIVES?", 190, "#FFFFFF", align="c"); save(u.rgba(), f"{d}/B-which-state-lives.jpg")
    W = 956; a, b = st("tL", W, 1080, run="hero_jan"), st("tR", W, 1080, run="hero_jul"); cam = dict(x=560, y=1700, w=3150, tilt=20); L = a.frame(cam, day=52, winter=1, line=1.5, gold=1.7, red=1.3, border=.1, bloom=.8, vignette=.2); R = b.frame(cam, day=52, gold=1.5, red=1.5, border=.1, bloom=.9, vignette=.2)
    im = np.zeros((1080, 1920, 3), np.uint8); im[:, :W] = L; im[:, 964:] = R; im[:, W:964] = 255; u = Ui(pop(im, 1.35, 1.18, 1.08)); big(u, 478, 190, "JANUARY", 170, "#CFEBFF", align="c"); big(u, 1442, 190, "JULY", 170, YEL, align="c"); big(u, 478, 1020, "69 MILLION LEFT", 116, "#FFFFFF", align="c"); big(u, 1442, 1020, "5 MILLION LEFT", 116, "#FFFFFF", align="c"); save(u.rgba(), f"{d}/C-january-vs-july.jpg")
    sheet = np.hstack([cv2.resize(cv2.imread(f"{d}/{n}.jpg"), (z, int(z * 9 / 16)), interpolation=cv2.INTER_AREA) for n in ("A-it-stopped-here", "B-which-state-lives", "C-january-vs-july") for z in (320,)]); return sheet


# ------------------------------------------------------------ channel identity
def globe(size, lon0=-97, lat0=30, ss=2):
    """Stylised Earth: dark sea, warm land lit by its cities, cold rim light. Natural Earth shapes, drawn here."""
    import shapefile; n = size * ss; R = n * .5; img = np.zeros((n, n, 3), np.float32); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X, Y = (xx - R + .5) / R, (R - yy - .5) / R; r2 = X * X + Y * Y; ok = r2 < 1; Zz = np.sqrt(np.clip(1 - r2, 0, 1)); p0, l0 = math.radians(lat0), math.radians(lon0)
    lat = np.arcsin(np.clip(Y * math.cos(p0) + Zz * math.sin(p0), -1, 1)); lon = (l0 + np.arctan2(X, Zz * math.cos(p0) - Y * math.sin(p0)) + math.pi) % (2 * math.pi) - math.pi; W, H = 5400, 2700; m = np.zeros((H, W), np.uint8); r = shapefile.Reader(geo.natural_earth("land", scale="50m", kind="physical"))
    for q in r.shapes():
        p = np.asarray(q.points); parts = list(q.parts) + [len(p)]; cv2.fillPoly(m, [np.round(np.c_[(p[a:b, 0] + 180) / 360 * W, (90 - p[a:b, 1]) / 180 * H]).astype(np.int32) for a, b in zip(parts[:-1], parts[1:])], 255, cv2.LINE_AA)
    li = np.zeros((H, W), np.float32); r = shapefile.Reader(geo.natural_earth("populated_places", kind="cultural"), encoding="utf-8", encodingErrors="replace"); f = [a[0] for a in r.fields[1:]]; i, j, k = f.index("LONGITUDE"), f.index("LATITUDE"), f.index("POP_MAX")
    for q in r.iterRecords(): li[min(H - 1, int((90 - q[j]) / 180 * H)), min(W - 1, int((q[i] + 180) / 360 * W))] += max(q[k], 1000) ** .5
    li = cv2.GaussianBlur(li, (0, 0), 4) * 1.0 + cv2.GaussianBlur(li, (0, 0), 14) * 1.6; li /= np.percentile(li[li > 0], 99.3); mx, my = ((lon + math.pi) / (2 * math.pi) * W).astype(np.float32), ((math.pi / 2 - lat) / math.pi * H).astype(np.float32); land = cv2.remap(m, mx, my, cv2.INTER_LINEAR).astype(np.float32) / 255; L = cv2.remap(li, mx, my, cv2.INTER_LINEAR).clip(0, 1.4)
    lit = np.clip(.55 * X * -1 + .55 * Y + .75 * Zz, .12, 1.1); sea = np.array([.035, .13, .27]); ld = np.array([.30, .25, .17]); c = (sea * (1 - land[..., None]) + ld * land[..., None]) * (lit[..., None] * 1.35) + np.array([1, .72, .30]) * (L * land)[..., None] * .95; rim = np.clip(1 - Zz, 0, 1) ** 2.6; c += np.array([.30, .68, 1.0]) * (rim * np.clip(.65 - .5 * X + .6 * Y, .1, 1.4))[..., None]
    c = np.clip(c, 0, 1) ** .9 * ok[..., None]; al = np.clip((1 - np.sqrt(r2)) * R / 1.5, 0, 1); return cv2.resize(np.dstack([c * 255, al * 255]).astype(np.uint8), (size, size), interpolation=cv2.INTER_AREA)


def play(u, cx, cy, r, col="#FFFFFF", glow=0):
    """Rounded play triangle, optically centred."""
    P = [(cx - r * .62, cy - r), (cx + r * 1.10, cy), (cx - r * .62, cy + r)]
    for c, ex, bl, a in (("#000000", r * .55, r * .22, .55), (col, r * .34, 0, 1)):
        p = skia.Path(); p.moveTo(*P[0]); p.lineTo(*P[1]); p.lineTo(*P[2]); p.close(); q = u.p(c, a); q.setStyle(skia.Paint.kStrokeAndFill_Style); q.setStrokeWidth(ex); q.setStrokeJoin(skia.Paint.kRound_Join)
        if bl: q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, bl))
        u.c.drawPath(p, q)


def avatar(n=1024):
    base = np.zeros((n, n, 3), np.uint8); yy, xx = np.mgrid[0:n, 0:n]; r = np.hypot(xx - n / 2, yy - n / 2) / (n / 2); base[:] = (np.clip(1.15 - r * .75, .2, 1)[..., None] * np.array([13, 24, 42])).astype(np.uint8); u = Ui(base); u.c.drawCircle(n / 2, n / 2, n * .415, u.p("#4FB4FF", .55, blur=n * .035)); g = globe(int(n * .82)); gi = skia.Image.fromarray(np.ascontiguousarray(np.dstack([(g[..., :3] * (g[..., 3:] / 255)).astype(np.uint8), g[..., 3]])), colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType); u.c.drawImage(gi, n * .09, n * .09); play(u, n * .485, n * .5, n * .155); save(u.rgba(), f"{CH}/avatar.png")
    m = u.rgba(); save(np.hstack([cv2.resize(m, (z, z), interpolation=cv2.INTER_AREA) if z == 176 else np.pad(cv2.resize(m, (z, z), interpolation=cv2.INTER_AREA), ((0, 176 - z), (0, 0), (0, 0))) for z in (176, 98, 48, 32)]), os.path.join(geo.CACHE, "avatar_sizes.png"))


def watermark(n=300):
    u = Ui(np.zeros((n, n, 3), np.uint8)); u.a[..., 3] = 0; u.a[..., :3] = 0; u.c.drawCircle(n / 2, n / 2, n * .47, u.p("#0A0F18", .92)); u.c.drawCircle(n / 2, n / 2, n * .45, u.p("#62B8F0", 1, w=n * .035)); play(u, n * .485, n * .5, n * .17); a = u.rgba().astype(np.float32); al = np.maximum(a[..., 3:], 1); a[..., :3] = np.clip(a[..., :3] * 255 / al, 0, 255); save(a.astype(np.uint8), f"{CH}/watermark.png")


def banner(W=2560, H=1440):
    s = st("banner", W, H, run="hero_jan"); im = s.frame(dict(x=250, y=2030, w=4700, tilt=56, turn=-9), day=0, sim=False, dim=.62, gold=1.55, border=.10, winter=1, line=.85, bloom=.7, vignette=.7, doy=51); u = Ui(im); q = skia.GradientShader.MakeRadial(skia.Point(W / 2, H / 2), W * .36, [rgb("#04070C", .80), rgb("#04070C", 0)]); u.c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=q)); u.text(W / 2, H / 2 + 6, "EARTH UNPAUSED", 148, INK, "black", "c", track=10); u.text(W / 2, H / 2 + 86, "Real Earth. One change. Press play.", 52, "#E9EEF4", "semi", "c"); play(u, W / 2, H / 2 - 172, 26, GOLD); save(u.rgba(), f"{CH}/banner.jpg", 90)
    c = u.rgba()[(H - 423) // 2:(H + 423) // 2, (W - 1546) // 2:(W + 1546) // 2]; save(c, os.path.join(geo.CACHE, "banner_safe.jpg"))


if __name__ == "__main__":
    for a in sys.argv[1:]: r = globals()[a](); cv2.imwrite(os.path.join(geo.CACHE, "thumbs_small.jpg"), r) if a == "thumbs" else None
