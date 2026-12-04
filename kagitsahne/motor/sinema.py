"""Sinematik kamera katmanı (arayüz çizilmeden ÖNCE uygulanır).

- hareket_bulanikligi: ardışık iki kare arasındaki optik akışla, hareket yönünde gerçek bir
  "deklanşör" izi (180°). Kesmelerde ve duran yerlerde kendini kapatır.
- el_kamerasi: düşük frekanslı, insan eli gibi hafif salınım (öteleme + çok az dönme).
- kromatik: kenarlara doğru çok hafif renk kayması (lens).
Kareler parça parça sırayla üretildiği için önceki kare süreç içinde saklanır; parçanın ilk
karesinde bulanıklık atlanır (parçalar zaten sahne kesmelerinden bölünür).
"""
import math

import cv2
import numpy as np
from PIL import Image

W, H = 1080, 1920
_onceki = {"n": None, "g": None}
_grid = None


def _izgara():
    global _grid
    if _grid is None:
        gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
        _grid = (gx, gy)
    return _grid


def _gri(a):
    return cv2.cvtColor(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)


def hareket_bulanikligi(a, n, perde=0.5, ornek=7):
    g = _gri(a)
    pn, pg = _onceki["n"], _onceki["g"]
    _onceki.update(n=n, g=g)
    if pg is None or pn != n - 1:
        return a
    if np.abs(g.astype(np.int16) - pg).mean() > 35:  # sahne kesmesi
        return a
    f = cv2.calcOpticalFlowFarneback(pg, g, None, 0.5, 3, 13, 3, 5, 1.2, 0)
    f = cv2.resize(f, (W, H), interpolation=cv2.INTER_LINEAR) * 4
    mag = np.sqrt(f[..., 0] ** 2 + f[..., 1] ** 2)
    if mag.max() < 3:
        return a
    gx, gy = _izgara()
    acc = np.zeros(a.shape, np.float32)
    for s in np.linspace(-perde / 2, perde / 2, ornek, dtype=np.float32):
        acc += cv2.remap(a, gx + f[..., 0] * s, gy + f[..., 1] * s, cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REFLECT)
    acc /= ornek
    w = np.clip((mag - 2.0) / 5.0, 0, 1)[..., None]
    return (a * (1 - w) + acc * w).astype(np.uint8)


def _salinim(t, tohum=0.0):
    return (math.sin(1.31 * t + tohum) * 0.55 + math.sin(2.87 * t + 1.7 + tohum) * 0.3
            + math.sin(6.13 * t + 0.4 + tohum) * 0.15)


def el_kamerasi(a, t, guc=1.0, kromatik=1.0):
    dx = _salinim(t) * 5 * guc
    dy = _salinim(t, 2.3) * 4 * guc
    rot = _salinim(t, 4.1) * 0.18 * guc
    z = 1.012
    Mx = cv2.getRotationMatrix2D((W / 2, H / 2), rot, z)
    Mx[0, 2] += dx
    Mx[1, 2] += dy
    if not kromatik:
        return cv2.warpAffine(a, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    out = np.empty_like(a)
    for ch, k in ((0, 1 + 0.0016 * kromatik), (1, 1.0), (2, 1 - 0.0016 * kromatik)):
        Mc = cv2.getRotationMatrix2D((W / 2, H / 2), rot, z * k)
        Mc[0, 2] += dx
        Mc[1, 2] += dy
        out[..., ch] = cv2.warpAffine(a[..., ch], Mc, (W, H), flags=cv2.INTER_LINEAR,
                                      borderMode=cv2.BORDER_REFLECT)
    return out


def isle(im, n, t, bulanik=True, el=1.0, kromatik=1.0):
    a = np.asarray(im.convert("RGB"))
    if bulanik:
        a = hareket_bulanikligi(np.ascontiguousarray(a), n)
    if el or kromatik:
        a = el_kamerasi(a, t, el, kromatik)
    return Image.fromarray(a)
