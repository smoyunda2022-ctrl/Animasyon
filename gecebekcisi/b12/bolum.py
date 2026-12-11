"""Gece Bekçisi – Bölüm 12 "Taze Toprak".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B12.mp4
B11'in son saniyesinden devam: anne döndü ama gözleri sımsıkı kapalı; şey yüzüne soluyor.
Sabah ezanıyla çekilir (03:14 -> 06:41). Şafakta mezarlıkta bir gecede belirmiş taze mezar: HAYRİ DOĞAN.
Geri sayım = Hayri'nin kırkı. "Sen öldüysen... kuralları kim yazıyor?" Topraktan: "Ben yazıyorum, Cemil." -> jump scare.
"""
import functools
import importlib.util
import json
import math
import os
import subprocess
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ortak as O  # noqa: E402
import altyazi2 as A2  # noqa: E402
from ortak import M, W, H, dol, kont, elips, yuv, ease, ramp, kisi  # noqa: E402

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402


def _yukle(ad, yol):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


B11 = _yukle("b11bolum_b12", os.path.join(HERE, "..", "b11", "bolum.py"))
B10 = B11.B10
B = B11.B
B3 = B11.B3
B6 = B10.B6
B9 = B11.B9

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B11.AF)
AF["toprak"] = ("rubberband=pitch=0.78:transients=smooth,highpass=f=45,lowpass=f=3200,"
                "dynaudnorm=f=120:g=7:p=0.9,acompressor=threshold=-24dB:ratio=4,"
                "aecho=0.8:0.45:70|180:0.25|0.12,volume=1.6")

LINES = {
    "T14": ("ense", 0.95, ["Aç gözlerini,", "anne..."], None),
    "C44": ("cemil_tel", 1.05, ["Anne!", "Gözlerini açma!"], None),
    "A13": ("anne_ev", 1.1, ["Gözlerimi açmadım oğlum...", "üç saat açmadım."], None),
    "C40": ("cemil", 1.05, ["Bu mezar...", "dün gece yoktu."], None),
    "C42": ("cemil", 1.12, ["Hayri Doğan...", "Ölüm tarihi...", "benim ilk gecem."], None),
    "H18": ("hayri_lamba", 1.1, ["Kırkım çıkana kadar...", "seni ben koruyacaktım evlat."], None),
    "C43": ("cemil", 1.05, ["Sen öldüysen...", "kuralları kim yazıyor?"], None),
    "F10": ("toprak", 1.0, ["Ben yazıyorum,", "Cemil."], None),
}
CEMIL_L = ("C40", "C42", "C43")
ANNE_L = ("A13",)
HAYRI_BERE = ((0.2, 0.19, 0.17), (0.14, 0.13, 0.12), (0.08, 0.07, 0.06))


def ses_hazirla():
    B.LINES, B.VP, B.HERE, B.AF = LINES, VP, HERE, AF
    B.ses_hazirla()


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    on = x[np.abs(x) > 0.02 * np.abs(x).max()]
    rms = np.sqrt((on ** 2).mean()) + 1e-9
    x = x * (0.16 / rms)
    return np.tanh(x * 1.2) / 1.2


def dur(k):
    return len(vox(k)) / SR


@functools.lru_cache(None)
def zarf(k):
    x = vox(k); hop = SR // FPS
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ref = np.percentile(e[e > 0.02], 90) if (e > 0.02).any() else 1
    v = np.clip((e / ref - 0.12) / 0.8, 0, 1)
    for i in range(1, len(v)):
        v[i] = max(v[i], v[i - 1] * 0.55)
    return v


# ================================================================ zaman
def zaman():
    C = {}; CEK = []

    def at(k, bas):
        C[k] = (bas, dur(k)); return bas + dur(k)

    def son(k):
        return C[k][0] + C[k][1] - 0.1

    def cek(t0, ad):
        CEK.append((t0, ad)); C[ad] = t0

    cek(0.0, "kanca")
    at("T14", 0.25); e = son("T14") + 0.3
    C["kanca_son"] = e
    cek(e, "telefon")
    at("C44", e + 0.05); e = son("C44") + 0.1
    cek(e, "ezan")               # pencere maviye döner, ezan, şey tıslayıp erir
    C["tiss"] = e + 1.6
    C["saat"] = (e + 2.6, e + 3.6)
    e += 4.3
    cek(e, "anne_sabah")
    at("A13", e + 0.2); e = son("A13") + 0.2
    cek(e, "mezar")
    at("C40", e + 0.5); e = son("C40") + 0.15
    cek(e, "isaret")
    at("C42", e + 0.25); e = son("C42") + 0.15
    cek(e, "lamba")
    at("H18", e + 0.2); e = son("H18") + 0.1
    cek(e, "soru")
    at("C43", e + 0.1); e = son("C43") + 0.05
    cek(e, "toprak")             # sessizlik -> çatlak -> topraktan ses, tırnaklı el
    C["catla"] = e + 0.45
    at("F10", e + 0.85); e = son("F10") + 0.25
    cek(e, "firla")              # JUMP SCARE: Hayri yüzlü şey ekrana atılır
    C["kesik"] = e + 0.85
    cek(C["kesik"], "siyah")
    kart = C["kesik"] + 0.55
    cek(kart, "kart")
    return C, CEK, kart, kart + 6.6


def agiz(t, k):
    if k not in C:
        return 0.0
    s, d = C[k]
    if not (s <= t < s + d):
        return 0.0
    z = zarf(k); i = int((t - s) * FPS)
    return float(z[min(i, len(z) - 1)])


def agiz_l(t, ks):
    return max([agiz(t, k) for k in ks] + [0.0])


def aktif(t, k, pay=0.0):
    return k in C and C[k][0] - pay <= t < C[k][0] + C[k][1] + pay


def aktif_cekim(t):
    son = CEK[0]
    for e in CEK:
        if t >= e[0]:
            son = e
    return son


B9.agiz_l = agiz_l
B9.agiz = agiz
B9.CEMIL_L = CEMIL_L


def st_anne(t, ifade="panik", **kw):
    st = dict(ifade=ifade, bak=(0, 0), kirp=True, bob=2 * math.sin(t * 3))
    st.update(kw)
    return B10.korku_agzi(st, agiz_l(t, ANNE_L), "anne")


def gozyasi(c, x, y, s, t, renk=(0.6, 0.85, 1, 0.75)):
    for k in range(2):
        bx = x - 40 * s + k * 84 * s
        c.move_to(bx, y - 125 * s)
        c.curve_to(bx - 2 * s, y - 95 * s, bx + 2 * s, y - 75 * s, bx - 1 * s, y - 45 * s + 4 * math.sin(t * 5 + k))
        c.set_source_rgba(*renk); c.set_line_width(2.8 * s); c.stroke()


def nefes_ak(c, x0, y0, x1, y1, t, a=0.6, per=0.9):
    """Yaratığın ağzından annenin yüzüne doğru akan buhar."""
    for k in range(5):
        v = ((t / per) + k / 5) % 1.0
        x = x0 + (x1 - x0) * v; y = y0 + (y1 - y0) * v - 30 * math.sin(v * math.pi)
        r = 20 + 80 * v
        al = a * math.sin(v * math.pi) * 0.5
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, 0.88, 0.92, 1, al); g.add_color_stop_rgba(1, 0.88, 0.92, 1, 0)
        c.arc(x, y, r, 0, 2 * math.pi); c.set_source(g); c.fill()


def yuz_alfa(c, x, y, s, a, aci=0.0, **kw):
    if a <= 0.01:
        return
    c.push_group()
    c.save(); c.translate(x, y); c.rotate(aci); c.translate(-x, -y)
    O.sahte_yuz(c, x, y, s, **kw)
    c.restore()
    c.pop_group_to_source(); c.paint_with_alpha(a)


def banyo_pencere(c, x, y, w, h, safak=0.0):
    """Banyonun küçük buzlu penceresi: geceden şafak mavisine."""
    yuv(c, x - 18, y - 18, w + 36, h + 36, 10); dol(c, "#d8dcd6", 5)
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgb(0, 0.03 + 0.42 * safak, 0.04 + 0.55 * safak, 0.08 + 0.78 * safak)
    g.add_color_stop_rgb(1, 0.05 + 0.75 * safak, 0.05 + 0.62 * safak, 0.1 + 0.6 * safak)
    c.rectangle(x, y, w, h); c.set_source(g); c.fill()
    c.move_to(x + w / 2, y); c.line_to(x + w / 2, y + h); kont(c, 8, (0.85, 0.86, 0.84))
    if safak > 0:
        O.isik_parla(c, x + w / 2, y + h / 2, 260, (0.6, 0.75, 1), 0.35 * safak)


def isik_huzme(c, x, y, a, aci=0.6, boy=1600):
    if a <= 0:
        return
    c.save(); c.translate(x, y); c.rotate(aci)
    g = cairo.LinearGradient(0, 0, 0, boy)
    g.add_color_stop_rgba(0, 0.7, 0.82, 1, 0.3 * a); g.add_color_stop_rgba(1, 0.7, 0.82, 1, 0)
    c.move_to(-90, 0); c.line_to(90, 0); c.line_to(360, boy); c.line_to(-260, boy); c.close_path()
    c.set_source(g); c.fill()
    c.restore()


# ================================================================ şafak / mezarlık
def safak(c, t, ufuk=1300, kay=0.0):
    B.arka_mezarlik(c, t, ufuk, (860, 330), kay=kay)
    g = cairo.LinearGradient(0, 0, 0, ufuk + 40)
    g.add_color_stop_rgba(0, 0.1, 0.14, 0.3, 0.35)
    g.add_color_stop_rgba(0.65, 0.42, 0.38, 0.55, 0.45)
    g.add_color_stop_rgba(1, 0.95, 0.55, 0.4, 0.55)
    c.rectangle(-100, -100, W + 200, ufuk + 140); c.set_source(g); c.fill()
    B9.zemin_kar(c, 1650)


def safak_isik(c, isiklar=(), taban=0.62):
    O.karanlik(c, isiklar=isiklar, taban=taban, renk=(0.04, 0.05, 0.12))


def taze_mezar(c, t, x, y, w, h, nefes=1.0, catlak=0.0, buhar=1.0):
    """Karın ortasında kara, tüten taze toprak. Nefes alır gibi inip kalkar."""
    p = 1.0 + 0.07 * nefes * math.sin(t * 2.2)
    c.save(); c.translate(x, y); c.scale(1.0, p); c.translate(-x, -y)
    elips(c, x, y + 8, w * 0.62, 34); c.set_source_rgba(0.05, 0.04, 0.04, 0.5); c.fill()   # karda erime izi
    O.toprak_yigini(c, x, y, w, h, "#3b2c20")
    rng = np.random.default_rng(31)
    for _ in range(26):  # iri kesekler
        px, py = rng.uniform(x - w * 0.38, x + w * 0.38), rng.uniform(y - h * 0.75, y - 8)
        elips(c, px, py, rng.uniform(8, 20), rng.uniform(6, 12)); c.set_source_rgb(0.28, 0.2, 0.14); c.fill()
    if catlak > 0:
        r = np.random.default_rng(9)
        for k in range(5):
            x0, y0 = x + r.uniform(-0.15, 0.15) * w, y - h * 0.62
            c.move_to(x0, y0)
            a_ = r.uniform(0, math.pi)
            for j in range(5):
                L = r.uniform(18, 40) * catlak * w / 500
                a_ += r.uniform(-0.7, 0.7)
                x0 += L * math.cos(a_); y0 += abs(L * math.sin(a_)) * 0.4
                c.line_to(x0, y0)
            c.set_source_rgba(0.9, 0.15, 0.05, 0.9 * min(1, catlak * 2)); c.set_line_width(5 * w / 500); c.stroke()
        O.isik_parla(c, x, y - h * 0.6, w * 0.6, (1, 0.15, 0.05), 0.35 * catlak)
    c.restore()
    if buhar > 0:
        for k, dx in enumerate((-0.25, 0.0, 0.22)):
            O.nefes(c, x + dx * w, y - h * 0.8, t + k * 0.5, w / 420, 0.55 * buhar, 2.2)


def tahta_isaret(c, x, y, s, yazi=True, isik=1.0):
    """Toprağa çakılmış kaba tahta mezar işareti."""
    c.save(); c.translate(x, y); c.scale(s, s); c.rotate(-0.04)
    c.rectangle(-22, -60, 44, 360); dol(c, "#4a3626", 5)
    yuv(c, -260, -330, 520, 300, 14); dol(c, "#6a4d33", 6)
    for k in range(6):  # tahta damarları
        yy = -305 + k * 48
        c.move_to(-245, yy); c.curve_to(-80, yy + 12, 80, yy - 10, 245, yy + 6)
        c.set_source_rgba(0.25, 0.17, 0.1, 0.5); c.set_line_width(3); c.stroke()
    for sx in (-1, 1):
        elips(c, sx * 225, -300, 8, 8); c.set_source_rgb(0.25, 0.25, 0.27); c.fill()
    if yazi:
        c.select_font_face("DejaVu Serif", 0, 1)
        for s_, fs, yy in (("HAYRİ DOĞAN", 54, -205), ("1951 – 30.11.2026", 38, -120), ("KIRKI ÇIKMADI", 30, -62)):
            c.set_font_size(fs); e = c.text_extents(s_)
            c.move_to(-e.x_advance / 2, yy); c.set_source_rgba(0.1, 0.05, 0.03, 0.92 * isik); c.show_text(s_)
    c.restore()


# ================================================================ setler
def set_kanca(c, t, u):
    """KANCA (yazısız): burun buruna. Sağda gözleri sımsıkı kapalı, ağlayan anne; solda yaratık yüzü
    üstüne eğilmiş, nefesi annenin yüzüne çarpıyor."""
    z = 1.0 + 0.08 * ease(u / 3.0)
    c.save(); c.translate(540, 1300); c.scale(z, z); c.translate(-540, -1300)
    B11.fayans_duvar(c, -300, -300, W + 300, H + 300, isik=0.55)
    # anne
    tit = 3.5 * math.sin(t * 33)
    x, y, s = 770, 1760, 2.5
    st = st_anne(t, "panik", bak=(-0.4, 0.1), bas_aci=-10, bob=tit,
                 eller={"sol": (-150, 140), "sag": (150, 200)})
    kisi(c, x + tit, y, s, "anne", st, t)
    gozyasi(c, x + tit, y, s, t)
    # yaratık: yavaşça yaklaşır, başı yana eğik
    yak = ease(ramp(u, 0.0, 2.6))
    nf = 0.03 * math.sin(t * 5)
    yuz_alfa(c, 250 + 70 * yak, 1090 + 20 * yak, 0.82 + 0.08 * yak + nf, 1.0, aci=0.32, kar=False)
    nefes_ak(c, 330 + 70 * yak, 1290, 620, 1340, t, 0.7)
    c.restore()
    O.karanlik(c, isiklar=[(560, 1220, 720, 0.9), (420, 1900, 320, 0.7)], taban=0.9, renk=(0.0, 0.01, 0.02))
    O.isik_parla(c, 420, 1950, 500, (0.55, 0.95, 0.6), 0.18)   # yerdeki telefonun ışığı


def set_ezan(c, t, u):
    """Pencere şafak mavisine döner, ezan. Yaratık tıslar, geri çekilir, karanlığa erir."""
    sf = ease(ramp(u, 0.3, 3.6))
    cek_ = ease(ramp(u, 1.6, 2.8))
    z = 1.0 + 0.04 * ease(u / 3.6)
    c.save(); c.translate(540, 1300); c.scale(z, z); c.translate(-540, -1300)
    B11.fayans_duvar(c, -300, -300, W + 300, H + 300, isik=0.55 + 0.35 * sf)
    banyo_pencere(c, 720, 300, 240, 220, sf)
    isik_huzme(c, 840, 420, sf, 0.45)
    x, y, s = 770, 1760, 2.5
    st = st_anne(t, "panik" if u < 2.8 else "uzgun", bak=(-0.4, 0.1), bas_aci=-10 + 6 * cek_,
                 bob=3 * math.sin(t * 33) * (1 - cek_), eller={"sol": (-150, 140), "sag": (150, 200)})
    kisi(c, x, y, s, "anne", st, t)
    gozyasi(c, x, y, s, t)
    # yaratık: tıslar (titrer), geri kayar, küçülür, erir; gözleri en son söner
    tis = math.exp(-max(0.0, t - C["tiss"]) / 0.35) if t >= C["tiss"] else 0.0
    r = np.random.default_rng(int(t * 40)).uniform(-12, 12, 2) * tis
    a = 1.0 - ease(ramp(u, 1.9, 3.1))
    yuz_alfa(c, 320 - 260 * cek_ + r[0], 1110 - 120 * cek_ + r[1], 0.9 - 0.3 * cek_, a, aci=0.32 - 0.2 * cek_, kar=False)
    if u < 1.6:
        nefes_ak(c, 400, 1290, 620, 1340, t, 0.6)
    ga = ramp(u, 1.9, 2.2) * (1 - ramp(u, 3.2, 3.7))
    if ga > 0:   # karanlıkta kalan iki kırmızı göz
        O.parlayan_goz(c, 120, 940, 0.9, ga, (1, 0.2, 0.12))
    c.restore()
    O.karanlik(c, isiklar=[(840, 420, 500 + 700 * sf, 0.95), (560, 1220, 720, 0.9 - 0.2 * sf)],
               taban=0.9 - 0.35 * sf, renk=(0.0, 0.01, 0.03))


def set_anne_sabah(c, t, u):
    """Sabah ışığı. Anne küvetin dibinde, hâlâ gözleri kapalı; telefon kulağında, fısıldıyor."""
    z = 1.0 + 0.05 * ease(u / 4)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    B11.fayans_duvar(c, -200, -200, W + 200, 1500, isik=0.95)
    banyo_pencere(c, 760, 160, 220, 200, 1.0)
    B11.fayans_zemin(c, 1500, 0.95)
    B11.kuvet(c, -100, 1050, 1300, 470)
    B11.perde(c, -80, 120, 830, 940, t, golge=0.0, dalga=0.4)
    isik_huzme(c, 870, 260, 1.0, 0.5, 1800)
    x, y, s = 560, 1430, 2.0
    st = st_anne(t, "uzgun", bak=(0.2, 0.1), bas_aci=-8, eller={"sol": (-60, 260), "sag": (100, -110)},
                 bob=2 * abs(math.sin(t * 4)))
    kisi(c, x, y, s, "anne", st, t)
    gozyasi(c, x, y, s, t)
    hx_, hy_ = st["_el"]["sag"]
    B10.telefon_ekran(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.4, t + 20)
    c.restore()
    O.karanlik(c, isiklar=[(870, 300, 1300, 0.95), (560, 1100, 800, 0.7)], taban=0.55, renk=(0.02, 0.04, 0.1))


def set_mezar(c, t, u):
    """Şafak. Karlı mezarlığın ortasında kara, tüten, nefes alan taze toprak. Cemil fenerle yaklaşır."""
    z = 1.0 + 0.07 * ease(u / 3.5)
    c.save(); c.translate(540, 1500); c.scale(z, z); c.translate(-540, -1500)
    safak(c, t)
    B9.kar_arka(c, t)
    tahta_isaret(c, 640, 1470, 0.6, yazi=False)
    taze_mezar(c, t, 620, 1700, 820, 300)
    lx, ly = B9.cemil_fenerli(c, t, 190, 1780, 1.35, "panik", 1.2, bak=(0.6, 0.1), bas_aci=-4)
    c.restore()
    B9.kar_on(c, t)
    safak_isik(c, [(620, 1550, 850, 0.9), (lx, ly, 400, 0.9)], 0.55)
    O.isik_parla(c, 620, 1600, 500, (1, 0.6, 0.4), 0.12)
    O.isik_parla(c, lx, ly, 300, (1, 0.72, 0.38), 0.25)


def set_isaret(c, t, u):
    """Tahta işaret yakın: HAYRİ DOĞAN. Fener ışığı yazının üstünde gezinir."""
    z = 1.0 + 0.08 * ease(u / 4.2)
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    safak(c, t, ufuk=900)
    B9.kar_arka(c, t)
    tahta_isaret(c, 540, 1250, 1.45)
    taze_mezar(c, t, 540, 1900, 1400, 380, buhar=0.8)
    c.restore()
    B9.kar_on(c, t)
    lx = 540 + 220 * math.sin(u * 0.9 - 0.8)
    tit = 0.85 + 0.15 * math.sin(t * 19)
    safak_isik(c, [(lx, 760, 520 * tit, 0.95)], 0.72)
    O.isik_parla(c, lx, 760, 420, (1, 0.72, 0.38), 0.25 * tit)


def set_lamba(c, t, u):
    """Sönmek üzere fener; camda Hayri'nin yüzü, kara gözyaşları."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.03, 0.03, 0.06); c.fill()
    B9.kar_arka(c, t)
    tit = 0.3 + 0.25 * abs(math.sin(t * 23) * math.sin(t * 7.3))
    B6.lamba_buyuk(c, 540, 1050, 2.4, t, tit, 0.05 * math.sin(t * 3), catlak=1.0)
    a = 0.75 * ramp(u, 0.15, 0.6)
    if a > 0:
        st = B10.korku_agzi(dict(ifade="uzgun", bak=(0, 0.2), kirp=False, bob=0), agiz(t, "H18"), "hayri")
        c.push_group()
        kisi(c, 540, 1150, 0.7, "hayri", st, t)
        for k in range(2):  # kara gözyaşı
            bx = 540 - 24 + k * 48
            c.move_to(bx, 1150 - 0.7 * 120); c.curve_to(bx - 3, 1150 - 0.7 * 80, bx + 3, 1150 - 0.7 * 50,
                                                       bx, 1150 - 0.7 * 10 + 10 * ramp(u, 0.5, 3.0))
            c.set_source_rgba(0.02, 0.01, 0.01, 0.95); c.set_line_width(4); c.stroke()
        c.pop_group_to_source(); c.paint_with_alpha(a)
    O.isik_parla(c, 540, 1000, 600 * tit, (1, 0.72, 0.38), 0.35 * tit)
    B9.kar_on(c, t)


def set_soru(c, t, u):
    """Cemil yakın; arkasında taze toprak kabarır."""
    kab = ease(ramp(u, 0.6, 3.2))
    z = 1.0 + 0.06 * ease(u / 3.4)
    c.save(); c.translate(540, 1300); c.scale(z, z); c.translate(-540, -1300)
    safak(c, t)
    B9.kar_arka(c, t)
    taze_mezar(c, t, 230, 1680, 620, 200 + 120 * kab, nefes=1.0 + 1.5 * kab, catlak=0.35 * kab)
    lx, ly = B9.cemil_fenerli(c, t, 660, 1790, 2.15, "panik", 1.3, bak=(-0.3, -0.1), bas_aci=4)
    c.restore()
    B9.kar_on(c, t)
    safak_isik(c, [(660, 1250, 700, 0.9), (lx, ly, 420, 0.9), (230, 1550, 400, 0.6 * kab)], 0.66)
    O.isik_parla(c, lx, ly, 300, (1, 0.72, 0.38), 0.25)


def set_toprak(c, t, u):
    """Alçak açı: toprak çatlar, kırmızı ışık sızar; topraktan tırnaklı bir el yükselir."""
    cat = ease(ramp(t, C["catla"], C["catla"] + 0.6))
    sars = np.random.default_rng(int(t * 30)).uniform(-6, 6, 2) * cat
    c.save(); c.translate(sars[0], sars[1])
    safak(c, t, ufuk=820)
    B9.kar_arka(c, t)
    taze_mezar(c, t, 540, 1950, 1500, 700, nefes=2.0, catlak=cat, buhar=1.0 - 0.6 * cat)
    if t >= C["F10"][0] - 0.2:   # el yükselir
        p = ease(ramp(t, C["F10"][0] - 0.2, C["F10"][0] + C["F10"][1]))
        O.cam_el(c, 600, 1720 - 420 * p, 1.5, 0.12 + 0.1 * math.sin(t * 3), 1)
        c.move_to(-50, 1740); c.curve_to(300, 1600, 780, 1600, 1130, 1740); c.line_to(1130, 2000); c.line_to(-50, 2000)
        c.close_path(); c.set_source_rgb(0.17, 0.13, 0.1); c.fill()
        rng = np.random.default_rng(5)
        for _ in range(30):  # sıçrayan kesekler
            px = 600 + rng.uniform(-200, 200); vy = rng.uniform(300, 800)
            tt = (t - C["F10"][0] + 0.2) % 0.9
            py = 1700 - vy * tt + 900 * tt * tt
            elips(c, px + rng.uniform(-60, 60) * tt * 3, py, 9, 7); c.set_source_rgb(0.2, 0.15, 0.11); c.fill()
    c.restore()
    B9.kar_on(c, t)
    safak_isik(c, [(540, 1500, 900, 0.85)], 0.72 + 0.1 * cat)
    O.isik_parla(c, 560, 1500, 700, (1, 0.12, 0.05), 0.3 * cat)


def set_firla(c, t, u):
    """Jump scare: Hayri'nin beresi ve bıyığıyla o şey ekrana atılır; toprak saçılır."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.05, 0.0, 0.0); c.fill()
    fl = math.exp(-u / 0.08)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.9, 0.05, 0.02, 0.55 * fl); c.fill()
    z = 1.9 - 0.3 * math.exp(-u / 0.06) + 0.08 * u
    r = np.random.default_rng(int(t * 60)).uniform(-16, 16, 2)
    O.sahte_yuz(c, 540 + r[0], 1020 + r[1], z, bere=HAYRI_BERE, biyik=True, kar=False)
    O.cam_el(c, 90, 1300, 1.3, -0.35, 1)
    O.cam_el(c, 990, 1300, 1.3, 0.35, -1)
    rng = np.random.default_rng(12)
    for _ in range(26):
        a_ = rng.uniform(0, 2 * math.pi); v = rng.uniform(600, 1600)
        d_ = 380 + v * u
        px, py = 540 + math.cos(a_) * d_ * 1.3, 1050 + math.sin(a_) * d_ * 1.5
        rr = rng.uniform(10, 30) * (1 + u * 2)
        elips(c, px, py, rr, rr * 0.8); c.set_source_rgb(0.16, 0.12, 0.09); c.fill()


def set_flas(c, t, u):
    """Giriş flaşı (0.1 sn): kapkara; topraktan çıkan şeyin gözleri ve dişleri aşırı yakın, kırmızı."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.12, 0.0, 0.0); c.fill()
    c.save(); c.translate(540, 1000); c.rotate(-0.12)
    O.sahte_yuz(c, 0, 120, 3.4, bere=HAYRI_BERE, biyik=True, kar=False)
    c.restore()
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.85, 0.0, 0.0, 0.35); c.fill()
    rng = np.random.default_rng(int(t * 90))
    for _ in range(18):   # saçılan toprak
        elips(c, rng.uniform(0, W), rng.uniform(0, H), rng.uniform(15, 60), rng.uniform(10, 40))
        c.set_source_rgb(0.08, 0.05, 0.03); c.fill()


def set_siyah(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()


KART_CIZ = 1.0     # tırnak kuralın üstünü karalar
KART_YAZ = 1.5     # altına kanla "MEZARI AÇ." yazılır


def kan_yazi(c, s_, x, y, fs, p, damla):
    """Kanla, el yazısı gibi eğik; soldan sağa p oranında açılır, harflerden kan süzülür."""
    c.save(); c.select_font_face("DejaVu Serif", 1, 1); c.set_font_size(fs)
    e = c.text_extents(s_)
    x0 = x - e.x_advance / 2
    c.rectangle(x0 - 20, y - fs * 1.2, (e.x_advance + 40) * p, fs * 3); c.clip()
    c.translate(x0, y); c.rotate(-0.04)
    c.move_to(3, 4); c.text_path(s_); c.set_source_rgba(0.15, 0.0, 0.0, 0.8); c.fill()
    c.move_to(0, 0); c.text_path(s_)
    g = cairo.LinearGradient(0, -fs, 0, 0)
    g.add_color_stop_rgb(0, 1.0, 0.12, 0.06); g.add_color_stop_rgb(1, 0.72, 0.02, 0.02)
    c.set_source(g); c.fill()
    rng = np.random.default_rng(7)
    for k in range(9):
        dx = rng.uniform(0.05, 0.95) * e.x_advance
        L = damla * rng.uniform(30, 150)
        if L > 2:
            c.move_to(dx, -4); c.line_to(dx, L)
            c.set_source_rgb(0.78, 0.03, 0.02); c.set_line_width(rng.uniform(5, 9)); c.set_line_cap(1); c.stroke()
            elips(c, dx, L, 7, 9); c.set_source_rgb(0.78, 0.03, 0.02); c.fill()
    c.restore()


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    B9.kar(c, t, 0, W, 40, 21, 120, 5, 0.35, 80)
    O.parlayan_goz(c, 540, 330, 1.3, 0.8 + 0.2 * math.sin(t * 3), (1, 0.2, 0.12))
    # 1) eski kural
    M.altyazi(c, "KURAL 9: Kırkı çıkmamış mezarı açma.", 560, "#ffffff", a=ramp(u, 0.0, 0.3), boyut=46)
    # 2) tırnak üstünü karalar
    p = ease(ramp(u, KART_CIZ, KART_CIZ + 0.35))
    if p > 0:
        for k in range(3):
            y0 = 530 + k * 26
            c.move_to(90, y0 + 18); c.line_to(90 + 900 * p, y0 + 18 - 30 * p)
            c.set_source_rgb(0.75, 0.02, 0.02); c.set_line_width(13 - 3 * k); c.set_line_cap(1); c.stroke()
        if p < 1:
            O.cam_el(c, 90 + 900 * p, 560, 0.75, -1.35, 1)
    # 3) altına kanla yeni kural
    q = ease(ramp(u, KART_YAZ, KART_YAZ + 0.8))
    if q > 0:
        kan_yazi(c, "MEZARI AÇ.", 540, 790, 120, q, ramp(u, KART_YAZ + 0.6, KART_YAZ + 2.5))
    a = ramp(u, 2.5, 2.8)
    if a > 0:
        M.altyazi(c, "Kuralı artık O yazıyor.", 930, "#ff4a3a", a=a, boyut=48)
    a = ramp(u, 3.1, 3.3)
    if a > 0:
        sc = 0.7 + 0.3 * ease(ramp(u, 3.1, 3.4))
        c.save(); c.translate(540, 1120); c.scale(sc, sc)
        B._buyuk(c, "HAYRİ'NİN", 0, -55, 82, (1, 1, 1, a))
        B._buyuk(c, "28 GECESİ KALDI.", 0, 50, 76, (0.9, 0.08, 0.06, a))
        c.restore()
    a = ramp(u, 3.7, 4.0)
    if a > 0:
        M.altyazi(c, "Kuralları kim yazıyor?", 1320, "#ffffff", a=a, boyut=54)
        M.altyazi(c, "HAYRİ mi, O mu? Yaz.", 1400, "#ffd23f", a=a, boyut=48)
    a = ramp(u, 4.3, 4.6)
    if a > 0:
        M.altyazi(c, "13. GECE YAKINDA", 1530, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1620, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1760)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kanca": set_kanca, "telefon": B11.set_telefon, "ezan": set_ezan, "anne_sabah": set_anne_sabah,
       "mezar": set_mezar, "isaret": set_isaret, "lamba": set_lamba, "soru": set_soru, "toprak": set_toprak,
       "firla": set_firla, "siyah": set_siyah, "kart": set_kart}


# ================================================================ HUD / yazılar
def hud(c, t):
    s0, s1 = C["saat"]
    if t < s0:
        m = "03:14"
    elif t < s1:  # zaman akıp gider
        dk = int(194 + (401 - 194) * ease((t - s0) / (s1 - s0)))
        m = "%02d:%02d" % (dk // 60, dk % 60)
    else:
        m = "06:41"
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0 or s0 <= t < s1) else m.replace(":", " ")
    e = c.text_extents(m)
    renk = (0.95, 0.95, 1, 0.95) if t < s1 else (0.75, 0.88, 1, 0.95)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(*renk); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 12")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 12")
    c.restore()


VURGU = {"C": (1.0, 0.55, 0.1), "A": (1.0, 0.82, 0.25), "T": (1.0, 0.22, 0.15), "F": (1.0, 0.22, 0.15),
         "H": (1.0, 0.72, 0.38)}


@functools.lru_cache(None)
def hiz():
    return json.load(open(os.path.join(VP, "hizalama.json")))


def altyazilar(c, t, cek):
    y = 610 if cek == "kanca" else min(A2.Y, 1300)
    ak = [k for k in LINES if aktif(t, k, 0.4)]
    for k in sorted(ak, key=lambda q: -C[q][0]):
        if A2.ciz(c, t, C[k][0], hiz()[k]["kelimeler"], VURGU[k[0]], y=y):
            return


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 3 * math.sin(t * 1.3), 2 * math.sin(t * 1.7 + 1)
    if cek in ("kanca", "telefon", "toprak"):
        r = np.random.default_rng(int(t * 30)).uniform(-4, 4, 2); dx += r[0]; dy += r[1]
    for t_, g in ((0.0, 28), (C["tiss"], 26), (C["catla"], 22), (C["F10"][0], 18), (C["firla"], 42), (C["kesik"], 24)):
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    egim = {"kanca": -0.02, "soru": 0.02, "toprak": -0.03}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek not in ("kart", "siyah", "ezan", "anne_sabah")) else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz + (0.07 * math.exp(-t / 0.1) if cek == "kanca" else 0)
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    flash = cek == "kanca" and t < 0.1
    if flash:
        set_flas(c, t, t)
    else:
        SET[cek](c, t, u)
    c.restore()
    if cek in ("kanca", "ezan", "lamba"):
        B.renk_ayar(s, 0.3)
    elif cek in ("anne_sabah", "mezar", "isaret", "soru", "toprak"):
        B.renk_ayar(s, 0.15)
    if cek not in ("kart", "siyah", "firla") and not flash:
        O.vinyet(c, 0.75)
        O.gren(c, t, 0.06)
        hud(c, t)
        altyazilar(c, t, cek)
        M.filigran(c, O.FILIGRAN)
    gl = 0.0
    for t_, d, g in ((0.0, 0.14, 0.8), (C["tiss"], 0.2, 0.6), (C["catla"], 0.15, 0.5), (C["F10"][0], 0.15, 0.5),
                     (C["firla"], 0.85, 0.7), (C["kesik"] - 0.15, 0.15, 0.9), (KART + KART_CIZ, 0.12, 0.5)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
SFX_DIRS = [os.path.join(HERE, "sfx"), os.path.join(HERE, "..", "b11", "sfx"), os.path.join(HERE, "..", "b10", "sfx"),
            os.path.join(HERE, "..", "sfx")]


@functools.lru_cache(None)
def fx(ad):
    for d in SFX_DIRS:
        yol = os.path.join(d, ad + ".mp3")
        if os.path.exists(yol):
            x = S.load(yol)
            return x / (np.abs(x).max() + 1e-9)
    raise FileNotFoundError(ad)


@functools.lru_cache(None)
def ezan_uzak():
    """Ezan: uzaktan, karlı sabahta minareden gelir gibi (bant daralt, yankı)."""
    cik = os.path.join(VP, "ezan_uzak.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(HERE, "sfx", "ezan.mp3"), "-af",
                    "highpass=f=220,lowpass=f=2600,aecho=0.8:0.6:350|800:0.3|0.18,volume=1.0",
                    "-ar", str(SR), "-ac", "1", cik], check=True)
    x = S.load(cik)
    return x / (np.abs(x).max() + 1e-9)


def zarfla(x, d, gir=0.4, cik=0.8):
    """x'i d saniyeye kes/döngüle, yumuşak giriş-çıkış ver."""
    y = dongu(x, d)
    n = len(y); g = min(int(gir * SR), n); k = min(int(cik * SR), n)
    y[:g] *= np.linspace(0, 1, g); y[n - k:] *= np.linspace(1, 0, k)
    return y


def miks(yol):
    m = B11.Miks2(TOPLAM)
    E, Z = C["ezan"], C["anne_sabah"]
    MZ, TP, FR = C["mezar"], C["toprak"], C["firla"]
    # ---------------------------------------------------------------- KANCA (banyo, 03:14)
    m.put(m.sfx, fx("ters_ciglik")[-int(0.25 * SR):], 0.0, 0.6)          # ilk karede ters çığlık ucu
    m.put(m.sfx, zarfla(fx("giris_vurus"), 0.55, 0.0, 0.3), 0.0, 1.0)    # yeni giriş darbesi (kısa, sesi örtmesin)
    m.put(m.sfx, zarfla(fx("sub_dusus"), 0.7, 0.0, 0.4), 0.05, 0.8)
    m.put(m.muz, zarfla(fx("gerilim_tel"), E + 0.2, 0.15, 0.3), 0.1, 0.38)   # titreyen yaylılar, ezana kadar
    m.put(m.muz, B.drone(E + 0.3, 41, 1.0), 0.0, 0.22)
    m.put(m.sfx, zarfla(fx("nefes_derin"), C["kanca_son"], 0.2, 0.3), 0.15, 0.3, -0.4)   # yüzüne soluyan nefes
    m.put(m.sfx, fx("yuz_nefes"), C["kanca_son"] - 0.7, 0.35, -0.3)
    m.put(m.sfx, zarfla(fx("hickirik"), E - 0.1, 0.3, 0.4), 0.3, 0.2, 0.35)     # annenin bastırılmış hıçkırığı
    m.put(m.sfx, zarfla(fx("fisilti_kalabalik"), C["kanca_son"], 0.4, 0.4), 0.2, 0.12)
    kt = zarfla(fx("kalp_yavas"), E + 0.2, 0.2, 0.2) * np.linspace(0.7, 1.0, int((E + 0.2) * SR))
    m.put(m.sfx, kt, 0.0, 0.42)
    m.put(m.sfx, zarfla(fx("floresan"), E + 2.6, 0.1, 1.0), 0.0, 0.18)
    # telefon
    m.put(m.sfx, fx("telefon_titresim"), C["telefon"] - 0.05, 0.35)
    m.put(m.sfx, S.whoosh(0.28), C["telefon"] - 0.12, 0.3)
    # ---------------------------------------------------------------- EZAN: her şey susar, gerçek ezan uzaktan
    B3.sessiz(m, E, E + 0.01, 0.0, 0.0)
    ez = ezan_uzak()
    sure = MZ + 0.4 - E
    m.put(m.muz, zarfla(ez, sure, 0.5, 1.2), E + 0.05, 1.0)
    m.put(m.sfx, fx("tiss"), C["tiss"], 0.95)
    m.put(m.sfx, fx("ezan_vurus"), C["tiss"], 0.5)
    m.put(m.sfx, fx("toynak_uzak"), C["tiss"] + 0.8, 0.45, -0.5)
    m.put(m.sfx, zarfla(fx("sabah_sessiz"), MZ - E - 1.0, 1.0, 0.6), E + 1.0, 0.35)
    # sabah: sakin ama tekinsiz müzik kutusu
    m.put(m.muz, zarfla(fx("muzik_kutusu"), MZ + 0.3 - Z, 0.8, 0.6), Z + 0.1, 0.3)
    # ---------------------------------------------------------------- MEZARLIK (şafak)
    son_mz = TP
    m.put(m.sfx, S.whoosh(0.35), MZ - 0.15, 0.35)
    m.put(m.sfx, zarfla(fx("ruzgar_ulu"), FR - MZ, 0.6, 0.2), MZ, 0.45)
    m.put(m.sfx, fx("kargalar"), MZ + 0.1, 0.4, 0.3)
    m.put(m.sfx, fx("kar_adim"), MZ + 0.2, 0.35, -0.5)
    m.put(m.sfx, zarfla(fx("toprak_nefes"), son_mz - MZ, 0.5, 0.2), MZ, 0.5)
    m.put(m.muz, zarfla(fx("korku_pad"), son_mz - MZ, 0.8, 0.15), MZ, 0.6)
    m.put(m.muz, B.drone(son_mz - MZ, 33, 1.0), MZ, 0.4)
    m.put(m.sfx, fx("tahta_gicirti"), C["isaret"] + 0.1, 0.55)
    m.put(m.sfx, S.whoosh(0.3), C["isaret"] - 0.12, 0.3)
    c42s = C["C42"][0] + C["C42"][1]
    m.put(m.sfx, fx("braam"), c42s - 0.15, 0.55)                       # "benim ilk gecem" -> ifşa vuruşu
    m.put(m.sfx, fx("fener_gicirti"), C["lamba"], 0.5)
    m.put(m.sfx, fx("fitil"), C["lamba"] + 0.3, 0.45)
    m.put(m.sfx, S.whoosh(0.3), C["lamba"] - 0.12, 0.3)
    # soru: kalp hızlanır, yaylılar geri gelir, yükselen
    m.put(m.sfx, S.whoosh(0.3), C["soru"] - 0.12, 0.3)
    hk = zarfla(fx("kalp"), TP - C["soru"], 0.3, 0.05)
    m.put(m.sfx, hk * np.linspace(0.5, 1.0, len(hk)), C["soru"], 0.55)
    m.put(m.muz, zarfla(fx("gerilim_tel")[int(8 * SR):], TP - C["soru"] + 0.1, 0.3, 0.05), C["soru"], 0.6)
    m.put(m.muz, fx("riser"), TP - 2.0, 0.6)
    m.put(m.sfx, fx("ters_ciglik"), TP - 1.5, 0.35)
    # ---------------------------------------------------------------- TOPRAK: kesik -> sessizlik -> gürleme
    B3.sessiz(m, TP, C["catla"], 0.0, 0.0)
    m.put(m.sfx, zarfla(fx("toprak_gurultu"), C["F10"][0] + 0.4 - C["catla"], 0.02, 0.5), C["catla"] - 0.05, 1.0)
    m.put(m.sfx, zarfla(fx("toprak_catla"), 0.6, 0.0, 0.3), C["catla"], 0.8)
    m.put(m.sfx, zarfla(fx("sub_dusus"), 0.6, 0.0, 0.3), C["catla"], 0.7)
    m.put(m.sfx, fx("kemik_catirti"), C["F10"][0] + 0.2, 0.3, 0.3)
    m.put(m.sfx, zarfla(fx("fisilti_kalabalik"), C["F10"][1] + 0.3, 0.3, 0.3), C["F10"][0], 0.15)
    m.put(m.muz, B.drone(FR - C["catla"], 30, 1.0), C["catla"], 0.3)
    # ---------------------------------------------------------------- JUMP SCARE
    B3.sessiz(m, FR - 0.2, FR, 0.05, 0.05)
    m.put(m.sfx, fx("braam"), FR, 1.2)
    m.put(m.sfx, fx("giris_vurus"), FR, 1.0)
    m.put(m.sfx, fx("kemik_catirti"), FR + 0.05, 0.8)
    m.put(m.sfx, fx("ters_ciglik"), FR - 0.4, 0.5)
    cig = S.load(os.path.join(HERE, "..", "b10", "voices_p", "T11.wav"))
    cig = S.load(os.path.join(VP, "F10.wav")) if not os.path.exists(os.path.join(HERE, "..", "b10", "voices_p", "T11.wav")) else cig
    m.put(m.sfx, cig / (np.abs(cig).max() + 1e-9), FR + 0.03, 0.7)
    # ---------------------------------------------------------------- KART
    B3.sessiz(m, C["kesik"] + 0.3, KART, 0.0, 0.0)
    m.put(m.sfx, fx("sub_dusus"), KART, 0.5)
    m.put(m.muz, zarfla(fx("korku_pad")[int(10 * SR):], TOPLAM - KART, 0.3, 1.0), KART, 0.45)
    m.put(m.sfx, fx("tirmik"), KART + KART_CIZ - 0.05, 1.0)
    m.put(m.sfx, fx("kan_yazi"), KART + KART_YAZ, 0.9)
    m.put(m.sfx, fx("braam"), KART + KART_YAZ + 0.8, 0.55)
    m.put(m.sfx, fx("fisilti_kalabalik")[:int(1.5 * SR)], KART + 2.5, 0.35)
    m.put(m.sfx, fx("kalp_yavas")[:int(2.5 * SR)], KART + 3.1, 0.45)
    # ---------------------------------------------------------------- SESLER
    kazanc = {"T14": 2.0, "C44": 1.3, "A13": 1.2, "F10": 1.8, "C40": 1.15}
    for k_ in LINES:
        m.ses(vox(k_), C[k_][0], kazanc.get(k_, 1.0))
    m.yaz(yol)


def dongu(x, d):
    return B11.dongu(x, d)


def baslat():
    global C, CEK, KART, TOPLAM
    C, CEK, KART, TOPLAM = zaman()


if os.path.exists(os.path.join(VP, "bosluk.json")):
    baslat()

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        A2.hizala(VP, LINES)
        for f in (vox, zarf, hiz):
            f.cache_clear()
        baslat()
        os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
        miks(os.path.join(HERE, "render", "audio.wav"))
        for t0, cek in CEK:
            print(f"{t0:6.2f} {cek}")
        print(f"kart {KART:.2f} toplam {TOPLAM:.2f}")
    elif cmd == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for t in sys.argv[2:]:
            kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"k_{float(t):05.2f}.png"))
    elif cmd == "render":
        ad = sys.argv[2] if len(sys.argv) > 2 else "GECE_BEKCISI_B12.mp4"
        sure = float(sys.argv[3]) if len(sys.argv) > 3 else TOPLAM
        M.render(kare, sure, os.path.join(HERE, "render", ad), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
