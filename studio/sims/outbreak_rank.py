"""Turns the 1,000 runs into the numbers the video quotes. Writes data used on screen to episodes/<ep>/results.json."""
import sys, os, glob, pickle, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, usa, geo
from pyproj import Transformer
MON = "January February March April May June July August September October November December".split()


def main(out=None):
    rows, acc, s0 = [], None, None
    for f in sorted(glob.glob(os.path.join(geo.CACHE, "many", "run.*.pkl"))):
        d = pickle.load(open(f, "rb")); rows += d["rows"]; s0 = d["state0"]; acc = d["acc"] if acc is None else [a + b for a, b in zip(acc, d["acc"])]
    S = usa.states(); n = len(rows); big = np.array([r["collapse"] is not None for r in rows]); end = np.array([r["end"] for r in rows]); doy = np.array([r["doy"] for r in rows])
    R = dict(runs=n, took_off=int(big.sum()), fizzled=int((~big).sum()), never_alarm=int(sum(r["alarm"] is None for r in rows)), median_alive=float(np.median(end[big])), p10=float(np.percentile(end[big], 10)), p90=float(np.percentile(end[big], 90)),
             best=float(end[big].max()), worst=float(end[big].min()), fizz_alive=float(np.median(end[~big])), fizz_min=float(end[~big].min()))
    win, summ = (doy < 60) | (doy >= 305), (doy >= 152) & (doy < 244)                       # November to February, June to August
    E = np.minimum(1, np.array([r["state_end"] for r in rows]) / np.maximum(s0, 1)); fell = np.array([r["fell"] for r in rows]); st = []
    for i, (code, name, _) in enumerate(S):
        if code == "DC": continue
        e = E[big, i + 1]; f = fell[big, i + 1]; w = win[big]; m = summ[big]
        st.append(dict(code=code, name=name, odds=float(e.mean()), holds=float((e >= .5).mean()), falls=float(np.isfinite(f).mean()), day=float(np.nanmedian(f)) if np.isfinite(f).any() else None, pop=float(s0[i + 1]),
                       hist=np.histogram(e, bins=10, range=(0, 1.0001))[0].tolist(), most=float((e >= .9).mean()), few=float((e < .1).mean()), winter=float(e[w].mean()), summer=float(e[m].mean())))      # hist: outbreaks by share alive, ten bins
    st.sort(key=lambda q: -q["odds"]); R["states"] = [dict(q, rank=k + 1) for k, q in enumerate(st)]
    mon = np.minimum(11, (doy / 30.42).astype(int)); R["months"] = [dict(month=MON[m], n=int((big & (mon == m)).sum()), median=float(np.median(end[big & (mon == m)])) if (big & (mon == m)).any() else None) for m in range(12)]
    late = lambda r: r["collapse"] is not None and (r["doy"] < 60 or r["doy"] >= 305) and r["alarm"] > 56 and r["z"][8] < 100      # began in winter and looked finished after eight weeks: no alarm, under 100 zombies, waiting for the thaw
    R["dots"] = [[int(r["doy"]), round(r["end"] / 1e6, 2), 2 if late(r) else int(r["collapse"] is not None)] for r in rows]; R["frozen"] = int(sum(bool(late(r)) for r in rows)); R["frozen_most"] = float(max([r["z"][8] for r in rows if late(r)] or [0]))
    # towns: survival odds and how often a zombie ever got there (all runs, all three regions)
    import outbreak_hero as h, outbreak as o
    G = o.load(2); T = []
    for nme, stn, lo, la, pop in h.places():
        k = 1 if la > 50 else 2 if lo < -150 else 0; r = G[k]; x, y = Transformer.from_crs(4326, r["crs"], always_xy=True).transform(lo, la); cx, cy = int((x - r["b"][0]) // r["cell"]), int((r["b"][3] - y) // r["cell"]); H, W = r["pop"].shape
        if not (1 <= cx < W - 1 and 1 <= cy < H - 1): continue
        w = r["pop"][cy - 1:cy + 2, cx - 1:cx + 2]; alive = (acc[k][0][cy - 1:cy + 2, cx - 1:cx + 2] * w).sum() / max(w.sum(), 1) / n; seen = acc[k][1][cy - 1:cy + 2, cx - 1:cx + 2].max() / n; T.append(dict(name=nme, state=stn, lon=lo, lat=la, pop=pop, alive=float(alive), reached=float(seen)))
    T.sort(key=lambda q: (-q["alive"], q["reached"])); R["towns"] = T
    lr = [r for f in sorted(glob.glob(os.path.join(geo.CACHE, "many", "learn25.*.pkl"))) for r in pickle.load(open(f, "rb"))["rows"]]; slow = {r["seed"]: r for r in rows}
    R["pairs"] = [[round(slow[r["seed"]]["end"] / 1e6, 1), round(r["end"] / 1e6, 1)] for r in lr if slow[r["seed"]]["collapse"] is not None]; R["pairs_run"] = len(lr)      # the same outbreak with 45 and with 25 days to learn
    if out: json.dump(R, open(out, "w"))
    return R


if __name__ == "__main__":
    R = main(sys.argv[1] if len(sys.argv) > 1 else None); print({k: (round(v / 1e6, 1) if isinstance(v, float) and v > 1e5 else v) for k, v in R.items() if not isinstance(v, list)})
    print(" ".join(f"{q['rank']}.{q['code']} {100 * q['odds']:.1f}({100*q['falls']:.0f}% d{q['day'] or 0:.0f})" for q in R["states"])); print([(m["month"][:3], m["n"], round((m["median"] or 0) / 1e6, 1)) for m in R["months"]])
    print("safest", [(t["name"], t["state"], round(t["alive"], 3), round(t["reached"], 2), t["pop"]) for t in R["towns"][:26]]); print("worst", [(t["name"], t["state"], round(t["alive"], 3)) for t in R["towns"][-8:]])
