"""The detailed runs shown on screen: 5 km cells, every step saved so the renderer can play them back."""
import sys, os, json, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, outbreak as o
from pyproj import Transformer
import shapefile

code = lambda a: np.clip(np.rint(40 * np.log10(np.maximum(a, 0) + 1)), 0, 255).astype(np.uint8)      # 10^(v/40)-1 people per cell
decode = lambda v: 10 ** (np.asarray(v, np.float32) / 40) - 1


def places():
    """US cities from Natural Earth: name, state, lon, lat, metro population."""
    r = shapefile.Reader(o.geo.natural_earth("populated_places"), encoding="utf-8"); f = [a[0] for a in r.fields[1:]]; out = []
    for s in r.iterRecords():
        d = dict(zip(f, s))
        if d["ADM0_A3"] == "USA": out.append((d["NAME"], d["ADM1NAME"], float(d["LONGITUDE"]), float(d["LATITUDE"]), int(d["POP_MAX"])))
    return sorted(out, key=lambda t: -t[4])


def record(tag, start, doy0, seed, days=365, par=None, coarse=1):
    w = o.World(coarse, par); R = w.R; times, buf = [], [[] for _ in R]; tm = time.time()
    P = places(); loc = []
    for nme, stn, lo, la, pop in P:
        k = 1 if la > 50 else 2 if lo < -150 else 0; r = R[k]; x, y = Transformer.from_crs(4326, r["crs"], always_xy=True).transform(lo, la)
        cx, cy = int((x - r["b"][0]) // r["cell"]), int((r["b"][3] - y) // r["cell"]); q = max(1, int(round(12000 / r["cell"]))); H, W = r["pop"].shape
        loc.append((k, slice(max(0, cy - q), min(H, cy + q + 1)), slice(max(0, cx - q), min(W, cx + q + 1))) if 0 <= cx < W and 0 <= cy < H else None)
    c0 = np.array([R[l[0]]["pop"][l[1], l[2]].sum() if l else 0 for l in loc]); city = []

    def hook(t, S, E, Z, D, F, A):
        if t < 60 or (t < 120 and abs(t * 2 - round(t * 2)) < 1e-6) or abs(t - round(t)) < 1e-6:
            times.append(t)
            for i in range(3): buf[i].append(np.stack([code(S[i]), code(Z[i] + E[i])]))
        if abs(t - round(t)) < 1e-6:
            city.append([(S[l[0]][l[1], l[2]].sum(), Z[l[0]][l[1], l[2]].sum()) if l else (0, 0) for l in loc])
    L = w.run(seed=seed, start=start, doy0=doy0, days=days, hook=hook, quiet=False, coast=1e9)
    d = os.path.join(o.geo.CACHE, f"hero_{tag}"); os.makedirs(d, exist_ok=True)
    np.save(f"{d}/t.npy", np.array(times))
    for i, r in enumerate(R): np.save(f"{d}/{r['name']}.npy", np.stack(buf[i]))
    for k in ("S", "Z", "D"): L[k] = [a.astype(np.float32) for a in L[k]]
    L["cities"] = P; L["city0"] = c0; L["city"] = np.array(city, np.float32); L["states"] = [(a, b) for a, b, _ in w.states]; L["par"] = w.par
    pickle.dump(L, open(f"{d}/log.pkl", "wb")); print(tag, "frames", len(times), "%.0fs" % (time.time() - tm), "alive end %.1fM" % (L["alive"][-1] / 1e6))


if __name__ == "__main__":
    tag, start, doy, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    record(tag, None if start == "random" else start, doy, seed, par=json.loads(sys.argv[5]) if len(sys.argv) > 5 else None)
