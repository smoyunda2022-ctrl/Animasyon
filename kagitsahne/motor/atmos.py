"""Hareketli atmosfer: kayan sis katmanları, ay huzmeleri, derinlik pusu.

Hepsi önceden hesaplanan dokulardan kaydırılarak üretilir (kare başına ucuz).
"""
import functools
import math

import numpy as np
from scipy import ndimage

W, H = 1080, 1920


@functools.lru_cache(None)
def _gurultu(seed, w, h, olcek):
    """Döşenebilir (yatayda sarmal) fraktal gürültü, 0..1."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, top = 1.0, 0.0
    for o in range(4):
        s = olcek / (2 ** o)
        n = rng.normal(size=(h, w)).astype(np.float32)
        n = ndimage.gaussian_filter(n, (s * 0.55, s), mode="wrap")
        n /= n.std() + 1e-6
        out += n * amp
        top += amp
        amp *= 0.5
    out /= top
    return np.clip(out * 0.5 + 0.5, 0, 1)


@functools.lru_cache(None)
def _sis_maske(y0, y1, yumusak):
    y = np.arange(H, dtype=np.float32)
    m = np.clip((y - y0) / yumusak, 0, 1) * np.clip((y1 - y) / yumusak, 0, 1)
    return m[:, None]


def sis(F, t, y0=900, y1=1700, renk=(150, 40, 46), guc=0.35, hiz=18, seed=1, olcek=90):
    """Yatay kayan sis bandı (yerinde, premultiplied over)."""
    n = _gurultu(seed, 2 * W, H, olcek)
    dx = int(t * hiz) % (2 * W)
    tex = np.roll(n, -dx, axis=1)[:, :W]
    a = np.clip((tex - 0.42) * 2.2, 0, 1) * _sis_maske(y0, y1, 220) * guc
    a = a[..., None]
    c = np.array(renk, np.float32) / 255
    F[..., :3] = F[..., :3] * (1 - a) + c * a
    return F


@functools.lru_cache(None)
def _huzme_tex(cx, cy, n_ray, seed):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ang = np.arctan2(yy - cy, xx - cx)
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    rng = np.random.default_rng(seed)
    k = np.zeros_like(ang)
    for _ in range(n_ray):
        a0 = rng.uniform(-math.pi, math.pi)
        g = rng.uniform(0.01, 0.05)
        k += np.exp(-((np.angle(np.exp(1j * (ang - a0)))) / g) ** 2) * rng.uniform(0.4, 1.0)
    dus = np.exp(-r / 900) * np.clip((r - 60) / 200, 0, 1)
    return (k * dus).astype(np.float32), ang.astype(np.float32)


def huzme(F, t, cx, cy, renk=(255, 90, 70), guc=0.22, seed=3):
    """Aydan yayılan, yavaşça nabız atan ışık huzmeleri (eklemeli)."""
    k, _ = _huzme_tex(cx, cy, 26, seed)
    p = 0.75 + 0.25 * math.sin(t * 0.8)
    F[..., :3] += (k * guc * p)[..., None] * (np.array(renk, np.float32) / 255)
    return F


def pus(F, y_ufuk=1100, renk=(90, 20, 26), guc=0.25):
    """Ufka doğru hava perspektifi (statik arka plana bir kez uygulanır)."""
    y = np.arange(H, dtype=np.float32)
    m = np.exp(-((y - y_ufuk) / 260) ** 2) * guc
    c = np.array(renk, np.float32) / 255
    F[..., :3] = F[..., :3] * (1 - m[:, None, None]) + c * m[:, None, None]
    return F
