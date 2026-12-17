"""Biraz Tarihten · sinematik skor sentezi (model/indirme yok).
skor(isaret, n, sr) -> mono float32
isaret: {"hook_son","s04","s07","s08","s09","s11","s11_son","s12","son"} (sn)"""
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

def nota(ad):
    isim = {"C": -9, "C#": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "Ab": -1, "A": 0, "Bb": 1, "B": 2}
    k, o = ad[:-1], int(ad[-1])
    return 440.0 * 2 ** ((isim[k] + 12 * (o - 4)) / 12)

def _env(n, sr, atk, rel):
    e = np.ones(n, np.float32)
    a = min(n, int(atk * sr)); r = min(n, int(rel * sr))
    if a: e[:a] = np.linspace(0, 1, a) ** 1.5
    if r: e[-r:] *= np.linspace(1, 0, r) ** 1.3
    return e

def yayli(f, sure, sr, atk=0.6, rel=0.8, ses=5, parlak=12, vib=0.004):
    n = int(sure * sr); t = np.arange(n) / sr
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(int(f * 10))
    for v in range(ses):
        det = (v - (ses - 1) / 2) * 0.0035
        ph0 = rng.uniform(0, 6.28)
        vb = 1 + vib * np.sin(2 * np.pi * rng.uniform(4.6, 5.6) * t + ph0)
        inst = 2 * np.pi * np.cumsum(f * (1 + det) * vb) / sr
        for k in range(1, parlak + 1):
            if f * k > 9000: break
            out += np.sin(k * inst + ph0 * k) * (1 / k) * np.exp(-k / (parlak * 0.6))
    return out / ses * _env(n, sr, atk, rel)

def koro(f, sure, sr, atk=1.2, rel=1.5):
    n = int(sure * sr); t = np.arange(n) / sr
    out = np.zeros(n, np.float32)
    form = [(700, 1.0, 110), (1150, 0.6, 120), (2800, 0.25, 200)]   # "aa"
    for v in range(4):
        det = (v - 1.5) * 0.004
        vb = 1 + 0.005 * np.sin(2 * np.pi * (5 + v * 0.3) * t + v)
        inst = 2 * np.pi * np.cumsum(f * (1 + det) * vb) / sr
        for k in range(1, 40):
            fk = f * k
            if fk > 6000: break
            g = sum(a * np.exp(-((fk - fc) / bw) ** 2) for fc, a, bw in form) + 0.02 / k
            out += np.sin(k * inst) * g
    return out / 4 * _env(n, sr, atk, rel) * 0.5

def keman(f, sure, sr, atk=0.25, rel=0.5):
    n = int(sure * sr); t = np.arange(n) / sr
    derin = 0.003 + 0.007 * np.minimum(1, t / 0.6)                  # vibrato yavaşça açılır
    vb = 1 + derin * np.sin(2 * np.pi * 5.4 * t)
    inst = 2 * np.pi * np.cumsum(f * vb) / sr
    out = np.zeros(n, np.float32)
    for k in range(1, 18):
        if f * k > 10000: break
        out += np.sin(k * inst) * (1 / k ** 1.1) * (1.4 if k in (2, 3) else 1.0)
    yay = np.random.default_rng(1).normal(0, 1, n).astype(np.float32)
    yay = sosfilt(butter(2, [2000, 6000], "bandpass", fs=sr, output="sos"), yay) * 0.03
    return (out * 0.35 + yay) * _env(n, sr, atk, rel)

def taiko(sr, guc=1.0):
    L = int(1.4 * sr); t = np.arange(L) / sr
    fr = 42 + 85 * np.exp(-t * 28)
    gov = np.sin(2 * np.pi * np.cumsum(fr) / sr) * np.exp(-t * 4.2)
    ns = np.random.default_rng(2).normal(0, 1, L) * np.exp(-t * 35)
    ns = sosfilt(butter(2, 900, "lowpass", fs=sr, output="sos"), ns)
    return (gov * 0.9 + ns * 0.35).astype(np.float32) * guc

def boom(sr):
    L = int(3.0 * sr); t = np.arange(L) / sr
    fr = 30 + 60 * np.exp(-t * 6)
    return (np.sin(2 * np.pi * np.cumsum(fr) / sr) * np.exp(-t * 1.6)).astype(np.float32)

def riser(sure, sr):
    n = int(sure * sr); t = np.arange(n) / sr
    ns = np.random.default_rng(5).normal(0, 1, n)
    out = np.zeros(n)
    for i, (a, b) in enumerate(((300, 900), (900, 2500), (2500, 7000))):
        out += sosfilt(butter(2, [a, b], "bandpass", fs=sr, output="sos"), ns) * (0.5 / (i + 1))
    f = 110 * 2 ** (2 * t / sure)
    out += 0.25 * np.sin(2 * np.pi * np.cumsum(f) / sr)
    return (out * (t / sure) ** 2.2).astype(np.float32)

def kalp(sr):
    L = int(0.7 * sr); t = np.arange(L) / sr
    def vur(t0, g):
        tt = np.clip(t - t0, 0, None)
        return g * np.sin(2 * np.pi * 52 * tt) * np.exp(-tt * 18) * (t >= t0)
    return (vur(0, 1.0) + vur(0.22, 0.7)).astype(np.float32)

def reverb(x, sr, sure=2.8, mix=0.35):
    L = int(sure * sr); t = np.arange(L) / sr
    ir = np.random.default_rng(7).normal(0, 1, L) * np.exp(-t * 6.9 / sure)
    ir = sosfilt(butter(1, 4500, "lowpass", fs=sr, output="sos"), ir)
    ir[: int(0.02 * sr)] = 0
    ir /= np.sqrt((ir ** 2).sum())
    wet = fftconvolve(x, ir)[: len(x)]
    return (x * (1 - mix) + wet * mix * 1.6).astype(np.float32)

def koy(dst, src, t, sr, g=1.0):
    s0 = int(t * sr)
    if s0 >= len(dst) or s0 + len(src) <= 0: return
    a = max(0, -s0); s0 = max(0, s0)
    L = min(len(src) - a, len(dst) - s0)
    dst[s0:s0 + L] += src[a:a + L] * g

AKOR = [["D3", "F3", "A3"], ["Bb2", "D3", "F3"], ["G2", "Bb2", "D3"], ["A2", "C#3", "E3"]]
BAS = ["D2", "Bb1", "G1", "A1"]

def skor(m, n, sr):
    pad = np.zeros(n, np.float32); per = np.zeros(n, np.float32); mel = np.zeros(n, np.float32)
    son = n / sr
    # --- kanca: koro + derin drone, sonunda riser -> boom
    koy(pad, koro(nota("D3"), m["hook_son"] + 0.8, sr, atk=0.4), 0.0, sr, 0.9)
    koy(pad, koro(nota("A3"), m["hook_son"] + 0.8, sr, atk=1.0), 0.3, sr, 0.6)
    koy(pad, yayli(nota("D2"), m["hook_son"] + 0.5, sr, atk=0.1, ses=3, parlak=6), 0, sr, 0.7)
    koy(per, boom(sr), 0.0, sr, 0.9)
    koy(per, riser(1.4, sr), m["hook_son"] - 1.4, sr, 0.5)
    koy(per, boom(sr), m["hook_son"], sr, 0.8)
    # --- hikâye (S02..S10): akor pad + çello ostinato
    bpm = 92; sek = 60 / bpm / 2
    t = m["hook_son"]; i = 0
    while t < m["s11"] - 0.2:
        ak = AKOR[i % 4]; dur = 16 * sek
        dur = min(dur, m["s11"] - t)
        for f in ak:
            koy(pad, yayli(nota(f) * 2, dur + 0.6, sr, atk=0.9, rel=0.7, parlak=10), t, sr, 0.22)
        koy(pad, yayli(nota(BAS[i % 4]), dur + 0.4, sr, atk=0.5, rel=0.6, ses=3, parlak=8), t, sr, 0.35)
        # ostinato (çello, staccato sekizlik)
        kalip = [0, 0, 2, 0, 1, 0, 2, 1]
        for j in range(16):
            tj = t + j * sek
            if tj >= m["s09"] - 0.1: break
            f = nota(ak[kalip[j % 8]]) / 2 if kalip[j % 8] else nota(ak[0]) / 2
            g = 0.30 if tj > m["s07"] else 0.2
            koy(per, yayli(f, sek * 0.9, sr, atk=0.015, rel=0.08, ses=3, parlak=10, vib=0.0), tj, sr, g)
        t += 16 * sek; i += 1
    # taiko: S04'ten itibaren, S07'de yoğunlaşır, S09'da kesilir
    tb = m["s04"]
    while tb < m["s09"] - 0.3:
        yog = tb >= m["s07"]
        koy(per, taiko(sr), tb, sr, 0.55 if yog else 0.45)
        koy(per, taiko(sr, 0.6), tb + 3 * sek, sr, 0.4 if yog else 0.3)
        if yog:
            koy(per, taiko(sr, 0.5), tb + 5 * sek, sr, 0.35)
            koy(per, taiko(sr, 0.5), tb + 6 * sek, sr, 0.35)
        tb += 8 * sek
    koy(per, riser(2.0, sr), m["s08"] - 2.0, sr, 0.5)
    koy(per, boom(sr), m["s08"], sr, 0.9)
    # S09-S10: drone + kalp atışı
    koy(pad, yayli(nota("D2"), m["s11"] - m["s09"] + 1, sr, atk=1.0, rel=1.0, ses=4, parlak=6), m["s09"], sr, 0.5)
    koy(pad, koro(nota("F3"), m["s11"] - m["s09"] + 1, sr, atk=1.5), m["s09"], sr, 0.5)
    tk = m["s09"] + 0.5
    while tk < m["s11_son"] - 0.4:
        koy(per, kalp(sr), tk, sr, 0.8)
        tk += 0.95 if tk < m["s11"] else 0.75
    # S11: gerilim kümesi (yüksek yaylı, yarım ses çatışma), mum sönünce kes
    s11d = m["s11_son"] - m["s11"]
    for f in ("A4", "Bb4", "D5"):
        koy(pad, yayli(nota(f), s11d, sr, atk=2.0, rel=0.15, ses=4, parlak=6, vib=0.006), m["s11"], sr, 0.12)
    koy(per, boom(sr), m["s11_son"] - 0.1, sr, 0.7)
    # S12-S13: duygusal final — pad + solo keman melodisi
    t = m["s12"]; i = 0
    fin_ak = [["D3", "F3", "A3"], ["Bb2", "D3", "F3"], ["F2", "A2", "C3"], ["A2", "C#3", "E3"], ["D3", "F3", "A3"]]
    adim = (son - t) / len(fin_ak)
    for ak in fin_ak:
        for f in ak:
            koy(pad, yayli(nota(f) * 2, adim + 1.0, sr, atk=1.0, rel=1.0, parlak=8), t, sr, 0.2)
        koy(pad, yayli(nota(ak[0]) / 2, adim + 0.8, sr, atk=0.8, rel=0.8, ses=3, parlak=6), t, sr, 0.3)
        t += adim
    melodi = [("A4", 1.0), ("D5", 1.6), ("C5", 0.5), ("Bb4", 1.0), ("A4", 1.8), ("G4", 0.8), ("F4", 0.8), ("E4", 1.0), ("D4", 2.6)]
    top = sum(d for _, d in melodi); olc = (son - m["s12"] - 0.4) / top
    t = m["s12"] + 0.3
    for nt, d in melodi:
        koy(mel, keman(nota(nt), d * olc + 0.25, sr), t, sr, 0.55)
        t += d * olc
    mix = reverb(pad, sr, 3.2, 0.45) + reverb(per, sr, 1.8, 0.25) + reverb(mel, sr, 3.0, 0.4)
    mix /= np.abs(mix).max() + 1e-6
    return mix.astype(np.float32)
