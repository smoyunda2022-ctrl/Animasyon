"""Gece Bekçisi – Bölüm 7 "Teneşir".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B7.mp4
Lambanın yağı bitiyor; yedek gaz yağı gasilhanede. Teneşirdeki örtülü ceset nefes alıyor.
İpucu: leğendeki suda örtü yok. Final: ayak parmağındaki etiket "CEMİL YILMAZ · 03:33".
"""
import functools
import importlib.util
import json
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ortak as O  # noqa: E402
from ortak import M, W, H, hx, dol, kont, elips, yuv, koyu, ease, ramp, kisi  # noqa: E402,F401

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402


def _yukle(ad, yol):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


B = _yukle("b1bolum_b7", os.path.join(HERE, "..", "b1", "bolum.py"))
B2 = _yukle("b2bolum_b7", os.path.join(HERE, "..", "b2", "bolum.py"))
B3 = _yukle("b3bolum_b7", os.path.join(HERE, "..", "b3", "bolum.py"))
B5 = _yukle("b5bolum_b7", os.path.join(HERE, "..", "b5", "bolum.py"))
B6 = _yukle("b6bolum_b7", os.path.join(HERE, "..", "b6", "bolum.py"))

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B6.AF)
# örtünün altından: kumaşa çarpan, boğuk, yakın; nefesli
AF["ortu"] = (f"asetrate={int(SR * 0.94)},aresample={SR},atempo=1.064,highpass=f=90,lowpass=f=2600,"
              "acompressor=threshold=-26dB:ratio=4,aecho=0.8:0.4:25|60:0.25|0.12,volume=1.5")
AF["ortu_su"] = (f"asetrate={int(SR * 0.9)},aresample={SR},atempo=1.111,highpass=f=70,lowpass=f=3200,"
                 "acompressor=threshold=-26dB:ratio=4,aecho=0.8:0.7:80|170|300:0.4|0.25|0.14,"
                 "aphaser=type=t:speed=0.6:decay=0.5,volume=1.4")

M.KARAKTER["cemil_olu"] = dict(M.KARAKTER["cemil"], ten="#9aa6a2", bere=None)

LINES = {
    "C24": ("cemil", 1.08, ["Yağ...", "Yağ... gasilhanede.", "Şafağa kadar dayan, Hayri abi."], None),
    "C25": ("cemil", 1.05, ["Örtü...", "Örtü... kıpırdıyor."], None),
    "O01": ("ortu", 1.0, ["Örtüyü kaldır...", "Örtüyü kaldır... nefes alamıyorum."], None),
    "C26": ("cemil", 1.05, ["Suda...", "Suda... yüzü açık.", "Bana bakıyor."], None),
    "O02": ("ortu_su", 1.0, ["Bana bakma...", "Bana bakma... kendine bak."], None),
    "C27": ("cemil", 1.0, ["Bırak beni!"], None),
    "C28": ("cemil", 1.0, ["Etikette... benim adım yazıyor."], None),
    "F06": ("fisilti", 1.0, ["Hiç merak etmedin mi...", "Hiç merak etmedin mi... neden kimse seni aramıyor?"], None),
}
CEMIL_L = ("C24", "C25", "C26", "C27", "C28")
ORTU_L = ("O01", "O02")
KURAL6 = ("KURAL 6:", "Örtülü ölü konuşursa", "yüzüne bakma.")


def ses_hazirla():
    B.LINES, B.VP, B.HERE, B.AF = LINES, VP, HERE, AF
    B.ses_hazirla()


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    return x / (np.abs(x).max() + 1e-9) * 0.9


@functools.lru_cache(None)
def bosluklar():
    return json.load(open(os.path.join(VP, "bosluk.json")))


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


def pbas(C, k, i):
    bl = bosluklar().get(k, [])
    if i == 0 or not bl:
        return C[k][0]
    return C[k][0] + bl[min(i, len(bl)) - 1][1]


# ================================================================ zaman
def zaman():
    C = {}; CEK = []

    def at(k, bas):
        C[k] = (bas, dur(k)); return bas + dur(k)

    def son(k):
        return C[k][0] + C[k][1] - 0.12

    CEK.append((0.0, "kanca"))
    e = 2.0
    CEK.append((e, "kapi"))
    at("C24", e + 0.15)
    C["giris"] = pbas(C, "C24", 2) - 0.1
    CEK.append((C["giris"], "ic"))
    e = son("C24") + 0.35
    CEK.append((e, "cemil_yakin"))
    at("C25", e + 0.1)
    e = son("C25")
    CEK.append((e, "ortu_yuz"))
    at("O01", e + 0.25)
    e = C["O01"][0] + C["O01"][1] + 0.1
    C["not"] = (e, 2.1); CEK.append((e, "not"))
    e += 2.1
    CEK.append((e, "su"))
    C["su"] = e
    at("C26", e + 0.5)
    e = son("C26")
    at("O02", e + 0.25)
    e = C["O02"][0] + C["O02"][1] + 0.35
    C["yakala"] = e; CEK.append((e, "yakala"))
    at("C27", e + 0.2)
    e = son("C27") + 0.25
    CEK.append((e, "etiket"))
    C["etiket"] = e
    at("C28", e + 0.6)
    e = son("C28") + 0.2
    CEK.append((e, "kalkis"))
    C["kalkis"] = e
    at("F06", e + 0.3)
    C["sonis"] = C["F06"][0] + C["F06"][1] + 0.1
    kart = C["sonis"] + 0.7
    CEK.append((kart, "kart"))
    return C, CEK, kart, kart + 3.8


def agiz(t, k):
    if k not in C:
        return 0.0
    s, d = C[k]
    if not (s <= t < s + d):
        return 0.0
    z = zarf(k); i = int((t - s) * FPS)
    return float(z[min(i, len(z) - 1)])


def parca(t, k):
    s, d = C[k]; p = LINES[k][2]
    bl = bosluklar().get(k, [])
    i = sum(1 for b0, b1 in bl if t >= s + (b0 + b1) / 2)
    return p[min(i, len(p) - 1)]


def aktif(t, k, pay=0.0):
    return k in C and C[k][0] - pay <= t < C[k][0] + C[k][1] + pay


def aktif_cekim(t):
    son = CEK[0]
    for e in CEK:
        if t >= e[0]:
            son = e
    return son


def st_cemil(t, ifade="endise", **kw):
    a = max(agiz(t, k) for k in CEMIL_L)
    ten = M.KARAKTER["cemil"]["ten"]

    def on(c, a=a):
        for sx in (-1, 1):
            c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
            c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        B5._agiz_ciz(c, a, ten)

    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.31) % 1.0) < 0.04 and t > 3, agiz=0.0, on_ciz=on,
              bob=3 * math.sin(t * 5.5) - 3 * a, bas_aci=0.0 if a > 0.05 else 1.5 * math.sin(t * 2.7))
    st.update(kw)
    return st


def ortu_nefes(t):
    """Örtünün altındaki nefes: konuşurken ağız kumaşı içeri çeker."""
    a = max(agiz(t, k) for k in ORTU_L)
    n = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 2.6)
    return n, a


def ampul(t):
    """Tavandaki çıplak ampul: titrer, ara ara söner."""
    k = 0.85 + 0.15 * math.sin(t * 50) * math.sin(t * 7.3)
    r = np.random.default_rng(int(t * 12))
    if r.random() < 0.08:
        k *= 0.2
    if "sonis" in C and t > C["sonis"] - 0.05:
        k = 0.0
    return k


# ================================================================ çizim
def fayans(c, t, y0=0, y1=H, renk=(0.62, 0.68, 0.62)):
    """Gasilhane duvarı: kirli beyaz-yeşil fayans, derz, lekeler."""
    c.rectangle(0, y0, W, y1 - y0); c.set_source_rgb(*renk); c.fill()
    for j in range(int((y1 - y0) / 90) + 1):
        yy = y0 + j * 90
        c.move_to(0, yy); c.line_to(W, yy); c.set_source_rgba(0.25, 0.28, 0.25, 0.7); c.set_line_width(4); c.stroke()
    for i in range(13):
        xx = i * 90
        c.move_to(xx, y0); c.line_to(xx, y1); c.set_source_rgba(0.25, 0.28, 0.25, 0.7); c.set_line_width(4); c.stroke()
    r = np.random.default_rng(71)
    for _ in range(26):
        x, y = r.uniform(0, W), r.uniform(y0, y1)
        elips(c, x, y, r.uniform(20, 90), r.uniform(10, 40)); c.set_source_rgba(0.35, 0.33, 0.2, 0.18); c.fill()
    for _ in range(8):  # pas akıntıları
        x = r.uniform(0, W); y = r.uniform(y0, y0 + (y1 - y0) * 0.5)
        c.move_to(x, y); c.line_to(x + r.uniform(-6, 6), y + r.uniform(120, 400))
        c.set_source_rgba(0.4, 0.25, 0.12, 0.35); c.set_line_width(r.uniform(3, 8)); c.stroke()


def ampul_ciz(c, x, y, s, t):
    k = ampul(t)
    c.move_to(x, 0); c.line_to(x, y - 40 * s); c.set_source_rgb(0.1, 0.1, 0.1); c.set_line_width(4); c.stroke()
    yuv(c, x - 14 * s, y - 44 * s, 28 * s, 22 * s, 4); dol(c, "#3a3a3a", 3)
    elips(c, x, y, 26 * s, 32 * s); c.set_source_rgba(0.9, 1, 0.85, 0.25 + 0.7 * k); c.fill_preserve(); kont(c, 3)
    if k > 0.3:
        O.isik_parla(c, x, y, 260 * s, (0.85, 1, 0.8), 0.35 * k)


def tenesir(c, x, y, s, t, kalk=0.0, ayak_acik=0.0, nefes=0.5, ag=0.0):
    """Yandan teneşir + örtülü ceset. kalk: gövde doğrulur (0..1)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    # masa: mermer tabla + ayaklar
    for sx in (-1, 1):
        c.rectangle(sx * 300 - 18, 30, 36, 320); dol(c, "#5a5f62", 4)
    yuv(c, -420, -10, 840, 50, 10); dol(c, "#a9aea8", 5)
    c.rectangle(-420, 30, 840, 14); c.set_source_rgba(0, 0, 0, 0.3); c.fill()
    # örtülü gövde: baş solda, ayak ucu sağda
    c.save()
    if kalk > 0:
        c.translate(-180, -20); c.rotate(-1.35 * ease(kalk)); c.translate(180, 20)
    ch = 14 * nefes
    c.move_to(-380, -10)
    c.curve_to(-390, -90, -330, -120, -290, -110)  # baş
    c.curve_to(-250, -100, -240, -70, -220, -70)  # boyun
    c.curve_to(-150, -95 - ch, -40, -100 - ch, 40, -80)  # göğüs
    c.curve_to(150, -70, 230, -60, 300, -62)  # bacaklar
    c.curve_to(330, -110, 360, -110, 365, -60)  # ayak ucu
    c.line_to(400, -10); c.close_path()
    g = cairo.LinearGradient(0, -120, 0, -10)
    g.add_color_stop_rgb(0, 0.92, 0.92, 0.88); g.add_color_stop_rgb(1, 0.68, 0.68, 0.64)
    c.set_source(g); c.fill_preserve(); kont(c, 4, (0.3, 0.3, 0.3))
    for k in range(7):  # kıvrımlar
        xx = -200 + k * 75
        c.move_to(xx, -80); c.curve_to(xx + 10, -50, xx - 6, -30, xx + 4, -12)
        c.set_source_rgba(0.4, 0.4, 0.38, 0.4); c.set_line_width(3); c.stroke()
    # ağız çukuru: konuşurken kumaş içeri çekilir
    elips(c, -330, -100, 10 + 6 * ag, 4 + 4 * ag + 3 * nefes); c.set_source_rgba(0.25, 0.25, 0.25, 0.4 + 0.4 * ag); c.fill()
    c.restore()
    if ayak_acik > 0:  # örtü kaymış: çıplak soluk ayak + etiket
        a = ayak_acik
        elips(c, 372, -58, 22, 40 * a); dol(c, "#9aa6a2", 3)
        c.move_to(372, -96 * a); c.line_to(420, -60); c.set_source_rgb(0.85, 0.8, 0.6); c.set_line_width(2); c.stroke()
        yuv(c, 410, -66, 50, 28, 4); dol(c, "#d8cfa6", 2)
    c.restore()


def ortu_yuz(c, x, y, s, t, nefes, ag, acik=0.0):
    """Yakın plan: örtünün altında bir yüz. Burun çıkıntısı, göz çukuru gölgesi, nefesle inen-çıkan ağız çukuru."""
    c.save(); c.translate(x, y); c.scale(s, s)
    # kumaş zemin
    g = cairo.RadialGradient(0, 0, 50, 0, 0, 700)
    g.add_color_stop_rgb(0, 0.9, 0.9, 0.86); g.add_color_stop_rgb(1, 0.45, 0.45, 0.42)
    c.rectangle(-700, -900, 1400, 1800); c.set_source(g); c.fill()
    for k in range(-6, 7):  # gergin kıvrımlar yüzden dışa
        a_ = k * 0.45
        c.move_to(260 * math.cos(a_), 300 * math.sin(a_))
        c.curve_to(420 * math.cos(a_ + 0.1), 480 * math.sin(a_ + 0.1), 560 * math.cos(a_), 640 * math.sin(a_),
                   720 * math.cos(a_ - 0.08), 820 * math.sin(a_ - 0.08))
        c.set_source_rgba(0.35, 0.35, 0.33, 0.3); c.set_line_width(8); c.stroke()
    # kafa şekli
    g = cairo.RadialGradient(-40, -60, 20, 0, 0, 300)
    g.add_color_stop_rgba(0, 1, 1, 0.96, 0.95); g.add_color_stop_rgba(1, 0.6, 0.6, 0.56, 0)
    elips(c, 0, 0, 230, 290); c.set_source(g); c.fill()
    # göz çukurları
    for sx in (-1, 1):
        g = cairo.RadialGradient(sx * 80, -60, 5, sx * 80, -60, 70)
        g.add_color_stop_rgba(0, 0.3, 0.3, 0.28, 0.55); g.add_color_stop_rgba(1, 0.3, 0.3, 0.28, 0)
        elips(c, sx * 80, -60, 70, 50); c.set_source(g); c.fill()
    # burun sırtı
    c.move_to(0, -80); c.curve_to(14, -20, 30, 30, 22, 60)
    c.set_source_rgba(1, 1, 1, 0.7); c.set_line_width(10); c.stroke()
    elips(c, 10, 70, 30, 14); c.set_source_rgba(0.35, 0.35, 0.33, 0.35); c.fill()
    # ağız çukuru: nefes alınca içeri çöker
    d = 0.3 + 0.5 * nefes + 0.9 * ag
    g = cairo.RadialGradient(0, 150, 2, 0, 150, 60 + 30 * d)
    g.add_color_stop_rgba(0, 0.1, 0.1, 0.1, 0.25 + 0.5 * d); g.add_color_stop_rgba(1, 0.1, 0.1, 0.1, 0)
    elips(c, 0, 150, 60 + 30 * d, 20 + 30 * d); c.set_source(g); c.fill()
    # ıslak leke: ağızdan sızan nem
    elips(c, 0, 160, 40 + 20 * ag, 22 + 10 * ag); c.set_source_rgba(0.45, 0.45, 0.42, 0.3); c.fill()
    if acik > 0:  # kumaşın altından açık gözler belirir
        for sx in (-1, 1):
            elips(c, sx * 80, -60, 30, 22); c.set_source_rgba(0.05, 0.05, 0.05, 0.6 * acik); c.fill()
            elips(c, sx * 80, -60, 6, 6); c.set_source_rgba(1, 1, 1, 0.8 * acik); c.fill()
    c.restore()


def bidon(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -90, -230, 180, 230, 20); dol(c, "#a3241c", 5)
    c.rectangle(-70, -260, 50, 40); dol(c, "#7a1a14", 4)
    elips(c, 50, -240, 22, 14); dol(c, "#2c2c2c", 4)
    for k in range(3):
        c.move_to(-60, -180 + k * 55); c.line_to(60, -180 + k * 55); c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(5); c.stroke()
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    c.move_to(-60, -40); c.set_source_rgba(1, 0.9, 0.6, 0.8); c.show_text("GAZ")
    c.restore()


def leğen(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 160, 50); dol(c, "#8a8f92", 4)
    elips(c, 0, -4, 140, 40); c.set_source_rgb(0.12, 0.14, 0.16); c.fill()
    c.restore()


def oda(c, t, lx=540, ly=420):
    fayans(c, t, 0, 1380)
    c.rectangle(0, 1380, W, H - 1380); c.set_source_rgb(0.28, 0.3, 0.29); c.fill()  # beton zemin
    elips(c, 700, 1640, 40, 14); c.set_source_rgb(0.08, 0.08, 0.08); c.fill()  # gider
    c.move_to(700, 1640); c.curve_to(620, 1600, 500, 1620, 380, 1590)
    c.set_source_rgba(0.15, 0.17, 0.18, 0.5); c.set_line_width(26); c.stroke()  # ıslak iz
    ampul_ciz(c, lx, ly, 1.3, t)


def isik(c, t, x, y, r=900, taban=0.86, ekle=()):
    k = ampul(t)
    O.karanlik(c, isiklar=[(x, y, r * (0.4 + 0.6 * k), 0.95 * max(0.25, k))] + list(ekle), taban=taban,
               renk=(0.0, 0.02, 0.01))


# ================================================================ setler
def set_kanca(c, t, u):
    """KANCA: örtünün altında bir yüz nefes alıyor; kumaş ağıza çöküyor."""
    n, a = ortu_nefes(t)
    n = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.3)  # hızlı, panik nefes
    z = 1.0 + 0.08 * ease(u / 2)
    ortu_yuz(c, 540, 1150, 1.45 * z, t, n, 0.0)
    isik(c, t, 540, 1050, 820, 0.9)
    O.isik_parla(c, 540, 900, 500, (0.85, 1, 0.85), 0.1 * ampul(t))


def set_kapi(c, t, u):
    """Gasilhanenin kapısı: üstünde soluk tabela; Cemil çatlak lambayla yaklaşır."""
    B.arka_mezarlik(c, t, 1300, (820, 300))
    c.rectangle(180, 420, 720, 1000); dol(c, "#5a5a52", 6)  # bina cephesi
    c.rectangle(340, 760, 400, 660); dol(c, "#2a2620", 6)  # kapı
    c.rectangle(360, 780, 170, 620); kont(c, 4, (0.1, 0.08, 0.06)); c.rectangle(550, 780, 170, 620); kont(c, 4, (0.1, 0.08, 0.06))
    yuv(c, 300, 560, 480, 120, 10); dol(c, "#d9d4c4", 5)
    c.select_font_face("DejaVu Serif", 0, 1); c.set_font_size(66)
    e = c.text_extents("GASİLHANE"); c.move_to(540 - e.x_advance / 2, 645); c.set_source_rgb(0.15, 0.15, 0.15); c.show_text("GASİLHANE")
    x, y, s = 540 + 80 * (1 - ease(u / 2)), 1360, 1.35
    st = st_cemil(t, "endise", bak=(0, -0.2), eller={"sol": (-120, 380), "sag": (150, 120)})
    kisi(c, x, y, s, "cemil", st, t)
    hx_, hy_ = st["_el"]["sag"]
    lx, ly = x + hx_ * s, y + hy_ * s + 40
    B.lamba(c, lx, ly, 0.35 + 0.1 * math.sin(t * 17), t)
    O.nefes(c, x, y - 86 * s, t, s, 0.8, 1.3)
    O.karanlik(c, isiklar=[(lx, ly, 520, 0.9), (820, 300, 260, 0.5)], taban=0.9)
    O.isik_parla(c, lx, ly, 360, (1, 0.72, 0.38), 0.25)


def set_ic(c, t, u):
    """İçeri: fayans duvar, teneşirde örtülü ceset; altında kırmızı gaz bidonu. Cemil kapıda."""
    oda(c, t, 560, 380)
    n, a = ortu_nefes(t)
    z = 1 + 0.06 * ease(u / 3)
    c.save(); c.translate(540, 1200); c.scale(z, z); c.translate(-540, -1200)
    tenesir(c, 600, 1180, 0.95, t, nefes=n, ag=a)
    bidon(c, 640, 1500, 0.6)
    leğen(c, 300, 1560, 0.9)
    x, y, s = 160, 1260, 1.3
    st = st_cemil(t, "endise", bak=(0.9, 0.2), eller={"sol": (-120, 380), "sag": (150, 140)})
    kisi(c, x, y, s, "cemil", st, t)
    c.restore()
    isik(c, t, 560, 900, 1000, 0.86)


def set_cemil_yakin(c, t, u):
    fayans(c, t)
    x, y, s = 540, 1650, 2.7
    st = st_cemil(t, "panik", bak=(0.7, 0.4))
    kisi(c, x, y + 20 * math.exp(-u / 0.12), s, "cemil", st, t)
    O.nefes(c, x, y - 86 * s, t, s, 0.8, 1.0)
    isik(c, t, 700, 700, 1000, 0.82)
    M.ter(c, x + 190, y - 470, 1.6, ramp(u, 0, 1))


def set_ortu_yuz(c, t, u):
    n, a = ortu_nefes(t)
    z = 1.0 + 0.1 * ease(u / 2.5)
    ortu_yuz(c, 540, 1050, 1.6 * z, t, n, a)
    isik(c, t, 540, 900, 900, 0.82)


def set_not(c, t, u):
    """Fayansa raptiyeyle tutturulmuş, Hayri'nin el yazısı not: KURAL 6."""
    fayans(c, t)
    z = 1 + 0.08 * ease(u / 2)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.rotate(0.03); c.translate(-540, -1000)
    yuv(c, 170, 620, 740, 760, 6); c.set_source_rgb(0.9, 0.85, 0.7); c.fill_preserve(); kont(c, 4)
    for j in range(10):
        c.move_to(200, 720 + j * 62); c.line_to(880, 720 + j * 62); c.set_source_rgba(0.35, 0.5, 0.7, 0.3); c.set_line_width(2); c.stroke()
    elips(c, 540, 650, 16, 16); dol(c, "#a3241c", 3)
    d0 = C["not"][0]
    for i, (s_, fs, yy) in enumerate(((KURAL6[0], 80, 790), (KURAL6[1], 52, 930), (KURAL6[2], 62, 1040), ("— Hayri", 40, 1240))):
        p = ramp(t, d0 + 0.1 + i * 0.35, d0 + 0.45 + i * 0.35)
        if p <= 0:
            continue
        c.select_font_face("DejaVu Serif", 1, 1 if i < 3 else 0); c.set_font_size(fs)
        e = c.text_extents(s_)
        xx = 540 - e.x_advance / 2
        c.save(); c.rectangle(xx - 10, yy - fs, (e.x_advance + 20) * p, fs * 1.4); c.clip()
        c.move_to(xx, yy); c.text_path(s_)
        c.set_source_rgba(*((0.6, 0.04, 0.03, 0.95) if i < 3 else (0.2, 0.12, 0.08, 0.9))); c.fill()
        c.restore()
    c.restore()
    isik(c, t, 540, 950, 1000, 0.82)


def set_su(c, t, u):
    """Leğene yukarıdan: suda teneşirdekinin yansıması örtüsüz; Cemil'in kendi ölü yüzü, gözleri açık."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.25, 0.27, 0.27); c.fill()
    cx, cy = 540, 1000
    elips(c, cx, cy, 520, 520); dol(c, "#8a8f92", 6)
    c.save(); elips(c, cx, cy, 470, 470); c.clip()
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.05, 0.07, 0.09); c.fill()
    # yansıma: hafif dalgalı, soluk yüz
    a = ramp(u, 0.3, 1.2)
    dal = 6 * math.sin(t * 3)
    c.save(); c.translate(cx + dal, cy + 40); c.rotate(0.05 * math.sin(t * 2)); c.translate(-cx, -cy)
    acik = ramp(t, C["C26"][0] + 0.6, C["C26"][0] + 0.9)
    ag = agiz(t, "O02")

    def olu_on(c_):
        for sx in (-1, 1):
            elips(c_, sx * 42, -165, 26, 22 * acik + 2); c_.set_source_rgb(0.95, 0.95, 0.92); c_.fill()
            elips(c_, sx * 42, -165, 8, 8 * acik + 1); c_.set_source_rgb(0.05, 0.05, 0.05); c_.fill()
        elips(c_, 0, -86, 34, 20); c_.set_source_rgb(*hx("#9aa6a2")[:3]); c_.fill()
        elips(c_, 0, -84, 10 + 8 * ag, 3 + 20 * ag); c_.set_source_rgb(0.15, 0.1, 0.15); c_.fill()
        c_.move_to(-20, -70); c_.curve_to(-10, -64, 10, -64, 20, -70); c_.set_source_rgba(0.3, 0.3, 0.45, 0.8)
        c_.set_line_width(4); c_.stroke()

    st = dict(ifade="bos", bak=(0, 0), kirp=False, agiz=0.0, on_ciz=olu_on, eller={"sol": (-120, 380), "sag": (120, 380)})
    c.push_group()
    kisi(c, cx, cy + 300, 2.2, "cemil_olu", st, t)
    c.pop_group_to_source(); c.paint_with_alpha(0.75 * a)
    c.restore()
    # yansıyan ampul + halkalar
    O.isik_parla(c, cx - 200, cy - 250, 120, (0.85, 1, 0.85), 0.3 * ampul(t))
    for k in range(3):
        rr = ((t * 90 + k * 150) % 450) + 2
        elips(c, cx + 60, cy + 120, rr, rr * 0.9); c.set_source_rgba(0.7, 0.8, 0.85, 0.15 * (1 - rr / 450)); c.set_line_width(3); c.stroke()
    c.restore()
    isik(c, t, 540, 1000, 800, 0.8)


def set_yakala(c, t, u):
    """Bidonun sapını tutan ele, örtünün altından soluk bir el yapışır."""
    fayans(c, t, 0, 900)
    c.rectangle(0, 900, W, H - 900); c.set_source_rgb(0.28, 0.3, 0.29); c.fill()
    j = np.random.default_rng(int(t * 30)).uniform(-14, 14, 2) * (1 - ramp(u, 0.6, 1.4))
    c.save(); c.translate(j[0], j[1])
    bidon(c, 640, 1700, 1.5)
    # Cemil'in kolu sağdan
    c.move_to(1200, 1150); c.curve_to(1000, 1100, 860, 1180, 760, 1260)
    c.set_source_rgb(*hx("#4a5a3c")[:3]); c.set_line_width(120); c.set_line_cap(1); c.stroke()
    elips(c, 690, 1290, 80, 62); dol(c, hx(M.KARAKTER["cemil"]["ten"]), 4)
    # örtü kenarı üstte
    c.move_to(0, 0); c.line_to(W, 0); c.line_to(W, 420); c.curve_to(700, 470, 300, 400, 0, 480); c.close_path()
    dol(c, (0.85, 0.85, 0.8, 1), 4)
    # soluk el: örtünün altından iner, bileği kavrar
    p = ease(ramp(u, 0, 0.12))
    ex, ey = 760 * p + 420 * (1 - p), 1230 * p + 460 * (1 - p)
    c.move_to(380, 420); c.curve_to(420, 700, 600, 900, ex - 40, ey - 30)
    c.set_source_rgb(0.55, 0.6, 0.58); c.set_line_width(70); c.stroke()
    for k in range(4):  # uzun parmaklar bileğe sarılır
        a_ = -0.6 + k * 0.35
        c.move_to(ex - 30, ey - 20)
        c.curve_to(ex + 60 * math.cos(a_), ey + 60 * math.sin(a_), ex + 90 * math.cos(a_ + 0.6), ey + 90 * math.sin(a_ + 0.6) + 40,
                   ex + 40 * math.cos(a_ + 1.4), ey + 110)
        c.set_source_rgb(0.55, 0.6, 0.58); c.set_line_width(22); c.set_line_cap(1); c.stroke()
        c.move_to(ex + 40 * math.cos(a_ + 1.4), ey + 110); c.line_to(ex + 40 * math.cos(a_ + 1.4) - 6, ey + 124)
        c.set_source_rgb(0.15, 0.14, 0.12); c.set_line_width(12); c.stroke()
    c.restore()
    isik(c, t, 640, 1000, 1000, 0.84)
    fl = 1 - ramp(u, 0.0, 0.2)
    if fl > 0:
        c.rectangle(0, 0, W, H); c.set_source_rgba(0.9, 1, 0.9, 0.35 * fl); c.fill()


def set_etiket(c, t, u):
    """Örtü kaymış: soluk ayak, başparmağa bağlı karton etiket."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.62, 0.66, 0.63); c.fill()
    yuv(c, -40, 1100, W + 80, 900, 20); dol(c, "#a9aea8", 5)  # teneşir tablası
    z = 1 + 0.1 * ease(u / 3)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    # ayak tabanı ve parmaklar (aşağıdan bakış)
    yuv(c, 300, 760, 420, 640, 200); dol(c, "#9aa6a2", 5)
    for k, (dx, r) in enumerate(((-150, 58), (-55, 44), (25, 40), (95, 36), (155, 30))):
        elips(c, 510 + dx, 740 - (k == 0) * 20, r, r * 1.15); dol(c, "#9aa6a2", 4)
    elips(c, 470, 1050, 120, 160); c.set_source_rgba(0.35, 0.4, 0.45, 0.25); c.fill()
    # ip ve etiket
    c.move_to(360, 720); c.curve_to(330, 680, 320, 640, 300, 560)
    c.set_source_rgb(0.85, 0.8, 0.6); c.set_line_width(5); c.stroke()
    c.save(); c.translate(330, 470); c.rotate(-0.18 + 0.04 * math.sin(t * 2))
    yuv(c, -240, -30, 480, 270, 14); dol(c, "#e1d6ab", 5)
    elips(c, -200, 10, 14, 14); dol(c, "#c4b98c", 3)
    c.select_font_face("DejaVu Sans Mono", 0, 1)
    a = ramp(t, C["etiket"] + 0.25, C["etiket"] + 0.6)
    for s_, fs, yy, col in (("CEMİL YILMAZ", 50, 70, (0.1, 0.1, 0.12)), ("ÖLÜM: 03:33", 46, 150, (0.6, 0.05, 0.04)),
                            ("1999 – 2026", 34, 210, (0.2, 0.2, 0.22))):
        c.set_font_size(fs); e = c.text_extents(s_)
        c.move_to(-e.x_advance / 2, yy); c.set_source_rgba(*col, a); c.show_text(s_)
    c.restore()
    c.restore()
    isik(c, t, 420, 700, 1000, 0.8)


def set_kalkis(c, t, u):
    """Cemil donmuş; arkasındaki teneşirde örtülü beden yavaşça doğrulur. Ampul söner."""
    oda(c, t, 560, 380)
    kalk = ease(ramp(u, 0.4, 2.8))
    tenesir(c, 620, 1180, 0.95, t, kalk=kalk, ayak_acik=1.0, nefes=0.3)
    x, y, s = 300, 1340, 1.55
    st = st_cemil(t, "panik", bak=(-0.6, 0), eller={"sol": (-120, 380), "sag": (130, 300)})
    kisi(c, x, y, s, "cemil", st, t)
    bidon(c, x + 130 * s * 0.0 + 190, y + 300 * s * 0.55 + 60, 0.5)
    O.nefes(c, x, y - 86 * s, t, s, 0.8, 0.7)
    isik(c, t, 560, 900, 1000, 0.88)


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    B6.lamba_buyuk(c, 540, 380, 0.9, t, 0.45 + 0.05 * math.sin(t * 9), catlak=1.0)
    O.isik_parla(c, 540, 380, 260, (1, 0.72, 0.38), 0.25)
    a = ramp(u, 0.0, 0.3)
    M.altyazi(c, "KURAL 6: Örtülü ölü konuşursa yüzüne bakma.", 640, "#ffd23f", a=a, boyut=36)
    sc = 0.7 + 0.3 * ease(ramp(u, 0.3, 0.65))
    c.save(); c.translate(540, 850); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN LAMBASINA", 0, -70, 64, (1, 1, 1, ramp(u, 0.3, 0.5)))
    B._buyuk(c, "1 GECE DAHA.", 0, 50, 84, (0.9, 0.08, 0.06, ramp(u, 0.3, 0.5)))
    c.restore()
    a = ramp(u, 0.9, 1.3)
    if a > 0:
        M.altyazi(c, "Sence Cemil hâlâ yaşıyor mu?", 1110, "#ffffff", a=a, boyut=48)
        M.altyazi(c, "Yorumlara yaz: EVET ya da HAYIR", 1190, "#ffd23f", a=a, boyut=42)
    a = ramp(u, 1.5, 1.9)
    if a > 0:
        M.altyazi(c, "8. GECE YAKINDA", 1390, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1500, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1730)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kanca": set_kanca, "kapi": set_kapi, "ic": set_ic, "cemil_yakin": set_cemil_yakin, "ortu_yuz": set_ortu_yuz,
       "not": set_not, "su": set_su, "yakala": set_yakala, "etiket": set_etiket, "kalkis": set_kalkis, "kart": set_kart}


# ================================================================ HUD / yazılar
def saat(t):
    if t < C["not"][0]:
        return "04:12"
    if t < C["yakala"]:
        return "04:13"
    return "04:14"


def hud(c, t):
    m = saat(t)
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 5")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 5")
    c.restore()


RENK = {"O01": "#cfe0d8", "O02": "#ff4a3a", "F06": "#ff4a3a"}


def altyazilar(c, t):
    ak = [k for k in LINES if aktif(t, k, 0.1)]
    if ak:
        k = max(ak, key=lambda q: C[q][0])
        M.altyazi(c, parca(min(t, C[k][0] + C[k][1] - 0.01), k), 1500, RENK.get(k, "#ffffff"),
                  italik=k[0] in "OF", boyut=56)


def soguk_renk(s):
    """Gasilhane: soğuk yeşil-mavi floresan."""
    s.flush()
    a = M.surf_np(s)
    f = a[:, :, :3].astype(np.float32)
    lum = f[:, :, 0] * 0.114 + f[:, :, 1] * 0.587 + f[:, :, 2] * 0.299
    f = f * 0.6 + lum[:, :, None] * 0.4
    f[:, :, 0] *= 1.02; f[:, :, 1] *= 1.04; f[:, :, 2] *= 0.9
    a[:, :, :3] = np.clip(f, 0, 255).astype(np.uint8)
    s.mark_dirty()


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("ortu_yuz", "su", "kalkis", "cemil_yakin"):
        r = np.random.default_rng(int(t * 30)).uniform(-3, 3, 2); dx += r[0]; dy += r[1]
    for t_, g in ((0.0, 14), (C["yakala"], 44), (C["etiket"], 16), (C["su"] + 0.9, 10)):
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    egim = {"kalkis": -0.03, "ortu_yuz": 0.02, "su": 0.0}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek != "kart") else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    SET[cek](c, t, u)
    c.restore()
    if cek == "kapi":
        B.renk_ayar(s, 0.25)
    elif cek != "kart":
        soguk_renk(s)
    if cek != "kart":
        O.vinyet(c, 0.72)
        O.gren(c, t, 0.06)
        hud(c, t)
        altyazilar(c, t)
        M.filigran(c, O.FILIGRAN)
    if t < 3.0:
        pul = 1 + 0.06 * math.exp(-t / 0.12) + 0.025 * math.sin(t * 2 * math.pi / 1.3)
        a = 1 - ramp(t, 2.7, 3.0)
        c.save(); c.translate(540, 470); c.scale(pul, pul)
        B._buyuk(c, "MORGDAKİ CESET", 0, -60, 84, (1, 1, 1, a))
        B._buyuk(c, "NEFES ALIYOR.", 0, 50, 100, (0.92, 0.06, 0.05, a))
        c.restore()
    gl = 0.0
    for t_, d, g in ((0.0, 0.1, 0.5), (C["yakala"], 0.3, 0.9), (C["etiket"] + 0.25, 0.12, 0.5), (C["sonis"] - 0.1, 0.25, 0.7)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
def gerilim_muzik(d, tepe, bitis):
    n = int(d * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    tt = 0.0
    while tt < bitis - 0.2:
        hiz = 0.66 - 0.36 * min(1, tt / tepe)
        k = S.lp(S.kick(0.35), 130)
        i = int(tt * SR); j = min(n, i + len(k))
        out[i:j] += k[:j - i] * (0.6 + 0.6 * min(1, tt / tepe))
        tt += hiz
    yay = np.zeros(n)
    for f in (98, 103.8, 146.8, 155.6):
        ph = np.cumsum(f * (1 + 0.003 * np.sin(2 * np.pi * 0.25 * t))) / SR
        yay += 2 * (ph % 1) - 1
    yay = S.lp(yay, 1300) * (0.6 + 0.4 * np.sin(2 * np.pi * 6.5 * t))
    z = np.clip(t / 2.0, 0, 1) * (0.35 + 0.65 * np.clip(t / tepe, 0, 1))
    z *= np.where(t > bitis, np.exp(-(t - bitis) / 0.15), 1.0)
    return out + yay * z * 0.12


def ortu_nefes_ses(d, per=2.6, g=1.0):
    """Kumaşın altından hırıltılı nefes."""
    n = int(d * SR); t = np.arange(n) / SR
    r = np.random.default_rng(14)
    nz = S.bp(r.standard_normal(n), 300, 2200)
    zarf_ = np.maximum(0, np.sin(2 * np.pi * t / per)) ** 2
    return nz * zarf_ * 0.5 * g


def damla(m, a_, b_):
    t = a_; r = np.random.default_rng(3)
    while t < b_:
        n = int(0.15 * SR); tt = np.arange(n) / SR
        f = 1400 + 900 * np.exp(-tt / 0.02)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.04) * 0.25
        m.put(m.sfx, x, t, 0.6, r.uniform(-0.5, 0.5))
        t += r.uniform(0.9, 1.8)


def bidon_tok():
    n = int(0.6 * SR); t = np.arange(n) / SR
    return S.lp(S.kick(0.6), 300)[:n] * 0.8 + S.bp(np.random.default_rng(2).standard_normal(n), 200, 1500) * np.exp(-t / 0.08) * 0.6


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 44, 1.0), 0.0, 0.9)
    m.put(m.muz, gerilim_muzik(TOPLAM, C["yakala"], C["sonis"]), 0.0, 1.0)
    m.put(m.sfx, B.vizilti(TOPLAM), 0.0, 0.35)
    # kanca: sert vuruş + hızlı kumaş nefesi
    m.put(m.sfx, B.vurgu(2.2, 1.2), 0.0, 1.1)
    m.put(m.sfx, ortu_nefes_ses(2.0, 1.3, 1.4), 0.0, 1.0)
    m.put(m.sfx, ortu_nefes_ses(C["not"][0] - CEKD["ic"], 2.6), CEKD["ic"], 0.7)
    m.put(m.sfx, S.lp(B.ruzgar(CEKD["ic"] - CEKD["kapi"] + 0.3), 900), CEKD["kapi"], 0.6)
    m.put(m.sfx, B5.gicirti(1.0), C["giris"] - 0.2, 0.6, -0.3)  # kapı gıcırtısı
    damla(m, CEKD["ic"], C["sonis"])
    for t0, cek in CEK[1:]:
        if cek not in ("kart", "yakala"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.4)
    m.put(m.sfx, B3.kalp_hiz(85, 150, C["yakala"] - C["C25"][0]), C["C25"][0], 0.75)
    m.put(m.sfx, B6.kalem_cizik(1.6), C["not"][0] + 0.1, 0.8, 0.1)
    m.put(m.sfx, B.vurgu(1.6, 0.8), C["not"][0], 0.6)
    m.put(m.sfx, B.vurgu(1.8, 0.9), C["su"] + 0.9, 0.8)
    m.put(m.sfx, B3.yukselen(C["yakala"] - C["O02"][0]), C["O02"][0], 0.55)
    # yakala: patlama
    sc = B2.bolum_sfx("SFX01")
    m.put(m.sfx, S.lp(sc[:int(1.4 * SR)], 5000), C["yakala"], 1.4)
    m.put(m.sfx, B.vurgu(2.0, 1.3), C["yakala"], 1.1)
    m.put(m.sfx, bidon_tok(), C["yakala"] + 0.05, 1.0)
    m.put(m.sfx, B.vurgu(1.6, 0.9), C["etiket"] + 0.25, 0.8)
    m.put(m.sfx, B3.hirilti(1.6), C["kalkis"] + 0.4, 0.5)
    m.put(m.sfx, B5.gicirti(1.6), C["kalkis"] + 0.5, 0.4)
    m.put(m.sfx, B5.alev_puf(), C["sonis"] - 0.05, 0.8)
    m.put(m.sfx, B.vurgu(2.2, 0.7), C["sonis"], 0.8)
    m.put(m.sfx, B.vurgu(2.2, 0.6), KART, 0.6)
    B3.sessiz(m, C["O02"][0] + C["O02"][1], C["yakala"] - 0.02, 0.15, 0.15)
    B3.sessiz(m, C["sonis"] + 0.3, KART - 0.05, 0.0, 0.3)
    for k in LINES:
        m.ses(vox(k), C[k][0], 1.0)
    x = vox("O02")
    kalin = S.lp(np.interp(np.arange(0, len(x), 0.7), np.arange(len(x)), x), 2000)
    m.ses(kalin[:len(x)], C["O02"][0], 0.35)
    m.yaz(yol)


if os.path.exists(os.path.join(VP, "bosluk.json")):
    C, CEK, KART, TOPLAM = zaman()
    CEKD = {k: v for v, k in CEK}

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        for f in (vox, bosluklar, zarf):
            f.cache_clear()
        C, CEK, KART, TOPLAM = zaman()
        CEKD = {k: v for v, k in CEK}
        os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
        miks(os.path.join(HERE, "render", "audio.wav"))
        for t0, cek in CEK:
            print(f"{t0:6.2f} {cek}")
        for k in LINES:
            print(k, round(C[k][0], 2), round(C[k][1], 2))
        print(f"kart {KART:.2f} toplam {TOPLAM:.2f}")
    elif cmd == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for t in sys.argv[2:]:
            kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"k_{float(t):05.2f}.png"))
    elif cmd == "render":
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B7.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
