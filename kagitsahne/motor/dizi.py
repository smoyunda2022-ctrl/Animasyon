"""Kağıt Sahne dizi motoru: bir KAYRA bölümünü kareye, videoya ve sese dönüştüren ortak çatı.

Bölüm klasörü (kayra{n}/) şunları sağlar: timeline.py (LINES, CUES, MARKS, TOTAL, voice_path, HERE),
words.py, lips.py, align.py, sahne.py (sahne fonksiyonları + dizi.SAHNE), ses_b{n}.py (ses ipuçları), qa.py.
Bu modül onları bölüm klasöründen (sys.path) içe aktarır.

İçerik:
- zaman yardımcıları (ramp, ease, lerp, sw, aktif, goz_kirp)
- katman/sprite (paste, ekle, isik_spr, gozler_spr, kul, govde_spr, on_cimen)
- v3 karakter çizimi: kayra_ciz / kurt_ciz (iskelet + hacimli ışık + yaylı saç/kumaş/kuyruk + yer gölgesi)
- atmosfer: ortam, on_ortam, orman_pus (zemin dokusu + pus), odak (alan derinliği), ay_yansimasi
- post: bloom, renk, vinyet, gren; kamera, sarsinti, flas, glitch
- sinematik kamera (hareket bulanıklığı, el kamerası, lens) -> arayüzden önce, AYAR["sinema"] aralıklarında
- arayüz: HUD (seviye, can, kalan süre), panel_lay, yaz/tk (söylendikçe yazılan metin), altyazı, filigran
- dudak senkronu: konus() harf tabanlı vizem
- render hattı: kare, parcalar, render (4 süreç), son (loudnorm -15 LUFS + mux)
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

MOTOR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, MOTOR)
import kagit as K
import b3
from b3 import MAVI, KIRMIZI, ALTIN, FB, FI, FM, fnt
import hacim
import atmos
import sinema
import dudak
import kayra3 as K3
import kurt3 as W3

import timeline
import lips
from timeline import CUES as C, MARKS as M, TOTAL
from words import WORDS, phrase_chunks, reveal

W, H, FPS = 1080, 1920, 30
HERE = timeline.HERE
REND = os.path.join(HERE, "render")
AY = b3.AY

# Bölüme göre ayarlar (sahne.py en başta günceller)
AYAR = dict(
    bolum=0,
    seviye=2, can=(50, 50),
    saat=(23, 11, 20), saat_basi=0.0,     # kalan süre saat_basi anından geri sayar
    sinema=[(0.0, 1e9)],                  # sinematik kameranın açık olduğu zaman aralıkları
    kayra_yaralar=(),                     # kalıcı yara izleri: "yanak", "kas", "cene" (bölümler arası taşı)
    # HUD v2 (hepsi isteğe bağlı, t -> değer fonksiyonları): can zamanla değişir, Eld, durum çipleri,
    # sağ üst sayacın adı ("KALAN SÜRE" / "KIZIL AY") ve zaman atlamalı sayaç (saniye cinsinden kalan)
    can_t=None, eld_t=None, durum_t=None, sayac_ad="KALAN SÜRE", saat_t=None,
    rozet=None,                           # (t0, t1): sağ üstte küçük "BÖLÜM n" rozeti (filigran hizası)
    boss_t=None,                          # t -> None | (ad, seviye, can, can_max, son_vurus_ani, son_hasar, alfa)
    # tanıtım: kapak karesi + yazıları, fragman parçaları (cümle ortasında kesilmez) + üst kanca yazısı
    tanitim=dict(kapak_t=None, alt_baslik="", kanca=("", ""), fragman=[], fragman_yazi=("", "")),
)
SAHNE = []    # [(t0, t1, fn(t, n) -> PIL.Image)]
TEMIZ = False  # True: ui() yalnız görüntüyü döndürür (kapak kareleri)


def sure_str(t):
    if AYAR.get("saat_t"):
        v = AYAR["saat_t"](t)
        if v is None:          # sayaç yok (görev süresiz)
            return "--:--:--"
        if isinstance(v, str):  # serbest metin (ör. düşman sayacı)
            return v
        s = int(max(0, v))
    else:
        h, m_, s_ = AYAR["saat"]
        s = h * 3600 + m_ * 60 + s_ - int(max(0.0, t - AYAR["saat_basi"]))
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}"


def zaman_atlama(t, t0, t1, s0, s1):
    """Sayaç t0..t1 arasında s0'dan s1'e hızla akar (zaman atlaması); öncesinde/sonrasında gerçek zaman."""
    if t < t0:
        return s0 + (t0 - t)
    if t < t1:
        return s0 + (s1 - s0) * ease(ramp(t, t0, t1))
    return s1 - (t - t1)


@functools.lru_cache(maxsize=32)
def hud_lay(sure, can=None, eld=None, durum=(), sayac_ad="KALAN SÜRE", enerji=None, sv=None, cmax=None):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b3.hud(im, AYAR["can"][0] if can is None else can, AYAR["can"][1] if cmax is None else cmax,
           AYAR["seviye"] if sv is None else sv, sure, sayac_ad, eld, durum,
           enerji=enerji)
    return im


@functools.lru_cache(maxsize=64)
def boss_lay(ad, sv, can, can_max, iz, sars):
    """Boss can çubuğu (y 474-540, HUD'un hemen altı). iz: hasar sonrası beyaz sönen parça (0..1),
    sars: vuruşta çubuğun titremesi (piksel)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, x1, y0 = 65 + sars, 960 + sars, 476
    d.rounded_rectangle([x0, y0, x1, y0 + 62], 12, fill=(14, 4, 6, 215), outline=(200, 50, 50, 235), width=2)
    d.text((x0 + 22, y0 + 17), "☠", font=fnt(FB, 26), fill=(255, 90, 80, 255), anchor="lm")
    d.text((x0 + 52, y0 + 17), ad.upper(), font=fnt(FB, 24), fill=(255, 236, 230, 255), anchor="lm")
    d.text((x1 - 20, y0 + 17), f"Sv. {sv}", font=fnt(FB, 22), fill=(255, 120, 110, 255), anchor="rm")
    bx0, bx1, by = x0 + 20, x1 - 20, y0 + 36
    d.rounded_rectangle([bx0, by, bx1, by + 16], 6, fill=(40, 8, 10, 255))
    f = max(0.0, can / can_max)
    if iz > 0:        # yeni kaybedilen kısım: önce beyaz, sonra söner
        d.rounded_rectangle([bx0, by, bx0 + (bx1 - bx0) * min(1.0, f + iz), by + 16], 6,
                            fill=(255, 240, 220, 230))
    d.rounded_rectangle([bx0, by, bx0 + (bx1 - bx0) * f, by + 16], 6, fill=(205, 30, 40, 255))
    d.rounded_rectangle([bx0, by, bx0 + (bx1 - bx0) * f, by + 6], 3, fill=(255, 110, 100, 120))
    d.text(((bx0 + bx1) / 2, by + 8), f"{int(can)} / {can_max}", font=fnt(FM, 15), fill=(255, 255, 255, 255),
           anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, 255))
    return im


def ui(im, t, hud=True, hud_t=None, panel=None, sinematik=None):
    """Sinematik kamera (v3 dünyasında) + HUD + panel + altyazı + filigran."""
    if sinematik is None:
        sinematik = any(a <= t < b for a, b in AYAR["sinema"])
    if sinematik:
        im = sinema.isle(im, int(round(t * FPS)), t)
    if TEMIZ:   # kapak için: arayüzsüz, yazısız kare
        return im.convert("RGB")
    im = im.convert("RGBA")
    if hud:
        th = t if hud_t is None else hud_t
        can = int(AYAR["can_t"](th)) if AYAR.get("can_t") else None
        eld = AYAR["eld_t"](th) if AYAR.get("eld_t") else None
        durum = tuple(AYAR["durum_t"](th)) if AYAR.get("durum_t") else ()
        sa = AYAR.get("sayac_ad", "KALAN SÜRE")
        sa = sa(th) if callable(sa) else sa
        en = (int(AYAR["enerji_t"](th)), AYAR.get("enerji_max", 50)) if AYAR.get("enerji_t") else None
        sv = AYAR["seviye_t"](th) if AYAR.get("seviye_t") else None     # seviye atlama (B9)
        cmx = AYAR["canmax_t"](th) if AYAR.get("canmax_t") else None
        comp(im, hud_lay(sure_str(th), can, eld, durum, sa, en, sv, cmx),
             1.0 if hud is True else hud)
        bt = AYAR["boss_t"](th) if AYAR.get("boss_t") else None
        if bt:
            ad, sv, bcan, bmax, son = bt[:5]
            kayip = bt[5] if len(bt) > 5 else 0      # son vuruşun hasarı (beyaz iz)
            ba = bt[6] if len(bt) > 6 else 1.0
            iz = 0.0 if son is None else round(kayip / bmax * max(0.0, 1 - (th - son) / 0.9), 3)
            sars = 0 if son is None or th - son > 0.3 else int(round(6 * math.sin((th - son) * 90)))
            comp(im, boss_lay(ad, sv, int(bcan), bmax, iz, sars), ba)
    if panel:
        lay, a = panel
        comp(im, lay, a)
    altyazi(im, t)
    im.alpha_composite(_wm(), (65, 282))
    rozet(im, t)
    return im.convert("RGB")


@functools.lru_cache(None)
def _rozet_lay():
    """Sağ üst köşede küçük "BÖLÜM n" etiketi (filigranla aynı satır, y 286-334)."""
    lay = Image.new("RGBA", (300, 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    txt = f"BÖLÜM {AYAR['bolum']}"
    f = fnt(FB, 26)
    w = f.getlength(txt) + 36
    d.rounded_rectangle([300 - w, 6, 299, 54], 12, fill=(150, 20, 28, 215), outline=(255, 120, 110, 235), width=2)
    d.text((300 - w / 2, 30), txt, font=f, fill=(255, 245, 240, 255), anchor="mm")
    return lay


def rozet(im, t):
    r = AYAR.get("rozet")
    if not r:
        return
    a = fade_in_out(t, r[0], r[1], 0.3)
    if a > 0.01:
        comp(im, _rozet_lay(), a, (960 - 300, 280))


_SAYI = {"iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10,
         "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90,
         "yüz": 100, "bin": 1000}


def rakamla(metin):
    """Altyazıda söylenen sayılar rakamla yazılır: 'on beş Eld' -> '15 Eld' (tek başına 'bir' dokunulmaz)."""
    import re
    out, buf = [], []

    def bosalt():
        if not buf:
            return
        top, ara = 0, 0
        for w, v in buf:
            if v == 1000:
                top += max(ara, 1) * 1000; ara = 0
            elif v == 100:
                ara = max(ara, 1) * 100
            else:
                ara += v
        out.append(str(top + ara) + buf[-1][0][len(re.match(r"\w+", buf[-1][0]).group(0)):])
        buf.clear()

    for w in metin.split(" "):
        m = re.match(r"(\w+)(\W*)$", w)
        k = m.group(1).lower() if m else None
        v = _SAYI.get(k) if k else None
        if v is None and k == "bir" and buf:
            v = 1
        if v is not None:
            buf.append((w, v))
            if m.group(2):
                bosalt()
        else:
            bosalt()
            out.append(w)
    bosalt()
    return " ".join(out)


CAPS = [(rakamla(txt), a, b) for i in C if i.startswith(("K", "G", "U", "D", "Y", "H")) and i in WORDS for txt, a, b in phrase_chunks(i)]
_YAY = {}
_AY_YAN = None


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


def sw(t, keys):
    """Basamak fonksiyonu: keys=[(t0, değer), ...] -> t'deki değer."""
    v = keys[0][1]
    for a, x in keys:
        if t >= a:
            v = x
    return v


def _kirp(k, ax, ay, rgb=False):
    a = k[..., :3].max(2) if rgb else k[..., 3]
    ys = np.nonzero(a.max(1) > 0.003)[0]
    xs = np.nonzero(a.max(0) > 0.003)[0]
    if len(ys) == 0:
        return (np.zeros((1, 1, 4), np.float32), 0, 0)
    y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1
    return (np.ascontiguousarray(k[y0:y1, x0:x1]), int(x0 - ax), int(y0 - ay))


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


@functools.lru_cache(None)
def on_cimen():
    return _kirp(b3.on_cimen(), 0, 0)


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


def altyazi(im, t):
    for txt, a, b in CAPS:
        if a <= t < b:
            comp(im, cap_lay(txt), min(1.0, (t - a) / 0.08))


def aktif(t, ids):
    for i in ids:
        s, d = C[i]
        if s - 0.05 <= t < s + d + 0.05:
            return i
    return None


def goz_kirp(t, seed=0):
    return lips.blink(t, seed) > 0.5


def parcalar():
    sinir = sorted({round(a * FPS) for a, _, _ in SAHNE} | {ntot()})
    sinir = [x for x in sinir if x <= ntot()]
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


def boya3(parcalar, L3, isik=(196, 128, 116), ortam=(74, 56, 78), karsi=(0.7, -0.7), karsi_renk=(255, 110, 90),
          karsi_guc=0.55, nokta=None):
    """nokta: (px, py, renk, guc, menzil) tuval koordinatında nokta ışık (kolye, meşale, ateş)."""
    out = np.zeros_like(parcalar[0][1])
    for ad, k, g, R in parcalar:
        ekler = ()
        if nokta is not None:
            ys, xs = np.nonzero(k[::8, ::8, 3] > 0.5)
            if len(xs):
                px, py, nr, ng, menzil = nokta
                cx, cy = xs.mean() * 8, ys.mean() * 8
                dx, dy = px - cx, py - cy
                d = math.hypot(dx, dy) + 1e-6
                v = (dx / d * 0.8, dy / d * 0.8, 0.6)
                ekler = ((v, nr, ng / (1 + (d / menzil) ** 2)),)
        hacim.isikla(k, L3, R, isik, ortam, 0.3 if ad == "sac" else 0.12, 40 if ad == "sac" else 20,
                     karsi, karsi_renk, karsi_guc, ekler=ekler)
        K.doku(k, abs(hash(ad)) % 997, 0.35 if ad in ("bas", "boyun") else 0.8)
        if g > 0:
            hacim.ao(k, out, 0.45, 8)
        K.yapistir(out, k, (6, 5, 6, 0.4) if g > 0 else None)
    return out


def isik3(x, y, ay=AY):
    v = K.norm((ay[0] - x, ay[1] - y))
    L = (v[0] * 0.6, v[1] * 0.6, 0.75)
    n = math.sqrt(sum(c * c for c in L))
    return tuple(c / n for c in L), (v[0], v[1])


def _kutu(x, y, s, lx0, lx1, ly0, ly1, ters):
    if ters:
        lx0, lx1 = -lx1, -lx0
    X0, X1 = max(0, int(x + lx0 * s)), min(W, int(x + lx1 * s))
    Y0, Y1 = max(0, int(y + ly0 * s)), min(H, int(y + ly1 * s))
    return X0, X1, Y0, Y1


def yay(anahtar, t, x, y, hiz=None, k=90.0, c=9.0, surukle=0.011, sinir=24.0):
    """Kök hızına göre gecikmeli savrulma ofseti (yerel px). Kareler sırayla üretildiği için durum
    süreç içinde tutulur; ardışık olmayan karede (parça başı, kesme) dinlenmeden başlar."""
    dt = 1.0 / FPS
    st = _YAY.get(anahtar)
    if st is None or abs(t - st["t"] - dt) > 1e-3:
        st = dict(t=t, x=x, y=y, ox=0.0, oy=0.0, vx=0.0, vy=0.0)
        vx = vy = 0.0
    else:
        vx, vy = (x - st["x"]) / dt, (y - st["y"]) / dt
    if hiz is not None:
        vx += hiz
    hx, hy = -vx * surukle, -vy * surukle * 0.6
    ox, oy, ux, uy = st["ox"], st["oy"], st["vx"], st["vy"]
    h = dt / 4
    for _ in range(4):
        ax = k * (hx - ox) - c * ux
        ay = k * (hy - oy) - c * uy
        ux += ax * h; uy += ay * h
        ox += ux * h; oy += uy * h
    ox, oy = max(-sinir, min(sinir, ox)), max(-sinir, min(sinir, oy))
    _YAY[anahtar] = dict(t=t, x=x, y=y, ox=ox, oy=oy, vx=ux, vy=uy)
    return ox, oy


def yer_golgesi(F, k, X0, Y0, s, zemin=None, guc=0.55):
    """Karakterin ayak hizasında zemine düşen yumuşak temas gölgesi (ayın tersine hafif uzar)."""
    al = k[..., 3]
    satir = np.where(al.max(1) > 0.5)[0]
    if len(satir) == 0:
        return
    yb = satir[-1]
    alt = al[max(0, yb - int(40 * s)):yb + 1]
    sut = np.where(alt.max(0) > 0.5)[0]
    if len(sut) == 0:
        return
    cx = X0 + (sut[0] + sut[-1]) / 2
    gw = (sut[-1] - sut[0]) / 2 + 40 * s
    gy = Y0 + yb if zemin is None else zemin
    yuk = max(0.0, gy - (Y0 + yb))
    g = guc * math.exp(-yuk / (300 * s))
    gh = 16 * s + yuk * 0.05
    x0, x1 = int(max(0, cx - gw * 1.6)), int(min(W, cx + gw * 1.6))
    y0, y1 = int(max(0, gy - gh * 3)), int(min(H, gy + gh * 3))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    m = np.exp(-(((xx - cx) / gw) ** 2 + ((yy - gy) / gh) ** 2) * 1.6) * g
    F[y0:y1, x0:x1, :3] *= (1 - m)[..., None]


def kayra_ciz(F, x, y, s, P, ifade="sakin", agiz="duz", bak=(-0.5, 0.1), kapali=False, ter=False, ters=False,
              tt=0.0, ay=AY, a=1.0, golge=(16, 10, 14, 0.5), karanlik=0.0, isik=(196, 128, 116), hiz=None,
              zemin=None, nokta_isik=None, nefes=None, parilti=True):
    """nokta_isik=(x, y, renk, guc, menzil) dünya koordinatında; nefes=None|ritim(sn) soğukta buhar;
    parilti: kılıç varsa ay ışığı ağzında kayar."""
    # saç ve tunik: kök hızına bağlı yaylı savrulma + hafif esinti
    ox, oy = yay(("kayra", round(s, 2), ters), tt, x, y, hiz)
    yon = -1 if ters else 1
    P = dict(P)
    P.setdefault("yaralar", tuple(AYAR.get("kayra_yaralar", ())))
    P["sac_dx"] = P.get("sac_dx", 0.0) + ox * yon / max(s, 0.3) * 1.2 + 2.0 * math.sin(tt * 1.7)
    P["sac_dy"] = P.get("sac_dy", 0.0) + oy / max(s, 0.3)
    P["etek_dx"] = P.get("etek_dx", 0.0) + ox * yon / max(s, 0.3) * 0.9 + 1.5 * math.sin(tt * 1.3 + 1)
    lx0 = -860 if P.get("kilic") is not None else -500
    X0, X1, Y0, Y1 = _kutu(x, y, s, lx0, 460, -700, 720, ters)
    if X1 - X0 < 8 or Y1 - Y0 < 8:
        return
    p = K3.kayra3_parcalar(x - X0, y - Y0, s, P, ifade=ifade, agiz=agiz, bak=bak, kapali=kapali, ter=ter,
                           ters=ters, w=X1 - X0, h=Y1 - Y0, tt=tt)
    L3, karsi = isik3(x, y - 400 * s, ay)
    ni = None if nokta_isik is None else (nokta_isik[0] - X0, nokta_isik[1] - Y0) + tuple(nokta_isik[2:])
    k = boya3(p, L3, isik, karsi=(-karsi[0], karsi[1]), nokta=ni)
    if karanlik:
        k[..., :3] *= 1 - karanlik
    if zemin is not False:
        yer_golgesi(F, k, X0, Y0, s, zemin, 0.55 * a)
    if golge:
        k = K.ustune(K.dusen_golge(k, *golge), k)
    paste(F, (k, 0, 0), X0, Y0, a)
    if parilti and P.get("kilic") is not None:
        kilic_parilti(F, tt, x, y, s, P, ters, a)
    if nefes:
        nefes_buhari(F, tt, x, y, s, P, ters, nefes, a)


# ------------------------------------------------------------ ışık oyunu
def _leke(F, x, y, rx, ry, renk, guc, ekle=True):
    """Yumuşak (gauss) leke: ekle=True ışık gibi toplar, False ise sis gibi üstüne örter."""
    X0, X1 = int(max(0, x - rx * 2.5)), int(min(W, x + rx * 2.5))
    Y0, Y1 = int(max(0, y - ry * 2.5)), int(min(H, y + ry * 2.5))
    if X1 <= X0 or Y1 <= Y0 or guc <= 0:
        return
    yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
    m = np.exp(-(((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2)) * guc
    c = np.array(renk, np.float32) / 255
    if ekle:
        F[Y0:Y1, X0:X1, :3] += m[..., None] * c
    else:
        F[Y0:Y1, X0:X1, :3] = F[Y0:Y1, X0:X1, :3] * (1 - m[..., None]) + c * m[..., None]


def kilic_parilti(F, t, x, y, s, P, ters=False, a=1.0, renk=(255, 206, 196)):
    """Kılıç ağzı ay ışığını yakalar: ince parlak çizgi + ara ara kabzadan uca kayan parıltı."""
    hx, hy = K3.nokta(x, y, s, P, "kilic_kabza", ters)
    ux, uy = K3.nokta(x, y, s, P, "kilic_uc", ters)
    for f in np.linspace(0.15, 0.95, 14):
        _leke(F, hx + (ux - hx) * f, hy + (uy - hy) * f, 5 * s, 5 * s, renk, 0.10 * a)
    faz = (t * 0.8) % 1.7
    if faz < 1.0:
        f = 0.15 + 0.85 * (faz * faz * (3 - 2 * faz))
        px, py = hx + (ux - hx) * f, hy + (uy - hy) * f
        g = math.sin(math.pi * faz) * a
        _leke(F, px, py, 16 * s, 16 * s, renk, 0.9 * g)
        _leke(F, px, py, 46 * s, 2.5 * s, (255, 236, 228), 0.7 * g)   # yıldız çizgileri
        _leke(F, px, py, 2.5 * s, 34 * s, (255, 236, 228), 0.5 * g)


def kan_sicrat(F, t, t0, x, y, yon=(-1.0, -0.3), adet=70, guc=1.0, tohum=3, yer=None):
    """Kesik anında kan: hızla saçılan damlalar (yerçekimiyle düşer, hıza göre uzar) + kısa kızıl buğu.
    yon: ana saçılma yönü (birim olması gerekmez). yer: damlaların yere düştüğü y (orada kalıp söner)."""
    tau0 = t - t0
    if tau0 < 0 or tau0 > 1.6:
        return
    if tau0 < 0.35:   # buğu
        _leke(F, x, y, 40 + tau0 * 160, 30 + tau0 * 110, (120, 8, 14), 0.5 * guc * (1 - tau0 / 0.35), ekle=False)
    rng = np.random.default_rng(tohum)
    yl = math.hypot(*yon) or 1.0
    ana = math.atan2(yon[1] / yl, yon[0] / yl)
    gy = 2600.0
    def ciz(c):
        c.set_line_cap(K.cairo.LINE_CAP_ROUND)
        for i in range(adet):
            aci = ana + rng.normal(0, 0.45)
            hz = rng.uniform(500, 1500) * guc
            r = rng.uniform(2.5, 9.0) * (1.3 if i < adet // 6 else 1.0)
            gec = rng.uniform(0, 0.05)
            omur = rng.uniform(0.6, 1.3)
            tau = tau0 - gec
            if tau <= 0 or tau > omur + 0.4:
                continue
            vx, vy = math.cos(aci) * hz, math.sin(aci) * hz
            px, py = x + vx * tau, y + vy * tau + 0.5 * gy * tau * tau
            vyn = vy + gy * tau
            a = 1.0 if tau < omur else max(0.0, 1 - (tau - omur) / 0.4)
            if yer is not None and py > yer:      # yere değdi: küçük leke olarak kalır
                tc = (-vy + math.sqrt(max(0.0, vy * vy + 2 * gy * (yer - y)))) / gy
                lx = x + vx * tc
                c.save(); c.translate(lx, yer); c.scale(1, 0.35)
                c.arc(0, 0, r * 1.6, 0, 2 * math.pi); c.restore()
                c.set_source_rgba(90 / 255, 6 / 255, 10 / 255, 0.8 * a)
                c.fill()
                continue
            sp = math.hypot(vx, vyn)
            iz = min(70.0, sp * 0.022)
            ux, uy = vx / sp, vyn / sp
            c.move_to(px - ux * iz, py - uy * iz)
            c.line_to(px, py)
            c.set_source_rgba(112 / 255, 8 / 255, 14 / 255, 0.95 * a)
            c.set_line_width(r * 2 * min(1.0, 0.45 + 0.55 * (1 - tau / (omur + 0.4))))
            c.stroke()
            if r > 6:     # büyük damlada ıslak parlama
                c.arc(px - ux * 2 - 1.5, py - uy * 2 - 1.5, r * 0.35, 0, 2 * math.pi)
                c.set_source_rgba(1, 0.55, 0.55, 0.45 * a)
                c.fill()
    k = K.ciz(ciz)
    paste(F, (k, 0, 0), 0, 0)


def nefes_buhari(F, t, x, y, s, P, ters=False, ritim=3.0, a=1.0, renk=(214, 186, 190)):
    """Soğuk gecede ağızdan çıkan buhar: her nefes verişte büyüyüp yükselen, sönen bulut."""
    mx, my = K3.nokta(x, y, s, P, "agiz", ters)
    yon = 1 if ters else -1
    k0 = int(t / ritim)
    for k in (k0 - 1, k0):
        yas = t - (k * ritim + 0.35 * ritim)
        if not 0 <= yas < 1.5:
            continue
        g = 0.26 * a * min(1, yas / 0.12) * (1 - yas / 1.5)
        for j, (ox, oy, r) in enumerate(((0, 0, 1.0), (14, -8, 0.7), (-6, -14, 0.6))):
            cx = mx + yon * (22 + yas * 120 + ox) * s     # ağızdan ileri doğru çıkar, yüzü örtmez
            cy = my - (yas * 34 - oy * 0.5) * s + j * 4 * s
            rr = (6 + yas * 40) * s * r
            _leke(F, cx, cy, rr, rr * 0.75, renk, g, ekle=False)


def kurt_ciz(F, x, y, s, P, goz="kirmizi", ters=False, yara=False, ay=AY, a=1.0, karanlik=0.0,
             golge=(10, 8, 10, 0.45), zemin=None, tt=None, hiz_yok=False):
    # kuyruk: hızla geriye savrulur, dururken ağır ağır sallanır
    if tt is not None:
        ox, _ = yay(("kurt", round(s, 2), ters), tt, x, y, None, 60.0, 7.0, 0.02, 30.0)
        P = dict(P)
        if hiz_yok:
            ox = 18.0
        P["kuyruk"] = P.get("kuyruk", -20) - abs(ox) * 0.8
        P["kuyruk2"] = P.get("kuyruk2", -10) + 7 * math.sin(tt * 2.2 + s * 5) + ox * 0.3
    X0, X1, Y0, Y1 = _kutu(x, y, s, -620, 700, -460, 460, ters)
    if X1 - X0 < 8 or Y1 - Y0 < 8:
        return
    p = W3.kurt3_parcalar(x - X0, y - Y0, s, P, goz, ters, yara, w=X1 - X0, h=Y1 - Y0)
    L3, karsi = isik3(x, y - 100 * s, ay)
    k = boya3(p, L3, (176, 120, 122), (64, 52, 70), karsi=(-karsi[0], karsi[1]), karsi_guc=0.7)
    if karanlik:
        k[..., :3] *= 1 - karanlik
    if zemin is not False:
        yer_golgesi(F, k, X0, Y0, s, zemin, 0.5 * a)
    if golge:
        k = K.ustune(K.dusen_golge(k, *golge), k)
    paste(F, (k, 0, 0), X0, Y0, a)


def kurt_goz(F, x, y, s, P, ters=False, guc=0.8, r=22):
    gx, gy = W3.goz_konumu(x, y, s, P, ters)
    ekle(F, isik_spr(int(r), (255, 60, 40), 1.0, 1.5), gx, gy, guc)


def ortam(F, t, ay=AY, sis_alt=True):
    atmos.huzme(F, t, ay[0], ay[1], guc=0.2)
    atmos.sis(F, t, 980, 1500, (120, 30, 40), 0.3, 14, 1, 110)


def on_ortam(F, t):
    atmos.sis(F, t + 40, 1450, 2100, (90, 22, 30), 0.45, 30, 2, 70)


@functools.lru_cache(None)
def zemin_dokusu(tohum=11):
    """Orman zemini: perspektifle küçülen kuru yapraklar, ot öbekleri, dal parçaları."""
    import random as _r
    rnd = _r.Random(tohum)

    def f(c):
        for _ in range(1400):
            y = 1270 + (rnd.random() ** 0.7) * 650
            d = (y - 1240) / 680            # 0 uzak .. 1 yakın
            x = rnd.uniform(-20, W + 20)
            r = 2.5 + 11 * d * rnd.uniform(0.6, 1.2)
            renk = rnd.choice([(70, 24, 24), (96, 36, 30), (54, 18, 22), (120, 50, 36), (40, 14, 18)])
            c.save(); c.translate(x, y); c.rotate(rnd.uniform(0, 3.14)); c.scale(1, rnd.uniform(0.35, 0.55))
            c.arc(0, 0, r, 0, 6.2832); c.restore()
            c.set_source_rgba(*K.rgb(renk, rnd.uniform(0.45, 0.85))); c.fill()
        for _ in range(260):                # ot öbekleri
            y = 1280 + (rnd.random() ** 0.8) * 640
            d = (y - 1240) / 680
            x = rnd.uniform(0, W)
            for _k in range(rnd.randint(3, 7)):
                h = (10 + 38 * d) * rnd.uniform(0.6, 1.3)
                eg = rnd.uniform(-0.5, 0.5) * h
                c.move_to(x, y); c.curve_to(x, y - h * 0.5, x + eg * 0.5, y - h * 0.8, x + eg, y - h)
                c.set_line_width(1 + 1.6 * d)
                c.set_source_rgba(*K.rgb((18, 8, 10), 0.75)); c.stroke()
                x += rnd.uniform(-4, 4) * (0.5 + d)
        for _ in range(40):                 # dal parçaları
            y = 1300 + rnd.random() * 600
            d = (y - 1240) / 680
            x = rnd.uniform(0, W); L = (20 + 60 * d) * rnd.uniform(0.5, 1.2); a = rnd.uniform(-0.4, 0.4)
            c.move_to(x, y); c.line_to(x + L, y + L * a)
            c.set_line_width(1.5 + 3 * d); c.set_source_rgba(*K.rgb((30, 12, 12), 0.8)); c.stroke()
    return K.ciz(f, W, H)


@functools.lru_cache(None)
def orman_pus():
    t = b3.orman_kizil().copy()
    K.ustune(t, zemin_dokusu())
    return atmos.pus(t, 1150, (110, 26, 32), 0.22)


@functools.lru_cache(None)
def odak(sigma):
    """Alan derinliği: karakter önde netken arka plan lens bulanıklığı (yakın plan = daha çok)."""
    from scipy import ndimage
    t = orman_pus().copy()
    return ndimage.gaussian_filter(t, (sigma, sigma, 0)).astype(np.float32)


def ay_yansimasi(F, t, x=800, y0=1100, y1=1900, guc=0.55):
    """Suda ayın kırık kırık parlayan yansıma yolu (dalgayla titrer)."""
    global _AY_YAN
    if _AY_YAN is None:
        r = np.random.default_rng(5)
        _AY_YAN = r.uniform(0, 1, (220, 4))
    for k, (u, v, w, ph) in enumerate(_AY_YAN):
        y = y0 + (u ** 1.3) * (y1 - y0)
        d = (y - y0) / (y1 - y0)
        yay = 40 + 160 * d
        xx = x + (v - 0.5) * 2 * yay + math.sin(t * 1.7 + ph * 6) * 10 * (0.3 + d)
        par = max(0.0, math.sin(t * (2 + 3 * w) + ph * 20)) ** 2
        if par < 0.05:
            continue
        L = (8 + 40 * d) * (0.5 + w)
        hh = 1.5 + 2.5 * d
        X0, X1 = int(max(0, xx - L)), int(min(W, xx + L))
        Y0, Y1 = int(max(0, y - hh * 2)), int(min(H, y + hh * 2))
        if X1 <= X0 or Y1 <= Y0:
            continue
        yy, xs = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        m = np.exp(-((xs - xx) / L) ** 2 * 2 - ((yy - y) / hh) ** 2) * par * guc * (1 - 0.5 * d)
        F[Y0:Y1, X0:X1, :3] += m[..., None] * np.array((1.0, 0.45, 0.36), np.float32)


def konus(i, t, acik="o", kapali="duz", orta="fisilti"):
    """Harf tabanlı dudak senkronu; acik='bagir' bağırış, 'fisilti' fısıltı üslubu verir."""
    v = lips.level(i, t)
    if v < 0.08:
        return kapali
    stil = "bagir" if acik == "bagir" else ("fisilti" if acik == "fisilti" else "normal")
    kel = WORDS.get(i)
    if not kel:
        return acik if v >= 0.45 else (orta if v >= 0.12 else kapali)
    return dudak.vizem(kel, t, v, stil)   # WORDS zamanları mutlak


@functools.lru_cache(None)
def _bitis_bg():
    F = K.bos()
    F[..., 3] = 1
    ekle(F, isik_spr(700, (120, 14, 18), 0.9, 1.6), 540, 760)
    return F


def bitis_karti(t, n, t0, soru, sonraki_saat="21:00"):
    """Bölüm sonu kartı: BÖLÜM n + merak sorusu + yarınki bölüm + takip çağrısı."""
    im = post(_bitis_bg().copy(), n).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    satirlar = [(f"BÖLÜM {AYAR['bolum']}", fnt(FB, 110), (255, 80, 80), 680, 0.1),
                (soru, fnt(FI, 54), (255, 240, 230), 840, 0.5)]
    if sonraki_saat:      # None: "yarın" satırı yok (yayın saati belli değilse)
        satirlar += [(f"Bölüm {AYAR['bolum'] + 1} yarın {sonraki_saat}'de", fnt(FB, 44), ALTIN, 980, 1.0),
                     ("Takip et, kaçırma.", fnt(FB, 40), (180, 210, 255), 1060, 1.3)]
    else:
        satirlar += [("Takip et, kaçırma.", fnt(FB, 40), (180, 210, 255), 980, 1.0)]
    for txt, f, col, y, gec in satirlar:
        a = ramp(t, t0 + gec, t0 + gec + 0.4)
        if a > 0:
            d.text((W / 2, y + 20 * (1 - a)), txt, font=f, fill=col + (int(255 * a),), anchor="mm", stroke_width=3,
                   stroke_fill=(20, 0, 0, int(255 * a)))
    im.alpha_composite(lay)
    im.alpha_composite(_wm(), (65, 282))
    return im.convert("RGB")


# ------------------------------------------------------------ canlı dünya
@functools.lru_cache(None)
def _yaprak_spr(boy, aci, renk, tohum):
    w = int(boy * 2.2) + 4

    def f(c):
        c.translate(w / 2, w / 2)
        c.rotate(math.radians(aci))
        c.scale(1, 0.42 + 0.3 * abs(math.cos(math.radians(aci * 2.3))))   # dönerken incelir
        c.move_to(-boy, 0)
        c.curve_to(-boy * 0.4, -boy * 0.7, boy * 0.4, -boy * 0.7, boy, 0)
        c.curve_to(boy * 0.4, boy * 0.7, -boy * 0.4, boy * 0.7, -boy, 0)
        c.set_source_rgba(*K.rgb(renk))
        c.fill()
        c.move_to(-boy, 0); c.line_to(boy, 0)
        c.set_line_width(1); c.set_source_rgba(*K.rgb((20, 6, 8), 0.6)); c.stroke()
    k = K.ciz(f, w, w)
    return (k, w // 2, w // 2)


_YAPRAK = {}


def yapraklar(F, t, adet=14, ruzgar=1.0, tohum=1, yakin=False):
    """Rüzgârda süzülüp dönen kuru yapraklar. ruzgar>1: koşu/fırtına; yakin=True: iri ve bulanık ön plan."""
    if tohum not in _YAPRAK:
        r = np.random.default_rng(tohum)
        _YAPRAK[tohum] = r.uniform(0, 1, (64, 6))
    renkler = ((96, 30, 26), (130, 52, 36), (70, 22, 24), (150, 70, 40))
    for u, v, w, ph, b, ci in _YAPRAK[tohum][:adet]:
        boy = (9 + 9 * b) * (2.2 if yakin else 1.0)
        vy = 70 + 90 * w
        x = (u * (W + 300) - t * 120 * ruzgar * (0.6 + w) + math.sin(t * (1.1 + w) + ph * 6) * 40) % (W + 300) - 150
        y = (v * (H + 200) + t * vy) % (H + 200) - 100
        aci = int(((t * (90 + 200 * w) + ph * 360) % 360) / 15) * 15
        paste(F, _yaprak_spr(round(boy), aci, renkler[int(ci * 4) % 4], 0), x, y, 0.85)


def kurt_silueti(F, x, y, s, P, ters=False, renk=(24, 6, 10), a=0.55):
    """Uzakta, sisin içinde dolaşan kurt: yalnız koyu siluet (ucuz)."""
    X0, X1, Y0, Y1 = _kutu(x, y, s, -620, 700, -460, 460, ters)
    if X1 - X0 < 8 or Y1 - Y0 < 8:
        return
    al = np.zeros((Y1 - Y0, X1 - X0), np.float32)
    for ad, k, g, R in W3.kurt3_parcalar(x - X0, y - Y0, s, P, "sari", ters, False, w=X1 - X0, h=Y1 - Y0):
        al = np.maximum(al, k[..., 3])
    m = ndimage.gaussian_filter(al, 1.2) * a
    c = np.array(renk, np.float32) / 255
    F[Y0:Y1, X0:X1, :3] = F[Y0:Y1, X0:X1, :3] * (1 - m[..., None]) + c * m[..., None]


@functools.lru_cache(None)
def _yagmur_doku(tohum, uzun, kalin, adet):
    r = random.Random(tohum)

    def f(c):
        for _ in range(adet):
            x, y = r.uniform(0, W), r.uniform(0, H)
            c.move_to(x, y); c.line_to(x - uzun * 0.18, y + uzun)
            c.set_line_width(kalin); c.set_source_rgba(1, 1, 1, r.uniform(0.25, 0.7)); c.stroke()
    return K.ciz(f, W, H)[..., 3].copy()


def yagmur(F, t, guc=0.5, renk=(200, 170, 180)):
    """İki katmanlı (uzak ince / yakın kalın) yağmur; hava değişimi için."""
    c = np.array(renk, np.float32) / 255
    for tohum, uzun, kalin, adet, hiz, g in ((1, 40, 1.0, 900, 1700, 0.5), (2, 90, 2.2, 220, 2600, 0.8)):
        d = _yagmur_doku(tohum, uzun, kalin, adet)
        d = np.roll(d, int(t * hiz) % H, axis=0)
        d = np.roll(d, -int(t * hiz * 0.18) % W, axis=1)
        F[..., :3] += (d * guc * g)[..., None] * c


def yagmur_seki(F, t, y0, y1, guc=1.0, ufuk=None, xa=(0, W), adet=140, renk=(235, 215, 225), tohum=7, xfn=None):
    """Yere düşen damlalar: genişleyen küçük halka + sıçrayan taç damlacıkları (perspektif: ufka yakın küçük).
    y0..y1 zemin bandı, ufuk: kaçış y'si (boyut ölçeği), xfn(y) -> (xmin, xmax) zemin genişliği."""
    if guc <= 0.01:
        return
    uf = (y0 - 60) if ufuk is None else ufuk
    rc = tuple(v / 255 for v in renk)

    def ciz(c):
        for i in range(adet):
            r0 = random.Random(tohum * 7919 + i)
            per = r0.uniform(0.28, 0.5)
            u = (t + r0.uniform(0, per)) / per
            dongu, e = int(u), u - int(u)
            omur = 0.6                                   # halkanın yaşadığı oran
            if e > omur:
                continue
            e = e / omur
            r = random.Random(tohum * 104729 + i * 9973 + dongu)
            y = y0 + (y1 - y0) * r.random() ** 0.8
            if xfn:
                xm0, xm1 = xfn(y)
            else:
                xm0, xm1 = xa
            x = r.uniform(xm0, xm1)
            k = max(0.08, (y - uf) / max(1.0, H - uf))     # perspektif
            rm = 4 + 42 * k
            rr = rm * (0.25 + 0.75 * e ** 0.55)
            a = guc * (1 - e) ** 1.6
            # halka (yatay elips)
            K.elips(c, x, y, rr, rr * 0.28)
            c.set_line_width(max(0.8, 2.4 * k))
            c.set_source_rgba(*rc, 0.9 * a); c.stroke()
            if e < 0.5 and rm > 6:                       # ikinci iç halka
                K.elips(c, x, y, rr * 0.5, rr * 0.14)
                c.set_line_width(max(0.6, 1.4 * k))
                c.set_source_rgba(*rc, 0.5 * a); c.stroke()
            # taç: 3-4 damlacık yukarı sıçrar ve düşer
            if e < 0.45:
                q = e / 0.45
                for j in range(3 + (i % 2)):
                    ang = math.pi * (0.15 + 0.7 * (j + 0.5) / (3 + (i % 2))) + r.uniform(-0.15, 0.15)
                    dx = math.cos(ang) * rm * 0.9 * q
                    dy = -math.sin(ang) * rm * 1.1 * (4 * q * (1 - q))
                    K.elips(c, x + dx, y + dy, max(0.7, 1.8 * k), max(0.7, 2.2 * k))
                    c.set_source_rgba(*rc, 0.85 * a); c.fill()
            # çarpma anında küçük parlak nokta
            if e < 0.12:
                K.elips(c, x, y - 1, max(1.0, 3 * k), max(0.8, 1.5 * k))
                c.set_source_rgba(1, 1, 1, 0.8 * a); c.fill()
    K.ustune(F, K.ciz(ciz))


# ------------------------------------------------------------ akış
def ntot():
    return int(round(TOTAL * FPS))


def kare(n):
    t = n / FPS
    for a, b, fn in SAHNE:
        if a <= t < b:
            return fn(t, n)
    return SAHNE[-1][2](t, n)


def son():
    a, an, v = (os.path.join(REND, x) for x in ("audio.wav", "audio_n.wav", "video.mp4"))
    cikti = os.path.join(REND, f"KAYRA_B{AYAR['bolum']}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
                    "-ar", "48000", an], check=True)
    hiz = AYAR.get("hiz", 1.0)
    ham = cikti.replace(".mp4", "_1x.mp4") if hiz != 1.0 else cikti
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", an, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    ham], check=True)
    if hiz != 1.0:     # izleyici temposu: tüm bölüm hiz kat hızlı (ses perdesi korunur). QA _1x dosyasında koşar.
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", ham, "-filter_complex",
                        f"[0:v]setpts=PTS/{hiz}[v];[0:a]atempo={hiz}[a]", "-map", "[v]", "-map", "[a]", "-r", str(FPS),
                        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", cikti], check=True)
    print(os.path.basename(cikti), "hazır")


def cli(argv=None):
    """python3 sahne.py still <t> ... | render | son"""
    argv = argv or sys.argv
    if argv[1] == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for s in argv[2:]:
            kare(int(round(float(s) * FPS))).save(os.path.join(HERE, "kontrol", f"b{AYAR['bolum']}_{float(s):06.2f}.png"))
            print("ok", s, flush=True)
    elif argv[1] == "render":
        os.makedirs(REND, exist_ok=True)
        render()
    elif argv[1] == "son":
        son()
    elif argv[1] in ("kapak", "fragman", "tanitim"):
        import tanitim
        if argv[1] in ("kapak", "tanitim"):
            tanitim.kapak()
        if argv[1] in ("fragman", "tanitim"):
            tanitim.fragman()


# ================================================================ B4 efektleri
def kalkan(F, t, t0, t_kir, x, y, r=260, renk=(120, 220, 255)):
    """Umay'ın kolyesi: Kayra'nın etrafında kubbe kalkan (t0'da açılır), t_kir'da kırılır (parçalar saçılır)."""
    if t < t0 or t > t_kir + 1.2:
        return
    cr, cg, cb = (v / 255 for v in renk)
    rng = random.Random(7)
    if t < t_kir:
        acil = ease(ramp(t, t0, t0 + 0.35))
        rr = r * (0.3 + 0.7 * acil)
        nab = 0.85 + 0.15 * math.sin((t - t0) * 9)
        titre = ramp(t, t_kir - 0.5, t_kir)        # kırılmadan önce titrer
        def ciz(c):
            for k in range(3):
                g = K.cairo.RadialGradient(x, y, rr * 0.2, x, y, rr)
                g.add_color_stop_rgba(0, cr, cg, cb, 0.0)
                g.add_color_stop_rgba(0.82, cr, cg, cb, 0.10 * nab)
                g.add_color_stop_rgba(1, cr, cg, cb, 0.45 * nab)
                c.arc(x, y, rr, 0, 2 * math.pi); c.set_source(g); c.fill(); break
            # altıgen ağ (kubbe dokusu)
            c.set_line_width(2)
            for i in range(-6, 7):
                for j in range(-6, 7):
                    hx, hy = x + i * 64 + (j % 2) * 32, y + j * 56
                    d = math.hypot(hx - x, hy - y)
                    if d > rr - 20:
                        continue
                    al = 0.18 * nab * (d / rr) ** 2 * (1 + 2 * titre * (rng.random() > 0.6))
                    for q in range(7):
                        a_ = math.pi / 3 * q + math.pi / 6
                        px, py = hx + 30 * math.cos(a_), hy + 30 * math.sin(a_)
                        (c.move_to if q == 0 else c.line_to)(px, py)
                    c.set_source_rgba(cr, cg, cb, al); c.stroke()
            # çatlaklar
            if titre > 0:
                c.set_line_width(3)
                for k in range(int(2 + 8 * titre)):
                    a_ = rng.uniform(0, 2 * math.pi)
                    px, py = x + rr * math.cos(a_), y + rr * math.sin(a_)
                    c.move_to(px, py)
                    for _ in range(4):
                        px += (x - px) * 0.22 + rng.uniform(-24, 24)
                        py += (y - py) * 0.22 + rng.uniform(-24, 24)
                        c.line_to(px, py)
                    c.set_source_rgba(1, 1, 1, 0.8 * titre); c.stroke()
        k = K.ciz(ciz)
        F[..., :3] += k[..., :3] * 1.0
        ekle(F, isik_spr(int(r * 0.9), renk, 0.2), x, y, acil * nab)
        return
    tau = t - t_kir     # kırılma: cam parçaları dışa uçar, ışık söner
    def ciz(c):
        for i in range(46):
            a_ = rng.uniform(0, 2 * math.pi)
            hz = rng.uniform(500, 1300)
            px = x + math.cos(a_) * (r * 0.9 + hz * tau)
            py = y + math.sin(a_) * (r * 0.9 + hz * tau) + 900 * tau * tau
            s_ = rng.uniform(10, 28)
            don = rng.uniform(-8, 8) * tau
            al = max(0.0, 1 - tau / 1.0)
            c.save(); c.translate(px, py); c.rotate(a_ + don)
            c.move_to(-s_, -s_ * 0.3); c.line_to(s_ * 0.6, -s_ * 0.5); c.line_to(s_ * 0.2, s_ * 0.7); c.close_path()
            c.set_source_rgba(cr, cg, cb, 0.6 * al); c.fill_preserve()
            c.set_source_rgba(1, 1, 1, 0.8 * al); c.set_line_width(1.5); c.stroke()
            c.restore()
    k = K.ciz(ciz)
    F[..., :3] += k[..., :3]
    ekle(F, isik_spr(int(r * 1.3), renk, 0.6), x, y, max(0.0, 1 - tau / 0.35) * 1.4)


@functools.lru_cache(None)
def kutuk_spr(uz=900, kal=120, egim=-4.0):
    """Derenin üstüne devrilmiş ağaç gövdesi (kağıt dokulu, yosunlu). Merkez hizalı sprite."""
    w, h = uz + 120, kal * 3
    def ciz(c):
        c.translate(w / 2, h / 2); c.rotate(math.radians(egim))
        c.move_to(-uz / 2, -kal / 2)
        for i in range(13):
            c.line_to(-uz / 2 + uz * i / 12, -kal / 2 + 6 * math.sin(i * 1.7))
        c.curve_to(uz / 2 + 30, -kal / 2, uz / 2 + 30, kal / 2, uz / 2, kal / 2)
        c.line_to(-uz / 2, kal / 2)
        c.curve_to(-uz / 2 - 26, kal / 2, -uz / 2 - 26, -kal / 2, -uz / 2, -kal / 2)
        g = K.cairo.LinearGradient(0, -kal / 2, 0, kal / 2)
        g.add_color_stop_rgb(0, 0.30, 0.22, 0.18); g.add_color_stop_rgb(0.4, 0.22, 0.15, 0.12)
        g.add_color_stop_rgb(1, 0.08, 0.05, 0.05)
        c.set_source(g); c.fill()
        r = random.Random(4)
        c.set_line_width(2)
        for i in range(22):         # kabuk çizgileri
            x0 = r.uniform(-uz / 2, uz / 2 - 80); yy = r.uniform(-kal / 2 + 10, kal / 2 - 10)
            c.move_to(x0, yy); c.curve_to(x0 + 30, yy - 4, x0 + 60, yy + 4, x0 + r.uniform(60, 140), yy)
            c.set_source_rgba(0.05, 0.03, 0.03, 0.55); c.stroke()
        for i in range(30):         # yosun
            c.arc(r.uniform(-uz / 2, uz / 2), -kal / 2 + r.uniform(-4, 10), r.uniform(5, 14), 0, 2 * math.pi)
            c.set_source_rgba(0.14, 0.22, 0.10, 0.8); c.fill()
        # kesik uç: halkalar
        c.save(); c.translate(uz / 2 + 8, 0); c.scale(0.32, 1)
        for k in range(5, 0, -1):
            c.arc(0, 0, kal / 2 * k / 5, 0, 2 * math.pi)
            c.set_source_rgb(0.42 - k * 0.04, 0.32 - k * 0.04, 0.24 - k * 0.03); c.fill()
        c.restore()
        # kırık dallar
        for bx, ba, bl in ((-uz * 0.3, -60, 120), (uz * 0.1, -110, 90), (uz * 0.32, -70, 70)):
            c.move_to(bx, -kal / 2 + 6)
            c.line_to(bx + bl * math.cos(math.radians(ba)), -kal / 2 + bl * math.sin(math.radians(ba)))
            c.set_line_width(12); c.set_source_rgb(0.16, 0.11, 0.09); c.stroke()
    k = K.ciz(ciz, w, h)
    return (k, -w // 2, -h // 2)


def hata_avcisi(F, t, x, y, s=1.0, a=1.0, tohum=0, ters=False):
    """Hata Avcısı: uzun, yüzsüz, yırtık kağıttan siluet; kenarları dijital kırıklarla titrer,
    yüzünün yerinde beyaz boşluk. a: görünürlük (sisin içinden belirir)."""
    if a <= 0.01:
        return
    fr = int(t * 12)
    rng = random.Random(tohum * 1000 + fr)
    yon = -1 if ters else 1
    def ciz(c):
        c.translate(x, y); c.scale(s * yon, s)
        # gövde: boyu ~ 1.6 Kayra, omuzları dar, kolları yere kadar uzun
        pts = [(0, -1180), (70, -1120), (86, -1010), (150, -930), (190, -620), (210, -120), (240, 0),
               (150, -40), (120, -400), (90, -300), (70, 0), (-70, 0), (-90, -300), (-120, -400),
               (-150, -40), (-240, 0), (-210, -120), (-190, -620), (-150, -930), (-86, -1010), (-70, -1120)]
        c.move_to(*pts[0])
        for i in range(1, len(pts) + 1):
            p0, p1 = pts[i - 1], pts[i % len(pts)]
            for k in range(1, 5):      # yırtık kenar: kısa zikzak
                f = k / 4
                jx = rng.uniform(-9, 9) if k < 4 else 0
                c.line_to(p0[0] + (p1[0] - p0[0]) * f + jx, p0[1] + (p1[1] - p0[1]) * f + rng.uniform(-6, 6))
        c.close_path()
        c.set_source_rgba(0.04, 0.03, 0.05, 0.97); c.fill()
        # yüz: düz beyaz kağıt oval (yüzsüz), hafif titrer
        c.save(); c.translate(rng.uniform(-2, 2), -1040); c.scale(0.72, 1)
        c.arc(0, 0, 70, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(0.95, 0.94, 0.9, 1); c.fill()
        # gövdede silinmiş (beyaz) kare parçalar
        for i in range(10):
            qx, qy = rng.uniform(-150, 150), rng.uniform(-900, -50)
            q = rng.uniform(6, 26)
            c.rectangle(qx, qy, q * rng.uniform(1, 3), q)
            c.set_source_rgba(1, 1, 1, rng.uniform(0.3, 0.9)); c.fill()
    k = K.ciz(ciz)
    # glitch: yatay bant kaydırma + RGB ayrışması
    for _ in range(5):
        y0 = int(y - rng.uniform(0, 1150 * s)); hh = rng.randrange(6, 40)
        y0 = max(0, min(H - hh, y0))
        k[y0:y0 + hh] = np.roll(k[y0:y0 + hh], rng.randrange(-30, 30), axis=1)
    paste(F, (k, 0, 0), 0, 0, a)
    kr = np.roll(k[..., 3], 7, axis=1) - k[..., 3]
    F[..., 0] += np.clip(kr, 0, 1) * 0.6 * a
    F[..., 2] += np.clip(-kr, 0, 1) * 0.5 * a


_KLIP = {}


def onceki_klip(yol, t_kaynak):
    """Önceki bölümün videosundan tek kare (recap). RGB float32 0..1 dizi döner (H, W, 3)."""
    import cv2
    cap = _KLIP.get(yol)
    if cap is None:
        cap = _KLIP[yol] = cv2.VideoCapture(yol)
    cap.set(cv2.CAP_PROP_POS_MSEC, t_kaynak * 1000.0)
    ok, fr = cap.read()
    if not ok:
        return np.zeros((H, W, 3), np.float32)
    fr = cv2.cvtColor(cv2.resize(fr, (W, H)), cv2.COLOR_BGR2RGB)
    return fr.astype(np.float32) / 255.0


# ================================================================ soğuk açılış (kanca)
def soguk_acilis(t, n, kare_fn, k0, k1, sure, buyuk, alt, can=None, renk=(255, 60, 60), cubuk=None,
                 odak=None, yazi_y=600, cubuk_y=790, gecis="siyah"):
    """Bölümün en sert anı videonun ilk saniyelerinde: kaynak sahne k0..k1 arası sure'ye yayılır (ağır çekim),
    üstte dev RPG yazısı (buyuk, alt) ve isteğe bağlı boşalan dev can çubuğu (can=(baş, son, max)).
    kare_fn(tk, n) arayüzsüz kare döndürmeli (TEMIZ ile çağrılır)."""
    global TEMIZ
    e = cl(t / sure)
    tk = k0 + (k1 - k0) * e
    eski, TEMIZ = TEMIZ, True
    try:
        im = kare_fn(tk, n).convert("RGB")
    finally:
        TEMIZ = eski
    # İlk kare = Reels önizlemesi: net, flaşsız, yazı tam görünür (odak=(cx, cy, z) yüze yakın plan)
    oz, ocx, ocy = (odak[2], odak[0], odak[1]) if odak else (1.0, 540, 900)
    im = kamera(im, oz * (1.0 + 0.06 * e), ocx, ocy, *sarsinti(t, 0.25, 0.5, 22))
    im = im.convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # kırmızı kenar karartma (tehlike)
    vg = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vg).rectangle([0, 0, W, H], fill=150)
    ImageDraw.Draw(vg).ellipse([-160, 260, W + 160, H - 200], fill=0)
    vg = vg.filter(ImageFilter.GaussianBlur(120))
    kir = Image.new("RGBA", (W, H), (90, 0, 6, 255))
    kir.putalpha(vg)
    lay.alpha_composite(kir)
    # dev yazı: hızla büyüyerek oturur
    p = 1.0          # yazı ilk karede tam görünür (kaydırmadan önce okunsun)
    s0 = 128
    while fnt(FB, s0).getlength(buyuk) > 860 and s0 > 60:     # güvenli alan (x 65-960) içinde kalsın
        s0 -= 4
    sb = int(s0 * (1.0 + 0.06 * (1 - ease(ramp(t, 0.25, 0.45)))))
    a = 255
    d.text((W / 2, yazi_y), buyuk, font=fnt(FB, sb), fill=renk + (a,), anchor="mm", stroke_width=8,
           stroke_fill=(30, 0, 0, a))
    a2 = 255 if alt else 0
    d.text((W / 2, yazi_y + 120), alt or " ", font=fnt(FB, 62), fill=(255, 245, 235, a2), anchor="mm", stroke_width=5,
           stroke_fill=(30, 0, 0, a2))
    if can:
        c0, c1, cm = can
        f = lerp(c0, c1, ease(ramp(t, 0.1, 0.8))) / cm
        x0, x1, y0 = 140, 940, 790
        d.rounded_rectangle([x0, y0, x1, y0 + 34], 10, fill=(20, 4, 6, 230), outline=(255, 90, 80, 255), width=3)
        d.rounded_rectangle([x0 + 4, y0 + 4, x0 + 4 + (x1 - x0 - 8) * max(f, 0.012), y0 + 30], 8, fill=(230, 40, 40, 255))
        d.text((W / 2, y0 + 17), f"{max(1, round(f * cm))} / {cm}", font=fnt(FM, 22), fill=(255, 255, 255, 255),
               anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, 255))
    if cubuk:      # genel ilerleme çubuğu: (v0, v1, vmax, "SİLİNİYOR %{}", (r, g, b))
        v0, v1, vm, fmt, cr = cubuk
        v = lerp(v0, v1, ease(ramp(t, 0.1, 0.9)))
        x0, x1, y0 = 140, 940, cubuk_y
        d.rounded_rectangle([x0, y0, x1, y0 + 34], 10, fill=(20, 4, 10, 230), outline=cr + (255,), width=3)
        d.rounded_rectangle([x0 + 4, y0 + 4, x0 + 4 + (x1 - x0 - 8) * max(v / vm, 0.012), y0 + 30], 8, fill=cr + (255,))
        d.text((W / 2, y0 + 17), fmt.format(int(round(v))), font=fnt(FM, 22), fill=(255, 255, 255, 255),
               anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im.alpha_composite(lay)
    im.alpha_composite(_wm(), (65, 282))
    rozet(im, t)
    im = im.convert("RGB")
    if int(t * 20) % 6 == 0 and 0.4 < t < sure * 0.75:
        im = glitch(im, int(t * 20), 0.6)
    if gecis == "beyaz":     # siyah kart yerine geri sarma flaşı -> doğrudan sahneye
        return flas(im, 0.85 * ramp(t, sure - 0.15, sure), (255, 255, 255))
    return flas(im, ramp(t, sure - 0.12, sure), (0, 0, 0))


def geri_sar(im, t, t0, metin="1 DAKİKA ÖNCE", sure=1.6):
    """Siyah kart yerine: sahnenin üstünde beyaz flaştan çıkış + VHS geri sarma çizgileri + küçük zaman yazısı."""
    if not (t0 <= t < t0 + sure):
        return im
    u = t - t0
    im = flas(im.convert("RGB"), 0.85 * (1 - ramp(u, 0.0, 0.25)), (255, 255, 255))
    if u < 0.45:
        im = glitch(im, int(t * 30), 0.5 * (1 - u / 0.45))
    im = im.convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    a = int(255 * fade_in_out(t, t0, t0 + sure, 0.12))
    for k in range(4):                                   # kayan tarama çizgileri
        y = int((t * 900 + k * 470) % H)
        d.rectangle([0, y, W, y + 6], fill=(255, 255, 255, int(a * 0.25)))
    d.text((W / 2, 520), "◀◀ " + metin, font=fnt(FB, 58), fill=(255, 255, 255, a), anchor="mm",
           stroke_width=5, stroke_fill=(0, 0, 0, a))
    im.alpha_composite(lay)
    return im.convert("RGB")


def once_karti(t, t0, t1, metin="2 DAKİKA ÖNCE"):
    """Soğuk açılıştan sonra kısa siyah kart: zaman geri sarılır."""
    im = Image.new("RGB", (W, H), (0, 0, 0)).convert("RGBA")
    a = int(255 * fade_in_out(t, t0, t1, 0.15))
    d = ImageDraw.Draw(im)
    d.text((W / 2, 800), metin, font=fnt(FB, 64), fill=(235, 230, 225, a), anchor="mm")
    im.alpha_composite(_wm(), (65, 282))
    rozet(im, t)
    return im.convert("RGB")
