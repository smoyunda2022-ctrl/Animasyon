"""Bölüm 4 "Zayıf Nokta" görüntü: dere başında Kızıl Diş ile boss savaşı. Ortak motor: ../motor/dizi.py

python3 sahne.py still <t> ...   -> kontrol/b4_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B4.mp4 (ses: önce python3 ses_bolum.py)
python3 sahne.py kapak|fragman

Düzen: su yüzeyi y=1090 (B3 deresi). Kayra solda (x~330, bele kadar suda, sağa bakar: ters=True),
Kızıl Diş sağda (x~770, suda; burnu sola). Yüzler y 760-1000 arasında: altyazı bandının (y~1150) üstünde.
HUD v2: can zamanla (50 -> 12 -> 1), KANAMA çipi, Eld (0 -> 200), sağ üstte KIZIL AY sayacı; boss çubuğu.
"""
import functools
import importlib.util
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "motor"))
sys.path.insert(0, HERE)
import dizi
from dizi import (W, H, FPS, M, C, cl, ramp, ease, lerp, fade_in_out, sw, aktif, goz_kirp, konus, paste, ekle,
                  isik_spr, gozler_spr, post, kan_sicrat, kamera, sarsinti, flas, glitch, panel_lay, yaz, tk, ui,
                  kayra_ciz, kurt_ciz, kurt_goz, kurt_silueti, ay_yansimasi, bitis_karti, kalkan, kutuk_spr,
                  hata_avcisi, onceki_klip, KIRMIZI, MAVI, ALTIN, K3, W3)
import b3
import atmos
from b3 import FB, FM, fnt
from timeline import BOLUM, TOTAL

AY_DERE = (800, 640)
SU_Y = 1090
KX, KY = 330, 1290          # Kayra kökü (göğsüne kadar suda; yüz ~y 880)
WX, WY = 860, 1010          # Kızıl Diş (bacaklar suda, sırt ve baş üstte)
WS = 1.1                    # boss: Kayra'dan iri
KD = "Kızıl Diş"
B3_VIDEO = os.path.join(HERE, "..", "kayra3", "render", "KAYRA_B3.mp4")


def _b3_cues():
    sp = importlib.util.spec_from_file_location("tl3", os.path.join(HERE, "..", "kayra3", "timeline.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m.CUES


C3 = _b3_cues()

# ---------------------------------------------------------------- oyun durumu (HUD v2)
STRIKE = M["strike"] + 0.15           # kılıç yaraya değer
SWIPE_HIT = M["swipe"] + 0.55         # pençe Kayra'ya değer
HIT1 = M["hit1"] + 0.3                # ilk kesiş (3 hasar)
BITE = M["bite"] + 0.5                # ısırık kalkana çarpar
BREAK = M["shield_break"]


def can_t(t):
    if t < SWIPE_HIT:
        return 50
    if t < BREAK:
        return round(lerp(50, 12, ease(ramp(t, SWIPE_HIT, SWIPE_HIT + 0.5))))
    return round(lerp(12, 1, ease(ramp(t, BREAK, BREAK + 0.4))))


def eld_t(t):
    s = C["S12"][0]
    return int(round(lerp(0, 200, ramp(t, s + 0.4, s + 1.6))))


def durum_t(t):
    return ("KANAMA",) if SWIPE_HIT + 0.3 <= t < M["reward"] else ()


def saat_t(t):
    """Kızıl Ay sayacı: 02:58:40'tan gerçek zamanla iner; 'clock'ta 02:12:00'a atlar (Kayra bayılmış)."""
    s0 = 2 * 3600 + 58 * 60 + 40
    c = M["clock"]
    if t < c:
        return s0 - t
    return lerp(s0 - c, 2 * 3600 + 12 * 60, ease(ramp(t, c, c + 1.4)))


def boss_t(t):
    if t < C["S02"][0] + 0.6 or t >= M["flee"] + 1.0:
        return None
    a = ramp(t, C["S02"][0] + 0.6, C["S02"][0] + 1.0) * (1 - ramp(t, M["flee"] + 0.4, M["flee"] + 1.0))
    if t < HIT1:
        return (KD, 9, 900, 900, None, 0, a)
    if t < STRIKE:
        return (KD, 9, 897, 900, HIT1, 3, a)
    return (KD, 9, 842, 900, STRIKE, 55, a)


dizi.AYAR.update(bolum=BOLUM, seviye=2, can=(50, 50), sayac_ad="KIZIL AY", can_t=can_t, eld_t=eld_t,
                 durum_t=durum_t, saat_t=saat_t, boss_t=boss_t,
                 sinema=[(M["hook"], M["recap"]), (M["trap"], M["end"])],
                 rozet=(0.0, M["trap"] + 3.0),
                 tanitim=dict(kapak_t=BITE + 1.6, alt_baslik="ZAYIF NOKTA",
                              kanca=("Seviye 2'ye karşı Seviye 9.", "Tek bir can kaldı."),
                              fragman=[(0.0, M["recap"]),                                   # kurt suya iner + boss
                                       (M["swipe"], C["S06"][0] + C["S06"][1] + 0.3),       # pençe -> kalkan kırılır, can 1
                                       (M["taunt"], C["S07"][0] + C["S07"][1] + 0.4, "serbest")],  # kritik vuruş
                              fragman_yazi=("Seviye 2 vs Seviye 9", "Kalan can: 1"), yazi_sure=2.5))


# ---------------------------------------------------------------- yardımcılar
@functools.lru_cache(None)
def bg():
    return b3.dere_bg()


@functools.lru_cache(None)
def bg_bulanik():
    from scipy import ndimage
    t = ndimage.gaussian_filter(b3.dere_bg(), (9, 9, 0))
    t[..., :3] *= 0.75
    return t


@functools.lru_cache(None)
def su_spr():
    return dizi._kirp(b3.su_katmani(SU_Y), 0, 0)


def dere(t, guc=0.18):
    F = bg().copy()
    atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=guc)
    return F


def su_ust(F, t):
    paste(F, su_spr(), math.sin(t * 0.9) * 8, math.sin(t * 1.3) * 2)
    ay_yansimasi(F, t, AY_DERE[0])


def sis(F, t):
    atmos.sis(F, t, 980, 1200, (130, 32, 40), 0.28, 12, 4, 120)


def sicrama(im, t, t0, x, y=SU_Y, guc=1.0, tohum=5):
    """Su sıçraması (damla + halka), ekran koordinatında."""
    tt = t - t0
    if not 0 <= tt < 1.0:
        return im
    im = im.convert("RGBA")
    d = ImageDraw.Draw(im)
    r = random.Random(tohum)
    for _ in range(int(70 * guc)):
        a = r.uniform(-2.8, -0.35)
        v = r.uniform(300, 1100) * guc
        px = x + math.cos(a) * v * tt
        py = y + math.sin(a) * v * tt + 1400 * tt * tt
        rr = r.uniform(3, 11) * (1 - tt * 0.6)
        if py < y + 20:
            d.ellipse([px - rr, py - rr * 1.3, px + rr, py + rr * 1.3], fill=(255, 220, 220, int(220 * (1 - tt))))
    rw = 50 + 480 * tt * guc
    d.ellipse([x - rw, y - rw * 0.12, x + rw, y + rw * 0.12], outline=(255, 230, 230, int(190 * (1 - tt))), width=5)
    return im.convert("RGB")


def vflas(im, t, t0, guc, sure, renk=(255, 255, 255)):
    return flas(im, guc * (1 - ramp(t, t0, t0 + sure)), renk) if t >= t0 else im


def hasar_sayi(im, t, t0, x, y, metin, renk=(255, 255, 255), boyut=64, alt=None):
    """Yüzen hasar sayısı (RPG): fırlar, büyür, yukarı süzülüp söner."""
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
           stroke_width=5, stroke_fill=(30, 0, 0, int(255 * a)))
    if alt:
        d.text((x, yy + boyut * 0.85), alt, font=fnt(FB, int(boyut * 0.45)), fill=(255, 220, 120, int(255 * a)),
               anchor="mm", stroke_width=3, stroke_fill=(30, 0, 0, int(255 * a)))
    im.alpha_composite(lay)
    return im.convert("RGB")


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


@functools.lru_cache(None)
def eslestir(i, metin):
    """Panel satırındaki her kelimeyi repliğin söylenen kelimesine bağlar (yazı söylendiği anda belirir).
    Repliğin içinde bulunmayan gösterim kelimesi ("9", "+200") sıradaki söylenen kelimeye bağlanır."""
    from words import WORDS
    soz = [_norm(w[0]) for w in WORDS.get(i, [])]
    if not soz:
        return tuple((d, 0, 0) for d in metin.split())
    out, k = [], 0
    for d in metin.split():
        n = _norm(d)
        j = next((j for j in range(len(soz)) if soz[j] == n and j >= min(k, len(soz) - 1)), None)
        if j is None:
            j = next((j for j in range(len(soz)) if soz[j] == n), None)
        if j is None:     # söylenmeyen gösterim kelimesi: bir sonraki eşleşen kelimeden hemen önceki söze bağla
            ds = metin.split()
            sonra = [next((q for q in range(len(soz)) if soz[q] == _norm(x)), None) for x in ds[ds.index(d) + 1:]]
            sonra = [q for q in sonra if q is not None]
            j = max(k, sonra[0] - 1) if sonra else min(k, len(soz) - 1)
            j = min(j, len(soz) - 1)
        out.append((d, j, j))
        k = j + 1
    return tuple(out)


def panel(i, t, y, baslik, satirlar, renk, h=None, son=None):
    """Konuşma süresince panel. satirlar: [(metin_ya_da_tokenlar, boyut, renk)]"""
    s, d = C[i]
    pa = fade_in_out(t, s, (son or s + d + 0.4), 0.15)
    if pa <= 0:
        return None
    if boss_t(t) is not None:          # boss çubuğu (y 476-538) açık: panel altına iner
        hh = h or 220
        y = max(y, 556 + hh // 2)
    sat = tuple((yaz(i, t, eslestir(i, m if isinstance(m, str) else " ".join(x for x, _, _ in m))), b, r)
                for m, b, r in satirlar)
    return panel_lay(y, baslik, sat, renk, h), pa


def kayra_su(F, t, P, ifade, agiz, bak=(0.8, -0.1), x=KX, y=KY, s=1.0, **kw):
    kayra_ciz(F, x, y + math.sin(t * 1.6) * 4, s, P, ifade, agiz, bak, goz_kirp(t, 4) and agiz in ("duz", "titrek"),
              ters=True, tt=t, ay=AY_DERE, zemin=False, karanlik=0.12, isik=(206, 120, 110), **kw)


def kd(F, t, P, x=WX, y=WY, s=WS, goz=0.8, **kw):
    kurt_ciz(F, x, y, s, P, yara=True, ay=AY_DERE, tt=t, **kw)
    if not kw.get("ters"):
        kurt_goz(F, x, y, s, P, False, goz + 0.2 * math.sin(t * 6), 22 * s / 0.72)


def nefes_P(t, ad, **ek):
    nef = math.sin(t * 2.2)
    P = K3.poz(ad, **ek)
    P["govde"] += nef
    return P


# ---------------------------------------------------------------- 1) kanca: Kızıl Diş suya iner
def s_kanca(t, n):
    tg, t = t, t - M["hook"]      # animasyon yerel zamanla, arayüz genel zamanla
    F = dere(tg)
    iniş = 1.1
    if t < iniş:          # kıyıdan suya sıçrar
        e = ease(ramp(t, 0.0, iniş))
        x, y, s = lerp(820, WX + 40, e), lerp(712, WY, e) - 200 * math.sin(math.pi * e), lerp(0.72, WS, e)
        P = W3.karis(W3.poz("atil"), W3.poz("hirla"), ramp(t, 0.7, iniş))
    else:
        x, y, s = WX + 40 - 40 * ease(ramp(t, iniş, 3.0)), WY, WS
        P = W3.karis(W3.poz("hirla"), W3.yuru((t - iniş) / 1.4, True), 0.5)
        P["dy"] += 6 * math.sin(t * 3)
    kd(F, t, P, x, y, s)
    sis(F, t)
    nef = math.sin(t * 2.0)
    kayra_su(F, t, K3.poz("korku", govde=6 + nef), "korku", "titrek")
    su_ust(F, t)
    dizi.kul(F, t, 11, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, iniş, 0.5, 26)
    im = kamera(im, 1.0 + 0.05 * ease(ramp(tg, M["hook"] + 1.2, M["recap"])), 560, 900, dx, dy)
    im = sicrama(im, t, iniş, 800, guc=1.3)
    pl = panel("S01", tg, 600, "⚠  BOSS SAVAŞI  ⚠", (("Uyarı. Boss savaşı başladı.", 46, (255, 236, 236)),),
               KIRMIZI, 180, C["S01"][0] + C["S01"][1] + 0.1) or \
        panel("S02", tg, 620, "⚠  BOSS  ⚠", (("Kızıl Diş", 58, (255, 210, 200)), ("Seviye 9", 40, (255, 150, 140))),
              KIRMIZI, 240)
    return ui(im, tg, panel=pl)


# ---------------------------------------------------------------- 0) soğuk açılış: kalkan kırılır, KALAN CAN: 1
def s_soguk(t, n):
    return dizi.soguk_acilis(t, n, s_isirik, BREAK - 0.35, BREAK + 0.25, M["once"], "KALAN CAN: 1",
                             "ÖLÜM KALICIDIR.", can=(12, 1, 50))


def s_once(t, n):
    return dizi.once_karti(t, M["once"], M["hook"])


# ---------------------------------------------------------------- 2) önceki bölümde (B3 görüntüsü)
RECAP_KAYNAK = [("R_S08", "S08"), ("R_K15", "K15")]


def s_onceki(t, n):
    src = None
    for r, b in RECAP_KAYNAK:
        s, d = C[r]
        if t < s + d + 0.3:
            src = C3[b][0] + (t - s)
            break
    if src is None:
        r, b = RECAP_KAYNAK[-1]
        src = C3[b][0] + (t - C[r][0])
    fr = onceki_klip(B3_VIDEO, max(0.0, src))
    im = Image.fromarray((np.clip(fr, 0, 1) * 255).astype(np.uint8))
    g = im.convert("L").convert("RGB")
    im = Image.blend(im, Image.blend(g, Image.new("RGB", (W, H), (120, 60, 50)), 0.25), 0.55)
    im = im.convert("RGBA")
    d = ImageDraw.Draw(im)
    a = int(255 * fade_in_out(t, M["recap"], M["trap"], 0.25))
    d.rounded_rectangle([65, 372, 520, 440], 14, fill=(10, 8, 14, int(a * 0.8)), outline=(226, 190, 110, a), width=2)
    d.text((292, 406), "ÖNCEKİ BÖLÜMDE", font=fnt(FB, 34), fill=(245, 240, 230, a), anchor="mm")
    dizi.rozet(im, t)
    im = im.convert("RGB")
    im = flas(im, 1 - ramp(t, M["recap"], M["recap"] + 0.2))
    im = flas(im, ramp(t, M["trap"] - 0.25, M["trap"]), (0, 0, 0))
    # kaynak videoda HUD/altyazı/filigran zaten var: yalnız bizim filigranı koymayız (aynı yerde)
    return im


# ---------------------------------------------------------------- 3) kapana kısıldı + ilk kesiş
def kayra_kesis(t, t0):
    """t0'da bıçak değer: hazır -> kaldır -> kes -> toparlan (B3 koreografisi)."""
    if t < t0 - 0.55:
        return K3.poz("kilic_hazir")
    if t < t0 - 0.15:
        return K3.karis(K3.poz("kilic_hazir"), K3.poz("kilic_kaldir"), ease(ramp(t, t0 - 0.55, t0 - 0.15)))
    if t < t0 + 0.05:
        return K3.karis(K3.poz("kilic_kaldir"), K3.poz("kilic"), ease(ramp(t, t0 - 0.15, t0 + 0.05)))
    return K3.karis(K3.poz("kilic"), K3.poz("kilic_hazir"), ease(ramp(t, t0 + 0.4, t0 + 1.2)))


def s_tuzak(t, n):
    F = dere(t)
    yak = M["hit1"] - 0.6
    x = lerp(WX + 60, WX - 60, ease(ramp(t, M["trap"], yak + 0.3)))
    if t < HIT1:
        P = W3.karis(W3.yuru((t - M["trap"]) / 1.4, True), W3.poz("hirla"), ramp(t, yak - 0.4, yak))
    else:     # kesiş: kurt yerinden bile oynamaz, başını silker
        P = W3.poz("hirla", bas=16 + 10 * math.sin((t - HIT1) * 20) * (1 - ramp(t, HIT1, HIT1 + 0.6)))
    kd(F, t, P, x)
    sis(F, t)
    i = aktif(t, ["K01", "K02", "K03"])
    if t < C["K02"][0]:
        P = nefes_P(t, "korku")
        ifade, ag = "korku", "titrek"
    elif t < HIT1 - 0.6:
        P = K3.karis(K3.poz("korku"), K3.poz("kilic_hazir"), ease(ramp(t, C["K02"][0], C["K02"][0] + 0.6)))
        ifade, ag = "kararli", "dis"
    else:
        P = kayra_kesis(t, HIT1)
        ifade, ag = ("kararli", "dis") if t < C["K03"][0] else ("sok", "titrek")
    agiz = konus(i, t, "bagir" if i == "K02" else ("fisilti" if i == "K03" else "o"), ag) if i else ag
    kx = lerp(KX, KX + 170, ease(ramp(t, HIT1 - 0.5, HIT1))) - 150 * ease(ramp(t, HIT1 + 0.3, HIT1 + 1.2))
    kayra_su(F, t, P, ifade, agiz, x=kx)
    su_ust(F, t)
    if HIT1 <= t < HIT1 + 0.25:   # bıçak kalın postta kayar: kıvılcım, kan yok
        ekle(F, isik_spr(50, (255, 230, 180), 1.2, 1.4), x - 40, 1010, 0.7 * (1 - ramp(t, HIT1, HIT1 + 0.25)))
    dizi.kul(F, t, 11, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, HIT1, 0.25, 10)
    z = 1.02 + 0.08 * ease(ramp(t, M["trap"], C["K02"][0]))
    im = kamera(im, z, 560, 920, dx, dy)
    im = hasar_sayi(im, t, HIT1, 760, 860, "3", (255, 255, 255), 64)
    pl = panel("S03", t, 600, "◆  SİSTEM  ◆", (("Üç hasar.", 50, (235, 245, 255)),), MAVI, 170)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 4) pençe: savrulma + kanama
def s_pence(t, n):
    F = dere(t)
    hz = SWIPE_HIT
    if t < hz - 0.35:
        P = W3.karis(W3.poz("hirla"), W3.poz("pence_hazir"), ease(ramp(t, M["swipe"], hz - 0.35)))
    elif t < hz + 0.1:
        P = W3.karis(W3.poz("pence_hazir"), W3.poz("pence"), ease(ramp(t, hz - 0.35, hz + 0.1)))
    else:
        P = W3.karis(W3.poz("pence"), W3.poz("hirla"), ease(ramp(t, hz + 0.3, hz + 1.2)))
    kd(F, t, P, WX - 60)
    sis(F, t)
    i = aktif(t, ["K04"])
    yere = hz + 0.75       # suya düşüş
    kalk = C["K04"][0] + 0.6
    if t < hz:
        P, x, y = kayra_kesis(t, hz + 2), KX, KY
        ifade, ag = "korku", "titrek"
    elif t < yere:
        e = ramp(t, hz, yere)
        P = K3.poz("savrul")
        x, y = lerp(KX, KX - 150, e), KY - 220 * math.sin(math.pi * e) + 120 * e
        ifade, ag = "sok", "bagir"
    else:
        e = ease(ramp(t, kalk, kalk + 1.6))
        P = K3.karis(K3.poz("diz", dy=70), K3.poz("kilic_hazir", kilic=60), e)
        P["govde"] += 6 * math.sin(t * 7) * (1 - e)         # titreyerek
        x, y = KX - 150 + 60 * e, lerp(KY + 30, KY, e)
        ifade, ag = "korku", "dis"
    P["kilic_kan"] = 0
    agiz = konus(i, t, "bagir", ag) if i else ag
    kayra_su(F, t, P, ifade, agiz, x=x, y=y, ter=True)
    if t >= hz:
        kan_sicrat(F, t, hz, KX + 40, 860, yon=(-1, -0.5), adet=60, tohum=11, yer=SU_Y + 10)
    su_ust(F, t)
    dizi.kul(F, t, 11, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, hz, 0.5, 30)
    im = kamera(im, 1.06, 520, 920, dx, dy)
    im = sicrama(im, t, yere, KX - 150 + 30, guc=1.0, tohum=8)
    im = vflas(im, t, hz, 0.35, 0.2, (255, 40, 30))
    im = hasar_sayi(im, t, hz + 0.05, 200, 860, "-38", (255, 80, 70), 72)
    pl = panel("S04", t, 600, "⚠  AĞIR HASAR  ⚠", (("Ağır hasar alındı.", 46, (255, 236, 236)),
                                                    ([("Durum:", 3, 3), ("Kanama.", 4, 4)], 40, (255, 110, 100))),
               KIRMIZI, 220)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 5) ısırık + kolye kalkanı
def s_isirik(t, n):
    F = dere(t)
    hz, kir = BITE, BREAK
    if t < hz - 0.3:
        P = W3.karis(W3.poz("hirla"), W3.poz("sinsi"), ease(ramp(t, M["bite"], hz - 0.3)))
        x = WX - 60
    elif t < kir:     # ısırır, kalkana çarpar ve dişlerini kalkana gömer
        e = ease(ramp(t, hz - 0.3, hz))
        P = W3.karis(W3.poz("sinsi"), W3.poz("isir"), e)
        x = lerp(WX - 60, KX + 330, e) + 6 * math.sin(t * 40) * ramp(t, hz, kir)
    else:             # kalkan kırılınca geri sekip yeniden hırlar
        e = ease(ramp(t, kir, kir + 0.6))
        P = W3.karis(W3.poz("isir"), W3.poz("hirla"), e)
        x = lerp(KX + 330, WX - 20, e)
    kd(F, t, P, x)
    sis(F, t)
    i = aktif(t, ["K05"])
    P = K3.poz("diz", f_omuz=70, f_dirsek=110, el_f="acik_yukari", dy=90)
    if t > kir:
        P = K3.karis(P, K3.poz("kilic_hazir", kilic=60, dy=60), ease(ramp(t, kir + 1.0, kir + 2.2)))
    ifade = "korku" if t < kir + 1.0 else "sok"
    agiz = konus(i, t, "fisilti", "titrek") if i else ("bagir" if hz - 0.3 < t < hz + 0.6 else "titrek")
    kayra_su(F, t, P, ifade, agiz, x=KX - 60, ter=True)
    # kolye: göğüste parlar, sonra kalkan
    if hz - 0.4 < t < kir + 0.3:
        ekle(F, isik_spr(40, (140, 230, 255), 1.4, 1.4), KX - 40, 930, ramp(t, hz - 0.4, hz))
    kalkan(F, t, hz, kir, KX - 40, 900, 270)
    su_ust(F, t)
    dizi.kul(F, t, 11, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, hz, 0.4, 20)
    dx2, dy2 = sarsinti(t, kir, 0.6, 34)
    im = kamera(im, 1.06 + 0.04 * ease(ramp(t, hz, kir)), 480, 900, dx + dx2, dy + dy2)
    if kir <= t < kir + 0.5:
        im = glitch(im, int(t * 30), 1.4 * (1 - ramp(t, kir, kir + 0.5)))
    im = vflas(im, t, kir, 0.5, 0.25, (180, 240, 255))
    im = hasar_sayi(im, t, kir + 0.05, 160, 860, "-11", (255, 80, 70), 72)
    pl = panel("S05", t, 600, "◆  EŞYA ETKİNLEŞTİ  ◆", (("Umay'ın kolyesi etkinleşti.", 42, (225, 245, 255)),
                                                      ([("Koruma", 4, 4), ("kalkanı.", 5, 5)], 46, (140, 230, 255))),
               MAVI, 220, BREAK - 0.05)
    if pl is None:
        s6 = panel("S06", t, 610, "⚠  KALKAN KIRILDI  ⚠", (
            ([("Gizleme", 2, 2), ("devre", 3, 3), ("dışı.", 4, 4)], 42, (255, 236, 236)),
            ([("Kalan", 5, 5), ("can:", 6, 6), ("bir.", 7, 7)], 52, (255, 90, 80))), KIRMIZI, 240)
        if s6:
            lay, a = s6
            if int(t * 15) % 4 == 0:      # bozuk sinyal: panel kayar
                lay = lay.transform(lay.size, Image.AFFINE, (1, 0, random.Random(int(t * 15)).randint(-14, 14), 0, 1, 0))
            pl = (lay, a)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 6) düşün: zayıf nokta
def s_dusun(t, n):
    k7 = C["K07"][0]
    if t < k7 - 0.1:        # yakın plan Kayra, arka plan bulanık, kurt hareketsiz siluet
        F = bg_bulanik().copy()
        atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.22)
        kurt_silueti(F, 860, 980, 0.8, W3.poz("hirla"), a=0.6)
        i = aktif(t, ["K06"])
        P = nefes_P(t, "kilic_hazir", kilic=60)
        agiz = konus(i, t, "fisilti", "dis") if i else "dis"
        bak = sw(t, [(M["think"], (0.8, -0.1)), (M["think"] + 1.2, (0.3, 0.4)), (k7 - 1.4, (0.9, -0.2))])
        kayra_ciz(F, 470, 1900, 2.0, P, "kararli", agiz, bak, goz_kirp(t, 2) and agiz == "dis", ter=True, ters=True,
                  tt=t, ay=AY_DERE, zemin=False, karanlik=0.08)
        dizi.kul(F, t, 13, 30)
        im = post(F, n)
        im = kamera(im, 1.0 + 0.05 * ramp(t, M["think"], k7), 470, 800)
        return ui(im, t)
    # Kızıl Diş'in yüzü: sol gözdeki yara işaretlenir
    F = bg_bulanik().copy()
    atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.25)
    s = 2.3
    P = W3.poz("hirla", bas=12)
    P["dy"] += math.sin(t * 1.6) * 4
    g0x, g0y = W3.goz_konumu(0, 0, s, P)
    ox, oy = 560 - g0x, 880 - g0y
    kurt_ciz(F, ox, oy, s, P, yara=True, ay=(300, 300), golge=(24, 16, 20, 0.5), zemin=False, tt=t)
    ekle(F, isik_spr(70, (255, 60, 40), 1.0, 1.6), 560, 880, 0.8 + 0.3 * math.sin(t * 4))
    atmos.sis(F, t, 1200, 1900, (120, 28, 36), 0.35, 20, 5, 90)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.1 * ease(ramp(t, k7, M["taunt"])), 560, 880)
    # hedef işareti: dönen köşeli halka
    a = fade_in_out(t, k7 + 0.4, M["taunt"] - 0.1, 0.2)
    if a > 0:
        im = im.convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        r = 120 - 30 * ease(ramp(t, k7 + 0.4, k7 + 0.9))
        don = (t - k7) * 60
        for q in range(4):
            a0 = don + q * 90
            d.arc([560 - r, 880 - r, 560 + r, 880 + r], a0, a0 + 50, fill=(255, 210, 80, int(255 * a)), width=6)
        d.text((560, 880 + r + 44), "ZAYIF NOKTA?", font=fnt(FB, 40), fill=(255, 210, 80, int(255 * a)), anchor="mm",
               stroke_width=3, stroke_fill=(40, 10, 0, int(255 * a)))
        im.alpha_composite(lay)
        im = im.convert("RGB")
    return ui(im, t)


# ---------------------------------------------------------------- 7) tuzak: devrik gövde + kritik vuruş
LOG_X, LOG_Y = 470, 1560     # ön planda dereye devrilmiş gövde (suyun üstünde, kameraya yakın)
LOG_UST = LOG_Y - 60         # gövdenin üst yüzü (Kayra'nın bastığı yer)
KS_LOG = 0.8


def kutuk(F):
    paste(F, kutuk_spr(), LOG_X, LOG_Y)


def s_vurus(t, n):
    F = dere(t)
    ch, st = M["charge"], STRIKE
    dus = st + 0.45            # Kayra vuruştan sonra suya düşer
    # kurt: hırlar -> hücum eder -> vuruşta başı yana savrulur
    if t < ch:
        P = W3.poz("hirla"); x = 1000
    elif t < st:
        e = ramp(t, ch, st)
        P = W3.dortnala((t - ch) / 0.44); x = lerp(1000, 900, e)
    else:
        e = ease(ramp(t, st, st + 0.5))
        P = W3.karis(W3.poz("atil"), W3.poz("geri_cekil", boyun=-30, bas=-30), e)
        x = 900 + 60 * e
    kd(F, t, P, x, goz=0.4 if t > st else 0.8)
    gx, gy = W3.goz_konumu(900, WY, WS, W3.poz("atil"))
    sis(F, t)
    i = aktif(t, ["K08", "K09"])
    yer = LOG_UST - 514 * KS_LOG          # gövdede dururken kök y
    if t < ch:                 # gövdenin üstünde: bağırır
        P = nefes_P(t, "kilic_hazir", kilic=60)
        kx, ky, ks, suda = 300, yer, KS_LOG, False
        ifade, ag = "kararli", "bagir"
    elif t < st:               # sıçrar: kılıç başın üstünde
        e = ramp(t, ch, st)
        P = K3.karis(K3.poz("kilic_kaldir"), K3.poz("kilic_kaldir", f_kalca=60, f_diz=80, b_kalca=30, b_diz=90), e)
        kx, ky, ks = lerp(300, 520, e), lerp(yer, 1190, e) - 70 * math.sin(math.pi * e), KS_LOG
        suda = False
        ifade, ag = "kararli", "bagir"
    elif t < dus:              # yaraya iner
        e = ease(ramp(t, st - 0.05, st + 0.1))
        P = K3.karis(K3.poz("kilic_kaldir"), K3.poz("kilic"), e)
        P["kilic_kan"] = ramp(t, st, st + 0.1)
        kx, ky, ks, suda = 520, lerp(1190, 1260, ramp(t, st, dus)), KS_LOG, False
        ifade, ag = "kararli", "dis"
    else:                      # suda, nefes nefese
        P = nefes_P(t, "kilic_bak")
        P["kilic_kan"] = 1
        kx, ky, ks, suda = 520, lerp(1180, KY, ease(ramp(t, dus, dus + 0.5))), 1.0, True
        ifade, ag = ("kararli", "dis") if t < C["K09"][0] else ("sok", "titrek")
    agiz = konus(i, t, "bagir" if i == "K08" else "fisilti", ag) if i else ag
    ciz = lambda: kayra_ciz(F, kx, ky, ks, P, ifade, agiz, (0.8, -0.1), goz_kirp(t, 7) and agiz in ("dis", "titrek"),
                            ters=True, tt=t, ay=AY_DERE, zemin=False, karanlik=0.1, isik=(206, 120, 110))
    if suda:
        ciz()
    if t >= st:
        kan_sicrat(F, t, st, gx, gy, yon=(0.6, -1), adet=80, tohum=21, yer=SU_Y + 10)
    su_ust(F, t)
    kutuk(F)
    if not suda:
        ciz()
    dizi.kul(F, t, 11, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, st, 0.6, 36)
    z = 1.0 + 0.1 * ease(ramp(t, ch, st)) - 0.1 * ease(ramp(t, st + 0.6, st + 1.6))
    im = kamera(im, z, 560, 980, dx, dy)
    im = sicrama(im, t, dus, kx, guc=1.0, tohum=4)
    im = vflas(im, t, st, 0.4, 0.18, (255, 240, 220))
    im = hasar_sayi(im, t, st + 0.05, 840, 960, "55", (255, 200, 60), 110, "KRİTİK x5")
    pl = panel("S07", t, 600, "★  ZAYIF NOKTA  ★", (
        ([("Kritik", 2, 2), ("vuruş,", 3, 3), ("beş", 4, 4), ("kat.", 5, 5)], 44, (255, 236, 200)),
        ([("Elli", 6, 6), ("beş", 7, 7), ("hasar.", 8, 8)], 52, (255, 200, 80))), ALTIN, 230) or \
        panel("S08", t, 610, "◆  EŞYA DÜŞTÜ  ◆", (
            ([("Kızıl", 2, 2), ("Diş'in", 3, 3)], 44, (255, 236, 220)),
            ([("kırık", 4, 4), ("dişi", 5, 5)], 50, (255, 170, 120))), (200, 150, 255), 230)
    # düşen diş: suyun üstünde parlar
    if t > C["S08"][0] - 0.3:
        im = im.convert("RGBA")
        d = ImageDraw.Draw(im)
        a = int(255 * ramp(t, C["S08"][0] - 0.3, C["S08"][0]))
        gx, gy = 640, SU_Y - 4 + 4 * math.sin(t * 3)
        d.ellipse([gx - 30, gy - 40, gx + 30, gy + 10], fill=(255, 230, 160, a // 5))
        d.polygon([(gx - 10, gy), (gx + 10, gy), (gx + 2, gy - 34)], fill=(240, 230, 210, a), outline=(80, 40, 30, a))
        im = im.convert("RGB")
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 8) öfke -> sürü kaçar -> bilinmeyen varlık
def s_kacis(t, n):
    F = dere(t)
    rg, fl = M["rage"], M["flee"]
    if t < fl:
        P = W3.karis(W3.poz("geri_cekil"), W3.poz("uluma"), ease(ramp(t, rg, rg + 0.6)))
        x, ters = 720, False
    elif t < fl + 2.0:
        P = W3.karis(W3.poz("hirla"), W3.poz("geri_cekil", boyun=-40, bas=-40), ease(ramp(t, fl, fl + 0.8)))
        x, ters = 720, False
    else:
        P, ters = W3.dortnala((t - fl) / 0.44), True
        x = lerp(720, 1500, ramp(t, fl + 2.0, fl + 4.0))
    kd(F, t, P, x, WY + 10, 0.9, ters=ters)
    # sürünün gözleri karanlıkta söner, siluetler kaçar
    for k, (gx, gy) in enumerate(((180, 990), (380, 1010), (620, 1000), (900, 1015))):
        a = 1 - ramp(t, fl + 0.2 * k, fl + 0.2 * k + 0.3)
        ekle(F, gozler_spr(((gx, gy, 0.6, 1),), guc=0.6), 0, 0, a)
    for k in range(4):
        e = ramp(t, fl + 0.3 + 0.15 * k, fl + 1.8 + 0.15 * k)
        if 0 < e < 1:
            kurt_silueti(F, lerp(200 + 200 * k, 1400, e), 990 + 10 * k, 0.45, W3.dortnala(t / 0.42 + k * 0.3),
                         ters=True, a=0.6)
    sis(F, t)
    i = aktif(t, ["K10"])
    P = nefes_P(t, "kilic_bak")
    P["kilic_kan"] = 1
    agiz = konus(i, t, "fisilti", "titrek") if i else "titrek"
    bak = sw(t, [(rg, (0.8, -0.1)), (fl + 0.5, (0.9, -0.4)), (C["S09"][0], (-0.6, -0.3))])
    kayra_su(F, t, P, "sok", agiz, bak, x=420, y=KY)
    su_ust(F, t)
    kutuk(F)
    dizi.kul(F, t, 11, 30)
    im = post(F, n)
    im = kamera(im, 1.03, 560, 900, *sarsinti(t, rg, 0.8, 14))
    s9 = C["S09"][0]
    if s9 <= t < s9 + 0.4 or (C["S10"][0] <= t < C["S10"][0] + C["S10"][1] and int(t * 10) % 3 == 0):
        im = glitch(im, int(t * 30), 0.8)
    pl = panel("S09", t, 600, "⚠  UYARI  ⚠", (("Bölgeye bilinmeyen", 44, (255, 236, 236)),
                                              ([("bir", 4, 4), ("varlık", 5, 5), ("girdi.", 6, 6)], 44, (255, 236, 236))),
               KIRMIZI, 220, C["S10"][0] - 0.05)
    if pl is None:
        s10 = panel("S10", t, 600, "?  ? ? ?  ?", (("Seviye:", 44, (230, 230, 230)),
                                                  ([("veri", 1, 1), ("yok.", 2, 2)], 56, (255, 255, 255))),
                    (200, 200, 210), 220)
        pl = s10
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 9) ödül
def s_odul(t, n):
    F = bg_bulanik().copy()
    atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.22)
    su_ust(F, t)
    kutuk(F)
    i = aktif(t, ["K11"])
    P = K3.poz("diz_kilic")
    P["govde"] += 2 * math.sin(t * 2.0)
    P["kilic_kan"] = 1
    k11 = C["K11"][0]
    ifade = "sakin" if t > k11 else "kararli"
    agiz = konus(i, t, "o", "duz") if i else "duz"
    kayra_ciz(F, 520, LOG_UST - 514 * 1.0, 1.0, P, ifade, agiz, (0.2, 0.5) if t < k11 else (0.6, 0.2),
              goz_kirp(t, 3) and not i, ter=True, ters=True, tt=t, ay=AY_DERE, zemin=False, karanlik=0.08, nefes=2.6)
    dizi.kul(F, t, 13, 30)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.04 * ramp(t, M["reward"], M["shadow"]), 540, 1000)
    pl = panel("S11", t, 620, "★  GİZLİ BAŞARIM  ★", (
        ([("Seviye", 3, 3), ("dokuza", 4, 4), ("karşı", 5, 5)], 44, (255, 240, 210)),
        ([("hayatta", 6, 6), ("kal.", 7, 7)], 52, (255, 200, 80))), ALTIN, 240) or \
        panel("S12", t, 620, "★  ÖDÜL  ★", (
            ([("+200", 1, 2), ("Eld", 2, 2)], 60, (255, 210, 90)),
            ([("Unvan:", 3, 3), ("Kurdun", 4, 4), ("Hatırladığı", 5, 5)], 40, (255, 240, 220))), ALTIN, 250)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 10) siluet + sayaç
def s_siluet(t, n):
    F = dere(t, 0.14)
    sh, ck = M["shadow"], M["clock"]
    a = ramp(t, sh + 0.2, sh + 1.6) * (1 - ramp(t, M["end"] - 0.8, M["end"] - 0.2))
    hata_avcisi(F, t, 850, 1100, 0.38, a * 0.95, tohum=3)     # karşı kıyıda, ağaçların arasında
    sis(F, t)
    i = aktif(t, ["K12"])
    P = nefes_P(t, "korku")
    agiz = konus(i, t, "fisilti", "titrek") if i else "titrek"
    kayra_su(F, t, P, "korku", agiz, (0.9, -0.5), x=340, y=KY)
    su_ust(F, t)
    kutuk(F)
    dizi.kul(F, t, 11, 30)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.1 * ease(ramp(t, sh, ck)), 640, 900)
    if int(t * 8) % 7 == 0 and a > 0.3:
        im = glitch(im, int(t * 8), 0.5)
    im = flas(im, ramp(t, M["end"] - 0.5, M["end"]), (0, 0, 0))
    pl = panel("S13", t, 600, "⚠  KIZIL AY  ⚠", (("Kızıl Ay'ın bitmesine:", 40, (255, 226, 220)),
                                                ([("iki", 4, 4), ("saat", 5, 5), ("on", 6, 6), ("iki", 7, 7),
                                                  ("dakika.", 8, 8)], 48, (255, 120, 110))),
               KIRMIZI, 230, M["end"] - 0.5)
    return ui(im, t, 1 - ramp(t, M["end"] - 0.6, M["end"]), panel=pl)


def s_bitis(t, n):
    return bitis_karti(t, n, M["end"], "O şey Kızıl Diş'i bile kaçırdı.", None)


dizi.SAHNE[:] = [
    (0.0, M["once"], s_soguk),
    (M["once"], M["hook"], s_once),
    (M["hook"], M["recap"], s_kanca),
    (M["recap"], M["trap"], s_onceki),
    (M["trap"], M["swipe"], s_tuzak),
    (M["swipe"], M["bite"], s_pence),
    (M["bite"], M["think"], s_isirik),
    (M["think"], M["taunt"], s_dusun),
    (M["taunt"], M["rage"], s_vurus),
    (M["rage"], M["reward"], s_kacis),
    (M["reward"], M["shadow"], s_odul),
    (M["shadow"], M["end"], s_siluet),
    (M["end"], TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
