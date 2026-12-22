"""Per-state inputs behind the ranking: density, freezing days, food per person, big airports. Used to write honest one-line reasons."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, cv2, outbreak as o, usa


def table():
    G = o.load(2); S = usa.states(); out = {}
    for k, r in enumerate(G):
        st = r["state"]; pop = r["pop"]; km2 = (r["cell"] / 1000) ** 2; q = max(1, int(110000 / r["cell"])) * 2 + 1
        fd, sp = cv2.blur(r["food"], (q, q)), cv2.blur(pop.astype(np.float32), (q, q)); fed = np.clip(fd / np.maximum(sp, 1e-6), 0, 1)
        days = np.zeros(pop.shape, np.float32)
        for d in range(0, 365, 5):
            m = d / 365 * 12 - .5; i = int(np.floor(m)); f = m - i; days += 5 * (r["temp"][i % 12] * (1 - f) + r["temp"][(i + 1) % 12] * f < 1)
        for i in np.unique(st):
            if not i: continue
            m = st == i; P = pop[m].sum(); w = pop[m] / max(P, 1); out[S[i - 1][0]] = dict(name=S[i - 1][1], pop=float(P), dens=float(P / (m.sum() * km2) * 2.59), jan=float((r["temp"][0][m] * w).sum() * 1.8 + 32), cold=float((days[m] * w).sum()), fed=float((fed[m] * w).sum()), food=float(r["food"][m].sum() / P),
                                                                   air=[a[0] for a in o.AIR if usa_state(a, S) == S[i - 1][0]])
    return out


_c = {}
def usa_state(a, S):
    if a[0] not in _c:
        from shapely.geometry import Point
        p = Point(a[1], a[2]); _c[a[0]] = min(S, key=lambda s: s[2].distance(p))[0]
    return _c[a[0]]


if __name__ == "__main__":
    import outbreak_rank; R = outbreak_rank.main(); T = table(); print("runs", R["runs"], "took off", R["took_off"], "median %.1fM" % (R["median_alive"] / 1e6))
    for q in R["states"]: t = T[q["code"]]; print(f"{q['rank']:2d} {q['code']} {100 * q['odds']:5.1f}% falls {100 * q['falls']:3.0f}% d{q['day'] or 0:3.0f} | {t['pop'] / 1e6:5.2f}M {t['dens']:6.0f}/mi2 jan {t['jan']:3.0f}F cold {t['cold']:3.0f}d fed {t['fed']:.2f} food/person {t['food']:.2f} {','.join(t['air'])}")
