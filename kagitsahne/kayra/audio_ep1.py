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
    x = x / (np.abs(x).max() + 1e-9) * 0.82
    if i.startswith("S"):
        # system: slightly metallic & airy
        x = hp(x, 140)
        dl = int(0.011 * SR); y = x.copy(); y[dl:] += 0.35 * x[:-dl]
        x = reverb(y, 1.2, 0.22, 5000)
        if i == "S08": x = bp(x, 400, 3500) * 1.4  # through the headphones, whisper
        if i == "S01": x = reverb(x, 2.5, 0.35, 3000)
    elif i in ("K06", "K07", "K08", "K09", "K10", "K11", "K12"):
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
        put(music, k, t, gain); t += period

# game world: dark drone under hook/wake/system
drone(M["wake"] - 0.5, M["rewind"], 55, 0.10)
pad(M["panel"], M["red"], [220, 261.6, 329.6], 0.035)               # A minor shimmer under system intro
pad(M["red"] - 0.2, M["rewind"], [207.7, 246.9, 311.1], 0.05, 900)  # darker, tense
pulse_hits(M["red"], M["panel_close"], 0.75, 0.22)
# flashback: soft piano arpeggios (Am - F - C - G)
chords = [[220, 261.6, 329.6, 440], [174.6, 220, 261.6, 349.2], [261.6, 329.6, 392, 523.3], [196, 246.9, 293.7, 392]]
t = M["bus"] + 0.3; k = 0
while t < M["black2"] - 1.0:
    ch = chords[(k // 4) % 4]
    put(music, piano_note(ch[k % 4] * (1 if k % 8 < 4 else 2), 3.0), t, 0.08, -0.3 + 0.2 * (k % 4))
    t += 0.62; k += 1
pad(M["bus"], M["black2"], [110, 164.8], 0.03, 600)
# return to town: drone + light heroic pad while he brags
drone(M["town2"], M["tomb"] + 1.0, 55, 0.08, 500)
pad(M["town2"] + 4, M["run"] + 0.5, [220, 277.2, 329.6], 0.035, 1500)   # A major (confident)
pulse_hits(M["run"], M["tomb"], 0.25, 0.25)                              # running steps
# tomb: dread
drone(M["tomb"], M["total"], 41.2, 0.13, 300)
pad(M["tomb"] + 0.5, M["end"], [207.7, 220, 311.1], 0.05, 800)          # dissonant cluster
pulse_hits(M["quest"], M["umay"], 1.0, 0.25)

# ---------------- sfx ----------------
def thump(f=52, d=0.35):
    n = int(SR * d); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-t * 30))) / SR) * env(n, 0.004, 0.09)
    return s + lp(rng.standard_normal(n), 180) * env(n, 0.002, 0.03) * 0.6
def heartbeat(t0, g=1.0): put(sfx, thump(), t0, g); put(sfx, thump(46), t0 + 0.24, g * 0.7)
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

# hook
heartbeat(0.05, 0.9)
put(sfx, thunder(), M["flash"], 0.9); put(sfx, impact(1.5, 60), M["flash"], 0.5)
put(sfx, impact(2.2), M["hook_hit"], 1.0); put(sfx, noise_burst(0.2), M["hook_hit"] - 0.1, 0.5)
heartbeat(M["hook_hit"] + 0.4, 0.8)
# wake
heartbeat(M["wake"] + 0.1, 0.9); heartbeat(M["wake"] + 0.9, 0.8)
amb = lp(rng.standard_normal(int(SR * (M["rewind"] - M["wake"]))), 500) * 0.05
put(sfx, amb * fade(len(amb), 2, 0.5), M["wake"], 1)
put(sfx, noise_burst(0.3), M["hud"], 0.35); put(sfx, chime([660, 990, 1320], 0.8), M["hud"] + 0.3, 0.3)
# system panel
put(sfx, chime([523, 784, 1046]), M["panel"], 0.4); put(sfx, noise_burst(0.15, 3000), M["panel"], 0.2)
from words import WORDS
for i in ["S01", "S02", "S03", "S04", "S05", "S06", "S09", "S10"]:
    for w, w0, w1 in WORDS[i]:  # one soft key click per character group while each word is typed
        nk = max(1, len(w) // 3)
        for k in range(nk): put(sfx, blip(1500 + (k % 3) * 90), w0 + (w1 - w0) * k / nk, 0.045)
red_t = WORDS["S06"][5][1]
put(sfx, noise_burst(0.4), red_t - 0.05, 0.5); put(sfx, alarm(1.2), red_t, 0.16)
put(sfx, impact(2.4), WORDS["S07"][1][1], 1.0)
put(sfx, impact(1.4, 45), WORDS["S07"][3][1], 0.5)
heartbeat(CUES["K05"][0] + 1.6, 0.8)
put(sfx, rewind_snd(), M["rewind"], 0.7)
put(sfx, impact(1.6, 60), M["card12"] + 0.1, 0.6)
for k in range(12): put(sfx, blip(900, 0.03), M["card12"] + 0.1 + k / 14, 0.15)
# flashback
rain(M["bus"], M["room"], 0.05)
eng = lp(rng.standard_normal(int(SR * (M["room"] - M["bus"]))), 120, 3) * 0.6
put(sfx, eng * fade(len(eng), 0.5, 0.5), M["bus"], 0.5)
hum = np.sin(2 * np.pi * 50 * np.arange(int(SR * (M["black2"] - M["room"]))) / SR) * 0.01
put(sfx, hum, M["room"], 1)
for _ in range(40):  # keyboard clicks while he plays
    put(sfx, hp(rng.standard_normal(600), 2000) * env(600, 0.001, 0.004), rng.uniform(M["room"], CUES["K10"][0]), 0.12)
s10, d10 = CUES["K10"]; tick(s10, s10 + d10 + 0.3, 14)
s8, d8 = CUES["S08"]; put(sfx, noise_burst(0.3, 1500), s8, 0.3); put(sfx, chime([300, 450], 2.0), s8 + 0.2, 0.15)
put(sfx, impact(1.5, 50), M["black2"] - 0.05, 0.6)
# town again
heartbeat(M["town2"], 0.9)
amb2 = lp(rng.standard_normal(int(SR * (M["tomb"] - M["town2"]))), 500) * 0.05
put(sfx, amb2 * fade(len(amb2), 0.5, 0.5), M["town2"], 1)
sk, dk = CUES["K16"]; put(sfx, chime([784, 988, 1175], 1.0), sk + dk * 0.35, 0.3)
put(sfx, whoosh(0.7), M["tomb"] - 0.4, 0.6)
# tomb
amb3 = lp(rng.standard_normal(int(SR * (M["end"] - M["tomb"]))), 350) * 0.06
put(sfx, amb3 * fade(len(amb3), 0.5, 0.5), M["tomb"], 1)
put(sfx, impact(2.0, 55), CUES["K19"][0] - 0.1, 0.7)
heartbeat(CUES["K20"][0] + CUES["K20"][1] + 0.1, 0.9)
put(sfx, whoosh(0.8), M["dragon"], 0.7, -0.5); put(sfx, roar(1.9), M["dragon"] + 0.2, 0.85)
put(sfx, impact(1.4, 45), M["dragon"] + 0.4, 0.5); put(sfx, whoosh(0.8), M["dragon"] + 1.0, 0.6, 0.5)
put(sfx, chime([392, 587, 784], 1.2), M["quest"] + 0.1, 0.4)
for k in range(int((M["end"] - CUES["S10"][0]))): put(sfx, blip(1100, 0.02), CUES["S10"][0] + k, 0.12)
put(sfx, impact(2.4, 50), M["end"], 0.8); heartbeat(M["end"] + 1.2, 0.8); heartbeat(M["end"] + 2.0, 0.6)


# ---------------- v4: flash-forward, living town, foley ----------------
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

# flash-forward: three hard cuts + roar fragment, then silence before the hook
for c in (0.0, 0.38, 0.72):
    put(sfx, impact(1.0, 65), M["ff"] + c, 0.75); put(sfx, noise_burst(0.12), M["ff"] + c, 0.5)
put(sfx, roar(1.0), M["ff"] + 0.02, 0.55); put(sfx, whoosh(0.4), M["ff"] + 0.36, 0.6)
steps(M["ff"] + 0.4, M["ff"] + 0.72, 7, 0.5)
put(sfx, impact(1.6, 40), M["ff"] + 1.05, 0.6)

for a_, b_ in ((M["wake"], M["rewind"]), (M["town2"], M["tomb"])):
    crowd(a_, b_, 0.05)
    crackle(a_, b_, 9, 0.05)
    tt = a_ + 1.0
    while tt < b_ - 0.5:
        put(sfx, clink(), tt, 0.05, rng.uniform(-0.7, 0.7)); tt += rng.uniform(0.8, 2.5)
    steps(a_ + 0.5, b_, 3.6, 0.03, 0.4)  # passers-by
steps(M["run"], M["tomb"] + 0.2, 7.5, 0.45, 0.9)  # running
steps(M["tomb"], CUES["K18"][0] + 1.6, 4.0, 0.2, 1.0)  # slowing down on the dirt path
# guard armour rattles while he laughs
if "N01" in CUES:
    for k in range(8): put(sfx, clink(rng.uniform(1500, 2200)), CUES["N01"][0] + 0.15 + k * 0.18, 0.08)
# hands grip the sword / reach out
from words import WORDS as _W
put(sfx, hp(rng.standard_normal(int(SR * 0.25)), 2500) * env(int(SR * 0.25), 0.01, 0.08), _W["K16"][7][1], 0.15)
put(sfx, clink(2600), _W["K16"][8][1], 0.12)
# bus: brakes + door hiss before the room
brake = bp(rng.standard_normal(int(SR * 1.2)), 2500, 6000) * fade(int(SR * 1.2), 0.3, 0.6)
put(sfx, brake, M["room"] - 1.4, 0.06)
put(sfx, hp(rng.standard_normal(int(SR * 0.8)), 3000) * fade(int(SR * 0.8), 0.05, 0.5), M["room"] - 0.4, 0.07)

# ---------------- v6: the girl at the grave ----------------
def sob(d=0.9):
    n = int(SR * d); t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 500, 2500) * 0.6
    f = 420 + 60 * np.sin(2 * np.pi * 7 * t)
    v = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    e = (np.exp(-((t - 0.15) / 0.08) ** 2) + 0.8 * np.exp(-((t - 0.42) / 0.1) ** 2) + 0.6 * np.exp(-((t - 0.7) / 0.12) ** 2))
    return (x + v) * e
put(sfx, sob(), M["umay"] + 0.05, 0.35, 0.4)
put(sfx, sob(0.8), M["umay"] + 1.0, 0.25, 0.3)
put(sfx, impact(1.6, 45), CUES["G01"][0], 0.45)
# sad piano under the reveal (A minor, slow)
for k, (f, dt) in enumerate([(220, 0.0), (261.6, 0.9), (329.6, 1.8), (246.9, 3.0), (220, 4.2), (174.6, 5.6), (220, 7.0), (164.8, 8.6), (220, 10.2), (261.6, 11.6)]):
    tt = CUES["G01"][0] + 0.3 + dt
    if tt < M["idblack"]: put(music, piano_note(f, 3.0), tt, 0.09, -0.2 + 0.1 * (k % 4))
heartbeat(CUES["K22"][0] - 0.3, 0.7); heartbeat(CUES["K23"][0] - 0.2, 0.8)
put(sfx, impact(2.4, 40), M["idblack"], 0.8)
from words import WORDS as _W2
put(sfx, noise_burst(0.3), _W2["S11"][2][1], 0.5); put(sfx, chime([196, 233, 294], 2.5), _W2["S11"][2][1], 0.25)

# ---------------- mix ----------------
duck = lp(np.convolve(voice_mask, np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same"), 5)
mix = music * (1 - 0.45 * duck)[:, None] + sfx * (1 - 0.3 * duck)[:, None] + vox * 1.0
mix = np.tanh(mix * 1.15) * 0.92
wavfile.write("render/audio.wav", SR, (mix * 32767).astype(np.int16))
print("audio ok", round(N / SR, 2), "s, peak", round(float(np.abs(mix).max()), 3))
