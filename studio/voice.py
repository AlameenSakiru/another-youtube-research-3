"""Narration. Two ways to use it:
  1. Your own voice (best): record each line as episodes/<ep>/voice/<line id>.wav (or .m4a/.mp3) and it is used automatically.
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


def own(ep, lid):
    """The creator's own recording of this line, if there is one."""
    for e in ("wav", "m4a", "mp3", "flac", "ogg"):
        p = os.path.join(ep, "voice", f"{lid}.{e}")
        if os.path.exists(p):
            r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-af", "highpass=f=70,loudnorm=I=-20:TP=-3:LRA=9", "-ac", "1", "-ar", "24000", "-f", "wav", "-"], capture_output=True, check=True)
            a, sr = sf.read(io.BytesIO(r.stdout), dtype="float32"); return trim(a, sr), sr
    return None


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
