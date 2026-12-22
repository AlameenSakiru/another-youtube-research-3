"""Data layers drawn on the terrain: highways, rivers, January temperature, farmland. Each is a transparent PNG covering the full US map."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, usa, basemap
EXT, PX = basemap.REG["l48"][:2]; W, H = (EXT[2] - EXT[0]) // PX, (EXT[3] - EXT[1]) // PX
px = lambda q: np.round(((q - [EXT[0], EXT[3]]) / [PX, -PX] - .5) * 16).astype(np.int32)


def save(name, rgb, a): cv2.imwrite(os.path.join(geo.CACHE, f"over_{name}.png"), np.dstack([np.broadcast_to(np.array(rgb[::-1], np.uint8), a.shape + (3,)) if not isinstance(rgb, np.ndarray) else rgb[..., ::-1], a.astype(np.uint8)]))


def roads():
    a = np.zeros((H, W), np.uint8); us = basemap.usa_states_fine(W, H) > 0
    for cls, q in usa.roads("l48")[1]:
        w, v = dict(Interstate=(3, 255), Federal=(2, 170), State=(1, 105)).get(cls, (1, 60)); b = np.zeros_like(a) if False else a
        cv2.polylines(b, [px(q)], False, int(v), w, cv2.LINE_AA, 4)
    save("roads", (255, 214, 150), a * us)


def rivers(fine=False):
    import shapefile
    from pyproj import Transformer
    a = np.zeros((H, W), np.uint8); t = Transformer.from_crs(4326, "EPSG:5070", always_xy=True); us = basemap.usa_states_fine(W, H) > 0
    r = shapefile.Reader(geo.natural_earth("rivers_lake_centerlines", kind="physical"), encoding="utf-8"); f = [q[0] for q in r.fields[1:]]
    for s in r.iterShapeRecords():
        if not s.shape.points: continue
        b = s.shape.bbox; k = dict(zip(f, s.record)).get("scalerank") or 9
        if b[2] < -126 or b[0] > -66 or b[3] < 24 or b[1] > 50 or k > 7: continue
        p = np.asarray(s.shape.points); parts = list(s.shape.parts) + [len(p)]
        for i, j in zip(parts[:-1], parts[1:]):
            q = np.stack(t.transform(p[i:j, 0], p[i:j, 1]), 1)
            if np.isfinite(q).all() and len(q) > 1: cv2.polylines(a, [px(q)], False, 255, (2 if k <= 6 else 1) if fine else (5 if k <= 6 else 3), cv2.LINE_AA, 4)
    save("rivers_fine" if fine else "rivers", (92, 184, 255), a * us)


def rivers_fine(): rivers(True)


def field(a, how=cv2.INTER_CUBIC):
    """Simulation-grid array -> full map size."""
    x0, y0, x1, y1 = usa.REG["l48"]["b"]; o = np.zeros((H, W), np.float32); s = cv2.resize(a.astype(np.float32), (int((x1 - x0) / PX), int((y1 - y0) / PX)), interpolation=how)
    i, j = int((EXT[3] - y1) / PX), int((x0 - EXT[0]) / PX); o[i:i + s.shape[0], j:j + s.shape[1]] = s; return o


def ramp(v, stops):
    t, c = zip(*stops); c = np.array([[int(x[k:k + 2], 16) for k in (1, 3, 5)] for x in c], float); return np.stack([np.interp(v, t, c[:, k]) for k in range(3)], -1).astype(np.uint8)


def temperature():
    g = usa.build("l48"); t = field(cv2.GaussianBlur(g["temp"][0], (0, 0), 1.5)); us = basemap.usa_states_fine(W, H) > 0
    save("temp", ramp(t, [(-16, "#EAF6FF"), (-9, "#7CC4F5"), (-3, "#2E86C9"), (1, "#1C3E63"), (5, "#4A2B24"), (10, "#A8452B"), (18, "#F08A3C")]), 205 * us)


def farmland():
    g = usa.build("l48"); c = np.clip(field(g["crop"]) * 1.25, 0, 1); us = basemap.usa_states_fine(W, H) > 0; save("farm", (120, 205, 96), (c ** .8 * 215) * us)


if __name__ == "__main__":
    for n in sys.argv[1:] or ("roads", "rivers", "rivers_fine", "temperature", "farmland"): globals()[n](); print(n)
