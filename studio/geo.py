"""Real-Earth map data for Earth Unpaused.

Everything here is openly licensed and free for commercial video:
  satellite   ESA WorldCover Sentinel-2 composite 2021 (CC BY 4.0, contains modified Copernicus Sentinel data)
  land cover  ESA WorldCover 2021 v200 (CC BY 4.0)
  elevation   AWS Terrain Tiles / Mapzen Terrarium (public sources, see joerd attribution)
  population  Meta + CIESIN High Resolution Settlement Layer (CC BY 4.0)
  borders     Natural Earth (public domain)
"""
import os, io, math, hashlib, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests, cv2

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif,.vrt")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "5")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "1")
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from rasterio.warp import reproject

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get("EU_CACHE", os.path.join(ROOT, ".cache"))
os.makedirs(CACHE, exist_ok=True)
S2 = "https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021"
WC = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"
DEM = "https://elevation-tiles-prod.s3.amazonaws.com/terrarium"
HRSL = "https://dataforgood-fb-data.s3.amazonaws.com/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt"
NE = "https://naturalearth.s3.amazonaws.com"


def cached(name, fn):
    """np.save cache keyed by name."""
    p = os.path.join(CACHE, name + ".npy")
    if os.path.exists(p):
        return np.load(p)
    a = fn()
    np.save(p + ".tmp.npy", a)
    os.replace(p + ".tmp.npy", p)
    return a


def key(*a):
    return hashlib.md5(repr(a).encode()).hexdigest()[:10]


def _nsew(lat, lon):
    return f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}", f"{'E' if lon >= 0 else 'W'}{abs(lon):03d}"


def sat_latlon(w, s, e, n, ppd):
    """Sentinel-2 true colour mosaic on a plain lat/lon grid. Integer degree bounds. Returns uint16 (3,h,w)."""
    def build():
        out = np.zeros((3, (n - s) * ppd, (e - w) * ppd), np.uint16)
        def one(a):
            la, lo = a
            ns, ew = _nsew(la, lo)
            u = f"/vsicurl/{S2}/{ns}/ESA_WorldCover_10m_2021_v200_{ns}{ew}_S2RGBNIR.tif"
            try:
                with rasterio.open(u) as d:
                    return la, lo, d.read([1, 2, 3], out_shape=(3, ppd, ppd), resampling=Resampling.average)
            except rasterio.errors.RasterioIOError:
                return la, lo, None                      # open ocean: no tile exists
        jobs = [(la, lo) for la in range(s, n) for lo in range(w, e)]
        with ThreadPoolExecutor(28) as ex:
            for la, lo, a in ex.map(one, jobs):
                if a is not None:
                    y, x = (n - 1 - la) * ppd, (lo - w) * ppd
                    out[:, y:y + ppd, x:x + ppd] = a
        return out
    return cached(f"sat_{w}_{s}_{e}_{n}_{ppd}", build)


def cover_latlon(w, s, e, n, ppd):
    """Land cover classes (nearest sample) on a lat/lon grid. Bounds must be multiples of 3 degrees."""
    def build():
        out = np.zeros(((n - s) * ppd, (e - w) * ppd), np.uint8)
        def one(a):
            la, lo = a
            ns, ew = _nsew(la, lo)
            u = f"/vsicurl/{WC}/ESA_WorldCover_10m_2021_v200_{ns}{ew}_Map.tif"
            try:
                with rasterio.open(u) as d:
                    return la, lo, d.read(1, out_shape=(3 * ppd, 3 * ppd), resampling=Resampling.nearest)
            except rasterio.errors.RasterioIOError:
                return la, lo, None
        jobs = [(la, lo) for la in range(s, n, 3) for lo in range(w, e, 3)]
        with ThreadPoolExecutor(20) as ex:
            for la, lo, a in ex.map(one, jobs):
                if a is not None:
                    y, x = (n - 3 - la) * ppd, (lo - w) * ppd
                    out[y:y + 3 * ppd, x:x + 3 * ppd] = a
        return out
    return cached(f"cover_{w}_{s}_{e}_{n}_{ppd}", build)


def pop_latlon(w, s, e, n, ppd):
    """People per output pixel (sum) from the High Resolution Settlement Layer, on a lat/lon grid."""
    def build():
        out = np.zeros(((n - s) * ppd, (e - w) * ppd), np.float32)
        def one(a):
            la, lo = a
            try:
                with rasterio.Env(CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.vrt"):
                    with rasterio.open("/vsicurl/" + HRSL) as d:
                        win = rasterio.windows.from_bounds(lo, la, lo + 1, la + 1, d.transform)
                        k = 3600 // ppd                       # source is 1 arc-second
                        # read at a 1/4 overview at most, then sum blocks: keeps totals right without full-res reads
                        q = max(1, min(4, k)); m = ppd * (k // q)
                        a = d.read(1, window=win, out_shape=(m, m), resampling=Resampling.average, boundless=True, fill_value=0, masked=True)
                        a = np.nan_to_num(np.ma.filled(a.astype(np.float32), 0)); a[a < 0] = 0
                        b = m // ppd
                        return la, lo, a.reshape(ppd, b, ppd, b).mean((1, 3)) * (3600 / ppd) ** 2
            except rasterio.errors.RasterioIOError:
                return la, lo, None
        jobs = [(la, lo) for la in range(s, n) for lo in range(w, e)]
        with ThreadPoolExecutor(24) as ex:
            for la, lo, a in ex.map(one, jobs):
                if a is not None:
                    y, x = (n - 1 - la) * ppd, (lo - w) * ppd
                    out[y:y + ppd, x:x + ppd] = a
        return out
    return cached(f"pop_{w}_{s}_{e}_{n}_{ppd}", build)


def dem_merc(w, s, e, n, z):
    """Elevation in metres (bathymetry included) from Terrarium tiles, Web Mercator. Returns array and mercator bounds."""
    def tx(lon): return (lon + 180) / 360 * 2 ** z
    def ty(lat): return (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2 ** z
    x0, x1, y0, y1 = int(tx(w)), int(tx(e - 1e-9)), int(ty(n)), int(ty(s + 1e-9))
    def build():
        out = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
        ses = requests.Session()
        def one(a):
            x, y = a
            for _ in range(4):
                try:
                    r = ses.get(f"{DEM}/{z}/{x % 2 ** z}/{y}.png", timeout=20)
                    if r.status_code == 200:
                        im = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)[:, :, ::-1].astype(np.float32)
                        return x, y, im[:, :, 0] * 256 + im[:, :, 1] + im[:, :, 2] / 256 - 32768
                except requests.RequestException:
                    pass
            return x, y, np.zeros((256, 256), np.float32)
        with ThreadPoolExecutor(24) as ex:
            for x, y, a in ex.map(one, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]):
                out[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = a
        return out
    a = cached(f"dem_{z}_{x0}_{x1}_{y0}_{y1}", build)
    R = 20037508.342789244; t = 2 * R / 2 ** z
    return a, (-R + x0 * t, R - (y1 + 1) * t, -R + (x1 + 1) * t, R - y0 * t)


def warp(a, src_crs, src_bounds, dst_crs, dst_bounds, dst_wh, how="bilinear"):
    """Reproject an array (h,w) or (c,h,w) between coordinate systems."""
    W, H = dst_wh
    b = a if a.ndim == 3 else a[None]
    out = np.zeros((b.shape[0], H, W), np.float32)
    st, dt = from_bounds(*src_bounds, b.shape[2], b.shape[1]), from_bounds(*dst_bounds, W, H)
    for i in range(b.shape[0]):
        reproject(b[i].astype(np.float32), out[i], src_transform=st, src_crs=src_crs, dst_transform=dt, dst_crs=dst_crs,
                  resampling=getattr(Resampling, how), num_threads=4)
    return out if a.ndim == 3 else out[0]


def natural_earth(layer, scale="10m", kind="cultural"):
    """Path to a Natural Earth shapefile (downloaded once)."""
    n = f"ne_{scale}_{layer}"
    d = os.path.join(CACHE, "ne", n)
    if not os.path.exists(os.path.join(d, n + ".shp")):
        os.makedirs(d, exist_ok=True)
        r = requests.get(f"{NE}/{scale}_{kind}/{n}.zip", timeout=60); r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
            for m in zf.namelist():                       # flat, known extensions only
                b = os.path.basename(m)
                if b.startswith(n) and b.rsplit(".", 1)[-1] in ("shp", "dbf", "shx", "prj", "cpg"):
                    open(os.path.join(d, b), "wb").write(zf.read(m))
    return os.path.join(d, n + ".shp")
