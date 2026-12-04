"""Bölüm 3 "Kızıl Diş" — video render (yeni kâğıt motoru + açılışta eski grafik).

python3 ep3.py still <t> [<t> ...]     # kontrol kareleri -> kontrol/ep3_<t>.png
python3 ep3.py render                 # 4 süreçte parça parça render -> render/video.mp4
python3 ep3.py son                    # ses (loudnorm) + video -> render/KAYRA_B3.mp4
"""
import functools
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "motor"))
sys.path.insert(0, HERE)
import kagit as K
import kayra
import kurt
import b3
from b3 import MAVI, KIRMIZI, ALTIN, FB, FI, FM, fnt
import lips
from timeline import CUES as C, MARKS as M, TOTAL
from words import WORDS, phrase_chunks, reveal

W, H, FPS = 1080, 1920, 30
AY_DERE = (800, 640)
REND = os.path.join(HERE, "render")


# ------------------------------------------------------------ yardımcılar
def cl(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ramp(t, a, b):
    return cl((t - a) / (b - a)) if b > a else float(t >= a)


def ease(x):
    x = cl(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, x):
    return a + (b - a) * x


def fade_in_out(t, a, b, f=0.15):
    return min(ramp(t, a - f, a), 1 - ramp(t, b, b + f))


def q(v, n=1):
    return tuple(round(x, n) for x in v)


def Lq(x, y, ay=b3.AY):
    return q(K.norm((ay[0] - x, ay[1] - y)))


def sw(t, keys):
    """Basamak fonksiyonu: keys=[(t0, değer), ...] -> t'deki değer."""
    v = keys[0][1]
    for a, x in keys:
        if t >= a:
            v = x
    return v


def wt0(i, k):
    return WORDS[i][k][1]


# ------------------------------------------------------------ sprite önbelleği
def _kirp(k, ax, ay, rgb=False):
    a = k[..., :3].max(2) if rgb else k[..., 3]
    ys = np.nonzero(a.max(1) > 0.003)[0]
    xs = np.nonzero(a.max(0) > 0.003)[0]
    if len(ys) == 0:
        return (np.zeros((1, 1, 4), np.float32), 0, 0)
    y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1
    return (np.ascontiguousarray(k[y0:y1, x0:x1]), int(x0 - ax), int(y0 - ay))


@functools.lru_cache(maxsize=48)
def kayra_spr(s, poz="dinlen", ifade="korku", agiz="fisilti", bak=(-0.6, 0.2), ter=True, ters=False,
              kapali=False, L=(0.3, -0.9), golge=(16, 10, 14, 0.5)):
    w, h = int(960 * s), int(1620 * s)
    ax = int(580 * s) if not ters else w - int(580 * s)
    ay = int(310 * s)
    p = kayra.kayra_parcalar(ax, ay, s, poz, bak=bak, agiz=agiz, ifade=ifade, ter=ter, ters=ters,
                             kapali=kapali, w=w, h=h)
    k = b3.boya(p, K.norm(L), None, (178, 150, 168), (255, 120, 104), cel_koyu=b3.KAYRA_CEL,
                ten_ortam=(214, 176, 180))
    if golge:
        k = K.ustune(K.dusen_golge(k, *golge), k)
    return _kirp(k, ax, ay)


@functools.lru_cache(maxsize=40)
def kurt_spr(s, poz="dur", goz="kirmizi", ters=False, yara=False, karanlik=0.0, L=(0.3, -0.9),
             golge=(10, 8, 10, 0.45)):
    w, h = int(860 * s), int(580 * s)
    ax, ay = int(430 * s), int(290 * s)
    p = kurt.kurt_parcalar(ax, ay, s, poz, goz, ters, yara, w=w, h=h)
    k = b3.boya(p, K.norm(L), None, (150, 120, 136), (255, 96, 84), golge=(5, 3, 3, 0.4), cel_gen=20)
    if karanlik:
        k[..., :3] *= 1 - karanlik
    if golge:
        k = K.ustune(K.dusen_golge(k, *golge), k)
    return _kirp(k, ax, ay)


def paste(F, spr, x, y, a=1.0):
    k, dx, dy = spr
    x0, y0 = int(round(x + dx)), int(round(y + dy))
    h, w = k.shape[:2]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if X1 <= X0 or Y1 <= Y0 or a <= 0:
        return
    s = k[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    if a < 1:
        s = s * a
    r = F[Y0:Y1, X0:X1]
    r *= 1 - s[..., 3:4]
    r += s


def ekle(F, spr, x, y, a=1.0):
    """Eklemeli ışık sprite'ı."""
    k, dx, dy = spr
    x0, y0 = int(round(x + dx)), int(round(y + dy))
    h, w = k.shape[:2]
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if X1 <= X0 or Y1 <= Y0 or a <= 0:
        return
    F[Y0:Y1, X0:X1, :3] += k[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, :3] * a


@functools.lru_cache(None)
def isik_spr(r, renk, guc=1.0, us=2.0):
    k = K.isilti(r, r, r, renk, guc, 2 * r + 1, 2 * r + 1, us)
    return (k, -r, -r)


@functools.lru_cache(None)
def gozler_spr(noktalar, r=7, renk=(255, 50, 40), guc=1.0):
    return _kirp(b3.goz_isiltisi(list(noktalar), r, renk, guc), 0, 0, rgb=True)


@functools.lru_cache(None)
def kul_spr(tohum=3, n=40, renk=(255, 120, 80)):
    return _kirp(b3.kul_parcacik(tohum, n, renk), 0, 0, rgb=True)


def kul(F, t, tohum=3, n=40, renk=(255, 120, 80), hiz=22):
    s = kul_spr(tohum, n, renk)
    dy = -(t * hiz) % 1200
    ekle(F, s, math.sin(t * 0.7) * 12, dy)
    ekle(F, s, math.sin(t * 0.7) * 12, dy - 1200)


# ------------------------------------------------------------ arka planlar
@functools.lru_cache(None)
def on_cimen():
    return _kirp(b3.on_cimen(), 0, 0)


@functools.lru_cache(None)
def on_sis():
    return _kirp(b3._sis_bandi(1560, 1960, 0.3, (130, 30, 36), 88), 0, 0)


@functools.lru_cache(None)
def bg_hook():
    t = b3.orman_kizil().copy()
    paste(t, kurt_spr(0.9, "sinsi", karanlik=0.35, L=Lq(820, 1320)), 820, 1320)
    return t


HOOK_GOZ = ((150, 1250, 0.8, 1), (300, 1330, 1.0, -1), (860, 1270, 0.9, 1), (980, 1360, 1.1, 0),
            (620, 1240, 0.7, 0), (420, 1180, 0.6, 1))
SURU_GOZ = [(110, 1210, 0.8, 1), (880, 1230, 0.9, 1), (560, 1200, 0.6, 0), (250, 1290, 1.0, -1),
            (1000, 1300, 1.0, 0), (700, 1250, 0.7, 1), (400, 1240, 0.7, -1)]


@functools.lru_cache(None)
def bg_yakin():
    t = b3.orman_kizil().copy()
    ekle(t, gozler_spr(((150, 1260, 0.7, 1), (930, 1280, 0.8, 0)), guc=0.7), 0, 0)
    return t


@functools.lru_cache(None)
def bg_kosu():
    t = b3.orman_kizil().copy()
    return ndimage.uniform_filter1d(t, 28, axis=1)


@functools.lru_cache(None)
def govde_spr(gen, tohum):
    w = gen + 80

    def f(c):
        rnd = random.Random(tohum)
        pts = [(w / 2 + rnd.uniform(-10, 10), y) for y in (-40, 600, 1300, 1980)]
        K.egri(c, K.boru(pts, [gen * 0.8, gen * 0.9, gen, gen * 1.2]))
        c.set_source_rgba(*K.rgb((12, 4, 8)))
        c.fill()
    k = K.ciz(f, w, H)
    K.kenar_isigi(k, (-0.3, -1), 3, (200, 60, 50), 0.5)
    K.kenar_isigi(k, (1, 0), 3, (200, 60, 50), 0.6)
    k = ndimage.uniform_filter1d(k, 34, axis=1)
    return (k, -w // 2, 0)


@functools.lru_cache(None)
def bg_dere():
    return b3.dere_bg()


@functools.lru_cache(None)
def su_spr():
    return _kirp(b3.su_katmani(1090), 0, 0)


@functools.lru_cache(None)
def kok_spr():
    k = b3.kokler()
    k = K.ustune(K.dusen_golge(k, 10, 6, 10, 0.5), k)
    return _kirp(k, 0, 0)


@functools.lru_cache(None)
def bg_kolye():
    return b3.kolye_bg()


@functools.lru_cache(None)
def el_spr():
    k = b3.kolye_el()
    k = K.ustune(K.dusen_golge(k, 16, 10, 16, 0.5), k)
    return _kirp(k, 0, 0)


@functools.lru_cache(None)
def bg_dere_bulanik():
    t = ndimage.gaussian_filter(b3.dere_bg(), (9, 9, 0))
    t[..., :3] *= 0.75
    return t


@functools.lru_cache(None)
def iz_spr():
    def iz(c):
        c.set_line_cap(K.cairo.LINE_CAP_ROUND)
        for i in range(10):
            a0 = -0.35 + i * 0.006
            c.new_path()
            c.arc(542, 1111, 430 - i * 5, math.radians(150) + a0, math.radians(238) + a0)
            c.set_source_rgba(1, 1, 1, 0.08 + 0.05 * i)
            c.set_line_width(26 - i * 2)
            c.stroke()
    return _kirp(K.ciz(iz), 0, 0)


# ------------------------------------------------------------ son işlem
@functools.lru_cache(None)
def _vin():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 * 0.8 + ((yy - H / 2) / (H / 2)) ** 2)
    return (1 - K._sstep(d, 0.55, 1.35) * 0.55)[..., None].astype(np.float32)


@functools.lru_cache(None)
def _gren(i):
    return (np.random.default_rng(100 + i).normal(size=(H, W)).astype(np.float32) * 0.014)[..., None]


def post(F, n, bloom=0.55):
    sm = F[..., :3].reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
    m = K._sstep(sm.max(2), 0.66, 1.0)[..., None] * sm
    b = ndimage.gaussian_filter(m, (4, 4, 0)) + ndimage.gaussian_filter(m, (12, 12, 0)) * 0.6
    up = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(b[..., c]), "F").resize((W, H), Image.BILINEAR))
                   for c in range(3)], -1)
    F[..., :3] += up * bloom
    K.renk_tonu(F, (0.92, 0.98, 1.1), (1.08, 0.98, 0.92), 1.06)
    F[..., :3] *= _vin()
    F[..., :3] += _gren(n % 6)
    return Image.fromarray(K.bitir(F))


def kamera(im, z=1.0, cx=W / 2, cy=H / 2, dx=0.0, dy=0.0):
    if abs(z - 1) < 1e-3 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return im
    z = max(z, 1.0 + (abs(dx) + abs(dy)) * 2.4 / W)
    w, h = W / z, H / z
    x0 = cl(cx - w / 2, 0, W - w) - dx / z
    y0 = cl(cy - h / 2, 0, H - h) - dy / z
    x0, y0 = cl(x0, 0, W - w), cl(y0, 0, H - h)
    return im.transform((W, H), Image.EXTENT, (x0, y0, x0 + w, y0 + h), Image.BILINEAR)


def sarsinti(t, t0, sure=0.5, amp=24):
    if not (t0 <= t < t0 + sure):
        return 0.0, 0.0
    k = 1 - (t - t0) / sure
    r = random.Random(int(t * 1000))
    return r.uniform(-1, 1) * amp * k, r.uniform(-1, 1) * amp * k


def flas(im, a, renk=(255, 255, 255)):
    if a <= 0:
        return im
    return Image.blend(im, Image.new("RGB", im.size, renk), cl(a))


def glitch(im, tohum, guc=1.0):
    r = random.Random(tohum)
    a = np.array(im)
    for _ in range(int(10 * guc)):
        y0 = r.randrange(0, H - 40)
        y1 = y0 + r.randrange(8, 120)
        a[y0:y1] = np.roll(a[y0:y1], r.randrange(-80, 80), axis=1)
    a[..., 0] = np.roll(a[..., 0], int(10 * guc), axis=1)
    a[..., 2] = np.roll(a[..., 2], -int(8 * guc), axis=1)
    return Image.fromarray(a)


# ------------------------------------------------------------ arayüz
@functools.lru_cache(None)
def _wm():
    wm = Image.open(os.path.join(b3.KOK, "kayra", "assets", "watermark.png")).convert("RGBA")
    wm.putalpha(wm.getchannel("A").point(lambda v: int(v * 0.8)))
    return wm


def comp(im, lay, a=1.0, dest=(0, 0)):
    if a <= 0.01:
        return
    if a < 0.99:
        arr = np.array(lay)
        arr[..., 3] = (arr[..., 3] * a).astype(np.uint8)
        lay = Image.fromarray(arr)
    im.alpha_composite(lay, dest)


def sure_str(t):
    s = 23 * 3600 + 11 * 60 + 20 - int(max(0.0, t - M["forest"]))
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}"


@functools.lru_cache(maxsize=16)
def hud_lay(sure):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b3.hud(im, 50, 50, 2, sure)
    return im


@functools.lru_cache(maxsize=64)
def panel_lay(y, baslik, satirlar, renk, h=None, butonlar=None, secili=None):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b3.panel(im, y, baslik, list(satirlar), renk, h, list(butonlar) if butonlar else None, secili)
    return im


def yaz(i, t, tokens):
    """tokens: [(metin, k0, k1)] -> söylenirken yazılan metin."""
    return reveal(i, t, tokens) if i in WORDS else " ".join(x for x, _, _ in tokens)


def tk(metin, k0):
    return [(w, k0 + j, k0 + j) for j, w in enumerate(metin.split())]


@functools.lru_cache(maxsize=64)
def cap_lay(metin):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s = 50
    while s > 34 and fnt(FI, s).getlength(metin) > 870:
        s -= 2
    f = fnt(FI, s)
    d = ImageDraw.Draw(lay)
    d.text((W / 2 + 3, 1154), metin, font=f, fill=(0, 0, 0, 160), anchor="mm")
    lay = lay.filter(ImageFilter.GaussianBlur(4))
    d = ImageDraw.Draw(lay)
    d.text((W / 2, 1150), metin, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=4,
           stroke_fill=(20, 14, 18, 255))
    return lay


CAPS = [(txt, a, b) for i in C if i.startswith("K") for txt, a, b in phrase_chunks(i)]


def altyazi(im, t):
    for txt, a, b in CAPS:
        if a <= t < b:
            comp(im, cap_lay(txt), min(1.0, (t - a) / 0.08))


def ui(im, t, hud=True, hud_t=None, panel=None):
    im = im.convert("RGBA")
    if hud:
        comp(im, hud_lay(sure_str(t if hud_t is None else hud_t)), 1.0 if hud is True else hud)
    if panel:
        lay, a = panel
        comp(im, lay, a)
    altyazi(im, t)
    im.alpha_composite(_wm(), (65, 282))
    return im.convert("RGB")


def konus(i, t, acik="o", kapali="duz", orta="fisilti"):
    v = lips.level(i, t)
    if v < 0.12:
        return kapali
    if v < 0.45:
        return orta
    return acik


def aktif(t, ids):
    for i in ids:
        s, d = C[i]
        if s - 0.05 <= t < s + d + 0.05:
            return i
    return None


def goz_kirp(t, seed=0):
    return lips.blink(t, seed) > 0.5


# ================================================================= SAHNELER
# ---------------------------------------------------------------- 1) kanca
def s_kanca(t, n):
    F = bg_hook().copy()
    ekle(F, gozler_spr(HOOK_GOZ), 0, 0, ramp(t, 0.0, 0.6) * (0.85 + 0.15 * math.sin(t * 9)))
    # atılan kurt (soldan, kameraya)
    p = ease(ramp(t, 1.7, M["hook_lunge"]))
    p2 = ramp(t, M["hook_lunge"], M["recap"])
    x = lerp(-650, 500, p) + 150 * p2
    y = lerp(1260, 1050, p) - 60 * math.sin(math.pi * p) - 40 * p2
    s = [1.0, 1.2, 1.4, 1.6][min(3, int(p * 3.999))]
    spr = kurt_spr(s, "atil", ters=True, L=(0.5, -0.9), golge=(20, 14, 16, 0.5))
    if 0 < p < 1 or p2 > 0:
        for k, a in [(60, 0.18), (34, 0.3)]:
            paste(F, spr, x - k * 1.4, y + k * 0.5, a)
    paste(F, spr, x, y)
    paste(F, on_cimen(), 0, 0)
    kul(F, t + 4)
    im = post(F, n)
    dx, dy = sarsinti(t, M["hook_lunge"] + 0.25, 0.5, 30)
    im = kamera(im, 1.0 + 0.04 * t / 3 + 0.5 * ease(p2), 900, 900, dx, dy)
    im = flas(im, 0.55 * fade_in_out(t, M["hook_lunge"] + 0.3, M["hook_lunge"] + 0.36, 0.08), (255, 40, 40))
    if t > M["recap"] - 0.2:
        im = glitch(im, n, 1.5)
    pa = fade_in_out(t, C["S01"][0], C["S01"][0] + C["S01"][1] + 0.4, 0.15)
    satir = yaz("S01", t, [("Düşman", 1, 1), ("sayısı:", 2, 2), ("12", 3, 4)])
    lay = panel_lay(650, "⚠  UYARI  ⚠", ((satir, 52, (255, 236, 236)),), KIRMIZI, 180)
    return ui(im, t, True, 45.4, (lay, pa))


# ---------------------------------------------------------------- 2) önceki bölümde
@functools.lru_cache(maxsize=6)
def eski(key):
    return Image.open(os.path.join(REND, "eski", f"{key:05d}.png")).convert("RGB")


def eski_n(n):
    t = n / FPS
    if t < M["recap_pack"]:
        tb = 96.57 + (t - 5.99)
    else:
        tb = 108.82 + (t - 9.86)
    return eski(round(tb * 100))


def eskit(im, guc=0.35):
    a = np.asarray(im).astype(np.float32)
    g = a.mean(2, keepdims=True)
    a = a * (1 - guc) + g * np.array([1.05, 0.95, 0.8]) * guc
    a[::3] *= 0.92
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@functools.lru_cache(None)
def onceki_lay():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([0, 640, W, 880], fill=(6, 4, 10, 190))
    d.line([(0, 646), (W, 646)], fill=(255, 200, 90, 200), width=3)
    d.line([(0, 874), (W, 874)], fill=(255, 200, 90, 200), width=3)
    d.text((W / 2, 730), "◀◀  ÖNCEKİ BÖLÜMDE", font=fnt(FI, 66), fill=(255, 236, 200, 255), anchor="mm",
           stroke_width=3, stroke_fill=(30, 10, 10, 255))
    d.text((W / 2, 820), "KAYRA  •  BÖLÜM 2", font=fnt(FB, 34), fill=(255, 200, 90, 255), anchor="mm")
    return lay


def s_onceki(t, n):
    if t < M["recap_moon"]:
        im = eskit(eski(9657), 0.55)
        im = kamera(im, 1.0 + 0.05 * ramp(t, M["recap"], M["recap_moon"]))
        im = im.filter(ImageFilter.GaussianBlur(3))
        if t < M["recap"] + 0.25:
            im = glitch(im, n, 1.2 * (1 - ramp(t, M["recap"], M["recap"] + 0.25)))
        im = im.convert("RGBA")
        comp(im, onceki_lay(), ramp(t, M["recap"] + 0.05, M["recap"] + 0.3) * (1 - ramp(t, M["recap_moon"] - 0.2, M["recap_moon"])))
        im.alpha_composite(_wm(), (65, 282))
        return im.convert("RGB")
    im = eskit(eski_n(n), 0.2)
    im = flas(im, 0.7 * (1 - ramp(t, M["recap_moon"], M["recap_moon"] + 0.25)))
    if t > M["choice"] - 0.18:
        im = glitch(im, n, 1.4)
    im = im.convert("RGBA")
    im.alpha_composite(_wm(), (65, 282))
    return im.convert("RGB")


# ---------------------------------------------------------------- 3) seçim
SEC_Y, SEC_H = 520, 330
PEN_Y, PEN_O = 690, 0.36


@functools.lru_cache(maxsize=4)
def pencere(o, y0, aci):
    return b3.duraklat_penceresi(eski(10600), o, y0, aci).convert("RGB")


def secim_paneli(t):
    s2, s3, s4 = C["S02"][0], C["S03"][0], C["S04"][0]
    evet = wt0("K02", 0) + 0.25
    if t < s3 - 0.05:
        return panel_lay(SEC_Y, "◆  SİSTEM  ◆", (
            (yaz("S02", t, [("Tebrikler.", 0, 0)]), 46, ALTIN),
            (yaz("S02", t, tk("Bir kereye mahsus", 1)), 40, (235, 245, 255)),
            (yaz("S02", t, tk("seçim hakkı kazandınız.", 4)), 40, (235, 245, 255))), MAVI, SEC_H)
    but = ("EVET", "HAYIR") if t > s3 + C["S03"][1] - 0.15 else None
    if t < s4 - 0.05:
        return panel_lay(SEC_Y, "◆  SİSTEM  ◆", (
            ("Bir kereye mahsus seçim hakkı", 32, (190, 215, 240)),
            (yaz("S03", t, tk("Gerçeklik seviyesi yükseltilsin mi?", 0)), 38, ALTIN)), MAVI, SEC_H, but)
    if t < evet:
        return panel_lay(SEC_Y, "⚠  UYARI  ⚠", (
            ("Gerçeklik seviyesi yükseltilsin mi?", 32, (255, 210, 210)),
            (yaz("S04", t, tk("Yükseltme geri alınamaz.", 1)), 42, (255, 236, 236))), KIRMIZI, SEC_H, ("EVET", "HAYIR"))
    if t < M["upgrade"]:
        return panel_lay(SEC_Y, "◆  SİSTEM  ◆", (
            ("Gerçeklik seviyesi yükseltilsin mi?", 32, (190, 215, 240)),
            ("✔  ONAYLANDI", 42, (140, 255, 170))), MAVI, SEC_H, ("EVET", "HAYIR"), 0)
    y = yaz("S05", t, tk("yüksek.", 2))
    return panel_lay(SEC_Y, "◆  SİSTEM  ◆", (
        (yaz("S05", t, tk("Gerçeklik seviyesi:", 0)), 42, (235, 245, 255)),
        (y.upper().rstrip("."), 70, ALTIN)), MAVI, SEC_H)


def s_secim(t, n):
    c0 = M["choice"]
    if t < c0 + 0.2:  # donma
        im = eski(10600)
        im = flas(im, 0.4 * (1 - ramp(t, c0, c0 + 0.1)), (120, 200, 255))
        im = glitch(im, n, 1.0)
    elif t < c0 + 0.55:  # küçülür
        e = ease(ramp(t, c0 + 0.2, c0 + 0.55))
        im = b3.duraklat_penceresi(eski(10600), lerp(1.0, PEN_O, e), int(lerp(-12, PEN_Y, e)), lerp(0, -2, e)).convert("RGB")
    elif t < 31.6:
        im = pencere(PEN_O, PEN_Y, -2.0)
    elif t < 32.2:  # büyür
        e = ease(ramp(t, 31.6, 32.2))
        im = b3.duraklat_penceresi(eski(10600), lerp(PEN_O, 1.0, e), int(lerp(PEN_Y, -12, e)), lerp(-2, 0, e)).convert("RGB")
    else:
        return s_yukle(t, n)
    # sarsıntı (uyarı) + EVET flaşı
    dx, dy = sarsinti(t, C["S04"][0], 0.35, 16)
    im = kamera(im, 1.0, dx=dx, dy=dy)
    evet = wt0("K02", 0) + 0.25
    im = flas(im, 0.35 * fade_in_out(t, evet, evet + 0.05, 0.08), (160, 220, 255))
    pa = 0.0
    if t > c0 + 0.5:
        pa = ramp(t, c0 + 0.5, c0 + 0.65) * (1 - ramp(t, 31.5, 31.75))
    return ui(im, t, False, panel=(secim_paneli(t), pa) if pa > 0 else None)


# ---------------------------------------------------------------- 4) yükseltme -> yakın çekim
def yakin_F(t, n):
    """Yeni dünyada Kayra yakın çekim (K03 / K05-K06)."""
    F = bg_yakin().copy()
    kul(F, t, 4)
    i = aktif(t, ["K03", "K05", "K06"])
    if t < M["scent"]:
        ifade = "sok"
        bak = sw(t, [(0, (0.1, -0.2)), (35.6, (-0.6, -0.3)), (36.6, (0.5, -0.3)), (37.6, (0.1, -0.2)),
                     (39.2, (-0.2, -0.5))])
        agiz = konus(i, t, "o", "o" if t < 37.6 else "duz") if i else ("o" if t < 37.6 else "duz")
    else:
        su = wt0("K06", 0)
        ifade = "sok" if su - 0.1 <= t < su + 0.5 else "kararli"
        bak = (0.7, -0.1) if t >= su - 0.1 else sw(t, [(0, (-0.6, 0.2)), (50.3, (-0.2, 0.4))])
        agiz = konus(i, t, "o", "duz") if i else "duz"
    kap = goz_kirp(t, 1) and agiz == "duz"
    nefes = math.sin(t * 2.2) * 4
    spr = kayra_spr(1.45, "dinlen", ifade, agiz, q(bak), True, False, kap, Lq(560, 800), (20, 12, 16, 0.5))
    paste(F, spr, 560, 800 + nefes)
    return F


def s_yukle(t, n):
    """32.2–36.99: yeni dünya yukarıdan aşağı yüklenir, flaş, yakın çekim."""
    a, b = 32.2, 34.6
    if t < b:
        o = ease(ramp(t, a, b))
        yeni = post(yakin_F(t, n), n)
        out = eski(10600).copy()
        sy = int(H * o)
        if sy > 0:
            out.paste(yeni.crop((0, 0, W, sy)), (0, 0))
        out = out.convert("RGBA")
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        rnd = random.Random(n // 2)
        for _ in range(70):
            x, y = rnd.uniform(0, W), sy + rnd.uniform(-40, 160)
            s = rnd.uniform(8, 26)
            aa = rnd.uniform(0, 6.28)
            d.polygon([(x + math.cos(aa + k * 2.1) * s * rnd.uniform(0.6, 1.2), y + math.sin(aa + k * 2.1) * s)
                       for k in range(3)], fill=(240, 236, 226, 230))
        d.rectangle([0, sy - 3, W, sy + 3], fill=(255, 255, 255, 255))
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).rectangle([0, sy - 18, W, sy + 18], fill=(120, 210, 255, 200))
        out.alpha_composite(glow.filter(ImageFilter.GaussianBlur(16)))
        out.alpha_composite(lay)
        d = ImageDraw.Draw(out)
        ty = cl(sy - 60, 560, 1180)
        d.text((W / 2, ty), f"DÜNYA YENİDEN YÜKLENİYOR  %{int(o * 100)}", font=fnt(FM, 34), fill=(200, 236, 255, 255),
               anchor="mm", stroke_width=3, stroke_fill=(0, 20, 40, 255))
        out.alpha_composite(_wm(), (65, 282))
        return out.convert("RGB")
    im = post(yakin_F(t, n), n)
    im = kamera(im, 1.0 + 0.02 * ramp(t, b, M["scent"]), 560, 700)
    im = flas(im, 1 - ramp(t, b, b + 0.5))
    return ui(im, t, ease(ramp(t, 35.3, 35.7)) or False)


def s_yakin(t, n):
    im = post(yakin_F(t, n), n)
    if t < M["scent"]:
        im = kamera(im, 1.02 + 0.05 * ramp(t, M["forest"], M["scent"]), 560, 700)
    else:
        im = kamera(im, 1.0 + 0.06 * ramp(t, M["think"], M["run"]), 560, 760)
    return ui(im, t)


# ---------------------------------------------------------------- 5) koku + sürü (orta plan)
def s_suru(t, n):
    F = b3.orman_kizil().copy()
    p0 = M["pack"]
    for k, g in enumerate(SURU_GOZ):
        a = ramp(t, p0 + 0.1 + 0.22 * k, p0 + 0.25 + 0.22 * k)
        if a > 0:
            ekle(F, gozler_spr((g,)), 0, 0, a * (0.85 + 0.15 * math.sin(t * 7 + k)))
    xl = lerp(-380, 170, ease(ramp(t, p0 + 0.4, p0 + 2.3)))
    xr = lerp(1450, 930, ease(ramp(t, p0 + 0.6, p0 + 2.5)))
    paste(F, kurt_spr(0.75, "sinsi", ters=True, karanlik=0.25, L=Lq(170, 1430)), xl, 1430 + math.sin(t * 5) * 3)
    paste(F, kurt_spr(0.8, "sinsi", karanlik=0.25, L=Lq(930, 1440)), xr, 1440 + math.sin(t * 5 + 1) * 3)
    i = aktif(t, ["K04"])
    if t < p0:
        ifade, bak = "korku", sw(t, [(0, (-0.3, 0.5)), (42.4, (0.0, 0.6)), (43.4, (0.5, 0.1))])
        agiz = konus(i, t, "o", "titrek") if i else "titrek"
        poz = "dinlen"
    else:
        ifade, bak = "korku", sw(t, [(0, (0.5, 0.1)), (p0 + 0.9, (-0.6, 0.2)), (p0 + 1.9, (0.5, 0.2)), (47.2, (0.0, 0.1))])
        agiz, poz = "titrek", "sok"
    kap = goz_kirp(t, 2) and agiz in ("titrek", "duz")
    tit = math.sin(t * 38) * (1.5 if t > p0 else 0)
    paste(F, kayra_spr(0.92, poz, ifade, agiz, q(bak), True, False, kap, Lq(560, 1030)), 560 + tit, 1030)
    paste(F, on_sis(), 0, 0)
    paste(F, on_cimen(), 0, 0)
    kul(F, t, 5)
    im = post(F, n)
    dx, dy = sarsinti(t, p0, 0.4, 10)
    im = kamera(im, 1.0 + 0.05 * ramp(t, M["scent"], M["think"]), 560, 1000, dx, dy)
    s, d = C["S01b"]
    pa = fade_in_out(t, s, s + d + 0.4, 0.15)
    pl = None
    if pa > 0:
        pl = (panel_lay(600, "⚠  UYARI  ⚠", ((yaz("S01b", t, [("Düşman", 1, 1), ("sayısı:", 2, 2), ("12", 3, 4)]), 52,
                                              (255, 236, 236)),), KIRMIZI, 180), pa)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 6) kaçış + kılıç
def s_kosu(t, n):
    F = bg_kosu().copy()
    # kovalayan kurtlar (arkada, sağda)
    for k, (x0, y0, s) in enumerate([(930, 1170, 0.6), (1080, 1230, 0.66)]):
        poz = "atil" if (n // 5 + k) % 2 else "dur"
        paste(F, kurt_spr(s, poz, karanlik=0.35, L=Lq(x0, y0)), x0 + math.sin(t * 3 + k) * 30,
              y0 - abs(math.sin(t * 9 + k)) * 14)
    i = aktif(t, ["K07"])
    agiz = konus(i, t, "o", "dis") if i else "dis"
    poz = "kos" if (n // 5) % 2 else "kos2"
    zip_ = abs(math.sin(math.pi * t / 0.333))
    paste(F, kayra_spr(0.95, poz, "kararli", agiz, (-0.8, 0.1), True, False, False, Lq(520, 980)), 520, 980 - zip_ * 18)
    # ön plandaki ağaç gövdeleri hızla geçer
    for k in range(3):
        x = (t * 1500 + k * 760) % 2300 - 450
        paste(F, govde_spr(110 + 30 * k, k), x, 0)
    paste(F, on_cimen(), (t * 900) % 120 - 60, 0)
    kul(F, t, 6, 40, (255, 120, 80), 60)
    im = post(F, n).convert("RGBA")
    d = ImageDraw.Draw(im)
    r = random.Random(n)
    for _ in range(14):  # hız çizgileri
        y = r.uniform(500, 1500)
        x = r.uniform(-200, W)
        d.line([(x, y), (x + r.uniform(160, 420), y)], fill=(255, 220, 210, r.randint(40, 110)), width=r.randint(2, 4))
    im = kamera(im.convert("RGB"), 1.04, 540, 1000, *sarsinti(t, t - 0.01, 0.5, 6))
    return ui(im, t)


def s_kilic(t, n):
    F = b3.orman_kizil().copy()
    ekle(F, gozler_spr(((120, 1230, 0.7, 1), (960, 1250, 0.8, 0))), 0, 0)
    sl = M["slash"]
    # kurt soldan atılır, kılıçla geri savrulur
    if t < sl + 0.12:
        e = ease(ramp(t, M["lunge"] + 0.25, sl))
        kx, ky, ka = lerp(-560, -90, e), 1270 - 50 * math.sin(math.pi * e), 1.0
    else:
        e = ease(ramp(t, sl + 0.12, sl + 0.7))
        kx, ky, ka = lerp(-90, -620, e), 1270 - 120 * e, 1 - ramp(t, sl + 0.4, sl + 0.75)
    ws = kurt_spr(1.12, "atil", ters=True, L=Lq(-90, 1270), golge=(14, 10, 12, 0.5))
    if t < sl:
        paste(F, ws, kx - 50, ky + 10, 0.25 * ramp(t, M["lunge"] + 0.3, M["lunge"] + 0.6))
    paste(F, ws, kx, ky, ka)
    i = aktif(t, ["K08", "K09"])
    if t < sl:
        ifade, agiz = "kararli", konus(i, t, "bagir", "dis") if i else "dis"
    elif t < C["K09"][0] - 0.3:
        ifade, agiz = "kararli", "dis"
    else:
        ifade, agiz = "sakin", konus(i, t, "o", "duz") if i else "duz"
    kap = goz_kirp(t, 3) and agiz == "duz"
    nef = math.sin(t * 2.6) * 3
    paste(F, kayra_spr(0.95, "kilic", ifade, agiz, (-0.8, 0.1), False, False, kap, Lq(700, 900)), 700, 900 + nef)
    if sl <= t < sl + 0.35:
        paste(F, iz_spr(), 0, 0, 1 - ramp(t, sl + 0.1, sl + 0.35))
    if sl <= t < sl + 0.8:
        ekle(F, isik_spr(240, (255, 230, 180), 0.7, 2.5), 230, 1190, 1 - ramp(t, sl, sl + 0.8))
    paste(F, on_cimen(), 0, 0)
    kul(F, t, 7, 60, (255, 160, 90))
    im = post(F, n)
    dx, dy = sarsinti(t, sl, 0.5, 28)
    z = 1.0 + 0.08 * (1 - ramp(t, sl, sl + 0.4)) * (t >= sl) + 0.03 * ramp(t, M["lunge"], sl) * (t < sl)
    im = kamera(im, z, 450, 1000, dx, dy)
    im = flas(im, 0.65 * fade_in_out(t, sl, sl + 0.04, 0.06))
    im = im.convert("RGBA")
    if sl + 0.05 <= t < sl + 1.9:
        a = ramp(t, sl + 0.05, sl + 0.15) * (1 - ramp(t, sl + 1.5, sl + 1.9))
        pop = 1 + 0.25 * (1 - ramp(t, sl + 0.05, sl + 0.25))
        comp(im, hasar_lay(round(pop, 2)), a, (0, int(-60 * ramp(t, sl, sl + 1.9))))
    s, d = C["S06"]
    pa = fade_in_out(t, s, s + d + 0.3, 0.15)
    pl = None
    if pa > 0:
        pl = (panel_lay(560, "◆  SİSTEM  ◆", ((yaz("S06", t, [("Kritik", 0, 0), ("vuruş.", 1, 1), ("11", 2, 3),
                                                                ("hasar.", 4, 4)]), 44, (235, 245, 255)),), MAVI, 180), pa)
    return ui(im.convert("RGB"), t, panel=pl)


@functools.lru_cache(maxsize=16)
def hasar_lay(pop):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b3.hasar_sayisi(im, 250, 840, "11", boyut=120 * pop, ust="KRİTİK!")
    return im


# ---------------------------------------------------------------- 7) dere
def dere_F(t, n, kayra_y=990, kd=None):
    F = bg_dere().copy()
    return F


def su_ust(F, t):
    paste(F, su_spr(), math.sin(t * 0.9) * 8, math.sin(t * 1.3) * 2)
    paste(F, kok_spr(), 0, 0)


def s_dere(t, n):
    F = bg_dere().copy()
    j, spl = M["jump"], M["jump"] + 1.85
    kay = None
    if t < spl:
        if t < j + 1.27:
            e = ramp(t, j, j + 1.27)
            x, y = lerp(-260, 380, e), 1000 - abs(math.sin(math.pi * t / 0.333)) * 16
            poz = "kos" if (n // 5) % 2 else "kos2"
        else:
            e = ramp(t, j + 1.27, spl)
            x, y = lerp(380, 540, e), lerp(1000, 1200, e) - 200 * math.sin(math.pi * e)
            poz = "kos"
        i = aktif(t, ["K10"])
        agiz = konus(i, t, "bagir", "dis") if i else "dis"
        kay = (kayra_spr(0.8, poz, "kararli", agiz, (0.8, 0.0), False, True, False, Lq(x, y, AY_DERE)), x, y)
    elif t >= M["water"]:
        yy = lerp(1080, 990, ease(ramp(t, M["water"], M["water"] + 0.5)))
        kap = goz_kirp(t, 4)
        kay = (kayra_spr(0.82, "sok", "korku", "titrek", (0.7, -0.2), True, False, kap, Lq(330, 990, AY_DERE)), 330, yy)
    onde = t < j + 1.27 + (spl - j - 1.27) * 0.5  # kıyıda koşarken suyun önünde
    if kay and not onde:
        paste(F, *kay)
    su_ust(F, t)
    if kay and onde:
        paste(F, *kay)
    kul(F, t, 11, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, spl, 0.4, 18)
    im = kamera(im, 1.0, dx=dx, dy=dy)
    # sıçrama damlaları
    if spl <= t < spl + 1.0:
        im = im.convert("RGBA")
        d = ImageDraw.Draw(im)
        r = random.Random(5)
        tt = t - spl
        for _ in range(60):
            a = r.uniform(-2.6, -0.5)
            v = r.uniform(300, 1100)
            x = 540 + math.cos(a) * v * tt
            y = 1090 + math.sin(a) * v * tt + 1400 * tt * tt
            rr = r.uniform(4, 11) * (1 - tt * 0.6)
            if y < 1110:
                d.ellipse([x - rr, y - rr * 1.3, x + rr, y + rr * 1.3], fill=(255, 220, 220, int(230 * (1 - tt))))
        rw = 60 + 520 * tt
        d.ellipse([540 - rw, 1090 - rw * 0.12, 540 + rw, 1090 + rw * 0.12], outline=(255, 230, 230, int(200 * (1 - tt))),
                  width=6)
        im = im.convert("RGB")
    # su altı
    if spl + 0.12 <= t < M["water"] + 0.15:
        u = fade_in_out(t, spl + 0.25, M["water"] - 0.05, 0.15)
        alt = im.filter(ImageFilter.GaussianBlur(8))
        alt = Image.blend(alt, Image.new("RGB", (W, H), (50, 10, 26)), 0.55).convert("RGBA")
        d = ImageDraw.Draw(alt)
        r = random.Random(9)
        tt = t - spl
        for _ in range(40):
            x = r.uniform(80, 1000) + math.sin(tt * 6 + r.uniform(0, 6)) * 10
            y = r.uniform(900, 1900) - tt * r.uniform(300, 700)
            rr = r.uniform(5, 18)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(255, 210, 220, 160), width=3)
        im = Image.blend(im, alt.convert("RGB"), u)
    s, d = C["S07"]
    pa = fade_in_out(t, s, s + d + 0.4, 0.15)
    pl = None
    if pa > 0:
        pl = (panel_lay(576, "◆  SİSTEM  ◆", ((yaz("S07", t, tk("Koku izi silindi.", 0)), 46, (235, 245, 255)),), MAVI, 180), pa)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 8) Kızıl Diş
def s_kizildis(t, n):
    F = bg_dere().copy()
    al, hd = M["alpha"], M["hide"]
    a = ease(ramp(t, al + 0.1, al + 1.0))
    ekle(F, isik_spr(320, (200, 30, 24), 0.8, 1.6), 860, 860, a * 0.8)
    poz = "sinsi" if t > hd + 0.9 else "dur"
    paste(F, kurt_spr(1.0, poz, yara=True, L=Lq(860, 920, AY_DERE)), 860, 920 + (math.sin(t * 2) * 2), a)
    gx, gy = kurt.goz_konumu(860, 920, 1.0, poz)
    ekle(F, isik_spr(26, (255, 60, 40), 1.0, 1.5), gx, gy, a * (0.8 + 0.2 * math.sin(t * 6)))
    ekle(F, gozler_spr(((380, 1000, 0.6, 1), (480, 1030, 0.6, -1)), guc=0.6), 0, 0, ramp(t, al + 0.8, al + 1.4))
    i = aktif(t, ["K11", "K12"])
    if t < hd:
        ky = 990
        agiz = konus(i, t, "o", "titrek") if i else "titrek"
    else:
        ky = lerp(990, 1072, ease(ramp(t, hd + 0.05, hd + 0.9)))
        agiz = konus(i, t, "fisilti", "duz", "fisilti") if i else "duz"
    kap = goz_kirp(t, 5) and agiz in ("duz", "titrek")
    paste(F, kayra_spr(0.82, "sok", "korku", agiz, (0.7, -0.2), True, False, kap, Lq(330, 990, AY_DERE)), 330, ky)
    su_ust(F, t)
    kul(F, t, 11, 30)
    im = post(F, n)
    z = 1.0 + 0.1 * ease(ramp(t, al, al + 1.4)) * (1 - ease(ramp(t, C["K11"][0] - 0.6, C["K11"][0])))
    nab = 0.008 * abs(math.sin(math.pi * (t - hd) / 0.85)) if t > hd else 0
    dx, dy = sarsinti(t, al + 0.2, 0.5, 18)
    im = kamera(im, z + nab, 860, 900, dx, dy)
    s, d = C["S08"]
    pa = fade_in_out(t, s, s + d + 0.4, 0.15)
    pl = None
    if pa > 0:
        pl = (panel_lay(576, "⚠  SÜRÜ LİDERİ  ⚠", (
            (yaz("S08", t, [("Kızıl", 2, 2), ("Diş", 3, 3)]), 56, (255, 210, 200)),
            (yaz("S08", t, [("Seviye", 4, 4), ("9", 5, 5)]), 40, (255, 150, 140))), KIRMIZI, 240), pa)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 9) kolye
def s_kolye(t, n):
    F = bg_kolye().copy()
    p0 = M["pendant"]
    dy = lerp(620, 0, ease(ramp(t, p0 + 0.05, p0 + 1.1))) + math.sin(t * 1.7) * 5
    paste(F, el_spr(), 0, dy)
    s10 = wt0("S10", 1)
    parla = 0.35 + 0.2 * math.sin(t * 3) + 0.3 * fade_in_out(t, C["S09"][0] + 0.8, C["S09"][0] + 1.6, 0.3) \
        + 0.25 * fade_in_out(t, s10, s10 + 0.4, 0.15)
    ekle(F, isik_spr(200, (160, 210, 255), 1.0, 2.0), 560, 1330 + dy, parla)
    kul(F, t, 12, 26, (255, 150, 120))
    im = post(F, n)
    im = kamera(im, 1.0 + 0.04 * ramp(t, p0, M["leave"]), 560, 1250)
    if s10 <= t < s10 + 0.3:
        im = glitch(im, n, 0.8)
    s9, s10s = C["S09"][0], C["S10"][0]
    pa = fade_in_out(t, s9, M["leave"] - 0.4, 0.15)
    pl = None
    if pa > 0:
        l2 = yaz("S10", t, [("Sahibi:", 0, 0), ("Kayra", 1, 1)]) if t >= s10s - 0.05 else ""
        renk2 = (255, 120, 120) if (s10 <= t < s10 + 0.3 and n % 2) else (235, 245, 255)
        pl = (panel_lay(650, "◆  EŞYA BULUNDU  ◆", (
            (yaz("S09", t, [("Umay'ın", 2, 2), ("Kolyesi", 3, 3)]), 50, ALTIN),
            (l2, 42, renk2)), ALTIN, 240), pa)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 10) final
DERE_GOZ = [((380, 1000, 0.6, 1),), ((480, 1030, 0.6, -1),)]


def s_final(t, n):
    lv, lk = M["leave"], M["look"]
    if t < lk:
        F = bg_dere().copy()
        for k, g in enumerate(DERE_GOZ):
            ekle(F, gozler_spr(g, guc=0.6), 0, 0, 1 - ramp(t, lv + 0.4 + 0.6 * k, lv + 0.8 + 0.6 * k))
        e = ease(ramp(t, lv + 0.6, lv + 3.6))
        x = lerp(860, 1380, e)
        ters = t > lv + 0.4
        paste(F, kurt_spr(1.0, "dur", yara=True, ters=ters, L=Lq(860, 920, AY_DERE)), x,
              920 - abs(math.sin(t * 6)) * 6 * (0 < e < 1))
        if not ters or x < 1200:
            gx, gy = kurt.goz_konumu(x, 920, 1.0, "dur", ters)
            ekle(F, isik_spr(26, (255, 60, 40), 1.0, 1.5), gx, gy, 0.7)
        i = aktif(t, ["K14"])
        ky = lerp(1072, 1010, ease(ramp(t, lv + 1.2, lv + 2.0)))
        agiz = konus(i, t, "fisilti", "duz", "fisilti") if i else "duz"
        ifade = "korku" if t < lv + 1.4 else "sakin"
        kap = goz_kirp(t, 6) and agiz == "duz"
        paste(F, kayra_spr(0.82, "sok", ifade, agiz, (0.7, -0.2), True, False, kap, Lq(330, 990, AY_DERE)), 330, ky)
        su_ust(F, t)
        kul(F, t, 11, 30)
        return ui(post(F, n), t)
    # büyük yakın çekim: Kızıl Diş
    F = bg_dere_bulanik().copy()
    s = 2.4
    g0x, g0y = kurt.goz_konumu(0, 0, s, "dur")
    ox, oy = 520 - g0x, 900 - g0y
    paste(F, kurt_spr(s, "dur", yara=True, L=(0.4, -0.9), golge=(24, 16, 20, 0.5)), ox, oy + math.sin(t * 1.6) * 4)
    ekle(F, isik_spr(70, (255, 60, 40), 1.0, 1.6), 520, 900, 0.8 + 0.3 * math.sin(t * 4) + 0.6 * fade_in_out(t, lk + 0.3, lk + 0.6, 0.2))
    kul(F, t, 13, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, lk, 0.5, 26)
    im = kamera(im, 1.0 + 0.12 * ease(ramp(t, lk, M["end"])), 520, 900, dx, dy)
    im = flas(im, 0.6 * (1 - ramp(t, lk, lk + 0.25)), (255, 60, 50))
    im = flas(im, ramp(t, M["end"] - 0.6, M["end"]), (0, 0, 0))
    s0, d = C["S11"]
    pa = fade_in_out(t, s0, M["end"] - 0.6, 0.15) * (1 - ramp(t, M["end"] - 0.6, M["end"] - 0.1))
    pl = None
    if pa > 0:
        pl = (panel_lay(560, "⚠  GECE ETKİNLİĞİ  ⚠", (
            (yaz("S11", t, tk("Kızıl Ay'ın bitmesine:", 0)), 44, (255, 226, 220)),
            (yaz("S11", t, [("3", 3, 3), ("saat", 4, 4)]), 60, (255, 120, 110))), KIRMIZI, 250), pa)
    return ui(im, t, 1 - ramp(t, M["end"] - 0.6, M["end"]), panel=pl)


# ---------------------------------------------------------------- 11) bitiş kartı
@functools.lru_cache(None)
def bitis_bg():
    F = K.bos()
    F[..., 3] = 1
    ekle(F, isik_spr(700, (120, 14, 18), 0.9, 1.6), 540, 760)
    return F


def s_bitis(t, n):
    F = bitis_bg().copy()
    e0 = M["end"]
    im = post(F, n).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    satirlar = [("BÖLÜM 3", fnt(FB, 110), (255, 80, 80), 680, 0.1),
                ("Kızıl Diş onu gördü mü?", fnt(FI, 54), (255, 240, 230), 840, 0.5),
                ("Bölüm 4 yarın 21:00'de", fnt(FB, 44), ALTIN, 980, 1.0),
                ("Takip et, kaçırma.", fnt(FB, 40), (180, 210, 255), 1060, 1.3)]
    for txt, f, col, y, gec in satirlar:
        a = ramp(t, e0 + gec, e0 + gec + 0.4)
        if a > 0:
            d.text((W / 2, y + 20 * (1 - a)), txt, font=f, fill=col + (int(255 * a),), anchor="mm", stroke_width=3,
                   stroke_fill=(20, 0, 0, int(255 * a)))
    im.alpha_composite(lay)
    im.alpha_composite(_wm(), (65, 282))
    return im.convert("RGB")


# ================================================================= akış
SAHNE = [
    (0.0, M["recap"], s_kanca),
    (M["recap"], M["choice"], s_onceki),
    (M["choice"], M["forest"], s_secim),
    (M["forest"], M["scent"], s_yakin),
    (M["scent"], M["think"], s_suru),
    (M["think"], M["run"], s_yakin),
    (M["run"], M["lunge"], s_kosu),
    (M["lunge"], M["jump"], s_kilic),
    (M["jump"], M["alpha"], s_dere),
    (M["alpha"], M["pendant"], s_kizildis),
    (M["pendant"], M["leave"], s_kolye),
    (M["leave"], M["end"], s_final),
    (M["end"], TOTAL + 1, s_bitis),
]
NTOT = int(round(TOTAL * FPS))


def kare(n):
    t = n / FPS
    for a, b, fn in SAHNE:
        if a <= t < b:
            return fn(t, n)
    return SAHNE[-1][2](t, n)


# parçalar: sahne sınırlarından, kare aralıkları
def parcalar():
    sinir = sorted({round(a * FPS) for a, _, _ in SAHNE} | {NTOT})
    sinir = [x for x in sinir if x <= NTOT]
    return [(i, sinir[i], sinir[i + 1]) for i in range(len(sinir) - 1)]


def render_parca(arg):
    i, n0, n1 = arg
    out = os.path.join(REND, f"parca_{i:02d}.mp4")
    if os.path.exists(out):
        return i
    tmp = out + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                          "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write(np.asarray(kare(n).convert("RGB")).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)
    print("parça", i, n1 - n0, "kare", flush=True)
    return i


def render():
    from multiprocessing import Pool
    ps = parcalar()
    ps_sirali = sorted(ps, key=lambda x: -(x[2] - x[1]))
    with Pool(4, maxtasksperchild=1) as pool:
        for _ in pool.imap_unordered(render_parca, ps_sirali):
            pass
    lst = os.path.join(REND, "parcalar.txt")
    with open(lst, "w") as f:
        for i, _, _ in ps:
            f.write(f"file 'parca_{i:02d}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    os.path.join(REND, "video.mp4")], check=True)
    print("video.mp4 hazır")


def son():
    a, an, v = (os.path.join(REND, x) for x in ("audio.wav", "audio_n.wav", "video.mp4"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
                    "-ar", "48000", an], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", an, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    os.path.join(REND, "KAYRA_B3.mp4")], check=True)
    print("KAYRA_B3.mp4 hazır")


if __name__ == "__main__":
    if sys.argv[1] == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for s in sys.argv[2:]:
            n = int(round(float(s) * FPS))
            kare(n).save(os.path.join(HERE, "kontrol", f"ep3_{float(s):06.2f}.png"))
            print("ok", s, flush=True)
    elif sys.argv[1] == "render":
        render()
    elif sys.argv[1] == "son":
        son()
