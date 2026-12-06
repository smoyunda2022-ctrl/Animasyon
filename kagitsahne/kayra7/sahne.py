"""Bölüm 7 "Ayna" görüntü. Ortak motor: ../motor/dizi.py + ../motor/han.py (Salim, Umay kuklaları)

python3 sahne.py still <t> ...   -> kontrol/b7_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B7.mp4 (+ _1x)
python3 sahne.py kapak|fragman

Akış: soğuk açılış (vitrin camında yansıma durur, %93) -> bu sabah: han odasında yüz yıkar, ayna,
Senkronizasyon %94, yansıma geç kıpırdar -> tezgâh: Salim eski sandığı getirir -> kilit 87 (eski seviye) ->
günlük: "Bunu okuyorsan... ben başaramadım. Mezarlığa git." + yarım harita -> sokak: Umay koşarak gelir,
kolye çatlak, tamiri 500 Eld (185/500) -> "Umay... mezarlıktaki kim?" "Seni... kendi ellerimle gömdüm" ->
vitrin: yansıma durur, kameraya bakar, %93 -> gizem kartı.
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
                  isik_spr, post, kamera, sarsinti, flas, glitch, panel_lay, yaz, ui, kayra_ciz,
                  KIRMIZI, MAVI, ALTIN, K3)
import han
import kagit as KG
from b3 import FB, FM, FI, fnt
from timeline import BOLUM, TOTAL
from words import WORDS

YESIL = (90, 220, 140)
MOR = (190, 120, 255)
GUN_ISIK = (206, 172, 150)        # gündüz Kayra ışığı
HOOK = M["hook"]


def wt(i, k):
    """i repliğinin k. kelimesinin mutlak başlangıcı (WORDS zaten mutlak)."""
    return WORDS[i][k][1]


# ---------------------------------------------------------------- olay anları
SENK94 = wt("S01", 2)               # "doksan"
SENK93 = wt("S05", 3)               # "üç"
SANDIK_IN = wt("G01", 7)            # "sandık": sandık tezgâha
RAKAM8, RAKAM7 = wt("K03", 0), wt("K03", 1)
KILIT_K03_YAKIN = wt("K03", 2) - 0.15
KLIK = C["S03"][0] + 0.15
KAPAK = KLIK + 0.45
UMAY_GEL = M["sokak"] + 0.35
KOLYE_YAKIN = wt("U01", 1) - 0.12
U02_YAKIN = C["U02"][0] - 0.12
K06_YAKIN = C["K06"][0] - 0.15
S04_GENIS = C["S04"][0] - 0.1
GOREV_BAR = wt("S04", 4)            # "Beş yüz Eld"
HARITA_YAKIN = wt("K07", 1) - 0.12
U03_YAKIN = C["U03"][0] - 0.15
SOK_K = C["U03"][0] + C["U03"][1] + 0.05
VIT = M["vitrin"]
DON = M["don"]


# ---------------------------------------------------------------- oyun durumu (HUD)
def durum_t(t):
    if t < SENK94 + 0.1:
        return ()
    return ("SENK %93",) if t >= SENK93 + 0.05 else ("SENK %94",)


S_SAAT = 7 * 3600 + 12 * 60 + 5


def saat_t(t):
    return S_SAAT + max(0.0, t - HOOK)


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=2, can=(50, 50), sayac_ad="SAAT", can_t=lambda t: 50,
                 eld_t=lambda t: 185, durum_t=durum_t, saat_t=saat_t, enerji_t=lambda t: 50, enerji_max=50,
                 sinema=[(HOOK, M["end"])],
                 rozet=(0.0, HOOK + 3.0),
                 tanitim=dict(kapak_t=DON + 2.3, alt_baslik="AYNA",
                              kanca=("Yansıman", "durdu."),
                              fragman=[(0.0, M["once"], "serbest"),                                       # soğuk açılış
                                       (C["K04"][0] - 0.15, C["K04"][0] + C["K04"][1] + 0.15, "serbest"),   # günlük
                                       (C["K07"][0] - 0.12, C["U03"][0] + C["U03"][1] + 0.55, "serbest")],  # mezar
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- genel yardımcılar
def vflas(im, t, t0, guc, sure, renk=(255, 255, 255)):
    return flas(im, guc * (1 - ramp(t, t0, t0 + sure)), renk) if t >= t0 else im


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


@functools.lru_cache(None)
def eslestir(i, metin):
    """Panel kelimelerini söylenen kelimelere bağlar (yazı söylendiği anda belirir)."""
    soz = [_norm(w[0]) for w in WORDS.get(i, [])]
    if not soz:
        return tuple((d, 0, 0) for d in metin.split())
    out, k = [], 0
    for d in metin.split():
        n = _norm(d)
        j = next((j for j in range(k, len(soz)) if soz[j] == n), None)
        if j is None:
            j = min(k, len(soz) - 1)
        out.append((d, j, j))
        k = j + 1
    return tuple(out)


def panel(i, t, y, baslik, satirlar, renk, h=None, son=None, bas=None):
    s, d = C[i]
    pa = fade_in_out(t, bas if bas is not None else s, (son or s + d + 0.4), 0.15)
    if pa <= 0:
        return None
    sat = tuple((yaz(i, t, eslestir(i, m) if isinstance(m, str) else tuple(m)), b, r) for m, b, r in satirlar)
    return panel_lay(y, baslik, sat, renk, h), pa


def ilerleme_panel(t, i, baslik, ust, deger, vmax, metin, renk, son=None, y=620, ust_bas=42, bas=None, bar_a=1.0):
    s, d = C[i]
    pa = fade_in_out(t, bas if bas is not None else s, son or s + d + 0.4, 0.15)
    if pa <= 0:
        return None
    lay = panel_lay(y, baslik, ((yaz(i, t, eslestir(i, ust) if isinstance(ust, str) else tuple(ust)), ust_bas,
                                 (240, 240, 250)),), renk, 250).copy()
    if bar_a > 0:
        bar = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(bar)
        x0, x1, yy = 160, 920, y + 52
        d.rounded_rectangle([x0, yy - 6, x1, yy + 36], 10, fill=(12, 8, 18, 235), outline=renk + (255,), width=2)
        f = max(0.0, min(1.0, deger / vmax))
        if f > 0:
            d.rounded_rectangle([x0 + 4, yy - 2, x0 + 4 + (x1 - x0 - 8) * f, yy + 32], 8, fill=renk + (255,))
        d.text(((x0 + x1) / 2, yy + 15), metin, font=fnt(FB, 30), fill=(255, 255, 255, 255), anchor="mm",
               stroke_width=2, stroke_fill=(0, 0, 0, 255))
        if bar_a < 1:
            bar.putalpha(bar.getchannel("A").point(lambda v: int(v * bar_a)))
        lay.alpha_composite(bar)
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


def yakin_bg(F0, x0, y0, w, sigma=8, kar=1.0):
    """Bir arka planın (x0, y0, w genişlik) bölgesini büyütüp bulanıklaştırır (yakın plan arka planı)."""
    h = w * H / W
    k = F0[int(y0):int(y0 + h), int(x0):int(x0 + w)]
    im = Image.fromarray(KG.bitir(k.copy())).resize((W, H), Image.BICUBIC)
    a = np.ones((H, W, 4), np.float32)
    a[..., :3] = np.asarray(im).astype(np.float32) / 255 * kar
    return bulanik(a, sigma)


def seviye(i, t):
    return dizi.lips.level(i, t) if i in C else 0.0


def cairo(F, fn):
    KG.ustune(F, KG.ciz(fn))


def yansit(F, ciz_fn, maske, al=0.5, ton=(0.78, 0.88, 1.0)):
    """Cam/ayna yansıması: ciz_fn(L) boş katmana çizer; maske (H, W, 1) içinde ton + saydamlıkla bindirilir."""
    L = KG.bos()
    ciz_fn(L)
    L[..., :3] *= np.array(ton, np.float32)
    a = L[..., 3:4] * maske * al
    F[..., :3] = F[..., :3] * (1 - a) + L[..., :3] * a


def dikdortgen_maske(x0, y0, x1, y1):
    m = np.zeros((H, W, 1), np.float32)
    m[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)] = 1
    return m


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


def kol_ik(P, x, y, s, hedef, kol="f", ters=True):
    hx, hy = (hedef[0] - x) / s, (hedef[1] - y) / s
    if not ters:
        hx = -hx
    hed = ("f_omuz", "f_dirsek") if kol == "f" else ("b_omuz", "b_dirsek")
    anah = tuple(sorted((k, 0 if k in hed else (round(v, 1) if isinstance(v, float) else v)) for k, v in P.items()
                        if not isinstance(v, (list, dict, tuple))))
    om, dr = _ik_ara(anah, round(hx / 4) * 4, round(hy / 4) * 4, kol)
    P = dict(P)
    P["f_omuz" if kol == "f" else "b_omuz"] = om
    P["f_dirsek" if kol == "f" else "b_dirsek"] = dr
    return P


def el(x, y, s, P, kol="f", ters=True):
    return K3.nokta(x, y, s, P, "el_" + kol, ters)


def gogus(x, y, s, P, ters=True):
    """Kolyenin asıldığı nokta (boyun dibi, göğüs önü) dünya koordinatında."""
    j = K3.iskelet(P)
    bx, by = j["boyun0"]
    gx, gy = j["gogus"]
    lx, ly = bx * 0.2 + gx * 0.8, by * 0.2 + gy * 0.8 + 10
    return (x - lx * s if ters else x + lx * s), y + ly * s


def kayra_yakin(F, t, i, ifade, bak, x=470, y=1440, s=1.75, acik="o", P=None, isik=GUN_ISIK, ni=None, kolye=False,
                karanlik=0.06, kapali=None):
    P = P or K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-3, bas=0)
    agiz = konus(i, t, acik, "duz") if i else ("titrek" if ifade == "sok" else "duz")
    kp = (goz_kirp(t, 6) and agiz == "duz") if kapali is None else kapali
    kayra_ciz(F, x, y, s, P, ifade, agiz, bak, kp, ter=False, ters=True, tt=t, zemin=False, karanlik=karanlik,
              isik=isik, nokta_isik=ni)
    if kolye:
        gx, gy = gogus(x, y, s, P)
        cairo(F, lambda c: kolye_ciz(c, gx, gy, 0.55 * s, 1.0, t))


# ---------------------------------------------------------------- nesneler: kolye, sandık, harita
def kolye_ciz(c, x, y, s, catlak=1.0, t=0.0, zincir=True):
    """Umay'ın kolyesi: gümüş damla, mavi taş; catlak 0..1 (kızıl sızan çatlak)."""
    if zincir:
        for sx in (-1, 1):
            c.move_to(x, y - 70 * s)
            c.curve_to(x + sx * 40 * s, y - 90 * s, x + sx * 56 * s, y - 115 * s, x + sx * 62 * s, y - 140 * s)
            c.set_source_rgba(0.75, 0.76, 0.8, 0.95); c.set_line_width(max(1.2, 4 * s)); c.stroke()
    c.move_to(x, y - 70 * s)
    c.curve_to(x + 46 * s, y - 40 * s, x + 46 * s, y + 30 * s, x, y + 60 * s)
    c.curve_to(x - 46 * s, y + 30 * s, x - 46 * s, y - 40 * s, x, y - 70 * s)
    han.fill(c, (196, 198, 206), lw=max(1.2, 3 * s))
    KG.elips(c, x, y, 26 * s, 34 * s)
    c.set_source_rgba(0.3, 0.55, 0.85, 1); c.fill_preserve()
    c.set_source_rgba(0.1, 0.15, 0.25, 1); c.set_line_width(max(1, 2 * s)); c.stroke()
    KG.elips(c, x - 9 * s, y - 12 * s, 8 * s, 6 * s)
    c.set_source_rgba(0.85, 0.95, 1, 0.9); c.fill()
    if catlak > 0:
        nab = 0.6 + 0.4 * math.sin(t * 5)
        pts = [(x - 4 * s, y - 34 * s), (x + 6 * s, y - 12 * s), (x - 6 * s, y + 4 * s), (x + 8 * s, y + 20 * s),
               (x + 2 * s, y + 34 * s)]
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.set_source_rgba(1, 0.25, 0.2, 0.35 * catlak * nab); c.set_line_width(max(2, 9 * s)); c.stroke()
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.move_to(x + 6 * s, y - 12 * s); c.line_to(x + 18 * s, y - 16 * s)
        c.set_source_rgba(0.12, 0.05, 0.05, catlak); c.set_line_width(max(1, 2.6 * s)); c.stroke()


def sandik_ciz(c, x, y, s, kapak=0.0, kod=None, isik=0.0, t=0.0):
    """Eski sandık: (x, y) taban ortası; kapak 0..1 açılma; kod=(rakam1, rakam2) kilit tekerleri (float: dönüş)."""
    w, h = 300 * s, 170 * s
    # gövde
    c.rectangle(x - w / 2, y - h, w, h); han.fill(c, (104, 66, 38), lw=3 * s)
    for k in range(1, 4):
        c.move_to(x - w / 2, y - h + k * h / 4); c.line_to(x + w / 2, y - h + k * h / 4)
        c.set_source_rgba(0, 0, 0, 0.2); c.set_line_width(2 * s); c.stroke()
    for bx in (x - w / 2 + 34 * s, x + w / 2 - 34 * s):            # demir kuşaklar
        c.rectangle(bx - 12 * s, y - h, 24 * s, h); han.fill(c, (70, 70, 78), lw=2 * s)
        for ry in (y - h + 20 * s, y - 24 * s):
            KG.daire(c, bx, ry, 4 * s); c.set_source_rgba(0.75, 0.75, 0.8, 1); c.fill()
    # içerik (kapak açıkken): ışık + defter
    if kapak > 0:
        c.save()
        c.rectangle(x - w / 2 + 8 * s, y - h - 40 * s, w - 16 * s, 46 * s)
        c.set_source_rgba(0.12, 0.07, 0.04, 1); c.fill()
        c.rectangle(x - 80 * s, y - h - 20 * s, 150 * s, 22 * s); han.fill(c, (120, 40, 36), lw=2 * s)
        c.restore()
        if isik > 0:
            g = KG.cairo.RadialGradient(x, y - h - 10 * s, 10 * s, x, y - h - 10 * s, 260 * s)
            g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.75 * isik)
            g.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
            c.arc(x, y - h - 10 * s, 260 * s, 0, 2 * math.pi); c.set_source(g); c.fill()
    # kapak: arka kenardan menteşeli, açıldıkça yukarı-geri kalkar (perspektif kısalma)
    kh = 70 * s
    ky = y - h
    yuk = kh * (1 - 1.9 * kapak) if kapak < 0.5 else -kh * (0.9 * (kapak - 0.5) / 0.5 + 0.0)
    if kapak < 0.5:
        c.move_to(x - w / 2 - 6 * s, ky); c.line_to(x + w / 2 + 6 * s, ky)
        c.curve_to(x + w / 2, ky - yuk * 1.2, x - w / 2, ky - yuk * 1.2, x - w / 2 - 6 * s, ky)
        c.close_path(); han.fill(c, (120, 78, 44), lw=3 * s)
        c.move_to(x - w / 2 - 6 * s, ky); c.line_to(x + w / 2 + 6 * s, ky)
        c.set_source_rgba(0.27, 0.27, 0.3, 1); c.set_line_width(10 * s); c.stroke()
    else:
        u = (kapak - 0.5) / 0.5
        top = ky - 36 * s - 110 * s * u
        c.move_to(x - w / 2 - 6 * s, ky - 36 * s); c.line_to(x + w / 2 + 6 * s, ky - 36 * s)
        c.line_to(x + w / 2 + 16 * s, top); c.curve_to(x + w / 4, top - 24 * s * u, x - w / 4, top - 24 * s * u,
                                                       x - w / 2 - 16 * s, top)
        c.close_path()
        han.fill(c, (150, 100, 58), lw=3 * s)
        for k in range(1, 4):
            yy = ky - 36 * s - (110 * s * u) * k / 4
            c.move_to(x - w / 2 - 6 * s - 10 * s * k / 4, yy); c.line_to(x + w / 2 + 6 * s + 10 * s * k / 4, yy)
            c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(2 * s); c.stroke()
        if isik > 0:
            c.move_to(x - w / 2 - 6 * s, ky - 36 * s); c.line_to(x + w / 2 + 6 * s, ky - 36 * s)
            c.line_to(x + w / 2 + 16 * s, top); c.line_to(x - w / 2 - 16 * s, top); c.close_path()
            c.set_source_rgba(1, 0.85, 0.5, 0.35 * isik); c.fill()
    # kilit
    lx, ly = x, y - h + 40 * s
    if kapak < 0.5:
        sh = 0.0 if kod is None or not isinstance(kod, tuple) else 0.0
        c.rectangle(lx - 44 * s, ly - 30 * s, 88 * s, 70 * s); han.fill(c, (176, 140, 60), lw=2.4 * s)
        # kanca (açılınca yukarı fırlar)
        ac = 1.0 if kapak > 0 else 0.0
        c.arc(lx, ly - 30 * s - 10 * s * ac, 26 * s, math.pi, 2 * math.pi)
        c.set_source_rgba(0.6, 0.6, 0.64, 1); c.set_line_width(8 * s); c.stroke()
        if kod is not None:
            for j, v in enumerate(kod):
                tx = lx + (j - 0.5) * 38 * s
                c.rectangle(tx - 15 * s, ly - 18 * s, 30 * s, 44 * s); han.fill(c, (40, 34, 30), lw=1.6 * s)
                c.save(); c.rectangle(tx - 15 * s, ly - 18 * s, 30 * s, 44 * s); c.clip()
                taban = math.floor(v)
                kay = v - taban
                for dd in (0, 1):
                    rk = int(taban + dd) % 10
                    yy = ly + 4 * s - (kay - dd) * 40 * s
                    c.set_font_size(30 * s)
                    c.select_font_face("DejaVu Sans Mono", 0, 1)
                    ext = c.text_extents(str(rk))
                    c.move_to(tx - ext.width / 2 - ext.x_bearing, yy + ext.height / 2)
                    c.set_source_rgba(1, 0.92, 0.7, 1); c.show_text(str(rk))
                c.restore()
                c.rectangle(tx - 15 * s, ly - 18 * s, 30 * s, 44 * s)
                g = KG.cairo.LinearGradient(0, ly - 18 * s, 0, ly + 26 * s)
                g.add_color_stop_rgba(0, 0, 0, 0, 0.6); g.add_color_stop_rgba(0.35, 0, 0, 0, 0)
                g.add_color_stop_rgba(0.65, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.6)
                c.set_source(g); c.fill()


def harita_ciz(c, x, y, s, t=0.0, x_nab=1.0, a=1.0):
    """Yarım harita (sağ kenarı yırtık): han, yol, orman, mezarlık + kırmızı X. (x, y) merkez."""
    w, h = 380 * s, 300 * s
    x0, y0 = x - w / 2, y - h / 2
    r = random.Random(4)
    c.move_to(x0, y0)
    c.line_to(x0 + w * 0.9, y0)
    for k in range(1, 12):
        c.line_to(x0 + w * (0.88 + 0.12 * r.random()), y0 + h * k / 12)
    c.line_to(x0 + w * 0.9, y0 + h)
    c.line_to(x0, y0 + h)
    c.close_path()
    c.set_source_rgba(0.88, 0.8, 0.62, a); c.fill_preserve()
    c.set_source_rgba(0.35, 0.24, 0.12, a); c.set_line_width(2.5 * s); c.stroke()
    ink = (0.3, 0.2, 0.12, 0.9 * a)
    # yol (kesik çizgi)
    c.set_dash([10 * s, 8 * s])
    c.move_to(x0 + 40 * s, y0 + h - 40 * s)
    c.curve_to(x0 + 120 * s, y0 + h - 120 * s, x0 + 160 * s, y0 + 140 * s, x0 + 260 * s, y0 + 110 * s)
    c.set_source_rgba(*ink); c.set_line_width(3 * s); c.stroke()
    c.set_dash([])
    # han (ev simgesi)
    hx, hy = x0 + 50 * s, y0 + h - 50 * s
    c.rectangle(hx - 18 * s, hy - 14 * s, 36 * s, 26 * s); c.set_source_rgba(*ink); c.set_line_width(2.4 * s); c.stroke()
    c.move_to(hx - 24 * s, hy - 12 * s); c.line_to(hx, hy - 34 * s); c.line_to(hx + 24 * s, hy - 12 * s); c.stroke()
    # orman
    for k in range(7):
        tx = x0 + 70 * s + (k % 4) * 34 * s + r.random() * 10 * s
        ty = y0 + 70 * s + (k // 4) * 40 * s
        c.move_to(tx, ty - 22 * s); c.line_to(tx + 14 * s, ty + 8 * s); c.line_to(tx - 14 * s, ty + 8 * s)
        c.close_path(); c.set_source_rgba(*ink); c.set_line_width(2 * s); c.stroke()
    # mezarlık: haçlar
    mx, my = x0 + 270 * s, y0 + 120 * s
    for k in range(4):
        cx_, cy_ = mx - 40 * s + k * 26 * s, my + 34 * s + (k % 2) * 12 * s
        c.move_to(cx_, cy_ - 16 * s); c.line_to(cx_, cy_ + 12 * s)
        c.move_to(cx_ - 8 * s, cy_ - 8 * s); c.line_to(cx_ + 8 * s, cy_ - 8 * s)
        c.set_source_rgba(*ink); c.set_line_width(2.6 * s); c.stroke()
    # kırmızı X
    nab = (0.75 + 0.25 * math.sin(t * 7)) * x_nab
    for ww, al in ((14, 0.25 * nab), (6, 0.95)):
        c.move_to(mx - 22 * s, my - 22 * s); c.line_to(mx + 22 * s, my + 22 * s)
        c.move_to(mx + 22 * s, my - 22 * s); c.line_to(mx - 22 * s, my + 22 * s)
        c.set_source_rgba(0.85, 0.1, 0.08, al * a); c.set_line_width(ww * s); c.stroke()


# ---------------------------------------------------------------- arka planlar
@functools.lru_cache(None)
def oda_sabah_spr():
    """Han odası, sabah: solda pencere (güneş huzmesi), sağda duvar aynası + lavabo (leğen, ibrik)."""
    def f(c):
        r = random.Random(9)
        han._ahsap_doku(c, 0, 0, 1080, 1920, (110, 76, 48), 70, r, dik=True)
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgba(0, 0, 0, 0.1); c.fill()
        c.rectangle(0, 250, 1080, 40); han.fill(c, (60, 40, 26), lw=2)
        # pencere (sol): sabah göğü
        c.rectangle(-20, 360, 260, 520); han.fill(c, (60, 40, 26), lw=3)
        g = KG.cairo.LinearGradient(0, 380, 0, 860)
        g.add_color_stop_rgb(0, 0.62, 0.78, 0.95); g.add_color_stop_rgb(1, 0.98, 0.86, 0.66)
        c.rectangle(-8, 376, 232, 488); c.set_source(g); c.fill()
        for bx, bh in ((-8, 120), (60, 170), (130, 110)):
            c.move_to(bx, 864); c.line_to(bx, 864 - bh); c.line_to(bx + 35, 864 - bh - 30); c.line_to(bx + 70, 864 - bh)
            c.line_to(bx + 70, 864); c.close_path(); c.set_source_rgba(0.55, 0.5, 0.55, 1); c.fill()
        c.move_to(110, 360); c.line_to(110, 880); c.move_to(-20, 620); c.line_to(240, 620)
        c.set_source_rgba(0.24, 0.16, 0.1, 1); c.set_line_width(12); c.stroke()
        c.rectangle(-30, 870, 290, 26); han.fill(c, (110, 74, 44), lw=2)
        # duvar aynası (sağ): çerçeve + cam
        c.rectangle(560, 330, 420, 620); han.fill(c, (98, 62, 30), lw=3)
        c.rectangle(574, 344, 392, 592); han.fill(c, (150, 108, 52), lw=2)
        g = KG.cairo.LinearGradient(590, 360, 950, 920)
        g.add_color_stop_rgb(0, 0.46, 0.5, 0.52); g.add_color_stop_rgb(1, 0.28, 0.3, 0.33)
        c.rectangle(590, 360, 360, 560); c.set_source(g); c.fill()
        # aynada odanın karşı duvarı (koyu ahşap + pencere ışığı)
        c.rectangle(590, 360, 360, 560); c.set_source_rgba(0.4, 0.28, 0.18, 0.45); c.fill()
        c.rectangle(860, 420, 90, 260); c.set_source_rgba(0.95, 0.88, 0.7, 0.35); c.fill()
        # lavabo: ahşap sehpa + leğen + ibrik
        c.rectangle(540, 1000, 460, 28); han.fill(c, (126, 84, 48), lw=2.4)
        for lx in (570, 960):
            c.rectangle(lx - 12, 1028, 24, 300); han.fill(c, (100, 64, 36), lw=2)
        c.rectangle(560, 1180, 420, 18); han.fill(c, (100, 64, 36), lw=2)
        KG.elips(c, 720, 996, 120, 26); han.fill(c, (200, 200, 196), lw=2.4)
        KG.elips(c, 720, 992, 98, 16); c.set_source_rgba(0.55, 0.7, 0.8, 1); c.fill()
        c.move_to(890, 1000); c.curve_to(870, 940, 880, 900, 900, 880); c.line_to(930, 880)
        c.curve_to(950, 900, 960, 940, 940, 1000); c.close_path(); han.fill(c, (190, 120, 70), lw=2.2)
        c.move_to(900, 890); c.line_to(870, 870); c.set_source_rgba(0.45, 0.28, 0.16, 1); c.set_line_width(6); c.stroke()
        # havlu
        c.move_to(990, 1028); c.line_to(1010, 1028); c.line_to(1012, 1160); c.line_to(986, 1150); c.close_path()
        han.fill(c, (226, 220, 200), lw=1.8)
        # zemin
        c.rectangle(0, 1330, 1080, 590); c.set_source_rgb(0.32, 0.22, 0.14); c.fill()
        for yy in range(1340, 1920, 60):
            c.move_to(0, yy); c.line_to(1080, yy); c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(2); c.stroke()
    F = KG.ciz(f)
    # güneş huzmesi (pencereden çapraz)
    def h(c):
        c.move_to(0, 380); c.line_to(230, 380); c.line_to(760, 1700); c.line_to(200, 1920); c.line_to(0, 1920)
        c.close_path()
        g = KG.cairo.LinearGradient(100, 400, 600, 1700)
        g.add_color_stop_rgba(0, 1, 0.92, 0.7, 0.28); g.add_color_stop_rgba(1, 1, 0.9, 0.7, 0.0)
        c.set_source(g); c.fill()
    cairo(F, h)
    return F


AYNA_CAM = (590, 360, 950, 920)


@functools.lru_cache(None)
def sokak_spr():
    """Kasaba sokağı, sabah: sıra evler (ahşap iskelet), han tabelası, arnavut kaldırımı, uzak kule."""
    def f(c):
        r = random.Random(21)
        g = KG.cairo.LinearGradient(0, 0, 0, 900)
        g.add_color_stop_rgb(0, 0.56, 0.72, 0.9); g.add_color_stop_rgb(1, 0.98, 0.88, 0.72)
        c.rectangle(0, 0, 1080, 1920); c.set_source(g); c.fill()
        KG.daire(c, 860, 300, 70); c.set_source_rgba(1, 0.97, 0.85, 0.9); c.fill()
        for k in range(5):                                      # bulut
            KG.elips(c, 160 + k * 60, 330 + (k % 2) * 16, 80, 26); c.set_source_rgba(1, 1, 1, 0.55); c.fill()
        # uzak çatılar + kule
        for bx in range(-40, 1100, 140):
            bh = 120 + r.random() * 120
            c.move_to(bx, 820); c.line_to(bx, 820 - bh); c.line_to(bx + 70, 820 - bh - 60); c.line_to(bx + 140, 820 - bh)
            c.line_to(bx + 140, 820); c.close_path(); c.set_source_rgba(0.62, 0.6, 0.66, 1); c.fill()
        c.rectangle(700, 380, 70, 440); c.set_source_rgba(0.58, 0.56, 0.62, 1); c.fill()
        c.move_to(690, 380); c.line_to(735, 300); c.line_to(780, 380); c.close_path(); c.fill()
        # sıra evler
        renkler = [(214, 196, 166), (196, 170, 140), (220, 206, 180), (190, 160, 130)]
        for k, (x0, x1) in enumerate(((-30, 300), (300, 640), (640, 900), (900, 1120))):
            top = 560 + (k % 2) * 50
            c.move_to(x0 - 10, top); c.line_to((x0 + x1) / 2, top - 170); c.line_to(x1 + 10, top); c.close_path()
            han.fill(c, (110, 60, 44), lw=3)
            c.rectangle(x0, top, x1 - x0, 1250 - top); han.fill(c, renkler[k], lw=3)
            for xx in np.linspace(x0 + 12, x1 - 12, 3):
                c.rectangle(xx - 10, top, 20, 1250 - top); han.fill(c, (84, 54, 34), lw=1.6)
            c.rectangle(x0, top + 240, x1 - x0, 20); han.fill(c, (84, 54, 34), lw=1.6)
            for wx in np.linspace(x0 + 70, x1 - 70, 2):         # pencereler (gündüz: koyu cam + gök yansıması)
                c.rectangle(wx - 42, top + 70, 84, 110); han.fill(c, (60, 70, 90), (70, 46, 30), 5)
                c.move_to(wx - 38, top + 170); c.line_to(wx + 20, top + 74)
                c.set_source_rgba(1, 1, 1, 0.25); c.set_line_width(10); c.stroke()
                c.rectangle(wx - 50, top + 180, 100, 14); han.fill(c, (110, 74, 44), lw=1.4)
                for j in range(4):                              # saksı çiçekleri
                    KG.daire(c, wx - 36 + j * 24, top + 176, 9)
                    c.set_source_rgba(*[(0.9, 0.3, 0.3), (0.95, 0.8, 0.3), (0.85, 0.4, 0.7), (0.95, 0.95, 0.9)][j], 1)
                    c.fill()
            dx = (x0 + x1) / 2
            c.move_to(dx - 55, 1250); c.line_to(dx - 55, 1070); c.curve_to(dx - 55, 1010, dx + 55, 1010, dx + 55, 1070)
            c.line_to(dx + 55, 1250); c.close_path(); han.fill(c, (92, 58, 34), lw=3)
        # zemin: kaldırım
        c.rectangle(0, 1250, 1080, 670); c.set_source_rgb(0.5, 0.46, 0.42); c.fill()
        for j, yy in enumerate(range(1262, 1920, 34)):
            hh = 30 + (yy - 1250) * 0.05
            off = (j % 2) * 30
            for xx in range(-60 + off, 1100, 60 + int((yy - 1250) * 0.06)):
                KG.elips(c, xx, yy, 26 + (yy - 1250) * 0.02, hh * 0.4)
                v = 0.52 + 0.08 * r.random()
                c.set_source_rgba(v, v * 0.95, v * 0.9, 1); c.fill_preserve()
                c.set_source_rgba(0.3, 0.28, 0.26, 0.5); c.set_line_width(1.5); c.stroke()
    return KG.ciz(f)


@functools.lru_cache(None)
def vitrin_spr():
    """Dükkân vitrini (cepheden): büyük cam, raflarda şişeler/kitaplar; cam koyu, gök yansıyor."""
    def f(c):
        r = random.Random(5)
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgb(0.62, 0.54, 0.44); c.fill()
        han._ahsap_doku(c, 0, 0, 1080, 1300, (150, 110, 70), 80, r, dik=True)
        c.rectangle(40, 330, 1000, 70); han.fill(c, (70, 40, 26), lw=3)           # tabela kirişi
        for k in range(6):
            KG.daire(c, 120 + k * 170, 365, 10); c.set_source_rgba(0.85, 0.7, 0.3, 1); c.fill()
        c.rectangle(60, 430, 960, 820); han.fill(c, (64, 40, 24), lw=4)           # çerçeve
        g = KG.cairo.LinearGradient(0, 450, 0, 1230)
        g.add_color_stop_rgb(0, 0.2, 0.24, 0.3); g.add_color_stop_rgb(1, 0.1, 0.11, 0.14)
        c.rectangle(84, 452, 912, 776); c.set_source(g); c.fill()
        for ry in (690, 960):                                                     # raflar + mallar
            c.rectangle(84, ry, 912, 16); han.fill(c, (90, 60, 36), lw=1.6)
            x = 110
            while x < 960:
                tip = r.random()
                if tip < 0.45:
                    hh = 70 + r.random() * 70
                    col = [(0.3, 0.55, 0.4), (0.5, 0.3, 0.5), (0.7, 0.5, 0.2), (0.3, 0.4, 0.7)][r.randrange(4)]
                    c.rectangle(x, ry - hh, 34, hh); c.set_source_rgba(*col, 0.85); c.fill()
                    c.rectangle(x + 10, ry - hh - 22, 14, 22); c.set_source_rgba(*col, 0.85); c.fill()
                    x += 52
                elif tip < 0.8:
                    for j in range(3):
                        hh = 90 + r.random() * 30
                        c.rectangle(x + j * 22, ry - hh, 20, hh)
                        c.set_source_rgba(*[(0.55, 0.2, 0.15), (0.2, 0.3, 0.45), (0.45, 0.35, 0.15)][j], 0.9); c.fill()
                    x += 80
                else:
                    KG.elips(c, x + 40, ry - 40, 40, 40); c.set_source_rgba(0.75, 0.6, 0.35, 0.8); c.fill()
                    x += 96
        c.rectangle(540, 430, 14, 820); han.fill(c, (64, 40, 24), lw=1.6)        # orta kayıt
        c.rectangle(40, 1250, 1000, 50); han.fill(c, (80, 52, 32), lw=3)          # denizlik
        c.rectangle(0, 1300, 1080, 620); c.set_source_rgb(0.5, 0.46, 0.42); c.fill()
        for yy in range(1310, 1920, 40):
            c.move_to(0, yy); c.line_to(1080, yy); c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(2); c.stroke()
    return KG.ciz(f)


VITRIN_CAM = (84, 452, 996, 1228)


def vitrin_maske():
    m = dikdortgen_maske(*VITRIN_CAM)
    m[:, 540:554] = 0
    for ry in (690, 960):
        m[ry:ry + 16] *= 0.3
    return m


@functools.lru_cache(None)
def bar_bg():
    F = han.han_ic_spr().copy()
    han.ates(F, 0.0, 190, 1080, 170, 150)
    k = F[200:1440, 380:1080]
    im = Image.fromarray(KG.bitir(k.copy())).resize((W, H), Image.BICUBIC)
    a = ndimage.gaussian_filter(np.asarray(im).astype(np.float32) / 255, (7, 7, 0))
    out = np.ones((H, W, 4), np.float32)
    out[..., :3] = a[..., :3] * np.array((0.95, 0.92, 0.9), np.float32)     # sabah: daha az kızıl
    return out


@functools.lru_cache(None)
def bar_yakin_bg():
    return bulanik(bar_bg().copy(), 10)


@functools.lru_cache(None)
def sokak_yakin_bg(x0, y0, w):
    return yakin_bg(sokak_spr(), x0, y0, w, 8, 0.8)


# ---------------------------------------------------------------- Umay
def umay_P(t, i=None, kos=None, egik=0.0, gozyasi=0.0, endise=1.0, el=None):
    """Umay pozu (ayakta, sola bakar). kos: koşu evresi (None = duruş)."""
    ag = seviye(i, t) if i else 0.0
    blink = 0.0 if (t * 0.41 % 1.0) < 0.04 else 1.0
    P = han._poz(ayakta=True, kalca_y=0, egim=3 + egik + 1.5 * math.sin(t * 1.6), bas=-2 + egik * 0.6,
                 goz=blink, agiz=0.5 * ag, kas_endise=endise, gozyasi=gozyasi)
    P["yakin"] = (24, -40)
    P["uzak"] = (6, -46)
    P["orgu_dx"] = 6 * math.sin(t * 2.2)
    P["etek_dx"] = 4 * math.sin(t * 1.7)
    if kos is not None:
        w = 2 * math.pi * kos
        P["adim"] = kos
        P["yakin"] = (40 + 60 * math.sin(w), -90 - 30 * abs(math.cos(w)))
        P["uzak"] = (40 - 60 * math.sin(w), -90 - 30 * abs(math.cos(w)))
        P["egim"] = 10
        P["orgu_dx"] = 18 + 8 * math.sin(w * 2)
        P["etek_dx"] = 14 + 6 * math.sin(w * 2)
        P["dy"] = -8 * abs(math.sin(w))
    if el:
        P["yakin"] = el
    return P


def umay_ciz(F, x, ayak_y, s, P, t, isik=0.0):
    """ayak_y: ayakların bastığı y (dünya)."""
    y = ayak_y + 140 * s

    def f(c):
        han.kisi_arka(c, x, y, s, -1, "umay", P, 0.0, isik, t)
        han.kisi_on(c, x, y, s, -1, "umay", P, 0.0, isik, t)
    cairo(F, f)


def umay_bas(x, ayak_y, s):
    """Umay baş merkezi (yaklaşık, dünya)."""
    return x - 18 * s, ayak_y + 140 * s - 685 * s


def umay_yakin(F, t, i, gozyasi=0.0, endise=1.0, egik=0.0):
    """Umay yakın plan: baş y ~700, yüz solda (Kayra'ya bakar)."""
    s = 2.35
    P = umay_P(t, i, gozyasi=gozyasi, endise=endise, egik=egik)
    ax = 640
    ay = 700 + 685 * s - 140 * s
    umay_ciz(F, ax, ay, s, P, t, 0.0)


# ---------------------------------------------------------------- 0) soğuk açılış: vitrin
def s_soguk(t, n):
    return dizi.soguk_acilis(t, n, s_vitrin, DON + 1.6, DON + 2.4, M["once"], "%93", "SENKRONİZASYON DÜŞTÜ",
                             renk=(200, 140, 255), cubuk=(94, 93, 100, "SENK %{}", MOR),
                             odak=(VX0 + V_HIZ * 1.2 + R_DX + 20, 900, 1.35), yazi_y=520, cubuk_y=1050, gecis="beyaz")


# ---------------------------------------------------------------- 1) oda: ayna
KX_A, KY_A, KS_A = 300, 1050, 1.0          # geniş: Kayra (kalça)
RX_A, RY_A, RS_A = 800, 965, 0.8           # aynadaki yansıma
YIKA0, YIKA1 = HOOK, HOOK + 0.9            # yüz yıkama
AYNA_K01 = C["K01"][0] - 0.2
AYNA_YANS = C["K01"][0] + C["K01"][1] - 0.4   # yansıma yakın (geç kalır)


def kayra_ayna_P(t, gec=0.0):
    u = t - gec
    P = K3.poz("dinlen", govde=2 + math.sin(u * 2.0), boyun=-2, bas=0)
    y = ease(ramp(u, YIKA0 - 0.2, YIKA0 + 0.15)) * (1 - ease(ramp(u, YIKA1 - 0.2, YIKA1 + 0.2)))
    if y > 0:
        P["govde"] += 10 * y
        P["boyun"] += 6 * y
        P["bas"] += 6 * y
        P = K3.karis(P, dict(P, f_omuz=96, f_dirsek=150, b_omuz=90, b_dirsek=150), y)
    P["bas"] += 4 * math.sin(u * 0.9) * ramp(u, C["K01"][0], C["K01"][0] + 0.5)
    return P


def damlalar(F, t, x, y, t0, adet=10):
    def f(c):
        r = random.Random(3)
        for k in range(adet):
            d = t - t0 - k * 0.05
            if 0 <= d < 0.8:
                xx = x + r.uniform(-50, 50)
                yy = y + 600 * d * d + r.uniform(0, 20)
                KG.elips(c, xx, yy, 4, 7); c.set_source_rgba(0.8, 0.92, 1, 0.8 * (1 - d / 0.8)); c.fill()
    cairo(F, f)


def s_ayna(t, n):
    yakin = AYNA_K01 <= t < AYNA_YANS
    yans = t >= AYNA_YANS
    i = aktif(t, ["K01"])
    if not (yakin or yans):
        F = oda_sabah_spr().copy()
        P = kayra_ayna_P(t)
        P2 = kayra_ayna_P(t, 0.3)

        def yansima(L):
            kayra_ciz(L, RX_A, RY_A, RS_A, P2, "sakin", "duz", (0.9, -0.05), goz_kirp(t - 0.3, 2), ters=False,
                      tt=t, zemin=False, golge=None, karanlik=0.05, isik=GUN_ISIK, parilti=False)
        yansit(F, yansima, dikdortgen_maske(*AYNA_CAM), 0.62)
        kayra_ciz(F, KX_A, KY_A, KS_A, P, "sakin", "duz", (0.9, -0.05), goz_kirp(t, 2) or t < YIKA1, ter=False,
                  ters=True, tt=t, zemin=False, karanlik=0.04, isik=GUN_ISIK,
                  nokta_isik=(100, 600, (255, 230, 180), 0.35, 1100))
        if YIKA0 <= t < YIKA1 + 0.8:
            hx, hy = el(KX_A, KY_A, KS_A, P)
            damlalar(F, t, hx, hy, YIKA1 - 0.3)
        han.isik_parla(F, 120, 620, 380, (255, 230, 170), 0.18)
        im = post(F, n)
        im = kamera(im, 1.08 + 0.05 * ramp(t, HOOK, AYNA_K01), 560, 900)
        im = dizi.geri_sar(im, t, HOOK, "BU SABAH")
        bar = SENK94 - 0.05
        pl = ilerleme_panel(t, "S01", "◆  SİSTEM  ◆", "Senkronizasyon:", 94 * ease(ramp(t, bar, bar + 0.5)), 100,
                            "%94", MOR, y=1010, ust_bas=44, bar_a=ramp(t, bar - 0.1, bar + 0.1),
                            son=AYNA_K01 - 0.02)
        return ui(im, t, panel=pl)
    # yakın: omuz üstü, aynada yüz yüze (yansıma geç kalır)
    F = yakin_bg(oda_sabah_spr(), 360, 380, 640, 6)
    P = kayra_ayna_P(t)
    gec = 0.35
    P2 = kayra_ayna_P(t, gec)
    i2 = aktif(t - gec, ["K01"])
    ag2 = konus(i2, t - gec, "o", "duz") if i2 else "duz"
    rx, ry, rs = 860, 1290, 1.4
    if yans:
        ag2 = "duz"

    def yansima(L):
        kayra_ciz(L, rx, ry, rs, P2, "sakin", ag2, (0.0, 0.05) if yans else (0.9, -0.05),
                  goz_kirp(t - gec, 6) and not yans, ters=False, tt=t, zemin=False, golge=None, karanlik=0.05,
                  isik=GUN_ISIK, parilti=False)
    cam = dikdortgen_maske(600, 250, 1080, 1500)
    yansit(F, yansima, cam, 0.7)
    if not yans:
        kayra_yakin(F, t, i, "sakin" if t < wt("K01", 3) else "korku", (0.95, -0.05), x=300, y=1440, s=1.75,
                    ni=(0, 500, (255, 230, 180), 0.3, 1200))
    im = post(F, n)
    if yans:
        z = 1.3 + 0.25 * ease(ramp(t, AYNA_YANS, M["tezgah"]))
        im = kamera(im, z, 840, 760)
    else:
        im = kamera(im, 1.0 + 0.03 * ramp(t, AYNA_K01, AYNA_YANS), 560, 820)
    return ui(im, t)


# ---------------------------------------------------------------- 2) tezgâh: sandık
TEZ_Y = 1105
HX, HFEET, HS = 800, 1475, 1.0
KX_T, KY_T, KS_T = 300, 1210, 0.9
K02_YAKIN = C["K02"][0] - 0.2
SANDIK_X = 640


def tezgah_ciz(c, x0=560):
    c.rectangle(x0, TEZ_Y + 20, W - x0 + 10, H - TEZ_Y); han.fill(c, (96, 60, 34), lw=3)
    for xx in range(x0 + 40, W, 120):
        c.rectangle(xx, TEZ_Y + 70, 90, 600); c.set_source_rgba(0, 0, 0, 0.14); c.set_line_width(3); c.stroke()
    c.rectangle(x0 - 30, TEZ_Y - 6, W - x0 + 40, 34); han.fill(c, (140, 92, 52), lw=2.4)
    c.move_to(x0 - 26, TEZ_Y - 3); c.line_to(W, TEZ_Y - 3)
    c.set_source_rgba(1, 0.85, 0.6, 0.45); c.set_line_width(4); c.stroke()


def _loc(wx, wy, x=HX, y=HFEET, s=HS, yon=-1):
    return ((wx - x) / (s * yon), (wy - y) / s + 300)


def sandik_konum(t):
    """Salim sandığı kucağında getirir, 'sandık' kelimesinde tezgâha koyar."""
    u = ease(ramp(t, SANDIK_IN - 0.55, SANDIK_IN))
    x = lerp(700, SANDIK_X, u)
    y = lerp(TEZ_Y - 120, TEZ_Y, u)
    return x, y


def hanci_P(t):
    ag = seviye("G01", t)
    P = han._poz(ayakta=True, kalca_y=0, egim=5 + 2 * math.sin(t * 1.1), bas=4 + 3 * math.sin(t * 1.7),
                 goz=0.0 if (t * 0.31 % 1.0) < 0.05 else 1.0, agiz=0.55 * ag)
    sx, sy = sandik_konum(t)
    birak = ease(ramp(t, SANDIK_IN + 0.15, SANDIK_IN + 0.6))
    P["yakin"] = _loc(sx - 120 + 60 * birak, sy - 100 - 40 * birak)
    P["uzak"] = _loc(sx + 120, sy - 110)
    if birak > 0:
        P["yakin"] = (lerp(P["yakin"][0], 110, birak), lerp(P["yakin"][1], -120, birak))
        P["uzak"] = (lerp(P["uzak"][0], 150, birak), lerp(P["uzak"][1], _loc(0, TEZ_Y)[1] - 10, birak))
        P["egim"] += 4 * (1 - birak)
    return P


def s_tezgah(t, n):
    if t >= K02_YAKIN:
        return s_k02(t, n)
    F = bar_bg().copy()
    han.isik_parla(F, 540, 480, 420, (255, 220, 170), 0.16)
    Ph = hanci_P(t)
    cairo(F, lambda c: han.kisi_arka(c, HX, HFEET, HS, -1, "hanci", Ph, 0.0, 0.5, t))
    sx, sy = sandik_konum(t)

    def tez(c):
        tezgah_ciz(c)
        han._es_s(c, "kupa_bos", 990, TEZ_Y - 4, 1.2, 0.0)
        sandik_ciz(c, sx, sy, 0.62, 0.0, None)
    cairo(F, tez)
    cairo(F, lambda c: han.kisi_on(c, HX, HFEET, HS, -1, "hanci", Ph, 0.0, 0.5, t))
    P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-2 + 4 * ramp(t, SANDIK_IN - 0.4, SANDIK_IN))
    bak = (0.75, -0.15) if t < SANDIK_IN - 0.5 else (0.6, 0.3)
    kayra_ciz(F, KX_T, KY_T, KS_T, P, "sakin", "duz", bak, goz_kirp(t, 4), ter=False, ters=True, tt=t, zemin=False,
              karanlik=0.08, isik=(200, 160, 132), nokta_isik=(540, 400, (255, 220, 170), 0.3, 1000))
    im = post(F, n)
    im = kamera(im, 1.0 + 0.05 * ramp(t, M["tezgah"], K02_YAKIN), 600, 950, *sarsinti(t, SANDIK_IN, 0.25, 10))
    im = vflas(im, t, M["tezgah"], 0.5, 0.2)
    return ui(im, t)


def s_k02(t, n):
    F = bar_yakin_bg().copy()
    han.isik_parla(F, 540, 400, 500, (255, 220, 170), 0.12)
    i = aktif(t, ["K02"])
    P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-3, bas=lerp(-2, 6, ease(ramp(t, C["K02"][0] + 0.6,
                                                                                         C["K02"][0] + 1.2))))
    bak = sw(t, [(0, (0.7, 0.35)), (C["K02"][0] + 1.0, (0.85, 0.0))])
    kayra_yakin(F, t, i, "sok" if t > C["K02"][0] + 0.7 else "sakin", bak, P=P, acik="fisilti",
                isik=(200, 160, 132), ni=(1000, 900, (255, 210, 150), 0.25, 1000))
    im = post(F, n)
    im = kamera(im, 1.0 + 0.05 * ramp(t, K02_YAKIN, M["kilit"]), 480, 760)
    return ui(im, t)


# ---------------------------------------------------------------- 3) kilit: 87
def kod_t(t):
    a = 8 * ease(ramp(t, RAKAM8 - 0.25, RAKAM8 + 0.25))
    b = 7 * ease(ramp(t, RAKAM7 - 0.25, RAKAM7 + 0.2))
    return (a, b)


@functools.lru_cache(None)
def kilit_bg():
    F = bar_yakin_bg().copy()
    cairo(F, lambda c: (c.rectangle(0, 1250, 1080, 670), han.fill(c, (130, 86, 50), lw=0)))
    return F


def s_kilit(t, n):
    if KILIT_K03_YAKIN <= t < C["S03"][0] - 0.05:
        F = bar_yakin_bg().copy()
        i = aktif(t, ["K03"])
        P = K3.poz("dinlen", govde=2 + math.sin(t * 2.0), boyun=2, bas=6)
        kayra_yakin(F, t, i, "korku", (0.6, 0.45), P=P, acik="fisilti", isik=(200, 160, 132),
                    ni=(900, 1300, (255, 220, 160), 0.35, 900))
        im = post(F, n)
        im = kamera(im, 1.04 + 0.04 * ramp(t, KILIT_K03_YAKIN, C["S03"][0]), 470, 760)
        if t >= wt("K03", 3) - 0.1:
            im = yuzen_yazi(im, t, wt("K03", 3) - 0.1, 830, 600, "Sv 87", (255, 220, 120), 60, "eski seviye", 1.4)
        return ui(im, t)
    F = kilit_bg().copy()
    kap = ease(ramp(t, KAPAK, KAPAK + 0.8))
    isik = ramp(t, KAPAK + 0.2, KAPAK + 0.9)
    kod = kod_t(t) if t < C["S03"][0] else (8.0, 7.0)
    cairo(F, lambda c: sandik_ciz(c, 540, 1240, 2.0, kap, kod, isik, t))
    if isik > 0:
        han.toz(F, t, 30, (255, 230, 170), (200, 500, 880, 900))
    if KLIK <= t < KLIK + 0.3:
        ekle(F, isik_spr(120, (255, 240, 200), 1.0), 540, 900, 1 - ramp(t, KLIK, KLIK + 0.3))
    im = post(F, n)
    z = 1.0 + 0.04 * ramp(t, M["kilit"], KILIT_K03_YAKIN)
    if t >= C["S03"][0]:
        z = 1.0 + 0.18 * ease(ramp(t, KAPAK + 0.3, M["gunluk"]))
    im = kamera(im, z, 540, 900, *sarsinti(t, KLIK, 0.2, 6))
    pl = None
    if t < C["S03"][0]:
        pl = panel("S02", t, 640, "◆  KİLİTLİ  ◆", (("Kilit şifresi", 46, (255, 255, 255)),
                                                    ("gerekli.", 46, (255, 210, 120))), ALTIN, 210,
                   son=KILIT_K03_YAKIN - 0.05)
    else:
        pl = None
    im = ui(im, t, panel=pl)
    if t >= C["S03"][0]:
        im = yuzen_yazi(im, t, KLIK, 540, 580, "✓ KİLİT AÇILDI", (150, 255, 180), 56, None, 1.9)
    return im


# ---------------------------------------------------------------- 4) günlük
GUNLUK_SATIR = [("Bunu okuyorsan...", (0, 1), 610), ("ben", (2, 2), 720), ("başaramadım.", (3, 3), 720),
                ("Mezarlığa git.", (4, 5), 840)]


@functools.lru_cache(None)
def gunluk_bg():
    def f(c):
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgb(0.22, 0.13, 0.07); c.fill()
        han._ahsap_doku(c, 0, 0, 1080, 1920, (88, 56, 32), 90, random.Random(3))
        # açık defter (iki sayfa)
        c.rectangle(40, 470, 1000, 900); han.fill(c, (110, 36, 32), lw=3)
        for x0, x1, sg in ((60, 540, -1), (540, 1020, 1)):
            c.move_to(x0, 490); c.line_to(x1, 490); c.line_to(x1, 1350); c.line_to(x0, 1350); c.close_path()
            g = KG.cairo.LinearGradient(x0, 0, x1, 0)
            if sg < 0:
                g.add_color_stop_rgb(0, 0.72, 0.64, 0.5); g.add_color_stop_rgb(1, 0.58, 0.5, 0.38)
            else:
                g.add_color_stop_rgb(0, 0.58, 0.5, 0.38); g.add_color_stop_rgb(1, 0.72, 0.64, 0.5)
            c.set_source(g); c.fill()
        for yy in range(560, 1340, 60):
            c.move_to(90, yy); c.line_to(510, yy); c.set_source_rgba(0.5, 0.4, 0.3, 0.25); c.set_line_width(1.5); c.stroke()
        c.move_to(540, 490); c.line_to(540, 1350); c.set_source_rgba(0.3, 0.2, 0.1, 0.6); c.set_line_width(4); c.stroke()
        for k in range(9):                                      # lekeler, yaşlanma
            r = random.Random(k)
            KG.elips(c, r.uniform(100, 980), r.uniform(520, 1320), r.uniform(10, 40), r.uniform(8, 30))
            c.set_source_rgba(0.5, 0.35, 0.2, 0.12); c.fill()
    return KG.ciz(f)


def gunluk_yazi(im, t, imza=0.0):
    im = im.convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = fnt(FI, 50)
    x = 96
    for metin, (k0, k1), y in GUNLUK_SATIR:
        a = ease(ramp(t, wt("K04", k0) - 0.08, wt("K04", k0) + 0.25))
        if metin == "başaramadım.":
            x = 96 + f.getlength("ben ")
        elif metin == "ben" or metin.startswith("Bunu") or metin.startswith("Mezar"):
            x = 96
        if a > 0:
            col = (150, 20, 16) if metin.startswith("Mezar") else (52, 30, 18)
            d.text((x, y), metin, font=f, fill=col + (int(235 * a),))
    if imza > 0:
        d.text((300, 960), "— K.", font=fnt(FI, 60), fill=(52, 30, 18, int(235 * imza)))
    im.alpha_composite(lay)
    return im.convert("RGB")


def s_gunluk(t, n):
    if C["K05"][0] - 0.2 <= t < C["K05"][0] + C["K05"][1] + 0.1:
        F = bar_yakin_bg().copy()
        i = aktif(t, ["K05"])
        P = K3.poz("dinlen", govde=-2 + math.sin(t * 2.0), boyun=-2, bas=2)
        P = K3.karis(P, dict(P, f_omuz=40, f_dirsek=120, el_f="acik_yukari"),
                     ease(ramp(t, C["K05"][0] + 0.4, C["K05"][0] + 0.9)))
        kayra_yakin(F, t, i, "sok", (0.5, 0.45), P=P, acik="fisilti", isik=(200, 160, 132),
                    ni=(900, 1300, (255, 220, 160), 0.3, 900))
        im = post(F, n)
        im = kamera(im, 1.06 + 0.05 * ramp(t, C["K05"][0], M["sokak"]), 470, 760)
        return ui(im, t)
    F = gunluk_bg().copy()
    harita_a = ease(ramp(t, wt("K04", 4) - 0.3, wt("K04", 4) + 0.2))
    cairo(F, lambda c: harita_ciz(c, 780, 900, 1.15, t, harita_a, 1.0))
    im = post(F, n, 0.2)
    imza = ramp(t, C["K05"][0] + C["K05"][1] + 0.1, C["K05"][0] + C["K05"][1] + 0.3)
    im = gunluk_yazi(im, t, imza)
    if t < C["K05"][0]:
        u = ease(ramp(t, wt("K04", 4) - 0.2, wt("K04", 5) + 0.3))
        im = kamera(im, lerp(1.08, 1.4, u), lerp(330, 820, u), lerp(800, 860, u))
    else:
        im = kamera(im, 1.35, 330, 820)
    im = vflas(im, t, M["gunluk"], 0.4, 0.25, (255, 230, 180))
    return ui(im, t)


# ---------------------------------------------------------------- 5) sokak: Umay
KX_S, KY_S, KS_S = 330, 1320, 0.8          # Kayra (kalça)
UX_S, UAY_S, US_S = 720, 1690, 0.95         # Umay durduğu yer (ayak)


def umay_sokak_x(t):
    return lerp(1250, UX_S, ease(ramp(t, UMAY_GEL, UMAY_GEL + 1.0) ** 0.8))


def kayra_sokak_P(t, harita=0.0):
    tc = t - M["sokak"]
    if t < M["sokak"] + 0.7:
        P = K3.yuru(tc / 1.05)
    else:
        P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-4)
    if harita > 0:
        hedef = (KX_S + 230, KY_S - 300)
        P = K3.karis(P, kol_ik(P, KX_S, KY_S, KS_S, hedef), harita)
    return P


def s_sokak(t, n):
    i_u = aktif(t, ["U01", "U02", "U03"])
    # yakın planlar
    if KOLYE_YAKIN <= t < U02_YAKIN:
        return s_kolye(t, n)
    if U02_YAKIN <= t < K06_YAKIN:
        F = sokak_yakin_bg(520, 600, 560).copy()
        umay_yakin(F, t, i_u, endise=1.0)
        im = post(F, n)
        im = kamera(im, 1.0 + 0.04 * ramp(t, U02_YAKIN, K06_YAKIN), 560, 820)
        return ui(im, t)
    if K06_YAKIN <= t < S04_GENIS:
        F = sokak_yakin_bg(100, 600, 560).copy()
        i = aktif(t, ["K06"])
        P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-2)
        kayra_yakin(F, t, i, "sok" if t < wt("K06", 3) else "korku", (0.85, 0.05), P=P, kolye=True,
                    ni=(900, 300, (255, 240, 210), 0.3, 1400))
        im = post(F, n)
        im = kamera(im, 1.0 + 0.04 * ramp(t, K06_YAKIN, S04_GENIS), 480, 780)
        return ui(im, t)
    if HARITA_YAKIN <= t < U03_YAKIN:
        return s_harita(t, n)
    if U03_YAKIN <= t < SOK_K:
        F = sokak_yakin_bg(520, 600, 560).copy()
        F[..., :3] *= np.array((0.82, 0.86, 0.98), np.float32)
        gy = ease(ramp(t, C["U03"][0] + 0.6, C["U03"][0] + 2.4))
        umay_yakin(F, t, i_u, gozyasi=gy, endise=1.6, egik=4 * ease(ramp(t, C["U03"][0], C["U03"][0] + 1.0)))
        im = post(F, n)
        im = kamera(im, 1.04 + 0.12 * ease(ramp(t, U03_YAKIN, SOK_K)), 560, 760)
        return ui(im, t)
    if SOK_K <= t:
        F = sokak_yakin_bg(100, 600, 560).copy()
        F[..., :3] *= np.array((0.8, 0.84, 0.98), np.float32)
        P = K3.poz("dinlen", govde=-4, boyun=-6, bas=-4)
        kayra_yakin(F, t, None, "sok", (0.9, 0.0), P=P, kolye=True, karanlik=0.12,
                    ni=(900, 300, (200, 220, 255), 0.25, 1400))
        im = post(F, n)
        im = kamera(im, 1.12 + 0.06 * ramp(t, SOK_K, VIT), 480, 760, *sarsinti(t, SOK_K, 0.4, 14))
        im = vflas(im, t, SOK_K, 0.6, 0.3, (40, 0, 0))
        return ui(im, t)
    # geniş: sokak (Umay koşarak gelir; S04 görevi; harita)
    F = sokak_spr().copy()
    harita = ease(ramp(t, M["harita"], M["harita"] + 0.5)) if t >= M["harita"] else 0.0
    P = kayra_sokak_P(t, harita)
    kx = lerp(160, KX_S, ease(ramp(t, M["sokak"], M["sokak"] + 0.7)))
    kayra_ciz(F, kx, KY_S, KS_S, P, "sakin" if t < UMAY_GEL + 0.4 else "sok", "duz", (0.9, -0.05), goz_kirp(t, 3),
              ter=False, ters=True, tt=t, karanlik=0.04, isik=GUN_ISIK, nokta_isik=(900, 300, (255, 240, 210), 0.3, 1400))
    gx, gy = gogus(kx, KY_S, KS_S, P)
    cairo(F, lambda c: kolye_ciz(c, gx, gy, 0.5 * KS_S, 1.0, t))
    ux = umay_sokak_x(t)
    kos = (t - UMAY_GEL) / 0.42 if t < UMAY_GEL + 1.0 else None
    Pu = umay_P(t, i_u, kos=kos)
    if harita > 0:
        Pu["bas"] = 6
    umay_ciz(F, ux, UAY_S, US_S, Pu, t)
    if harita > 0:
        hx, hy = el(kx, KY_S, KS_S, P)
        cairo(F, lambda c: harita_ciz(c, hx + 40, hy - 40, 0.42 * harita, t, 1.0, harita))
    im = post(F, n)
    im = kamera(im, 1.02 + 0.03 * ramp(t, M["sokak"], KOLYE_YAKIN), 540, 1100)
    im = vflas(im, t, M["sokak"], 0.5, 0.25)
    pl = None
    if S04_GENIS <= t < M["harita"]:
        if t < GOREV_BAR - 0.05:
            pl = panel("S04", t, 640, "◆  YENİ GÖREV  ◆", (("Yeni görev:", 40, (255, 230, 170)),
                                                          ("Kolyeyi onar.", 50, (255, 255, 255))), ALTIN, 220)
        else:
            pl = ilerleme_panel(t, "S04", "◆  YENİ GÖREV  ◆", "Kolyeyi onar.",
                                185, 500, "185/500 Eld", ALTIN, y=640, ust_bas=44)
    return ui(im, t, panel=pl)


@functools.lru_cache(None)
def kolye_bg():
    def f(c):
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgb(0.55, 0.42, 0.32); c.fill()
        for k in range(40):                     # tunik dokusu
            c.move_to(0, 200 + k * 48); c.curve_to(400, 180 + k * 48, 700, 230 + k * 48, 1080, 200 + k * 48)
            c.set_source_rgba(0, 0, 0, 0.06); c.set_line_width(6); c.stroke()
        c.move_to(300, 0); c.curve_to(420, 300, 660, 300, 780, 0); c.close_path()
        han.fill(c, (226, 176, 140), lw=3)      # boyun/yaka açıklığı
    return KG.ciz(f)


def s_kolye(t, n):
    """Ara plan: çatlak kolye (göğüste), kızıl sızıntı nabız atar."""
    F = kolye_bg().copy()
    cairo(F, lambda c: kolye_ciz(c, 540, 900, 4.2, 1.0, t))
    ekle(F, isik_spr(160, (255, 60, 40), 0.9), 545, 900, 0.35 + 0.25 * math.sin(t * 5))
    im = post(F, n)
    im = kamera(im, 1.0 + 0.1 * ease(ramp(t, KOLYE_YAKIN, U02_YAKIN)), 540, 900)
    im = vflas(im, t, KOLYE_YAKIN, 0.5, 0.2, (255, 200, 200))
    return ui(im, t)


def s_harita(t, n):
    """Ara plan: Kayra haritayı tutar; kırmızı X (mezarlık) nabız atar."""
    F = sokak_yakin_bg(300, 900, 480).copy()
    cairo(F, lambda c: harita_ciz(c, 540, 860, 2.0, t, 1.0, 1.0))
    ekle(F, isik_spr(140, (255, 40, 30), 0.9), 540 + 2.0 * 80, 860 - 2.0 * 30, 0.3 + 0.2 * math.sin(t * 7))
    im = post(F, n)
    im = kamera(im, 1.0 + 0.15 * ease(ramp(t, HARITA_YAKIN, U03_YAKIN)), 660, 820)
    return ui(im, t)


# ---------------------------------------------------------------- 6) vitrin: yansıma durur
VX0, VS, V_HIP = 120, 0.85, 1520       # gerçek Kayra: yürür (kalça)
R_DX, R_HIP, RS = 60, 1220, 0.8        # camdaki yansıma: sağa-yukarı kayık (açılı cam)
V_HIZ = 270
K_DUR = DON + 1.4                        # gerçek Kayra bir-iki adım daha atar, sonra durur


def vitrin_kayra_x(t):
    return VX0 + V_HIZ * (min(t, K_DUR) - VIT)


def yansima_x(t):
    return VX0 + V_HIZ * (min(t, DON) - VIT) + R_DX


def s_vitrin(t, n):
    F = vitrin_spr().copy()
    x0, y0, x1, y1 = VITRIN_CAM
    F[y0:y1, x0:x1, :3] *= 0.62                       # dükkân içi loş: yansıma okunsun
    han.isik_parla(F, 900, 200, 600, (255, 240, 210), 0.12)
    kx = vitrin_kayra_x(t)
    if t < K_DUR:
        P = K3.yuru((t - VIT) / 1.05)
    else:
        P = K3.poz("dinlen", govde=-2, boyun=-4, bas=-4 * ease(ramp(t, K_DUR, K_DUR + 0.5)))
    don = ease(ramp(t, DON + 1.0, DON + 1.9))        # yansıma kameraya döner
    rx = yansima_x(t)
    Pr = K3.yuru((t - VIT) / 1.05) if t < DON else K3.poz("dinlen", govde=0, boyun=-2, bas=lerp(0, -4, don))

    def yansima(L):
        kayra_ciz(L, rx, R_HIP, RS, Pr, "sakin", "duz", (lerp(0.9, 0.0, don), lerp(-0.05, 0.05, don)),
                  False, ters=True, tt=t, zemin=False, golge=None, karanlik=0.0, isik=(200, 210, 255),
                  parilti=False)
    yansit(F, yansima, vitrin_maske(), 0.8, (0.8, 0.9, 1.1))
    if don > 0.4:
        gx, gy = K3.nokta(rx, R_HIP, RS, Pr, "goz", True)
        ekle(F, isik_spr(30, (255, 40, 40), 0.9), gx, gy, 0.8 * (don - 0.4) / 0.6 * (0.8 + 0.2 * math.sin(t * 20)))
    dondu = t >= K_DUR + 0.25                       # durur, geri döner: yansımaya bakar
    bak = (0.9, -0.05) if not dondu else (0.9, -0.1)
    kayra_ciz(F, kx, V_HIP, VS, P, "sakin" if t < K_DUR + 0.3 else "sok", "duz", bak, goz_kirp(t, 8),
              ter=False, ters=not dondu, tt=t, karanlik=0.06, isik=GUN_ISIK,
              nokta_isik=(900, 300, (255, 240, 210), 0.25, 1400))
    if t >= DON + 1.0:
        F[..., :3] *= 1 - 0.15 * ramp(t, DON + 1.0, DON + 2.0)
    im = post(F, n)
    hx, hy = K3.nokta(yansima_x(DON), R_HIP, RS, Pr, "bas", True)
    if t < DON + 1.5:
        im = kamera(im, 1.0 + 0.04 * ramp(t, VIT, DON), 540, 1000)
    else:
        u = ease(ramp(t, DON + 1.5, M["end"] - 0.4))
        im = kamera(im, lerp(1.04, 1.45, u), lerp(540, hx, u), lerp(1000, hy + 60, u))
    im = vflas(im, t, VIT, 0.4, 0.2)
    if DON + 0.95 <= t < DON + 1.3 and int(t * 20) % 2 == 0:
        im = glitch(im, int(t * 30), 0.4)
    im = flas(im, ramp(t, M["end"] - 0.25, M["end"]), (0, 0, 0))
    pl = ilerleme_panel(t, "S05", "⚠  SENKRONİZASYON  ⚠", "Senkronizasyon:",
                        lerp(94, 93, ease(ramp(t, SENK93 - 0.05, SENK93 + 0.25))), 100,
                        "%93" if t >= SENK93 - 0.05 else "%94", MOR, y=600, ust_bas=42, son=M["end"] - 0.3)
    return ui(im, t, 1 - ramp(t, M["end"] - 0.5, M["end"]), panel=pl)


# ---------------------------------------------------------------- 7) gizem kartı
GIZEM = ["Bilinmeyen varlık neydi?", "Kızıl Diş nerede?", "Umay neyi saklıyor?", "Mezarda kim yatıyor?",
         "Oyun neden tutarsız?"]


def s_bitis(t, n):
    t0 = M["end"]
    im = post(dizi._bitis_bg().copy(), n).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)

    def satir(txt, f, col, y, gec):
        a = ramp(t, t0 + gec, t0 + gec + 0.35)
        if a > 0:
            d.text((W / 2, y + 18 * (1 - a)), txt, font=f, fill=col + (int(255 * a),), anchor="mm", stroke_width=3,
                   stroke_fill=(20, 0, 0, int(255 * a)))
    satir(f"BÖLÜM {BOLUM}", fnt(FB, 96), (255, 80, 80), 470, 0.05)
    satir("ÇÖZÜLMEYEN GİZEMLER", fnt(FB, 40), (255, 210, 190), 570, 0.3)
    for k, q in enumerate(GIZEM):
        satir("?  " + q, fnt(FI, 48), (255, 240, 230), 670 + k * 84, 0.6 + k * 0.45)
    satir("Cevaplar... sonraki bölümlerde.", fnt(FB, 44), ALTIN, 1120, 0.6 + 5 * 0.45 + 0.2)
    satir("Takip et, kaçırma.", fnt(FB, 40), (180, 210, 255), 1196, 0.6 + 5 * 0.45 + 0.7)
    im.alpha_composite(lay)
    im.alpha_composite(dizi._wm(), (65, 282))
    return im.convert("RGB")


dizi.SAHNE[:] = [
    (0.0, M["once"], s_soguk),
    (HOOK, M["tezgah"], s_ayna),
    (M["tezgah"], M["kilit"], s_tezgah),
    (M["kilit"], M["gunluk"], s_kilit),
    (M["gunluk"], M["sokak"], s_gunluk),
    (M["sokak"], VIT, s_sokak),
    (VIT, M["end"], s_vitrin),
    (M["end"], TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
