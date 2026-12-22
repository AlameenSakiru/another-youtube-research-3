"""1,000 outbreaks: random patient zero (any person in the US), random day of the year. Workers append results as they go.

    python outbreak_many.py 0 4 1000                       # worker 0 of 4 -> .cache/many/run.0.pkl
    python outbreak_many.py 0 4 200 '{"learn":25}' learn25  # same patient zeros and dates, one rule changed -> .cache/many/learn25.0.pkl
    python outbreak_many.py wall 36                        # small recordings of the first 36 for the wall-of-maps shot
"""
import sys, os, pickle, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, outbreak as o


def worker(k, n, total, out, par=None):
    w = o.World(2, par); acc = [np.zeros((2,) + r["pop"].shape, np.float32) for r in w.R]; rows = []
    for seed in range(k, total, n):
        rng = np.random.default_rng(10_000 + seed); doy = int(rng.integers(0, 365)); L = w.run(seed=seed, start=None, doy0=doy)
        for i, r in enumerate(w.R):
            acc[i][0] += np.minimum(1, L["S"][i] / np.maximum(r["pop"], 1e-9)); acc[i][1] += L["seen"][i]
        sel = [min(d, len(L["alive"]) - 1) for d in range(0, 365, 7)]
        rows.append(dict(seed=seed, doy=doy, origin=L["origin"], alarm=L["alarm"], grounded=L["grounded"], collapse=L["collapse"], reopened=L["reopened"], flights=len(L["flights"]),
                         starved=L["starved"], alive=L["alive"][sel].astype(np.float32), z=L["zombies"][sel].astype(np.float32), peak=float(L["zombies"].max()), end=float(L["alive"][-1]),
                         state_end=L["state_alive"][-1].astype(np.float32), fell=L["fell"].astype(np.float32), last=float(L["day"][-1])))
        if len(rows) % 5 == 0 or seed + n >= total:
            pickle.dump(dict(rows=rows, acc=acc, state0=L["state0"]), open(f"{out}.{k}.tmp", "wb")); os.replace(f"{out}.{k}.tmp", f"{out}.{k}.pkl")
            print(k, len(rows), time.strftime("%H:%M:%S"), flush=True)


def wall(k, n, total, every=3):
    """People and zombies on a 20 km grid every few days, for playing many outbreaks side by side."""
    w = o.World(2); d = os.path.join(o.geo.CACHE, "many"); code = lambda a: np.clip(np.rint(40 * np.log10(np.maximum(a, 0) + 1)), 0, 255).astype(np.uint8)
    half = lambda a: a[:a.shape[0] // 2 * 2, :a.shape[1] // 2 * 2].reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).sum((1, 3))
    for seed in range(k, total, n):
        f = os.path.join(d, f"wall_{seed:03d}.npz"); buf = []
        if os.path.exists(f): continue
        def hook(t, S, E, Z, D, F, A):
            if abs(t / every - round(t / every)) < 1e-6: buf.append(np.stack([code(half(S[0])), code(half(Z[0] + E[0]))]))
        rng = np.random.default_rng(10_000 + seed); doy = int(rng.integers(0, 365)); L = w.run(seed=seed, start=None, doy0=doy, hook=hook)
        np.savez_compressed(f, f=np.stack(buf), doy=doy, origin=np.array(L["origin"], dtype=object), alive=L["alive"], every=every); print("wall", seed, len(buf), time.strftime("%H:%M:%S"), flush=True)


if __name__ == "__main__":
    os.makedirs(os.path.join(o.geo.CACHE, "many"), exist_ok=True)
    if sys.argv[1] == "wall": wall(int(sys.argv[3]) if len(sys.argv) > 3 else 0, int(sys.argv[4]) if len(sys.argv) > 4 else 1, int(sys.argv[2]))
    else:
        k, n, total = map(int, sys.argv[1:4]); par = json.loads(sys.argv[4]) if len(sys.argv) > 4 else None; worker(k, n, total, os.path.join(o.geo.CACHE, "many", sys.argv[5] if len(sys.argv) > 5 else "run"), par)
