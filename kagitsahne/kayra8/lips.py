"""Mouth openness from the voice files (per 1/30 s), and natural blinks."""
import subprocess, math
import numpy as np
from timeline import CUES, voice_path

FPS = 30
_lv = {}
def _levels(i):
    if i in _lv: return _lv[i]
    p = voice_path(i)
    if not p: _lv[i] = np.zeros(1); return _lv[i]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop = 16000 // FPS
    n = len(x) // hop
    e = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    ref = np.percentile(e[e > e.max() * 0.05], 90) if (e > e.max() * 0.05).any() else 1
    v = np.clip(e / ref, 0, 1.2)
    v = np.convolve(v, [0.25, 0.5, 0.25], mode="same")
    _lv[i] = v
    return v

def level(i, t):
    if i not in CUES: return 0.0
    s, d = CUES[i]
    k = int((t - s) * FPS)
    v = _levels(i)
    return float(v[k]) if 0 <= k < len(v) else 0.0

def mouth(i, t, closed="flat"):
    v = level(i, t)
    if v < 0.12: return closed
    if v < 0.45: return "mid"
    return "open"

def blink(t, seed=0, every=3.4):
    """0 = open, 1 = closed; short blinks at irregular intervals"""
    k = math.floor((t + seed * 1.37) / every)
    off = ((k * 7919 + seed * 104729) % 1000) / 1000 * (every - 0.4)
    x = (t + seed * 1.37) - k * every - off
    if 0 <= x < 0.14:
        return math.sin(math.pi * x / 0.14)
    return 0.0
