"""Pre-delivery QA for an episode. Every check must PASS before the file is sent.
A recordings: no two recordings of one voice are the same take
B placement : every recording sits in the final audio exactly where it was planned
C words     : every word with s/ş/z/ç/f has that hiss inside its timed span (catches wrong takes and caption drift)
D loudness  : every line stays >= 12 dB over music + effects
E captions  : at each spoken phrase the caption is really on screen in the final video"""
import glob, json, subprocess, sys
import numpy as np
from scipy.signal import fftconvolve
from timeline import CUES, LINES, voice_path
import align

FINAL = sys.argv[1]
fails = []
def load(p, sr=16000):
    a = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(a, np.float32).astype(np.float64)

# A
def feat(x):
    n, h = 512, 160; fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h] * np.hanning(n)
    S = np.log(np.abs(np.fft.rfft(fr, axis=1))[:, :160] + 1e-3); e = S.mean(1); S = S[e > e.max() - 4]
    S = S - S.mean(1, keepdims=True); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9; return S[::2]
def dtw(A, B):
    C = 1 - A @ B.T; n, m = C.shape; D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0
    for i in range(1, n + 1):
        for j in range(1, m + 1): D[i, j] = C[i - 1, j - 1] + min(D[i - 1, j], D[i - 1, j - 1], D[i, j - 1])
    return D[n, m] / (n + m)
ids = [i for i in LINES if voice_path(i)]
F = {i: feat(load(voice_path(i))) for i in ids}
for sp in set(LINES[i][0] for i in ids):
    g = [i for i in ids if LINES[i][0] == sp]
    for a in range(len(g)):
        for b in range(a + 1, len(g)):
            d = dtw(F[g[a]], F[g[b]])
            if d < 0.22: fails.append(f"A aynı kayıt olabilir: {g[a]} ~ {g[b]} ({d:.2f})")
print("A tamam")

# B
mix = load(FINAL, 8000)
for i, (s, d) in CUES.items():
    v = load(voice_path(i), 8000); a = int((s - 1) * 8000); b = int((s + d + 1) * 8000); seg = mix[max(0, a):b]
    c = fftconvolve(seg, v[::-1], "valid"); nv = np.sqrt(np.convolve(seg ** 2, np.ones(len(v)), "valid")) * np.linalg.norm(v) + 1e-9
    k = int(np.argmax(c / nv)); off = (max(0, a) + k) / 8000 - s
    if abs(off) > 0.02: fails.append(f"B {i} yerinde değil ({off * 1000:.0f} ms)")
print("B tamam")

# C
W = json.load(open("render/words.json"))
HISS = set("sşzçfSŞZÇF")
for i, ws in W.items():
    x = align.load16(voice_path(i)); h, n = 320, 640
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h]
    e = np.sqrt((fr ** 2).mean(1)); S = np.abs(np.fft.rfft((fr - fr.mean(1, keepdims=True)) * np.hanning(n), axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / 16000); hf = S[:, (f > 3000) & (f < 7500)].sum(1) / (S.sum(1) + 1e-12)
    hiss = (hf > 0.5) & (e > 0.006)
    for w, a, b in ws:
        if not set(w) & HISS: continue
        k0, k1 = int((a - 0.05) / 0.02), int((b + 0.05) / 0.02) + 1
        if not hiss[max(0, k0):k1].any(): fails.append(f"C {i} '{w}' ({a:.2f}-{b:.2f}) içinde sürtünme sesi yok")
print("C tamam")

# D
import audio_ep2 as A
bg = (A.music * (1 - 0.8 * A.duck)[:, None] + A.sfx * (1 - 0.7 * A.duck)[:, None]) * A.GAIN[:, None]
for i, (s, d) in CUES.items():
    a, b = int(s * A.SR), int((s + d) * A.SR); diffs = []
    for k in range(a, b - 2205, 2205):
        v = np.sqrt((A.vox[k:k + 2205] ** 2).mean()); g = np.sqrt((bg[k:k + 2205] ** 2).mean())
        if v > 0.03: diffs.append(20 * np.log10(v / (g + 1e-6)))
    if diffs and np.percentile(diffs, 10) < 12: fails.append(f"D {i} ses arka planın altında ({np.percentile(diffs, 10):.1f} dB)")
print("D tamam")

# E
import ep2
from words import phrase_chunks
CAP_Y = {"hand": 560, "wolf_crouch": 640}
for i in W:
    if LINES.get(i, ("S",))[0] not in "KG": continue
    for txt, a, b in phrase_chunks(i):
        t = a + 0.2; kind = ep2.shot_at(t)[1]; y = CAP_Y.get(kind, 1150)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", FINAL, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        fr = np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3)[y - 80:y + 80]
        white = ((fr > 238).all(axis=2)).sum()
        if white < 400: fails.append(f"E {i} '{txt}' altyazısı ekranda yok ({t:.2f} s)")
print("E tamam")

print("\nSONUÇ:", "GEÇTİ" if not fails else f"{len(fails)} HATA")
for f_ in fails: print("  -", f_)
