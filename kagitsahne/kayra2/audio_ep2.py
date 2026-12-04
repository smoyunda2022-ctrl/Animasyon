import subprocess, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, fftconvolve
from timeline import CUES, MARKS, TOTAL, voice_path

SR = 44100
N = int(SR * (TOTAL + 0.5))
music = np.zeros((N, 2)); sfx = np.zeros((N, 2)); vox = np.zeros((N, 2))
rng = np.random.default_rng(7)
M = MARKS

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

# ---------------- voices ----------------
voice_mask = np.zeros(N)
for i, (s, d) in CUES.items():
    p = voice_path(i)
    if not p: continue
    x = load(p)
    fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[::512]; er = np.sqrt((fr ** 2).mean(1))
    act = er[er > er.max() * 0.1]
    x = x * (0.13 / (np.sqrt((act ** 2).mean()) + 1e-9))
    x = np.tanh(x * 1.2) / 1.2
    if i.startswith("S"):
        # system: slightly metallic & airy
        x = hp(x, 140)
        dl = int(0.011 * SR); y = x.copy(); y[dl:] += 0.35 * x[:-dl]
        x = reverb(y, 1.2, 0.22, 5000)
        pass
        if i in ("S09", "S10"): x = reverb(x, 2.2, 0.3, 3000)
    elif False:
        x = reverb(x, 0.6, 0.12, 4000)  # narration (flashback)
    else:
        x = reverb(x, 0.9, 0.12, 4000)
    put(vox, x, s, 1.0)
    a, b = int(s * SR), min(N, int((s + len(x) / SR) * SR)); voice_mask[a:b] = 1

# ---------------- music ----------------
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

# ======================= episode 2 =======================
from words import WORDS
from timeline import CUES as _C
def w0(i, k): return WORDS[i][k][1] if i in WORDS else _C[i][0]
S01b_t = _C["S01b"][0]

def growl(d=1.2, f=70):
    n = int(SR * d); t = np.arange(n) / SR
    am = 0.55 + 0.45 * np.sin(2 * np.pi * (19 + 6 * np.sin(2 * np.pi * 1.3 * t)) * t)
    s = lp(rng.standard_normal(n), 500, 3) * 3 * am + 0.4 * (2 * ((np.cumsum(f * (1 + 0.1 * np.sin(2 * np.pi * 3 * t))) / SR) % 1) - 1)
    return np.tanh(lp(s, 900) * fade(n, 0.08, 0.2) * 1.4)
def snarl(d=0.5): return growl(d, 110) * 1.2
def yelp(d=0.5):
    n = int(SR * d); t = np.arange(n) / SR
    f = 900 + 700 * np.exp(-t * 6) + 60 * np.sin(2 * np.pi * 30 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.005, 0.15) * 0.8 + hp(rng.standard_normal(n), 2000) * env(n, 0.002, 0.05) * 0.3
def howl(d=3.0, f0=420, peak=650):
    n = int(SR * d); t = np.arange(n) / SR
    f = f0 + (peak - f0) * np.sin(np.pi * np.clip(t / (d * 0.7), 0, 1)) ** 0.8 + 8 * np.sin(2 * np.pi * 5.5 * t)
    ph = np.cumsum(f) / SR
    s = np.sin(2 * np.pi * ph) + 0.35 * np.sin(4 * np.pi * ph) + 0.15 * np.sin(6 * np.pi * ph)
    s = s * fade(n, 0.35, 0.9) + bp(rng.standard_normal(n), 600, 2400) * 0.12 * fade(n, 0.3, 0.9)
    return reverb(s * 0.5, 2.5, 0.45, 3000)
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

# ---- recap: episode 1 sound, sped up, quietly under the "previously" voice
import subprocess as _sp
from ep2 import RECAP_CLIPS, RECAP_SPEED
from ep2 import RECAP_INTRO
acc = 0.0
for a, b in RECAP_CLIPS:
    raw = _sp.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", "../kayra/render/audio.flac", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float64) / 32768
    put(sfx, x * fade(len(x), 0.12, 0.15), M["recap"] + RECAP_INTRO + acc, 1.0)
    acc += b - a
put(sfx, rewind_snd(0.8)[::-1], M["recap"], 0.4)

# ---- music
drone(0.0, M["recap"], 41.2, 0.12, 300)
pulse_hits(0.0, M["hook_hit"], 0.33, 0.25)
drone(M["grave"], M["forest"] + 0.5, 49, 0.07, 350)
pad(M["grave"] + 0.5, M["vanish"] + 1.0, [196, 233.1, 293.7], 0.035, 900)          # G minor, sad
put(music, piano_note(392, 3.0), M["potion"] + 0.1, 0.08); put(music, piano_note(466.2, 3.0), M["potion"] + 0.7, 0.07)
drone(M["forest"], M["hit1"], 41.2, 0.10, 320)                                       # forest dread
pad(M["eyes"], M["hit1"], [207.7, 220, 311.1], 0.04, 700)
pulse_hits(M["wolf_in"], M["hit1"], 0.5, 0.22)
drone(M["hit1"], M["win"], 55, 0.11, 500)                                            # fight
pulse_hits(M["hit1"], M["read"], 0.27, 0.3)
pad(M["bite1"], M["read"], [220, 233.1, 329.6], 0.04, 900)
pulse_hits(M["read"], M["strike"], 0.9, 0.3)                                         # slow-motion heartbeat tempo
pad(M["win"] + 0.2, M["moon"], [220, 277.2, 329.6, 440], 0.045, 1600)               # A major: victory
drone(M["moon"], M["end"] + 2, 36.7, 0.14, 280)                                      # red moon
pad(M["moon"] + 1.0, M["end"], [207.7, 220, 293.7, 311.1], 0.05, 700)
pulse_hits(M["howl"], M["end"], 0.42, 0.32)

# ---- sfx
heartbeat(0.05, 0.9); heartbeat(0.9, 0.9); heartbeat(1.7, 1.0)
put(sfx, alarm(0.9), 0.3, 0.08)
put(sfx, snarl(0.7), M["hook_hit"] - 0.6, 0.8, 0.3); put(sfx, whoosh(0.4), M["hook_hit"] - 0.4, 0.8)
put(sfx, impact(1.8), M["hook_hit"], 1.0); put(sfx, noise_burst(0.15), M["hook_hit"] - 0.05, 0.4)
wind(M["grave"], M["forest"], 0.05); crickets(M["grave"], M["forest"], 0.05)
for k in range(3): put(sfx, bell(130.8), M["grave"] + 0.3 + k * 2.2, 0.35, -0.4)     # city bell: gates closing
arpeggio(w0("S03", 0) - 0.05, [523.3, 659.3, 784])                                   # item get
put(sfx, chime([440, 554.4], 1.0), M["zone"] + 0.05, 0.3)
put(sfx, whoosh(1.0), w0("K01", 2) - 0.2, 0.35); put(sfx, chime([1318, 1760, 2093], 1.6), w0("K01", 2), 0.12)
wind(M["forest"], M["end"], 0.06); crickets(M["forest"], M["hit1"], 0.04)
steps(M["forest"] + 0.1, M["forest"] + 4.2, 2.6, 0.18, 0.7)
put(sfx, chime([293.7, 440], 1.8), M["forest"] + 0.3, 0.25)                         # zone banner
rustle(M["eyes"] + 0.6, 0.6, 0.25)
steps(w0("K03", 3) - 0.1, w0("K03", 3) + 0.6, 4, 0.18)
bush = CUES["K03"][0] + CUES["K03"][1] + 0.2
put(sfx, growl(1.3), bush + 0.2, 0.7)
put(sfx, growl(1.8, 60), M["wolf_in"] + 0.2, 0.7, 0.4); steps(M["wolf_in"], M["wolf_in"] + 1.3, 3.0, 0.12, 0.3)
put(sfx, whoosh(0.3), w0("K04", 4) - 0.15, 0.3)                                       # stick raised
put(sfx, whoosh(0.35), M["hit1"] + 0.1, 0.6); put(sfx, wood_hit(), M["hit1"] + 0.45, 0.9); put(sfx, blip(900, 0.05), M["hit1"] + 0.47, 0.5)
put(sfx, snarl(0.8), M["bite1"] + 0.0, 0.8, 0.3); put(sfx, whoosh(0.3), M["bite1"] + 0.3, 0.7)
put(sfx, impact(1.2, 90), M["bite1"] + 0.55, 0.9); put(sfx, snarl(0.4), M["bite1"] + 0.55, 0.8)
put(sfx, snarl(0.5), M["bite2"], 0.8, 0.3); put(sfx, whoosh(0.25), M["bite2"] + 0.15, 0.7)
put(sfx, impact(1.2, 90), M["bite2"] + 0.35, 0.9)
put(sfx, alarm(1.2), S01b_t, 0.08)
for k in range(5): heartbeat(S01b_t - 0.4 + k * 0.8, 0.9)
put(sfx, chime([880], 0.6), w0("K07", 1), 0.2)
gulp(M["gulp"] - 0.5)
arpeggio(M["gulp"] + 0.15, [392, 493.9, 587.3, 784], 0.07, 0.4, 1.6)                 # heal
put(sfx, growl(2.4, 55), M["read"] + 0.2, 0.25, 0.3)
heartbeat(w0("K08", 2), 0.7); heartbeat(w0("K08", 2) + 1.1, 0.8)
put(sfx, whoosh(0.4), M["strike"], 0.9)
put(sfx, impact(1.6, 80), M["strike"] + 0.35, 1.0); put(sfx, wood_hit(), M["strike"] + 0.35, 1.0); put(sfx, yelp(0.6), M["strike"] + 0.4, 0.7, 0.3)
put(sfx, chime([1568, 2093, 2637], 1.2), M["strike"] + 0.95, 0.25)                    # dissolve
arpeggio(w0("S06", 0), [523.3, 659.3], 0.1, 0.3)
arpeggio(w0("S07", 2) - 0.05, [523.3, 659.3, 784, 1046.5, 1318.5], 0.08, 0.45, 2.0)  # level up fanfare
put(sfx, chime([783.9, 1174.7], 1.4), M["loot"] + 0.15, 0.3); put(sfx, chime([1568, 2349], 2.0), M["loot"] + 0.5, 0.15)
put(sfx, whoosh(0.4), M["smirk"] - 0.1, 0.4)
put(sfx, impact(3.0, 45), M["moon"] + 0.2, 0.9); put(sfx, alarm(1.4), CUES["S09"][0] - 1.5, 0.12)
put(sfx, howl(3.2, 400, 640), M["howl"] + 0.1, 0.5, -0.3)
put(sfx, howl(2.0, 380, 560), M["howl"] + 2.9, 0.3, 0.5)
for k in range(6): put(sfx, howl(2.6 + k * 0.1, 360 + k * 25, 540 + k * 30), M["pack"] + 0.2 + k * 0.35, 0.14, -0.8 + k * 0.32)
put(sfx, growl(3.0, 50), M["pack"] + 0.5, 0.4)
put(sfx, impact(3.0, 40), M["end"] - 0.05, 1.0)

# ---------------- mix ----------------
duck = lp(np.convolve(voice_mask, np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same"), 5)
bg = music * (1 - 0.8 * duck)[:, None] + sfx * (1 - 0.7 * duck)[:, None]
# dialogue first: while anyone speaks, the background is held at least 14 dB under the voice
def envl(x, w=2205):
    p = np.convolve((x ** 2).mean(1) if x.ndim > 1 else x ** 2, np.ones(w) / w, mode="same"); return np.sqrt(p)
ve, be = envl(vox), envl(bg)
g = np.ones(N)
spk = ve > 0.01
g[spk] = np.minimum(1.0, ve[spk] * 10 ** (-14 / 20) / (be[spk] + 1e-9))
gs = g.copy()   # fast down (10 ms), slow up (250 ms)
a_dn, a_up = np.exp(-1 / (0.010 * SR)), np.exp(-1 / (0.25 * SR))
gs = g.copy()
from scipy.signal import lfilter as _lf
# two-pass smoothing: min-follow then release
cur = 1.0
blk = 441
for k in range(0, N, blk):
    tgt = g[k:k + blk].min()
    cur = tgt if tgt < cur else cur + (tgt - cur) * (1 - np.exp(-blk / (0.25 * SR)))
    gs[k:k + blk] = cur
GAIN = gs
mix = bg * gs[:, None] + vox * 1.0
mix = np.tanh(mix * 1.15) * 0.92
wavfile.write("render/audio.wav", SR, (mix * 32767).astype(np.int16))
print("audio ok", round(N / SR, 2), "s, peak", round(float(np.abs(mix).max()), 3))
