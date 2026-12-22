"""Original music and sound effects, composed by code. Nothing sampled from anyone's track, so nothing to claim.

A cue is a dict: dur, bpm, prog (chords as note names), and layer levels 0..1 that can be numbers or [(second, level), ...] ramps.
Instruments come from the FluidR3 GM soundfont (MIT licence) plus synths made here.
"""
import os, subprocess, tempfile, math
import numpy as np, soundfile as sf, mido
from scipy.signal import fftconvolve, butter, sosfilt
SR = 48000; SF2 = os.environ.get("SF2", "/usr/share/sounds/sf2/FluidR3_GM.sf2")
N = dict(C=0, Db=1, D=2, Eb=3, E=4, F=5, Gb=6, G=7, Ab=8, A=9, Bb=10, B=11)
Q = {"": (0, 4, 7), "m": (0, 3, 7), "sus2": (0, 2, 7), "sus4": (0, 5, 7), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14), "5": (0, 7)}


def chord(name):
    r = name[:2] if len(name) > 1 and name[1] == "b" else name[:1]; return N[r], Q[name[len(r):]]


def lp(x, f, o=2): return sosfilt(butter(o, f, "lp", fs=SR, output="sos"), x, axis=0)
def hp(x, f, o=2): return sosfilt(butter(o, f, "hp", fs=SR, output="sos"), x, axis=0)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], "bp", fs=SR, output="sos"), x, axis=0)


def curve(v, n):
    if np.isscalar(v): return np.full(n, float(v), np.float32)
    t, y = zip(*v); return np.interp(np.arange(n) / SR, t, y).astype(np.float32)


_ir = {}
def reverb(x, sec=2.8, wet=.35, bright=5200, seed=1):
    k = (sec, bright, seed)
    if k not in _ir:
        r = np.random.default_rng(seed); n = int(sec * SR); e = np.exp(-6.2 * np.arange(n) / n)[:, None]; ir = r.standard_normal((n, 2)) * e; ir[:int(.012 * SR)] *= .15
        ir = lp(hp(ir, 180), bright); _ir[k] = ir / np.sqrt((ir ** 2).sum(0))
    ir = _ir[k]; w = np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1); return x * (1 - wet * .5) + w * wet


def play(parts, dur, bpm):
    """parts: list of (gm program or 'drum', [(beat, length, note, velocity)], volume, pan) -> stereo audio via fluidsynth."""
    m = mido.MidiFile(ticks_per_beat=480); t0 = mido.MidiTrack(); m.tracks.append(t0); t0.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    ch = 0
    for prog, notes, vol, pan in parts:
        c = 9 if prog == "drum" else ch
        if prog != "drum": ch += 2 if ch == 8 else 1
        t = mido.MidiTrack(); m.tracks.append(t)
        if prog != "drum": t.append(mido.Message("program_change", program=prog, channel=c))
        t.append(mido.Message("control_change", control=7, value=int(vol * 127), channel=c)); t.append(mido.Message("control_change", control=10, value=int(64 + pan * 60), channel=c))
        ev = []
        for b, l, n, v in notes: ev += [(int(b * 480), 1, n, int(v)), (int((b + l) * 480), 0, n, 0)]
        ev.sort(); last = 0
        for tk, on, n, v in ev: t.append(mido.Message("note_on" if on else "note_off", note=int(n), velocity=max(1, min(127, v)) if on else 0, time=tk - last, channel=c)); last = tk
    with tempfile.TemporaryDirectory() as d:
        m.save(f"{d}/a.mid"); subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.7", "-r", str(SR), "-F", f"{d}/a.wav", SF2, f"{d}/a.mid"], check=True, capture_output=True)
        a, _ = sf.read(f"{d}/a.wav", dtype="float32", always_2d=True)
    n = int(dur * SR); return np.pad(a, ((0, max(0, n - len(a))), (0, 0)))[:n]


def saw_pad(freqs, n, cut, seed=0):
    """Soft detuned pad built from harmonics so it never aliases."""
    r = np.random.default_rng(seed); t = np.arange(n) / SR; o = np.zeros((n, 2), np.float32)
    for f in freqs:
        for k in range(4):
            d = 2 ** ((k - 1.5) * 5.5 / 1200 + r.normal(0, .6) / 1200); ph = r.random() * 6.28; x = np.zeros(n)
            for h in range(1, 9):
                if f * h > 5000: break
                x += np.sin(2 * np.pi * f * d * h * t + ph * h) / h * math.exp(-(f * h / cut) ** 1.1)
            p = .5 + (k - 1.5) * .28; o[:, 0] += x * (1 - p); o[:, 1] += x * p
    return o / (len(freqs) * 3)


def cue(c, seed=0):
    dur, bpm = c["dur"], c["bpm"]; n = int(dur * SR); rng = np.random.default_rng(seed); beats = dur * bpm / 60; bar = c.get("bar", 4); hold = c.get("hold", 2) * bar
    L = {k: c.get(k, 0) for k in ("pad", "strings", "choir", "sub", "ost", "piano", "bells", "taiko", "tick", "heart", "trem", "air")}
    ch = [chord(x) for x in c["prog"]]; oct_ = c.get("oct", 0); out = np.zeros((n, 2), np.float32); seq = [(b, ch[int(b // hold) % len(ch)]) for b in np.arange(0, beats, hold)]
    def add(x, name, wet=.3, sec=2.8, br=5200):
        nonlocal out
        x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]; out += reverb(x, sec, wet, br) * curve(L[name], n)[:, None]
    if L["pad"]:
        x = np.zeros((n, 2), np.float32); xf = int(.9 * SR)
        for i, (b, (r, q)) in enumerate(seq):
            a = int(b * 60 / bpm * SR); m = min(n - a, int(hold * 60 / bpm * SR) + xf)
            if m <= 0: break
            fr = [440 * 2 ** ((48 + r + k + 12 * oct_ - 69) / 12) for k in q] + [440 * 2 ** ((60 + r + q[1] - 69) / 12)]
            y = saw_pad(fr, m, 900, seed + i); e = np.minimum(1, np.arange(m) / xf) * np.minimum(1, (m - np.arange(m)) / xf); x[a:a + m] += y * e[:, None]
        add(x * .55, "pad", .45, 3.6, 3800)
    if L["sub"]:
        x = np.zeros(n, np.float32)
        for b, (r, q) in seq:
            a = int(b * 60 / bpm * SR); m = min(n - a, int(hold * 60 / bpm * SR)); f = 440 * 2 ** ((26 + r - (12 if r > 7 else 0) - 69) / 12); t = np.arange(max(0, m)) / SR
            y = np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t); e = np.minimum(1, t / .5) * np.minimum(1, np.maximum(0, (m / SR - t)) / .4); x[a:a + m] += y * e * (.85 + .15 * np.sin(2 * np.pi * .13 * t))
        add(np.stack([x, x], 1) * .34, "sub", .05)
    P = []
    v = lambda base: base + rng.integers(-7, 8)
    if L["strings"]: P.append(("strings", 48, [(b, hold * .98, 48 + r + k + 12 * oct_, v(62)) for b, (r, q) in seq for k in q] + [(b, hold * .98, 36 + r, v(66)) for b, (r, q) in seq], .8, 0))
    if L["choir"]: P.append(("choir", 52, [(b, hold * .97, 60 + r + k, v(50)) for b, (r, q) in seq for k in q[:3]], .8, .1))
    if L["trem"]: P.append(("trem", 44, [(b, hold * .98, 60 + r + k, v(54)) for b, (r, q) in seq for k in q[:2]], .8, -.2))
    if L["ost"]:
        pat = c.get("pat", [0, 2, 1, 2, 3, 2, 1, 2]); step = c.get("step", .5); nt = []
        for b in np.arange(0, beats, step):
            r, q = ch[int(b // hold) % len(ch)]; k = pat[int(round(b / step)) % len(pat)]; tone = (list(q[:3]) + [12])[k]; nt.append((b, step * .55, 48 + r + tone, v(74) if (b % 1) == 0 else v(54)))
        P.append(("ost", 45 if c.get("pizz") else 48, nt, .75, -.15)); P.append(("ost", 42, [(b, l * 1.2, k - 12, max(20, w - 10)) for b, l, k, w in nt[::2]], .8, .2))
    if L["piano"]:
        mo = c.get("motif", [(0, 2), (1.5, 1), (3, 4), (4.5, 0)]); nt = []
        for i, (b, (r, q)) in enumerate(seq):
            sc = [0, 2, q[1], 7, 12, 14]
            for o, d in mo:
                if rng.random() < .86: nt.append((b + o, 2.5, 60 + r + sc[d % 6], v(52)))
        P.append(("piano", 0, nt, .85, .05))
    if L["bells"]:
        nt = [(b + rng.choice([0, .5, 1, 1.5, 2, 3]), 3, 72 + r + rng.choice(list(q) + [12, 14]), v(40)) for b0, (r, q) in seq for b in np.arange(b0, b0 + hold, 2) if rng.random() < .75]; P.append(("bells", 8, nt, .7, .25))
    if L["taiko"]:
        pt = c.get("hits", [(0, 100), (1.5, 62), (2.5, 74), (3.5, 54)]); P.append(("taiko", 116, [(b + o, .5, 40 + (3 if w < 70 else 0), v(w)) for b in np.arange(0, beats, bar) for o, w in pt], .95, 0)); P.append(("taiko", 47, [(b, 1, 36 + ch[int(b // hold) % len(ch)][0] % 12, v(82)) for b in np.arange(0, beats, hold)], .8, 0))
    for name in {p[0] for p in P}:
        x = play([p[1:] for p in P if p[0] == name], dur + 1, bpm); g = dict(strings=1.5, choir=1.3, trem=1.2, ost=1.9, piano=1.7, bells=1.7, taiko=2.0)[name]
        wet = dict(strings=.4, choir=.55, trem=.45, ost=.28, piano=.5, bells=.6, taiko=.35)[name]; add(lp(x, 5200 if name != "taiko" else 3000) * g, name, wet, 3.4 if name in ("piano", "bells", "choir") else 2.4)
    if L["heart"]:
        x = np.zeros(n, np.float32); T = np.arange(int(.32 * SR)) / SR; h = np.sin(2 * np.pi * (46 * T + 26 * (1 - np.exp(-T * 24)) / 24 * 2)) * np.exp(-T * 13)
        for b in np.arange(0, beats, c.get("hbeat", 2)):
            for o, g in ((0, 1), (.36, .62)):
                a = int((b + o) * 60 / bpm * SR)
                if a + len(h) < n: x[a:a + len(h)] += h * g
        add(np.stack([x, x], 1) * .75, "heart", .1)
    if L["tick"]:
        x = np.zeros((n, 2), np.float32); T = np.arange(int(.05 * SR)) / SR
        for i, b in enumerate(np.arange(0, beats, .5)):
            a = int(b * 60 / bpm * SR); k = hp(rng.standard_normal(len(T)), 6500) * np.exp(-T * 130) * (.5 if i % 2 else 1) * .16
            if a + len(k) < n: x[a:a + len(k), i % 2] += k; x[a:a + len(k), 1 - i % 2] += k * .45
        add(x, "tick", .15)
    if L["air"]:
        x = rng.standard_normal((n, 2)).astype(np.float32); x = bp(x, 320, 1500) * (.6 + .4 * np.sin(2 * np.pi * .07 * np.arange(n) / SR))[:, None]; add(x * .05, "air", .4)
    f = int(min(c.get("fade", 1.6), dur / 3) * SR); g = int(min(c.get("fout", c.get("fade", 1.6)), dur / 3) * SR); e = np.ones(n, np.float32); e[:f] = np.linspace(0, 1, f) ** .8; e[-g:] = np.minimum(e[-g:], np.linspace(1, 0, g)); return hp(out * e[:, None], 28)


def norm(x, db): return x / (np.abs(x).max() + 1e-9) * 10 ** (db / 20)


def fx(name, seed=0, **k):
    """Short original sound effects (stereo)."""
    r = np.random.default_rng(seed); st = lambda x: np.stack([x, x], 1) if x.ndim == 1 else x
    if name == "whoosh":
        d = k.get("d", 1.1); n = int(d * SR); t = np.linspace(0, 1, n); x = r.standard_normal((n, 2)); o = np.zeros((n, 2)); e = np.exp(-((t - .55) / .2) ** 2)
        for lo, hi, c in ((180, 500, .25), (400, 1200, .5), (900, 3200, .75)): o += bp(x, lo, hi) * np.exp(-((t - c) / .28) ** 2)[:, None]
        pan = np.linspace(.25, .75, n); return norm(o * e[:, None] * np.stack([1 - pan, pan], 1), -8)
    if name == "boom":
        n = int(2.6 * SR); t = np.arange(n) / SR; x = np.sin(2 * np.pi * (34 * t + 38 * (1 - np.exp(-t * 9)) / 9)) * np.exp(-t * 2.1) + lp(r.standard_normal(n), 220) * np.exp(-t * 9) * 1.2; return norm(reverb(st(np.tanh(x * 1.5)), 2.6, .35, 2200), -3)
    if name == "hit":
        n = int(1.4 * SR); t = np.arange(n) / SR; x = np.sin(2 * np.pi * (52 * t + 60 * (1 - np.exp(-t * 22)) / 22)) * np.exp(-t * 6) + bp(r.standard_normal(n), 300, 2400) * np.exp(-t * 32) * .5; return norm(reverb(st(x), 1.4, .25), -5)
    if name == "riser":
        d = k.get("d", 3.0); n = int(d * SR); t = np.linspace(0, 1, n); f = 110 * 2 ** (t * 2); ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(ph * h * (1 + .003 * h)) / h for h in (1, 2, 3)) * .25 + bp(r.standard_normal(n), 700, 5000) * .5; return norm(st(x * t ** 2.2 * np.minimum(1, (1 - t) * 60)), -10)
    if name == "tick":
        n = int(.07 * SR); t = np.arange(n) / SR; return norm(st(np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 95) + hp(r.standard_normal(n), 5000) * np.exp(-t * 180) * .3), -16)
    if name == "blip":
        n = int(.22 * SR); t = np.arange(n) / SR; f = k.get("f", 660); return norm(reverb(st((np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 22)), .8, .3), -14)
    if name == "alarm":
        n = int(2.4 * SR); t = np.arange(n) / SR; f = 520 + 180 * np.sign(np.sin(2 * np.pi * 1.25 * t)); x = np.sin(2 * np.pi * np.cumsum(lp(f, 30)) / SR); return norm(reverb(st(bp(np.tanh(x * 2), 300, 1800) * np.minimum(1, t * 8) * np.minimum(1, (2.4 - t) * 2)), 2.4, .6, 2500), -15)
    if name == "freeze":
        n = int(2.2 * SR); x = np.zeros((n, 2)); T = np.arange(int(.5 * SR)) / SR
        for _ in range(46):
            a = int(r.beta(1.4, 3) * (n - len(T))); f = r.uniform(2200, 7800); g = np.sin(2 * np.pi * f * T) * np.exp(-T * r.uniform(14, 40)) * r.uniform(.2, 1); p = r.random(); x[a:a + len(T), 0] += g * (1 - p); x[a:a + len(T), 1] += g * p
        return norm(reverb(x, 2.6, .6, 9000), -14)
    if name == "jet":
        n = int(2.0 * SR); t = np.linspace(0, 1, n); x = bp(r.standard_normal((n, 2)), 160, 1400) * np.exp(-((t - .5) / .24) ** 2)[:, None]; pan = np.linspace(.1, .9, n); return norm(x * np.stack([1 - pan, pan], 1), -15)
    if name == "powerdown":      # lights flicker twice, a relay drops, the mains hum winds down
        n = int(3.0 * SR); t = np.arange(n) / SR; x = np.zeros(n); buzz = np.tanh(3 * np.sin(2 * np.pi * 120 * t)) * .5 + .3 * np.sin(2 * np.pi * 360 * t)
        for a, b in ((.07, .15), (.22, .30)): x += buzz * ((t > a) & (t < b)) * .5
        for a, g in ((0, .35), (.15, .4), (.30, 1.0)): u = np.maximum(0, t - a); x += (t > a) * g * (np.sin(2 * np.pi * (48 * u + 50 * (1 - np.exp(-u * 26)) / 26)) * np.exp(-u * 9) + bp(r.standard_normal(n), 900, 4200) * np.exp(-u * 75) * .8)
        u = np.maximum(0, t - .3); f = 120 * np.exp(-u * 1.25); ph = 2 * np.pi * np.cumsum(f) / SR; x += (t > .3) * sum(np.sin(ph * h) / h ** 1.1 for h in (1, 2, 3, 4, 6)) * np.exp(-u * 1.5) * .42; return norm(reverb(st(x), 2.6, .3, 3200), -4)
    raise KeyError(name)


if __name__ == "__main__":
    import sys, time
    t = time.time(); a = cue(dict(dur=30, bpm=92, prog=["Dm", "Bb", "F", "C"], pad=.8, sub=.8, strings=.6, ost=[(0, 0), (8, .7), (30, .9)], taiko=[(0, 0), (14, 0), (16, .8), (30, .8)], piano=.6, tick=.5, heart=.5))
    print("%.1fs" % (time.time() - t), "peak", np.abs(a).max(), "rms", a.std()); sf.write(sys.argv[1], norm(a, -3), SR)
