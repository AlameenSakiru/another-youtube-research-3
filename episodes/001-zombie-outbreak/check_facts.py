"""Recomputes every number spoken in the video from the simulation logs and fails loudly if the script says something else.

    python episodes/001-zombie-outbreak/check_facts.py          # prints a table, exits 1 on any mismatch, writes FACTS.md
"""
import os, sys, json, glob, pickle
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(ROOT, "studio"), os.path.join(ROOT, "studio", "sims")]
import numpy as np, geo, usa
from pyproj import Transformer
L = {k: pickle.load(open(os.path.join(geo.CACHE, f"hero_{k}", "log.pkl"), "rb")) for k in ("jan", "jul", "julfast")}; A = L["jan"]; B = L["jul"]; C = L["julfast"]; F = []
at = lambda q, k, d: float(np.interp(d, q["day"], q[k])); IX = {p[0]: i for i, p in reversed(list(enumerate(A["cities"])))}; SI = {a: i + 1 for i, (a, b) in enumerate(A["states"])}
def city(q, n, d): return float(q["city"][d, IX[n], 0] / q["city0"][IX[n]])
def cz(q, n, d): return float(q["city"][d, IX[n], 1])
def fell(q, n): return next((d for d in range(len(q["city"])) if q["city"][d, IX[n], 0] < .1 * q["city0"][IX[n]]), None)
def ok(where, claim, value, lo, hi, show="{:.4g}"): F.append((where, claim, show.format(value) if value is not None else "none", value is not None and lo <= value <= hi))
def st(q, c, d): return float(np.interp(d, q["day"], q["state_alive"][:, SI[c]]))

T0 = A["alive"][0]; ok("open", "340 million people", T0 / 1e6, 339.5, 340.5); ok("open", "day 51: a hundred million zombies", at(A, "zombies", 51) / 1e6, 99.5, 101)
bit = lambda d: round(T0 - at(A, "alive", d)) + 1; ok("zero", "day 3: 14 bitten", bit(3), 14, 14, "{:.0f}"); ok("zero", "day 7: 327 bitten", bit(7), 327, 327, "{:.0f}"); ok("flights", "by day 11 almost 8,000 bitten", bit(11), 7500, 7999, "{:.0f}")
fl = A["flights"]; ok("zero", "first flight on day 4, to Boston", fl[0][0] if fl[0][2] == "Boston" else None, 4, 4.99); order = [b for t, a, b in fl if a == "Atlanta"]; first = {b: next(t for t, _, c in fl if c == b) for b in ("Phoenix", "Portland", "Houston", "Chicago", "Miami", "Minneapolis")}
ok("flights", "then Phoenix, Portland, Houston, Chicago, Miami in that order", float(first["Phoenix"] <= first["Portland"] <= first["Houston"] <= first["Chicago"] <= first["Miami"]), 1, 1)
ok("flights", "alarm on day 11", A["alarm"], 11, 11.9); ok("flights", "airports close 3 days later", A["grounded"] - A["alarm"], 2.75, 3.25); ok("flights", "696 infected passengers", len(fl), 696, 696, "{:.0f}"); ok("flights", "57 airports", len({b for _, _, b in fl}), 57, 57, "{:.0f}")
ok("atlanta", "Atlanta falls first, day 19", fell(A, "Atlanta"), 19, 19, "{:.0f}"); ok("atlanta", "walking about 20 miles a day", A["par"]["walk"] / 1.609, 19, 22)
for n, d in (("Birmingham", 27), ("Charlotte", 27), ("Phoenix", 28), ("Nashville", 29), ("San Francisco", 31), ("Dallas", 33), ("Miami", 34), ("Los Angeles", 35)): ok("fall", f"{n} falls day {d}", fell(A, n), d, d, "{:.0f}")
ok("fall", "1 in 10 gone on day 31", A["collapse"], 30.5, 31.5); ok("fall", "day 40: 134 million gone", (T0 - at(A, "alive", 40)) / 1e6, 133.5, 145); ok("fall", "day 40: 134 million dead", at(A, "dead", 40) / 1e6, 133.5, 134.5); ok("fall", "day 51: 2 zombies per 3 people", at(A, "zombies", 51) / at(A, "alive", 51), .62, .70)
ok("line", "Minneapolis landings began 3 weeks before day 30", (30 - first["Minneapolis"]) / 7, 2.8, 3.3); ok("line", "one zombie in Minneapolis on day 30", cz(A, "Minneapolis", 30), .5, 1.6)
g = usa.build("l48"); tr = Transformer.from_crs(4326, "EPSG:5070", always_xy=True); x, y = tr.transform(-93.26, 44.98); ok("line", "Minneapolis January average about 15 F", g["temp"][0][int((3210000 - y) / 5000), int((x + 2400000) / 5000)] * 1.8 + 32, 14, 16.5)
t = np.load(os.path.join(geo.CACHE, "hero_jan", "t.npy")); f = np.load(os.path.join(geo.CACHE, "hero_jan", "l48.npy"), mmap_mode="r"); i = int(np.searchsorted(t, 51)); dec = lambda v: 10 ** (v.astype(np.float32) / 40) - 1
m = 51 / 365 * 12 - .5; k = int(m); T = g["temp"][k] * (1 - (m - k)) + g["temp"][k + 1] * (m - k); cold = (np.clip((T + 3) / 8, 0, 1) < .5) & (g["state"] > 0); land = g["state"] > 0; S, Z = dec(f[i, 0]), dec(f[i, 1])
ok("line", "south of the line: 95 million zombies", Z[land & ~cold].sum() / 1e6, 94, 96); ok("line", "north of the line: 132 million people", S[cold].sum() / 1e6, 131.5, 133)
ok("north", "Wyoming under 600 thousand at the start", st(A, "WY", 0) / 1e3, 500, 600); ok("north", "Wyoming over 2 million by day 60", st(A, "WY", 60) / 1e6, 2.0, 2.4); ok("north", "Montana almost triples by day 60", st(A, "MT", 60) / st(A, "MT", 0), 2.6, 3.0)
ok("thaw", "New York 97% on day 40", city(A, "New York", 40), .965, .975); ok("thaw", "New York 5% on day 60", city(A, "New York", 60), .045, .055)
for n, d in (("Salt Lake City", 59), ("Cleveland", 62), ("Omaha", 66)): ok("thaw", f"{n} falls within a week of day 60", fell(A, n), 53, 67, "{:.0f}")
ok("thaw", "Minneapolis peaks at 1,400 zombies", max(cz(A, "Minneapolis", d) for d in range(365)), 1350, 1449, "{:.0f}"); act = lambda d: float(np.clip((np.interp(d / 365 * 12 - .5, np.arange(12), [g["temp"][q][int((3210000 - y) / 5000), int((x + 2400000) / 5000)] for q in range(12)]) + 3) / 8, 0, 1)); x, y = tr.transform(-93.26, 44.98)
ok("thaw", "Minneapolis: zombies cannot move or bite up to day 60 (activity 0 to 1)", max(act(d) for d in range(12, 61)), 0, .001); ok("thaw", "so the 1,400 rode in with refugees: share of the peak already there on day 60", cz(A, "Minneapolis", 60) / max(cz(A, "Minneapolis", d) for d in range(365)), .9, 1)
ok("thaw", "no zombies in Minneapolis by May (day 120)", cz(A, "Minneapolis", 120), 0, .99); ok("thaw", "seven weeks since the alarm at day 60", (60 - A["alarm"]) / 7, 6.8, 7.2)
def lat(lon, d):
    m = d / 365 * 12 - .5; k = int(np.floor(m)); T = g["temp"][k] * (1 - (m - k)) + g["temp"][k + 1] * (m - k); la = np.arange(30, 49, .02); x, y = tr.transform(np.full_like(la, lon), la); v = T[((3210000 - y) / 5000).astype(int).clip(0, 593), ((x + 2400000) / 5000).astype(int).clip(0, 939)]; return la[np.flatnonzero(v > 1)[-1]]
gone = next(d for d in range(60, 140) if lat(-95, d) > 48.9); ok("thaw", f"line moves about 15 miles a day from day 60 until it leaves the US (day {gone}, at 95 W)", (lat(-95, gone) - lat(-95, 60)) * 69 / (gone - 60), 13.5, 16.5)
ok("hunger", "no zombies in Boston on day 200", cz(A, "Boston", 200), 0, .99); ok("hunger", "four in five gone from Boston by day 200", 1 - city(A, "Boston", 200), .77, .83); ok("hunger", "a month of food", A["par"]["larder"], 30, 30); ok("hunger", "60 million starve", A["starved"] / 1e6, 59.5, 60.9)
ok("year", "69 million alive after a year", A["alive"][-1] / 1e6, 68.5, 69.4); ok("year", "one in five", A["alive"][-1] / T0, .19, .21); ok("year", "Wyoming more than four times its start", st(A, "WY", 364) / st(A, "WY", 0), 4.0, 4.6)
few = [a for a, _ in A["states"] if a != "DC" and round(st(A, a, 364)) < 10]; ok("year", "17 states with fewer than ten people", len(few), 17, 17, "{:.0f}")
inv = Transformer.from_crs("EPSG:5070", 4326, always_xy=True); S1 = A["S"][0]; yy, xx = np.mgrid[0:S1.shape[0], 0:S1.shape[1]]; lo, la = inv.transform(-2400000 + (xx + .5) * 5000, 3210000 - (yy + .5) * 5000)
def share(s, b): m = (g["state"] == SI[s]) * S1; return float(m[(lo > b[0]) & (lo < b[2]) & (la > b[1]) & (la < b[3])].sum()), float(m.sum())
for s, n, b, lo_ in (("CA", "Catalina", (-118.65, 33.25, -118.25, 33.52), .8), ("NJ", "Long Beach Island", (-74.35, 39.48, -74.08, 39.78), .8), ("FL", "the Keys", (-82.2, 24.4, -80.2, 25.35), .5)):
    q = share(s, b); ok("year", f"{s}: survivors on {n} ({q[0]:,.0f} of {q[1]:,.0f})", q[0] / q[1], lo_, 1)
ok("july", "day 30 nearly the same (Jan/Jul alive ratio)", at(A, "alive", 30) / at(B, "alive", 30), .95, 1.05)
for n, d in (("Boston", 31), ("Denver", 31), ("Minneapolis", 35), ("Chicago", 36), ("New York", 38)): ok("july", f"{n} falls day {d}", fell(B, n), d, d, "{:.0f}")
ok("july", "15 zombies per person on day 60", at(B, "zombies", 60) / at(B, "alive", 60), 14.5, 15.5); ok("july", "five million left", B["alive"][-1] / 1e6, 4.75, 5.3); ok("july", "about half in North Dakota", st(B, "ND", 364) / B["alive"][-1], .45, .55)
ok("learn", "Atlanta still falls day 20", fell(C, "Atlanta"), 20, 20, "{:.0f}"); ok("learn", "299 million alive", C["alive"][-1] / 1e6, 298.5, 299.4); ok("learn", "trucks run again day 74", C["reopened"], 74, 74.99); ok("learn", "food would have run out day 75", C["collapse"] + C["par"]["larder"], 75, 75.99)
ok("learn", "airports close late too", C["grounded"], 13.5, 15); ok("learn", "25 days instead of 45", C["par"]["learn"], 25, 25); ok("rules", "two thirds of the way after 45 days", 1 - np.exp(-45 / A["par"]["learn"]), .60, .68)
if os.path.exists(os.path.join(HERE, "extra_facts.py")): exec(open(os.path.join(HERE, "extra_facts.py")).read())
bad = [q for q in F if not q[3]]
if __name__ == "__main__":
    for q in F: print("ok " if q[3] else "BAD", f"{q[0]:9s} {q[1]:70s} {q[2]}")
    print(len(F), "claims checked,", len(bad), "wrong"); open(os.path.join(HERE, "FACTS.md"), "w").write("# Every number in the video, recomputed from the simulation\n\nMade by `check_facts.py`. The zombies are fiction; the map data is real.\n\n| Scene | Claim | Simulation says |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c, _ in F)); sys.exit(bool(bad))
