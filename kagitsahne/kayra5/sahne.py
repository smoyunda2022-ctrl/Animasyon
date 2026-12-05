"""Bölüm 5 "Son İksir" görüntü. Ortak motor: ../motor/dizi.py + ../motor/b5.py

python3 sahne.py still <t> ...   -> kontrol/b5_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B5.mp4 (ses: önce python3 ses_bolum.py)
python3 sahne.py kapak|fragman|tanitim

Akış: soğuk açılış (OYUNCU SİLİNİYOR %87) -> dere başında son iksir -> Avcı ışınlanır -> yağmurda
kovalamaca (kamera Kayra'nın ARKASINDA akar) -> dere atlama (yandan) -> açıklıkta arayüz çöker, silinme ->
Kızıl Diş Avcı'yı parçalar -> ehlileştirme 1/3 -> zaman atlaması, Kızıl Ay biter -> yağmurda şehre dönüş.
"""
import functools
import math
import os
import random
import sys

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "motor"))
sys.path.insert(0, HERE)
import dizi
from dizi import (W, H, FPS, M, C, cl, ramp, ease, lerp, fade_in_out, sw, aktif, goz_kirp, konus, paste, ekle,
                  isik_spr, post, kan_sicrat, kamera, sarsinti, flas, glitch, panel_lay, yaz, ui,
                  kayra_ciz, kurt_ciz, kurt_goz, ay_yansimasi, bitis_karti, hata_avcisi, yagmur,
                  KIRMIZI, MAVI, ALTIN, K3, W3)
import b3
import b5
import atmos
import kagit as KG
from b3 import FB, FM, fnt
from timeline import BOLUM, TOTAL

YESIL = (90, 220, 140)
MOR = (190, 120, 255)
AY_DERE = (800, 640)
SU_Y = 1090
KX, KY = 330, 1290
KD = "Kızıl Diş"

# ---------------------------------------------------------------- olay anları
ICME = M["drink"] + 0.25          # şişe ağza değer
SIFA = M["drink"] + 0.85          # can dolmaya başlar
KOS = M["chase"]                  # yağmur + koşu başlar
DONUS = C["S05"][0] + 0.3         # sağa kıvrılış
EGIL = C["S06"][0] + 0.25         # Avcı'nın kolu başın üstünden geçer
ATLA0, ATLA1 = M["jump"] + 0.45, M["jump"] + 1.35   # dere üstünde (ağır çekim)
YAKALA = M["catch"]
COKUS = C["S08"][0] + 0.9         # arayüz çöker
KOR0, KOR1 = C["K06"][0] - 0.15, C["S09"][0] + 1.6   # ekran gider / geri gelir
SIL0, SIL1 = M["erase"], C["S01"][0] + C["S01"][1]  # silinme çubuğu
YUZDE_AN = C["S01"][0] + 2.67     # "seksen yedi"
SALDIR = M["wolf"] + 0.55         # Kızıl Diş Avcı'ya çarpar
GIT = M["leave"]                  # kurt çekip gider
ATLAMA0, ATLAMA1 = M["skip"] + 0.2, M["skip"] + 2.4    # zaman atlaması (sayaç akar)
AY0, AY1 = M["skip"] + 1.4, M["skip"] + 3.0            # Kızıl Ay -> normal ay


def yuzde_t(t):
    """Silinme yüzdesi: 'yüzde seksen yedi' denirken 87'ye oturur."""
    if t < SIL0:
        return 0.0
    return lerp(0, 87, ease(ramp(t, SIL0 + 0.3, YUZDE_AN + 0.25)))


# ---------------------------------------------------------------- oyun durumu (HUD)
def can_t(t):
    if t < SIFA:
        return 1
    return round(lerp(1, 50, ease(ramp(t, SIFA, SIFA + 0.9))))


def eld_t(t):
    return 200


def durum_t(t):
    return ("KANAMA",) if t < SIFA else ()


S_BAS = 2 * 3600 + 12 * 60       # B4 sonu: 02:12:00


def saat_t(t):
    if t >= C["S14"][0] + 0.9:
        return None
    if t < ATLAMA0:
        return S_BAS - (t - M["hook"])
    s0 = S_BAS - (ATLAMA0 - M["hook"])
    return lerp(s0, 0, ease(ramp(t, ATLAMA0, ATLAMA1)) ** 0.7)


def sayac_ad(t):
    return "ŞEHRE DÖN" if t >= C["S14"][0] + 0.9 else "KIZIL AY"


def boss_t(t):
    if not (YAKALA + 0.4 <= t < SALDIR + 0.6):
        return None
    a = ramp(t, YAKALA + 0.4, YAKALA + 0.8) * (1 - ramp(t, SALDIR, SALDIR + 0.6))
    if KOR0 <= t < KOR1 - 0.8:
        return None
    return ("BİLİNMEYEN VARLIK", "??", 999, 999, None, 0, a)


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=2, can=(50, 50), sayac_ad=sayac_ad, can_t=can_t, eld_t=eld_t,
                 durum_t=durum_t, saat_t=saat_t, boss_t=boss_t,
                 sinema=[(M["hook"], M["end"])],
                 rozet=(0.0, M["hook"] + 3.0),
                 tanitim=dict(kapak_t=YAKALA + 0.5, alt_baslik="SON İKSİR",
                              kanca=("Oyuncu siliniyor.", "Yüzde seksen yedi."),
                              fragman=[(0.0, M["once"], "serbest"),                                   # soğuk açılış
                                       (C["S04"][0] - 0.2, C["K04"][0] + C["K04"][1] + 0.1, "serbest"),  # uyarı + "Ne o şey?!"
                                       (C["S05"][0] - 0.2, C["S06"][0] + C["S06"][1] + 0.15, "serbest"),  # kovalama
                                       (C["S08"][0] - 0.2, C["K06"][0] + C["K06"][1] + 0.15, "serbest")],  # arayüz çöker, kör
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- yardımcılar (B4'ten)
@functools.lru_cache(None)
def dere_bg():
    return b3.dere_bg()


@functools.lru_cache(None)
def dere_bulanik():
    from scipy import ndimage
    t = ndimage.gaussian_filter(b3.dere_bg(), (9, 9, 0))
    t[..., :3] *= 0.75
    return t


@functools.lru_cache(None)
def su_spr():
    return dizi._kirp(b3.su_katmani(SU_Y), 0, 0)


def su_ust(F, t):
    paste(F, su_spr(), math.sin(t * 0.9) * 8, math.sin(t * 1.3) * 2)
    ay_yansimasi(F, t, AY_DERE[0])


def sis(F, t, renk=(130, 32, 40)):
    atmos.sis(F, t, 980, 1200, renk, 0.28, 12, 4, 120)


@functools.lru_cache(None)
def aciklik_bg():
    return b3.orman_kizil()


def vflas(im, t, t0, guc, sure, renk=(255, 255, 255)):
    return flas(im, guc * (1 - ramp(t, t0, t0 + sure)), renk) if t >= t0 else im


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


@functools.lru_cache(None)
def eslestir(i, metin):
    """Panel kelimelerini söylenen kelimelere bağlar (yazı söylendiği anda belirir)."""
    from words import WORDS
    soz = [_norm(w[0]) for w in WORDS.get(i, [])]
    if not soz:
        return tuple((d, 0, 0) for d in metin.split())
    out, k = [], 0
    ds = metin.split()
    for q, d in enumerate(ds):
        n = _norm(d)
        j = next((j for j in range(len(soz)) if soz[j] == n and j >= min(k, len(soz) - 1)), None)
        if j is None:
            j = next((j for j in range(len(soz)) if soz[j] == n), None)
        if j is None:
            sonra = [next((x for x in range(len(soz)) if soz[x] == _norm(y)), None) for y in ds[q + 1:]]
            sonra = [x for x in sonra if x is not None]
            j = max(k, sonra[0] - 1) if sonra else min(k, len(soz) - 1)
            j = min(j, len(soz) - 1)
        out.append((d, j, j))
        k = j + 1
    return tuple(out)


def panel(i, t, y, baslik, satirlar, renk, h=None, son=None):
    s, d = C[i]
    pa = fade_in_out(t, s, (son or s + d + 0.4), 0.15)
    if pa <= 0:
        return None
    if boss_t(t) is not None:
        hh = h or 220
        y = max(y, 556 + hh // 2)
    sat = tuple((yaz(i, t, eslestir(i, m)), b, r) for m, b, r in satirlar)
    return panel_lay(y, baslik, sat, renk, h), pa


def hasar_sayi(im, t, t0, x, y, metin, renk=(255, 255, 255), boyut=64, alt=None):
    tt = t - t0
    if not 0 <= tt < 1.4:
        return im
    a = 1 - ramp(tt, 0.9, 1.4)
    sc = 1.0 + 0.6 * (1 - ease(ramp(tt, 0, 0.18)))
    im = im.convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    yy = y - 90 * ease(ramp(tt, 0, 1.4))
    d.text((x, yy), metin, font=fnt(FB, int(boyut * sc)), fill=renk + (int(255 * a),), anchor="mm",
           stroke_width=5, stroke_fill=(10, 20, 10, int(255 * a)))
    if alt:
        d.text((x, yy + boyut * 0.85), alt, font=fnt(FB, int(boyut * 0.45)), fill=renk + (int(255 * a),),
               anchor="mm", stroke_width=3, stroke_fill=(10, 20, 10, int(255 * a)))
    im.alpha_composite(lay)
    return im.convert("RGB")


def kayra_su(F, t, P, ifade, agiz, bak=(0.8, -0.1), x=KX, y=KY, s=1.0, **kw):
    kayra_ciz(F, x, y + math.sin(t * 1.6) * 4, s, P, ifade, agiz, bak, goz_kirp(t, 4) and agiz in ("duz", "titrek"),
              ters=kw.pop("ters", True), tt=t, ay=AY_DERE, zemin=False, karanlik=kw.pop("karanlik", 0.12),
              isik=kw.pop("isik", (206, 120, 110)), **kw)


def nefes_P(t, ad, hiz=2.2, **ek):
    P = K3.poz(ad, **ek)
    P["govde"] += math.sin(t * hiz)
    return P


def dusuk_can(im, t, guc=1.0):
    """1 can: ekran kenarları kalp atışıyla kırmızı nabız atar."""
    if guc <= 0:
        return im
    at = (t * 1.6) % 1.0
    nab = math.exp(-((at - 0.05) / 0.06) ** 2) + 0.6 * math.exp(-((at - 0.25) / 0.06) ** 2)
    a = guc * (0.25 + 0.35 * nab)
    im = im.convert("RGBA")
    im.alpha_composite(_vinyet_a(round(a, 2)))
    return im.convert("RGB")


@functools.lru_cache(None)
def _vinyet():
    from PIL import ImageFilter
    m = Image.new("L", (W, H), 255)
    ImageDraw.Draw(m).ellipse([-120, 200, W + 120, H - 160], fill=0)
    return m.filter(ImageFilter.GaussianBlur(140))


@functools.lru_cache(maxsize=64)
def _vinyet_a(a):
    lay = Image.new("RGBA", (W, H), (170, 0, 10, 255))
    lay.putalpha(_vinyet().point(lambda v: int(v * a)))
    return lay


def statik(im, t, guc):
    """Sinyal kaybı: kare karlanır, kararır, yatay bantlar kayar."""
    if guc <= 0:
        return im
    r = np.random.default_rng(int(t * 30))
    a = np.asarray(im).astype(np.float32)
    g = r.random((H // 4, W // 4), dtype=np.float32)
    g = np.repeat(np.repeat(g, 4, 0), 4, 1)[..., None] * 150
    sat = (np.sin(np.arange(H) * 0.9 + t * 60) * 0.5 + 0.5)[:, None, None] * 30
    b = a * (1 - 0.92 * guc) + (g + sat) * guc * 0.55
    return Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))


def yildirim(im, t, anlar):
    for t0 in anlar:
        if t0 <= t < t0 + 0.35:
            k = 1 - (t - t0) / 0.35
            im = flas(im, 0.55 * k * (1 if int((t - t0) * 30) % 3 else 0.4), (215, 220, 255))
    return im


YILDIRIM = (KOS - 0.05, KOS + 6.3, M["catch"] + 4.6, M["tame"] + 7.0, M["skip"] + 0.6)


def avci_kol(F, ox, oy, s, hx, hy, a=1.0, t=0.0, ters=False):
    """Hata Avcısı'nın uzanan kolu: omuzdan (ox, oy-~930s) hedefe (hx, hy) yırtık kâğıt şerit + parmaklar."""
    if a <= 0:
        return
    yon = -1 if ters else 1
    sx, sy = ox - yon * 150 * s, oy - 930 * s
    r = random.Random(int(t * 12))

    def f(c):
        mx, my = (sx + hx) / 2 + 30, (sy + hy) / 2 - 80
        pts = []
        for k in range(9):
            u = k / 8
            px = (1 - u) ** 2 * sx + 2 * (1 - u) * u * mx + u * u * hx
            py = (1 - u) ** 2 * sy + 2 * (1 - u) * u * my + u * u * hy
            pts.append((px, py))
        c.set_line_cap(1)
        for k in range(8):
            (x0, y0), (x1, y1) = pts[k], pts[k + 1]
            c.move_to(x0 + r.uniform(-4, 4), y0 + r.uniform(-4, 4)); c.line_to(x1, y1)
            c.set_line_width(max(16, 90 * s * (1 - k / 14))); c.set_source_rgba(0.04, 0.03, 0.05, 0.97 * a); c.stroke()
        for q in range(4):     # uzun ince parmaklar
            an = math.atan2(hy - my, hx - mx) + (q - 1.5) * 0.35
            c.move_to(hx, hy); c.line_to(hx + math.cos(an) * 90 * s, hy + math.sin(an) * 90 * s)
            c.set_line_width(9 * s + 2); c.set_source_rgba(0.04, 0.03, 0.05, 0.97 * a); c.stroke()
        for _ in range(6):     # kolda beyaz silinme kareleri
            u = r.uniform(0.1, 0.9)
            px, py = pts[int(u * 8)]
            c.rectangle(px + r.uniform(-10, 10), py + r.uniform(-10, 10), r.uniform(6, 16), r.uniform(6, 12))
            c.set_source_rgba(1, 1, 1, 0.8 * a); c.fill()
    KG.ustune(F, KG.ciz(f))


def ui_bozuk(im, t, guc, panel=None):
    """Arayüz çöker: HUD şeritlere bölünür, kayar, düşer ve söner (guc 0..1)."""
    if dizi.TEMIZ:
        return im.convert("RGB") if hasattr(im, "convert") else im
    if guc <= 0.01:
        return ui(im, t, panel=panel)
    im = ui(im, t, hud=False, panel=panel)
    th = t
    sa = sayac_ad(th)
    lay = dizi.hud_lay(dizi.sure_str(th), int(can_t(th)), eld_t(th), tuple(durum_t(th)), sa)
    r = random.Random(int(t * 15))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y0 in range(360, 470, 12):
        st = lay.crop((0, y0, W, y0 + 12))
        dx = int(r.uniform(-60, 60) * guc)
        dy = int((r.uniform(0, 1) ** 2) * 900 * max(0, guc - 0.3))
        if r.random() < 0.15 * guc:
            continue
        out.alpha_composite(st, (max(0, dx), y0 + dy) if dx >= 0 else (0, y0 + dy), (max(0, -dx), 0, W, 12))
    a = 1 - 0.85 * max(0, guc - 0.5) * 2
    out.putalpha(out.getchannel("A").point(lambda v: int(v * max(0, a))))
    im = im.convert("RGBA")
    im.alpha_composite(out)
    im = im.convert("RGB")
    if r.random() < 0.6 * guc:
        im = glitch(im, int(t * 30), 0.8 * guc)
    return im


def yon_oku(im, t, t0, t1, yon="sag"):
    """Sistemin yol göstergesi: yanıp sönen dev ok (görev işaretçisi)."""
    a = fade_in_out(t, t0, t1, 0.15) * (0.7 + 0.3 * math.sin(t * 14))
    if a <= 0:
        return im
    im = im.convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = (800, 900) if yon == "sag" else (540, 780)
    k = 1 + 0.08 * math.sin(t * 10)
    if yon == "sag":
        pts = [(cx - 110 * k, cy - 40 * k), (cx + 10 * k, cy - 40 * k), (cx + 10 * k, cy - 90 * k), (cx + 120 * k, cy),
               (cx + 10 * k, cy + 90 * k), (cx + 10 * k, cy + 40 * k), (cx - 110 * k, cy + 40 * k)]
    else:     # yukarı (kuzey)
        pts = [(cx - 40 * k, cy + 110 * k), (cx - 40 * k, cy - 10 * k), (cx - 90 * k, cy - 10 * k), (cx, cy - 120 * k),
               (cx + 90 * k, cy - 10 * k), (cx + 40 * k, cy - 10 * k), (cx + 40 * k, cy + 110 * k)]
    d.polygon(pts, fill=(120, 220, 255, int(170 * a)), outline=(230, 250, 255, int(255 * a)))
    d.line(pts + [pts[0]], fill=(230, 250, 255, int(255 * a)), width=5)
    im.alpha_composite(lay)
    return im.convert("RGB")


def ilerleme_panel(t, i, baslik, ust, deger, vmax, fmt, renk, son=None, y=620):
    """Panel + içinde ilerleme çubuğu (silinme / ehlileştirme)."""
    s, d = C[i]
    pa = fade_in_out(t, s, son or s + d + 0.4, 0.15)
    if pa <= 0:
        return None
    if boss_t(t) is not None:
        y = max(y, 556 + 125)
    lay = panel_lay(y, baslik, ((yaz(i, t, eslestir(i, ust)), 42, (240, 240, 250)),), renk, 250).copy()
    d = ImageDraw.Draw(lay)
    x0, x1, yy = 160, 920, y + 52
    d.rounded_rectangle([x0, yy, x1, yy + 30], 10, fill=(12, 8, 18, 235), outline=renk + (255,), width=2)
    f = max(0.0, min(1.0, deger / vmax))
    if f > 0:
        d.rounded_rectangle([x0 + 4, yy + 4, x0 + 4 + (x1 - x0 - 8) * f, yy + 26], 8, fill=renk + (255,))
    d.text(((x0 + x1) / 2, yy + 15), fmt.format(deger), font=fnt(FM, 22), fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, 255))
    return lay, pa


# ---------------------------------------------------------------- 0) soğuk açılış
def s_soguk(t, n):
    return dizi.soguk_acilis(t, n, s_yakala, SIL0 + 1.1, SIL0 + 1.9, M["once"], "OYUNCU SİLİNİYOR",
                             "", renk=(235, 225, 255), cubuk=(40, 87, 100, "SİLİNME  %{}", MOR),
                             odak=(470, 800, 1.5), yazi_y=520, cubuk_y=1190, gecis="beyaz")


def s_once(t, n):
    return dizi.once_karti(t, M["once"], M["hook"], "1 DAKİKA ÖNCE")


# ---------------------------------------------------------------- 1) son iksir (dere başı, B4'ün devamı)
AVCI_DERE = [(M["hook"], 850, 1100, 0.38), (M["hook"] + 0.45, 760, 1150, 0.5)]


def avci_konum(t, liste):
    k = liste[0]
    for e in liste:
        if t >= e[0]:
            k = e
    return k[1:], k[0]


YAKIN_K01 = (M["hook"] + 0.9, C["K01"][0] + 1.95)      # "Hayır... daha" yakın, "ölemem" geniş (Avcı görünür)


def s_iksir(t, n):
    h, k02, dr = M["hook"], C["K02"][0], M["drink"]
    s02 = C["S02"][0]
    yakin = s02 - 0.1 <= t < M["drink"] + 1.6         # yakın plan: iksir
    if not yakin:
        F = dere_bg().copy()
        atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.16)
        (ax, ay, asc), t_is = avci_konum(t, AVCI_DERE)
        aa = 0.95 if t - t_is > 0.12 else 0.4
        hata_avcisi(F, t, ax, ay, asc, aa, tohum=3)
        sis(F, t)
        i = aktif(t, ["K01", "K03"])
        if t < s02:
            P = nefes_P(t, "korku", 5.0)
            ifade, ag = "korku", "titrek"
            agiz = konus(i, t, "fisilti", ag) if i else ag
        else:      # içti: dikleşir, kılıcı kavrar
            P = K3.karis(K3.poz("sok"), K3.poz("kilic_hazir", kilic=60), ease(ramp(t, C["K03"][0] + 0.8, C["K03"][0] + 1.6)))
            ifade, ag = "sok", "o"
            agiz = konus(i, t, "o", "dis") if i else "dis"
        kayra_su(F, t, P, ifade, agiz, (0.8, -0.2), x=KX + 20, ter=True)
        su_ust(F, t)
        dizi.kul(F, t, 11, 30)
        im = post(F, n)
        z = 1.0 + 0.08 * ease(ramp(t, h, s02)) if t < s02 else 1.04
        cx, cy = 560, 900
        if YAKIN_K01[0] <= t < YAKIN_K01[1]:      # kanca: ilk 10 sn'de sık kesme -> yüze yakın plan
            z, cx, cy = 1.6 + 0.05 * ramp(t, *YAKIN_K01), 470, 950
        im = kamera(im, z, cx, cy, *sarsinti(t, AVCI_DERE[1][0], 0.4, 18))
        if abs(t - AVCI_DERE[1][0]) < 0.25:
            im = glitch(im, int(t * 30), 1.2)
        im = vflas(im, t, SIFA, 0.35, 0.4, (120, 255, 200)) if t >= SIFA else im
        im = hasar_sayi(im, t, SIFA + 0.2, 560, 1000, "+49", (120, 255, 160), 80, "CAN")
        im = dusuk_can(im, t, 1 - ramp(t, SIFA, SIFA + 0.6))
        pl = panel("S03", t, 600, "◆  CAN YENİLENDİ  ◆", (("Can yenilendi.", 44, (225, 255, 235)),
                                                         ("Elli bölü elli.", 52, (120, 255, 160))), YESIL, 220)
        return dizi.geri_sar(ui(im, t, panel=pl), t, M["hook"])
    # yakın plan: elde iksir
    F = dere_bulanik().copy()
    atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.2)
    hata_avcisi(F, t, 820, 1230, 0.42, 0.55, tohum=3)
    i = aktif(t, ["K02"])
    ux, uy, us = 400, 2070, 2.0
    tut = dict(f_omuz=40, f_dirsek=110, el_f="yumruk")
    ic = dict(f_omuz=100, f_dirsek=150, el_f="yumruk", boyun=-14, bas=-16)
    if t < dr:
        P = nefes_P(t, "korku", 4.0, **tut)
        e_ic = 0.0
    else:
        e_ic = ease(ramp(t, dr, ICME)) * (1 - ease(ramp(t, SIFA - 0.1, SIFA + 0.3)))
        P = K3.karis(K3.poz("korku", **tut), K3.poz("korku", **ic), e_ic)
    ifade = "korku" if t < k02 else ("sakin" if t < dr else "kararli")
    agiz = konus(i, t, "fisilti", "titrek") if i else ("o" if ICME <= t < SIFA else "titrek")
    bak = (0.4, 0.6) if t < k02 + 0.6 else (0.7, 0.1)
    kapali = (k02 + 1.0 <= t < k02 + 1.9) or (ICME <= t < SIFA)
    kayra_ciz(F, ux, uy, us, P, ifade, agiz, bak, kapali, ter=True, ters=True, tt=t, ay=AY_DERE, zemin=False,
              karanlik=0.08)
    # iksir: envanterden ele belirir
    ex, ey = K3.nokta(ux, uy, us, P, "el_f", ters=True)
    gor = ease(ramp(t, s02 + 0.5, s02 + 0.9))
    dolu = 1 - ease(ramp(t, ICME, SIFA - 0.1))
    if gor > 0.05:
        aci_x, aci_y = ex + 10, ey - 70
        b5.iksir_ciz(F, aci_x, aci_y, 0.7 * gor, round(dolu * 10) / 10, gor, t)
    if s02 + 0.5 <= t < s02 + 1.2:      # envanter halkası
        ekle(F, isik_spr(90, (120, 255, 230), 1.5, 1.4), ex, ey - 70, 1 - ramp(t, s02 + 0.5, s02 + 1.2))
    b5.sifa_parcaciklari(F, t, SIFA, ux - 80, uy - 900, 2.2, 70)
    dizi.kul(F, t, 13, 30)
    im = post(F, n)
    z = 1.0 + 0.06 * ramp(t, s02, dr + 1.6)
    im = kamera(im, z, 520, 900)
    im = vflas(im, t, SIFA, 0.45, 0.5, (140, 255, 210))
    im = dusuk_can(im, t, 1 - ramp(t, SIFA, SIFA + 0.6))
    pl = panel("S02", t, 600, "◆  ENVANTER  ◆", (("Umay'ın iksiri.", 46, (225, 255, 250)),
                                               ("Son adet.", 50, (255, 200, 120))), (120, 230, 220), 220) or \
        panel("S03", t, 600, "◆  CAN YENİLENDİ  ◆", (("Can yenilendi.", 44, (225, 255, 235)),
                                                    ("Elli bölü elli.", 52, (120, 255, 160))), YESIL, 220)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 2) uyarı: Avcı ışınlanarak yaklaşır
AVCI_UYARI = [(M["warn"], 760, 1150, 0.5), (M["warn"] + 0.9, 690, 1210, 0.58),
              (C["K04"][0] - 0.2, 660, 1290, 0.68), (M["chase"] - 0.5, 600, 1360, 0.8)]


def s_uyari(t, n):
    F = dere_bg().copy()
    atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.16)
    (ax, ay, asc), t_is = avci_konum(t, AVCI_UYARI)
    hata_avcisi(F, t, ax, ay, asc, 0.4 if t - t_is < 0.1 else 0.97, tohum=3)
    sis(F, t)
    i = aktif(t, ["K04"])
    don = C["K04"][0] + C["K04"][1] - 0.1          # dönüp kaçar
    if t < don:
        P = nefes_P(t, "kilic_hazir", 4.0, kilic=60)
        if t > C["K04"][0]:
            P = K3.karis(P, K3.poz("sok"), ease(ramp(t, C["K04"][0], C["K04"][0] + 0.3)))
        agiz = konus(i, t, "bagir", "dis") if i else "dis"
        kayra_su(F, t, P, "sok" if t > C["K04"][0] else "korku", agiz, (0.9, -0.3), x=KX + 20, ter=True)
    else:
        e = ramp(t, don, M["chase"])
        P = K3.kosu((t - don) / 0.62)
        kayra_su(F, t, P, "korku", "bagir", (-0.8, 0), x=KX + 20 - 420 * e, ter=True, ters=False)
    su_ust(F, t)
    dizi.kul(F, t, 11, 30)
    im = post(F, n)
    z = 1.04 + 0.1 * ease(ramp(t, M["warn"], M["chase"]))
    dx, dy = sarsinti(t, t_is, 0.35, 24)
    im = kamera(im, z, 520, 900, dx, dy)
    if t - t_is < 0.18:
        im = glitch(im, int(t * 30), 1.4)
    pl = panel("S04", t, 600, "⚠  UYARI  ⚠", (("Bilinmeyen varlık yaklaşıyor.", 40, (255, 236, 236)),
                                             ("Kaç.", 66, (255, 80, 70))), KIRMIZI, 230)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 3) kovalamaca: kamera arkada
HIZ = 7.0      # koridorda koşu hızı (birim / sn)


DONUS_AN = C["S05"][0] + C["S05"][1] + 0.25      # çatala varış: ana yol devrik ağaçla kapalı, sağa dönülür
WHIP = (DONUS_AN - 0.16, DONUS_AN + 0.22)         # dönüşte hızlı yatay kamera savruluşu


def kiv_t(t):
    """Yolda hafif doğal kıvrım (dönüş artık gerçek çatalla yapılıyor)."""
    return 0.22 * math.sin((t - KOS) * 0.8)


def kovala_zemin(t, yol, kiv):
    """Çatala kadar: önde kapalı yol + sağa patika. Sonrası: yeni koridor. Arada savrulmalı geçiş."""
    def once(tt):
        return b5.koridor(tt, yol, kiv, catal=max(0.45, 1.0 + HIZ * (DONUS_AN - tt)))

    def sonra():
        return b5.koridor(t, yol + 13.0, kiv)
    if t < WHIP[0]:
        return once(t)
    if t >= WHIP[1]:
        return sonra()
    e = ease(ramp(t, *WHIP))
    A, B = once(min(t, DONUS_AN)), sonra()
    sh = int(e * W)
    F = np.empty_like(A)
    F[:, :W - sh] = A[:, sh:]
    F[:, W - sh:] = B[:, :sh]
    bl = int(10 + 120 * math.sin(math.pi * e))
    return ndimage.uniform_filter1d(F, bl, axis=1)


def yer_x(y):
    """Koridorda zemin genişliği (yol + kenarlar) -> yağmur sekmesi alanı."""
    k = max(0.0, y - b5.VY)
    return 540 - 1.9 * k, 540 + 1.9 * k


def s_kovala(t, n):
    tk = t - KOS
    yol = HIZ * tk
    kiv = kiv_t(t)
    F = kovala_zemin(t, yol, kiv)
    dizi.yagmur_seki(F, t, b5.VY + 25, H, 0.9 * ramp(t, KOS, KOS + 0.8), ufuk=b5.VY, xfn=yer_x, adet=170)
    # Avcı yol kenarında belirip kaybolur (ışınlanma)
    for t0, sx, sy, sc, sure in ((KOS + 1.2, 330, 1010, 0.22, 0.7), (EGIL - 0.6, 170, 1500, 0.72, 1.0),
                                 (KOS + 8.6, 380, 980, 0.2, 0.7)):
        if t0 <= t < t0 + sure:
            a = 0.95 if int((t - t0) * 20) % 4 else 0.3
            hata_avcisi(F, t, sx, sy, sc, a * (1 - ramp(t, t0 + sure - 0.2, t0 + sure)), tohum=5)
    # eğil: Avcı'nın kolu baş hizasından savrulur
    if EGIL - 0.35 <= t < EGIL + 0.3:
        e = ramp(t, EGIL - 0.35, EGIL + 0.3)
        avci_kol(F, 170, 1500, 0.72, lerp(300, 1150, e), lerp(1000, 920, e), 1.0, t)
    egil = ease(ramp(t, EGIL - 0.35, EGIL - 0.1)) * (1 - ease(ramp(t, EGIL + 0.25, EGIL + 0.6)))
    # dönüş: çatala yaklaşırken sağa kayar, savrulmada merkeze döner
    don = ease(ramp(t, DONUS_AN - 0.9, WHIP[0])) * (1 - ease(ramp(t, WHIP[0], WHIP[1] + 0.3)))
    kx = 540 + 30 * math.sin(tk * 2.1) - 60 * kiv + 150 * don
    b5.kayra_arka(F, t, kx, 1690, 0.74, tk / 0.62, "kos", egil)
    yagmur(F, t, 0.55 * ramp(t, KOS, KOS + 0.8))
    im = post(F, n)
    # kamera: koşu sallantısı + dönüşte yatış
    bob = 10 * math.sin(tk * 2 * math.pi / 0.31)
    im = kamera(im, 1.06, 540 + 30 * kiv + 60 * don, 1000 + bob, *sarsinti(t, EGIL, 0.4, 20))
    yat = -3.5 * kiv + 0.8 * math.sin(tk * 3) - 7.0 * math.sin(math.pi * ramp(t, WHIP[0] - 0.25, WHIP[1] + 0.15))
    if abs(yat) > 0.05:
        im = im.rotate(yat, resample=Image.BILINEAR, center=(540, 1100))
        im = kamera(im, 1.06, 540, 960)
    im = yildirim(im, t, YILDIRIM)
    im = yon_oku(im, t, C["S05"][0], C["S05"][0] + 1.8, "sag")
    im = yon_oku(im, t, C["S07"][0] + 0.1, M["jump"] + 0.3, "kuzey")
    im = vflas(im, t, EGIL, 0.25, 0.15)
    pl = panel("S05", t, 600, "◆  YÖN  ◆", (("Sağa dön.", 60, (210, 240, 255)),), MAVI, 170) or \
        panel("S06", t, 600, "⚠  TEHLİKE  ⚠", (("Eğil!", 72, (255, 90, 80)),), KIRMIZI, 170) or \
        panel("S07", t, 600, "◆  YÖN: KUZEY  ◆", (("Kuzeye koş.", 46, (210, 240, 255)),
                                                 ("Dereyi geç.", 46, (140, 220, 255))), MAVI, 220)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 3b) dere atlama (yandan takip)
KSY = 0.5


def s_atla(t, n):
    tj = t - M["jump"]
    # ağır çekim: dere üstünde zaman yavaşlar
    def yerel(u):
        a0, a1 = ATLA0 - M["jump"], ATLA1 - M["jump"]
        if u < a0:
            return u
        if u < a1:
            return a0 + (u - a0) * 0.35
        return a0 + (a1 - a0) * 0.35 + (u - a1)
    u = yerel(tj)
    kay = 1100 * u
    kxx = 380
    u0, u1 = yerel(ATLA0 - M["jump"]) - 0.12, yerel(ATLA1 - M["jump"]) + 0.05
    dx0 = kxx - 120 + 1100 * ((u0 + u1) / 2 - u)     # derenin sol kıyısı (ekran): atlayışın ortasında Kayra'nın altında
    F = b5.yan_akis(t, kay, 0.0, dere=(dx0, dx0 + 240))
    dizi.yagmur_seki(F, t, 1336, 1500, 0.9, ufuk=1000, adet=110)
    if u0 <= u < u1:
        e = (u - u0) / (u1 - u0)
        P = K3.karis(K3.kosu(0.25), K3.poz("kilic_kaldir", f_kalca=70, f_diz=90, b_kalca=-40, b_diz=30), 0.55)
        ky = 1340 - 514 * KSY - 170 * math.sin(math.pi * e)
    else:
        P = K3.kosu(u / 0.62)
        ky = 1340 - 514 * KSY
    kayra_ciz(F, kxx, ky, KSY, P, "kararli", "dis", (0.9, 0), ters=True, tt=t, karanlik=0.1, zemin=False,
              isik=(206, 130, 130), hiz=1100)
    yagmur(F, t, 0.55)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.002 * abs(math.sin(u * 20)), 540, 1000, 0, 6 * math.sin(u * 20))
    if u0 <= u < u1:
        im = flas(im, 0.08, (180, 220, 255))
    im = yildirim(im, t, YILDIRIM)
    # sonda Avcı önüne ışınlanır
    if t > M["catch"] - 0.25:
        im = glitch(im, int(t * 30), 1.5)
    return ui(im, t)


# ---------------------------------------------------------------- 4) açıklık: yakalanma, arayüz çöker, silinme
GY = 1600          # açıklıkta zemin (ayak) y
KS = 0.74
AX, AS = 760, 0.66


def kurt_saldiri(F, t):
    """Kızıl Diş: soldan fırlar, Avcı'yı ısırır, sonra Kayra'nın önünde durur."""
    if t < SALDIR - 0.5:
        return
    if t < SALDIR:
        e = ramp(t, SALDIR - 0.5, SALDIR)
        P = W3.poz("atil")
        x, y = lerp(-200, AX - 120, e), GY - 340 - 220 * math.sin(math.pi * e * 0.9)
    elif t < SALDIR + 0.6:
        P = W3.poz("isir")
        x, y = AX - 120 + 20 * math.sin(t * 50), GY - 330
    else:
        e = ease(ramp(t, SALDIR + 0.6, SALDIR + 1.4))
        P = W3.karis(W3.poz("isir"), W3.poz("hirla"), e)
        P["dy"] += 3 * math.sin(t * 7)
        x, y = lerp(AX - 120, 800, e), GY - 330
    kurt_ciz(F, x, y, 0.78, P, yara=True, tt=t, karanlik=0.05)
    kurt_goz(F, x, y, 0.78, P, False, 0.8, 22 * 0.78 / 0.72)


ACIK_YER = dict(ufuk=1150, xa=(90, 990), adet=130)


def s_yakala(t, n):
    F = aciklik_bg().copy()
    dizi.yagmur_seki(F, t, 1300, 1900, 0.85, **ACIK_YER)
    atmos.huzme(F, t, 720, 600, guc=0.14)
    # Avcı
    if t < SALDIR + 0.05:
        geldi = ramp(t, YAKALA, YAKALA + 0.2)
        ayy = GY + 6
        ax = AX - 120 * ease(ramp(t, KOR1 - 1.6, KOR1 - 0.4))
        hata_avcisi(F, t, ax, ayy, AS, 0.97 * geldi if int(t * 20) % 9 else 0.5, tohum=7)
        # el Kayra'nın yüzüne
        el_a = ease(ramp(t, SIL0 - 0.3, SIL0 + 0.2))
        if t >= COKUS - 0.6 and t < KOR0:
            el_a = max(el_a, 1.0)
        if el_a > 0 or t >= COKUS - 0.6:
            if t < KOR0:     # çöküşte kolunu uzatır, başın yanına
                hx, hy = lerp(ax - 80, 470, ease(ramp(t, COKUS - 0.6, COKUS))), lerp(GY - 500, 950, ease(ramp(t, COKUS - 0.6, COKUS)))
            else:
                hx, hy = 455, 930
            avci_kol(F, ax, ayy, AS, hx, hy, 1.0, t)
    else:     # dağılma
        e = ramp(t, SALDIR, SALDIR + 1.0)
        if e < 1:
            hata_avcisi(F, t, AX - 120, GY + 6, AS, (1 - e) * 0.9, tohum=7)
            b5.silinme(F, AX - 120 - 230, GY - 800, AX - 120 + 230, GY + 10, 1.0, t, 3)
    kurt_saldiri(F, t)
    sis(F, t, (120, 30, 40))
    # Kayra
    i = aktif(t, ["K06", "K07"])
    kx = 360
    ky = GY - 514 * KS
    if t < YAKALA + 0.5:            # kayarak durur
        e = ramp(t, YAKALA, YAKALA + 0.5)
        P = K3.karis(K3.kosu(0.3), K3.poz("sok"), ease(e))
        kx = lerp(260, 360, ease(e))
        ifade, ag = "sok", "bagir"
    elif t < SIL0:
        P = nefes_P(t, "kilic_hazir", 5.0, kilic=60) if t < COKUS else nefes_P(t, "korku", 5.0)
        ifade, ag = ("korku", "titrek")
    elif t < SALDIR:                # silinirken havaya kalkar, kollar sarkık
        e = ease(ramp(t, SIL0, SIL0 + 1.0))
        P = K3.poz("savrul", f_omuz=20, b_omuz=-20, f_dirsek=10, b_dirsek=10, govde=-8)
        ky -= 50 * e
        ifade, ag = "sok", "o"
    else:                           # düşer, diz çöker
        e = ease(ramp(t, SALDIR, SALDIR + 0.4))
        P = K3.karis(K3.poz("savrul"), K3.poz("diz"), e)
        ky = lerp(ky - 50, GY - 514 * KS + 40, e)
        ifade, ag = ("sok", "titrek")
    agiz = konus(i, t, "bagir" if i == "K06" else "fisilti", ag) if i else ag
    bak = (0.9, -0.2) if t < SALDIR + 0.4 else (0.9, 0.1)
    kayra_ciz(F, kx, ky, KS, P, ifade, agiz, bak, goz_kirp(t, 3) and ag == "titrek", ter=True, ters=True, tt=t,
              karanlik=0.1, isik=(206, 130, 130))
    oran = yuzde_t(t) / 100 if t < SALDIR else 0.0
    if oran > 0:
        b5.silinme(F, kx - 200, ky - 520 * KS - 80, kx + 220, GY + 10, oran * 1.1, t, 1)
    yagmur(F, t, 0.5)
    dizi.kul(F, t, 11, 26)
    im = post(F, n)
    z = 1.04 + 0.12 * ease(ramp(t, SIL0, YUZDE_AN + 0.5)) - 0.12 * ease(ramp(t, SALDIR, SALDIR + 1.0))
    dx, dy = sarsinti(t, YAKALA, 0.4, 20)
    dx2, dy2 = sarsinti(t, SALDIR, 0.6, 40)
    im = kamera(im, z, 520, 1100, dx + dx2, dy + dy2)
    im = yildirim(im, t, YILDIRIM)
    if t < YAKALA + 0.2:
        im = glitch(im, int(t * 30), 1.4)
    im = vflas(im, t, SALDIR, 0.7, 0.35, (255, 250, 255))
    # kör: sinyal kaybı
    kor = ramp(t, KOR0, KOR0 + 0.3) * (1 - ramp(t, KOR1 - 1.2, KOR1))
    if C["S09"][0] < t < KOR1 and int(t * 12) % 5 == 0:
        kor *= 0.4                 # bağlantı yeniden kuruluyor: görüntü yer yer geri gelir
    im = statik(im, t, kor)
    if 0 < yuzde_t(t) and t < SALDIR and int(t * 10) % 4 == 0:
        im = glitch(im, int(t * 10), 0.6)
    # paneller
    if t < C["S09"][0] - 0.1:
        pl = panel("S08", t, 600, "⚠  HATA  ⚠", (("Hata. Hata.", 54, (255, 120, 110)),
                                                ("Arayüz çöküyor.", 46, (255, 236, 236))), KIRMIZI, 220)
        if pl and int(t * 15) % 3 == 0:
            lay, a = pl
            pl = (lay.transform(lay.size, Image.AFFINE, (1, 0, random.Random(int(t * 15)).randint(-24, 24), 0, 1, 0)), a)
    elif t < SIL0:
        pl = panel("S09", t, 600, "◆  SİSTEM  ◆", (("Bağlantı...", 46, (210, 240, 255)),
                                                 ("yeniden kuruluyor.", 44, (210, 240, 255))), MAVI, 220)
    elif t < M["wolf"]:
        v = int(round(yuzde_t(t)))
        pl = ilerleme_panel(t, "S01", "⚠  UYARI  ⚠", "Oyuncu siliniyor.", v, 100, "%{}", MOR, M["wolf"] + 0.1)
    else:
        pl = panel("S10", t, 600, "◆  MÜTTEFİK  ◆", (("Kızıl Diş", 56, (255, 200, 180)),
                                                    ("savaşa katıldı.", 46, (120, 255, 160))), YESIL, 220)
    # arayüz çöküşü: HUD dağılır, kör anda tamamen yok; S09'da satır satır geri gelir
    if t < COKUS:
        g = 0.0
    elif t < KOR1 - 1.0:
        g = ramp(t, COKUS, COKUS + 0.8)
    else:
        g = 1 - ramp(t, KOR1 - 1.0, KOR1)
    if SIL0 <= t < SALDIR:
        g = max(g, 0.25 if int(t * 8) % 3 == 0 else 0.0)
    return ui_bozuk(im, t, g, pl)


# ---------------------------------------------------------------- 5) ehlileştirme
def s_ehli(t, n):
    F = aciklik_bg().copy()
    dizi.yagmur_seki(F, t, 1300, 1900, 0.8, **ACIK_YER)
    atmos.huzme(F, t, 720, 600, guc=0.16)
    tm, lv = M["tame"], GIT
    # kurt: yaralı, alçakta; koklar; sonra geri çekilip ormana gider
    wx, wy, wsc = 720, GY - 300, 0.8
    if t < C["K08"][0] + 1.4:
        P = W3.karis(W3.poz("hirla"), W3.poz("sinsi"), 0.6)
        P["dy"] += 4 * math.sin(t * 6)
        ters = False
    elif t < lv:
        e = ease(ramp(t, C["K08"][0] + 1.4, lv - 0.3))
        P = W3.karis(W3.poz("sinsi"), W3.poz("koklama"), e)
        wx -= 70 * e
        ters = False
    elif t < lv + 0.7:
        e = ease(ramp(t, lv, lv + 0.5))
        P = W3.karis(W3.poz("koklama"), W3.poz("geri_cekil"), e)
        wx = 650 + 60 * e
        ters = False
    else:
        P = W3.yuru((t - lv - 0.7) / 1.3)
        ters = True
        wx = lerp(710, 1350, ramp(t, lv + 0.7, lv + 4.5))
    kurt_ciz(F, wx, wy, wsc, P, yara=True, tt=t, ters=ters, karanlik=0.05)
    if not ters:
        kurt_goz(F, wx, wy, wsc, P, False, 0.55 + 0.15 * math.sin(t * 3), 22 * wsc / 0.72)
    kan_sicrat(F, t, tm - 0.2, wx - 40, wy + 60, yon=(0, 1), adet=10, tohum=5, yer=GY)
    sis(F, t, (120, 30, 40))
    i = aktif(t, ["K08", "K09"])
    uz = ease(ramp(t, C["K08"][0] - 0.2, C["K08"][0] + 1.0)) * (1 - ease(ramp(t, lv + 0.1, lv + 0.6)))
    P = K3.karis(K3.poz("diz"), K3.poz("diz", f_omuz=78, f_dirsek=14, el_f="acik_yukari"), uz)
    P["govde"] += 1.5 * math.sin(t * 2)
    if t > C["K09"][0] + 1.2:
        P = K3.karis(P, K3.poz("dinlen"), ease(ramp(t, C["K09"][0] + 1.2, M["skip"])))
    ky = GY - 514 * 0.8 + 40 * (1 - ramp(t, C["K09"][0] + 1.2, M["skip"]))
    ifade = "sakin" if t < lv else ("korku" if t < C["K09"][0] else "sakin")
    agiz = konus(i, t, "fisilti", "duz") if i else "duz"
    kayra_ciz(F, 330, ky, 0.8, P, ifade, agiz, (0.9, 0.0), goz_kirp(t, 5) and not i, ter=True, ters=True, tt=t,
              karanlik=0.08, isik=(206, 130, 130))
    yagmur(F, t, 0.45)
    dizi.kul(F, t, 13, 26)
    im = post(F, n)
    z = 1.08 + 0.04 * ramp(t, tm, lv) - 0.06 * ease(ramp(t, lv, lv + 2))
    im = kamera(im, z, 520, 1150, *sarsinti(t, lv, 0.3, 10))
    im = yildirim(im, t, YILDIRIM)
    pl = panel("S11", t, 600, "★  EHLİLEŞTİRME  ★", (("Ehlileştirme fırsatı.", 42, (255, 240, 210)),
                                                    ("Elini uzat.", 52, (255, 210, 90))), ALTIN, 220) or \
        ilerleme_panel(t, "S12", "✖  BAŞARISIZ  ✖", "Ehlileştirme başarısız.",
                       1 if t > C["S12"][0] + 3.4 else 0, 3, "İlerleme: {} / 3", ALTIN, None)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 6) zaman atlaması: Kızıl Ay biter
def s_atlama(t, n):
    beyaz = ease(ramp(t, AY0, AY1))
    F = aciklik_bg().copy()
    atmos.huzme(F, t, 720, 600, guc=0.14 * (1 - beyaz))
    dizi.yagmur_seki(F, t, 1300, 1900, 0.8, renk=(225, 225, 240), **ACIK_YER)
    # Kayra ağacın dibinde oturur, yağmur
    i = aktif(t, ["K10"])
    P = K3.poz("diz", govde=20, boyun=10, bas=12, f_omuz=30, f_dirsek=60)
    P["govde"] += 1.2 * math.sin(t * 1.8)
    son_k = C["K10"][0] - 0.3
    yakin = t >= son_k
    if not yakin:
        kayra_ciz(F, 400, GY - 514 * 0.72 + 50, 0.72, P, "sakin", "duz", (0.5, 0.5), True, ter=True, ters=True, tt=t,
                  karanlik=0.12, isik=(206, 130, 130))
    else:
        P = nefes_P(t, "dinlen", 1.6, bas=-6, boyun=-4)
        agiz = konus(i, t, "fisilti", "duz") if i else "duz"
        kayra_ciz(F, 460, 1940, 1.9, P, "sakin", agiz, (0.5, -0.6), goz_kirp(t, 6) and not i, ter=True, ters=True,
                  tt=t, karanlik=0.06, isik=(200, 160, 150), nefes=2.8)
    b5.gece_tonu(F, beyaz)
    b5.beyaz_ay(F, 720, 600, 118, beyaz)
    yagmur(F, t, 0.5 if not yakin else 0.4, (200, 205, 230))
    im = post(F, n)
    if not yakin:
        im = kamera(im, 1.0 + 0.05 * ramp(t, M["skip"], son_k), 540, 950)
    else:
        im = kamera(im, 1.02 + 0.04 * ramp(t, son_k, M["city"]), 480, 900)
    # zaman atlaması: hızlı akan bulut gölgesi + titreşim
    if ATLAMA0 <= t < ATLAMA1:
        k = math.sin(math.pi * ramp(t, ATLAMA0, ATLAMA1))
        im = flas(im, 0.12 * k * (0.5 + 0.5 * math.sin(t * 40)), (0, 0, 0))
    im = vflas(im, t, ATLAMA1, 0.5, 0.5, (255, 230, 170))
    im = vflas(im, t, AY1 - 0.2, 0.3, 0.6, (220, 230, 255))
    im = yildirim(im, t, YILDIRIM)
    pl = panel("S13", t, 820, "★  GÖREV TAMAMLANDI  ★", (("Hayatta kalma görevi tamamlandı.", 36, (255, 240, 210)),
                                                         ("Yirmi dört saat.", 52, (255, 210, 90))), ALTIN, 220) or \
        panel("S14", t, 820, "◆  KIZIL AY SONA ERDİ  ◆", (("Kızıl Ay sona erdi.", 44, (220, 230, 255)),
                                                        ("Yeni görev: Şehre dön.", 44, (255, 210, 90))), MAVI, 220)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 7) şehre dönüş (arkadan, yürüyerek)
def s_sehir(t, n):
    tc = t - M["city"]
    F = b5.koridor(t, 1.2 * tc + 40, 0.0, beyaz_k=1.0, acik=0.75)
    KG.ustune(F, b5.sehir_spr().copy())
    dizi.yagmur_seki(F, t, b5.VY + 25, H, 0.7, ufuk=b5.VY, xfn=yer_x, adet=130, renk=(215, 225, 245))
    b5.kayra_arka(F, t, 540, 1720, 0.7, tc / 1.1, "yuru", isik=(0.55, 0.6, 0.72), kenar=(0.8, 0.9, 1.2))
    yagmur(F, t, 0.35, (200, 205, 230))
    im = post(F, n)
    im = kamera(im, 1.1 - 0.08 * ease(ramp(t, M["city"], M["end"])), 540, 1000 - 60 * ramp(t, M["city"], M["end"]))
    im = flas(im, ramp(t, M["end"] - 0.5, M["end"]), (0, 0, 0))
    return ui(im, t, 1 - ramp(t, M["end"] - 0.6, M["end"]))


def s_bitis(t, n):
    return bitis_karti(t, n, M["end"], "Şehirde onu ne bekliyor?", None)


dizi.SAHNE[:] = [
    (0.0, M["once"], s_soguk),
    (M["hook"], M["warn"], s_iksir),
    (M["warn"], M["chase"], s_uyari),
    (M["chase"], M["jump"], s_kovala),
    (M["jump"], M["catch"], s_atla),
    (M["catch"], M["tame"], s_yakala),
    (M["tame"], M["skip"], s_ehli),
    (M["skip"], M["city"], s_atlama),
    (M["city"], M["end"], s_sehir),
    (M["end"], TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
