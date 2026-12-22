"""Episode 2: the power goes out in all 50 states on 1 January and does not come back.

340,000 agents, each one standing for 1,000 real people, live on the real map. Every day each of them drinks, eats, gets cold, and when the
food at home is nearly gone, sets off for the nearest place that still has some. The best case on purpose: everybody shares, nobody fights,
and word of where the food is travels instantly.

Rules (the video explains each one):
  1. Taps need pumps. Tanks last about a day. In a few cities the water runs downhill and keeps coming.
  2. Water: a river or lake nearby, rain or snow off the roof, a canal, a swimming pool. Where there is none of that, people have to leave.
  3. Food at home differs a lot from house to house. Shops add a few days. After that, food is only where it was grown and stored.
  4. A person at rest lasts about two months without food, less when walking all day.
  5. Cars run on what is in the tank: filling stations cannot pump. After that, people walk.
  6. Some people depend on a machine, or on medicine that has to be made, moved and kept cool.
  7. Cold and dirty water take a small share every day, more where people are crowded or on the road.
  8. A farm town takes in guests until it is full (`room` people per square kilometre). Then the next ones walk on.
"""
import os, sys, math, json
import numpy as np, cv2
from numba import njit
from scipy import sparse
from scipy.sparse.csgraph import dijkstra
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usa, geo, outbreak as ob, farms

PER = 1000                                                   # people per agent
CAUSE = ["alive", "medicine", "thirst", "cold", "dirty water", "hunger"]
P = dict(tank=1.0, stored=9.0,                               # days the water tower lasts; days of water at home (boiler, bottles), on average
         home=33.0, spread=.62, shop=4.0,                    # days of food at home, its spread from house to house, days of food in the shops
         last=60.0, last_sd=7.0, burn=1.6,                   # days without food at rest; how much faster it goes when walking all day
         tankkm=650.0, drive=260.0, walk=18.0,               # km on a full tank (homes have anything from empty to full), km a day by car and on foot
         stay=.12, nowalk=.12,                               # share who never leave; share who cannot walk far
         dial=.00164, device=.002, insulin=.0062, inskeep=45.0,      # people on dialysis, on a machine, with type 1 diabetes; days their insulin lasts
         sick=.1e-4, crowd=1.0e-4, cold=.25e-4,              # deaths a day from dirty water at home and on the road, and from cold at -10 C
         aim=30.0, deep=1000.0, haul=20.0,                   # days of food per person that make a place worth stopping for: normal, and for those who drive on; km a farm's food travels
         road_cap=75.0, room=400.0, ramp=7.0)                # thousand people a day on a motorway; people per square km a farm town takes in; days until trucks reach everyone


def layers(name, coarse=2):
    """The region's grid plus stored food, winter rain and road capacity."""
    R = next(r for r in ob.load(coarse) if r["name"] == name); k = coarse if name == "l48" else 1; g = usa.build(name); H, W = R["pop"].shape
    mean = lambda a: a[:H * k, :W * k].reshape(H, k, W, k).mean((1, 3)); cell = R["cell"] / 1000; S = usa.states(); grain, meat = np.zeros((H, W)), np.zeros((H, W)); crop, grass = mean(g["crop"]), mean(g["grass"])
    for i, (code, _, _) in enumerate(S):
        m = R["state"] == i + 1
        if not m.any(): continue
        a, b = farms.stock(code); w = crop * m; grain += a * 1e6 * w / max(w.sum(), 1e-9); w = (grass + .5 * crop + .01) * m; meat += b * 1e6 * w / max(w.sum(), 1e-9)      # person-days
    s5 = g["speed"][:H * k, :W * k].reshape(H, k, W, k); R["lanes"] = ((s5 >= 100) * 1.0 + ((s5 >= 75) & (s5 < 100)) * .35 + ((s5 > 0) & (s5 < 75)) * .15).sum((1, 3)) / k + .08      # motorway equivalents crossing the cell
    rain = np.stack([mean(a) for a in usa.rain(name)]); near = lambda m, km: cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) * cell <= km; R["fresh"] = near((R["river"] > 0) | (R["water"] > .004), max(8, cell))
    R["raw"] = disks(R, farms.RAW); R["taps"] = disks(R, farms.TAPS); R["wet"] = [R["fresh"] | R["raw"] | (rain[m] >= 20) for m in range(12)]; R["grain"], R["meat"] = grain * R["land"], meat * R["land"]; R["farm"] = R["grain"] + R["meat"]; R["rain"] = rain
    return R


def disks(R, places):
    from pyproj import Transformer
    H, W = R["pop"].shape; t = Transformer.from_crs(4326, R["crs"], always_xy=True); gx, gy = np.meshgrid(R["b"][0] + (np.arange(W) + .5) * R["cell"], R["b"][3] - (np.arange(H) + .5) * R["cell"]); m = np.zeros((H, W), bool)
    for _, lo, la, km in places: x, y = t.transform(lo, la); m |= np.hypot(gx - x, gy - y) < km * 1000
    return m & R["land"]


def graphs(R):
    """Two road networks on the grid: hours by car, kilometres on foot (steeper is longer; water only over bridges)."""
    H, W = R["pop"].shape; c = R["cell"] / 1000; idx = np.arange(H * W).reshape(H, W); land = R["land"] & (R["water"] < .6); ok = land | (R["speed"] > 0)
    v = np.where(R["speed"] > 0, R["speed"] * .55, 14.0) * np.where(ok, 1, 0); foot = np.where(ok, 1 + (R["slope"] / 9.0) ** 2 + (R["speed"] == 0) * .35, 0); I, J, T, F = [], [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a = (slice(0, H - dy), slice(max(0, -dx), W - max(0, dx))); b = (slice(dy, H), slice(max(0, dx), W + min(0, dx))); d = c * math.hypot(dx, dy); m = ok[a] & ok[b]
        I.append(idx[a][m]); J.append(idx[b][m]); T.append(d / 2 * (1 / v[a][m] + 1 / v[b][m])); F.append(d / 2 * (foot[a][m] + foot[b][m]))
    I, J, T, F = map(np.concatenate, (I, J, T, F)); mk = lambda q: sparse.coo_matrix((np.r_[q, q], (np.r_[I, J], np.r_[J, I])), (H * W, H * W)).tocsr(); return mk(T), mk(F)


def next_hop(G, src):
    """For every cell, the next cell on the quickest way to the nearest source (itself at a source, -1 if there is no way)."""
    if not len(src): return np.full(G.shape[0], -1, np.int32)
    d, p, _ = dijkstra(G, indices=src, min_only=True, return_predecessors=True); p = p.astype(np.int32); p[src] = src; p[~np.isfinite(d)] = -1; return p


@njit(cache=True)
def seed_rng(s): np.random.seed(s)


@njit(cache=True, fastmath=True)
def eat(cell, st, home, hung, got, burn):
    """Everyone eats: from the bag or the cupboard first, then their share of what can be fetched nearby (got: how much of a day's food that is)."""
    for i in range(len(cell)):
        if st[i] == 0: continue
        if home[i] > 0: home[i] = max(0.0, home[i] - 1.0); hung[i] = max(0.0, hung[i] - 2.0); continue
        r = got[cell[i]]
        if r >= .999: hung[i] = max(0.0, hung[i] - 2.0)
        else: hung[i] += (1.0 - r) * (burn if st[i] == 3 else 1.0)


@njit(cache=True, fastmath=True)
def move(order, cell, st, fuel, hung, last, nowalk, deep, hopc, hopf, cap, used, prog, foot, km, walk, W, sub, day, stop, here, room, E, ne, trav):
    """Cars first, as long as the road has room and the tank has fuel; then the walkers. Whoever reaches a place with food and a free bed stops there."""
    for q in range(sub):
        for c in range(len(used)): used[c] = 0.0
        for i in order:
            if st[i] != 2: continue
            c = cell[i]
            g = deep[i]
            if stop[g, c] and here[c] < room[c]: st[i] = 1; here[c] += 1; continue
            h = hopc[g, c]
            if h < 0 or h == c: continue
            d = km * (1.4142 if (h % W != c % W and h // W != c // W) else 1.0)
            if fuel[i] < d: st[i] = 1 if nowalk[i] else 3; continue
            if used[c] >= cap[c] / sub and np.random.random() > .02: continue
            used[c] += 1.0; fuel[i] -= d; cell[i] = h; trav[i] += d
            if ne < len(E): E[ne, 0] = i; E[ne, 1] = day + (q + 1) / (sub + 1); E[ne, 2] = h; ne += 1
    for i in order:
        if st[i] != 3: continue
        w = walk * foot[i] * (1 - .6 * min(1.0, hung[i] / last[i])); prog[i] += w; left = prog[i]
        for _ in range(6):
            c = cell[i]
            g = deep[i]
            if stop[g, c] and here[c] < room[c]: st[i] = 1; here[c] += 1; prog[i] = 0; break
            h = hopf[g, c]
            if h < 0 or h == c: break
            d = km * (1.4142 if (h % W != c % W and h // W != c // W) else 1.0)
            if prog[i] < d: break
            prog[i] -= d; cell[i] = h; trav[i] += d
            if ne < len(E): E[ne, 0] = i; E[ne, 1] = day + min(.99, max(.01, 1 - prog[i] / w)); E[ne, 2] = h; ne += 1
    return ne


@njit(cache=True, fastmath=True)
def risks(cell, st, home, hung, last, med, water, wet, treated, T, here0, here, day, sick, crowd, cold, cause, died, heat, medok):
    """Medicine, thirst, cold, dirty water, hunger: each can end a life today."""
    for i in range(len(cell)):
        if st[i] == 0: continue
        c = cell[i]; k = 0
        if day >= med[i] and not medok: k = 1
        elif not wet[c] and not treated[c]:
            water[i] -= 1.0
            if water[i] < -3.0 and np.random.random() < .35: k = 2
        else: water[i] = max(water[i], 2.0)
        if k == 0:
            chill = max(0.0, min(1.6, (5.0 - T[c]) / 15.0)); jam = here[c] > 3 * here0[c] + 5; weak = 1 + 2 * hung[i] / last[i]
            if (not heat or st[i] >= 2) and np.random.random() < cold * chill * (4.0 if st[i] >= 2 else 1.5 if jam else 1.0) * weak: k = 3
            elif not treated[c] and day > 2 and np.random.random() < (crowd if (jam or st[i] >= 2) else sick) * weak: k = 4
            elif hung[i] >= last[i]: k = 5
        if k: st[i] = 0; cause[i] = k; died[i] = day


class World:
    """One region of the map with its people. par changes any number in P."""
    def __init__(self, name="l48", coarse=2, par=None):
        self.p = {**P, **(par or {})}; self.name = name; self.R = R = layers(name, coarse); self.Gc, self.Gf = graphs(R); self.H, self.W = R["pop"].shape; self.km = R["cell"] / 1000

    def people(self, rng):
        """Agents, their home cell and what is in the cupboard, the tank and the medicine cabinet."""
        p = self.p; q = self.R["pop"].ravel() / PER; n = np.floor(q + rng.random(q.size)).astype(int); c = np.repeat(np.arange(q.size), n).astype(np.int32); N = len(c); dens = self.R["pop"].ravel()[c] / self.km ** 2; f4 = np.float32
        nocar = np.clip(.055 + .5 * dens / 11000, .055, .55); mu = math.log(p["home"]) - p["spread"] ** 2 / 2; u = rng.random(N); a, b, d = p["dial"], p["device"], p["insulin"]
        med = np.where(u < a, rng.normal(8, 3, N).clip(2), np.where(u < a + b, 1 + rng.exponential(5, N), np.where(u < a + b + d, rng.normal(p["inskeep"], 18, N).clip(6), 1e9))); flat = np.clip(dens / 6000, 0, 1)      # flats: no water heater of your own, less room to store things
        return dict(cell=c, org=self.R["state"].ravel()[c], st=np.ones(N, np.uint8), home=np.exp(rng.normal(mu, p["spread"], N)).astype(f4), hung=np.zeros(N, f4), last=np.clip(rng.normal(p["last"], p["last_sd"], N), 40, 80).astype(f4), fuel=np.where(rng.random(N) < nocar, 0, rng.random(N) * p["tankkm"]).astype(f4),
                    med=med.astype(f4), water=(p["tank"] + 2 + p["stored"] * (1 - .8 * flat) * rng.random(N) * 2).astype(f4), stay=rng.random(N) < p["stay"], nowalk=rng.random(N) < p["nowalk"], go=rng.uniform(1, 6, N).astype(f4), foot=np.clip(rng.normal(1, .25, N), .4, 1.6).astype(f4),
                    prog=np.zeros(N, f4), cause=np.zeros(N, np.uint8), died=np.full(N, 9999, np.int16), trav=np.zeros(N, f4))

    def run(self, days=180, seed=0, on=None, doy0=0, events=0, daily=False, early=None, deep=0.0, foods=None, food_step=3):
        """on: {"fuel": 30} switches one thing back on from day 30 (water, fuel, heat, medicine). events: room for that many recorded steps (for the pictures).
        early: (share, day): this share of the people packs the car and leaves on that day, whatever is in the cupboard. deep: this share drives on to places with years of food instead of stopping at the nearest."""
        p = self.p; R = self.R; on = on or {}; rng = np.random.default_rng(1000 + seed); seed_rng(int(seed) + 5); A = self.people(rng); N = len(A["cell"]); n = self.H * self.W; E = np.zeros((events, 3), np.float32); ne = 0; land = R["land"].ravel()
        near = lambda a: cv2.GaussianBlur(a.reshape(self.H, self.W), (0, 0), p["haul"] / self.km * .7, borderType=cv2.BORDER_CONSTANT).ravel()      # what lies within reach of each cell
        food = ((R["farm"] + R["pop"] * p["shop"]) / PER).ravel().astype(np.float64); food0 = food.copy()
        here0 = np.bincount(A["cell"], minlength=n).astype(np.float64); used = np.zeros(n); cap = (R["lanes"] * p["road_cap"]).ravel(); room = np.maximum(here0, p["room"] * self.km ** 2 / PER) * 1.0; room[here0 > 0] = np.maximum(room[here0 > 0], here0[here0 > 0] * 1.5)
        H = dict(alive=[], cause=[], moving=[], left=[], by_origin=[], hungry=[], here=[], walk=[], hung=[]); hopc = hopf = None; ns = len(usa.states()) + 1; dry = np.zeros(n, np.bool_); allwet = np.ones(n, np.bool_); taps = R["taps"].ravel(); supplied = np.zeros(N, bool); A["early"] = rng.random(N) < early[0] if early else np.zeros(N, bool); A["deep"] = (rng.random(N) < deep).astype(np.uint8); aims = (p["aim"], p["deep"]) if deep > 0 else (p["aim"],); A["home0"], A["fuel0"], A["cell0"] = A["home"].copy(), A["fuel"].copy(), A["cell"].copy()
        for day in range(days + 1):
            m = int(((doy0 + day) % 365) // 30.42); T = R["temp"][m].ravel(); wet = R["wet"][m].ravel(); treated = allwet if (on.get("water", 1e9) <= day or day < p["tank"]) else taps; st, c = A["st"], A["cell"]; al = st > 0
            here = np.bincount(c[al], minlength=n).astype(np.float64); H["alive"].append(int(al.sum())); H["cause"].append(np.bincount(A["cause"], minlength=6)); H["moving"].append(int((st >= 2).sum())); H["walk"].append(int((st == 3).sum())); H["left"].append(int((A["trav"][al] > 0).sum())); H["by_origin"].append(np.bincount(A["org"][al], minlength=ns)); H["hungry"].append(int((A["hung"][al] > 7).sum()))
            if daily: H["here"].append(here.astype(np.uint16)); H["hung"].append(np.minimum(A["hung"], 255).astype(np.uint8))
            if foods is not None and day % food_step == 0: foods.append(food.reshape(self.H, self.W).astype(np.float32))
            if day == days: break
            k = (day - on.get("fuel", 1e9)) / p["ramp"]
            if k >= 0:                                       # trucks run again: within a week, whatever is stored anywhere reaches everybody
                supplied |= rng.random(N) < (1.0 if k >= 1 else 1.3 / p["ramp"]); g = supplied & al; A["home"][g] = np.maximum(A["home"][g], 2); st[g & (st >= 2)] = 1; food *= max(0, 1 - g.sum() / max(food.sum(), 1))
            # shared evenly within reach: each place is asked for food in proportion to what it has, and gives what it can
            ask = np.bincount(c[(st > 0) & (A["home"] <= 0)], minlength=n).astype(np.float64); reach = near(food); some = reach > 1e-6; want = near(np.where(some, ask / np.maximum(reach, 1e-6), 0)); got = np.where(some, near(food / np.maximum(want, 1)) / np.maximum(reach, 1e-6), 0); food = food * (1 - np.minimum(want, 1)); eat(c, st, A["home"], A["hung"], got, p["burn"])
            # who sets off
            drink = wet | treated; reach = near(food); lasts = reach / np.maximum(near(here), .2); bare = lasts < 4; go = (st == 1) & ~A["stay"] & (A["home"] <= A["go"]) & bare[c] | (st == 1) & ~drink[c] & (A["water"] <= A["go"] * .7) & ~(A["stay"] & (day % 3 > 0))
            if early and day == early[1]: A["home"][A["early"]] = np.minimum(A["home"][A["early"]], 30); go |= A["early"] & (st == 1)      # what fits in the car: a month of food at most
            st[go & (A["fuel"] > 30)] = 2; st[go & (A["fuel"] <= 30) & ~A["nowalk"]] = 3
            if (st >= 2).any():
                stop = np.stack([(lasts >= a) & (reach > .5) & drink & land for a in aims])
                if day % 2 == 0 or hopc is None: good = [np.flatnonzero(q & (here < room * .95)) for q in stop]; hopc, hopf = np.stack([next_hop(self.Gc, q) for q in good]), np.stack([next_hop(self.Gf, q) for q in good])
                on_road = np.bincount(c[st >= 2], minlength=n); order = rng.permutation(np.flatnonzero(st >= 2)).astype(np.int64); ne = move(order, c, st, A["fuel"], A["hung"], A["last"], A["nowalk"], A["deep"], hopc, hopf, cap, used, A["prog"], A["foot"], self.km, p["walk"], self.W, max(1, int(p["drive"] / self.km)), float(day), stop, here - on_road, room, E, ne, A["trav"])
            risks(c, st, A["home"], A["hung"], A["last"], A["med"], A["water"], wet, treated, T, here0, here, float(day), p["sick"], p["crowd"], p["cold"], A["cause"], A["died"], on.get("heat", 1e9) <= day, on.get("medicine", 1e9) <= day)
        return dict({k: np.array(v) for k, v in H.items()}, A=A, food=food, food0=food0, here0=here0, N=N, E=E[:ne], full=ne >= events > 0)


def table(L, days=(3, 7, 14, 30, 45, 60, 75, 90, 105, 120, 150, 180)):
    for d in days:
        if d < len(L["alive"]): print(f"  day {d:3d} alive {L['alive'][d] / 1e3:6.1f}M {L['alive'][d] / L['alive'][0]:.1%} on the road {L['moving'][d] / 1e3:5.1f}M hungry a week {L['hungry'][d] / 1e3:5.1f}M |", " ".join(f"{c} {v / 1e3:.1f}" for c, v in zip(CAUSE[1:], L["cause"][d][1:])))


if __name__ == "__main__":
    import time
    t0 = time.time(); w = World("l48"); print("world", round(time.time() - t0, 1), "s; people", round(w.R["pop"].sum() / 1e6, 1), "M; farm food", round(w.R["farm"].sum() / w.R["pop"].sum()), "days for everyone"); t0 = time.time(); L = w.run(int(sys.argv[1]) if len(sys.argv) > 1 else 180); print(round(time.time() - t0, 1), "s"); table(L)
