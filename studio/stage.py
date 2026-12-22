"""The 3D stage: real terrain, satellite colour and people-lights, with a simulation played back on top.

    st = Stage(1920, 1080)
    st.sim("hero_jan")                       # recorded run to play
    img = st.frame(cam, day=32.5, ...)       # uint8 RGB array
Camera: dict(x, y = look-at point in Albers km, w = visible width in km, tilt, turn in degrees).
"""
import os, sys, math
import numpy as np, cv2, moderngl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, usa, basemap
from pyproj import Transformer

_T = {}
def ll(lon, lat, region="l48"):
    """lon/lat -> map km."""
    if region not in _T: _T[region] = Transformer.from_crs(4326, usa.REG[region]["crs"], always_xy=True)
    return tuple(v / 1000 for v in _T[region].transform(lon, lat))
FOV = math.radians(34)

VS = """#version 330
in vec2 g; uniform vec4 box; uniform mat4 mvp; uniform vec4 ext; uniform sampler2D elev; uniform float exag; out vec2 w; out float dep;
void main(){ w = box.xy + g*(box.zw-box.xy); vec2 uv = vec2((w.x-ext.x)/(ext.z-ext.x), (ext.w-w.y)/(ext.w-ext.y));
 float h = max(texture(elev, clamp(uv,0.001,0.999)).r, 0.0)/1000.0*exag; gl_Position = mvp*vec4(w, h, 1.0); dep = gl_Position.w; }"""
FS = """#version 330
in vec2 w; in float dep; out vec4 o;
uniform vec4 ext, sext, pext; uniform sampler2D color, lights, border, pcol, plig, over, simA, simB, act, hl, noise;
uniform float mixf, overA, bord, gold, red, dim, hlA, others, winter, line, t, fogD, fogA, live; uniform vec3 hlC, bg;
const vec3 GOLD = vec3(1.0,0.74,0.36); const vec3 ice = vec3(0.42,0.78,1.0);
void main(){
  vec2 uv = vec2((w.x-ext.x)/(ext.z-ext.x), (ext.w-w.y)/(ext.w-ext.y));
  if(uv.x<0.0||uv.y<0.0||uv.x>1.0||uv.y>1.0){ o = vec4(bg,1.0); return; }
  vec3 c = texture(color, uv).rgb; float L = texture(lights, uv).r;
#ifdef PATCH
  { vec2 pu = vec2((w.x-pext.x)/(pext.z-pext.x), (pext.w-w.y)/(pext.w-pext.y)); vec2 e = min(pu,1.0-pu); float pin = smoothstep(0.0,0.09,min(e.x,e.y));
    if(pin>0.0){ c = mix(c, texture(pcol,pu).rgb, pin); L = mix(L, texture(plig,pu).r, pin);} }
#endif
  c *= dim; vec2 su = vec2((w.x-sext.x)/(sext.z-sext.x), (sext.w-w.y)/(sext.w-sext.y)); vec4 H = texture(hl, uv); float us = H.g;
  float n1 = texture(noise, w*0.0021+vec2(t*0.006,-t*0.004)).r, n2 = texture(noise, w*0.0083-vec2(t*0.013,t*0.008)).r, n = n1*0.6+n2*0.4;
  float ratio = 1.0, z = 0.0, soft = 0.0, fz = 0.0;
#ifdef COLD
  fz = 1.0 - texture(act, su).r;
  c = mix(c, c*0.80+vec3(0.105,0.135,0.17)*(0.35+0.9*dot(c,vec3(0.33))*3.0), winter*smoothstep(0.35,1.0,fz)*0.62*us);
#endif
#ifdef SIM
  { vec2 wp = su + (vec2(texture(noise, w*0.0061+0.37).r, texture(noise, w*0.0057+0.71).r)-0.5)*vec2(0.0125,0.0200);
    float pr = mix(texture(simA,wp).r, texture(simB,wp).r, mixf); vec2 zw = mix(texture(simA,wp).gb, texture(simB,wp).gb, mixf)*6.375; float zq = mix(zw.x, zw.y, 0.72); float edge = smoothstep(0.35, 1.9, zw.y);
    ratio = pow(10.0, clamp((pr*255.0-170.0)/40.0,-3.0,1.5)); z = smoothstep(0.25,4.7,mix(zw.x,zw.y,0.35))*us; soft = smoothstep(0.25,4.7,zq)*edge*us; }
#endif
  float al = smoothstep(0.02,0.75,ratio)*live, lost = 1.0-smoothstep(0.02,0.45,ratio); c *= mix(1.0,0.42,lost*us);
  float lp = pow(L,1.55); vec3 g = GOLD*lp*al*gold*(0.92+0.35*clamp(log(max(ratio,1.0))/1.6,0.0,1.3));
#ifdef SIM
  { float zz = soft*soft, glow = zz*(0.30+0.55*n) + z*lp*1.5*(0.55+0.45*n), fzz = smoothstep(0.55,0.97,fz);
    vec3 hot = mix(vec3(0.85,0.035,0.030), vec3(1.0,0.30,0.06), smoothstep(0.45,1.15,glow));
    vec3 inf = mix(hot*glow, ice*(zz*0.20+z*lp*0.55), fzz)*red; float cover = zz*(1.0-fzz)*red;
    c = c*(1.0-0.45*min(cover,1.0)) + g*(1.0-0.75*min(cover,1.0)) + inf; }
#else
  c += g;
#endif
#ifdef COLD
  if(line>0.0){ vec2 e = 3.0/vec2(textureSize(act,0));      // slope measured over a few cells, so the line keeps one width and flat areas do not speckle
    vec2 gr = vec2(texture(act, su+vec2(e.x,0)).r-texture(act, su-vec2(e.x,0)).r, texture(act, su+vec2(0,e.y)).r-texture(act, su-vec2(0,e.y)).r)/(2.0*e);
    float d = abs(fz-0.5)/max(1.15*length(vec2(dot(gr,dFdx(su)),dot(gr,dFdy(su)))),1e-4); c += ice*line*(exp(-d*d*0.18)*0.95 + exp(-d*d*0.004)*0.22)*smoothstep(0.3,0.8,us); }
#endif
#ifdef OVER
  { vec4 q = texture(over, uv); c = mix(c, q.rgb, q.a*overA); }
#endif
  c = mix(c, vec3(0.80,0.86,0.92), texture(border, uv).r*bord);
#ifdef HL
  { float h = H.r, hm = smoothstep(0.42,0.58,h), ed = exp(-pow((h-0.5)/0.17,2.0))*step(0.02,h)*step(h,0.98);
    c = mix(c, c*others, (1.0-hm)*hlA); c += hlC*(hm*0.10 + ed*0.85)*hlA; }
#endif
  float f = (1.0-exp(-pow(max(dep-fogD,0.0)/fogD,2.0)*1.6))*fogA; vec2 eu = min(uv,1.0-uv);
  o = vec4(mix(bg, mix(c, bg, f), smoothstep(0.0,0.03,min(eu.x,eu.y))),1.0); }"""


def look(cam, W, H):
    """Model-view-projection for a tilted map camera, plus the ground box it sees."""
    w, tilt, turn = cam["w"], math.radians(cam.get("tilt", 0)), math.radians(cam.get("turn", 0))
    d = w / 2 / math.tan(FOV / 2); asp = W / H
    f = np.array([math.sin(turn), math.cos(turn), 0]); up = np.array([0, 0, 1.0]); tgt = np.array([cam["x"], cam["y"], cam.get("z", 0.0)])
    eye = tgt - f * d * math.sin(tilt) + up * d * math.cos(tilt); fw = (tgt - eye) / d
    r = np.array([math.cos(turn), -math.sin(turn), 0]); u = np.cross(r, fw)
    V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = r, u, -fw; V[:3, 3] = -V[:3, :3] @ eye
    n, fr = d * .05, d * 12; s = 1 / math.tan(FOV / 2)                                  # horizontal field of view
    M = np.array([[s, 0, 0, 0], [0, s * asp, 0, 0], [0, 0, -(fr + n) / (fr - n), -2 * fr * n / (fr - n)], [0, 0, -1, 0]]) @ V
    pts = []; iV = np.linalg.inv(M)
    for x in (-1.06, 1.06):
        for y in (-1.12, 1.12):
            a, b = iV @ [x, y, -1, 1], iV @ [x, y, 1, 1]; a, b = a[:3] / a[3], b[:3] / b[3]; k = a[2] / (a[2] - b[2]) if a[2] != b[2] else 9
            p = a + (b - a) * (k if 0 < k < 1 else 1); v = p - eye; L = np.hypot(*v[:2]); lim = d * 5.5
            pts.append(eye[:2] + v[:2] * (min(1, lim / L) if L else 1))
    pts = np.array(pts); return M, (*pts.min(0), *pts.max(0)), eye, d


class Stage:
    def __init__(self, W=1920, H=1080, samples=0, grid=(560, 340), region="l48"):
        self.W, self.H, self.region = W, H, region; self.ctx = c = moderngl.create_standalone_context(backend="egl"); d = basemap.build(region)
        self.ext = tuple(v / 1000 for v in basemap.REG[region][0]); self.sext = tuple(v / 1000 for v in usa.REG[region]["b"]); self.kmpx = basemap.REG[region][1] / 1000
        self.progs = {}; gx, gy = grid
        v = np.stack(np.meshgrid(np.linspace(0, 1, gx), np.linspace(0, 1, gy)), -1).reshape(-1, 2).astype("f4")
        i = np.arange(gx * gy).reshape(gy, gx); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1).astype("i4")
        flat = np.array([[0, 0], [1, 0], [0, 1], [1, 1]], "f4"); self.buf = (c.buffer(v.tobytes()), c.buffer(q.tobytes()), c.buffer(flat.tobytes()), c.buffer(np.array([0, 1, 2, 2, 1, 3], "i4").tobytes()))
        self.unit = {}; self.tex = {}
        self._t("color", cv2.imread(f"{d}/color.png")[..., ::-1]); self._t("lights", cv2.imread(f"{d}/lights.png", -1), dt="f2"); self._t("border", cv2.imread(f"{d}/border.png", 0))
        z = np.load(f"{d}/elev.npy"); self.elev = z; self._t("elev", cv2.resize(z, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).astype("f4"), dt="f4", mip=False)
        self.state = cv2.imread(f"{d}/state.png", 0); self._hl = None
        one = np.zeros((4, 4, 3), np.uint8); self._t("pcol", one); self._t("plig", one[..., 0]); self.patch = None
        self._t("noise", self._noise(512), wrap=True); self._t("act", np.ones((4, 4), "f4"), dt="f4", mip=False)
        self._t("simA", np.zeros((4, 4, 3), np.uint8)); self._t("simB", np.zeros((4, 4, 3), np.uint8)); self.run = None
        self.fbo = c.framebuffer([c.renderbuffer((W, H), 3)], c.depth_renderbuffer((W, H))); self.ms = None
        if samples: self.ms = c.framebuffer([c.renderbuffer((W, H), 3, samples=samples)], c.depth_renderbuffer((W, H), samples=samples))
        c.enable(moderngl.DEPTH_TEST); yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot((xx / W - .5) * 1.0, (yy / H - .5) * .9)
        self.vig = (1 - .55 * np.clip((r - .34) / .42, 0, 1) ** 1.7)[..., None].astype(np.float32)

    def _noise(self, n):
        rng = np.random.default_rng(4); a = np.zeros((n, n), np.float32)
        for k, w in ((8, .5), (16, .27), (32, .15), (64, .08)):
            g = rng.random((k, k)).astype(np.float32); g = np.pad(g, 2, mode="wrap"); q = n // k; b = cv2.resize(g, None, fx=q, fy=q, interpolation=cv2.INTER_CUBIC)[2 * q:-2 * q, 2 * q:-2 * q]; a += b * w
        a = (a - a.min()) / (a.max() - a.min()); return (a * 255).astype(np.uint8)

    def _t(self, name, a, dt=None, mip=True, wrap=False):
        a = np.ascontiguousarray(a); h, w = a.shape[:2]; ch = a.shape[2] if a.ndim == 3 else 1
        if dt == "f2": a = (a.astype(np.float32) / 65535).astype(np.float16)
        o = self.tex.get(name)
        if o is not None and o.size == (w, h) and o.components == ch: o.write(a.tobytes())
        else:
            if o is not None: o.release()
            o = self.ctx.texture((w, h), ch, a.tobytes(), dtype=dt or "f1", alignment=1); self.tex[name] = o
        o.repeat_x = o.repeat_y = wrap
        if mip and min(w, h) > 64 and name not in ("simA", "simB", "act"): o.build_mipmaps(); o.filter = (moderngl.LINEAR_MIPMAP_NEAREST, moderngl.LINEAR)
        else: o.filter = (moderngl.LINEAR, moderngl.LINEAR)
        o.use(self.unit.setdefault(name, len(self.unit)))

    def _prog(self, flags):
        """Compile a shader with only the layers this shot needs."""
        if flags not in self.progs:
            p = self.ctx.program(vertex_shader=VS, fragment_shader=FS.replace("#version 330", "#version 330\n" + "".join(f"#define {f}\n" for f in flags)))
            b = self.buf; self.progs[flags] = (p, self.ctx.vertex_array(p, [(b[0], "2f", "g")], b[1]), self.ctx.vertex_array(p, [(b[2], "2f", "g")], b[3]))
        return self.progs[flags]

    def sim(self, tag):
        """Load a recorded run (see sims/outbreak_hero.py)."""
        with self.ctx: return self._sim(tag)

    def _sim(self, tag):
        if self.run and self.run["tag"] == tag: return self.run
        d = os.path.join(geo.CACHE, tag); f = np.load(f"{d}/{self.region}.npy", mmap_mode="r"); import pickle
        self.run = dict(tag=tag, t=np.load(f"{d}/t.npy"), f=f, log=pickle.load(open(f"{d}/log.pkl", "rb")), a=-1, b=-1, m=None)
        f0 = np.array(f[0, 0]); w0 = np.maximum(f0.astype(np.float32), .5); self.run.update(f0=f0.astype(np.float32), w0=w0, wb=cv2.GaussianBlur(w0, (0, 0), 5.0)); self.temp = usa.build(self.region)["temp"]; return self.run

    def _day(self, day, doy):
        r = self.run
        if r is not None:
            t = r["t"]; i = int(np.clip(np.searchsorted(t, day, "right") - 1, 0, len(t) - 2)); self.mixf = float(np.clip((day - t[i]) / (t[i + 1] - t[i]), 0, 1))
            if r["a"] != i:
                for nme, k in (("simA", i), ("simB", i + 1)):
                    q = np.array(np.moveaxis(r["f"][k], 0, -1)); w = cv2.GaussianBlur(cv2.GaussianBlur(q[..., 1], (0, 0), 3.2), (0, 0), 3.2); q[..., 1] = cv2.GaussianBlur(q[..., 1], (0, 0), 1.6); d = q[..., 0].astype(np.float32) - r["f0"]; d = cv2.GaussianBlur(d * r["w0"], (0, 0), 5.0) / r["wb"]
                    self._t(nme, np.dstack([np.clip(170 + d, 0, 255).astype(np.uint8), q[..., 1], w]))      # r: people now vs start (log, smoothed), g: zombies, b: zombies smoothed
                r["a"] = i
        key = round(doy * 2) / 2
        if getattr(self, "_act", None) != key:
            if not hasattr(self, "temp"): self.temp = usa.build(self.region)["temp"]
            m = (doy % 365) / 365 * 12 - .5; i = int(math.floor(m)); f = m - i; T = self.temp[i % 12] * (1 - f) + self.temp[(i + 1) % 12] * f
            T = cv2.GaussianBlur(T, (0, 0), 3.0); self._t("act", np.clip((T + 3) / 8, 0, 1).astype("f4"), dt="f4", mip=False); self._act = key

    def highlight(self, ids):
        ids = tuple(ids) if ids else ()
        if ids != self._hl:
            m = np.isin(self.state, ids).astype(np.uint8) * 255 if ids else np.zeros_like(self.state); m = cv2.resize(m, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
            us = cv2.resize((self.state > 0).astype(np.uint8) * 255, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
            self._t("hl", np.stack([cv2.GaussianBlur(m, (0, 0), 1.6), us], -1)); self._hl = ids

    def set_patch(self, name):
        """High-detail area made by patch.py: colour, lights and its box in Albers km."""
        if name == self.patch: return
        self.patch = name
        if name:
            d = os.path.join(geo.CACHE, "patch_" + name); self._t("pcol", cv2.imread(f"{d}/color.png")[..., ::-1]); self._t("plig", cv2.imread(f"{d}/lights.png", 0)); self.pext = tuple(np.load(f"{d}/ext.npy"))

    def set_over(self, name):
        """Full-map RGBA layer from .cache/over_<name>.png (roads, rivers, temperature ...), drawn on the terrain."""
        if getattr(self, "_over", None) != name:
            a = cv2.imread(os.path.join(geo.CACHE, f"over_{name}.png"), cv2.IMREAD_UNCHANGED); self._t("over", cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA)); self._over = name

    def frame(self, cam, **k):
        """Render one frame (see _frame for the options). Several stages can be open at once."""
        with self.ctx: return self._frame(cam, **k)

    def _frame(self, cam, day=0.0, doy=None, t=0.0, gold=1.0, red=1.0, border=.22, dim=1.0, winter=0.0, line=0.0, hl=None, hlA=0.0, hlC=(1, .78, .35), others=.5, exag=None, sim=True, live=1.0, bloom=.55, patch=None, fog=1.0, vignette=1.0, over=None, overA=0.0):
        M, box, eye, d = look(cam, self.W, self.H); self.M = M; tilt = cam.get("tilt", 0); self.mixf = 0.0
        flags = tuple(k for k, v in (("PATCH", patch), ("OVER", over and overA > 0), ("SIM", sim and self.run), ("COLD", winter or line or (sim and self.run)), ("HL", hl and hlA)) if v)
        if doy is None: doy = day + (self.run["log"]["doy0"] if self.run else 0)
        self._day(day, doy); self.highlight(hl); self.set_patch(patch)
        if over and overA > 0: self.set_over(over)
        X0, Y0, X1, Y1 = self.ext; ex = exag if exag is not None else np.interp(cam["w"], [15, 60, 300, 1200, 4500], [1.4, 2.0, 4.5, 11, 24]); self.exag = ex
        P, mesh, quad = self._prog(flags); bx = (max(box[0], X0 - 400), max(box[1], Y0 - 400), min(box[2], X1 + 400), min(box[3], Y1 + 400))
        P["mvp"].write(M.T.astype("f4").tobytes())
        for k, v in dict(self.unit, box=bx, ext=self.ext, sext=self.sext, overA=overA, pext=self.pext if patch else (0, 0, 1, 1), mixf=self.mixf, exag=ex, bord=border, gold=gold, red=red, dim=dim, hlA=hlA, others=others, winter=winter, line=line, t=t, fogD=d * 1.35, fogA=fog if tilt > 1 else 0.0,
                         live=live, hlC=tuple(hlC), bg=(.012, .018, .030)).items():
            if k in P: P[k] = v
        f = self.ms or self.fbo; f.use(); self.ctx.clear(.012, .018, .030); (mesh if tilt > 1 else quad).render(moderngl.TRIANGLES)
        if self.ms: self.ctx.copy_framebuffer(self.fbo, self.ms)
        a = np.frombuffer(self.fbo.read(components=3), np.uint8).reshape(self.H, self.W, 3)[::-1]
        if bloom or vignette:
            s = cv2.resize(a, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA).astype(np.float32); hi = np.clip(s - 70, 0, 255)
            b = cv2.GaussianBlur(hi, (0, 0), 4) * .75 + cv2.GaussianBlur(hi, (0, 0), 15) * .55
            b = cv2.resize(b, (self.W, self.H), interpolation=cv2.INTER_LINEAR); x = a.astype(np.float32); x += b * bloom
            if vignette: x *= self.vig if vignette == 1 else 1 - (1 - self.vig) * vignette
            a = np.clip(x, 0, 255, out=x).astype(np.uint8)
        return a

    def to_screen(self, x, y, lift=True):
        """Albers km -> pixel position in the last frame (terrain height included)."""
        h = 0.0
        if lift:
            i, j = int((self.ext[3] - y) / self.kmpx), int((x - self.ext[0]) / self.kmpx); h = max(0.0, float(self.elev[np.clip(i, 0, self.elev.shape[0] - 1), np.clip(j, 0, self.elev.shape[1] - 1)])) / 1000 * self.exag
        p = self.M @ [x, y, h, 1]; return ((p[0] / p[3] * .5 + .5) * self.W, (.5 - p[1] / p[3] * .5) * self.H, p[3] > 0)
