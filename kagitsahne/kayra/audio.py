import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
T = 15.5
N = int(SR * T)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
t_all = np.arange(N) / SR

def add(sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    j = min(N, i + len(sig))
    if j <= i: return
    s = sig[: j - i] * gain
    L[i:j] += s * (1 - max(0, pan))
    R[i:j] += s * (1 + min(0, pan))

def lp(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "low"); return lfilter(b, a, x)

def hp(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "high"); return lfilter(b, a, x)

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)

def thump(f=52, dur=0.35):
    n = int(SR * dur); t = np.arange(n) / SR
    fr = f * (1 + 0.6 * np.exp(-t * 30))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    s = np.sin(ph) * env(n, 0.004, 0.09)
    s += lp(rng.standard_normal(n), 180) * env(n, 0.002, 0.03) * 0.6
    return s

def heartbeat(t0, gain=1.0):
    add(thump(), t0, gain); add(thump(46), t0 + 0.24, gain * 0.7)

def drone(t0, t1, f=55, gain=0.12):
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for k, (m, g) in enumerate([(1, 1), (1.5, 0.5), (2.01, 0.35), (0.5, 0.6)]):
        ph = 2 * np.pi * f * m * t + 0.8 * np.sin(2 * np.pi * 0.15 * t + k)
        s += g * (2 * ((ph / (2 * np.pi)) % 1) - 1)
    s = lp(s, 380)
    fade = np.minimum(t / 1.5, 1) * np.minimum((t1 - t0 - t) / 0.3, 1)
    return s * fade * gain

def noise_burst(dur, fc_lo=800, fc_hi=None, crush=True):
    n = int(SR * dur)
    x = rng.standard_normal(n)
    if crush:
        step = 12
        x = np.repeat(x[::step], step)[:n]
        x = np.round(x * 3) / 3
    x = hp(x, fc_lo)
    return x * env(n, 0.002, dur * 0.6)

def blip(f=1400, dur=0.035):
    n = int(SR * dur); t = np.arange(n) / SR
    return np.sign(np.sin(2 * np.pi * f * t)) * env(n, 0.001, 0.012) * 0.5

def chime(fs, dur=0.9):
    n = int(SR * dur); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 3) for f in fs)
    return s * np.minimum(t / 0.01, 1) / len(fs)

def alarm(dur=1.0):
    n = int(SR * dur); t = np.arange(n) / SR
    f = np.where((t * 4) % 1 < 0.5, 880, 620)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = 2 * ((ph / (2 * np.pi)) % 1) - 1
    return lp(s, 2500) * np.minimum(t / 0.02, 1) * np.minimum((dur - t) / 0.1, 1)

def impact(dur=2.2, f0=70):
    n = int(SR * dur); t = np.arange(n) / SR
    fr = f0 * np.exp(-t * 1.2) + 28
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 1.6)
    s += lp(rng.standard_normal(n), 900) * np.exp(-t * 6) * 0.7
    s += hp(rng.standard_normal(n), 3000) * np.exp(-t * 20) * 0.3
    return np.tanh(s * 1.6)

def roar(dur=1.6):
    n = int(SR * dur); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    x = lp(x, 600, 3) * 3
    f = 90 + 40 * np.sin(np.pi * t / dur) + 10 * np.sin(2 * np.pi * 23 * t)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    s = x * (0.6 + 0.4 * tone)
    s += 0.5 * (2 * ((np.cumsum(f * 1.5) / SR) % 1) - 1)
    s = lp(s, 1200)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.7
    return np.tanh(s * e * 1.5)

def wing_whoosh(dur=0.5):
    n = int(SR * dur); t = np.arange(n) / SR
    x = lp(rng.standard_normal(n), 400, 2)
    return x * np.sin(np.pi * t / dur) ** 2 * 2.5

def rewind(dur=1.0):
    n = int(SR * dur); t = np.arange(n) / SR
    f = 1800 * np.exp(-t * 2.4) + 200
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3
    s += hp(rng.standard_normal(n), 2000) * 0.25 * (1 + np.sin(2 * np.pi * 30 * t))
    return s * np.minimum((dur - t) / 0.08, 1)

# ---- timeline ----
for tt, g in [(0.15, 0.9), (0.95, 1.0), (1.7, 1.0), (2.45, 0.9)]:
    heartbeat(tt, g)
add(lp(rng.standard_normal(int(SR * 1.2)), 300) * env(int(SR * 1.2), 0.4, 0.5) * 0.5, 1.2)  # breath in
add(drone(1.5, 13.0), 1.5)
# town ambience (wind + distant murmur)
amb = lp(rng.standard_normal(int(SR * 10)), 500) * 0.05
amb *= np.minimum(np.arange(len(amb)) / SR / 1.5, 1)
add(amb, 2.0, 1.0, -0.2); add(amb[::-1], 2.0, 1.0, 0.2)
# HUD boot
add(noise_burst(0.3), 4.0, 0.35)
add(chime([660, 990, 1320], 0.8), 4.35, 0.35)
for k in range(6): add(blip(1800 + k * 120, 0.02), 4.4 + k * 0.08, 0.15)
# sword scrape
add(hp(rng.standard_normal(int(SR * 0.4)), 2500) * env(int(SR * 0.4), 0.05, 0.12), 6.0, 0.25)
# panel open
add(chime([523, 784, 1046], 1.0), 6.7, 0.45)
add(noise_burst(0.2, 3000, crush=False), 6.7, 0.2)
def typing(s, t0, cps):
    for i, ch in enumerate(s):
        if ch != " ": add(blip(1500 + (i % 3) * 90), t0 + i / cps, 0.13)
typing("Sisteme hoş geldiniz.", 7.0, 28)
typing("Oyuncu: Kayra", 7.9, 28)
typing("Seviye: 1     Sınıf: —", 8.25, 28)
typing("Yeniden doğma noktası aranıyor...", 8.55, 40)
# red switch
add(noise_burst(0.4), 8.75, 0.6)
add(alarm(1.1), 8.9, 0.22)
typing("Can sıfırlandığında karakter geri getirilemez.", 9.2, 34)
# impact on ÖLÜM KALICIDIR
add(impact(2.2), 10.0, 0.95)
heartbeat(11.0, 0.9)
# dragon
add(wing_whoosh(0.6), 11.4, 0.5, -0.5)
add(roar(1.7), 11.55, 0.8)
add(wing_whoosh(0.6), 12.0, 0.6, 0.4)
add(impact(1.0, 50), 11.75, 0.4)
# rewind
add(rewind(1.0), 13.0, 0.7)
# title
add(impact(1.6, 60), 14.2, 0.75)
add(noise_burst(0.15), 14.2, 0.4)
for k in range(12): add(blip(900, 0.03), 14.2 + k / 14, 0.18)
heartbeat(14.9, 0.7)

mix = np.stack([L, R], 1)
mix = np.tanh(mix * 1.1) * 0.9
wavfile.write("audio.wav", SR, (mix * 32767).astype(np.int16))
print("peak", np.abs(mix).max())
