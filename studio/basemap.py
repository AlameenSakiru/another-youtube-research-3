"""Bakes the on-screen maps once: graded satellite colour, elevation, people-lights, state ids and border lines.

build("l48" | "ak" | "hi") makes the full map of a region; patch(name, lon, lat, width_km) makes a high-detail close-up.
"""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rasterio.features import rasterize
from rasterio.transform import from_bounds
import geo, usa
from pyproj import Transformer

# extent in the region's own projection (metres), metres per pixel, download box (w, s, e, n), satellite px/deg, elevation zoom
REG = dict(l48=((-2950000, 0, 2850000, 3400000), 1000, (-134, 18, -58, 54), 80, 7),
           ak=((-1300000, 220000, 1700000, 2520000), 1000, (-180, 50, -126, 72), 40, 6),
           hi=((330000, 2060000, 990000, 2490000), 200, (-162, 18, -153, 23), 400, 9))


def grade(rgb):
    """Sentinel reflectance -> dark, slightly cool night grade that keeps terrain colour."""
    a = np.clip(rgb.astype(np.float32) / 10000.0, 0, 1); a = np.clip(a * 3.0, 0, 1.4) ** .85; g = a.mean(-1, keepdims=True)
    a = g + (a - g) * .85; a *= np.array([.92, .98, 1.08], np.float32); return np.clip(a, 0, 1)


def hillshade(z, cell, exag=9.0, az=315, alt=42):
    gy, gx = np.gradient(cv2.GaussianBlur(z, (0, 0), .8), cell); gx, gy = gx * exag, gy * exag
    n = np.sqrt(gx * gx + gy * gy + 1); a, h = np.radians(360 - az + 90), np.radians(alt)
    return np.clip((np.sin(h) + np.cos(h) * (-gx * np.cos(a) + gy * np.sin(a))) / n, 0, 1)


def lights(crs, ext, px, W, H, blur=.75, top=3.75, lo=.35):
    """People as light: every populated hexagon splatted onto the map, log scaled. Density is per square km so all zooms match."""
    X, P = usa.people(); x, y = Transformer.from_crs(3857, crs, always_xy=True).transform(X[:, 0], X[:, 1])
    fx, fy = (x - ext[0]) / px - .5, (ext[3] - y) / px - .5; ok = np.isfinite(fx) & np.isfinite(fy) & (fx > 0) & (fx < W - 2) & (fy > 0) & (fy < H - 2)
    fx, fy, p = fx[ok], fy[ok], P[ok]; ix, iy = fx.astype(int), fy.astype(int); u, v = fx - ix, fy - iy; L = np.zeros((H, W), np.float64)
    for dx, dy, w in ((0, 0, (1 - u) * (1 - v)), (1, 0, u * (1 - v)), (0, 1, (1 - u) * v), (1, 1, u * v)): np.add.at(L, (iy + dy, ix + dx), p * w)
    L = cv2.GaussianBlur(L.astype(np.float32), (0, 0), max(blur, 420 / px)) * (1000 / px) ** 2; return L, np.clip((np.log10(L + 1) - lo) / top, 0, 1)


def build(region="l48"):
    EXT, PX, ll, ppd, zz = REG[region]; crs = usa.REG[region]["crs"]; d = os.path.join(geo.CACHE, "base_" + region); f = os.path.join(d, "ok")
    if os.path.exists(f): return d
    os.makedirs(d, exist_ok=True); W, H = (EXT[2] - EXT[0]) // PX, (EXT[3] - EXT[1]) // PX
    sat = geo.sat_latlon(*ll, ppd); c = geo.warp(sat, "EPSG:4326", ll, crs, EXT, (W, H), "bilinear").transpose(1, 2, 0)
    dem, mb = geo.dem_merc(*ll, zz); z = geo.warp(dem, "EPSG:3857", mb, crs, EXT, (W, H), "bilinear")
    has = cv2.GaussianBlur((c.sum(-1) > 60).astype(np.float32), (0, 0), 1.0); land = has * (cv2.GaussianBlur((z > -8).astype(np.float32), (0, 0), 1.0) > .3)
    q = c.astype(np.float32); wet = ((q[..., 2] > q[..., 0] * 1.3) & (usa_states_fine(W, H, region) == 0)).astype(np.float32)      # shallow sea next to land comes in square tiles: treat it as sea
    land = land * (1 - cv2.GaussianBlur(cv2.morphologyEx(wet, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)), (0, 0), .8))
    sh = hillshade(z, PX, 9.0 if PX == 1000 else 2.6); col = grade(c); lum = .20 + 1.05 * sh
    # water: deep blue-black with a hint of the real sea floor
    depth = np.clip(-z / 5200, 0, 1)[..., None]; bath = hillshade(np.minimum(z, 0), PX, 5.0)[..., None]
    sea = (np.array([.030, .058, .092]) * (1 - depth) + np.array([.008, .016, .032]) * depth) * (.55 + .75 * bath)
    a = np.clip(land, 0, 1)[..., None]; img = sea * (1 - a) + (col * lum[..., None]) * a
    # everything outside the US sits back
    st = usa_states_fine(W, H, region); us = cv2.GaussianBlur((st > 0).astype(np.float32), (0, 0), 1.2)[..., None]
    grey = img.mean(-1, keepdims=True); img = img * us + (grey * .5 + img * .5) * .42 * (1 - us) * a + sea * (1 - us) * (1 - a) * 1.0 + 0 * img
    img = np.clip(img, 0, 1) ** (1 / 1.12)
    cv2.imwrite(f"{d}/color.png", (img[..., ::-1] * 255 + np.random.default_rng(0).random(img.shape) - .5).clip(0, 255).astype(np.uint8))
    np.save(f"{d}/elev.npy", z.astype(np.float32)); cv2.imwrite(f"{d}/state.png", usa_states_fine(W, H, region, True))
    L, l = lights(crs, EXT, PX, W, H); L[st == 0] = 0; l[st == 0] = 0; np.save(f"{d}/people.npy", L); cv2.imwrite(f"{d}/lights.png", (l * 65535).astype(np.uint16))
    # border lines, 2x supersampled, stopping at the Great Lakes
    b2 = np.zeros((H * 2, W * 2), np.uint8)
    for g in shapes("admin_1_states_provinces_lakes", region):
        q = usa.project(g, crs)
        for poly in (q.geoms if q.geom_type == "MultiPolygon" else [q]):
            a = np.asarray(poly.exterior.coords); px = np.round(((a - [EXT[0], EXT[3]]) / [PX, -PX] * 2 - .5) * 16).astype(np.int32)
            cv2.polylines(b2, [px], True, 255, 2, cv2.LINE_AA, 4)
    cv2.imwrite(f"{d}/border.png", cv2.resize(b2, (W, H), interpolation=cv2.INTER_AREA)); open(f, "w").write("1"); return d


def _in(region, b):
    """Which region a lon/lat bounding box belongs to."""
    return dict(ak=b[1] > 50, hi=b[0] < -154 and b[3] < 30, l48=b[1] <= 50 and b[0] >= -130)[region]


def shapes(layer, region="l48"):
    import shapefile
    from shapely.geometry import shape
    r = shapefile.Reader(geo.natural_earth(layer), encoding="utf-8"); f = [a[0] for a in r.fields[1:]]
    for s in r.iterShapeRecords():
        g = shape(s.shape.__geo_interface__)
        if dict(zip(f, s.record))["adm0_a3"] == "USA" and _in(region, g.bounds): yield g if region != "ak" else g.intersection(__import__("shapely").box(-180, 50, -120, 75))


def usa_states_fine(W, H, region="l48", cut_lakes=False):
    """State id (1..51) for every pixel. cut_lakes: leave the Great Lakes out, so an outlined state has the shape people know."""
    import shapely, shapefile
    sh = [(usa.project(g if region != "ak" else g.intersection(shapely.box(-180, 50, -120, 75)), usa.REG[region]["crs"]), i + 1) for i, (_, _, g) in enumerate(usa.states()) if _in(region, g.bounds)]
    a = rasterize(sh, (H, W), transform=from_bounds(*REG[region][0], W, H), fill=0, dtype="uint8")
    if cut_lakes and region == "l48":
        r = shapefile.Reader(geo.natural_earth("lakes", kind="physical")); big = ("Lake Superior", "Lake Michigan", "Lake Huron", "Lake Erie", "Lake Ontario", "Lake Saint Clair", "Lake St. Clair")
        L = [(usa.project(shapely.make_valid(shapely.geometry.shape(q.shape.__geo_interface__)), usa.REG[region]["crs"]), 1) for q in r.shapeRecords() if str(q.record.as_dict().get("name")) in big]
        a[rasterize(L, (H, W), transform=from_bounds(*REG[region][0], W, H), fill=0, dtype="uint8") > 0] = 0
    return a


def sea(raw, img, ext, W, H, region="l48", tone=(.026, .058, .098)):
    """Open ocean has no satellite tiles: fade coastal water into one even sea colour instead of square edges."""
    import shapely
    ok = (raw.reshape(H, W, -1).max(-1) > 4).astype(np.uint8); ok = cv2.morphologyEx(ok, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); box = shapely.box(*ext)
    sh = [(q, 1) for q in (usa.project(g, usa.REG[region]["crs"]).intersection(box.buffer(5000)) for _, _, g in usa.states() if _in(region, g.bounds)) if not q.is_empty]
    land = rasterize(sh, (H, W), transform=from_bounds(*ext, W, H), fill=0, dtype="uint8") if sh else np.zeros((H, W), np.uint8); r = max(3, int(900 / ((ext[2] - ext[0]) / W)))
    if land.min() == 1 and ok.min() == 1: return img
    land = cv2.dilate(land, np.ones((r, r), np.uint8)) * ok; pad = cv2.copyMakeBorder(ok, 1, 1, 1, 1, cv2.BORDER_REPLICATE); far = cv2.distanceTransform(pad, cv2.DIST_L2, 5)[1:-1, 1:-1] / (W * .11); a = np.clip(far, 0, 1); a = a * a * (3 - 2 * a)
    lum = img.mean(-1); a = np.maximum(a, cv2.GaussianBlur(land.astype(np.float32), (0, 0), max(2, r / 2))); a = np.where(ok > 0, a, 0)[..., None]; return img * a + np.array(tone, np.float32) * (1 - a)


def patch(name, lon, lat, km, asp=16 / 9, px_w=2600, region="l48"):
    """Close-up at up to 10 m satellite detail, saved as .cache/patch_<name> for Stage.frame(patch=name)."""
    d = os.path.join(geo.CACHE, "patch_" + name)
    if os.path.exists(f"{d}/ext.npy"): return d
    os.makedirs(d, exist_ok=True); crs = usa.REG[region]["crs"]; x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(lon, lat)
    w, h = km * 1000, km * 1000 / asp; ext = (x - w / 2, y - h / 2, x + w / 2, y + h / 2); W, H = px_w, int(px_w / asp); px = w / W
    inv = Transformer.from_crs(crs, 4326, always_xy=True); xs, ys = np.meshgrid(np.linspace(ext[0], ext[2], 9), np.linspace(ext[1], ext[3], 9)); lo, la = inv.transform(xs, ys)
    ll = (int(np.floor(lo.min())), int(np.floor(la.min())), int(np.ceil(lo.max())), int(np.ceil(la.max()))); ppd = int(min(6000, max(200, 111000 / px)))
    sat = geo.sat_latlon(*ll, ppd); c = geo.warp(sat, "EPSG:4326", ll, crs, ext, (W, H), "bilinear").transpose(1, 2, 0); del sat
    zz = int(np.clip(np.round(np.log2(156543 * np.cos(np.radians(lat)) / max(px, 30))), 7, 12)); dem, mb = geo.dem_merc(lo.min() - .02, la.min() - .02, lo.max() + .02, la.max() + .02, zz)
    z = geo.warp(dem, "EPSG:3857", mb, crs, ext, (W, H), "bilinear"); img = np.clip(grade(c) * (.24 + 1.0 * hillshade(z, px, float(np.interp(px, [20, 200, 1000], [1.6, 3.5, 9]))))[..., None], 0, 1) ** (1 / 1.12)
    img = sea(c, img, ext, W, H, region); _, l = lights(crs, ext, px, W, H); cv2.imwrite(f"{d}/color.png", (img[..., ::-1] * 255).astype(np.uint8)); cv2.imwrite(f"{d}/lights.png", (l * 255).astype(np.uint8)); np.save(f"{d}/ext.npy", np.array(ext) / 1000); return d


if __name__ == "__main__":
    for r in sys.argv[1:] or REG: print(r, build(r))
