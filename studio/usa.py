"""National grids for US episodes: real terrain, people, roads, rivers, farmland and temperature.

Three regions (lower 48, Alaska, Hawaii), each on its own equal-area grid. build(name) returns a dict of arrays
and caches them, so episodes only pay for the downloads once.

Sources: Kontur Population 2023-11 (CC BY 4.0), ESA WorldCover 2021 (CC BY 4.0), Terrain Tiles, Natural Earth
(public domain), NOAA 1991-2020 US Climate Normals (public domain).
"""
import os, sys, io, tarfile, gzip, shutil, sqlite3
import numpy as np, requests, cv2, shapefile
from pyproj import Transformer
from shapely.geometry import shape
from rasterio.features import rasterize
from rasterio.transform import from_bounds
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo

KONTUR = "https://geodata-eu-central-1-kontur-public.s3.amazonaws.com/kontur_datasets/kontur_population_US_20231101.gpkg.gz"
NORMALS = ("https://noaa-normals-pds.s3.amazonaws.com/normals-monthly/1991-2020/archive/"
           "us-climate-normals_1991-2020_v1.0.1_monthly_temperature_by-variable_c20230403.tar.gz")
RAIN = NORMALS.replace("temperature", "precipitation").replace("c20230403", "c20230404")

# name: crs, bounds in metres (x0, y0, x1, y1), sim cell size, lat/lon box for downloads (w, s, e, n; multiples of 3)
REG = {
    "l48": dict(crs="EPSG:5070", b=(-2400000, 240000, 2300000, 3210000), cell=5000, ll=(-126, 24, -66, 51), z=7, ppd=200),
    "ak": dict(crs="EPSG:3338", b=(-1100000, 380000, 1500000, 2400000), cell=10000, ll=(-180, 51, -129, 72), z=6, ppd=60),
    "hi": dict(crs="EPSG:26904", b=(360000, 2080000, 960000, 2470000), cell=5000, ll=(-162, 18, -153, 24), z=8, ppd=200),
}


def fetch(url, name):
    p = os.path.join(geo.CACHE, name)
    if not os.path.exists(p):
        with requests.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(p + ".part", "wb") as f:
                shutil.copyfileobj(r.raw, f, 1 << 20)
        os.replace(p + ".part", p)
    return p


def people():
    """Every populated hexagon in the US: (n,2) web-mercator centres and head counts."""
    p = os.path.join(geo.CACHE, "us_people.npz")
    if not os.path.exists(p):
        g = fetch(KONTUR, "kontur_us.gpkg.gz"); q = g[:-3]
        if not os.path.exists(q):
            with gzip.open(g) as a, open(q, "wb") as b:
                shutil.copyfileobj(a, b, 1 << 22)
        c = sqlite3.connect(q); n = c.execute("select count(*) from population").fetchone()[0]
        X, P, i = np.empty((n, 2)), np.empty(n, np.float32), 0
        cur = c.execute("select geom,population from population")
        while rows := cur.fetchmany(200000):
            e = np.frombuffer(b"".join(r[0][8:40] for r in rows), "<f8").reshape(-1, 4); k = len(rows)
            X[i:i + k, 0], X[i:i + k, 1], P[i:i + k] = (e[:, 0] + e[:, 1]) / 2, (e[:, 2] + e[:, 3]) / 2, [r[1] for r in rows]
            i += k
        np.savez(p, X=X, P=P); os.remove(q)
    d = np.load(p)
    return d["X"], d["P"]


def grid_of(name, cell=None):
    r = REG[name]; x0, y0, x1, y1 = r["b"]; c = cell or r["cell"]
    return r["crs"], r["b"], (int(round((x1 - x0) / c)), int(round((y1 - y0) / c)))


def splat(name, cell, smooth=0.0):
    """People per cell on the region grid (bilinear splat, so nobody is lost between cells)."""
    crs, (x0, y0, x1, y1), (W, H) = grid_of(name, cell)
    X, P = people()
    x, y = Transformer.from_crs(3857, crs, always_xy=True).transform(X[:, 0], X[:, 1])
    fx, fy = (x - x0) / cell - .5, (y1 - y) / cell - .5
    ok = np.isfinite(fx) & np.isfinite(fy) & (fx > -1) & (fx < W) & (fy > -1) & (fy < H)
    fx, fy, p = fx[ok], fy[ok], P[ok]; ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int); u, v = fx - ix, fy - iy
    out = np.zeros((H + 2, W + 2), np.float64)
    for dx, dy, w in ((0, 0, (1 - u) * (1 - v)), (1, 0, u * (1 - v)), (0, 1, (1 - u) * v), (1, 1, u * v)):
        np.add.at(out, (iy + dy + 1, ix + dx + 1), p * w)
    out = out[1:-1, 1:-1].astype(np.float32)
    return cv2.GaussianBlur(out, (0, 0), smooth) if smooth else out


def states():
    """List of (postal, name, shapely geometry in lon/lat) for the 50 states (DC is merged into the list as 'DC')."""
    r = shapefile.Reader(geo.natural_earth("admin_1_states_provinces"), encoding="utf-8"); f = [a[0] for a in r.fields[1:]]; out = []
    for s in r.iterShapeRecords():
        d = dict(zip(f, s.record))
        if d["adm0_a3"] == "USA":
            out.append((d["postal"], d["name"], shape(s.shape.__geo_interface__)))
    return sorted(out, key=lambda t: t[1])


def project(geom, crs):
    import shapely
    t = Transformer.from_crs(4326, crs, always_xy=True)
    return shapely.transform(geom, lambda a: np.stack(t.transform(a[:, 0], a[:, 1]), 1))


def state_raster(name, cell=None):
    """uint8 raster: 0 = not US, otherwise 1 + index into states()."""
    crs, b, (W, H) = grid_of(name, cell)
    from shapely.geometry import box
    bb = box(*b); sh = []
    for i, (_, _, g) in enumerate(states()):
        lo = g.bounds
        if name == "l48" and (lo[1] > 50 or lo[0] < -130): continue
        if name == "ak" and lo[1] < 50: continue
        if name == "hi" and not (lo[0] < -154 and lo[3] < 30): continue
        if name == "ak":                                   # drop the few islands past the date line
            g = g.intersection(box(-180, 50, -120, 75))
        q = project(g, crs).intersection(bb)
        if not q.is_empty: sh.append((q, i + 1))
    return rasterize(sh, (H, W), transform=from_bounds(*b, W, H), fill=0, dtype="uint8", all_touched=cell is None)


def roads(name, cell=None):
    """Driving speed in km/h per cell (0 = no major road) and the projected road lines as (class, Nx2 array)."""
    crs, b, (W, H) = grid_of(name, cell); c = cell or REG[name]["cell"]
    t = Transformer.from_crs(4326, crs, always_xy=True)
    r = shapefile.Reader(geo.natural_earth("roads_north_america"), encoding="utf-8"); f = [a[0] for a in r.fields[1:]]
    sp = {"Interstate": 105, "Federal": 90, "State": 75, "Other": 60, "Closed": 0, "U/C": 0}
    w, s, e, n = REG[name]["ll"]; img = np.zeros((H, W), np.float32); lines = []
    for sr in r.iterShapeRecords():
        bx = sr.shape.bbox
        if bx[2] < w or bx[0] > e or bx[3] < s or bx[1] > n: continue
        d = dict(zip(f, sr.record)); v = sp.get(d.get("class"), 60)
        if d.get("type") and "Ferry" in str(d["type"]) or not v: continue
        pts = np.asarray(sr.shape.points); parts = list(sr.shape.parts) + [len(pts)]
        for a, z in zip(parts[:-1], parts[1:]):
            q = np.stack(t.transform(pts[a:z, 0], pts[a:z, 1]), 1)
            if not np.isfinite(q).all() or len(q) < 2: continue
            lines.append((d.get("class"), q.astype(np.float32)))
            m = np.zeros((H, W), np.uint8); px = np.round(((q - [b[0], b[3]]) / [c, -c] - .5) * 16).astype(np.int32)
            x0, y0 = np.maximum(px.min(0) // 16 - 1, 0); x1, y1 = np.minimum(px.max(0) // 16 + 2, [W, H])
            if x1 <= x0 or y1 <= y0: continue
            sub = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.polylines(sub, [px - [x0 * 16, y0 * 16]], False, 1, 1, cv2.LINE_8, 4)
            v_ = img[y0:y1, x0:x1]; v_[sub > 0] = np.maximum(v_[sub > 0], v)
    return img, lines


def rivers(name, cell=None, max_rank=6):
    """Mask of cells crossed by a major river (Natural Earth scalerank <= max_rank)."""
    crs, b, (W, H) = grid_of(name, cell); c = cell or REG[name]["cell"]
    t = Transformer.from_crs(4326, crs, always_xy=True); w, s, e, n = REG[name]["ll"]; img = np.zeros((H, W), np.uint8)
    r = shapefile.Reader(geo.natural_earth("rivers_lake_centerlines", kind="physical"), encoding="utf-8"); f = [a[0] for a in r.fields[1:]]
    for sr in r.iterShapeRecords():
        d = dict(zip(f, sr.record)); bx = sr.shape.bbox if len(sr.shape.points) else (0, 0, 0, 0)
        if (d.get("scalerank") or 0) > max_rank or bx[2] < w or bx[0] > e or bx[3] < s or bx[1] > n: continue
        pts = np.asarray(sr.shape.points); parts = list(sr.shape.parts) + [len(pts)]
        for a, z in zip(parts[:-1], parts[1:]):
            q = np.stack(t.transform(pts[a:z, 0], pts[a:z, 1]), 1)
            if np.isfinite(q).all() and len(q) > 1:
                cv2.polylines(img, [np.round(((q - [b[0], b[3]]) / [c, -c] - .5) * 16).astype(np.int32)], False, 1, 1, cv2.LINE_4, 4)
    return img


def temperature(name, elev):
    """Monthly mean temperature (12,h,w) in Celsius: NOAA station normals, lapse-corrected to the terrain."""
    from scipy.spatial import cKDTree
    p = os.path.join(geo.CACHE, "normals.npz")
    if not os.path.exists(p):
        import pandas as pd
        with tarfile.open(fetch(NORMALS, "normals.tar.gz")) as t:
            v = pd.read_csv(t.extractfile("mly-normal-allall.csv"), usecols=["GHCN_ID", "month", "MLY-TAVG-NORMAL"])
            inv = [(l[:11], float(l[12:20]), float(l[21:30]), float(l[31:37])) for l in t.extractfile("mly_inventory.txt").read().decode("latin1").splitlines()]
        v["t"] = pd.to_numeric(v["MLY-TAVG-NORMAL"], errors="coerce"); v = v[v.t > -200]
        T = v.pivot_table(index="GHCN_ID", columns="month", values="t").dropna()
        L = pd.DataFrame(inv, columns=["id", "lat", "lon", "el"]).drop_duplicates("id").set_index("id")
        j = T.join(L, how="inner"); j = j[j.el > -200]
        np.savez(p, T=((j[list(range(1, 13))].values - 32) / 1.8).astype(np.float32), ll=j[["lon", "lat"]].values, el=j.el.values)
    d = np.load(p); crs, b, (W, H) = grid_of(name); c = REG[name]["cell"]
    x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(d["ll"][:, 0], d["ll"][:, 1])
    k = np.isfinite(x) & (x > b[0] - 3e5) & (x < b[2] + 3e5) & (y > b[1] - 3e5) & (y < b[3] + 3e5)
    sea = d["T"][k] + 0.0060 * d["el"][k][:, None]                     # reduce to sea level at 6 C/km
    gx, gy = np.meshgrid(b[0] + (np.arange(W) + .5) * c, b[3] - (np.arange(H) + .5) * c)
    dist, idx = cKDTree(np.stack([x[k], y[k]], 1)).query(np.stack([gx.ravel(), gy.ravel()], 1), k=8)
    w = 1 / (dist + 8000) ** 2; w /= w.sum(1, keepdims=True)
    return ((sea[idx] * w[..., None]).sum(1).T.reshape(12, H, W) - 0.0060 * np.maximum(elev, 0)).astype(np.float32)


def rain(name):
    """Average rain and melted snow per month in mm, NOAA 1991-2020 normals, one grid per month."""
    from scipy.spatial import cKDTree
    p = os.path.join(geo.CACHE, "normals_rain.npz")
    if not os.path.exists(p):
        import pandas as pd
        with tarfile.open(fetch(RAIN, "normals_rain.tar.gz")) as t:
            v = pd.read_csv(t.extractfile("mly-prcp-normal-metric-30yr.csv"), usecols=["GHCN_ID", "month", "MLY-PRCP-NORMAL"])
            inv = [(l[:11], float(l[12:20]), float(l[21:30])) for l in t.extractfile("mly_inventory_30yr.txt").read().decode("latin1").splitlines()]
        v["r"] = pd.to_numeric(v["MLY-PRCP-NORMAL"], errors="coerce"); v = v[v.r >= 0]
        T = v.pivot_table(index="GHCN_ID", columns="month", values="r").dropna()
        j = T.join(pd.DataFrame(inv, columns=["id", "lat", "lon"]).drop_duplicates("id").set_index("id"), how="inner")
        np.savez(p, R=j[list(range(1, 13))].values.astype(np.float32), ll=j[["lon", "lat"]].values)
    d = np.load(p); crs, b, (W, H) = grid_of(name); c = REG[name]["cell"]
    x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(d["ll"][:, 0], d["ll"][:, 1])
    k = np.isfinite(x) & (x > b[0] - 3e5) & (x < b[2] + 3e5) & (y > b[1] - 3e5) & (y < b[3] + 3e5)
    gx, gy = np.meshgrid(b[0] + (np.arange(W) + .5) * c, b[3] - (np.arange(H) + .5) * c)
    dist, idx = cKDTree(np.stack([x[k], y[k]], 1)).query(np.stack([gx.ravel(), gy.ravel()], 1), k=6)
    w = 1 / (dist + 5000) ** 2; w /= w.sum(1, keepdims=True)
    return (d["R"][k][idx] * w[..., None]).sum(1).T.reshape(12, H, W).astype(np.float32)


def build(name):
    """All simulation layers for one region."""
    p = os.path.join(geo.CACHE, f"grid_{name}.npz")
    if os.path.exists(p):
        return dict(np.load(p))
    r = REG[name]; crs, b, (W, H) = grid_of(name); c = r["cell"]; ll = r["ll"]
    pop = splat(name, c); st = state_raster(name)
    dem, mb = geo.dem_merc(*ll, r["z"]); q = 4 if name != "hi" else 4
    fine = geo.warp(dem, "EPSG:3857", mb, crs, b, (W * q, H * q))
    gy, gx = np.gradient(fine, c / q)
    slope = cv2.resize(np.degrees(np.arctan(np.hypot(gx, gy))), (W, H), interpolation=cv2.INTER_AREA)
    elev = cv2.resize(fine, (W, H), interpolation=cv2.INTER_AREA)
    cov = geo.cover_latlon(*ll, r["ppd"])
    fr = {k: geo.warp((np.isin(cov, v)).astype(np.float32), "EPSG:4326", ll, crs, b, (W, H), "average") for k, v in
          dict(water=(80,), crop=(40,), grass=(30,), tree=(10,), built=(50,), snow=(70,)).items()}
    known = geo.warp((cov > 0).astype(np.float32), "EPSG:4326", ll, crs, b, (W, H), "average")
    fr["water"] = np.where(known < .5, 1, fr["water"])                 # no land-cover tile = open sea
    spd, _ = roads(name); riv = rivers(name)
    # Each cell belongs to the state where most of its people live (measured at 1/5 of the cell size), so border cities
    # such as Jersey City and Washington DC land in the right state. Then scale every state to its Census total.
    k = 5; fs = state_raster(name, c // k); fp = splat(name, c // k); n = fs.max() + 1
    best = np.zeros((H, W), np.float32)
    for i in range(1, n):
        q_ = np.where(fs == i, fp, 0).reshape(H, k, W, k).sum((1, 3)); m = q_ > best; best[m] = q_[m]; st[m] = i
    from census import POP
    for i, (code, _, _) in enumerate(states()):
        m = st == i + 1
        if m.any() and code in POP: pop[m] *= POP[code] / max(pop[m].sum(), 1)
    pop[st == 0] = 0
    g = dict(pop=pop, state=st, elev=elev, slope=slope, speed=spd, river=riv, temp=temperature(name, elev), **fr)
    np.savez(p, **g)
    return g


if __name__ == "__main__":
    for n in sys.argv[1:] or REG:
        g = build(n); s = g["state"] > 0
        print(n, g["pop"].shape, "people in states %.2fM of %.2fM" % (g["pop"][s].sum() / 1e6, g["pop"].sum() / 1e6),
              "slope max %.0f" % g["slope"].max(), "Jan mean %.1f Jul %.1f" % (g["temp"][0][s].mean(), g["temp"][6][s].mean()),
              "road cells", int((g["speed"] > 0).sum()), "river cells", int(g["river"].sum()), "crop %.0f%%" % (100 * g["crop"][s].mean()))
