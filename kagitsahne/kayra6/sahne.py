"""Bölüm 6 "Kayıt" görüntü. Ortak motor: ../motor/dizi.py + ../motor/han.py (kalabalık kuklaları)

python3 sahne.py still <t> ...   -> kontrol/b6_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B6.mp4 (+ _1x)
python3 sahne.py kapak|fragman

Akış: soğuk açılış (KAYRA: SİLİNDİ) -> 1 saat önce: yağmur diner, şehir kapısı -> han dışı, kapı açılır ->
han içi (13 kişi: yer, içer, kupa tokuşturur, keman) -> tezgâh: 15 Eld (envanterden altın, elden ele) ->
"Yine mi sen?" -> masa: yemek + bira (can/enerji dolar) -> oda: sisteme sorular, kayıt sorgusu, "Silindi" ->
mum söner -> camdaki yansıma geç kıpırdar, kameraya bakar.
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
                  isik_spr, post, kamera, sarsinti, flas, glitch, panel_lay, yaz, ui, kayra_ciz, bitis_karti, yagmur,
                  KIRMIZI, MAVI, ALTIN, K3)
import b5
import han
import kagit as KG
from b3 import FB, FM, fnt
from timeline import BOLUM, TOTAL

YESIL = (90, 220, 140)
MOR = (190, 120, 255)
ALTIN_P = (236, 186, 60)

# ---------------------------------------------------------------- olay anları
HOOK = M["hook"]
GATE_YAKIN = 3.65                    # kapı: geniş -> yakın (Kayra yukarı bakar)
GOREV_AN = 4.55                      # "şehir." biter: görev tamamlandı
KAPI_AC = M["dis"] + 1.0             # han kapısı açılır
SIKKE_UC = M["envanter"] + 0.75      # altınlar envanterden çıkar
SIKKE_EL = SIKKE_UC + 0.75           # avuca iner
UZAT = C["K07"][0] + 0.85            # Kayra eli uzatır ("on beş Eld")
ODEME = M["odeme"]                   # altın hancının eline düşer
ISIR0, ISIR1 = ODEME + 0.35, ODEME + 1.05
G02_YAKIN = C["G02"][0] - 0.1
K02_YAKIN = C["K02"][0] - 0.25
TEPSI = M["masa"] + 1.35             # hancı tepsiyle gelir
KOY = C["G01"][0] + 0.15             # kâse/ekmek/kupa masaya
HANCI_GIT = C["G01"][0] + 2.7
YEMEK = M["yemek"]
ICME0, ICME1 = YEMEK + 2.45, YEMEK + 3.75
SILME = C["S02"][0] + 1.35
CAN_DOL = C["S02"][0] + 1.5
ODA = M["oda"]
MUM = M["mum"]
YANS = M["yansima"]
SORGU = M["sorgu"]


# ---------------------------------------------------------------- oyun durumu (HUD)
def can_t(t):
    if t < HOOK + 0.6:
        return 50
    if t < CAN_DOL:
        return 50 - min(4, int((t - HOOK - 0.6) / 1.15) + 1)
    return round(lerp(46, 50, ease(ramp(t, CAN_DOL, CAN_DOL + 0.8))))


def enerji_t(t):
    return round(lerp(12, 50, ease(ramp(t, CAN_DOL + 0.3, CAN_DOL + 1.3))))


def eld_t(t):
    return 200 if t < ODEME + 0.05 else 185


def durum_t(t):
    if t < M["han"]:
        return ("ÜŞÜME",)
    if t < CAN_DOL + 0.6:
        return ("YORGUN",)
    return ("TOK",)


S_SAAT = 23 * 3600 + 41 * 60 + 5


def saat_t(t):
    if t < GOREV_AN + 0.4:
        return None
    return S_SAAT + (t - GOREV_AN)


def sayac_ad(t):
    return "ŞEHRE DÖN" if t < GOREV_AN + 0.4 else "SAAT"


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=2, can=(50, 50), sayac_ad=sayac_ad, can_t=can_t, eld_t=eld_t,
                 durum_t=durum_t, saat_t=saat_t, enerji_t=enerji_t, enerji_max=50,
                 sinema=[(HOOK, M["end"])],
                 rozet=(0.0, HOOK + 3.0),
                 tanitim=dict(kapak_t=C["K06"][0] + 0.5, alt_baslik="KAYIT",
                              kanca=("Oyuncu: Kayra.", "Durum: Silindi."),
                              fragman=[(0.0, M["once"], "serbest"),                                   # soğuk açılış
                                       (C["G02"][0] - 0.1, C["K02"][0] + C["K02"][1] + 0.1, "serbest"),  # "Yine mi sen?"
                                       (C["S01"][0] - 0.12, C["S01"][0] + C["S01"][1] + 0.18, "serbest"),  # kayıt
                                       (YANS + 0.9, YANS + 1.9, "serbest")],                         # yansıma bakar
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- genel yardımcılar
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
    """satirlar: (metin | token listesi, boyut, renk). Token: (yazı, ilk_kelime, son_kelime)."""
    s, d = C[i]
    pa = fade_in_out(t, s, (son or s + d + 0.4), 0.15)
    if pa <= 0:
        return None
    sat = tuple((yaz(i, t, eslestir(i, m) if isinstance(m, str) else tuple(m)), b, r) for m, b, r in satirlar)
    return panel_lay(y, baslik, sat, renk, h), pa


def ilerleme_panel(t, i, baslik, ust, deger, vmax, fmt, renk, son=None, y=620, ust_bas=42):
    s, d = C[i]
    pa = fade_in_out(t, s, son or s + d + 0.4, 0.15)
    if pa <= 0:
        return None
    lay = panel_lay(y, baslik, ((yaz(i, t, eslestir(i, ust) if isinstance(ust, str) else tuple(ust)), ust_bas,
                                 (240, 240, 250)),), renk, 250).copy()
    d = ImageDraw.Draw(lay)
    x0, x1, yy = 160, 920, y + 52
    d.rounded_rectangle([x0, yy - 6, x1, yy + 36], 10, fill=(12, 8, 18, 235), outline=renk + (255,), width=2)
    f = max(0.0, min(1.0, deger / vmax))
    if f > 0:
        d.rounded_rectangle([x0 + 4, yy - 2, x0 + 4 + (x1 - x0 - 8) * f, yy + 32], 8, fill=renk + (255,))
    d.text(((x0 + x1) / 2, yy + 15), fmt.format(deger), font=fnt(FB, 30), fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, 255))
    return lay, pa


def yuzen_yazi(im, t, t0, x, y, metin, renk=(255, 255, 255), boyut=64, alt=None, sure=1.6):
    tt = t - t0
    if not 0 <= tt < sure:
        return im
    a = 1 - ramp(tt, sure - 0.5, sure)
    sc = 1.0 + 0.5 * (1 - ease(ramp(tt, 0, 0.18)))
    im = im.convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    yy = y - 70 * ease(ramp(tt, 0, sure))
    d.text((x, yy), metin, font=fnt(FB, int(boyut * sc)), fill=renk + (int(255 * a),), anchor="mm",
           stroke_width=5, stroke_fill=(20, 12, 4, int(255 * a)))
    if alt:
        d.text((x, yy + boyut * 0.9), alt, font=fnt(FB, int(boyut * 0.55)), fill=(255, 245, 225, int(255 * a)),
               anchor="mm", stroke_width=3, stroke_fill=(20, 12, 4, int(255 * a)))
    im.alpha_composite(lay)
    return im.convert("RGB")


def bulanik(F, sigma):
    """Hızlı alan derinliği: çeyrek çözünürlükte bulanıklaştır, geri büyüt."""
    k = F.reshape(H // 4, 4, W // 4, 4, 4).mean((1, 3))
    k = ndimage.gaussian_filter(k, (sigma / 4, sigma / 4, 0))
    up = np.repeat(np.repeat(k, 4, 0), 4, 1)
    return ndimage.uniform_filter(up, (4, 4, 1)).astype(np.float32)


def seviye(i, t):
    return dizi.lips.level(i, t) if i in C else 0.0


def cairo(F, fn):
    KG.ustune(F, KG.ciz(fn))


# ---------------------------------------------------------------- Kayra kol IK (hedefe el)
@functools.lru_cache(maxsize=4096)
def _ik_ara(P_items, hx, hy, kol):
    P = dict(P_items)
    en, eb = None, 1e18
    for om in range(-60, 200, 6):
        for dr in range(0, 166, 6):
            P["f_omuz" if kol == "f" else "b_omuz"] = om
            P["f_dirsek" if kol == "f" else "b_dirsek"] = dr
            x, y = K3.nokta(0, 0, 1, P, "el_" + kol, True)
            e = (x - hx) ** 2 + (y - hy) ** 2
            if e < eb:
                eb, en = e, (om, dr)
    om0, dr0 = en
    for om in range(om0 - 6, om0 + 7):
        for dr in range(max(0, dr0 - 6), dr0 + 7):
            P["f_omuz" if kol == "f" else "b_omuz"] = om
            P["f_dirsek" if kol == "f" else "b_dirsek"] = dr
            x, y = K3.nokta(0, 0, 1, P, "el_" + kol, True)
            e = (x - hx) ** 2 + (y - hy) ** 2
            if e < eb:
                eb, en = e, (om, dr)
    return en


def kol_ik(P, x, y, s, hedef, kol="f"):
    """Kayra (ters=True, sağa bakar) elini dünya noktası hedefe götürür."""
    hx, hy = (hedef[0] - x) / s, (hedef[1] - y) / s
    hed = ("f_omuz", "f_dirsek") if kol == "f" else ("b_omuz", "b_dirsek")
    anah = tuple(sorted((k, 0 if k in hed else (round(v, 1) if isinstance(v, float) else v)) for k, v in P.items()
                        if not isinstance(v, (list, dict, tuple))))
    om, dr = _ik_ara(anah, round(hx / 4) * 4, round(hy / 4) * 4, kol)
    P = dict(P)
    P["f_omuz" if kol == "f" else "b_omuz"] = om
    P["f_dirsek" if kol == "f" else "b_dirsek"] = dr
    return P


def el(x, y, s, P, kol="f"):
    return K3.nokta(x, y, s, P, "el_" + kol, True)


OTUR = dict(f_kalca=88, f_diz=90, b_kalca=84, b_diz=88, dy=250)


def sikke_ciz(c, x, y, r, a=1.0, don=0.0):
    """Altın sikke: don = dönme (0 düz, 1 yan)."""
    rx = r * max(0.18, abs(math.cos(don * math.pi)))
    KG.elips(c, x, y, rx, r)
    c.set_source_rgba(0.93, 0.73, 0.24, a); c.fill_preserve()
    c.set_source_rgba(0.45, 0.3, 0.08, a); c.set_line_width(max(1.2, r * 0.14)); c.stroke()
    KG.elips(c, x, y, rx * 0.62, r * 0.62)
    c.set_source_rgba(0.6, 0.42, 0.1, 0.6 * a); c.set_line_width(max(1, r * 0.08)); c.stroke()
    KG.elips(c, x - rx * 0.3, y - r * 0.35, rx * 0.25, r * 0.16)
    c.set_source_rgba(1, 1, 0.85, 0.85 * a); c.fill()


def sikke_yigin(c, x, y, r, n=3, a=1.0):
    for k in range(n):
        sikke_ciz(c, x + (k - 1) * r * 0.55, y - k * r * 0.35, r, a, 0.62)


# ---------------------------------------------------------------- han kalabalığı (13 kişi)
ARKA_SIRA = [  # cx, zemin, s, sis, sol, sağ, eylem sol, eylem sağ
    (205, 1268, 0.3, 0.38, "demirci", "avci", ("tokus", 0.0), ("tokus", 0.0)),
    (545, 1268, 0.3, 0.38, "kadin1", "yasli", ("konus", 0.3), ("dinle", 1.1)),
    (885, 1268, 0.3, 0.38, "asker", "tuccar", ("yemek", 0.5), ("gul", 0.2)),
]
ORTA_SIRA = [
    (250, 1545, 0.42, 0.14, "kadin2", "genc", ("ekmek", 0.7), ("icmek", 1.9)),
    (820, 1545, 0.42, 0.14, "ciftci", "buyucu", ("tokus", 2.1), ("tokus", 2.1)),
]


@functools.lru_cache(None)
def tezgah_on():
    """Han geniş planda tezgâh önü (hancı arkasında durur)."""
    F = han.han_ic_spr()
    return (np.ascontiguousarray(F[876:1094, 536:1080]), 536, 876)


def hanci_genis_P(t):
    P = han.eylem("sil", t, 0.0)
    if t > M["han"] + 1.2:        # kapıya bakar: gelen müşteri
        P["bas"] = -6
    return P


def han_genis(F, t, kayra_fn=None, haric_hanci=False):
    """Geniş han planı: ocak + avize + 13 kişi + hancı. kayra_fn(F) ön planı çizer."""
    han.ates(F, t, 190, 1080, 170, 150)
    han.isik_parla(F, 190, 1000, 260, han.ATES, 0.38 * (1 + 0.08 * math.sin(t * 9)))
    han.avize(F, t, 560, 520, 0.9)

    def arka(c):
        for cx, z, s, sis, a, b, ea, eb in ARKA_SIRA:
            han.masa_grubu(c, cx, z, s, sis, t, a, b, isik=0.55, eylem_sol=ea, eylem_sag=eb)
        # tezgâhta oturan iki kişi (tabure)
        for x, kisi, yon, ad, faz in ((620, "denizci", 1, "icmek", 0.8), (1010, "ogrenci", -1, "konus", 1.6)):
            hip = 1012
            han.tabure(c, x, hip + 8, 0.3, 0.3)
            P = han.eylem(ad, t, faz, masa_y=(884 - hip) / 0.3, uzaklik=120)
            han.kisi_arka(c, x, hip, 0.3, yon, kisi, P, 0.3, 0.55, t)
            han.kisi_on(c, x, hip, 0.3, yon, kisi, P, 0.3, 0.55, t)
        # kemancı ocak yanında ayakta
        P = han.eylem("keman", t, 0.0)
        han.kisi_arka(c, 395, 1250, 0.33, 1, "kemanci", P, 0.3, 0.7, t)
        han.kisi_on(c, 395, 1250, 0.33, 1, "kemanci", P, 0.3, 0.7, t)
    if not haric_hanci:
        def hanci(c):
            P = hanci_genis_P(t)
            han.kisi_arka(c, 800, 1090, 0.42, -1, "hanci", P, 0.2, 0.6, t)
            han.kisi_on(c, 800, 1090, 0.42, -1, "hanci", P, 0.2, 0.6, t)
        cairo(F, hanci)
        paste(F, tezgah_on(), 0, 0)
    cairo(F, arka)

    def orta(c):
        for cx, z, s, sis, a, b, ea, eb in ORTA_SIRA:
            han.masa_grubu(c, cx, z, s, sis, t, a, b, isik=0.62, eylem_sol=ea, eylem_sag=eb)
    cairo(F, orta)
    if kayra_fn:
        kayra_fn(F)
    han.toz(F, t, 40)


# ---------------------------------------------------------------- 0) soğuk açılış
def s_soguk(t, n):
    return dizi.soguk_acilis(t, n, s_oda, C["K06"][0] + 0.05, C["K06"][0] + 0.85, M["once"], "KAYRA: SİLİNDİ",
                             "", renk=(255, 70, 70), cubuk=(45, 100, 100, "KAYIT SORGUSU  %{}", KIRMIZI),
                             odak=(440, 700, 1.25), yazi_y=470, cubuk_y=1190, gecis="beyaz")


# ---------------------------------------------------------------- 1) şehir kapısı (yağmur diner)
@functools.lru_cache(None)
def kapi_yakin_bg():
    F = han.kapi_spr()
    k = F[620:1420, 180:630]            # kapının sol yarısı + sur (yakın plan arka planı)
    im = Image.fromarray(KG.bitir(k.copy()))
    im = im.resize((W, H), Image.BICUBIC)
    a = np.asarray(im).astype(np.float32) / 255
    a = ndimage.gaussian_filter(a, (9, 9, 0))
    out = np.ones((H, W, 4), np.float32)
    out[..., :3] = a[..., :3]
    return out


def yagmur_guc(t):
    return 0.42 * (1 - ease(ramp(t, HOOK + 0.2, GATE_YAKIN + 1.0)))


def s_kapi(t, n):
    yg = yagmur_guc(t)
    if t < GATE_YAKIN:
        tc = t - HOOK
        F = han.kapi_spr().copy()
        han.isik_parla(F, 540, 1000, 300, (255, 170, 90), 0.25)
        han.mesale(F, t, 318, 880, 1.0)
        han.mesale(F, t + 0.7, 762, 880, 1.0)

        def nob(c):
            han.muhafiz(c, 300, 1205, 0.4, 1, t)
            han.muhafiz(c, 780, 1205, 0.4, -1, t + 1.3)
        cairo(F, nob)
        dizi.yagmur_seki(F, t, 1180, H, yg * 1.6, ufuk=1160, adet=110, renk=(230, 200, 170),
                         xfn=lambda y: (360 - 360 * (y - 1160) / 760, 720 + 360 * (y - 1160) / 760))
        s = lerp(0.66, 0.58, ramp(t, HOOK, GATE_YAKIN))
        b5.kayra_arka(F, t, 540, lerp(1860, 1760, ramp(t, HOOK, GATE_YAKIN)), s, tc / 1.15, "yuru",
                      isik=(0.62, 0.55, 0.55), kenar=(1.3, 0.85, 0.55))
        han.isik_parla(F, 540, 1230, 200, (255, 160, 80), 0.18)
        yagmur(F, t, yg, (200, 205, 225))
        im = post(F, n)
        im = kamera(im, 1.08 - 0.05 * ramp(t, HOOK, GATE_YAKIN), 540, 1000)
    else:
        F = kapi_yakin_bg().copy()
        i = aktif(t, ["K01"])
        P = K3.poz("dinlen", govde=-3 + math.sin(t * 2.0), boyun=-8, bas=-10, f_omuz=8, f_dirsek=14)
        agiz = konus(i, t, "fisilti", "duz") if i else "duz"
        kayra_ciz(F, 470, 1330, 1.55, P, "sakin", agiz, (0.6, -0.55), goz_kirp(t, 2) and agiz == "duz", ter=True,
                  ters=True, tt=t, zemin=False, karanlik=0.1, isik=(190, 135, 110),
                  nokta_isik=(1000, 700, (255, 170, 90), 0.4, 900), nefes=2.6)
        han.isik_parla(F, 1080, 760, 420, (255, 160, 80), 0.16)
        yagmur(F, t, yg * 0.8, (220, 200, 190))
        im = post(F, n)
        im = kamera(im, 1.0 + 0.04 * ramp(t, GATE_YAKIN, M["dis"]), 520, 900)
    im = dizi.geri_sar(im, t, HOOK, "1 SAAT ÖNCE")
    im = ui(im, t)
    im = yuzen_yazi(im, t, GOREV_AN, 785, 900, "✓ GÖREV TAMAMLANDI", ALTIN, 30, "Şehre dön", 1.9)
    return im


# ---------------------------------------------------------------- 2) han dışı: tabela, kapı açılır
def s_dis(t, n):
    F = han.han_dis_spr().copy()
    for wx, wy in ((210, 660), (430, 660), (650, 660), (870, 660), (210, 980), (870, 980)):
        han.isik_parla(F, wx, wy, 120, (255, 170, 80), 0.16 * (1 + 0.15 * math.sin(t * 7 + wx)))

    def gol(c):        # pencerede gezinen gölgeler
        for k, (wx, wy) in enumerate(((210, 980), (870, 980), (430, 660))):
            gx = wx + 50 * math.sin(t * (0.9 + 0.3 * k) + k * 2)
            KG.elips(c, gx, wy + 30, 26, 34); c.set_source_rgba(0.2, 0.1, 0.05, 0.55); c.fill()
            KG.elips(c, gx, wy - 20, 16, 18); c.set_source_rgba(0.2, 0.1, 0.05, 0.55); c.fill()
    cairo(F, gol)
    han.tabela(F, t, 760, 772, 0.9)
    o = ease(ramp(t, KAPI_AC, KAPI_AC + 0.5))
    if o > 0:
        def kapi(c):
            c.move_to(470, 1260); c.line_to(470, 1010); c.curve_to(470, 950, 610, 950, 610, 1010); c.line_to(610, 1260)
            c.close_path(); c.set_source_rgba(1, 0.78, 0.45, o); c.fill()
            kw = 140 * (1 - o) + 18
            c.rectangle(470, 990, kw, 270); c.set_source_rgba(0.36, 0.22, 0.13, 1); c.fill()
            c.move_to(470, 1260); c.line_to(610, 1260); c.line_to(760, 1900); c.line_to(330, 1900); c.close_path()
            c.set_source_rgba(1, 0.7, 0.35, 0.22 * o); c.fill()
        cairo(F, kapi)
        han.isik_parla(F, 540, 1150, 220, (255, 170, 90), 0.5 * o)
    tc = t - M["dis"]
    y = lerp(1720, 1395, ease(ramp(t, M["dis"], M["han"] - 0.1)))
    s = lerp(0.5, 0.3, ease(ramp(t, M["dis"], M["han"] - 0.1)))
    b5.kayra_arka(F, t, 540, y, s, tc / 1.1, "yuru", isik=(0.55 + 0.4 * o, 0.5 + 0.3 * o, 0.5 + 0.1 * o),
                  kenar=(1.4, 1.0, 0.6))
    im = post(F, n)
    im = kamera(im, 1.05 + 0.08 * ramp(t, M["dis"], M["han"]), 540, 1050)
    im = flas(im, 0.7 * ramp(t, M["han"] - 0.25, M["han"]), (255, 214, 160))
    return ui(im, t)


# ---------------------------------------------------------------- 3) han içi geniş
def s_han(t, n):
    F = han.han_ic_spr().copy()
    tc = t - M["han"]

    def kayra(F):
        x = lerp(90, 520, ease(ramp(t, M["han"], M["tezgah"] + 0.2) ** 0.85))
        P = K3.yuru(tc / 1.05)
        kayra_ciz(F, x, 1500, 0.56, P, "sakin", "duz", (0.5, -0.1), goz_kirp(t, 3), ter=True, ters=True, tt=t,
                  karanlik=0.12, isik=(190, 135, 110), nokta_isik=(190, 1000, (255, 160, 80), 0.3, 900))
    han_genis(F, t, kayra)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.05 * ramp(t, M["han"], M["tezgah"]), 560, 1050)
    im = vflas(im, t, M["han"], 0.6, 0.35, (255, 214, 160))
    return ui(im, t)


# ---------------------------------------------------------------- 4) tezgâh: ödeme
@functools.lru_cache(None)
def bar_bg():
    F = han.han_ic_spr().copy()
    han.ates(F, 0.0, 190, 1080, 170, 150)
    k = F[200:1440, 380:1080]
    im = Image.fromarray(KG.bitir(k.copy())).resize((W, H), Image.BICUBIC)
    a = ndimage.gaussian_filter(np.asarray(im).astype(np.float32) / 255, (7, 7, 0))
    out = np.ones((H, W, 4), np.float32)
    out[..., :3] = a[..., :3] * 0.85
    return out


TEZ_Y = 1105        # yakın plan tezgâh üstü (dünya y)


def tezgah_ciz(c, x0=600):
    c.rectangle(x0, TEZ_Y + 20, W - x0 + 10, H - TEZ_Y); han.fill(c, (96, 60, 34), lw=3)
    for xx in range(x0 + 40, W, 120):
        c.rectangle(xx, TEZ_Y + 70, 90, 600); c.set_source_rgba(0, 0, 0, 0.14); c.set_line_width(3); c.stroke()
    c.rectangle(x0 - 30, TEZ_Y - 6, W - x0 + 40, 34); han.fill(c, (140, 92, 52), lw=2.4)
    c.move_to(x0 - 26, TEZ_Y - 3); c.line_to(W, TEZ_Y - 3)
    c.set_source_rgba(1, 0.85, 0.6, 0.45); c.set_line_width(4); c.stroke()


HX, HFEET, HS = 800, 1475, 1.0     # hancı (yakın plan): ayak, ölçek


def _loc(wx, wy, x=HX, y=HFEET, s=HS, yon=-1):
    """Dünya noktası -> hancının yerel (kalça) koordinatı."""
    return ((wx - x) / (s * yon), (wy - y) / s + 300)


KX_T, KY_T, KS_T = 300, 1210, 0.9    # Kayra (tezgâh iki-çekim): kalça, ölçek


def kayra_tezgah_P(t):
    nef = math.sin(t * 2.0)
    P = K3.poz("dinlen", govde=1 + nef, boyun=-2, bas=-2)
    # avuç: altın iner (avuç yukarı, göğüs önü)
    avuc = ease(ramp(t, SIKKE_UC - 0.45, SIKKE_UC)) * (1 - ease(ramp(t, ODEME + 0.15, ODEME + 0.7)))
    uz = ease(ramp(t, UZAT - 0.45, UZAT + 0.2)) * (1 - ease(ramp(t, ODEME + 0.15, ODEME + 0.7)))
    if avuc > 0:
        h0 = el(KX_T, KY_T, KS_T, P)
        h1 = (KX_T + 150, KY_T - 60)
        h2 = (590, TEZ_Y - 70)
        h = (lerp(h0[0], h1[0], avuc), lerp(h0[1], h1[1], avuc))
        h = (lerp(h[0], h2[0], uz), lerp(h[1], h2[1], uz))
        P = kol_ik(P, KX_T, KY_T, KS_T, h)
        P["el_f"] = "acik_yukari"
    return P, avuc, uz


def hanci_tezgah_P(t):
    i = "G03" if t < C["K07"][0] else "G02"
    ag = seviye(i, t)
    u = t
    P = han._poz(ayakta=True, kalca_y=0, egim=5 + 2 * math.sin(u * 1.1), bas=4 + 3 * math.sin(u * 1.7),
                 goz=0.0 if (u * 0.31 % 1.0) < 0.05 else 1.0, agiz=0.55 * ag)
    tez = _loc(0, TEZ_Y)[1]
    if t < M["tezgah"] + 0.3:                         # kupayı silerken
        Q = han.eylem("sil", t, 0.0)
        Q["agiz"] = 0.0
        return Q
    if t < C["G03"][0] + C["G03"][1]:                  # fiyat: parmaklarla sayar, el tezgâhta
        P["uzak"] = (150, tez - 10)
        P["uzak_es"] = "kupa_bos"
        g = math.sin(u * 3.2)
        P["yakin"] = (120 + 20 * g, -150 - 40 * abs(math.sin(u * 2.1)))
        return P
    # avuç açar (ödemeyi bekler) -> altın elinde -> ısırır -> cebe
    ac = ease(ramp(t, UZAT - 0.2, UZAT + 0.4))
    P["uzak"] = (150, tez - 10)
    hedef = _loc(600, TEZ_Y - 40)
    dur = (110, -120)
    h = (lerp(dur[0], hedef[0], ac), lerp(dur[1], hedef[1], ac))
    if t >= ODEME + 0.1:
        ag_ = ease(ramp(t, ODEME + 0.1, ISIR0))
        N, Hc, agz, b = han.bas_merkez(P)
        h = (lerp(hedef[0], agz[0] + 6, ag_), lerp(hedef[1], agz[1] + 10, ag_))
        P["yakin_es"] = "sikke"
        cep = ease(ramp(t, ISIR1, ISIR1 + 0.35))
        h = (lerp(h[0], 40, cep), lerp(h[1], -60, cep))
        if cep > 0.95:
            P["yakin_es"] = None
        if ISIR0 <= t < ISIR1:
            P["agiz"] = 0.4 * (1 - abs(math.sin((t - ISIR0) * 9)))
            P["bas"] = 8
    if t >= C["G02"][0]:                               # dostça: başparmakla yukarıyı (odayı) gösterir
        g = ease(ramp(t, C["G02"][0] + 1.05, C["G02"][0] + 1.5)) * (1 - ease(ramp(t, C["G02"][0] + 2.8,
                                                                                      C["G02"][0] + 3.3)))
        h = (lerp(h[0], -40, g), lerp(h[1], -560, g))
        P["egim"] += 6 * g
    P["yakin"] = h
    return P


def s_tezgah(t, n):
    F = bar_bg().copy()
    han.isik_parla(F, 120, 1300, 380, han.ATES, 0.2 * (1 + 0.1 * math.sin(t * 8)))
    han.isik_parla(F, 540, 520, 380, (255, 190, 110), 0.12)
    yakin_g02 = G02_YAKIN <= t < K02_YAKIN
    yakin_k02 = t >= K02_YAKIN
    if yakin_k02:
        return s_k02(t, n, F)
    Ph = hanci_tezgah_P(t)

    def hanci_arka(c):
        han.kisi_arka(c, HX, HFEET, HS, -1, "hanci", Ph, 0.0, 0.75, t)
    cairo(F, hanci_arka)

    def tez(c):
        tezgah_ciz(c)
        han._es_s(c, "kupa_bos", 940, TEZ_Y - 4, 1.2, 0.0)
        han._es_s(c, "kupa", 1010, TEZ_Y - 4, 1.2, 0.0)
    cairo(F, tez)
    eh = [None]

    def hanci_on(c):
        eh[0] = han.kisi_on(c, HX, HFEET, HS, -1, "hanci", Ph, 0.0, 0.75, t)
    cairo(F, hanci_on)
    P, avuc, uz = kayra_tezgah_P(t)
    i = aktif(t, ["K07"])
    agiz = konus(i, t, "o", "duz") if i else "duz"
    bak = (0.7, -0.15) if t < M["envanter"] or t >= C["K07"][0] else (0.3, 0.35)
    if SIKKE_UC - 0.3 <= t < SIKKE_EL + 0.2:
        bak = (0.2, -0.6)
    kayra_ciz(F, KX_T, KY_T, KS_T, P, "sakin", agiz, bak, goz_kirp(t, 4) and agiz == "duz", ter=True, ters=True,
              tt=t, zemin=False, karanlik=0.14, isik=(190, 138, 112),
              nokta_isik=(80, 1200, (255, 160, 80), 0.3, 900))
    # altınlar: envanterden süzülür -> avuçta -> hancıya
    hx, hy = el(KX_T, KY_T, KS_T, P)

    def altin(c):
        for k in range(3):
            t0 = SIKKE_UC + 0.12 * k
            if t < t0:
                continue
            u = ease(ramp(t, t0, SIKKE_EL + 0.12 * k))
            if t < ODEME:
                x0, y0 = 540 + (k - 1) * 70, 700
                tx, ty = hx + 6 + (k - 1) * 12, hy - 24 - k * 6
                x = lerp(x0, tx, u)
                y = lerp(y0, ty, u) - 160 * math.sin(math.pi * u)
                sikke_ciz(c, x, y, 25, 1.0, 0.0 if u >= 1 else (t * 3 + k) % 1)
                if u < 1:
                    KG.daire(c, x, y, 40); c.set_source_rgba(1, 0.85, 0.4, 0.18); c.fill()
            else:
                ex, ey = eh[0]
                d = ease(ramp(t, ODEME, ODEME + 0.18))
                if t < ODEME + 0.1 or Ph.get("yakin_es") == "sikke":
                    if k == 0 and Ph.get("yakin_es") == "sikke":
                        continue
                    if t >= ISIR0 - 0.1:
                        continue
                    sikke_ciz(c, lerp(hx, ex - 10 + k * 12, d), lerp(hy - 24, ey - 20 - k * 6, d), 23, 1.0, 0.62)
    cairo(F, altin)
    im = post(F, n)
    if yakin_g02:
        z = 1.55 + 0.04 * ramp(t, G02_YAKIN, K02_YAKIN)
        im = kamera(im, z, 760, 840)
    else:
        im = kamera(im, 1.0 + 0.04 * math.sin((t - M["tezgah"]) * 0.3), 540, 960)
    # envanter paneli (sessiz): kese, 200 Eld; 15 Eld çıkar
    pl = None
    pa = fade_in_out(t, M["envanter"] + 0.05, SIKKE_EL + 0.25, 0.15)
    if pa > 0:
        lay = panel_lay(600, "◆  ENVANTER  ◆", (("Kese: 200 Eld", 44, (255, 225, 150)),
                                             ("Çıkar: 15 Eld", 40, (255, 255, 255))), ALTIN, 220)
        pl = (lay, pa)
    im = ui(im, t, panel=pl)
    if ODEME <= t < ODEME + 1.6:
        im = yuzen_yazi(im, t, ODEME, 540, 690, "-15 Eld", (255, 210, 90), 66, "200 → 185 Eld", 1.6)
    return im


@functools.lru_cache(None)
def k02_bg():
    F = bar_bg()
    return bulanik(F.copy(), 10)


def s_k02(t, n, F):
    F = k02_bg().copy()
    han.isik_parla(F, 100, 1200, 420, han.ATES, 0.22 * (1 + 0.1 * math.sin(t * 8)))
    i = aktif(t, ["K02"])
    agiz = konus(i, t, "fisilti", "duz") if i else "duz"
    P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-3, bas=lerp(-4, 4, ease(ramp(t, C["K02"][0] + 1.3,
                                                                                           C["K02"][0] + 2.0))))
    bak = sw(t, [(0, (0.8, -0.1)), (C["K02"][0] + 1.25, (0.1, 0.4)), (C["K02"][0] + 2.3, (0.8, 0.0))])
    kayra_ciz(F, 470, 1440, 1.75, P, "sok" if t > C["K02"][0] + 0.8 else "sakin", agiz, bak,
              goz_kirp(t, 6) and agiz == "duz", ter=True, ters=True, tt=t, zemin=False, karanlik=0.14,
              isik=(190, 138, 112), nokta_isik=(0, 1300, (255, 160, 80), 0.3, 1100))
    im = post(F, n)
    im = kamera(im, 1.0 + 0.05 * ramp(t, K02_YAKIN, M["masa"]), 480, 760)
    return ui(im, t)


# ---------------------------------------------------------------- 5) masa: yemek + bira
KX_M, KY_M, KS_M = 300, 1090, 1.0     # oturan Kayra (kalça = KY_M + 250*s)
MASA_Y = 1290                          # masa üstü
KASE = (560, MASA_Y)
KUPA_YER = (690, MASA_Y)
EKMEK_YER = (800, MASA_Y)


@functools.lru_cache(None)
def masa_bg_statik():
    return han.han_ic_spr().copy()


def masa_arka(t):
    """Arka plan: geniş handan (kalabalık canlı) bulanık; masa planına göre yakınlaştırılmış."""
    F = masa_bg_statik().copy()
    han_genis(F, t)
    k = F[380:1500, 0:630]
    im = Image.fromarray(KG.bitir(k.copy())).resize((W, H), Image.BILINEAR)
    a = np.ones((H, W, 4), np.float32)
    a[..., :3] = np.asarray(im).astype(np.float32) / 255
    return bulanik(a, 9)


def kayra_masa_P(t):
    nef = math.sin(t * 2.0)
    P = K3.poz("dinlen", **OTUR)
    P["govde"] = 6 + nef
    P["boyun"] = 2
    sol_el = el(KX_M, KY_M, KS_M, P, "b")
    es = None
    kasik = 0.0
    if t < KOY + 0.4:                     # oturur, bekler (eller masada)
        h = (500, MASA_Y - 20)
        P = kol_ik(P, KX_M, KY_M, KS_M, h)
        P["el_f"] = "gevsek"
    elif t < ICME0:                       # çorba: kaşık kâseye -> üfle -> ağza
        T = 1.25
        u = t - max(YEMEK - 0.2, KOY + 0.4)
        if u < 0:
            q = 0.0
        else:
            q = (u % T) / T
        agz = K3.nokta(KX_M, KY_M, KS_M, P, "agiz", True)
        dip = (KASE[0] - 10, KASE[1] - 40)
        ag = (agz[0] + 40, agz[1] + 22)
        kalk = ease(ramp(q, 0.18, 0.5)) * (1 - ease(ramp(q, 0.72, 0.95)))
        if u < 0:
            kalk = 0.0
        h = (lerp(dip[0], ag[0], kalk), lerp(dip[1], ag[1], kalk))
        P = kol_ik(P, KX_M, KY_M, KS_M, h)
        P["el_f"] = "yumruk"
        P["govde"] += 6 * kalk
        P["bas"] = 6 - 2 * kalk
        es = "kasik"
        kasik = kalk
    elif t < ICME1 + 0.4:                 # bira: kupayı kaldırır, baş geriye
        u = ease(ramp(t, ICME0, ICME0 + 0.45)) * (1 - ease(ramp(t, ICME1 - 0.3, ICME1 + 0.15)))
        agz = K3.nokta(KX_M, KY_M, KS_M, P, "agiz", True)
        kup = (KUPA_YER[0] - 10, KUPA_YER[1] - 50)
        ag = (agz[0] + 70, agz[1] + 50)
        h = (lerp(kup[0], ag[0], u), lerp(kup[1], ag[1], u))
        P["boyun"] -= 14 * u
        P["bas"] = -16 * u
        P["govde"] -= 6 * u
        P = kol_ik(P, KX_M, KY_M, KS_M, h)
        P["el_f"] = "yumruk"
        es = "kupa"
        kasik = u
    else:                                 # bıyık köpüğünü eliyle siler, rahatlar
        sil = math.sin(math.pi * ramp(t, SILME, SILME + 0.6))
        agz = K3.nokta(KX_M, KY_M, KS_M, P, "agiz", True)
        h0 = (500, MASA_Y - 20)
        h = (lerp(h0[0], agz[0] + 10, sil), lerp(h0[1], agz[1] + 10, sil))
        P = kol_ik(P, KX_M, KY_M, KS_M, h)
        P["govde"] = 2 + nef
        P["bas"] = -3
    return P, es, kasik


def hanci_masa(t):
    """Hancı tepsiyle sağdan gelir, koyar, konuşur, gider. (x, P, tepsi_dolu)"""
    i = "G01"
    if t < TEPSI:
        x = lerp(1300, 900, ease(ramp(t, M["masa"] + 0.2, TEPSI)))
        adim = (t * 1.1) % 1.0
    elif t < HANCI_GIT:
        x, adim = 900, None
    else:
        x = lerp(900, 1400, ease(ramp(t, HANCI_GIT, HANCI_GIT + 1.6)))
        adim = (t * 1.1) % 1.0
    ag = seviye(i, t)
    P = han._poz(ayakta=True, kalca_y=0, egim=6, bas=6 + 3 * math.sin(t * 1.4), agiz=0.55 * ag,
                 goz=0.0 if (t * 0.29 % 1.0) < 0.05 else 1.0, adim=adim)
    S, FY = 1.0, 1640
    tez = (MASA_Y - FY) / S + 300
    koy = ease(ramp(t, KOY - 0.35, KOY)) * (1 - ease(ramp(t, KOY + 0.35, KOY + 0.8)))
    tepsi = t < KOY
    if t < KOY + 0.8:
        P["yakin"] = (130 + 40 * koy, tez - 70 + 60 * koy)
        P["uzak"] = (150, tez - 70)
    elif t < HANCI_GIT:
        g = math.sin(math.pi * ramp(t, C["G01"][0] + 0.9, C["G01"][0] + 2.0))
        P["yakin"] = (110, -160 - 60 * g)       # "afiyet olsun": el kalkar
        P["uzak"] = (60, -140)
        P["egim"] = 10 + 6 * g
    else:
        P["yakin"] = (70, -150)
        P["uzak"] = (60, -150)
        P["egim"] = 3
        P["bas"] = 0
    return x, FY, S, P, tepsi, koy


def s_masa(t, n):
    F = masa_arka(t)
    han.isik_parla(F, 60, 1200, 420, han.ATES, 0.15)
    mum = (930, MASA_Y)
    han.isik_parla(F, mum[0], mum[1] - 70, 160, (255, 180, 100), 0.35 * (1 + 0.08 * math.sin(t * 17)))
    koyuldu = t >= KOY

    hx_, hfy, hs, Ph, tepsi, koy = hanci_masa(t)
    yuz = 1 if t < HANCI_GIT else -1     # giderken arkasını döner

    def hanci_a(c):
        if hx_ < 1250:
            han.kisi_arka(c, hx_, hfy, hs, -yuz, "hanci", Ph, 0.0, 0.75, t)

    cairo(F, hanci_a)
    P, es, kalk = kayra_masa_P(t)

    def masa(c):
        han.bank(c, 120, 470, KY_M + 250 * KS_M + 25, 1.0, 0.0)
        ustu = [("mum", 930 - 450)]
        if koyuldu:
            ustu += [("ekmek", EKMEK_YER[0] - 450)]
            if es != "kupa":
                ustu += [("kupa_bos" if t > ICME1 else "kupa", KUPA_YER[0] - 470)]
        han.masa_ciz(c, 450, 1060, MASA_Y, 1.0, 0.0, ustu, t)
        if koyuldu:
            dolu = 1 - 0.75 * ramp(t, YEMEK, ICME0)
            han.tabak_ciz(c, KASE[0], MASA_Y, 1.25, 0.0, t, buhar=1.0 - 0.6 * ramp(t, YEMEK, ICME0), dolu=dolu)
    kayra_ciz(F, KX_M, KY_M, KS_M, P, "sakin" if t < ICME1 else "sakin", konus(None, t) if False else "duz",
              (0.8, 0.15) if es else (0.9, -0.1), goz_kirp(t, 5) or (es == "kupa" and kalk > 0.7),
              ter=True, ters=True, tt=t, zemin=False, karanlik=0.14, isik=(190, 138, 112),
              nokta_isik=(mum[0], mum[1] - 80, (255, 170, 90), 0.35, 800))
    cairo(F, masa)
    hx, hy = el(KX_M, KY_M, KS_M, P)

    def esya(c):
        if es == "kasik":
            a = math.atan2(-0.3 - 0.9 * kalk, 1.0)
            han._es(c, "kasik", hx - 8, hy + 4, a + 0.3, 0.0, t)
            if kalk > 0.25:           # sıcak: kaşıktan buhar
                for j in range(2):
                    q = (t * 1.2 + j * 0.5) % 1
                    KG.elips(c, hx + 50, hy - 20 - 50 * q, 8 + 8 * q, 6 + 4 * q)
                    c.set_source_rgba(1, 1, 1, 0.25 * (1 - q)); c.fill()
        elif es == "kupa":
            c.save(); c.translate(hx - 18, hy + 34); c.scale(1.25, 1.25)
            han._es(c, "kupa", 0, 0, -1.25 * kalk, 0.0, t); c.restore()
        if t >= ICME1 - 0.2 and t < SILME + 0.35:       # bıyık köpüğü
            ax, ay = K3.nokta(KX_M, KY_M, KS_M, P, "agiz", True)
            for k in range(4):
                KG.elips(c, ax - 6 + k * 11, ay - 12 + (k % 2) * 3, 9, 6)
                c.set_source_rgba(1, 0.98, 0.9, 0.95); c.fill()
    cairo(F, esya)

    def hanci_o(c):
        if hx_ >= 1250:
            return
        if tepsi:                 # tepsi: kâse + kupa + ekmek üstünde
            loc = Ph["yakin"]
            tx = hx_ - loc[0] * hs
            ty = hfy + (loc[1] - 300) * hs + 10
            c.rectangle(tx - 120, ty, 210, 14); han.fill(c, (110, 76, 46), lw=2)
            han.tabak_ciz(c, tx - 70, ty, 1.0, 0.0, t)
            han._es_s(c, "kupa", tx + 10, ty - 2, 1.0, 0.0)
            han._es_s(c, "ekmek", tx + 60, ty, 0.9, 0.0)
        han.kisi_on(c, hx_, hfy, hs, -yuz, "hanci", Ph, 0.0, 0.75, t)
    cairo(F, hanci_o)
    im = post(F, n)
    if t < YEMEK:
        im = kamera(im, 1.0 + 0.03 * ramp(t, M["masa"], YEMEK), 560, 1000)
    else:
        im = kamera(im, 1.18 + 0.05 * ramp(t, YEMEK, ODA), 470, 930)
    im = vflas(im, t, YEMEK, 0.0, 0.1)
    pl = panel("S02", t, 600, "★  DİNLENME  ★", (("Yemek tüketildi.", 44, (255, 240, 210)),
                                                 ("Can ve enerji yenileniyor.", 40, (140, 255, 170))), YESIL, 220)
    im = ui(im, t, panel=pl)
    if CAN_DOL <= t < CAN_DOL + 1.6:
        im = yuzen_yazi(im, t, CAN_DOL + 0.1, 760, 820, "+4 CAN", (120, 255, 150), 52, "+38 ENERJİ", 1.5)
    return im


# ---------------------------------------------------------------- 6) oda: sisteme sorular
ODA_Z = 1.6875
ODA_O = (120, 300)          # yakın planın sol üst köşesi (dünya)
MUM_W = (620, 1092)         # komodin üstündeki mum (dünya)
KX_O, KY_O, KS_O = 255, 856, 0.87   # yatağın kenarında oturan Kayra (kalça ~ y + 250 s = 1073)


@functools.lru_cache(None)
def oda_bg(z, ox, oy):
    F = han.oda_spr().copy()
    if z == 1.0:
        return F
    w, h = W / z, H / z
    k = F[int(oy):int(oy + h), int(ox):int(ox + w)]
    im = Image.fromarray(KG.bitir(k.copy())).resize((W, H), Image.BICUBIC)
    a = np.ones((H, W, 4), np.float32)
    a[..., :3] = np.asarray(im).astype(np.float32) / 255
    return bulanik(a, 7)


def oda_plan(t):
    """Plan seçimi: K satırlarında yakın, S satırlarında geniş (panel + küçük karakter)."""
    for i in ("K03", "K04", "K05", "K06"):
        s, d = C[i]
        if s - 0.25 <= t < s + d + 0.25:
            return "yakin"
    return "genis"


def mum_acik(t):
    if t < MUM:
        return 1.0
    return max(0.0, 1 - (t - MUM) / 0.12)


def oda_kayra_P(t):
    nef = math.sin(t * 1.8)
    P = K3.poz("dinlen", **OTUR)
    P["govde"] = 10 + nef
    P["boyun"] = 4
    P["bas"] = 2
    # eller dizlerde; sorgu sırasında sağ el havada (menü açar)
    if C["K05"][0] + C["K05"][1] + 0.3 <= t < SORGU + 1.8:
        u = ease(ramp(t, C["K05"][0] + C["K05"][1] + 0.3, SORGU - 0.4)) * (1 - ease(ramp(t, SORGU + 1.2, SORGU + 1.8)))
        P = K3.karis(P, dict(P, f_omuz=70, f_dirsek=30, el_f="acik_yukari"), u)
    if t >= M["kayit"] + 3.0:     # "Silindi": geri çekilir, korku
        u = ease(ramp(t, M["kayit"] + 3.0, M["kayit"] + 3.6))
        P["govde"] -= 10 * u
        P["boyun"] -= 6 * u
        P = K3.karis(P, dict(P, f_omuz=40, f_dirsek=110, el_f="acik_yukari"), 0.6 * u)
    return P


def oda_ifade(t):
    if t < C["K05"][0]:
        return "sakin"
    if t < M["kayit"] + 2.9:
        return "korku" if t < C["K05"][0] + C["K05"][1] + 0.5 else "sakin"
    return "sok"


def oda_bak(t):
    return sw(t, [(0, (0.9, -0.2)), (C["K03"][0], (0.6, 0.1)), (C["S03"][0], (0.3, -0.35)),
                  (C["K04"][0], (0.9, -0.05)), (C["S04"][0], (0.3, -0.35)), (C["K05"][0], (0.7, 0.25)),
                  (SORGU - 0.6, (0.3, -0.4)), (C["K06"][0], (0.85, 0.0)), (C["S06"][0], (0.3, -0.3)),
                  (MUM, (0.95, -0.1))])


def s_oda(t, n):
    plan = oda_plan(t)
    z, (ox, oy) = (ODA_Z, ODA_O) if plan == "yakin" else (1.0, (0, 0))
    F = oda_bg(z, ox, oy).copy()

    def w(p):
        return ((p[0] - ox) * z, (p[1] - oy) * z)
    ma = mum_acik(t)
    i = aktif(t, ["K03", "K04", "K05", "K06"])
    P = oda_kayra_P(t)
    acik = "bagir" if i == "K06" else ("fisilti" if i in ("K05",) else "o")
    agiz = konus(i, t, acik, "duz") if i else ("titrek" if t > M["kayit"] + 3.0 else "duz")
    kx, ky = w((KX_O, KY_O))
    kayra_ciz(F, kx, ky, KS_O * z, P, oda_ifade(t), agiz, oda_bak(t), goz_kirp(t, 7) and agiz == "duz",
              ter=False, ters=True, tt=t, zemin=False, karanlik=0.2,
              isik=(176, 128, 106) if ma > 0.5 else (120, 135, 190),
              nokta_isik=(*w((MUM_W[0], MUM_W[1] - 60)), (255, 170, 90), 0.4 * ma, 700 * z),
              ay=w((880, 570)))
    mx, my = w(MUM_W)

    def mum(c):
        han.mum_ciz(c, mx, my, 1.1 * z, 0.0, t, ma)
        if t >= MUM:                  # söndükten sonra duman
            for j in range(6):
                q = ((t - MUM) * 0.6 + j * 0.16)
                if q > 1:
                    continue
                yy = my - 55 * z - q * 260 * z
                xx = mx + 18 * z * math.sin(q * 9 + j)
                KG.elips(c, xx, yy, (6 + 14 * q) * z, (5 + 10 * q) * z)
                c.set_source_rgba(0.75, 0.75, 0.8, 0.28 * (1 - q) * ramp(t, MUM, MUM + 0.2)); c.fill()
    cairo(F, mum)
    # aydınlatma: mum yanarken sıcak; sönünce yalnız ay (soğuk mavi)
    lx, ly = w((MUM_W[0], MUM_W[1] - 70))
    han.isik_karart(F, lx, ly, 900 * z, 0.62 + 0.25 * (1 - ma), (255, 170, 90), 0.3 * ma)
    if ma < 1:
        F[..., 0] *= 0.82 + 0.18 * ma
        F[..., 2] *= 1.0 + 0.15 * (1 - ma)
    # sorgu sırasında ekran kırmızı nabız
    im = post(F, n)
    if plan == "yakin":
        im = kamera(im, 1.0 + 0.03 * math.sin(t * 0.4), 480, 760)
    else:
        im = kamera(im, 1.05 + 0.04 * ramp(t, ODA, YANS), 560, 900)
    if M["kayit"] <= t < M["kayit"] + 0.5 or (C["S01"][0] + 3.6 <= t < C["S01"][0] + 4.3):
        if int(t * 20) % 3 == 0:
            im = glitch(im, int(t * 30), 0.55)
    im = vflas(im, t, C["S01"][0] + 3.65, 0.45, 0.4, (255, 40, 40))
    pl = None
    if t < C["K04"][0]:
        pl = panel("S03", t, 1000, "◆  SİSTEM  ◆", (("Varlık", 50, (255, 255, 255)),
                                                  ("kayıtlı değil.", 50, (255, 150, 140))), MAVI, 230)
    elif t < C["K05"][0]:
        pl = ilerleme_panel(t, "S04", "◆  MÜTTEFİK: KIZIL DİŞ  ◆", "Müttefik konumu bilinmiyor.",
                            1, 3, "Bağ: 1/3", (255, 120, 100), y=1000, ust_bas=38)
        if pl:          # "Bağ: 1/3" söylendiği anda belirir
            from words import WORDS
            bt = WORDS["S04"][3][1] - 0.05
            if t < bt:
                pl = ilerleme_panel(t, "S04", "◆  MÜTTEFİK: KIZIL DİŞ  ◆", "Müttefik konumu bilinmiyor.",
                                    0, 3, "Bağ: ?", (255, 120, 100), y=1000, ust_bas=38)
    elif t < M["kayit"]:
        v = int(round(100 * ease(ramp(t, SORGU + 0.2, C["S05"][0] + C["S05"][1] + 0.2))))
        pl = ilerleme_panel(t, "S05", "⚠  KAYIT SORGUSU  ⚠", "Oyuncu kaydı sorgulanıyor...", v, 100,
                            "%{}", MOR, son=M["kayit"] - 0.05, y=1000, ust_bas=38)
    elif t < C["K06"][0]:
        pl = panel("S01", t, 980, "⚠  KAYIT BULUNDU  ⚠", (("Kayıt bulundu.", 40, (255, 230, 230)),
                                                       ("Oyuncu: Kayra.", 46, (255, 255, 255)),
                                                       ("Durum: Silindi.", 50, (255, 80, 80))), KIRMIZI, 280)
    elif t < MUM:
        pl = panel("S06", t, 1000, "⚠  UYARI  ⚠", (("Uyarı.", 40, (255, 200, 200)),
                                                ("Bu sorgu kaydedildi.", 44, (255, 255, 255))), KIRMIZI, 220,
                   son=MUM - 0.05)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 7) camdaki yansıma
YZ = 2.2
YO = (560, 380)


def s_yansima(t, n):
    F = oda_bg(YZ, *YO).copy()

    def w(p):
        return ((p[0] - YO[0]) * YZ, (p[1] - YO[1]) * YZ)
    # cam: yansımadaki Kayra (ayna: sola bakar), mavi, yarı saydam
    L = KG.bos()
    u = t - YANS
    don = ease(ramp(u, 1.05, 1.9))           # yansıma kameraya döner (gerçek Kayra kıpırdamaz)
    P = K3.poz("dinlen", **OTUR)
    P["govde"] = 6
    P["bas"] = lerp(0, -4, don)
    bak = (lerp(-0.85, 0.0, don), lerp(0.0, 0.05, don))
    kayra_ciz(L, 345, 850, 1.65, P, "sakin" if don > 0.5 else "sok", "duz", bak, False, ters=False,
              tt=t, zemin=False, golge=None, karanlik=0.0, isik=(150, 180, 255), parilti=False)
    gx0, gy0, gx1, gy1 = [int(v) for v in (*w((612, 482)), *w((968, 978)))]
    mask = np.zeros((H, W, 1), np.float32)
    mask[max(0, gy0):gy1, max(0, gx0):gx1] = 1
    for xx, yy, ww, hh in ((790, 470, 12, 520), (600, 730, 380, 12)):     # pencere kayıtları önde
        a0, b0 = w((xx - ww / 2, yy - hh / 2)) if hh > 100 else w((xx, yy - hh / 2))
        a1, b1 = w((xx + ww / 2, yy + hh / 2)) if hh > 100 else w((xx + ww, yy + hh / 2))
        mask[int(max(0, b0)):int(b1), int(max(0, a0)):int(a1)] = 0
    al = 0.42 + 0.06 * math.sin(t * 3)
    L[..., :3] *= np.array((0.55, 0.7, 1.0), np.float32)
    F[..., :3] = F[..., :3] * (1 - L[..., 3:4] * mask * al) + L[..., :3] * mask * al
    if don > 0.6:                     # gözlerde soluk kırmızı ışık
        gx, gy = K3.nokta(345, 850, 1.65, P, "goz", False)
        ekle(F, isik_spr(40, (255, 40, 40), 0.9), gx, gy, 0.6 * (don - 0.6) / 0.4 * (0.8 + 0.2 * math.sin(t * 20)))
    # gerçek Kayra: sol ön planda karanlık siluet, ürperir
    P2 = K3.poz("dinlen", **OTUR)
    P2["govde"] = 8 - 6 * ease(ramp(u, 1.9, 2.3))
    kayra_ciz(F, -90, 1480, 2.4, P2, "sok", "titrek", (0.9, 0.0), False, ters=True, tt=t, zemin=False,
              karanlik=0.72, isik=(110, 130, 200), ay=(1000, 400))
    F[..., 0] *= 0.82
    F[..., 2] *= 1.12
    im = post(F, n)
    im = kamera(im, 1.0 + 0.08 * ease(ramp(t, YANS, M["end"])), 560, 900, *sarsinti(t, YANS + 1.95, 0.3, 8))
    im = flas(im, ramp(t, M["end"] - 0.25, M["end"]), (0, 0, 0))
    return ui(im, t, 1 - ramp(t, M["end"] - 0.5, M["end"]))


def s_bitis(t, n):
    return bitis_karti(t, n, M["end"], "Silinen Kayra kimdi?", None)


dizi.SAHNE[:] = [
    (0.0, M["once"], s_soguk),
    (HOOK, M["dis"], s_kapi),
    (M["dis"], M["han"], s_dis),
    (M["han"], M["tezgah"], s_han),
    (M["tezgah"], M["masa"], s_tezgah),
    (M["masa"], ODA, s_masa),
    (ODA, YANS, s_oda),
    (YANS, M["end"], s_yansima),
    (M["end"], TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
