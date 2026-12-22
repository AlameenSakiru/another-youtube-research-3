"""Finds when every word is spoken, by aligning the known script to the audio (pocketsphinx, runs offline)."""
import re, functools
import numpy as np
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
LTS = [("tion", "SH AH N"), ("ch", "CH"), ("sh", "SH"), ("th", "TH"), ("ph", "F"), ("ck", "K"), ("ee", "IY"), ("oo", "UW"), ("ou", "AW"), ("ow", "OW"), ("ai", "EY"), ("ay", "EY"), ("ar", "AA R"), ("er", "ER"), ("or", "AO R"), ("a", "AE"), ("b", "B"), ("c", "K"), ("d", "D"), ("e", "EH"), ("f", "F"), ("g", "G"), ("h", "HH"), ("i", "IH"), ("j", "JH"), ("k", "K"), ("l", "L"), ("m", "M"), ("n", "N"), ("o", "AA"), ("p", "P"), ("q", "K"), ("r", "R"), ("s", "S"), ("t", "T"), ("u", "AH"), ("v", "V"), ("w", "W"), ("x", "K S"), ("y", "IY"), ("z", "Z")]


def number(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if 1100 <= n < 2100 and n % 1000 >= 10: return number(n // 100) + " " + (number(n % 100) if n % 100 >= 10 else "oh " + ONES[n % 100])      # years
    if n < 1000: return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + number(n % 100))
    return number(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + number(n % 1000))


@functools.lru_cache(1)
def _dec():
    from pocketsphinx import Decoder
    return Decoder(lm=None, loglevel="FATAL")


def _known(d, w):
    if d.lookup_word(w): return True
    s, ph = w.replace("'", ""), []
    while s:
        for a, p in LTS:
            if s.startswith(a): ph += p.split(); s = s[len(a):]; break
        else: s = s[1:]
    if ph: d.add_word(w, " ".join(ph), True)
    return bool(ph)


def words(text, a, sr):
    """Start and end (seconds) of each whitespace-separated token of text in audio a. None if alignment fails."""
    from scipy.signal import resample_poly
    d = _dec(); tok = text.split(); W, own = [], []
    for i, t in enumerate(tok):
        for w in re.sub(r"[^a-z0-9' ]", " ", t.lower().replace("’", "'")).split():
            for q in (number(int(w)).split() if w.isdigit() else [w.strip("'")]):
                if q and _known(d, q): W.append(q); own.append(i)
    if not W: return None
    x = resample_poly(np.pad(a, (int(.15 * sr), int(.15 * sr))), 2, 3) if sr == 24000 else resample_poly(a, 16000, sr); x = x / (np.abs(x).max() + 1e-9) * .8; off = .15 if sr == 24000 else 0
    try:
        d.set_align_text(" ".join(W)); d.start_utt(); d.process_raw((x * 32767).astype(np.int16).tobytes(), full_utt=True); d.end_utt(); S = [(s.word, s.start_frame / 100 - off, (s.end_frame + 1) / 100 - off) for s in d.seg() if not s.word.startswith(("<", "["))]
    except Exception: return None
    if len(S) != len(W): return None
    o = [None] * len(tok)
    for i, (_, s, e) in zip(own, S): o[i] = [round(max(0, s), 3), round(e, 3)] if o[i] is None else [o[i][0], round(e, 3)]
    p = 0.0
    for i in range(len(o)):
        if o[i] is None: o[i] = [p, p]
        p = o[i][1]
    return o
