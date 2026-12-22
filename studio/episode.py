"""Turns an episode script into a finished video.

An episode is a folder with episode.py that defines SCENES (narration lines + a draw function each), a MUSIC plan and META.
    python studio/episode.py episodes/001-zombie-outbreak voice      # record or synthesise narration, build the timeline
    python studio/episode.py episodes/001-zombie-outbreak still 95   # one frame at 95 s, to check a shot
    python studio/episode.py episodes/001-zombie-outbreak audio      # narration + music + effects
    python studio/episode.py episodes/001-zombie-outbreak render     # all frames (parallel), then the final mp4 and captions
    python studio/episode.py episodes/001-zombie-outbreak script     # SCRIPT.md: every line with its id, for recording your own voice
A Short is a single script: python studio/episode.py episodes/001-zombie-outbreak/shorts/freeze-line.py voice
"""
import os, sys, json, re, time, subprocess, importlib.util, math, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if os.environ.get("LP_NUM_THREADS") == "1": import cv2; cv2.setNumThreads(1)      # one thread per render worker, one worker per core
FPS = 24; SR = 48000


class Scene:
    """id, narration lines, draw(S) -> Ui or RGB frame. pre/post: silence before/after; gaps: {line: extra pause after it}; fx: [(line, offset s, name, gain dB)]; line is a number, or "e1" for the end of line 1."""
    def __init__(self, id, lines, draw, pre=.25, post=.35, gap=.22, gaps=None, fx=(), speed=1.0, min=0):
        self.id, self.lines, self.draw, self.pre, self.post, self.gap, self.gaps, self.fx, self.speed, self.min = id, list(lines), draw, pre, post, gap, gaps or {}, list(fx), speed, min


class At:
    """What a draw function sees: t (seconds into the scene), T (scene length) and helpers tied to the narration."""
    def __init__(self, sc, tl, t): self.sc, self.tl, self.t, self.T, self.L = sc, tl, t, tl["dur"], tl["lines"]
    def s(self, i): return self.L[i][0]                                  # line i starts
    def e(self, i): return self.L[i][1]                                  # line i ends
    def on(self, i, off=0.0, d=.5):
        """0 -> 1 as line i begins (plus off seconds)."""
        x = (self.t - self.L[i][0] - off) / d; x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
    def w(self, i, word, nth=0):
        """When a word is spoken in line i: aligned to the audio, or estimated from its position in the text."""
        s = re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", self.sc.lines[i])).strip(); k = -1
        for _ in range(nth + 1): k = s.lower().index(word.lower(), k + 1)
        a, b = self.L[i]; W = self.tl.get("words", {}).get(str(i))
        return a + W[s[:k + 1].count(" ")][0] if W else a + (b - a) * k / max(1, len(s))
    def at(self, i, word, d=.4, nth=0, off=0.0): x = max(0.0, min(1.0, (self.t - self.w(i, word, nth) - off) / d)); return x * x * (3 - 2 * x)
    @property
    def u(self): return self.t / self.T                                  # 0..1 through the scene


def load(ep):
    """An episode folder, or a single script inside it such as episodes/001-x/shorts/freeze-line.py."""
    ep = os.path.abspath(ep); one = ep.endswith(".py"); f = ep if one else os.path.join(ep, "episode.py"); spec = importlib.util.spec_from_file_location("ep", f); m = importlib.util.module_from_spec(spec); sys.modules["ep"] = m; spec.loader.exec_module(m); m.DIR = ep[:-3] if one else ep
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); tag = os.path.relpath(m.DIR, os.path.join(root, "episodes")).replace(os.sep, "_"); m.BUILD = os.path.join(root, ".cache", "build", tag); os.makedirs(m.BUILD, exist_ok=True); m.FPS = m.META.get("fps", FPS); return m


def _say(a):
    import voice, align
    r = voice.line(*a)
    if r is None: return len(a[2]) / 15.5, None                      # draft: not recorded yet, so guess the length
    x, sr = r; t = re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", a[2])).strip(); return len(x) / sr, align.words(t, x, sr)


def build_voice(m, workers=None, draft=False):
    """Synthesise every line, lay them on a timeline and write timeline.json + narration.wav. draft: only use lines that are already recorded."""
    from concurrent.futures import ProcessPoolExecutor
    import voice, soundfile as sf
    from scipy.signal import resample_poly; workers = workers or int(os.environ.get("WORKERS", os.cpu_count()))
    own = sum(voice.split_take(m.DIR, s.id, s.lines) for s in m.SCENES); print(own, "lines from your own scene recordings") if own else None      # voice/<scene id>.m4a, if any
    jobs = [(m.DIR, f"{s.id}_{i:02d}", l, s.speed, draft) for s in m.SCENES for i, l in enumerate(s.lines)]
    with ProcessPoolExecutor(workers) as ex: D = dict(zip([j[1] for j in jobs], ex.map(_say, jobs)))
    t, tl = 0.0, []
    for s in m.SCENES:
        c = s.pre; L = []
        for i, l in enumerate(s.lines): d = D[f"{s.id}_{i:02d}"][0]; L.append((round(c, 3), round(c + d, 3))); c += d + (s.gap + s.gaps.get(i, 0) if i < len(s.lines) - 1 else 0)
        n = max(1, int(math.ceil(max(c + s.post, s.min) * m.FPS))); tl.append(dict(id=s.id, start=round(t, 4), dur=n / m.FPS, frames=n, lines=L, ready=all(D[f"{s.id}_{i:02d}"][1] is not None and not l.startswith("@") for i, l in enumerate(s.lines)), words={str(i): D[f"{s.id}_{i:02d}"][1] for i in range(len(s.lines)) if D[f"{s.id}_{i:02d}"][1]})); t += n / m.FPS
    v = np.zeros(int(t * SR) + SR, np.float32)
    for s, q in zip(m.SCENES, tl):
        for i, l in enumerate(s.lines):
            r = voice.line(m.DIR, f"{s.id}_{i:02d}", l, s.speed, draft)
            if r is None: continue
            x, sr = r; x = resample_poly(x, SR // 1000, sr // 1000); a = int((q["start"] + q["lines"][i][0]) * SR); v[a:a + len(x)] += x[:len(v) - a]
    sf.write(os.path.join(m.BUILD, "vo_raw.wav"), v, SR); voice.polish(os.path.join(m.BUILD, "vo_raw.wav"), os.path.join(m.BUILD, "vo.wav")); f = os.path.join(m.BUILD, "timeline.json"); open(f + ".new", "w").write(json.dumps(tl)); os.replace(f + ".new", f)
    words = sum(len(l.split()) for s in m.SCENES for l in s.lines); print(f"{len(jobs)} lines, {words} words, {t / 60:.1f} min ({words / t * 60:.0f} wpm), {sum(v[1] is None for v in D.values())} lines without word timing")
    return tl


def clock(t): return f"{int(t // 60)}:{int(t % 60):02d}"


def script(m, path):
    """The lines with their ids, laid out for reading aloud into a phone."""
    tl = timeline(m); rel = os.path.relpath(m.DIR, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); T = tl[-1]["start"] + tl[-1]["dur"]
    o = [f"# Script: {m.META['title']}", "", f"{T / 60:.1f} minutes. This file is written by `python studio/episode.py {rel} script`, so change the words in the episode's code, not here.", "", "## Recording it in your own voice", "",
         "1. Use a quiet room with soft furnishings, phone about a hand's width from your mouth, in a voice-memo app.", "2. Make **one recording per scene**. Read its lines in order, with a short pause between them.", f"3. Name each file after the scene, for example `{m.SCENES[0].id}.m4a`, and put it in `{rel}/voice/`.",
         f"4. Stumbled? Record that line again on its own and name it after the line, for example `{m.SCENES[0].id}_01.m4a`.", "5. Run `voice`, `audio` and `render` again. Pictures re-time themselves to your reading. Scenes you skip keep the built-in voice, so record all of them.", ""]
    for s, q in zip(m.SCENES, tl):
        if s.lines: o += [f"## {s.id}  ({clock(q['start'])})", ""] + [f"`{s.id}_{i:02d}` {l}\n" for i, l in enumerate(s.lines)]
    open(path, "w").write("\n".join(o).rstrip() + "\n"); up = os.path.join(m.DIR, "UPLOAD.md"); C = m.META.get("chapters", {})
    if C and os.path.exists(up):                                         # keep the chapter times in the upload sheet in step with the cut
        c = "\n".join(f"{clock(q['start'])} {C[q['id']]}" for q in tl if q["id"] in C); x = open(up).read(); open(up, "w").write(re.sub(r"(?s)(CHAPTERS\n).*?(?=\n\n)", lambda g: g.group(1) + c, x, count=1))


def timeline(m): return json.load(open(os.path.join(m.BUILD, "timeline.json")))


def _cue(a):
    import score
    return score.cue(a[0], seed=a[1])


def build_audio(m, workers=None):
    """Narration + ducked score + effects, mastered to YouTube loudness (-14 LUFS)."""
    import score, soundfile as sf
    from concurrent.futures import ProcessPoolExecutor
    from scipy.ndimage import maximum_filter1d, uniform_filter1d; workers = workers or int(os.environ.get("WORKERS", os.cpu_count()))
    tl = timeline(m); ix = {q["id"]: q for q in tl}; T = tl[-1]["start"] + tl[-1]["dur"]; n = int(T * SR); vo, _ = sf.read(os.path.join(m.BUILD, "vo.wav"), dtype="float32"); vo = np.pad(vo, (0, max(0, n - len(vo))))[:n]
    mus = np.zeros((n, 2), np.float32); fx = np.zeros((n, 2), np.float32); jobs = []
    def when(x, end):
        """A scene id (its start or end), or (scene, "s1" / "e1", offset): the moment line 1 starts or ends."""
        if isinstance(x, str): return ix[x]["start"] + (ix[x]["dur"] if end else 0)
        return ix[x[0]]["start"] + ix[x[0]]["lines"][int(x[1][1:])]["se".index(x[1][0])] + x[2]
    for k, c in enumerate(m.MUSIC):
        a = when(c["from"], False) + c.get("off", 0); b = when(c["to"], True) + c.get("tail", 1.2 if isinstance(c["to"], str) else 0); d = min(b, T) - a; q = {j: v for j, v in c.items() if j not in ("from", "to", "off", "tail", "gain")}
        q["dur"] = d; q = {j: ([(x * d if x <= 1.0 and c.get("rel", True) else x, y) for x, y in v] if isinstance(v, list) and v and isinstance(v[0], tuple) and j not in ("motif", "hits") else v) for j, v in q.items()}
        jobs.append((q, k + m.META.get("seed", 1), a, c.get("gain", 0)))
    with ProcessPoolExecutor(workers) as ex: C = list(ex.map(_cue, [j[:2] for j in jobs]))
    for x, (_, _, a, g) in zip(C, jobs):
        r = np.sqrt((x ** 2).mean()) + 1e-9; x = x * (10 ** ((-21 + g) / 20) / r); i = int(a * SR); L = min(len(x), n - i); mus[i:i + L] += x[:L]
    for s, q in zip(m.SCENES, tl):
        for ln, off, name, db in s.fx:
            nm, *arg = name.split(":"); x = score.fx(nm, seed=zlib.crc32(f"{s.id}{ln}{off}".encode()) % 999, **({"d": float(arg[0])} if arg else {})) * 10 ** (db / 20); base = q["lines"][ln][0] if isinstance(ln, int) and q["lines"] else q["lines"][int(ln[1:])]["se".index(ln[0])] if ln else 0.0; i = int((q["start"] + base + off) * SR)
            if i < 0: x = x[-i:]; i = 0
            L = min(len(x), n - i); fx[i:i + L] += x[:max(0, L)] if L > 0 else 0
    env = maximum_filter1d(np.abs(vo[::48]), 260); env = uniform_filter1d(np.clip(env / .10, 0, 1), 420); env = np.repeat(env, 48); env = np.pad(env, (0, max(0, n - len(env))), mode="edge")[:n, None]      # 1 while someone is speaking
    mix = np.stack([vo, vo], 1) + mus * (1 - .68 * env) + fx * .8 * (1 - .45 * env); mix = np.tanh(mix * .95) / .95                                      # music -10 dB and effects -5 dB under speech
    for nme, x in (("mix_raw", mix), ("music", mus + fx * .8)): sf.write(os.path.join(m.BUILD, nme + ".wav"), x, SR)
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(m.BUILD, "mix_raw.wav"), "-af", "loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; j = json.loads(p[p.rindex("{"):p.rindex("}") + 1])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(m.BUILD, "mix_raw.wav"), "-af", f"loudnorm=I=-14:TP=-1.2:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true",
                    "-ar", "48000", os.path.join(m.BUILD, "mix.wav")], check=True); print("audio", f"{T:.1f}s", "raw loudness", j["input_i"], "peak", j["input_tp"])


def frame(m, tl, k, t):
    r = m.SCENES[k].draw(At(m.SCENES[k], tl[k], t)); return r.rgba() if hasattr(r, "rgba") else r


def still(m, t, out):
    import cv2
    tl = timeline(m); k = max(i for i, q in enumerate(tl) if q["start"] <= t); a = frame(m, tl, k, t - tl[k]["start"]); cv2.imwrite(out, cv2.cvtColor(a, cv2.COLOR_RGBA2BGR if a.shape[2] == 4 else cv2.COLOR_RGB2BGR), [1, 90]); return tl[k]["id"]


_mod = {}
def render_scene(ep, k, a, b, crf):
    """Frames a..b of scene k -> one lossy-but-clean segment."""
    m = _mod.setdefault(ep, None) or load(ep); _mod[ep] = m; tl = timeline(m); W, H = m.META.get("size", (1920, 1080)); out = seg(m, k, a); p = None
    for f in range(a, b):
        x = np.ascontiguousarray(frame(m, tl, k, f / m.FPS))
        if p is None: p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba" if x.shape[2] == 4 else "rgb24", "-s", f"{W}x{H}", "-r", str(m.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709", out + ".tmp.mp4"], stdin=subprocess.PIPE)
        p.stdin.write(x.tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(out + ".tmp.mp4", out); return out


def seg(m, k, a): return os.path.join(m.BUILD, f"seg_{m.SCENES[k].id}_{a:05d}.mp4")


def chunks(m, size=240):
    return [(k, a, min(q["frames"], a + size)) for k, q in enumerate(timeline(m)) for a in range(0, q["frames"], size)]


def srt(m, path):
    """Captions from the script itself, so spelling is exact."""
    f = lambda t: f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(t % 1 * 1000):03d}"; out, n = [], 1
    for s, q in zip(m.SCENES, timeline(m)):
        for l, (a, b) in zip(s.lines, q["lines"]):
            w = re.sub(r"\[[^\]]*\]", "", l).split(); L, cur = [], ""
            for x in w:
                if len(cur) + len(x) + 1 > 74 or (cur and cur[-1] in ".?!" and len(cur) > 28): L.append(cur); cur = x
                else: cur = (cur + " " + x).strip()
            L.append(cur); tot = sum(map(len, L)); c = a
            for z in L: d = (b - a) * len(z) / tot; out.append(f"{n}\n{f(q['start'] + c)} --> {f(q['start'] + c + d)}\n{z}\n"); n += 1; c += d
    open(path, "w").write("\n".join(out))


def final(m, out, crf=None, vcodec="x264"):
    segs = [seg(m, k, a) for k, a, b in chunks(m)]; miss = [s for s in segs if not os.path.exists(s)]; assert not miss, f"missing {len(miss)} segments"
    open(os.path.join(m.BUILD, "list.txt"), "w").write("".join(f"file '{s}'\n" for s in segs))
    v = ["-c:v", "copy"] if vcodec == "copy" else ["-c:v", "libsvtav1", "-preset", "6", "-crf", str(crf or 34), "-g", "120", "-svtav1-params", "tune=0:film-grain=0", "-pix_fmt", "yuv420p10le"] if vcodec == "av1" else ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf or 21), "-pix_fmt", "yuv420p"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(m.BUILD, "list.txt"), "-i", os.path.join(m.BUILD, "mix.wav"), "-map", "0:v", "-map", "1:a", *v, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], check=True)


if __name__ == "__main__":
    m = load(sys.argv[1]); cmd = sys.argv[2]
    if cmd == "voice": build_voice(m, draft=sys.argv[-1] == "draft")
    elif cmd == "audio": build_audio(m)
    elif cmd == "script": script(m, os.path.join(m.DIR, "SCRIPT.md"))
    elif cmd == "still": print(still(m, float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else os.path.join(m.BUILD, "still.jpg")))
    elif cmd == "work":                                                  # one render worker: takes the next unfinished chunk until none are left (optionally only some scenes)
        only = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] != "all" else None; tl = timeline(m); C = [c for c in chunks(m) if (not only or m.SCENES[c[0]].id in only) and tl[c[0]].get("ready", True)]
        for j, (k, a, b) in enumerate(C):
            f = seg(m, k, a); lock = f + ".lock"
            if os.path.exists(f): continue
            try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            except FileExistsError: continue
            t = time.time(); render_scene(sys.argv[1], k, a, b, m.META.get("seg_crf", 15)); os.remove(lock); print(f"{j + 1}/{len(C)} {m.SCENES[k].id} {b - a} frames {(b - a) / (time.time() - t):.2f} fps", flush=True)
    elif cmd == "render":
        n = int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count(); env = dict(os.environ, LP_NUM_THREADS="1", OMP_NUM_THREADS="1"); ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), sys.argv[1], "work"], env=env) for i in range(n)]; [p.wait() for p in ps]
        srt(m, os.path.join(m.DIR, "captions.srt")) if not m.META.get("short") else None; final(m, os.path.join(m.BUILD, "final.mp4"))
