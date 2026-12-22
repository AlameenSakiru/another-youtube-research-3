"""Narration. Two ways to use it:
  1. Your own voice (best): put recordings in episodes/<ep>/voice/ and they are used automatically. SCRIPT.md in the episode folder has the lines and names.
     One take per scene, read straight through: voice/<scene id>.m4a (wav, mp3, flac and ogg work too). It is cut into lines for you.
     One line on its own, for example to replace a stumble: voice/<line id>.m4a. This always wins over the scene take.
  2. Built-in voice: Kokoro (Apache 2.0) with the channel's own blend, so it does not sound like everyone else's default voice.
Lines are cached, so changing one sentence only re-records that sentence.
"""
import os, sys, re, glob, hashlib, subprocess, io
import numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CACHE = os.path.join(ROOT, ".cache", "voice"); os.makedirs(CACHE, exist_ok=True)
MODEL = os.environ.get("KOKORO_MODEL", os.path.join(ROOT, ".cache", "kokoro", "kokoro-quantized.onnx")); VOICES = os.environ.get("KOKORO_VOICES", os.path.join(ROOT, ".cache", "kokoro", "voices.bin"))
BLEND = {"am_michael": .5, "am_puck": .3, "am_onyx": .2}; SR = 48000
SAY = [(r"\bNOAA\b", "Noah"), (r"\bUS\b", "U.S."), (r"\bvs\.?\b", "versus"), (r"°C", " degrees Celsius"), (r"°F", " degrees Fahrenheit")]   # how to read tricky words
_k = None


def _model():
    global _k
    if _k is None:
        import onnxruntime as ort
        from kokoro_onnx import Kokoro
        o = ort.SessionOptions(); o.intra_op_num_threads = int(os.environ.get("VOICE_THREADS", "1"))
        _k = Kokoro.from_session(ort.InferenceSession(MODEL, o, providers=["CPUExecutionProvider"]), VOICES)
    return _k


def spoken(t):
    t = re.sub(r"\[[^\]]*\]", "", t)                              # [stage directions] are never read
    for a, b in SAY: t = re.sub(a, b, t)
    return re.sub(r"\s+", " ", t).strip()


def trim(a, sr, pad=.03, thr=.004):
    k = np.flatnonzero(np.abs(a) > thr)
    if not len(k): return a
    return a[max(0, k[0] - int(pad * sr)):k[-1] + int(pad * 2.2 * sr)]


def path(text, speed): return os.path.join(CACHE, hashlib.md5(f"{spoken(text)}|{speed}|{sorted(BLEND.items())}|v3".encode()).hexdigest()[:16] + ".wav")


def synth(text, speed=1.0, only_cached=False):
    """One line -> mono float32 at 24 kHz, silence trimmed. only_cached: None instead of recording it now."""
    s = spoken(text); p = path(text, speed)
    if not os.path.exists(p):
        if only_cached: return None
        k = _model(); v = sum(w * k.get_voice_style(n) for n, w in BLEND.items()).astype(np.float32)
        a, sr = k.create(s, voice=v, speed=speed, lang="en-us"); sf.write(p + ".tmp.wav", trim(a, sr), sr); os.replace(p + ".tmp.wav", p)
    return sf.read(p, dtype="float32")


EXT = ("wav", "m4a", "mp3", "flac", "ogg")


def _open(p):
    """Any recording -> mono 24 kHz at an even level."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-af", "highpass=f=70,loudnorm=I=-20:TP=-3:LRA=9", "-ac", "1", "-ar", "24000", "-f", "wav", "-"], capture_output=True, check=True); return sf.read(io.BytesIO(r.stdout), dtype="float32")


def quiet_ends(a, sr, pad=.05):
    """Trim a real recording: speech is found against that room's own background noise."""
    n = sr // 50; e = np.sqrt(np.array([(a[i:i + n] ** 2).mean() for i in range(0, max(1, len(a) - n), n)]) + 1e-12); k = np.flatnonzero(e > max(np.percentile(e, 8) * 3, e.max() * .04))
    return a if not len(k) else a[max(0, int(k[0] * n - pad * sr)):int((k[-1] + 1) * n + 2.4 * pad * sr)]


def find(ep, name): return next((q for e in EXT for q in [os.path.join(ep, "voice", f"{name}.{e}")] if os.path.exists(q)), None)


def split_take(ep, sid, lines):
    """voice/<scene id>.m4a, all lines read in order -> voice/split/<line id>.wav, cut between the words."""
    import align
    p = find(ep, sid)
    if not p: return 0
    d = os.path.join(ep, "voice", "split"); os.makedirs(d, exist_ok=True); L = [re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", l)).strip() for l in lines]; key = os.path.join(d, sid + ".txt"); want = f"{os.path.getmtime(p)}\n" + "\n".join(L)
    if os.path.exists(key) and open(key).read() == want: return len(L)
    a, sr = _open(p); W = align.words(" ".join(L), a, sr)
    if W is None: raise SystemExit(f"{p}: the recording does not match the script. Read every line of scene '{sid}' once, in order. If you stumbled, record that line again on its own as {sid}_NN.")
    k, at = 0, []
    for l in L: n = len(l.split()); at.append((W[k][0], W[k + n - 1][1])); k += n
    for i, (s0, e0) in enumerate(at):
        lo = max(0, s0 - .4) if i == 0 else max(s0 - .4, (at[i - 1][1] + s0) / 2); hi = min(len(a) / sr, e0 + .5) if i == len(at) - 1 else min(e0 + .5, (e0 + at[i + 1][0]) / 2); sf.write(os.path.join(d, f"{sid}_{i:02d}.wav"), quiet_ends(a[int(lo * sr):int(hi * sr)], sr), sr)
    open(key, "w").write(want); return len(L)


def own(ep, lid):
    """The creator's own recording of this line, if there is one."""
    p = find(ep, lid)
    if p: a, sr = _open(p); return quiet_ends(a, sr), sr
    p = os.path.join(ep, "voice", "split", lid + ".wav"); return sf.read(p, dtype="float32") if os.path.exists(p) and find(ep, lid.rsplit("_", 1)[0]) else None


PACE, CAP = .93, 16.8                                             # base speed, and the most characters per second any line may reach


def line(ep, lid, text, speed=1.0, only_cached=False):
    """The creator's recording, or the built-in voice at a calm, even pace (short sentences tend to come out rushed)."""
    r = own(ep, lid)
    if r: return r
    sp = round(PACE * speed, 2); r = synth(text, sp, only_cached)
    if r is None: return None
    a, sr = r; n = len(spoken(text)); rate = n / max(.2, len(a) / sr - .1)
    return synth(text, max(.76, round(sp * CAP * speed / rate, 2)), only_cached) if n > 14 and rate > CAP * speed * 1.02 else (a, sr)


def polish(inp, out):
    """Broadcast-style chain for the assembled narration: clean lows, warmth, presence, gentle compression."""
    f = ("highpass=f=72,equalizer=f=130:t=q:w=0.9:g=2.2,equalizer=f=320:t=q:w=1.1:g=-2.0,equalizer=f=3200:t=q:w=1.0:g=2.0,aexciter=amount=1.6:freq=6200:blend=0:drive=6,"
         "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-22dB:ratio=3.2:attack=6:release=140:makeup=5dB,alimiter=limit=0.89")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", inp, "-af", f, "-ar", str(SR), "-ac", "1", out], check=True)


if __name__ == "__main__":                                        # quick listen:  python studio/voice.py "Some text" out.wav
    a, sr = synth(sys.argv[1]); sf.write("/tmp/v.wav", a, sr); polish("/tmp/v.wav", sys.argv[2]); print(f"{len(a) / sr:.1f}s")
