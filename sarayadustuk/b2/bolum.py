"""1520'DE UYANDIK – Bölüm 2 "Hünkâr'ın Mutfağı".

Kullanım:  python3 sesler.py  ->  python3 bolum.py plan / still t.. / render
1. bölümün çizim altyapısı (ışık, gerçekçi eller, bacaklar, Leonardo arka planları) içe aktarılır.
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
_sp = importlib.util.spec_from_file_location("b1bolum", os.path.join(HERE, "..", "b1", "bolum.py"))
B1 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(B1)
M, O, S = B1.M, B1.O, B1.S
from motor import W, H, FPS, hx, dol, kont, elips, yuv, koyu  # noqa: E402

FILIGRAN = "@1520deuyandik"
VP = os.path.join(HERE, "voices_p")
RENDER = os.path.join(HERE, "render")
yazi, ease, ramp, uzay, golge, vinyet, isik = B1.yazi, B1.ease, B1.ramp, B1.uzay, B1.golge, B1.vinyet, B1.isik
bg, bg_ciz, ofke, pov_el, ter, gren = B1.bg, B1.bg_ciz, B1.ofke, B1.pov_el, M.ter, B1.gren

# ---------------------------------------------------------------- replikler ve zamanlama
LINES = {
    "A01": ["Hah!", "Bolu'dan gelen yeni aşçılar", "siz misiniz?!"],
    "B06": ["Evet abi, biziz!"],
    "E07": ["Aşçı kılığını siz seçtiniz...", "sağ olun ya!"],
    "A02": ["Bu akşam Hünkârımızın sofrasına", "sizin yemeğiniz çıkacak!"],
    "B07": ["Rahat ol kanka,", "menemen yaparız."],
    "B08": ["Abi, bize domates lazım!"],
    "A03": ["Domates de ne?!"],
    "B09": ["Tamam,", "patates kızartması o zaman."],
    "A04": ["Patates...", "o da ne?"],
    "E06": ["Kanka...", "ikisi de daha Osmanlı'ya gelmemiş!"],
    "A05": ["Sofraya bir saat!"],
}
SIRA = list(LINES)


def _sure0(k):
    import wave
    w = wave.open(os.path.join(VP, k + ".wav")); return w.getnframes() / w.getframerate()


def _plan():
    B, E = {}, {}
    son = lambda k: B[k] + _sure0(k)  # noqa: E731
    E["ACIL"] = 1.2                                   # "SİZ SEÇTİNİZ" kartından mutfak kapısına
    E["ASCI_GIR"] = E["ACIL"] + 0.42                  # aşçıbaşı kapıya fırlar
    B["A01"] = E["ASCI_GIR"] + 0.12
    B["B06"] = son("A01") + 0.1
    E["TAKIP"] = B["B06"] + 0.1
    B["E07"] = son("B06") + 0.12
    E["FIRLAT"] = son("E07") + 0.02                   # aşçıbaşı kıyafetleri fırlatır
    E["POF"] = E["FIRLAT"] + 0.32                     # kostüm değişir
    B["A02"] = E["FIRLAT"] + 0.15
    E["YUTKUN"] = son("A02") + 0.05
    B["B07"] = son("A02") + 0.45
    B["B08"] = son("B07") + 0.1
    B["A03"] = son("B08") + 0.1
    B["B09"] = son("A03") + 0.15
    B["A04"] = son("B09") + 0.12
    B["E06"] = son("A04") + 0.12
    E["BILGI"] = B["E06"] + 1.2                       # "1520'de yoktu!" kartı
    E["GONG"] = son("E06") + 0.12
    B["A05"] = E["GONG"] + 0.3
    E["PANIK"] = son("A05") + 0.1                     # kankalar birbirine bakar: 1 saat!
    E["KART_T"] = E["PANIK"] + 1.0
    E["TOPLAM"] = E["KART_T"] + 3.7
    return B, E


BASLA, _E = _plan()
globals().update(_E)


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    r = np.sqrt((x[np.abs(x) > 0.02] ** 2).mean())
    return x * (0.16 / max(r, 1e-6))


def sure(k):
    return len(vox(k)) / S.SR


def _uc(k):
    return BASLA[k] + sure(k)


@functools.lru_cache(None)
def zarf(k):
    x = vox(k)
    hop = S.SR // FPS
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ref = np.percentile(e[e > 0.01], 90) if (e > 0.01).any() else 1
    v = np.clip((e / ref - 0.12) / 0.8, 0, 1)
    for i in range(1, len(v)):
        v[i] = max(v[i], v[i - 1] * 0.55)
    return v


def konusan(t):
    for k, s in BASLA.items():
        if s <= t < s + sure(k):
            return k
    return None


def agiz(t, k):
    s = BASLA[k]
    if not (s <= t < s + sure(k)):
        return 0.0
    z = zarf(k)
    return float(z[min(int((t - s) * FPS), len(z) - 1)])


@functools.lru_cache(None)
def kelimeler(k):
    w = [x for x in json.load(open(os.path.join(VP, k + ".hiza.json")))["words"] if x["text"].strip()]
    out, i = [], 0
    for pi, ph in enumerate(LINES[k]):
        for tok in ph.split():
            out.append((pi, tok, w[i]["start"], w[i]["end"])); i += 1
    assert i == len(w), (k, i, len(w))
    return out


@functools.lru_cache(None)
def hiza(k):
    d = json.load(open(os.path.join(VP, k + ".hiza.json")))
    return [(ch["start"], ch["end"], ch["text"]) for ch in d["characters"]]


def vis(t, k):
    if not k or not (BASLA[k] <= t < BASLA[k] + sure(k)):
        return None
    dt = math.floor((t - BASLA[k] + 0.03) * 20) / 20
    for _, _, a, b in kelimeler(k):
        if a - 0.03 <= dt < b:
            break
    else:
        return "M"
    for a, b, h in hiza(k):
        if a <= dt < max(b, a + 0.05):
            return O.harf_sekil(h) or "S"
    return "S"


@functools.lru_cache(None)
def _enerji_dizi(k):
    return np.convolve(zarf(k), np.ones(7) / 7, "same")


def enerji(t, k):
    if not k or k not in BASLA or not (BASLA[k] <= t < BASLA[k] + sure(k)):
        return 0.0
    z = _enerji_dizi(k)
    return float(z[min(int((t - BASLA[k]) * FPS), len(z) - 1)])


def parca(t, k):
    s = BASLA[k]
    ws = kelimeler(k)
    i = 0
    for pi in range(1, len(LINES[k])):
        if t >= s + min(w[2] for w in ws if w[0] == pi) - 0.06:
            i = pi
    return i


POP = {}
B1.enerji = enerji                      # 1. bölümün canlılık katmanı bu bölümün zamanlamasını kullansın
B1.POP = POP


def kirp(t, ofs=0.0):
    return ((t + ofs) % 3.1) < 0.12


def st(ifade, t, k=None, ad="", **kw):
    d = dict(ifade=ifade, agiz=agiz(t, k) if k else 0.0, kirp=kirp(t, len(ad) * 0.37), bob=3 * math.sin(t * 2.2 + len(ad)),
             _k=k, _ad=ad, vis=vis(t, k) if k else None, konus=bool(k))
    d.update(kw)
    return d


def _k(t, harf):
    k = konusan(t)
    return k if k and k[0] == harf else None


def kisi(c, x, y, s, ad, d, t):
    d = dict(d); d.setdefault("bacak", ("dur", 0))
    B1.kisi(c, x, y, s, ad, d, t)


# ---------------------------------------------------------------- karakterler: aşçıbaşı + aşçı kılığı
M.KARAKTER["ascibasi"] = dict(ten="#d9a27c", sac="#1c1410", sacstil="kulah_basi", ust="#6e4a2c", ust_tip="ascibasi",
                              goz="#3a2618", kadin=False, biyik=False, biyik_tip="kalin", biyik_renk="#16100c", yanak=0.32,
                              onluk=True, gobek=True, gerdan=True, kalin_kas=True,
                              pantolon="#4a3020", ayakkabi="#8a1c22", taban="#5a0f14")
M.KARAKTER["emre_a"] = dict(M.KARAKTER["emre_s"], onluk=True, kulah="asci")
M.KARAKTER["burak_a"] = dict(M.KARAKTER["burak"], onluk=True, kulah="asci", kapuson=False)
M.KARAKTER["dede_a"] = dict(M.KARAKTER["dede"], onluk=True)

_govde_onceki = M._govde


def _onluk(c, gobek=False):
    """Beyaz aşçı önlüğü (peştamal): boyundan askı, belde bağ, kumaş kıvrımları, birkaç leke."""
    for sx in (-1, 1):
        c.move_to(sx * 30, 70); c.curve_to(sx * 40, 20, sx * 40, 0, sx * 34, -10)
        c.set_source_rgb(0.1, 0.07, 0.06); c.set_line_width(16); c.stroke()
        c.move_to(sx * 30, 70); c.curve_to(sx * 40, 20, sx * 40, 0, sx * 34, -10)
        c.set_source_rgb(0.95, 0.93, 0.88); c.set_line_width(10); c.stroke()
    w0, w1 = (88, 150) if not gobek else (110, 200)
    c.move_to(-w0 * 0.75, 60); c.line_to(w0 * 0.75, 60); c.line_to(w0, 250)
    c.curve_to(w1, 330, w1, 450, w1 - 8, 520); c.line_to(-w1 + 8, 520); c.curve_to(-w1, 450, -w1, 330, -w0, 250); c.close_path()
    g = cairo.LinearGradient(-w1, 0, w1, 0)
    g.add_color_stop_rgb(0, 0.84, 0.82, 0.77); g.add_color_stop_rgb(0.45, 0.98, 0.97, 0.94); g.add_color_stop_rgb(1, 0.8, 0.78, 0.73)
    c.set_source(g); c.fill_preserve(); kont(c, 4)
    for k in range(-2, 3):                                                       # kumaş kıvrımları
        c.move_to(k * 32, 270); c.curve_to(k * 36, 360, k * 44, 440, k * 50, 516)
        c.set_source_rgba(0.6, 0.58, 0.52, 0.45); c.set_line_width(3); c.stroke()
    c.rectangle(-w0 - 6, 236, 2 * w0 + 12, 30); dol(c, "#ece8de", 3)              # bel bağı
    for sx in (-1, 1):
        c.move_to(sx * 12, 262); c.curve_to(sx * 30, 300, sx * 24, 330, sx * 36, 350)
        c.set_source_rgba(0.9, 0.88, 0.82, 1); c.set_line_width(10); c.stroke()
    for (lx, ly, r) in ((-40, 360, 9), (52, 420, 6), (18, 470, 7)):            # lekeler
        elips(c, lx, ly, r, r * 0.8); c.set_source_rgba(0.62, 0.42, 0.22, 0.35); c.fill()


def _govde(c, K):
    if K.get("ust_tip") == "ascibasi":                                           # aşçıbaşı: kahve entari, göbek, kırmızı kuşak
        u = K["ust"]
        c.move_to(-M.SHOULDER - 12, 40); c.curve_to(-M.SHOULDER - 8, 0, -80, -6, -45, -8); c.line_to(45, -8)
        c.curve_to(80, -6, M.SHOULDER + 8, 0, M.SHOULDER + 12, 40)
        c.curve_to(200, 180, 215, 380, 175, 520); c.line_to(-175, 520); c.curve_to(-215, 380, -200, 180, -M.SHOULDER - 12, 40)
        c.close_path(); dol(c, u)
        c.move_to(-34, -6); c.line_to(0, 70); c.line_to(34, -6); c.close_path(); dol(c, "#e8dcc4", 3)        # iç gömlek
        c.rectangle(-26, -48, 52, 46); dol(c, K["ten"])
        elips(c, 0, -6, 30, 12); c.set_source_rgba(*koyu(K["ten"], 0.85)); c.fill()
    else:
        _govde_onceki(c, K)
    if K.get("onluk"):
        _onluk(c, K.get("gobek", False))
    if K.get("ust_tip") == "ascibasi":
        c.rectangle(-160, 222, 320, 46); dol(c, "#a82222", 4)                    # kırmızı çizgili kuşak
        for k in range(3):
            c.move_to(-160, 234 + k * 12); c.line_to(160, 234 + k * 12)
            c.set_source_rgba(0.95, 0.8, 0.4, 0.6); c.set_line_width(3); c.stroke()


M._govde = _govde
_sac_on_onceki = M._sac_on


def _kulah(c, basi=False):
    """Osmanlı saray aşçısı külahı: uzun, beyaz keçe; aşçıbaşınınki daha uzun, dibinde kahve sarık."""
    ust = -500 if basi else -420
    tw = 78 if basi else 70                                                      # tepeye doğru daralan keçe külah
    c.move_to(-112, -206); c.curve_to(-116, -290, -tw - 10, ust + 120, -tw, ust + 36)
    c.curve_to(-tw + 6, ust - 12, tw - 6, ust - 12, tw, ust + 36)
    c.curve_to(tw + 10, ust + 120, 116, -290, 112, -206); c.curve_to(40, -228, -40, -228, -112, -206); c.close_path()
    g = cairo.LinearGradient(-124, 0, 124, 0)
    g.add_color_stop_rgb(0, 0.8, 0.78, 0.73); g.add_color_stop_rgb(0.4, 0.98, 0.97, 0.94); g.add_color_stop_rgb(1, 0.74, 0.72, 0.68)
    c.set_source(g); c.fill_preserve(); kont(c, 4)
    for k in range(-2, 3):                                                       # keçe kıvrımları
        c.move_to(k * 40, -230); c.curve_to(k * 38, -300, k * tw / 2.4, ust + 100, k * tw / 3, ust + 20)
        c.set_source_rgba(0.62, 0.6, 0.56, 0.45); c.set_line_width(3); c.stroke()
    if basi:                                                                     # rütbe: dibinde sarılı kahve sarık + altın iğne
        c.move_to(-122, -200); c.curve_to(-130, -230, -128, -256, -120, -266); c.curve_to(-40, -290, 40, -290, 120, -266)
        c.curve_to(128, -256, 130, -230, 122, -200); c.curve_to(40, -222, -40, -222, -122, -200); c.close_path()
        dol(c, "#7a4a24", 4)
        for k in range(3):
            y0 = -212 - k * 20
            c.move_to(-124, y0); c.curve_to(-40, y0 - 22, 40, y0 - 6, 124, y0 - 24)
            c.set_source_rgba(0.35, 0.2, 0.1, 0.7); c.set_line_width(3); c.stroke()
        elips(c, 0, -256, 14, 16); dol(c, "#e8b83a", 3); elips(c, 0, -256, 6, 7); dol(c, "#2a8a4a", 2)
    else:
        c.move_to(-114, -214); c.curve_to(-40, -238, 40, -238, 114, -214)
        c.set_source_rgba(0.7, 0.68, 0.62, 0.8); c.set_line_width(5); c.stroke()


def _sac_on(c, K, t):
    if K["sacstil"] == "kulah_basi":
        for sx in (-1, 1):                                                       # külahın altından görünen favoriler
            c.move_to(sx * 108, -200); c.curve_to(sx * 116, -170, sx * 114, -140, sx * 104, -120)
            c.line_to(sx * 96, -150); c.close_path(); dol(c, K["sac"])
        _kulah(c, True)
        return
    _sac_on_onceki(c, K, t)
    if K.get("kulah"):
        _kulah(c, False)


M._sac_on = _sac_on
_sac_arka_onceki = M._sac_arka


def _sac_arka(c, K, t):
    if K["sacstil"] == "kulah_basi":
        return
    return _sac_arka_onceki(c, K, t)


M._sac_arka = _sac_arka
_yuz_onceki = M._yuz


def _yuz(c, K, st_, t):
    if K.get("gerdan"):                                                          # gıdı: çenenin altında
        c.move_to(-86, -70); c.curve_to(-70, 4, 70, 4, 86, -70); c.curve_to(50, -30, -50, -30, -86, -70); c.close_path()
        dol(c, koyu(K["ten"], 0.93), 3)
    _yuz_onceki(c, K, st_, t)
    if K.get("kalin_kas"):                                                       # gür kaşlar
        ki, kd = M.KAS.get(st_.get("ifade", "sakin"), (0, 0))
        for sx in (-1, 1):
            x0, x1 = sx * 16, sx * 74
            y0, y1 = -207 + ki, -207 + kd
            if st_.get("ifade") == "sinsi" and sx == 1:
                y0, y1 = -221, -217
            c.move_to(x0, y0); c.curve_to(x0 + sx * 15, y0 - 10, x1 - sx * 15, y1 - 10, x1, y1)
            c.set_source_rgb(0.09, 0.06, 0.05); c.set_line_width(17); c.set_line_cap(1); c.stroke()
    gk = st_.get("goz_kirp", 0.0)
    if gk > 0:                                                                   # tek göz kırpma (sol göz)
        x, ey = -42, -165
        elips(c, x, ey, 29, 25); dol(c, K["ten"])
        c.move_to(x - 24, ey + 2); c.curve_to(x - 8, ey + 10 * gk, x + 8, ey + 10 * gk, x + 24, ey + 2)
        kont(c, 5)


M._yuz = _yuz


def kepce(c, x, y, aci, s=1.0):
    """Tahta kepçe: (x, y) tutma yeri, aci: sapın yönü (radyan, 0 = yukarı)."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    yuv(c, -11, -330, 22, 400, 10); c.set_source_rgb(0.1, 0.07, 0.06); c.fill()
    yuv(c, -8, -327, 16, 394, 8)
    g = cairo.LinearGradient(-8, 0, 8, 0); g.add_color_stop_rgb(0, 0.55, 0.36, 0.18); g.add_color_stop_rgb(0.5, 0.82, 0.6, 0.34)
    g.add_color_stop_rgb(1, 0.5, 0.32, 0.16); c.set_source(g); c.fill()
    elips(c, 0, -380, 62, 70); dol(c, "#b8844a", 5)
    elips(c, 0, -372, 46, 52); c.set_source_rgb(0.55, 0.36, 0.18); c.fill()
    elips(c, -16, -398, 10, 14); c.set_source_rgba(1, 0.95, 0.85, 0.4); c.fill()
    c.restore()


def kepceli(d, ad="ascibasi", aci=0.25, yan="sag", olcek=1.0):
    """Elde kepçe: kepçe çizilir, sonra el üstüne gelsin diye o kol yeniden çizilir."""
    K = M.KARAKTER[ad]
    var = (150, 300) if yan == "sag" else (-150, 300)
    el = d.setdefault("eller", {}).get(yan, var)
    d["eller"][yan] = el
    d["el_" + yan] = "yumruk"
    onceki = d.get("on_ciz")
    omuz = M.SHOULDER - 8 if yan == "sag" else -M.SHOULDER + 8
    yon = -1 if yan == "sag" else 1

    def ciz(cc):
        if onceki:
            onceki(cc)
        kepce(cc, el[0] + 14 * (1 if yan == "sag" else -1), el[1] + 6, aci, olcek)
        M._kol(cc, K, omuz, 34, el[0], el[1], yon, "yumruk")
    d["on_ciz"] = ciz
    return d


def kol_onde(d, ad):
    return B1.kol_onde(d, ad)


# ---------------------------------------------------------------- arka planlar
B1.UFUK.update({8: 1000, 9: 760, 12: 900})
EDGE = 1165                                          # tezgâhın arka kenarı (ekranda)
TZ, TFY = 1.7, 43


def tezgah(c, dx=0.0, blur=0, on=False):
    """Tezgâh: on=True ise yalnız tezgâhın ön kısmı (karakterlerin önüne) çizilir."""
    bg_ciz(c, 10, z=TZ, fx_=540 - dx, fy_=TFY, dx=0, blur=blur, clip_y=EDGE if on else None)


def ayakta(c, x, yf, ad, d, t, n=8, golge_a=0.45):
    return B1.ayakta(c, x, yf, ad, d, t, n, golge_a)


def kamera(c, t):
    """El kamerası: hafif nefes alıp veren çerçeve."""
    c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
    c.translate(-W / 2 + 5 * math.sin(t * 1.13) + 2 * math.sin(t * 3.7), -H / 2 + 4 * math.sin(t * 1.71 + 1))


def sars(c, t, t0, d=0.35, guc=18):
    u = t - t0
    if 0 <= u < d:
        k = (1 - u / d) ** 2
        c.translate(guc * k * math.sin(u * 90), guc * 0.7 * k * math.cos(u * 77))


def ates(c, x, y, w, t, a=1.0, tohum=0):
    """Titreyen alevler + sıcak parıltı (arka plandaki ocakların üstüne)."""
    c.save()
    c.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y - w * 0.2, 0, x, y - w * 0.2, w * 1.6)
    p = 0.75 + 0.25 * math.sin(t * 17 + tohum) * math.sin(t * 7.3 + tohum * 2)
    g.add_color_stop_rgba(0, 1, 0.55, 0.15, 0.35 * a * p); g.add_color_stop_rgba(1, 1, 0.4, 0.1, 0)
    c.arc(x, y - w * 0.2, w * 1.6, 0, 2 * math.pi); c.set_source(g); c.fill()
    c.set_operator(cairo.OPERATOR_OVER)
    n = 5
    for i in range(n):
        fx_ = x + (i - (n - 1) / 2) * w / n * 1.1
        h = w * (0.55 + 0.35 * abs(math.sin(t * (9 + i * 1.7) + tohum + i * 2.1)))
        sal = w * 0.06 * math.sin(t * 13 + i * 3 + tohum)
        bw = w / n * 0.75
        for k, (col, f) in enumerate((((1, 0.45, 0.08), 1.0), ((1, 0.78, 0.2), 0.68), ((1, 0.97, 0.75), 0.36))):
            hh, bb = h * f, bw * f
            c.move_to(fx_ - bb, y); c.curve_to(fx_ - bb, y - hh * 0.5, fx_ + sal, y - hh * 0.7, fx_ + sal * 1.5, y - hh)
            c.curve_to(fx_ + sal, y - hh * 0.6, fx_ + bb, y - hh * 0.45, fx_ + bb, y); c.close_path()
            c.set_source_rgba(*col, (0.85 - 0.1 * k) * a); c.fill()
    c.restore()


def fokur(c, cx, cy, rx, ry, t, a=1.0, tohum=0, sicrama=True):
    """Kazan yüzeyinde kabarıp patlayan kabarcıklar, sıçrayan damlalar."""
    rng = np.random.default_rng(tohum)
    n = 16
    for i in range(n):
        per = rng.uniform(0.5, 0.9); ofs = rng.uniform(0, 1)
        ph = (t / per + ofs) % 1.0
        ang = rng.uniform(0, 2 * math.pi); rr = math.sqrt(rng.uniform(0, 0.85))
        bx_ = cx + rx * rr * math.cos(ang); by_ = cy + ry * rr * math.sin(ang)
        R = rng.uniform(0.05, 0.11) * rx * (0.6 if rx > 250 else 1.0)
        if ph < 0.8:                                                           # kabarır
            r = R * ease(ph / 0.8)
            elips(c, bx_, by_ - r * 0.5, r, r * 0.8)
            c.set_source_rgba(1, 0.9, 0.6, 0.35 * a); c.fill_preserve()
            c.set_source_rgba(1, 1, 0.92, 0.85 * a); c.set_line_width(max(1.5, r * 0.12)); c.stroke()
            elips(c, bx_ - r * 0.35, by_ - r * 0.85, r * 0.22, r * 0.16); c.set_source_rgba(1, 1, 1, 0.9 * a); c.fill()
        else:                                                                  # patlar: halka + damlalar
            q = (ph - 0.8) / 0.2
            elips(c, bx_, by_, R * (1 + 1.2 * q), R * 0.35 * (1 + 1.2 * q))
            c.set_source_rgba(1, 0.95, 0.8, 0.7 * (1 - q) * a); c.set_line_width(3); c.stroke()
            if sicrama:
                for k in (-1, 0, 1):
                    dx_ = k * R * 0.9 * q; dy_ = -R * 2.2 * math.sin(math.pi * q)
                    elips(c, bx_ + dx_, by_ + dy_, R * 0.12, R * 0.16); c.set_source_rgba(1, 0.85, 0.45, 0.9 * (1 - q) * a); c.fill()


def tencere(c, x, y, t, s=1.0):
    """Tezgâhtaki bakır tencere: içinde fokurdayan çorba, üstünde buhar. (x, y) ağız merkezi."""
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 130, 34); dol(c, "#7a3a12", 4)                                # ağız (iç)
    elips(c, 0, 4, 118, 27); c.set_source_rgb(0.86, 0.55, 0.2); c.fill()
    dalga = 3 * math.sin(t * 9)
    elips(c, -20, 2 + dalga * 0.3, 70, 12); c.set_source_rgba(1, 0.8, 0.45, 0.45); c.fill()
    fokur(c, 0, 4, 105, 20, t, 1.0, 21, True)
    c.move_to(-130, 0); c.curve_to(-140, 90, -110, 150, -70, 160); c.line_to(70, 160)
    c.curve_to(110, 150, 140, 90, 130, 0); c.curve_to(80, 30, -80, 30, -130, 0); c.close_path()   # gövde
    g = cairo.LinearGradient(-140, 0, 140, 0)
    g.add_color_stop_rgb(0, 0.45, 0.2, 0.08); g.add_color_stop_rgb(0.35, 0.92, 0.55, 0.28); g.add_color_stop_rgb(0.55, 0.75, 0.38, 0.16)
    g.add_color_stop_rgb(1, 0.4, 0.18, 0.07); c.set_source(g); c.fill_preserve(); kont(c, 4)
    elips(c, -60, 70, 18, 40); c.set_source_rgba(1, 0.9, 0.7, 0.35); c.fill()
    for sx in (-1, 1):                                                           # kulplar
        c.arc(sx * 140, 40, 22, 0, 2 * math.pi); c.set_source_rgb(0.1, 0.07, 0.06); c.set_line_width(12); c.stroke()
        c.arc(sx * 140, 40, 22, 0, 2 * math.pi); c.set_source_rgb(0.75, 0.42, 0.18); c.set_line_width(7); c.stroke()
    c.move_to(-130, 0); c.curve_to(-80, 30, 80, 30, 130, 0)
    c.set_source_rgb(0.95, 0.65, 0.35); c.set_line_width(7); c.stroke()
    c.restore()
    buhar(c, x, y - 10, t, 5, 0.55, 0.8 * s)


# arka planlardaki kazan ve ocakların yerleri (arka plan koordinatı)
CANLI = {
    8: dict(ates=[(105, 1215, 90, 1), (966, 1240, 80, 2), (535, 968, 70, 3)],
            kazan=[(194, 1004, 150, 22, 4), (861, 1070, 155, 22, 5)]),
    9: dict(ates=[(430, 1262, 100, 6), (682, 1182, 50, 7)],
            kazan=[(436, 1082, 92, 16, 8), (672, 1072, 64, 12, 9)]),
    11: dict(ates=[(330, 1700, 260, 10), (760, 1700, 260, 11)],
             kazan=[(535, 925, 390, 55, 12)]),
    12: dict(ates=[(578, 1258, 70, 13)], kazan=[]),
}


def canli(c, n, t, a=1.0):
    """Arka planı canlandır: ocaklarda alev, kazanlarda fokurdama, buhar."""
    d = CANLI.get(n, {})
    for (x, y, w, tohum) in d.get("ates", []):
        ates(c, x, y, w, t, a if n != 12 else 0.45 * a, tohum)
    for (x, y, rx, ry, tohum) in d.get("kazan", []):
        if n in (8, 9):                                                         # yandan görülen kazan: ağzında kabarcık + buhar
            fokur(c, x, y - ry * 0.3, rx * 0.8, ry * 0.6, t, a, tohum, True)
            buhar(c, x, y - 10, t + tohum, 3, 0.35, rx / 160)
        else:
            fokur(c, x, y, rx, ry, t, a, tohum, True)


def buhar(c, x, y, t, n=5, a=0.5, s=1.0):
    for i in range(n):
        ph = (t * 0.35 + i / n) % 1.0
        yy = y - 380 * s * ph; xx = x + 40 * s * math.sin(ph * 6 + i)
        r = (40 + 90 * ph) * s
        g = cairo.RadialGradient(xx, yy, 0, xx, yy, r)
        g.add_color_stop_rgba(0, 1, 0.97, 0.92, a * (1 - ph) * math.sin(ph * math.pi)); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.arc(xx, yy, r, 0, 2 * math.pi); c.set_source(g); c.fill()


# ================================================================ sahneler
def asci_st(t, ifade="sakin", **kw):
    k = _k(t, "A")
    return st(ifade, t, k, "ascibasi", **kw)


def emre_st(t, ifade="endise", ad="emre_a", **kw):
    return st(ifade, t, _k(t, "E"), ad, **kw)


def burak_st(t, ifade="gulumse", ad="burak_a", **kw):
    return st(ifade, t, _k(t, "B"), ad, **kw)


def kostumlu(t):
    return t >= POF


# ---- 0) "SİZ SEÇTİNİZ": 1. bölümün kartı, A mühürlenir
SECENEK1 = (("A", "AŞÇI KILIĞINA GİRSİNLER", "#b3161f"), ("B", "YENİÇERİYE TESLİM OLSUNLAR", "#1d4fa8"))
SECENEK2 = (("A", "TELEFONDAN TARİFE BAKSINLAR", "#b3161f"), ("B", "DOMATESSİZ MENEMEN YAPSINLAR", "#1d4fa8"))


def kart(s, u, secenek, acilis=False):
    """'SEN SEÇ' kartı (1. bölümle aynı düzen). acilis=True: önceki kart, A mühürlenir, B söner."""
    import cv2
    b_ = 1.0 if acilis else ease(ramp(u, 0.0, 0.35))
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    k = int(30 * b_) * 2 + 1
    if k > 1:
        a[:] = cv2.GaussianBlur(a, (k, k), 0); s.mark_dirty()
    c = cairo.Context(s)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.08, 0.02, 0.02, 0.76 * b_); c.fill()
    p = 1.0 if acilis else ease(ramp(u, 0.1, 0.3))
    pop = 1.0 if acilis else 1 + 0.25 * math.sin(math.pi * ramp(u, 0.1, 0.4))
    c.save(); c.translate(540, 560); c.scale(pop, pop)
    yazi(c, "SEN SEÇ!", 0, 0, 130, "#ffd23f", 16, p)
    c.restore()
    if acilis:
        yazi(c, "Kankalar şimdi ne yapsın?", 540, 680, 52, "#ffffff", 10, p)
    else:                                                                     # aciliyet: kırmızı nabız
        nb = 1 + 0.06 * max(0, math.sin(u * 2 * math.pi * 2.2)) ** 6
        c.save(); c.translate(540, 680); c.scale(nb, nb)
        yazi(c, "Hünkâr'ın sofrasına 1 saat!", 0, 0, 52, "#ff5a4a", 10, p)
        c.restore()
    for i, (h, metin, renk) in enumerate(secenek):
        q = 1.0 if acilis else ease(ramp(u, 0.45 + 0.25 * i, 0.7 + 0.25 * i))
        if q <= 0:
            continue
        y = 840 + i * 210
        yan = 0.0
        if acilis:
            yan = (0.6 + 0.4 * math.sin(u * 14)) if i == 0 and u > 0.3 else 0.0
        elif u > 1.0:
            v = (u - 1.0) / 0.55
            if int(v) % 2 == i:
                yan = math.sin(math.pi * (v % 1))
        son = 1.0 - (0.75 * ease(ramp(u, 0.3, 0.5)) if acilis and i == 1 else 0.0)
        c.save(); c.translate(-700 * (1 - q) * (1 if i == 0 else -1), 0)
        c.translate(540, y); c.scale(1 + 0.05 * yan, 1 + 0.05 * yan); c.translate(-540, -y)
        c.push_group()
        for k_ in range(6, 0, -1):
            yuv(c, 90 - 6 * k_, y - 85 - 6 * k_, 900 + 12 * k_, 170 + 12 * k_, 40 + 6 * k_)
            c.set_source_rgba(1, 0.85, 0.3, 0.09 * yan); c.fill()
        yuv(c, 90, y - 85, 900, 170, 40); c.set_source_rgba(*hx(renk, 0.95)); c.fill_preserve()
        if yan > 0:
            c.set_source_rgba(1, 1, 1, 0.18 * yan); c.fill_preserve()
        c.set_source_rgba(1, 0.85 + 0.15 * yan, 0.3 + 0.5 * yan, 1); c.set_line_width(6 + 4 * yan); c.stroke()
        elips(c, 180, y, 58, 58); c.set_source_rgb(1, 0.85, 0.3); c.fill()
        yazi(c, h, 180, y + 30, 84, "#3a0a0a", 0)
        bo = 54 if len(metin) <= 20 else (40 if len(metin) <= 26 else 34)
        yazi(c, metin, 270, y + 13, bo, "#ffffff", 8, 1.0, hiza=0)
        if not acilis and i == 0:                                              # telefon şarjı %3: yanıp söner
            bx_, by_ = 930, y - 88
            yan_ = 0.55 + 0.45 * (int(u * 4) % 2)
            c.save(); c.translate(bx_, by_); c.scale(1.35, 1.35); c.translate(-bx_, -by_)
            yuv(c, bx_ - 52, by_ - 24, 104, 48, 10); c.set_source_rgba(0.1, 0.05, 0.05, 0.95); c.fill_preserve()
            c.set_source_rgba(1, 1, 1, 1); c.set_line_width(4); c.stroke()
            c.rectangle(bx_ + 52, by_ - 9, 8, 18); c.set_source_rgb(1, 1, 1); c.fill()
            c.rectangle(bx_ - 46, by_ - 18, 12, 36); c.set_source_rgba(1, 0.15, 0.1, yan_); c.fill()
            yazi(c, "%3", bx_ + 10, by_ + 13, 34, "#ff4a3a", 0, yan_)
            c.restore()
        c.pop_group_to_source(); c.paint_with_alpha(son)
        c.restore()
    if acilis:                                                                # mühür: SİZ SEÇTİNİZ ✓
        m = ease(ramp(u, 0.3, 0.4))
        if m > 0:
            sc = 2.2 - 1.2 * m
            c.save(); c.translate(660, 962); c.rotate(-0.1); c.scale(sc * 0.8, sc * 0.8)
            yuv(c, -300, -66, 600, 132, 18); c.set_source_rgba(0.96, 0.92, 0.85, 0.95 * m); c.fill_preserve()
            c.set_source_rgba(0.8, 0.08, 0.08, m); c.set_line_width(12); c.stroke()
            yuv(c, -284, -50, 568, 100, 12); c.set_line_width(4); c.stroke()
            yazi(c, "SİZ SEÇTİNİZ ✓", 0, 24, 66, "#c41010", 0, m)
            c.restore()
        r = ease(ramp(u, 0.55, 0.75))
        yazi(c, "1. bölümde yorumlardan çıktı!", 540, 1260, 48, "#ffd23f", 9, r)
    else:
        r = ease(ramp(u, 1.2, 1.45))
        nab = 1 + 0.05 * math.sin(u * 12) * (u > 1.45)
        c.save(); c.translate(540, 1250); c.scale(nab, nab)
        yazi(c, "Yorumlara A ya da B yaz", 0, 0, 58, "#ffd23f", 10, r)
        yazi(c, "En çok seçilen yarın oluyor!", 0, 80, 46, "#ffffff", 8, r)
        c.restore()


# ---- 1) mutfak kapısı: koşarak gelinir, aşçıbaşı kapıyı tutar
def sahne_kapi(c, t):
    u = t - ACIL
    kos = 1 - ease(ramp(t, ASCI_GIR - 0.05, ASCI_GIR + 0.2))
    z = 1.0 + 0.55 * ease(ramp(u, 0, ASCI_GIR - ACIL + 0.15)) + 0.12 * ease(ramp(t, BASLA["A01"], _uc("A01")))
    c.save()
    if kos > 0:
        B1.kamera_kos(c, t, kos)
    uzay(c, z, 540, 1010)
    bg_ciz(c, 9)
    canli(c, 9, t)
    buhar(c, 470, 1300, t, 5, 0.45, 1.2); buhar(c, 640, 1250, t + 0.5, 4, 0.35, 1.0)
    g = ease(ramp(t, ASCI_GIR, ASCI_GIR + 0.16))
    if g > 0:
        x = 540 + 420 * (1 - g)
        yak = ease(ramp(t, BASLA["A01"] + 0.05, BASLA["A01"] + 0.3))
        d = asci_st(t, "saskin" if t < BASLA["A01"] + 0.5 else "gulumse", bak=(0, 0.2), oval=True,
                    eller={"sol": (-150 - 90 * yak, 330 - 300 * yak), "sag": (150 + 90 * yak, 330 - 300 * yak)},
                    el_sol="acik", el_sag="acik")
        POP["ascibasi"] = (ASCI_GIR + 0.12, BASLA["A01"])
        ayakta(c, x, 1475, "ascibasi", d, t, n=9)
    c.restore()
    isik(c, 0.8)
    sh = ease(ramp(t, BASLA["A01"], BASLA["A01"] + 0.15)) * (1 - ease(ramp(t, BASLA["A01"] + 0.9, BASLA["A01"] + 1.3)))
    if sh > 0.01:                                                                 # Emre'nin elleri: irkilme
        pov_el(c, 240, 1980 - 340 * sh, sag=False, el="acik")
        pov_el(c, 840, 1980 - 340 * sh, sag=True, el="acik")


# ---- 2) üçlü: "Evet abi, biziz!"
def _uclu(c, t, kostum, asci_ifd="gulumse", isaret=0.0):
    yf = 1800
    da = asci_st(t, asci_ifd, bak=(0.6, 0), eller={"sol": (-170, 300), "sag": (170 + 40 * isaret, 260 - 470 * isaret)})
    kepceli(da, aci=0.05 + 0.75 * isaret)
    ayakta(c, 220, yf, "ascibasi", da, t)
    eb = "emre_a" if kostum else "emre_s"
    bb = "burak_a" if kostum else "burak"
    de = emre_st(t, "panik", eb, bak=(-0.6, 0), oval=True)
    ayakta(c, 560, yf - 10, eb, de, t)
    if t < BASLA["E07"]:
        db = burak_st(t, "gulumse", bb, bak=(-0.6, 0), eller={"sol": (-128, 380), "sag": (230, -40 + 30 * math.sin(t * 13))},
                      el_sag="acik")
    else:
        db = burak_st(t, "gulumse", bb, bak=(-0.4, 0))
    ayakta(c, 870, yf, bb, db, t)


def sahne_uclu(c, t):
    u = t - BASLA["B06"]
    c.save(); uzay(c, 1.12 + 0.02 * u, 540, 1250, dx=-10 * u)
    bg_ciz(c, 8)
    canli(c, 8, t)
    _uclu(c, t, False)
    c.restore()
    isik(c, 0.8)
    ter(c, 640, 760 + 40 * ((t * 1.5) % 1), 1.0, 0)


# ---- 3) Emre kameraya: "Aşçı kılığını siz seçtiniz... sağ olun ya!"
def sahne_emre_kamera(c, t):
    u = t - BASLA["E07"]
    don = ease(ramp(u, 0.0, 0.18))
    bg_ciz(c, 8, z=1.6, fy_=1000, blur=8)
    d = emre_st(t, "bos", "emre_s", bak=(0.8 * (1 - don), 0), bas_aci=-6 * don,
                eller={"sol": (-128, 380), "sag": (128, 380)})
    if u > 1.3:                                                                   # "sağ olun ya" — iki el iki yana açılır
        q = ease(ramp(u, 1.3, 1.55))
        d["eller"] = {"sol": (-128 - 130 * q, 380 - 120 * q), "sag": (128 + 130 * q, 380 - 120 * q)}
        d["el_sol"] = d["el_sag"] = "acik"
    POP["emre_s"] = (BASLA["E07"] + 0.02,)
    kisi(c, 540, 770 - 20 * u, 1.95 + 0.04 * u, "emre_s", d, t)
    isik(c, 0.8)


# ---- 4) kıyafetler fırlatılır, POF: aşçı kılığı
def sahne_kostum(c, t):
    u = t - FIRLAT
    c.save(); uzay(c, 1.06, 540, 1250)
    bg_ciz(c, 8)
    canli(c, 8, t)
    isaret = ease(ramp(u, 0.0, 0.15)) * (1 - ease(ramp(t, POF + 0.4, POF + 0.7))) + \
        ease(ramp(t, BASLA["A02"] + 1.0, BASLA["A02"] + 1.3)) * 0.8
    _uclu(c, t, kostumlu(t), "gulumse", min(1, isaret))
    for i, (hx_, hy_) in enumerate(((560, 1080), (870, 1080))):                   # uçan beyaz bohçalar
        f = ramp(t, FIRLAT + 0.04 * i, POF)
        if 0 < f < 1:
            x = 300 + (hx_ - 300) * f; y = 900 + (hy_ - 900) * f - 300 * math.sin(math.pi * f)
            c.save(); c.translate(x, y); c.rotate(f * 9)
            yuv(c, -60, -40, 120, 80, 20); dol(c, "#f4f1ea", 4)
            elips(c, 0, -46, 34, 26); dol(c, "#f4f1ea", 4)
            c.restore()
    for hx_ in (560, 870):                                                        # duman bulutu
        p = ramp(t, POF - 0.05, POF + 0.5)
        if 0 < p < 1:
            for k in range(9):
                a_ = k * 0.7
                r = 60 + 160 * ease(p)
                xx = hx_ + r * math.cos(a_) * 0.9; yy = 1150 + r * math.sin(a_) * 1.2
                elips(c, xx, yy, 90 * (1 - 0.4 * p), 90 * (1 - 0.4 * p))
                c.set_source_rgba(1, 1, 1, 0.85 * (1 - p)); c.fill()
            for k in range(6):                                                    # parıltılar
                a_ = k * 1.05 + 0.3
                r = 120 + 260 * p
                M.yildiz(c, hx_ + r * math.cos(a_), 1050 + r * math.sin(a_), 26 * (1 - p), "#ffe066") if hasattr(M, "yildiz") else None
    c.restore()
    isik(c, 0.8)


def sahne_yutkun(c, t):
    """Emre yakın plan: 'Hünkârımızın sofrasına...' — yutkunur."""
    u = t - (BASLA["A02"] + 2.0)
    bg_ciz(c, 8, z=1.6, fy_=1000, dx=-60, blur=8)
    yut = math.sin(math.pi * ramp(t, YUTKUN, YUTKUN + 0.35))
    d = emre_st(t, "panik", "emre_a", bak=(-0.7, 0.1), oval=True, bas_dy=10 * yut)
    kisi(c, 540, 760 - 10 * u, 1.8 + 0.05 * u, "emre_a", d, t)
    ter(c, 700, 480 + 80 * ramp(t, YUTKUN - 0.3, YUTKUN + 0.3), 1.6, 0)
    if yut > 0:                                                                  # boğazda yutkunma
        elips(c, 540, 760 + 50 * 1.8 + 20 * yut, 22, 14); c.set_source_rgba(0.6, 0.35, 0.25, 0.5 * yut); c.fill()
    isik(c, 0.8)


# ---- 5) tezgâh: menemen / domates / patates
def sahne_tezgah(c, t):
    dx = 0.0
    c.save()
    if t < BASLA["A03"]:                                                         # yavaş yaklaşma: önce fısıltıya, sonra Burak'a
        uzay(c, 1.0 + 0.035 * (t - BASLA["B07"]), 420 if t < BASLA["B08"] else 640, 760)
    else:
        uzay(c, 1.0 + 0.04 * (t - BASLA["B09"]), 520, 760)
    tezgah(c, dx)
    # aşçıbaşı sağda, kazanı karıştırıyor / dinliyor
    b08 = t >= BASLA["B08"]
    w_ = t * 6.5
    kar = 0.0 if b08 and t < BASLA["B09"] else 1.0                              # konuşulunca karıştırmayı bırakır
    ad = asci_st(t, "sakin" if not b08 else "saskin", bak=(-0.7, 0), oval=b08,
                 eller={"sol": (-175 + 22 * math.cos(w_) * kar, 215 + 10 * math.sin(w_) * kar), "sag": (150, 330)})
    kepceli(ad, aci=math.pi - 0.1 + 0.12 * math.cos(w_) * kar, yan="sol", olcek=0.72)
    POP["ascibasi"] = (BASLA["B08"] + 0.9,)
    kisi(c, 880, 765, 0.9, "ascibasi", ad, t)
    # Emre ve Burak
    fis = BASLA["B07"] <= t < _uc("B07")
    if fis:                                                                      # Burak fısıldar: Emre'ye eğilir, eli ağzında
        de = emre_st(t, "endise", bak=(0.8, 0), bas_aci=6)
        db = burak_st(t, "sinsi", bak=(-1, 0), bas_aci=-14, eller={"sol": (-60, -60), "sag": (128, 380)}, el_sol="acik")
        B1.kol_onde(db, "burak_a")
        bx = 470
    elif t < BASLA["B09"]:                                                       # "Abi, bize domates lazım!"
        de = emre_st(t, "endise", bak=(0.8, 0))
        db = burak_st(t, "gulumse", bak=(1, 0), eller={"sol": (-128, 380), "sag": (230, 60)}, el_sag="acik")
        bx = 540
    else:                                                                        # "Tamam, patates kızartması o zaman." omuz silker
        sil = abs(math.sin(math.pi * ramp(t, BASLA["B09"], BASLA["B09"] + 0.5)))
        de = emre_st(t, "panik", bak=(0.8, 0), oval=True)
        db = burak_st(t, "gulumse", bak=(1, 0), bas_dy=-14 * sil,
                      eller={"sol": (-250, 250 - 40 * sil), "sag": (250, 250 - 40 * sil)}, el_sol="acik", el_sag="acik")
        bx = 540
    kisi(c, 200, 775, 0.9, "emre_a", de, t)
    kisi(c, bx, 765, 0.92, "burak_a", db, t)
    tezgah(c, dx, on=True)
    tencere(c, 742, 1178, t, 0.95)
    c.restore()
    isik(c, 0.75)


def baloncuk(c, x, y, t0, t, ne):
    """Düşünce balonu: domates ya da patates + soru işareti."""
    p = ease(ramp(t, t0, t0 + 0.2))
    if p <= 0:
        return
    c.save(); c.translate(x, y); c.scale(p, p)
    for i, (bx_, by_, r) in enumerate(((-150, 170, 14), (-110, 125, 22))):
        elips(c, bx_, by_, r, r); dol(c, "#ffffff", 4)
    elips(c, 0, 0, 175, 125); dol(c, "#ffffff", 5)
    if ne == "domates":
        elips(c, -40, 10, 62, 54); dol(c, "#d8322a", 4)
        elips(c, -58, -6, 14, 10); c.set_source_rgba(1, 1, 1, 0.5); c.fill()
        for k in range(5):
            a_ = -math.pi / 2 + (k - 2) * 0.55
            c.move_to(-40, -40); c.line_to(-40 + 34 * math.cos(a_), -40 + 26 * math.sin(a_) + 8)
            c.set_source_rgb(0.2, 0.55, 0.2); c.set_line_width(10); c.set_line_cap(1); c.stroke()
    else:
        c.save(); c.translate(-40, 8); c.rotate(0.3)
        elips(c, 0, 0, 70, 46); dol(c, "#c89a5a", 4)
        for (px, py) in ((-30, -10), (10, 14), (30, -16), (-6, -24)):
            elips(c, px, py, 5, 4); c.set_source_rgba(0.45, 0.3, 0.15, 0.8); c.fill()
        c.restore()
    sal = 1 + 0.1 * math.sin(t * 10)
    c.save(); c.translate(80, 30); c.scale(sal, sal)
    yazi(c, "?", 0, 0, 150, "#ff3b3b", 10)
    c.restore()
    c.restore()


def sahne_asci_yakin(c, t, k):
    """Aşçıbaşı yakın: 'Domates de ne?!' / 'Patates... o da ne?' (şüpheyle yaklaşır)."""
    u = t - BASLA[k]
    if k == "A03":
        tezgah(c, -150, blur=9)
        d = asci_st(t, "saskin", bak=(0, 0), oval=True, bas_aci=-8)
        kisi(c, 520, 700, 1.75, "ascibasi", d, t)
        baloncuk(c, 760, 330, BASLA[k] + 0.1, t, "domates")
    else:
        z = ease(ramp(u, 0, 1.6))
        tezgah(c, -150, blur=9)
        ifd = "sinsi" if u < 0.95 else "kizgin"
        d = asci_st(t, ifd, bak=(0, 0), bas_aci=4 * math.sin(u * 2))
        kisi(c, 540, 720 + 80 * z, 1.75 + 0.45 * z, "ascibasi", d, t)
        baloncuk(c, 780, 300, BASLA[k] + 0.1, t, "patates")
    isik(c, 0.8)


# ---- 6) fısıltı: "Kanka... ikisi de daha Osmanlı'ya gelmemiş!"
def sahne_fisil(c, t):
    u = t - BASLA["E06"]
    tezgah(c, 120, blur=8)
    db = burak_st(t, "saskin", bak=(-1, 0), oval=True)
    kisi(c, 820, 840, 1.55, "burak_a", db, t)
    de = emre_st(t, "panik", bak=(1, 0), oval=True, bas_aci=10, eller={"sol": (-128, 380), "sag": (165, -85)}, el_sag="acik")
    B1.kol_onde(de, "emre_a")
    kisi(c, 330 + 12 * math.sin(u * 30) * (u < 0.3), 820, 1.6, "emre_a", de, t)
    ter(c, 470, 510 + 60 * ((t * 1.3) % 1), 1.4, 0)
    isik(c, 0.8)
    bilgi_kart(c, t)


def bilgi_kart(c, t):
    p = ease(ramp(t, BILGI, BILGI + 0.15))
    if p <= 0:
        return
    sc = 1.3 - 0.3 * p
    c.save(); c.translate(540, 412); c.rotate(-0.03); c.scale(sc, sc)
    yuv(c, -400, -80, 800, 160, 30); c.set_source_rgba(0.1, 0.06, 0.04, 0.88 * p); c.fill_preserve()
    c.set_source_rgba(*hx("#e8b83a", p)); c.set_line_width(5); c.stroke()
    for i, ne in enumerate(("domates", "patates")):                                # ikonlar + kırmızı çarpı
        x = -320 + i * 130
        c.save(); c.translate(x, 0)
        if ne == "domates":
            elips(c, 0, 4, 42, 36); dol(c, "#d8322a", 3)
            c.move_to(-14, -30); c.line_to(0, -22); c.line_to(14, -30); c.set_source_rgb(0.2, 0.55, 0.2); c.set_line_width(8); c.stroke()
        else:
            c.rotate(0.3); elips(c, 0, 0, 48, 32); dol(c, "#c89a5a", 3)
        c.restore()
        c.move_to(x - 44, -44); c.line_to(x + 44, 44); c.move_to(x + 44, -44); c.line_to(x - 44, 44)
        c.set_source_rgba(0.9, 0.08, 0.08, p); c.set_line_width(12); c.set_line_cap(1); c.stroke()
    yazi(c, "1520'DE YOKTU!", 150, 22, 64, "#ffd23f", 8, p)
    c.restore()


# ---- 7) gong + "Sofraya bir saat!"
def sahne_gong(c, t):
    u = t - GONG
    c.save()
    sars(c, t, GONG, 0.5, 26)
    uzay(c, 1.55, 960, 470)
    bg_ciz(c, 11)
    canli(c, 11, t)
    v = ease(ramp(u, -0.25, 0.0))                                                  # kepçe sağdan gelip gonga vurur
    geri = ease(ramp(u, 0.0, 0.25))
    kepce(c, 1250 - 200 * v + 60 * geri, 760 - 60 * v, -1.2 + 0.5 * v - 0.3 * geri, 1.0)
    for k in range(3):                                                             # titreşim halkaları
        q = ramp(u, 0.0 + 0.08 * k, 0.5 + 0.08 * k)
        if 0 < q < 1:
            c.arc(955, 470, 120 + 340 * q, 0, 2 * math.pi)
            c.set_source_rgba(1, 0.9, 0.6, 0.6 * (1 - q)); c.set_line_width(14 * (1 - q) + 2); c.stroke()
    c.restore()
    isik(c, 0.7)


def kum_saati(c, x, y, t, t0):
    p = ease(ramp(t, t0, t0 + 0.18))
    if p <= 0:
        return
    sc = (1.4 - 0.4 * p)
    c.save(); c.translate(x, y); c.scale(sc, sc)
    yuv(c, -330, -80, 660, 160, 34); c.set_source_rgba(0.1, 0.05, 0.03, 0.85 * p); c.fill_preserve()
    c.set_source_rgba(*hx("#e8b83a", p)); c.set_line_width(5); c.stroke()
    c.save(); c.translate(-240, 0); c.rotate(0.15 * math.sin(t * 6))
    c.rectangle(-44, -62, 88, 12); dol(c, "#8a5a2a", 3); c.rectangle(-44, 50, 88, 12); dol(c, "#8a5a2a", 3)
    c.move_to(-34, -50); c.line_to(34, -50); c.line_to(4, 0); c.line_to(34, 50); c.line_to(-34, 50); c.line_to(-4, 0); c.close_path()
    c.set_source_rgba(0.85, 0.95, 1, 0.5); c.fill_preserve(); kont(c, 3)
    akan = ramp(t, t0, t0 + 3.0)
    c.move_to(-26 * (1 - akan), -44 + 40 * akan); c.line_to(26 * (1 - akan), -44 + 40 * akan); c.line_to(0, -2); c.close_path()
    c.set_source_rgb(0.95, 0.78, 0.35); c.fill()
    c.move_to(-30, 50); c.line_to(30, 50); c.line_to(0, 50 - 40 * akan - 6); c.close_path(); c.fill()
    c.restore()
    yazi(c, "1 SAAT!", 60, 30, 90, "#ffd23f", 10, p)
    c.restore()


def sahne_bagir(c, t):
    u = t - BASLA["A05"]
    c.save(); sars(c, t, BASLA["A05"], 0.3, 10)
    c.save(); uzay(c, 1.25, 540, 900)
    bg_ciz(c, 11, blur=7)
    canli(c, 11, t, 0.7)
    c.restore()
    buhar(c, 540, 900, t, 6, 0.4, 1.4)
    d = ofke(asci_st(t, "kizgin", bak=(0, 0), eller={"sol": (-150, 330), "sag": (170, 120)}), 0.5)
    kepceli(d, aci=0.15)
    POP["ascibasi"] = (BASLA["A05"],)
    kisi(c, 540, 870, 1.8 + 0.05 * u, "ascibasi", d, t)
    c.restore()
    isik(c, 0.8)
    kum_saati(c, 650, 330, t, BASLA["A05"] + 0.45)


# ---- 8) köşedeki yaşlı aşçı: 1. bölümün dedesi, göz kırpar
def sahne_dede(c, t):
    u = t - DEDE
    tc = min(t, KART_T + 0.3)
    uu = tc - DEDE
    c.save(); uzay(c, 1.2 + 0.08 * ease(ramp(uu, 0, 1.6)), 800, 900)
    bg_ciz(c, 12)
    canli(c, 12, tc)
    buhar(c, 700, 1010, tc, 3, 0.4, 0.6)
    kirpma = math.sin(math.pi * ramp(tc, KIRP, KIRP + 0.35))
    yudum = math.sin(math.pi * ramp(tc, DEDE + 0.15, DEDE + 0.8))
    d = st("sinsi" if tc > KIRP - 0.1 else "gulumse_kapali", tc, None, "dede_a", bak=(-0.2, 0), goz_kirp=kirpma,
           eller={"sol": (-60 + 10 * yudum, 120 - 150 * yudum), "sag": (128, 380)}, el_sol="yumruk", kirp=False)
    onceki = d.get("on_ciz")
    sol = d["eller"]["sol"]

    def bardak(cc):                                                             # elinde ince belli çay bardağı
        cc.save(); cc.translate(sol[0] + 4, sol[1] - 40)
        cc.move_to(-22, -50); cc.curve_to(-26, -20, -10, -6, -14, 10); cc.curve_to(-18, 30, -22, 44, -18, 54)
        cc.line_to(18, 54); cc.curve_to(22, 44, 18, 30, 14, 10); cc.curve_to(10, -6, 26, -20, 22, -50); cc.close_path()
        cc.set_source_rgba(0.6, 0.12, 0.05, 0.85); cc.fill_preserve(); kont(cc, 3)
        elips(cc, -8, -20, 4, 14); cc.set_source_rgba(1, 1, 1, 0.5); cc.fill()
        cc.restore()
        M._kol(cc, M.KARAKTER["dede_a"], -M.SHOULDER + 8, 34, sol[0], sol[1], 1, "yumruk")
        if onceki:
            onceki(cc)
    d["on_ciz"] = bardak
    s_ = ayakta(c, 860, 1900, "dede_a", d, tc, n=12)
    if kirpma > 0.3:                                                              # göz kırpma parıltısı
        p = ramp(tc, KIRP + 0.1, KIRP + 0.45)
        y_ = 1900 - 850 * s_
        cx, cy = 860 - 42 * s_ - 70, y_ - 165 * s_ - 50
        for k in range(4):
            a_ = k * math.pi / 2 + 0.3 * p
            c.move_to(cx, cy); c.line_to(cx + (30 + 30 * p) * math.cos(a_), cy + (30 + 30 * p) * math.sin(a_))
        c.set_source_rgba(1, 0.95, 0.6, 1 - p); c.set_line_width(6); c.set_line_cap(1); c.stroke()
    c.restore()
    vinyet(c, 0.5)
    isik(c, 0.6)


def sahne_panik(c, t):
    """'Sofraya bir saat!' sonrası: kankalar birbirine bakar, kalp atışıyla kamera sarsılır."""
    tc = min(t, KART_T + 0.05)
    u = tc - PANIK
    nab = 1 + 0.03 * max(0, math.sin(tc * 2 * math.pi * 2.2)) ** 8
    c.save(); uzay(c, (1.05 + 0.08 * ease(ramp(u, 0, 0.9))) * nab, 540, 700)
    c.save(); uzay(c, 1.25, 540, 900); bg_ciz(c, 11, blur=8); canli(c, 11, tc, 0.6); c.restore()
    de = emre_st(tc, "panik", bak=(1, 0), oval=True, agiz=0.5, bas_aci=6 + 2 * math.sin(tc * 30))
    db = burak_st(tc, "endise", bak=(-1, 0), bas_aci=-5)
    kisi(c, 300, 820, 1.5, "emre_a", de, tc)
    kisi(c, 800, 830, 1.5, "burak_a", db, tc)
    ter(c, 460, 470 + 70 * ((tc * 1.4) % 1), 1.4, 0)
    ter(c, 640, 500 + 70 * ((tc * 1.2 + 0.4) % 1), 1.4, 0)
    c.restore()
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.6, 0.05, 0.02, 0.18 * (nab - 1) / 0.03); c.fill()
    isik(c, 0.8)
    kum_saati(c, 540, 440, tc, PANIK - 0.6)


def sahne_sok(c, t):
    """Emre köşedeki yaşlı aşçıyı tanır: gözler fırlar, ani yakınlaşma."""
    u = t - SOK
    z = 1.0 + 0.25 * ease(ramp(u, 0, 0.12))
    c.save(); uzay(c, z, 540, 560)
    tezgah(c, 300, blur=9)
    d = emre_st(t, "panik", bak=(1, -0.1), oval=True, agiz=0.55, bas_aci=-8 * ease(ramp(u, 0, 0.1)))
    kisi(c, 520, 820, 1.7, "emre_a", d, t)
    if u > 0.08:                                                                 # gözlerin etrafında şok çizgileri
        for k in range(8):
            a_ = k * math.pi / 4 + 0.2
            r0, r1 = 230, 300 + 30 * math.sin(t * 30 + k)
            cx, cy = 520, 820 - 165 * 1.7
            c.move_to(cx + r0 * math.cos(a_), cy + r0 * math.sin(a_)); c.line_to(cx + r1 * math.cos(a_), cy + r1 * math.sin(a_))
        c.set_source_rgb(0.1, 0.07, 0.06); c.set_line_width(10); c.set_line_cap(1); c.stroke()
    c.restore()
    isik(c, 0.8)


def sahne_fb(c, t):
    """Geri dönüş: 1. bölümdeki çay ocağı, dede çay doldururken."""
    B1.sahne_cay(c, B1.FLASH + 0.55 + (t - FB) * 0.8)


def dede_etiket(c, t):
    p = ease(ramp(t, DEDE2 + 0.15, DEDE2 + 0.32))
    if p <= 0:
        return
    sc = 1.3 - 0.3 * p
    c.save(); c.translate(430, 470); c.rotate(-0.05); c.scale(sc, sc)
    yuv(c, -330, -62, 660, 124, 30); c.set_source_rgba(0.1, 0.05, 0.03, 0.85 * p); c.fill_preserve()
    c.set_source_rgba(*hx("#e8b83a", p)); c.set_line_width(5); c.stroke()
    yazi(c, "DÜN GECEKİ DEDE?!", 0, 22, 62, "#ffd23f", 8, p)
    c.restore()
    q = ease(ramp(t, DEDE2 + 0.3, DEDE2 + 0.45))                                  # oka
    if q > 0:
        c.save()
        c.move_to(560, 545); c.curve_to(640, 620, 680, 680, 700 + 20 * q, 720 + 40 * q)
        c.set_source_rgba(1, 0.82, 0.25, q); c.set_line_width(12); c.set_line_cap(1); c.stroke()
        c.translate(720, 760); c.rotate(0.9)
        c.move_to(0, 22); c.line_to(-22, -14); c.line_to(22, -14); c.close_path(); c.set_source_rgba(1, 0.82, 0.25, q); c.fill()
        c.restore()


# ================================================================ çekim listesi
def cekim(t):
    if t < ACIL:
        return "SEC"
    if t < BASLA["B06"]:
        return "KAPI"
    if t < BASLA["E07"]:
        return "UCLU"
    if t < FIRLAT:
        return "EMRE_K"
    if t < BASLA["A02"] + 2.0:
        return "KOSTUM"
    if t < BASLA["B07"]:
        return "YUTKUN"
    if t < BASLA["A03"]:
        return "TEZGAH"
    if t < BASLA["B09"]:
        return "A03"
    if t < BASLA["A04"]:
        return "TEZGAH"
    if t < BASLA["E06"]:
        return "A04"
    if t < GONG - 0.25:
        return "FISIL"
    if t < BASLA["A05"]:
        return "GONG"
    if t < PANIK:
        return "BAGIR"
    return "PANIK"


def _cekim_bas(t):
    ad = cekim(t); t0 = t
    while t0 > 0 and cekim(t0 - 1 / FPS) == ad:
        t0 -= 1 / FPS
    return t0


_SAHNE = {"KAPI": sahne_kapi, "UCLU": sahne_uclu, "EMRE_K": sahne_emre_kamera, "KOSTUM": sahne_kostum,
          "YUTKUN": sahne_yutkun, "TEZGAH": sahne_tezgah, "A03": lambda c, t: sahne_asci_yakin(c, t, "A03"),
          "A04": lambda c, t: sahne_asci_yakin(c, t, "A04"), "FISIL": sahne_fisil, "GONG": sahne_gong,
          "BAGIR": sahne_bagir, "PANIK": lambda c, t: sahne_panik(c, t), "SEC": lambda c, t: sahne_panik(c, t)}


# ================================================================ ekran üstü
VURGU = {"E": "#6fd0ff", "B": "#ffe14a", "A": "#8dff8a"}


def altyazi(c, t):
    k = konusan(t)
    if not k:
        return
    dt = t - BASLA[k]
    ws = kelimeler(k)
    pi = parca(t, k)
    satir = [w for w in ws if w[0] == pi]
    aktif = None
    for j, w in enumerate(satir):
        if dt >= w[2] - 0.02:
            aktif = j
    y = 1270
    c.save()
    c.select_font_face("DejaVu Sans", 0, 1); boy = 62; c.set_font_size(boy)
    bosl, sinir = 44, 960
    satirlar, cur, gen = [], [], 0
    for j, w in enumerate(satir):
        e = c.text_extents(w[1]).x_advance
        if cur and gen + bosl + e > sinir:
            satirlar.append(cur); cur, gen = [], 0
        cur.append((j, w[1], e)); gen += (bosl if len(cur) > 1 else 0) + e
    if cur:
        satirlar.append(cur)
    lh = boy * 1.2
    top = y - lh * len(satirlar) / 2
    for si, sat in enumerate(satirlar):
        gen = sum(e for _, _, e in sat) + bosl * (len(sat) - 1)
        x = W / 2 - gen / 2
        yb = top + lh * (si + 0.8)
        for j, kel, e in sat:
            ak = j == aktif
            sc = 1.0
            if ak:
                p = min(1, (dt - satir[j][2]) / 0.08) if dt >= satir[j][2] else 0
                sc = 1.0 + 0.1 * math.sin(min(1, p) * math.pi / 2)
            c.save(); c.translate(x + e / 2, yb - boy * 0.35); c.scale(sc, sc); c.translate(-e / 2, boy * 0.35)
            c.move_to(0, 0); c.text_path(kel)
            c.set_source_rgb(0, 0, 0); c.set_line_width(13); c.set_line_join(1); c.stroke_preserve()
            c.set_source_rgba(*hx(VURGU[k[0]] if ak else "#ffffff")); c.fill()
            c.restore()
            x += e + bosl
    c.restore()


def filigran(c):
    yazi(c, FILIGRAN, 65, 318, 32, "#ffffff", 5, 0.85, hiza=0)


def c_ust(c, t):
    B1.takip_kutu(c, t, TAKIP)


def _kare_ic(t):
    s = M.yuzey()
    c = cairo.Context(s)
    c.save(); kamera(c, t)
    _SAHNE[cekim(t)](c, t)
    c.restore()
    ad = cekim(t)
    if t >= 0.06 and ad != "SEC" and cekim(t - 0.06) != ad:          # çekim geçişi: yatay savrulma (yalnız görüntü)
        import cv2
        s.flush()
        t0 = _cekim_bas(t); p = min(1, (t - t0) / 0.06)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        w_ = int(40 * (1 - p) ** 1.5) * 2 + 1
        b = cv2.blur(a, (w_, 1))
        b = np.roll(b, int((1 if int(t0 * 10) % 2 else -1) * 50 * (1 - p) ** 2), axis=1)
        a[:] = b; s.mark_dirty()
    c = cairo.Context(s)
    if ad != "SEC":
        c_ust(c, t)
        filigran(c)
        altyazi(c, t)
    return s


def kare(t):
    if t < ACIL:                                                                   # açılış: 1. bölümün kartı, A mühürlenir
        s = _kare_ic(KART_T + 0.05)                                                # arkada: bölüm sonundaki kare (döngü)
        kart(s, t, SECENEK1, acilis=True)
        c = cairo.Context(s)
        q = ease(ramp(t, ACIL - 0.22, ACIL))                                       # karta doğru dalış + beyaz parlama
        if q > 0:
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.95, 0.85, q); c.fill()
        filigran(c)
        return s
    if t >= KART_T:
        s = _kare_ic(min(t, KART_T + 0.05))
        kart(s, t - KART_T, SECENEK2)
        filigran(cairo.Context(s))
        return s
    s = _kare_ic(t)
    if t < ACIL + 0.15:
        c = cairo.Context(s); c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.95, 0.85, 1 - ramp(t, ACIL, ACIL + 0.15)); c.fill()
    return s


kare_final = kare


# ================================================================ ses
SR = S.SR
fx, dongu, kes, gum_ses = B1.fx, B1.dongu, B1.kes, B1.gum_ses


def _n(d):
    return int(d * SR)


@functools.lru_cache(None)
def gong_ses(d=3.2):
    tt = np.arange(_n(d)) / SR
    f0 = 98.0
    x = np.zeros_like(tt)
    for oran, g, tau in ((1.0, 1.0, 1.6), (1.52, 0.6, 1.2), (2.0, 0.45, 1.0), (2.63, 0.4, 0.8), (3.21, 0.3, 0.6),
                         (4.12, 0.25, 0.45), (5.4, 0.2, 0.3), (6.8, 0.15, 0.2)):
        f = f0 * oran * (1 + 0.02 * np.exp(-tt / 0.15))
        x += g * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / tau) * (1 + 0.15 * np.sin(2 * np.pi * 3.1 * tt))
    rng = np.random.default_rng(5)
    x += S.bp(rng.normal(0, 1, len(tt)), 300, 4000) * np.exp(-tt / 0.03) * 0.8
    x = np.tanh(x * 1.6)
    return x / np.abs(x).max() * 0.95


@functools.lru_cache(None)
def citirti(d):
    """Ateş çıtırtısı + kaynama: rastgele kısa çıtlar."""
    n = _n(d); rng = np.random.default_rng(11)
    x = S.lp(rng.normal(0, 1, n), 900) * 0.25
    for _ in range(int(d * 14)):
        i = rng.integers(0, n - 800)
        x[i:i + 800] += S.bp(rng.normal(0, 1, 800), 1500, 6000) * np.exp(-np.arange(800) / 90) * rng.uniform(0.4, 1.2)
    return x / np.abs(x).max() * 0.6


@functools.lru_cache(None)
def tik(tak=0):
    tt = np.arange(_n(0.08)) / SR
    f = 2600 if not tak else 1900
    x = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.012) + S.bp(np.random.default_rng(tak).normal(0, 1, len(tt)), 2000, 7000) * np.exp(-tt / 0.006) * 0.5
    return x / np.abs(x).max() * 0.9


def miks(yol):
    m = B1.Miks2(TOPLAM)
    sfx = lambda x, t0, g=1.0, pan=0.0: m.put(m.sfx, x, t0, g, pan)  # noqa: E731
    muz = lambda x, t0, g=1.0: m.put(m.muz, x, t0, g)  # noqa: E731
    # açılış
    sfx(fx("kart_gecis"), 0.0, 0.35)
    m.put(m.vox, gum_ses(), 0.3, 0.6)                                            # mühür
    sfx(fx("sus_vurus"), 0.3, 0.5)
    sfx(fx("whoosh_gecis"), ACIL - 0.2, 0.7)
    muz(kes(dongu("muz_gizem", ACIL), ACIL, 0.15), 0.0, 0.35)
    # kapıya koşu
    sfx(kes(fx("kosu_adim"), ASCI_GIR - ACIL + 0.05, 0.05), ACIL, 0.6)
    sfx(kes(B1.nefes_ses(ASCI_GIR - ACIL + 0.1), ASCI_GIR - ACIL + 0.1, 0.05), ACIL, 0.3)
    sfx(fx("fren_kayma"), ASCI_GIR - 0.08, 0.55)
    sfx(fx("crash_zoom"), ASCI_GIR, 0.45)
    sfx(fx("goz_firla"), BASLA["A01"] + 0.05, 0.45)
    # mutfak ortamı
    sfx(kes(dongu("tencere_fokur", TOPLAM - ACIL), TOPLAM - ACIL, 0.3), ACIL, 0.28)
    sfx(kes(citirti(TOPLAM - ACIL), TOPLAM - ACIL, 0.3), ACIL, 0.25)
    sfx(kes(dongu("saray_ortam", TOPLAM - ACIL), TOPLAM - ACIL, 0.3), ACIL, 0.25)
    # komedi
    muz(kes(dongu("muz_mutfak", BASLA["E07"] - BASLA["B06"]), BASLA["E07"] - BASLA["B06"], 0.05), BASLA["B06"], 0.38)
    sfx(fx("takip_bip"), TAKIP + 0.7, 0.35)
    sfx(fx("kayit_cizik"), BASLA["E07"] - 0.05, 0.5)
    sfx(fx("gulme_kisa"), _uc("E07") - 0.05, 0.4)
    sfx(fx("mendil_whoosh"), FIRLAT, 0.5)
    sfx(fx("sihir_pof"), POF - 0.03, 0.7)
    sfx(fx("altin_ting"), POF + 0.15, 0.4)
    muz(kes(dongu("muz_mutfak", BASLA["A03"] - POF), BASLA["A03"] - POF, 0.05), POF, 0.38)
    sfx(fx("yudum_glup"), YUTKUN, 0.75)
    sfx(fx("kayit_cizik"), BASLA["A03"] - 0.05, 0.55)
    sfx(fx("trombon"), BASLA["A03"] + 0.5, 0.35)
    muz(kes(dongu("muz_mutfak", BASLA["A04"] - BASLA["B09"]), BASLA["A04"] - BASLA["B09"], 0.05), BASLA["B09"], 0.36)
    sfx(fx("dun_dun"), BASLA["A04"] - 0.02, 0.6)
    muz(kes(dongu("sinsi_muzik", GONG - BASLA["A04"]), GONG - BASLA["A04"], 0.1), BASLA["A04"], 0.33)
    sfx(fx("ter_damla"), BASLA["E06"] + 0.3, 0.45)
    sfx(fx("bas_vurus"), BILGI, 0.6)
    sfx(fx("ikiz_ding"), BILGI + 0.1, 0.35)
    # gong
    sfx(gong_ses(), GONG, 1.0)
    sfx(fx("sayac_dolum"), BASLA["A05"] + 0.45, 0.35)
    # dede
    sfx(fx("kalp_cirpinti"), PANIK - 0.05, 0.6)
    sfx(fx("crash_zoom"), PANIK - 0.03, 0.4)
    muz(kes(dongu("muzik_gerilim", TOPLAM - BASLA["A05"]), TOPLAM - BASLA["A05"], 0.1), BASLA["A05"], 0.45)
    for k in range(int((TOPLAM - PANIK) * 2)):                                 # tik-tak: süre işliyor
        sfx(tik(k % 2), PANIK + k * 0.5, 0.45)
    # kart
    sfx(fx("bas_vurus"), KART_T + 0.1, 0.6)
    sfx(fx("kart_gecis"), KART_T + 0.45, 0.4); sfx(fx("kart_gecis"), KART_T + 0.7, 0.4)
    sfx(fx("ikiz_ding"), KART_T + 1.2, 0.45)
    for k, t0 in BASLA.items():
        m.ses(vox(k), t0, 1.0)
    m.yaz(yol)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    d = os.path.join(HERE, "kontrol"); os.makedirs(d, exist_ok=True)
    if cmd == "still":
        for t_ in sys.argv[2:]:
            kare(float(t_)).write_to_png(os.path.join(d, "k_%05.2f.png" % float(t_)))
    elif cmd == "plan":
        print({k: round(v, 2) for k, v in BASLA.items()})
        print({k: round(v, 2) for k, v in _E.items()})
    elif cmd == "render":
        os.makedirs(RENDER, exist_ok=True)
        ses = os.path.join(RENDER, "ses.wav"); miks(ses)
        ham = os.path.join(RENDER, "_ham.mp4")
        M.render(kare_final, TOPLAM, ham, None, is_say=4)
        cik = os.path.join(RENDER, "1520DE_UYANDIK_B2.mp4")
        o = subprocess.run(["ffmpeg", "-hide_banner", "-i", ses, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        olc_I = float([ln for ln in o.splitlines() if ln.strip().startswith("I:")][-1].split()[1])
        kaz = -13.8 - olc_I
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "volume=%.2fdB,alimiter=limit=0.89:level=false" % kaz,
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
        os.remove(ham)
        print(cik)
