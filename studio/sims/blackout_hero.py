"""The one run that is filmed: every one of the 340,000 dots, step by step, on the 5 km grid. Writes .cache/<tag>/.

    python blackout_hero.py bo_hero                       # power never comes back
    python blackout_hero.py bo_fuel '{"fuel": 30}'        # one thing switched back on
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, blackout as b, geo


def save(tag, on=None, days=180, seed=1, coarse=1, events=60_000_000, step=3):
    t = time.time(); w = b.World("l48", coarse); foods = []; L = w.run(days, seed=seed, on=on, events=events, daily=True, foods=foods, food_step=step); assert not L["full"], "more steps than there was room for"
    d = os.path.join(geo.CACHE, tag); os.makedirs(d, exist_ok=True); E = L["E"]; o = np.lexsort((E[:, 1], E[:, 0])); np.save(f"{d}/ev_agent.npy", E[o, 0].astype(np.int32)); np.save(f"{d}/ev_time.npy", E[o, 1].astype(np.float32)); np.save(f"{d}/ev_cell.npy", E[o, 2].astype(np.int32))
    A = L["A"]; np.savez(f"{d}/people.npz", cell0=A["cell0"], home0=A["home0"], fuel0=A["fuel0"], died=A["died"], cause=A["cause"], org=A["org"], stay=A["stay"], trav=A["trav"]); np.save(f"{d}/food.npy", np.array(foods, np.float32)); np.save(f"{d}/here.npy", L["here"]); np.save(f"{d}/hung.npy", L["hung"])
    np.savez(f"{d}/hist.npz", **{k: L[k] for k in ("alive", "cause", "moving", "walk", "left", "by_origin", "hungry")}); json.dump(dict(days=days, on=on or {}, seed=seed, coarse=coarse, H=w.H, W=w.W, b=list(map(float, w.R["b"])), cell=float(w.R["cell"]), step=step, par=w.p, N=int(L["N"]), steps=len(E)), open(f"{d}/meta.json", "w"))
    print(tag, f"{time.time() - t:.0f} s, {len(E):,} steps"); b.table(L); return L


if __name__ == "__main__": save(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else None, coarse=int(sys.argv[3]) if len(sys.argv) > 3 else 1)
