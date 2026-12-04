"""Kağıt Sahne çizim motoru (v2).

pycairo ile eğrisel (bezier) çizim + "kâğıt kesik" katman efektleri:
  - her parça ayrı bir kâğıt katmanıdır (premultiplied float RGBA, numpy)
  - cel gölge (ışığın ters kenarında 2. ton), kenar ışığı (rim), sıcak/soğuk iki ışık
  - kâğıt dokusu, katmanlar arası düşen gölge, atmosfer (uzak katman sise karışır)
  - son işlem: bloom, renk tonlama, vinyet, gren
Kare 1080x1920. Tüm renkler 0-255 RGB demetleri olarak verilir.
"""
import math
from functools import lru_cache

import cairo
import numpy as np
from scipy import ndimage

W, H = 1080, 1920
OUT = (52, 38, 34)          # kontur rengi (kitaptaki ile aynı)


# ----------------------------------------------------------------- yardımcılar
def rgb(c, a=1.0):
    return (c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, a)


def norm(v):
    L = math.hypot(*v) or 1.0
    return (v[0] / L, v[1] / L)


def yuzey(w=W, h=H):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    return s, c


def katman(s):
    """cairo yüzeyi -> premultiplied float32 RGBA dizi."""
    s.flush()
    h, w = s.get_height(), s.get_width()
    a = np.ndarray((h, s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :w]
    return a[..., [2, 1, 0, 3]].astype(np.float32) / 255.0


def bos(w=W, h=H):
    return np.zeros((h, w, 4), np.float32)


def ciz(fn, w=W, h=H):
    """fn(c) ile çiz, katman döndür."""
    s, c = yuzey(w, h)
    fn(c)
    return katman(s)


# ------------------------------------------------------------------ yollar
def egri(c, pts, kapali=True, k=1 / 6):
    """Catmull-Rom eğrisi: noktalardan yumuşak yol."""
    n = len(pts)
    if n < 2:
        return
    P = list(pts)
    c.move_to(*P[0])
    rng = range(n) if kapali else range(n - 1)
    for i in rng:
        p0 = P[i - 1] if (kapali or i > 0) else P[0]
        p1 = P[i]
        p2 = P[(i + 1) % n]
        p3 = P[(i + 2) % n] if (kapali or i + 2 < n) else P[-1]
        c1 = (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        c.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if kapali:
        c.close_path()


def kavisli(c, pts, bombe=0.12, kapali=True):
    """Köşeleri sivri, kenarları hafif kavisli çokgen (saç uçları, yırtık kumaş)."""
    n = len(pts)
    c.move_to(*pts[0])
    for i in range(n if kapali else n - 1):
        p1, p2 = pts[i], pts[(i + 1) % n]
        b = bombe[i] if isinstance(bombe, (list, tuple)) else bombe
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        q = ((p1[0] + p2[0]) / 2 - dy * b, (p1[1] + p2[1]) / 2 + dx * b)
        c.curve_to(p1[0] + 2 / 3 * (q[0] - p1[0]), p1[1] + 2 / 3 * (q[1] - p1[1]),
                   p2[0] + 2 / 3 * (q[0] - p2[0]), p2[1] + 2 / 3 * (q[1] - p2[1]), p2[0], p2[1])
    if kapali:
        c.close_path()


def boru(pts, gen):
    """Değişken kalınlıkta tüp (kol, bacak, parmak) için kapalı dış hat noktaları."""
    n = len(pts)
    if not isinstance(gen, (list, tuple)):
        gen = [gen] * n
    L, R = [], []
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        d = norm((b[0] - a[0], b[1] - a[1]))
        nx, ny = -d[1], d[0]
        g = gen[i] / 2
        L.append((p[0] + nx * g, p[1] + ny * g))
        R.append((p[0] - nx * g, p[1] - ny * g))
    d0 = norm((pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]))
    d1 = norm((pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]))
    uc = (pts[-1][0] + d1[0] * gen[-1] * 0.45, pts[-1][1] + d1[1] * gen[-1] * 0.45)
    bas = (pts[0][0] - d0[0] * gen[0] * 0.45, pts[0][1] - d0[1] * gen[0] * 0.45)
    return L + [uc] + R[::-1] + [bas]


def doldur(c, renk, kontur=OUT, lw=2.2, a=1.0, ka=0.9):
    c.set_source_rgba(*rgb(renk, a))
    if kontur is None:
        c.fill()
        return
    c.fill_preserve()
    c.set_source_rgba(*rgb(kontur, ka))
    c.set_line_width(lw)
    c.stroke()


def cizgi(c, pts, renk=OUT, lw=2.5, a=1.0, yumusak=True):
    if yumusak and len(pts) > 2:
        egri(c, pts, kapali=False)
    else:
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
    c.set_source_rgba(*rgb(renk, a))
    c.set_line_width(lw)
    c.stroke()


def daire(c, x, y, r):
    c.new_sub_path()
    c.arc(x, y, r, 0, 2 * math.pi)


def elips(c, x, y, rx, ry, aci=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(aci)
    c.scale(rx, ry)
    c.new_sub_path()
    c.arc(0, 0, 1, 0, 2 * math.pi)
    c.restore()


# --------------------------------------------------------- katman işlemleri
def kaydir(a, dx, dy):
    """Diziyi tam sayı piksel kaydır (içerik +dx,+dy yönüne gider)."""
    dx, dy = int(round(dx)), int(round(dy))
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    if abs(dx) >= w or abs(dy) >= h:
        return out
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def ustune(alt, ust):
    """Premultiplied 'over' birleştirme (yerinde)."""
    alt *= (1.0 - ust[..., 3:4])
    alt += ust
    return alt


def _sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cel(k, isik, gen=24, koyu=(0.62, 0.62, 0.72), yumusak=1.2):
    """Işığın ters kenarına sert kenarlı ikinci ton (cel gölge)."""
    a = k[..., 3]
    uzak = kaydir(a, isik[0] * gen, isik[1] * gen)
    band = a * (1.0 - uzak)
    if yumusak:
        band = ndimage.gaussian_filter(band, yumusak)
    band = _sstep(band, 0.35, 0.6) * a
    mul = 1.0 - band[..., None] * (1.0 - np.array(koyu, np.float32))
    k[..., :3] *= mul
    return k


def kenar_isigi(k, isik, gen=4, renk=(200, 220, 255), guc=0.7, sertlik=1.5):
    """Işığa bakan kenarda ince parlak şerit (kâğıt kenarı ışığı yakalar).
    Kenarın dış normali ile ışık yönü karşılaştırılır: yalnızca ışığa dönük kenarlar parlar."""
    a = k[..., 3]
    kenar = np.clip(a - ndimage.minimum_filter(a, size=int(gen) * 2 + 1), 0, 1)
    b = ndimage.gaussian_filter(a, max(1.5, gen * 0.7))
    gy, gx = np.gradient(b)
    n = np.sqrt(gx * gx + gy * gy) + 1e-6
    dot = np.clip((-gx * isik[0] - gy * isik[1]) / n, 0, 1) ** sertlik
    band = kenar * dot * a
    col = np.array(rgb(renk)[:3], np.float32)
    k[..., :3] += (band * guc)[..., None] * col * (1.0 - k[..., :3])
    return k


def tonla(k, renk, guc=1.0):
    """Ortam ışığı: rengi çarp (premultiplied için de doğru)."""
    m = np.array(rgb(renk)[:3], np.float32)
    k[..., :3] *= (1 - guc) + guc * m
    return k


def atmosfer(k, sis=(60, 80, 110), guc=0.4):
    """Uzak katmanı sis rengine karıştır."""
    col = np.array(rgb(sis)[:3], np.float32)
    k[..., :3] = k[..., :3] * (1 - guc) + col * k[..., 3:4] * guc
    return k


@lru_cache(maxsize=1)
def _doku_ana(seed=7):
    rng = np.random.default_rng(seed)
    h, w = H + 256, W + 256
    ince = ndimage.gaussian_filter(rng.normal(size=(h, w)).astype(np.float32), 0.7)
    orta = ndimage.gaussian_filter(rng.normal(size=(h, w)).astype(np.float32), 5)
    lif = ndimage.gaussian_filter(rng.normal(size=(h, w)).astype(np.float32), (0.6, 9))
    t = ince / ince.std() * 0.022 + orta / orta.std() * 0.03 + lif / lif.std() * 0.018
    return (1.0 + t).astype(np.float32)


def doku(k, tohum=0, guc=1.0):
    """Kâğıt dokusu: her katmanda farklı kayma, ekran üstü desen gibi durmasın."""
    rng = np.random.default_rng(tohum)
    ox, oy = rng.integers(0, 256, 2)
    h, w = k.shape[:2]
    ana = _doku_ana()
    if h + oy > ana.shape[0] or w + ox > ana.shape[1]:
        ana = np.tile(ana, (h // ana.shape[0] + 2, w // ana.shape[1] + 2))
    t = ana[oy:oy + h, ox:ox + w]
    k[..., :3] *= 1 + (t[..., None] - 1) * guc
    return k


def dusen_golge(k, dx, dy, bulanik=8, opak=0.45, renk=(8, 8, 20)):
    """Katmanın arkasındaki kâğıda düşen yumuşak gölge."""
    a = ndimage.gaussian_filter(kaydir(k[..., 3], dx, dy), bulanik) * opak
    g = np.zeros_like(k)
    g[..., :3] = np.array(rgb(renk)[:3], np.float32) * a[..., None]
    g[..., 3] = a
    return g


def yapistir(tuval, k, golge=(10, 12, 10, 0.45)):
    """Katmanı gölgesiyle birlikte tuvale yapıştır."""
    if golge:
        dx, dy, b, o = golge
        ustune(tuval, dusen_golge(k, dx, dy, b, o))
    ustune(tuval, k)
    return tuval


def isilti(x, y, r, renk, guc=1.0, w=W, h=H, us=2.0):
    """Radyal ışıma katmanı (ay hâlesi, fener)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** us * guc
    k = np.zeros((h, w, 4), np.float32)
    k[..., :3] = np.array(rgb(renk)[:3], np.float32) * a[..., None]
    k[..., 3] = 0  # eklemeli ışık: alfa 0, renk eklenir
    return k


def ekle(tuval, k):
    tuval[..., :3] += k[..., :3]
    return tuval


# ------------------------------------------------------------- son işlem
def bloom(img, esik=0.72, r=18, guc=0.55):
    lum = img[..., :3].max(axis=2)
    m = _sstep(lum, esik, 1.0)[..., None] * img[..., :3]
    b = ndimage.gaussian_filter(m, (r, r, 0)) + ndimage.gaussian_filter(m, (r * 3, r * 3, 0)) * 0.6
    img[..., :3] += b * guc
    return img


def renk_tonu(img, golge=(0.92, 1.0, 1.08), isik=(1.06, 1.0, 0.92), kontrast=1.06):
    lum = img[..., :3].mean(axis=2, keepdims=True)
    t = np.clip(lum, 0, 1)
    mul = np.array(golge, np.float32) * (1 - t) + np.array(isik, np.float32) * t
    img[..., :3] = ((img[..., :3] * mul) - 0.5) * kontrast + 0.5
    return img


def vinyet(img, guc=0.45, ic=0.55):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 * 0.8 + ((yy - h / 2) / (h / 2)) ** 2)
    v = 1 - _sstep(d, ic, 1.35) * guc
    img[..., :3] *= v[..., None]
    return img


def gren(img, guc=0.018, tohum=0):
    rng = np.random.default_rng(tohum)
    n = rng.normal(size=img.shape[:2]).astype(np.float32) * guc
    img[..., :3] += n[..., None]
    return img


def bitir(img):
    """float RGBA -> uint8 RGB."""
    return (np.clip(img[..., :3], 0, 1) * 255 + 0.5).astype(np.uint8)
