"""Kağıt Sahne ses kütüphanesi: kodla sentezlenen müzik ve efektler + konuşma öncelikli miks.

Kullanım (bölüm klasöründeki ses betiğinde):
    import ses
    ses.baslat(TOPLAM_SURE)
    ses.sesleri_yukle(CUES, voice_path)          # S* / R_S* satırları Sistem sesi işlemi alır
    from ses import *                              # put, music, sfx, efekt ve müzik fonksiyonları
    ... ipuçları (put(sfx, growl(1.2), t, 0.5) gibi) ...
    ses.miksle("render/audio.wav", yanki=dizi_ya_da_None)

Kurallar: konuşma her an arka plandan >= 14 dB yukarıda (ducking + seviye kilidi); son ses
ffmpeg loudnorm ile -15 LUFS yapılır (dizi.son()).
"""
import subprocess

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve

SR = 44100
N = 0
music = sfx = vox = voice_mask = None
rng = np.random.default_rng(7)
duck = GAIN = None


def baslat(toplam, tohum=7):
    """Tamponları bölüm süresine göre kurar. Diğer her şeyden önce çağrılır."""
    global N, music, sfx, vox, voice_mask, rng
    N = int(SR * (toplam + 0.5))
    music = np.zeros((N, 2)); sfx = np.zeros((N, 2)); vox = np.zeros((N, 2))
    voice_mask = np.zeros(N)
    rng = np.random.default_rng(tohum)

def put(buf, sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or len(sig) == 0: return
    if i < 0: sig = sig[-i:]; i = 0
    j = min(N, i + len(sig)); s = sig[: j - i] * gain
    buf[i:j, 0] += s * (1 - max(0, pan)); buf[i:j, 1] += s * (1 + min(0, pan))

def lp(x, fc, o=2): b, a = butter(o, fc / (SR / 2), "low"); return lfilter(b, a, x)
def hp(x, fc, o=2): b, a = butter(o, fc / (SR / 2), "high"); return lfilter(b, a, x)
def bp(x, lo, hi): b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], "band"); return lfilter(b, a, x)
def env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-t / d)
def fade(n, fi, fo):
    t = np.arange(n) / SR; return np.minimum(t / max(fi, 1e-3), 1) * np.minimum((n / SR - t) / max(fo, 1e-3), 1)

def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float64) / 32768

def reverb(x, secs=1.4, wet=0.25, damp=3000):
    n = int(SR * secs); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * (6.9 / secs))
    ir = lp(ir, damp); ir /= np.sqrt((ir ** 2).sum())
    y = fftconvolve(x, ir)[: len(x) + n]
    out = np.zeros(len(y)); out[: len(x)] = x
    return out * (1 - wet) + y * wet * 0.6



def sistem_mi(i):
    return i.startswith("S") or i.startswith("R_S")


def sesleri_yukle(cues, voice_path, sistem=sistem_mi, genis_yanki=()):
    """Her repliği normalize eder (0.13 RMS), Sistem satırlarına metalik/havadar işlem uygular, vox'a koyar."""
    for i, (s, d) in cues.items():
        p = voice_path(i)
        if not p:
            continue
        x = load(p)
        fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[::512]; er = np.sqrt((fr ** 2).mean(1))
        act = er[er > er.max() * 0.1]
        x = x * (0.13 / (np.sqrt((act ** 2).mean()) + 1e-9))
        x = np.tanh(x * 1.2) / 1.2
        if sistem(i):
            x = hp(x, 140)
            dl = int(0.011 * SR); y = x.copy(); y[dl:] += 0.35 * x[:-dl]
            x = reverb(y, 1.2, 0.22, 5000)
            if i in genis_yanki:
                x = reverb(x, 2.2, 0.3, 3000)
        else:
            x = reverb(x, 0.9, 0.12, 4000)
        put(vox, x, s, 1.0)
        a, b = int(s * SR), min(N, int((s + len(x) / SR) * SR)); voice_mask[a:b] = 1

def saw(f, n, det=0.0):
    t = np.arange(n) / SR; ph = (f * (1 + det)) * t; return 2 * (ph % 1) - 1

def drone(t0, t1, f=55, gain=0.12, bright=380):
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    s = sum(g * saw(f * m, n, det) for m, g, det in [(1, 1, 0), (1, 0.6, 0.004), (1.5, 0.4, -0.003), (0.5, 0.7, 0)])
    s = lp(s * (0.8 + 0.2 * np.sin(2 * np.pi * 0.12 * t)), bright)
    put(music, s * fade(n, 1.5, 0.6) * gain, t0, 1, -0.1); put(music, s[::-1][:n] * 0 + s * fade(n, 1.5, 0.6) * gain * 0.9, t0 + 0.013, 1, 0.1)

def pad(t0, t1, chord, gain=0.05, cutoff=1200):
    n = int((t1 - t0) * SR)
    s = sum(saw(f, n, 0.003) + saw(f, n, -0.003) for f in chord)
    s = lp(s, cutoff) * fade(n, 2.0, 1.0) * gain
    put(music, s, t0, 1, -0.2); put(music, s, t0 + 0.02, 1, 0.2)

def piano_note(f, dur=2.5):
    n = int(SR * dur); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (1.6 + k * 0.9)) / k ** 1.2 for k in range(1, 6))
    return s * np.minimum(t / 0.004, 1)

def pulse_hits(t0, t1, period, gain):
    t = t0
    while t < t1:
        n = int(0.5 * SR); tt = np.arange(n) / SR
        k = np.sin(2 * np.pi * 48 * tt) * np.exp(-tt * 9)
        put(music, k, t, gain * 0.6); t += period

# ---------------- sfx ----------------
def thump(f=52, d=0.35):
    n = int(SR * d); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-t * 30))) / SR) * env(n, 0.004, 0.09)
    return s + lp(rng.standard_normal(n), 180) * env(n, 0.002, 0.03) * 0.6
def heartbeat(t0, g=1.0): put(sfx, thump(), t0, g * 0.6); put(sfx, thump(46), t0 + 0.24, g * 0.42)
def impact(d=2.2, f0=70):
    n = int(SR * d); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(f0 * np.exp(-t * 1.2) + 28) / SR) * np.exp(-t * 1.6)
    s += lp(rng.standard_normal(n), 900) * np.exp(-t * 6) * 0.7
    return np.tanh(s * 1.6)
def noise_burst(d, lo=800):
    n = int(SR * d); x = rng.standard_normal(n); x = np.repeat(x[::12], 12)[:n]; x = np.round(x * 3) / 3
    return hp(x, lo) * env(n, 0.002, d * 0.6)
def blip(f=1500, d=0.03):
    n = int(SR * d); t = np.arange(n) / SR; return np.sign(np.sin(2 * np.pi * f * t)) * env(n, 0.001, 0.01) * 0.5
def chime(fs, d=1.0):
    n = int(SR * d); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 3) for f in fs) / len(fs) * np.minimum(t / 0.01, 1)
def thunder(d=3.0):
    n = int(SR * d); t = np.arange(n) / SR
    x = lp(rng.standard_normal(n), 300, 3) * (np.exp(-t * 1.2) + 0.5 * np.exp(-((t - 0.4) / 0.3) ** 2))
    return np.tanh(x * 4) * 0.8 + hp(rng.standard_normal(n), 2000) * np.exp(-t * 25) * 0.4
def alarm(d=1.0):
    n = int(SR * d); t = np.arange(n) / SR
    f = np.where((t * 4) % 1 < 0.5, 880, 620); ph = np.cumsum(f) / SR
    return lp(2 * (ph % 1) - 1, 2500) * fade(n, 0.02, 0.1)
def whoosh(d=0.6):
    n = int(SR * d); t = np.arange(n) / SR
    return lp(rng.standard_normal(n), 900, 2) * np.sin(np.pi * t / d) ** 2 * 2
def roar(d=1.8):
    n = int(SR * d); t = np.arange(n) / SR
    f = 90 + 40 * np.sin(np.pi * t / d) + 10 * np.sin(2 * np.pi * 23 * t)
    s = lp(rng.standard_normal(n), 600, 3) * 3 * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(f) / SR))
    s += 0.5 * (2 * ((np.cumsum(f * 1.5) / SR) % 1) - 1)
    return np.tanh(lp(s, 1200) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7 * 1.5)
def rewind_snd(d=1.2):
    n = int(SR * d); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(1800 * np.exp(-t * 2.4) + 200) / SR) * 0.3
    return (s + hp(rng.standard_normal(n), 2000) * 0.25 * (1 + np.sin(2 * np.pi * 30 * t))) * fade(n, 0.02, 0.08)
def rain(t0, t1, g):
    n = int((t1 - t0) * SR); x = hp(rng.standard_normal(n), 1500) * 0.5 + lp(rng.standard_normal(n), 400) * 0.3
    put(sfx, x * fade(n, 0.5, 0.5), t0, g, -0.2); put(sfx, x[::-1] * fade(n, 0.5, 0.5), t0, g, 0.2)
def tick(t0, t1, rate):
    t = t0
    while t < t1: put(sfx, blip(2400, 0.012), t, 0.25); t += 1 / rate
def clink(f0=None):
    n = int(SR * 0.5); t = np.arange(n) / SR
    f0 = f0 or rng.uniform(1800, 3200)
    return sum(np.sin(2 * np.pi * f0 * r * t) * np.exp(-t * (18 + 6 * r)) for r in (1, 2.76, 5.4)) / 3 * np.minimum(t / 0.001, 1)
def crowd(t0, t1, g):
    n = int((t1 - t0) * SR)
    out = np.zeros(n)
    for _ in range(7):  # several distant voices: band-limited noise with syllable-like envelopes
        x = bp(rng.standard_normal(n), rng.uniform(250, 450), rng.uniform(900, 1600))
        envl = lp(np.abs(rng.standard_normal(n // 2205 + 2)), 3).repeat(2205)[:n]
        envl = np.convolve(envl, np.ones(4410) / 4410, mode="same")
        out += x * (0.3 + envl)
    out = lp(out, 2000) * fade(n, 1.0, 0.8)
    out /= (np.abs(out).max() + 1e-9)
    put(sfx, out, t0, g, -0.3); put(sfx, out[::-1], t0, g * 0.8, 0.3)
def crackle(t0, t1, rate, g):
    t = t0
    while t < t1:
        m = int(SR * 0.01); put(sfx, hp(rng.standard_normal(m), 1500) * env(m, 0.0005, 0.002), t, g * rng.uniform(0.3, 1), rng.uniform(-0.6, 0.6))
        t += rng.exponential(1 / rate)
def steps(t0, t1, rate, g, crunch=0.5):
    t = t0
    while t < t1:
        put(sfx, thump(60, 0.15), t, g); put(sfx, lp(hp(rng.standard_normal(int(SR * 0.06)), 800), 4000) * env(int(SR * 0.06), 0.002, 0.02), t, g * crunch)
        t += 1 / rate


def bell(f=196, d=3.5):
    n = int(SR * d); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * m * t) * np.exp(-t * (0.9 + k * 0.6)) * g for k, (m, g) in enumerate([(1, 1), (2.01, 0.5), (2.76, 0.35), (5.4, 0.2)])) * np.minimum(t / 0.004, 1) * 0.5
def wood_hit(d=0.25):
    n = int(SR * d); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 420 * t) * 0.5 + bp(rng.standard_normal(n), 300, 2500)) * env(n, 0.001, 0.04)
def gulp(t0):
    for k in range(2):
        n = int(SR * 0.18); t = np.arange(n) / SR
        put(sfx, np.sin(2 * np.pi * np.cumsum(180 + 260 * t / 0.18) / SR) * env(n, 0.01, 0.06), t0 + k * 0.32, 0.6)
def arpeggio(t0, fs, step=0.09, g=0.35, d=1.4):
    for k, f in enumerate(fs): put(sfx, chime([f, f * 2], d), t0 + k * step, g)
def wind(t0, t1, g):
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 200, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * t) * np.sin(2 * np.pi * 0.05 * t + 1))
    put(sfx, x * fade(n, 1.0, 1.0), t0, g, -0.3); put(sfx, x[::-1] * fade(n, 1.0, 1.0), t0, g, 0.3)
def crickets(t0, t1, g):
    t = t0
    while t < t1:
        n = int(SR * 0.05); tt = np.arange(n) / SR
        c = np.sin(2 * np.pi * 4300 * tt) * (np.sin(2 * np.pi * 60 * tt) > 0) * env(n, 0.003, 0.02)
        for k in range(3): put(sfx, c, t + k * 0.06, g, rng.uniform(-0.8, 0.8))
        t += rng.uniform(0.5, 1.1)
def rustle(t0, d, g):
    n = int(SR * d); put(sfx, bp(rng.standard_normal(n), 1500, 6000) * fade(n, 0.05, 0.2) * (0.5 + 0.5 * np.abs(np.sin(np.arange(n) / SR * 23))), t0, g, 0.3)



def splash(d=1.2):
    n = int(SR * d); t = np.arange(n) / SR
    s = bp(rng.standard_normal(n), 250, 5000) * (np.exp(-t * 7) + 0.3 * np.exp(-t * 2))
    for k in range(14):  # kabarcıklar
        m = int(SR * 0.06); tt = np.arange(m) / SR; f = rng.uniform(500, 1400)
        b = np.sin(2 * np.pi * np.cumsum(f * (1 + 2 * tt / 0.06)) / SR) * env(m, 0.002, 0.02)
        i = int(SR * rng.uniform(0.08, d * 0.8)); s[i:i + m] += b[: max(0, min(m, n - i))] * 0.3
    return np.tanh(s * 1.4)
def riser(d=3.0):
    n = int(SR * d); t = np.arange(n) / SR
    f = 120 * (2 ** (t / d * 3))
    s = 0.4 * (2 * ((np.cumsum(f) / SR) % 1) - 1) + hp(rng.standard_normal(n), 1500) * (t / d) ** 2
    return lp(s, 6000) * (t / d) ** 1.5
def glitch_snd(d=0.5):
    n = int(SR * d); out = np.zeros(n); i = 0
    while i < n:
        m = int(SR * rng.uniform(0.01, 0.05)); f = rng.choice([180, 440, 900, 1800, 3200])
        tt = np.arange(m) / SR; out[i:i + m] += (np.sign(np.sin(2 * np.pi * f * tt)) * 0.4)[: max(0, n - i)]
        i += m + int(SR * rng.uniform(0, 0.03))
    return out * fade(n, 0.005, 0.05)
def tape_stop(d=0.9):
    n = int(SR * d); t = np.arange(n) / SR
    f = 220 * (1 - t / d) ** 2 + 20
    return lp(2 * ((np.cumsum(f) / SR) % 1) - 1, 1200) * (1 - t / d) * 0.6
def water_lap(t0, t1, g):
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    x = lp(rng.standard_normal(n), 700) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.6 * t + np.sin(2 * np.pi * 0.23 * t) * 2))
    put(sfx, x * fade(n, 0.6, 0.6), t0, g, -0.2); put(sfx, x[::-1] * fade(n, 0.6, 0.6), t0, g, 0.2)
def sword(d=0.5):
    return whoosh(d) * 0.8 + np.concatenate([np.zeros(int(SR * d * 0.55)), clink(2600)])[: int(SR * d) + int(SR * 0.5)][: int(SR * d)] * 0


# ======================= v3 ses: gerçekçi katman =======================
def _formant(x, fl):
    return sum(g * bp(x, max(40, f - bw / 2), min(SR / 2 - 100, f + bw / 2)) for f, bw, g in fl)

def _norm(x, p=0.9): return x / (np.abs(x).max() + 1e-9) * p

def growl(d=1.2, f=70):
    """Formantlı hırlama: jitterli gırtlak darbeleri + takırtı + nefes."""
    n = int(SR * d); t = np.arange(n) / SR
    jit = lp(rng.standard_normal(n), 25) * 6
    f0 = f * (1 + 0.07 * np.sin(2 * np.pi * 2.7 * t) + 0.05 * jit)
    ph = np.cumsum(f0) / SR
    src = np.exp(-(ph % 1) / 0.05) - 0.1
    src += 0.4 * np.exp(-((ph * 0.5) % 1) / 0.05)               # alt harmonik: gövde titreşimi
    rattle = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * np.cumsum(28 + 8 * jit) / SR))
    src = src * rattle + bp(rng.standard_normal(n), 300, 3000) * 0.35
    s = _formant(src, [(260, 160, 1.0), (680, 300, 0.8), (1450, 500, 0.35), (2600, 900, 0.12)])
    swell = 0.6 + 0.4 * lp(np.abs(rng.standard_normal(n)), 3) * 2.5
    s = _norm(s * np.clip(swell, 0.3, 1.2) * fade(n, 0.12, 0.3))
    return np.tanh(s * 1.6) * 0.85

def snarl(d=0.5):
    n = int(SR * d)
    s = growl(d, 120) + bp(rng.standard_normal(n), 1500, 5000) * env(n, 0.01, 0.12) * 0.6
    return _norm(s, 1.0)

def howl(d=3.0, f0=420, peak=650):
    """Uluma: yükselen ton, gecikmeli vibrato, 'uu'->'aa' ünlü geçişi, nefes."""
    n = int(SR * d); t = np.arange(n) / SR
    c = np.sin(np.pi * np.clip(t / (d * 0.75), 0, 1)) ** 0.8
    vib = np.clip((t - 0.5) / 0.8, 0, 1) * 9 * np.sin(2 * np.pi * 5.2 * t)
    f = f0 + (peak - f0) * c + vib - 120 * np.clip((t - d * 0.8) / (d * 0.2), 0, 1) ** 2
    ph = np.cumsum(f) / SR
    src = sum(np.sin(2 * np.pi * k * ph) / k ** 1.1 for k in range(1, 7))
    uu = _formant(src, [(380, 200, 1.0), (850, 300, 0.4)])
    aa = _formant(src, [(720, 300, 1.0), (1150, 400, 0.6), (2500, 700, 0.12)])
    s = uu * (1 - c) + aa * c
    s += bp(rng.standard_normal(n), 700, 2600) * 0.15 * c
    s = _norm(s * fade(n, 0.3, 0.9))
    return reverb(s * 0.6, 2.0, 0.35, 3500)

def yelp(d=0.5):
    n = int(SR * d); t = np.arange(n) / SR
    f = 950 + 650 * np.exp(-t * 7)
    src = sum(np.sin(2 * np.pi * k * np.cumsum(f) / SR) / k for k in range(1, 5))
    s = _formant(src, [(1100, 500, 1.0), (2400, 800, 0.4)]) * env(n, 0.004, 0.14)
    return _norm(s + hp(rng.standard_normal(n), 2500) * env(n, 0.002, 0.04) * 0.3, 0.85)

def _yaprak(n, adet=6, yay=0.06):
    out = np.zeros(n)
    for _ in range(adet):
        m = int(SR * rng.uniform(0.003, 0.012)); i = int(SR * rng.uniform(0, yay))
        c = hp(rng.standard_normal(m), 2500) * env(m, 0.0003, 0.003)
        out[i:i + m] += c[: max(0, min(m, n - i))] * rng.uniform(0.3, 1)
    return out

def adim(agir=1.0):
    """Orman zemininde çizme: gümleme + toprak + yaprak çıtırtısı."""
    n = int(SR * 0.3); t = np.arange(n) / SR
    low = np.sin(2 * np.pi * np.cumsum(62 * (1 + 1.4 * np.exp(-t * 45))) / SR) * env(n, 0.002, 0.045)
    dirt = bp(rng.standard_normal(n), 150, 1400) * env(n, 0.001, 0.035)
    return low * 0.9 * agir + dirt * 0.55 + _yaprak(n) * 0.45

def pati(agir=0.6):
    n = int(SR * 0.2); t = np.arange(n) / SR
    low = np.sin(2 * np.pi * np.cumsum(95 * (1 + np.exp(-t * 50))) / SR) * env(n, 0.002, 0.03)
    tirnak = hp(rng.standard_normal(n), 3500) * env(n, 0.0005, 0.006)
    return low * agir + bp(rng.standard_normal(n), 300, 2000) * env(n, 0.001, 0.025) * 0.4 + tirnak * 0.3 + _yaprak(n, 3, 0.03) * 0.3

def adimlar(t0, t1, aralik, g, pan=0.0, agir=1.0):
    t, k = t0, 0
    while t < t1:
        put(sfx, adim(agir * (1.0 if k % 2 else 0.85)), t + rng.uniform(-0.008, 0.008), g, pan); t += aralik; k += 1

def dortnala_ses(t0, t1, dongu, g, pan=0.0, kay=0.0):
    """Dörtnala: döngü başına 4 basış (arka-arka-ön-ön)."""
    k = 0
    while True:
        b = t0 + (k - kay) * dongu
        if b >= t1: break
        for o, a in ((0.0, 1.0), (0.09, 0.8), (0.42, 0.9), (0.5, 0.7)):
            if t0 <= b + o * dongu < t1: put(sfx, pati(0.7 * a), b + o * dongu, g * a, pan)
        k += 1

def yuruyus_pati(t0, t1, dongu, g, pan=0.0, agir=0.6):
    t = t0
    while t < t1:
        put(sfx, pati(agir), t, g * rng.uniform(0.7, 1), pan); t += dongu / 4

def metal_cinlama(f0=1350, d=2.4):
    """Kılıç: uyumsuz kipler, birbirine yakın çiftler -> vuru (çınlama)."""
    n = int(SR * d); t = np.arange(n) / SR
    s = np.zeros(n)
    for r, g, dk in ((1, 1, 2.2), (2.32, 0.7, 3.0), (4.25, 0.45, 4.5), (6.63, 0.3, 6), (9.38, 0.18, 8)):
        for det in (0, 0.0035):
            s += np.sin(2 * np.pi * f0 * r * (1 + det) * t + rng.uniform(0, 6)) * np.exp(-t * dk) * g
    s += hp(rng.standard_normal(n), 4000) * np.exp(-t * 60) * 1.5
    return _norm(s * np.minimum(t / 0.0005, 1), 0.9)

def et_kesik(d=0.5):
    """Kılıcın ete girişi: kısa ıslak yırtılma + boğuk darbe + sızma."""
    n = int(SR * d); t = np.arange(n) / SR
    yirt = bp(rng.standard_normal(n), 1400, 6500) * np.exp(-t * 26) * (1 + 0.6 * np.sin(2 * np.pi * 70 * t))
    boguk = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-t * 8) + 40) / SR) * np.exp(-t * 14)
    islak = bp(rng.standard_normal(n), 300, 1800) * np.exp(-t * 9) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t) ** 2)
    return np.tanh((yirt * 0.9 + boguk * 0.8 + islak * 0.5) * 1.5) * np.minimum(t / 0.002, 1)


def kesik_suzulme(d=0.35):
    """Kılıç savrulması: yükselen sonra düşen bant (Doppler hissi)."""
    n = int(SR * d); t = np.arange(n) / SR
    x = rng.standard_normal(n); e = np.sin(np.pi * t / d) ** 3
    lo, hi = bp(x, 300, 1200), bp(x, 1200, 5000)
    m = np.clip(t / d * 1.6, 0, 1)
    return _norm((lo * (1 - m) + hi * m * np.sin(np.pi * m)) * e, 0.9)

def yaylilar(t0, t1, notalar, g=0.03, parlak=2200, atak=1.8):
    """Yaylı grubu: nota başına 6 hafif kayık testere + gecikmeli vibrato."""
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    L = np.zeros(n); R = np.zeros(n)
    for f in notalar:
        for v in range(6):
            det = rng.uniform(-0.006, 0.006)
            vib = 1 + 0.004 * np.sin(2 * np.pi * rng.uniform(4.6, 5.8) * t + rng.uniform(0, 6))
            ph = np.cumsum(f * (1 + det) * vib) / SR; s = 2 * (ph % 1) - 1
            (L if v % 2 else R)[:] += s
    sh = fade(n, atak, 1.5) * g / (len(notalar) * 3)
    L = _formant(L, [(f, f * 0.8, 1) for f in (450, 1200)]) * 0.5 + lp(L, parlak) * 0.7
    R = _formant(R, [(f, f * 0.8, 1) for f in (450, 1200)]) * 0.5 + lp(R, parlak) * 0.7
    put(music, L * sh, t0, 1, -0.6); put(music, R * sh, t0, 1, 0.6)

def koro(t0, t1, notalar, g=0.03):
    """'Aah' korosu: titreşimli kaynak + ünlü formantları."""
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for f in notalar:
        for v in range(4):
            vib = 1 + 0.006 * np.sin(2 * np.pi * rng.uniform(4.8, 5.6) * t + rng.uniform(0, 6))
            ph = np.cumsum(f * (1 + rng.uniform(-0.005, 0.005)) * vib) / SR
            s += np.exp(-(ph % 1) / 0.12)
    s = _formant(s - s.mean(), [(730, 160, 1.0), (1090, 200, 0.6), (2440, 300, 0.25), (3400, 400, 0.1)])
    s = _norm(s) * fade(n, 2.0, 2.0) * g
    s = reverb(s, 2.5, 0.4, 4000)
    put(music, s, t0, 1, -0.25); put(music, s, t0 + 0.017, 0.9, 0.25)

def taiko(t0, g=0.3, f=58):
    n = int(SR * 1.2); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.5 * np.exp(-t * 18))) / SR) * np.exp(-t * 4.5)
    s += lp(rng.standard_normal(n), 1200) * np.exp(-t * 40) * 0.5
    put(music, np.tanh(s * 1.5), t0, g)

def cello_ostinato(t0, t1, aralik, notalar, g=0.05):
    t, k = t0, 0
    while t < t1:
        f = notalar[k % len(notalar)]; n = int(SR * aralik * 0.95); tt = np.arange(n) / SR
        s = sum((2 * ((f * (1 + d) * tt) % 1) - 1) for d in (-0.004, 0, 0.004)) / 3
        s = (lp(s, 1600) * np.exp(-tt * 12) + lp(s, 700) * (1 - np.exp(-tt * 12))) * env(n, 0.008, aralik * 0.6)
        put(music, s, t, g * (1.25 if k % 4 == 0 else 1), -0.2); t += aralik; k += 1

def ruzgar(t0, t1, g):
    """Hamleli rüzgâr: bant ortası hamleyle kayar."""
    n = int((t1 - t0) * SR)
    hamle = np.clip(lp(rng.standard_normal(n), 0.4, 1) * 40 + 0.5, 0.15, 1.3)
    x = rng.standard_normal(n)
    s = bp(x, 150, 500) * (1.2 - hamle * 0.5) + bp(x, 500, 1800) * hamle * 0.8
    s = s * hamle * fade(n, 1.5, 1.5)
    put(sfx, s, t0, g, -0.4); put(sfx, np.roll(s, int(SR * 0.7)), t0, g * 0.9, 0.4)

def baykus(t0, g=0.05, pan=-0.6):
    for k, (o, d) in enumerate(((0, 0.35), (0.55, 0.18), (0.8, 0.6))):
        n = int(SR * d); tt = np.arange(n) / SR
        f = 380 * (1 - 0.06 * tt / d)
        s = _formant(np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR), [(400, 300, 1)])
        put(sfx, reverb(s * fade(n, 0.06, 0.12), 1.8, 0.45, 2500), t0 + o, g, pan)

def orman_ir(d=2.4, tohum=0):
    r = np.random.default_rng(tohum); n = int(SR * d); t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t * 6.9 / d)
    ir = lp(ir, 2500) * 0.6 + lp(ir, 6000) * np.exp(-t * 12) * 0.4     # tiz hızlı sönsün
    for _ in range(14):   # ağaç gövdelerinden erken yansımalar
        i = int(SR * r.uniform(0.012, 0.12)); ir[i] += r.uniform(-1, 1) * 3 * np.exp(-i / SR * 8)
    ir[: int(SR * 0.008)] = 0
    return ir / np.sqrt((ir ** 2).sum())



# ---------------- nefes, efor, foley, akarsu ----------------
def _nefes1(d, ver=True, sert=1.0):
    """Tek nefes: gürültü kaynağı + ağız/burun formantları; ver=True dışarı, False içeri (daha tiz, ıslıklı)."""
    n = int(SR * d); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    if ver:
        s = _formant(x, [(700, 500, 1.0), (1300, 600, 0.6), (2600, 900, 0.25)])
        e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.4 * np.exp(-t / (d * 0.9))
    else:
        s = _formant(x, [(1100, 500, 0.7), (2300, 700, 0.8), (4200, 1500, 0.4)])
        e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.8
    return _norm(s * e * sert, 0.8)


def nefesler(t0, t1, aralik, g, pan=0.0, sert=1.0, dalga=0.15):
    """Ritmik soluma (koşu, korku): içeri-dışarı çiftleri. aralik: bir nefes döngüsü (sn)."""
    t, k = t0, 0
    while t < t1:
        d = aralik * rng.uniform(0.85, 1.1)
        put(sfx, _nefes1(d * 0.38, False, sert), t, g * 0.55, pan)
        put(sfx, _nefes1(d * 0.55, True, sert), t + d * 0.42, g, pan)
        t += d * (1 + rng.uniform(-dalga, dalga) * 0.3); k += 1


def nefes_kes(t0, g=0.5, pan=0.0):
    """Şaşkınlık/korku anı: kısa, sert içe çekiş."""
    put(sfx, _nefes1(0.28, False, 1.6), t0, g, pan)


def nefes_ver(t0, g=0.4, d=1.1, pan=0.0):
    """Rahatlama: uzun, yavaş nefes verme."""
    put(sfx, _nefes1(d, True, 0.8), t0, g, pan)


def efor(t0, g=0.5, pan=0.0):
    """Darbe/sıçrama anında boğuk efor sesi (sesli 'hıh'): kısa gırtlak + nefes."""
    n = int(SR * 0.32); t = np.arange(n) / SR
    f = 150 * (1 - 0.25 * t / 0.32)
    src = np.exp(-((np.cumsum(f) / SR) % 1) / 0.06) - 0.15
    s = _formant(src + rng.standard_normal(n) * 0.5, [(650, 300, 1.0), (1200, 400, 0.5), (2500, 700, 0.15)])
    put(sfx, _norm(s * env(n, 0.01, 0.12), 0.8), t0, g, pan)


def hisirti(t0, d=0.35, g=0.12, pan=0.0):
    """Kumaş hışırtısı (kıyafet): bantlı gürültü, düzensiz genlik."""
    n = int(SR * d); t = np.arange(n) / SR
    am = np.clip(lp(np.abs(rng.standard_normal(n)), 40) * 4, 0, 1.5)
    s = bp(rng.standard_normal(n), 1800, 7000) * am * np.sin(np.pi * np.clip(t / d, 0, 1))
    put(sfx, _norm(s, 0.7), t0, g, pan)


def akarsu(t0, t1, g, pan=0.0):
    """Akan dere: geniş bant akış + kabarcık/şıpırtı tanecikleri."""
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    akis = bp(x, 300, 1800) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.3 * t + np.sin(2 * np.pi * 0.11 * t) * 2))
    akis += hp(x, 3000) * 0.15
    tane = np.zeros(n)
    for _ in range(int((t1 - t0) * 28)):
        m = int(SR * rng.uniform(0.01, 0.035)); i = int(rng.uniform(0, n - m)); tt = np.arange(m) / SR
        f = rng.uniform(600, 2200)
        tane[i:i + m] += np.sin(2 * np.pi * np.cumsum(f * (1 + 1.5 * tt / tt[-1])) / SR) * env(m, 0.001, 0.008) * rng.uniform(0.2, 0.6)
    s = _norm(akis + tane * 0.8, 0.8) * fade(n, 1.0, 1.0)
    put(sfx, s, t0, g, pan - 0.2); put(sfx, s[::-1], t0, g * 0.8, pan + 0.2)


# ---------------- sinematik (B5) ----------------
def braam(d=3.0, f=43.65, g=1.0):
    """Sinematik 'BRAAM': kalın pirinç benzeri alçak vuruş (testere yığını + sert atak + doyum)."""
    n = int(SR * d); t = np.arange(n) / SR
    s = sum(saw(f * m, n, det) * a for m, a, det in [(1, 1, 0), (1, 0.8, 0.006), (1, 0.8, -0.006), (2, 0.6, 0.003),
                                                       (1.5, 0.35, 0), (0.5, 0.9, 0)])
    acik = 300 + 2200 * np.exp(-t * 2.2)            # filtre açılıp kapanır (pirinç 'bıraam')
    out = np.zeros(n); blk = 2048
    for k in range(0, n, blk):
        out[k:k + blk] = lp(s[max(0, k - 512):k + blk], float(acik[k]))[-len(s[k:k + blk]):]
    out = np.tanh(out * 2.2) * env(n, 0.01, d * 0.45)
    return out * g * 0.5


def sub_drop(d=2.0, f0=90, f1=28):
    """Alçak frekans düşüşü (gerilim çözülme / zaman atlaması)."""
    n = int(SR * d); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 2.5)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.005, d * 0.5) * 0.9


def shepard(t0, t1, g=0.04, taban=110):
    """Sonsuz yükselen ton (Shepard): kovalamaca gerilimi hiç çözülmez."""
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    s = np.zeros(n); hiz = 0.12
    for k in range(6):
        oct_ = (k + t * hiz) % 6
        f = taban * 2 ** oct_
        a = np.exp(-((oct_ - 3) / 1.3) ** 2)
        s += np.sin(2 * np.pi * np.cumsum(f) / SR) * a
    s = s / 3 * fade(n, 1.0, 0.6) * g
    put(music, s, t0, 1, -0.3); put(music, s, t0 + 0.011, 1, 0.3)


def veri_cizirti(d=1.0, yogun=1.0):
    """Dijital veri cızırtısı: bit kırma + hızlı tonal çırpıntı (silinme / arayüz çöküşü)."""
    n = int(SR * d); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    hold = rng.integers(4, 40)
    x = np.repeat(x[::hold], hold)[:n]
    x = np.round(x * 2) / 2
    ton = np.sign(np.sin(2 * np.pi * np.cumsum(800 + 2400 * (rng.random(n // 2205 + 1).repeat(2205)[:n])) / SR))
    kapi = (rng.random(n // 1100 + 1).repeat(1100)[:n] < 0.55 * yogun)
    return hp(x * 0.5 + ton * 0.35, 300) * kapi * fade(n, 0.01, 0.08) * 0.6


def saat_tiki(t0, t1, aralik=0.5, g=0.12, f=2600):
    """Gerilim saati: tik-tak (aralik küçüldükçe hızlanır)."""
    t, k = t0, 0
    while t < t1:
        n = int(0.03 * SR); tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * (f if k % 2 == 0 else f * 0.8) * tt) * np.exp(-tt * 300)
        put(sfx, s, t, g, 0.15 if k % 2 else -0.15); t += aralik; k += 1


def yagmur_katman(t0, t1, g, yakin=0.5):
    """Yağmur: uzak hışırtı + yakın damla çıtırtıları (gerçekçi)."""
    n = int((t1 - t0) * SR)
    for ch, pan in ((0, -0.5), (1, 0.5)):
        x = bp(rng.standard_normal(n), 1200, 7000) * 0.35 + lp(rng.standard_normal(n), 500) * 0.25
        dam = np.zeros(n)
        for _ in range(int((t1 - t0) * 70 * yakin)):
            i = rng.integers(0, n - 400); m = rng.integers(60, 300)
            dam[i:i + m] += rng.standard_normal(m) * np.exp(-np.arange(m) / (m / 5)) * rng.uniform(0.3, 1)
        x += hp(dam, 1800) * 0.5
        put(sfx, x * fade(n, 1.2, 1.0), t0, g, pan)


def gok_gurultusu(t0, g=0.5, pan=0.0):
    """Yakın şimşek: çatırtı + uzun gürleme."""
    put(sfx, hp(rng.standard_normal(int(0.25 * SR)), 1500) * env(int(0.25 * SR), 0.001, 0.05), t0, g * 0.7, pan)
    put(sfx, thunder(4.0), t0 + 0.08, g, pan)


def ters_cash(d=1.2):
    """Ters zil/cash (reverse cymbal): kesme öncesi emiş."""
    n = int(SR * d); t = np.arange(n) / SR
    x = hp(rng.standard_normal(n), 3000) * np.exp(-t * 3)
    return x[::-1] * 0.6


def kristal(fs=(1318.5, 1760, 2637), d=2.0):
    """Büyülü şifa: parlak kristal arpej."""
    n = int(SR * d); out = np.zeros(n)
    for k, f in enumerate(fs * 2):
        i = int(k * 0.07 * SR); m = n - i; tt = np.arange(m) / SR
        out[i:] += np.sin(2 * np.pi * f * (1 + 0.5 * (k >= len(fs))) * tt) * np.exp(-tt * 2.5) * 0.3
    return reverb(out, 1.8, 0.4, 7000)[:n]


# ---------------- miks ----------------
def miksle(cikti, yanki=None, yanki_sfx=0.35, yanki_muzik=0.18):
    """yanki: N uzunluğunda 0..1 dizi (orman yankısı gönderme miktarı) ya da None (her yerde 1)."""
    global duck, GAIN
    yk = np.ones(N) if yanki is None else yanki
    for _buf, _w in ((sfx, yanki_sfx), (music, yanki_muzik)):
        for ch in range(2):
            _buf[:, ch] += fftconvolve(_buf[:, ch] * yk, orman_ir(2.4, ch))[:N] * _w
    from scipy.ndimage import uniform_filter1d
    duck = lp(uniform_filter1d(voice_mask.astype(float), int(0.25 * SR), mode="constant"), 5)   # = kutu ortalaması (hızlı)
    bg = music * (1 - 0.8 * duck)[:, None] + sfx * (1 - 0.7 * duck)[:, None]

    def envl(x, w=2205):
        p = uniform_filter1d((x ** 2).mean(1) if x.ndim > 1 else x ** 2, w, mode="constant"); return np.sqrt(np.maximum(p, 0))
    ve, be = envl(vox), envl(bg)
    g = np.ones(N)
    spk = ve > 0.01
    g[spk] = np.minimum(1.0, ve[spk] * 10 ** (-14 / 20) / (be[spk] + 1e-9))
    gs = g.copy()
    cur, blk = 1.0, 441      # hızlı iniş, 0.25 sn bırakma
    for k in range(0, N, blk):
        tgt = g[k:k + blk].min()
        cur = tgt if tgt < cur else cur + (tgt - cur) * (1 - np.exp(-blk / (0.25 * SR)))
        gs[k:k + blk] = cur
    GAIN = gs
    mix = bg * gs[:, None] + vox * 1.0
    mix = np.tanh(mix * 1.15) * 0.92
    wavfile.write(cikti, SR, (mix * 32767).astype(np.int16))
    print("audio ok", round(N / SR, 2), "s, peak", round(float(np.abs(mix).max()), 3))
    return mix
