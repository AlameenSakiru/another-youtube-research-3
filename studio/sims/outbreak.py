"""Episode 1: a zombie outbreak on the real map of the United States.

Rules (each one is explained on screen in the video):
  1. A bitten person turns after about a day.
  2. Zombies walk. People drive real roads and, until the airports close, fly.
  3. Zombies stay where there are people to bite. When a place runs out of people, they wander.
  4. People learn. Defence grows after the alarm; a few zombies among many prepared people get stopped, a horde does not.
  5. Mountains, open water and big rivers block walkers. Bridges do not.
  6. Below freezing, zombies stop moving. They thaw. Warm weather rots them.
  7. If a tenth of the country falls, deliveries stop. Thirty days later food only comes from farms, ranches
     and the coast, until zombies drop below 1 for every 100 survivors and the roads reopen.
Small numbers are rounded at random to whole people, so there is never a "0.01 zombie" leaking across the map.
"""
import os, sys, math, json
import numpy as np, cv2
from numba import njit
from scipy import sparse
from scipy.sparse.csgraph import dijkstra
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import usa, geo
from pyproj import Transformer

DT = 0.25                                                   # days per step
P = dict(beta=2.3, kill0=0.25, kill1=3.0, horde=3.5, crowd=40.0, turn=1.0, learn=45.0, alarm=5000.0, shelter=0.45,
         walk=34.0, rot=1 / 95.0, clear=0.055, fly=0.0073, ground=20000.0, drive=0.035, flee=0.30, collapse=0.10, larder=30.0, starve=0.012)
# "major" airports by real-world role; weight = rough share of national departures (public FAA enplanement ranks), used only as a weight
AIR = [("Atlanta", -84.43, 33.64, 5.1), ("Dallas", -97.04, 32.90, 4.6), ("Denver", -104.67, 39.86, 4.2), ("Chicago", -87.90, 41.98, 4.9),
       ("Los Angeles", -118.41, 33.94, 4.8), ("New York", -73.78, 40.64, 6.6), ("Orlando", -81.31, 28.43, 3.0), ("Las Vegas", -115.15, 36.08, 3.1),
       ("Miami", -80.29, 25.80, 4.4), ("Charlotte", -80.94, 35.21, 3.0), ("Seattle", -122.31, 47.45, 2.8), ("Phoenix", -112.01, 33.43, 2.7),
       ("San Francisco", -122.38, 37.62, 4.0), ("Houston", -95.34, 29.98, 3.4), ("Boston", -71.01, 42.36, 2.3), ("Minneapolis", -93.22, 44.88, 2.0),
       ("Detroit", -83.35, 42.21, 1.8), ("Philadelphia", -75.24, 39.87, 1.7), ("Washington", -77.04, 38.85, 3.9), ("Salt Lake City", -111.98, 40.79, 1.5),
       ("San Diego", -117.19, 32.73, 1.4), ("Tampa", -82.53, 27.98, 1.4), ("Nashville", -86.68, 36.12, 1.4), ("Austin", -97.67, 30.19, 1.3),
       ("Honolulu", -157.92, 21.32, 1.2), ("Portland", -122.60, 45.59, 1.0), ("St. Louis", -90.37, 38.75, 0.9), ("New Orleans", -90.26, 29.99, 0.8),
       ("Raleigh", -78.79, 35.88, 0.9), ("San Antonio", -98.47, 29.53, 0.6), ("Kansas City", -94.71, 39.30, 0.7), ("Cleveland", -81.85, 41.41, 0.6),
       ("Pittsburgh", -80.23, 40.49, 0.6), ("Indianapolis", -86.29, 39.72, 0.6), ("Columbus", -82.89, 40.00, 0.5), ("Cincinnati", -84.67, 39.05, 0.5),
       ("Kahului", -156.43, 20.90, 0.4), ("Jacksonville", -81.69, 30.49, 0.4), ("Milwaukee", -87.90, 42.95, 0.3), ("Omaha", -95.89, 41.30, 0.3),
       ("Albuquerque", -106.61, 35.04, 0.3), ("Memphis", -89.98, 35.04, 0.3), ("Anchorage", -150.00, 61.17, 0.3), ("Oklahoma City", -97.60, 35.39, 0.25),
       ("Boise", -116.22, 43.56, 0.27), ("Buffalo", -78.73, 42.94, 0.26), ("Richmond", -77.32, 37.51, 0.26), ("Louisville", -85.74, 38.17, 0.25),
       ("Spokane", -117.53, 47.62, 0.22), ("Tulsa", -95.89, 36.20, 0.17), ("El Paso", -106.38, 31.81, 0.21), ("Tucson", -110.94, 32.12, 0.2),
       ("Birmingham", -86.75, 33.56, 0.15), ("Des Moines", -93.66, 41.53, 0.16), ("Kona", -156.05, 19.74, 0.2), ("Lihue", -159.34, 21.98, 0.17),
       ("Little Rock", -92.22, 34.73, 0.11), ("Portland ME", -70.31, 43.65, 0.12), ("Burlington", -73.15, 44.47, 0.07), ("Sioux Falls", -96.74, 43.58, 0.06),
       ("Billings", -108.54, 45.81, 0.05), ("Fargo", -96.82, 46.92, 0.05), ("Fairbanks", -147.86, 64.82, 0.05), ("Bozeman", -111.15, 45.78, 0.12),
       ("Rapid City", -103.06, 44.05, 0.04), ("Bismarck", -100.75, 46.77, 0.03), ("Jackson", -110.74, 43.61, 0.05), ("Charleston WV", -81.59, 38.37, 0.02)]


def load(coarse=2):
    """Simulation grids for the three regions. coarse=1: 5 km cells for the lower 48; coarse=2: 10 km."""
    out = []
    for name in ("l48", "ak", "hi"):
        g = usa.build(name); c = usa.REG[name]["cell"]; k = coarse if name == "l48" else 1
        H, W = g["pop"].shape; H, W = H // k * k, W // k * k
        r = lambda a, f: f(a[:H, :W].reshape(H // k, k, W // k, k), (1, 3))
        crs, b, _ = usa.grid_of(name); c *= k; km2 = (c / 1000) ** 2
        pop = r(g["pop"], np.sum); st5 = g["state"][:H, :W]
        # state of the coarse cell: where most people live, else the most common
        S = usa.states(); st = np.zeros_like(pop, np.uint8); best = np.zeros(pop.shape, np.float32)
        for i in np.unique(st5):
            if i:
                m = (st5 == i); q = r(np.where(m, g["pop"][:H, :W] + 1e-3, 0), np.sum); w = q > best; st[w] = i; best[w] = q[w]
        water = r(g["water"], np.mean); slope = r(g["slope"], np.mean); spd = r(g["speed"], np.max); riv = r(g["river"], np.max)
        temp = np.stack([r(t, np.mean) for t in g["temp"]]).astype(np.float32)
        land = st > 0
        perm = np.clip(1 - water, 0, 1) * np.exp(-(slope / 11.0) ** 2) * np.where(water > .72, 0, 1)
        perm = np.where((riv > 0) & (spd == 0), .06, perm); perm = np.where(spd >= 75, np.maximum(perm, .45 * (water < .9)), perm)
        food = (r(g["crop"], np.mean) * 330 + r(g["grass"], np.mean) * 12 + r(g["tree"], np.mean) * 1.0) * km2     # people fed per cell
        coast = land & (((water > .03) & (water < .97)))
        food = np.where(coast, food + 60 * c / 1000, food)
        out.append(dict(name=name, b=b, crs=crs, cell=c, km2=km2, pop=pop.astype(np.float64), state=st, land=land, water=water, slope=slope,
                        perm=(perm * land).astype(np.float32), speed=spd, temp=temp, food=(food * land).astype(np.float32), river=riv))
    return out


def travel(R, block_km=40, hours=7.0):
    """Drive times between 40 km blocks along the real road network, turned into a gravity model of who drives where."""
    p = os.path.join(geo.CACHE, f"travel_{R['name']}_{R['cell']}.npz"); c = R["cell"]; H, W = R["pop"].shape; k = max(1, int(block_km * 1000 // c))
    by, bx = np.arange(H) // k, np.arange(W) // k; nb = bx.max() + 1; bid = (by[:, None] * nb + bx[None]).astype(np.int32); n = bid.max() + 1
    if not os.path.exists(p):
        v = np.where(R["speed"] > 0, R["speed"], 28 * np.exp(-(R["slope"] / 9.0) ** 2) * (R["water"] < .5) + 1e-3).astype(np.float64)
        v = np.where(R["land"], v, np.where((R["speed"] > 0) & (R["water"] < .98), 30, 0)); idx = np.arange(H * W).reshape(H, W); I, J, T = [], [], []
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            a = (slice(0, H - dy), slice(max(0, -dx), W - max(0, dx))); b = (slice(dy, H), slice(max(0, dx), W + min(0, dx)))
            d = c / 1000 * math.hypot(dx, dy); m = (v[a] > 1) & (v[b] > 1)
            I.append(idx[a][m]); J.append(idx[b][m]); T.append(d / 2 * (1 / v[a][m] + 1 / v[b][m]))
        I, J, T = map(np.concatenate, (I, J, T)); G = sparse.coo_matrix((np.r_[T, T], (np.r_[I, J], np.r_[J, I])), (H * W, H * W)).tocsr()
        score = R["pop"] + (R["speed"] > 0) * 1.0; act = []; cen = []
        for q in np.unique(bid[R["land"]]):
            m = np.flatnonzero(bid.ravel() == q); m = m[R["land"].ravel()[m] & (v.ravel()[m] > 1)]
            if len(m): act.append(q); cen.append(m[np.argmax(score.ravel()[m])])
        act, cen = np.array(act), np.array(cen); rows, cols, hrs = [], [], []
        for s in range(0, len(cen), 64):
            D = dijkstra(G, indices=cen[s:s + 64], limit=hours)[:, cen]; i, j = np.nonzero(np.isfinite(D) & (D > 0))
            rows.append(act[i + s]); cols.append(act[j]); hrs.append(D[i, j])
        np.savez(p, i=np.concatenate(rows), j=np.concatenate(cols), h=np.concatenate(hrs).astype(np.float32))
    d = np.load(p); bp = np.bincount(bid.ravel(), R["pop"].ravel(), n); la = np.bincount(bid.ravel(), R["land"].ravel(), n)
    w1 = (bp[d["j"]] + 50) ** .8 * np.exp(-d["h"] / 1.6); w2 = (bp[d["j"]] + 2000) ** .35 * np.sqrt(la[d["j"]] + .1) * np.exp(-d["h"] / 2.6)
    w1, w2 = [w / np.bincount(d["i"], w, n)[d["i"]] for w in (w1, w2)]; keep = (w1 > 1.2e-3) | (w2 > 1.2e-3); i, j = d["i"][keep], d["j"][keep]
    o = np.lexsort((j, i)); i, j = i[o], j[o]; ptr = np.r_[0, np.cumsum(np.bincount(i, minlength=n))].astype(np.int64)
    M = [w[keep][o] for w in (w1, w2)]; M = (ptr, j.astype(np.int32)) + tuple((w / np.bincount(i, w, n)[i]).astype(np.float32) for w in M)
    road = np.bincount(bid.ravel(), (R["speed"].ravel() >= 75) * (c / 5000.0), n)
    return bid, n, M, road


@njit(cache=True, fastmath=True)
def rs(x):
    """Whole people only: small amounts are rounded up or down at random so the average stays right."""
    return math.floor(x + np.random.random()) if x < 50.0 else x


@njit(cache=True)
def seed_rng(s):
    np.random.seed(s)


@njit(cache=True, fastmath=True)
def step(S, E, Z, D, K, F, perm, land, seen, A, beta, kill, horde, Kc, turn, shelter, Dw, rot, clear, dt, dx2):
    """Bites, kills, turning, rotting, then walking. F is the cell activity 0..1 from temperature, seen marks touched cells."""
    H, W = S.shape
    pt = 1 - math.exp(-dt / turn)
    tot = np.zeros(3)
    for y in range(H):
        for x in range(W):
            z = Z[y, x]; e = E[y, x]
            if z <= 0 and e <= 0: continue
            s = S[y, x]; f = F[y, x]; c = s / (s + Kc)
            bites = 0.0; kills = 0.0; gone = 0.0
            if z > 0:
                if s > 0 and f > 0:
                    bites = min(s, rs(s * (1 - math.exp(-beta * f * c * (1 - shelter * A) * z * dt / s))))
                k = (kill * c * s / (s + horde * z)) * f + clear * (1 - f) * s / (s + Kc * .25) * (0.25 + 0.75 * A)
                kills = min(z, rs(z * (1 - math.exp(-k * dt))))
                gone = min(z - kills, rs(z * (1 - math.exp(-rot[y, x] * dt))))
            t = min(e, rs(e * pt)) if e > 0 else 0.0
            S[y, x] = s - bites; E[y, x] = e + bites - t; Z[y, x] = z + t - kills - gone; D[y, x] += t; K[y, x] += kills + gone
            tot[0] += bites; tot[1] += kills; tot[2] += t
    # walking: hungry zombies move, fed ones stay; they lean towards neighbours that still have people
    M = np.zeros((H, W)); sub = int(math.ceil(Dw * dt / dx2 / 0.17))
    for _ in range(sub):
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                z = Z[y, x]
                if z <= 0: continue
                f = F[y, x]
                if f <= 0 or not land[y, x]: continue
                s = S[y, x]; m = Dw * f * (1 - 0.8 * s / (s + 3 * Kc)) * dt / dx2 / sub; p0 = perm[y, x]; out = 0.0
                for q in range(4):
                    yy = y + (q == 0) - (q == 1); xx = x + (q == 2) - (q == 3)
                    p = min(p0, perm[yy, xx])
                    if p <= 0.02: continue
                    n = S[yy, xx]; fl = rs(z * m * p * (0.55 + 0.9 * n / (n + Kc)))
                    fl = min(fl, z - out); out += fl; M[yy, xx] += fl
                M[y, x] -= out
        for y in range(H):
            for x in range(W):
                if M[y, x] != 0: Z[y, x] = max(0.0, Z[y, x] + M[y, x]); M[y, x] = 0.0
                if Z[y, x] > 0: seen[y, x] = 1
    return tot


@njit(cache=True, fastmath=True)
def drive(S, E, Z, bid, n, panic, base, flee, dt, outS, outE, thr):
    """How many healthy and bitten people leave each cell by car this step (removed here, delivered by arrive)."""
    H, W = S.shape
    for y in range(H):
        for x in range(W):
            b = bid[y, x]; pn = panic[b]
            e = E[y, x]
            if e > 0:
                o = min(e, rs(e * (1 - math.exp(-(base + flee * pn * .8) * dt * thr[b])))); E[y, x] = e - o; outE[b] += o
            if pn > 0.01:
                s = S[y, x]
                if s > 0:
                    o = s * (1 - math.exp(-flee * pn * dt * thr[b])); S[y, x] = s - o; outS[b] += o


@njit(cache=True, fastmath=True)
def route(ptr, idx, w1, w2, oS, oE, panic, q, aS, aE):
    """Send departures to destination blocks: calm trips by gravity (w1), escapes by w2 steered away from danger (q)."""
    for b in range(len(oS)):
        if oS[b] <= 0 and oE[b] <= 0: continue
        a, z = ptr[b], ptr[b + 1]; nrm = 0.0
        for k in range(a, z): nrm += w2[k] * q[idx[k]]
        if nrm <= 1e-9: aS[b] += oS[b]; aE[b] += oE[b]; continue          # the road leads nowhere: stay put
        s = oS[b] / nrm; e2 = oE[b] * panic[b] / nrm; e1 = oE[b] * (1 - panic[b])
        for k in range(a, z):
            j = idx[k]; v = w2[k] * q[j]; aS[j] += s * v; aE[j] += e2 * v + e1 * w1[k]


@njit(cache=True, fastmath=True)
def arrive(S, E, bid, inS, inE, w):
    H, W = S.shape
    for y in range(H):
        for x in range(W):
            b = bid[y, x]
            if inS[b] > 0: S[y, x] += inS[b] * w[y, x]
            if inE[b] > 0: E[y, x] += rs(inE[b] * w[y, x])


def activity(t):
    """0 below about -3 C, 1 above 5 C."""
    return np.clip((t + 3.0) / 8.0, 0, 1)


class World:
    def __init__(self, coarse=2, par=None):
        self.par = {**P, **(par or {})}; self.R = load(coarse); self.S0 = [r["pop"] for r in self.R]; self.states = usa.states()
        for r in self.R:
            r["trav"] = travel(r); bid, n = r["trav"][:2]; w = (r["pop"] ** .6 + 2 * (r["speed"] > 0)) * r["land"]
            t = np.bincount(bid.ravel(), w.ravel(), n); r["share"] = (w / np.maximum(t[bid], 1e-9)).astype(np.float64)
            r["open"] = (t > 0).astype(np.float64); r["bpop"] = np.bincount(bid.ravel(), r["pop"].ravel(), n)
        self.air = []
        for nme, lo, la, wt in AIR:
            k = 1 if la > 50 else 2 if lo < -150 else 0; r = self.R[k]
            x, y = Transformer.from_crs(4326, r["crs"], always_xy=True).transform(lo, la); H, W = r["pop"].shape
            gx, gy = np.meshgrid(r["b"][0] + (np.arange(W) + .5) * r["cell"], r["b"][3] - (np.arange(H) + .5) * r["cell"])
            d = np.hypot(gx - x, gy - y); m = (d < (55000 if k != 2 else 40000)) & r["land"]
            q = np.where(m, r["pop"], 0); self.air.append(dict(name=nme, reg=k, w=wt, idx=np.flatnonzero(m), p=(q[m] / q.sum()), pop=q.sum(), xy=(x, y), lonlat=(lo, la)))
        self.aw = np.array([a["w"] for a in self.air]); self.aw /= self.aw.sum()

    def temps(self, doy):
        """Interpolated monthly mean temperature for a day of the year (0 = 1 January), one array per region."""
        m = (doy % 365) / 365 * 12 - .5; i = int(math.floor(m)); f = m - i
        return [r["temp"][i % 12] * (1 - f) + r["temp"][(i + 1) % 12] * f for r in self.R]

    def run(self, seed=0, start="Atlanta", doy0=0, days=365, patients=1, hook=None, ground=None, quiet=True, coast=100):
        """One outbreak. start: city name from AIR, (lon, lat), or None for a random person. After day `coast` steps are half a day."""
        p = self.par; rng = np.random.default_rng(seed); seed_rng(int(seed) % 2 ** 31); R = self.R; dt = DT
        S = [r["pop"].copy() for r in R]; E, Z, D, K = [[np.zeros_like(s) for s in S] for _ in range(4)]; seen = [np.zeros(s.shape, np.uint8) for s in S]
        perm = [r["perm"].copy() for r in R]
        if start is None:
            k = rng.choice(3, p=np.array([s.sum() for s in S]) / sum(s.sum() for s in S)); q = S[k].ravel() / S[k].sum(); c = rng.choice(q.size, p=q)
        elif isinstance(start, str):
            a = next(a for a in self.air if a["name"] == start); k = a["reg"]; c = a["idx"][np.argmax(a["p"])]
        else:
            k = 1 if start[1] > 50 else 2 if start[0] < -150 else 0; r = R[k]; x, y = Transformer.from_crs(4326, r["crs"], always_xy=True).transform(*start)
            c = int((r["b"][3] - y) // r["cell"]) * r["pop"].shape[1] + int((x - r["b"][0]) // r["cell"])
        S[k].flat[c] -= patients; E[k].flat[c] += patients; origin = (k, int(c), self.states[R[k]["state"].flat[c] - 1][0] if R[k]["state"].flat[c] else "?")
        alarm = None; grounded = None; collapse = None; reopened = None; starved = 0.0; flights = []; hist = []; ns = len(self.states) + 1; total0 = sum(s.sum() for s in S)
        st = np.concatenate([r["state"].ravel() for r in R]); base_state = np.bincount(st, np.concatenate([s.ravel() for s in S]), ns)
        t = -DT; n = -1; fell = np.full(ns, np.nan)
        while t + dt < days:
            t += dt; n += 1; dt = DT if t < coast else 2 * DT; newday = abs(t - round(t)) < 1e-6
            if newday:
                T = self.temps(doy0 + t); F = [activity(q).astype(np.float32) for q in T]
                ROT = [(p["rot"] * f * 2 ** ((q - 15) / 10)).astype(np.float32) for f, q in zip(F, T)]
            zt = sum(z.sum() for z in Z); dead = sum(q.sum() for q in D)
            if alarm is None and dead + zt >= p["alarm"]: alarm = t
            if collapse is None and dead >= p["collapse"] * total0: collapse = t
            A = 0.0 if alarm is None else 1 - math.exp(-(t - alarm) / p["learn"])
            if grounded is None and (zt >= (ground if ground is not None else p["ground"])): grounded = t
            kill = p["kill0"] + (p["kill1"] - p["kill0"]) * A
            # flights carry bitten people between real airports until they close
            if grounded is None:
                for i, a in enumerate(self.air):
                    e = E[a["reg"]].ravel()[a["idx"]]; q = e.sum()
                    if q <= 0: continue
                    k_ = min(rng.poisson(q * p["fly"] * dt * min(3.0, self.aw[i] / (a["pop"] / total0) if a["pop"] else 0)), int(q))
                    for _ in range(k_):
                        w = self.aw * (np.arange(len(self.air)) != i); j = rng.choice(len(self.air), p=w / w.sum()); b = self.air[j]
                        live = np.flatnonzero(E[a["reg"]].ravel()[a["idx"]] >= 1)
                        if not len(live): break
                        cc = a["idx"][rng.choice(live)]; E[a["reg"]].flat[cc] -= 1; E[b["reg"]].flat[b["idx"][rng.choice(len(b["idx"]), p=b["p"])]] += 1
                        flights.append((round(t, 2), a["name"], b["name"]))
            for i, r in enumerate(R):
                if Z[i].sum() + E[i].sum() <= 0: continue
                rot = ROT[i]; dx = r["cell"] / 1000; Kc = p["crowd"] * dx * dx
                step(S[i], E[i], Z[i], D[i], K[i], F[i], perm[i], r["land"], seen[i], A, p["beta"], kill, p["horde"], Kc, p["turn"], p["shelter"], p["walk"], rot, p["clear"], dt, dx * dx)
                bid, nb, M, road = r["trav"]; zb = np.bincount(bid.ravel(), Z[i].ravel(), nb); sb = np.bincount(bid.ravel(), S[i].ravel(), nb)
                danger = zb / (sb + zb + 1); panic = np.clip(danger * 14, 0, 1) * (1 if alarm is not None else .15)
                cap = 26000 * (road + .5) * dt; want = (sb * p["flee"] * panic * dt); thr = np.minimum(1, cap / np.maximum(want, 1))
                oS, oE, aS, aE = np.zeros(nb), np.zeros(nb), np.zeros(nb), np.zeros(nb)
                drive(S[i], E[i], Z[i], bid, nb, panic, p["drive"] * (1 - .85 * A), p["flee"], dt, oS, oE, thr)
                route(*M, oS, oE, panic, np.clip(1 - danger * 5, .02, 1) * r["open"], aS, aE); arrive(S[i], E[i], bid, aS, aE, r["share"])
            # hunger
            if collapse is not None and reopened is None and zt < .01 * sum(q.sum() for q in S): reopened = t
            if collapse is not None and reopened is None and t >= collapse + p["larder"] and newday:
                for i, r in enumerate(R):
                    k_ = max(1, int(110000 / r["cell"])) * 2 + 1; fd = cv2.blur(r["food"], (k_, k_)); sp = cv2.blur(S[i].astype(np.float32), (k_, k_))
                    short = np.clip(1 - fd / np.maximum(sp, 1e-6), 0, 1); loss = S[i] * p["starve"] * short; S[i] -= loss; D[i] += loss; starved += loss.sum()
            if newday:
                sv = np.concatenate([s.ravel() for s in S]); zv = np.concatenate([z.ravel() for z in Z])
                sa = np.bincount(st, sv, ns); fell[np.isnan(fell) & (sa < .5 * base_state)] = t
                hist.append((t, sv.sum(), zv.sum(), sum(q.sum() for q in D), sum(q.sum() for q in K), A, sa, np.bincount(st, zv, ns)))
                if not quiet and int(t) % 20 == 0: print(f"day {t:5.0f} alive {sv.sum()/1e6:6.1f}M  zombies {zv.sum()/1e6:7.3f}M  A {A:.2f}", flush=True)
                if t > 60 and zv.sum() + sum(e.sum() for e in E) < .5 and hook is None and collapse is None: break      # really over: nobody bitten, and no zombie left, not even a frozen one waiting for spring
            if hook: hook(t, S, E, Z, D, F, A)
        t_, s_, z_, d_, k_, a_, ss, zz = zip(*hist)
        return dict(day=np.array(t_), alive=np.array(s_), zombies=np.array(z_), dead=np.array(d_), killed=np.array(k_), A=np.array(a_), state_alive=np.array(ss), state_z=np.array(zz),
                    state0=base_state, fell=fell, alarm=alarm, grounded=grounded, collapse=collapse, reopened=reopened, starved=starved, flights=flights, origin=origin, S=S, Z=Z, D=D, seen=seen, seed=seed, doy0=doy0)
