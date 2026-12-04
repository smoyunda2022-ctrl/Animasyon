"""Hacimli ışık: düz kâğıt parçalarına yükseklik haritasıyla 3B gövde kazandırır.

Her parçanın alfa sınırından uzaklığı -> kubbe yükseklik -> yüzey normali.
Işık: yön (lx, ly, lz) [y aşağı], renkli ana ışık + ortam + yansıma (speküler) + karşı ışık.
"""
import numpy as np
from scipy import ndimage

import kagit as K


def _normal(a, R, yumusak=1.2):
    m = a > 0.5
    d = ndimage.distance_transform_edt(m).astype(np.float32)
    x = np.clip(d / R, 0, 1)
    h = np.sqrt(1 - (1 - x) ** 2) * R   # çeyrek daire profil: kenarda dik, içte düz
    if yumusak:
        h = ndimage.gaussian_filter(h, yumusak)
    gy, gx = np.gradient(h)
    nz = np.ones_like(h)
    n = np.sqrt(gx * gx + gy * gy + nz) + 1e-6
    return -gx / n, -gy / n, nz / n


def isikla(k, L, R=30, isik=(255, 214, 196), ortam=(120, 96, 118), spek=0.18, parlaklik=24,
           karsi=None, karsi_renk=(120, 160, 255), karsi_guc=0.5, kenar_koyu=0.0, ekler=()):
    """ekler: [(L, renk, guc)] ek yönlü ışıklar (ör. kolye, meşale; nokta ışığın parçaya göre yönü)."""
    """k: premultiplied RGBA (yerinde). L: (lx, ly, lz) ışığa doğru birim vektör (y aşağı)."""
    a = k[..., 3]
    if a.max() <= 0:
        return k
    nx, ny, nz = _normal(a, R)
    Lx, Ly, Lz = L
    dif = np.clip(nx * Lx + ny * Ly + nz * Lz, 0, 1)
    # yumuşak sarma ışığı: gölge tarafı tamamen ölmesin
    dif = (dif + 0.15) / 1.15
    I = np.array(isik, np.float32) / 255
    A = np.array(ortam, np.float32) / 255
    sh = A[None, None, :] + dif[..., None] * I[None, None, :]
    for (ex, ey, ez), er, eg in ekler:
        d2 = np.clip(nx * ex + ny * ey + nz * ez, 0, 1)
        sh = sh + (d2 * eg)[..., None] * (np.array(er, np.float32) / 255)[None, None, :]
    if kenar_koyu:
        sh *= (1 - kenar_koyu * (1 - nz))[..., None]
    k[..., :3] *= sh
    # speküler (Blinn): yarım vektör (L + göz)/2
    hx, hy, hz = Lx, Ly, Lz + 1
    hn = (hx * hx + hy * hy + hz * hz) ** 0.5
    s = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0, 1) ** parlaklik * spek
    k[..., :3] += (s * a)[..., None] * I[None, None, :]
    if karsi is not None:  # arkadan gelen ikinci ışık: yalnız ona dönük kenarlar
        cx, cy = karsi
        r = np.clip(nx * cx + ny * cy, 0, 1) ** 2 * (1 - nz) ** 0.5 * karsi_guc
        C = np.array(karsi_renk, np.float32) / 255
        k[..., :3] += (r * a)[..., None] * C[None, None, :]
    return k


def ao(k, alt, guc=0.35, r=10):
    """Temas gölgesi: 'k' parçasının altındaki 'alt' katmanı kenarında koyulaştır (yerinde alt'ı değiştirir)."""
    m = ndimage.gaussian_filter(k[..., 3], r)
    alt[..., :3] *= (1 - m * guc * alt[..., 3])[..., None]
    return alt
