"""Robot Gelin ortak çizim: karakterler (Nazife, Mehmet, Lina) ve ev mekânları."""
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TD = os.path.join(HERE, "..", "tupludamat")
sys.path.insert(0, TD)
import motor as M  # noqa: E402
from motor import W, H, hx, dol, kont, elips, yuv, koyu, ease, ramp, kisi  # noqa: E402,F401

FILIGRAN = "@robotgelin"

M.KARAKTER["nazife"] = dict(ten="#e9b996", sac="#b9b4ad", sacstil="riza", ust="#6b3f6e", ust_tip="hirka",
                            goz="#4a3528", kadin=True, gozluk=True, yazma="#efe6d2", yazma_desen="#b04a5a", yanak=0.3)
M.KARAKTER["mehmet"] = dict(ten="#e7b58f", sac="#2b211b", sacstil="emre", ust="#6f8fb3", ust_tip="gomlek",
                            goz="#4a3020", kadin=False, biyik=True, sakal=True)
M.KARAKTER["lina"] = dict(ten="#eef0f4", sac="#15171c", sacstil="zeynep", ust="#d8dde6", ust_tip="bluz",
                          goz="#2fc8ff", kadin=True, yanak=0.12, robot=True, far="#8fd8ff")

_sac_on_eski = M._sac_on
_sac_arka_eski = M._sac_arka


def _sac_arka(c, K, t):
    if K.get("yazma"):   # yazmanın arkası omuzlara iner
        c.move_to(-160, -150); c.curve_to(-200, 0, -190, 80, -150, 120); c.line_to(150, 120)
        c.curve_to(190, 80, 200, 0, 160, -150); c.close_path(); dol(c, koyu(K["yazma"], 0.9) if False else K["yazma"])
        return
    _sac_arka_eski(c, K, t)


M._sac_arka = _sac_arka


def _sac_on(c, K, t):
    if K.get("yazma"):   # kaynananın yazması: yüzü açık bırakan çerçeve, kenarı oyalı
        y, d = K["yazma"], K["yazma_desen"]
        c.save()
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.move_to(-150, -40); c.curve_to(-178, -380, 178, -380, 150, -40)
        c.curve_to(120, 10, 60, 30, 0, 30); c.curve_to(-60, 30, -120, 10, -150, -40); c.close_path()
        c.new_sub_path(); elips(c, 0, -128, 106, 122)
        dol(c, y)
        c.restore()
        for k in range(15):   # oya: yüz açıklığının üst kenarında küçük çiçekler
            a_ = math.pi * (1.08 + 0.84 * k / 14)
            px, py = 112 * math.cos(a_), -128 + 128 * math.sin(a_)
            elips(c, px, py, 8, 8); c.set_source_rgb(*hx(d)[:3]); c.fill()
            elips(c, px, py, 3, 3); c.set_source_rgb(1, 0.9, 0.5); c.fill()
        for k in range(5):    # yazmanın üstünde desen
            elips(c, -56 + k * 28, -272 + (k % 2) * 10, 6, 6); c.set_source_rgba(*hx(d)[:3], 0.65); c.fill()
        c.move_to(-26, 28); c.curve_to(-40, 62, -6, 70, 0, 42); c.curve_to(6, 70, 40, 62, 26, 28); dol(c, y)  # düğüm
        return
    _sac_on_eski(c, K, t)
    if K.get("robot"):    # kulak diskleri, alın LED'i, yüz ek yeri çizgileri
        for sx in (-1, 1):
            elips(c, sx * 132, -150, 26, 26); dol(c, "#c9ced8")
            elips(c, sx * 132, -150, 14, 14); c.set_source_rgba(0.2, 0.8, 1, 0.6 + 0.4 * math.sin(t * 4)); c.fill()
            c.move_to(sx * 96, -110); c.curve_to(sx * 100, -70, sx * 80, -40, sx * 50, -28)
            c.set_source_rgba(0.55, 0.6, 0.7, 0.55); c.set_line_width(3); c.stroke()
        elips(c, 0, -228, 9, 6); c.set_source_rgba(0.2, 0.85, 1, 0.9); c.fill()


M._sac_on = _sac_on

_yuz_eski = M._yuz


def _yuz(c, K, st, t):
    """st['oval']=True: konuşurken gülümseme gibi duran 'D' ağız yerine şaşkın/çığlık ovali."""
    m = st.get("agiz", 0.0)
    if not st.get("oval") or m < 0.12:
        return _yuz_eski(c, K, st, t)
    st2 = dict(st, agiz=0.0)
    _yuz_eski(c, K, st2, t)
    my = -86
    w, h = 18 + 12 * m, 14 + 26 * m
    elips(c, 0, my + h * 0.3, w + 4, h + 4); c.set_source_rgba(*hx(K["ten"])); c.fill()
    elips(c, 0, my + h * 0.3, w, h); dol(c, "#6b1f24", 3.5)
    c.save(); elips(c, 0, my + h * 0.3, w, h); c.clip()
    elips(c, 0, my + h * 1.05, w * 0.7, h * 0.45); c.set_source_rgba(*hx("#e0707a")); c.fill()
    c.rectangle(-w, my + h * 0.3 - h - 2, 2 * w, h * 0.28); c.set_source_rgb(1, 1, 1); c.fill()
    c.restore()


M._yuz = _yuz

# ---------------------------------------------------------------- Mehmet: ekose gömlek + tişört, sakal gölgesi
_govde_eski = M._govde


def _govde(c, K):
    if K.get("ust_tip") != "ekose":
        return _govde_eski(c, K)
    S_ = M.SHOULDER
    u = K["ust"]
    c.move_to(-S_ - 8, 40); c.curve_to(-S_ - 6, 0, -80, -6, -45, -8); c.line_to(45, -8)
    c.curve_to(80, -6, S_ + 6, 0, S_ + 8, 40); c.line_to(128, 520); c.line_to(-128, 520); c.close_path()
    dol(c, u)
    c.save()
    c.move_to(-S_ - 8, 40); c.curve_to(-S_ - 6, 0, -80, -6, -45, -8); c.line_to(45, -8)
    c.curve_to(80, -6, S_ + 6, 0, S_ + 8, 40); c.line_to(128, 520); c.line_to(-128, 520); c.close_path(); c.clip()
    for x in range(-200, 220, 56):                 # ekose: koyu bantlar + ince açık çizgiler
        c.rectangle(x, -20, 22, 560); c.set_source_rgba(0.08, 0.06, 0.1, 0.35); c.fill()
        c.rectangle(x + 36, -20, 4, 560); c.set_source_rgba(1, 0.85, 0.6, 0.35); c.fill()
    for y in range(0, 540, 56):
        c.rectangle(-200, y, 420, 22); c.set_source_rgba(0.08, 0.06, 0.1, 0.30); c.fill()
        c.rectangle(-200, y + 36, 420, 4); c.set_source_rgba(1, 0.85, 0.6, 0.30); c.fill()
    # açık gömleğin içinden tişört
    c.move_to(-50, -8); c.line_to(50, -8); c.line_to(42, 520); c.line_to(-42, 520); c.close_path()
    c.set_source_rgba(*hx(K["tisort"])); c.fill_preserve(); kont(c, 3)
    c.restore()
    c.move_to(-28, -8); c.curve_to(-18, 20, 18, 20, 28, -8); c.set_source_rgba(*koyu(K["tisort"], 0.7)); c.set_line_width(5); c.stroke()
    for sx in (-1, 1):                             # gömlek yakaları ve pervaz
        c.move_to(sx * 50, -10); c.line_to(sx * 92, -4); c.line_to(sx * 60, 60); c.close_path(); dol(c, koyu(u, 0.85), 3)
        c.move_to(sx * 46, 0); c.line_to(sx * 44, 520); c.set_source_rgba(*koyu(u, 0.6)); c.set_line_width(8); c.stroke()
    c.rectangle(-26, -48, 52, 46); dol(c, K["ten"])
    elips(c, 0, -6, 30, 12); c.set_source_rgba(*koyu(K["ten"], 0.85)); c.fill()


M._govde = _govde
M.KARAKTER["mehmet"].update(ust="#7a2e34", ust_tip="ekose", tisort="#3c4a5c", sakal=True, biyik_renk="#2b211b")

_yuz_once = M._yuz


def _yuz2(c, K, st, t):
    _yuz_once(c, K, st, t)
    if K.get("sakal"):                             # üç günlük sakal gölgesi (yüzün alt kısmına kırpılı)
        c.save()
        elips(c, 0, -160, 113, 120); c.clip()
        c.move_to(-130, -118); c.curve_to(-60, -100, 60, -100, 130, -118); c.line_to(130, 0); c.line_to(-130, 0); c.close_path()
        c.set_source_rgba(0.25, 0.16, 0.12, 0.16); c.fill()
        c.restore()
    if K.get("biyik") and K.get("biyik_renk"):     # bıyığı saç rengiyle yeniden çiz
        my = -88
        c.move_to(-48, my - 14); c.curve_to(-30, my - 34, -5, my - 30, 0, my - 22); c.curve_to(5, my - 30, 30, my - 34, 48, my - 14)
        c.curve_to(30, my - 18, 10, my - 16, 0, my - 14); c.curve_to(-10, my - 16, -30, my - 18, -48, my - 14); c.close_path()
        dol(c, K["biyik_renk"], 3)


M._yuz = _yuz2

# ---------------------------------------------------------------- v3: dudak senkronu (harf -> ağız), LED ağız, buğu
VISEME = {}
for _h in "aâ":
    VISEME[_h] = "A"
for _h in "eiıîİI":
    VISEME[_h] = "E"
for _h in "oöuüOÖUÜ":
    VISEME[_h] = "O"
for _h in "mbpMBP":
    VISEME[_h] = "M"
for _h in "fvFV":
    VISEME[_h] = "F"


def harf_sekil(h):
    if not h.strip() or not h.isalpha():
        return None
    return VISEME.get(h, VISEME.get(h.lower(), "S"))


def _agiz_sekil(c, K, sekil, m):
    my = -88
    elips(c, 0, my + 6, 40, 20); c.set_source_rgba(*hx(K["ten"])); c.fill()
    koyu_ = "#6b1f24"
    if sekil == "M":
        c.move_to(-24, my + 2); c.curve_to(-8, my + 6, 8, my + 6, 24, my + 2); kont(c, 5.5)
        c.move_to(-14, my + 9); c.curve_to(-5, my + 12, 5, my + 12, 14, my + 9); kont(c, 2.5, (0.55, 0.3, 0.28))
        return
    if sekil == "F":
        yuv(c, -22, my - 2, 44, 16, 6); dol(c, koyu_, 3.5)
        c.rectangle(-18, my - 1, 36, 7); c.set_source_rgb(1, 1, 1); c.fill()
        c.move_to(-22, my + 12); c.curve_to(-8, my + 6, 8, my + 6, 22, my + 12); kont(c, 4)
        return
    if sekil == "O":
        w, h = 12 + 6 * m, 10 + 18 * m
    elif sekil == "A":
        w, h = 22 + 12 * m, 8 + 24 * m
    elif sekil == "E":
        w, h = 28 + 8 * m, 5 + 12 * m
    else:   # S: dişler görünür, dar açıklık
        w, h = 22 + 6 * m, 5 + 8 * m
    yc = my + h * 0.35
    elips(c, 0, yc, w, h); dol(c, koyu_, 3.5)
    c.save(); elips(c, 0, yc, w, h); c.clip()
    if sekil in ("A", "O"):
        elips(c, 0, yc + h * 0.75, w * 0.6, h * 0.45); c.set_source_rgba(*hx("#e0707a")); c.fill()
    if sekil in ("E", "S", "A"):
        c.rectangle(-w, yc - h, 2 * w, h * (0.55 if sekil == "S" else 0.4)); c.set_source_rgb(1, 1, 1); c.fill()
    if sekil == "S":
        c.rectangle(-w, yc + h * 0.35, 2 * w, h); c.set_source_rgb(0.97, 0.97, 0.97); c.fill()
    c.restore()


def _led_agiz(c, m, t, kirmizi=False):
    my = -86
    elips(c, 0, my + 4, 46, 22); c.set_source_rgba(*hx("#eef0f4")); c.fill()
    yuv(c, -40, my - 10, 80, 24, 10); dol(c, "#1a2230", 3)
    col = (1, 0.2, 0.2) if kirmizi else (0.3, 0.9, 1)
    for i in range(7):
        x = -30 + i * 10
        if m < 0.06:
            h = 2
        else:
            h = 2 + 18 * m * (0.45 + 0.55 * abs(math.sin(t * 23 + i * 1.7)) * (1 - abs(i - 3) / 5))
        c.rectangle(x - 3, my + 2 - h / 2, 6, h); c.set_source_rgba(*col, 0.95); c.fill()


def _sirit_yuz(c, t):
    """Lina'nın LED sırıtışı: normal ağız yerinde, yüz sınırları içinde."""
    my = -86
    elips(c, 0, my + 4, 52, 24); c.set_source_rgba(*hx("#eef0f4")); c.fill()
    c.move_to(-48, my - 10); c.curve_to(-30, my + 24, 30, my + 24, 48, my - 10)
    c.curve_to(24, my + 2, -24, my + 2, -48, my - 10); c.close_path()
    c.set_source_rgb(0.1, 0.13, 0.19); c.fill_preserve(); c.set_source_rgb(0, 0, 0); c.set_line_width(3); c.stroke()
    for i in range(9):
        u = -1 + i / 4
        px = 38 * u; py = my - 2 + 13 * (1 - u * u)
        c.rectangle(px - 3, py - 5, 6, 9); c.set_source_rgba(0.35, 0.95, 1, 0.95); c.fill()


_yuz_v2 = M._yuz


def _yuz3(c, K, st, t):
    sekil = st.get("vis")
    m = st.get("agiz", 0.0)
    robot = K.get("robot")
    if robot or (sekil and not st.get("oval")):
        _yuz_v2(c, K, dict(st, agiz=0.0), t)
        if robot:
            # yüz ek yeri çizgileri + yanak sensörleri
            for sx in (-1, 1):
                c.move_to(sx * 70, -235); c.curve_to(sx * 95, -170, sx * 92, -120, sx * 60, -60)
                c.set_source_rgba(0.45, 0.5, 0.62, 0.6); c.set_line_width(2.5); c.stroke()
                elips(c, sx * 78, -110, 5, 5); c.set_source_rgba(0.3, 0.85, 1, 0.7); c.fill()
            if st.get("sirit"):
                _sirit_yuz(c, t)
            else:
                _led_agiz(c, m, t, K.get("goz") == "#ff2a2a")
        elif m >= 0.06 or sekil == "M":
            _agiz_sekil(c, K, sekil, m)
    else:
        _yuz_v2(c, K, st, t)
    if st.get("bugu"):                                 # sprey sonrası buğulu gözlük
        a = st["bugu"]
        for sx in (-1, 1):
            elips(c, sx * 42, -165, 32, 26); c.set_source_rgba(0.95, 0.97, 1, 0.85 * a); c.fill()
            for j in range(4):
                elips(c, sx * 42 - 14 + j * 9, -162 + (j % 2) * 9, 3, 4); c.set_source_rgba(0.7, 0.85, 1, 0.9 * a); c.fill()


M._yuz = _yuz3

_govde_v2 = M._govde


def _govde3(c, K):
    _govde_v2(c, K)
    if K.get("robot"):                                 # boyun halkaları + göğüs çekirdeği + omuz cıvataları
        for k in range(3):
            c.move_to(-26, -44 + k * 14); c.line_to(26, -44 + k * 14)
            c.set_source_rgba(0.45, 0.5, 0.62, 0.8); c.set_line_width(3); c.stroke()
        col = (1, 0.2, 0.2) if K.get("goz") == "#ff2a2a" else (0.3, 0.9, 1)
        rg = cairo.RadialGradient(0, 110, 0, 0, 110, 60)
        rg.add_color_stop_rgba(0, *col, 0.9); rg.add_color_stop_rgba(1, *col, 0)
        c.arc(0, 110, 60, 0, 2 * math.pi); c.set_source(rg); c.fill()
        elips(c, 0, 110, 20, 20); c.set_source_rgba(*col, 1); c.fill_preserve(); kont(c, 3, (0.3, 0.35, 0.45))
        for sx in (-1, 1):
            elips(c, sx * 120, 20, 9, 9); dol(c, "#b8c0cc", 2.5)
            c.move_to(sx * 60, 180); c.line_to(sx * 90, 500)
            c.set_source_rgba(0.55, 0.6, 0.7, 0.5); c.set_line_width(2.5); c.stroke()


M._govde = _govde3


# ---------------------------------------------------------------- v4: kızarma, öfke, daha net ağız
_yuz_v3 = M._yuz


def _burus(c, K, p, agiz_buz=True):
    """Yüz buruşturma: kısılan gözler, çatık kaş kırışığı, burun kırışığı, büzülmüş ağız."""
    ten = hx(K["ten"])[:3]; ey = -165
    ink = (0.32, 0.18, 0.14)
    for sx in (-1, 1):                                  # gözler kısılıyor: üst ve alt göz kapağı
        x = sx * 42
        c.save(); elips(c, x, ey, 27, 22); c.clip()
        c.rectangle(x - 30, ey - 26, 60, 26 * 0.95 * p); c.set_source_rgba(*ten); c.fill()
        c.rectangle(x - 30, ey + 22 - 12 * p, 60, 12 * p + 2); c.set_source_rgba(*ten); c.fill()
        c.restore()
        ust = ey - 22 + 22 * 0.9 * p
        c.move_to(x - 25, ust + 4 * sx * 0 + 3); c.curve_to(x - 8, ust - 5, x + 8, ust - 5, x + 25, ust + 3)
        c.set_source_rgba(0.12, 0.08, 0.08, p); c.set_line_width(5); c.set_line_cap(1); c.stroke()
        alt = ey + 20 - 11 * p
        c.move_to(x - 20, alt); c.curve_to(x - 6, alt - 4 * p, x + 6, alt - 4 * p, x + 20, alt)
        c.set_source_rgba(*ink, 0.7 * p); c.set_line_width(2.5); c.stroke()
        # çatık kaş: iç uçlar aşağı ve içe
        x0, x1 = sx * 16, sx * 68
        y0, y1 = -205 + 22 * p, -212
        c.move_to(x0, y0); c.curve_to(x0 + sx * 18, y0 - 12, x1 - sx * 15, y1 - 6, x1, y1)
        c.set_source_rgba(*koyu(K["sac"], 0.6)[:3], p); c.set_line_width(11); c.set_line_cap(1); c.stroke()
        # burun kanadından ağız köşesine kırışık
        c.move_to(sx * 22, -128); c.curve_to(sx * 40, -112, sx * 44, -96, sx * 36, -80)
        c.set_source_rgba(*ink, 0.55 * p); c.set_line_width(3); c.stroke()
    for dx in (-7, 7):                                  # kaş arası dikey kırışık
        c.move_to(dx, -200); c.curve_to(dx * 1.4, -190, dx * 1.4, -182, dx, -174)
        c.set_source_rgba(*ink, 0.6 * p); c.set_line_width(3); c.stroke()
    for k in range(2):                                  # burun kökü kırışığı
        yk = -152 + k * 8
        c.move_to(-12, yk); c.curve_to(-4, yk - 4, 4, yk - 4, 12, yk)
        c.set_source_rgba(*ink, 0.5 * p); c.set_line_width(2.5); c.stroke()
    if not agiz_buz:                                    # konuşuyorsa ağza dokunma (dudak senkronu bozulmasın)
        return
    my = -88                                            # büzülmüş, aşağı kıvrık ağız
    elips(c, 0, my + 2, 44, 22); c.set_source_rgba(*ten, p); c.fill()
    c.move_to(-20, my + 6); c.curve_to(-8, my - 6, 8, my - 6, 20, my + 6)
    c.set_source_rgba(0.12, 0.08, 0.08, p); c.set_line_width(5); c.set_line_cap(1); c.stroke()
    for dx in (-9, 0, 9):                               # büzük dudak çizgileri
        c.move_to(dx * 0.8, my - 8); c.line_to(dx, my - 1)
        c.set_source_rgba(*ink, 0.45 * p); c.set_line_width(2); c.stroke()
    c.move_to(-14, my + 26); c.curve_to(-5, my + 31, 5, my + 31, 14, my + 26)   # çene kırışığı
    c.set_source_rgba(*ink, 0.4 * p); c.set_line_width(2.5); c.stroke()


def _yuz4(c, K, st, t):
    _yuz_v3(c, K, st, t)
    kz = st.get("kizar", 0.0)
    if kz > 0:                                         # utangaç pembe yanaklar + çizgiler
        for sx in (-1, 1):
            rg = cairo.RadialGradient(sx * 56, -112, 2, sx * 56, -112, 40)
            rg.add_color_stop_rgba(0, 1, 0.35, 0.5, 0.85 * kz); rg.add_color_stop_rgba(1, 1, 0.35, 0.5, 0)
            elips(c, sx * 56, -112, 42, 26); c.set_source(rg); c.fill()
            for j in range(3):
                x0 = sx * 56 - 16 + j * 12
                c.move_to(x0, -104); c.line_to(x0 + 8, -120)
                c.set_source_rgba(0.85, 0.2, 0.35, 0.8 * kz); c.set_line_width(3); c.stroke()
    bp = st.get("burus", 0.0)
    if bp > 0:
        _burus(c, K, bp, not st.get("konus"))
    of = st.get("ofke", 0.0)
    if of > 0:                                         # öfke: kırmızı yüz + alında damar + buhar
        for sx in (-1, 1):
            rg = cairo.RadialGradient(sx * 50, -125, 4, sx * 50, -125, 60)
            rg.add_color_stop_rgba(0, 0.95, 0.1, 0.1, 0.55 * of); rg.add_color_stop_rgba(1, 0.95, 0.1, 0.1, 0)
            elips(c, sx * 50, -125, 62, 50); c.set_source(rg); c.fill()
        if of > 0.7:
            for sx in (-1, 1):
                p = (t * 1.6 + (0.5 if sx > 0 else 0)) % 1
                elips(c, sx * (105 + 30 * p), -250 - 90 * p, 14 + 18 * p, 12 + 14 * p)
                c.set_source_rgba(1, 1, 1, 0.75 * (1 - p) * of); c.fill()


M._yuz = _yuz4


def _agiz_sekil(c, K, sekil, m):                      # v4: daha büyük, net ağız şekilleri
    my = -88
    elips(c, 0, my + 6, 46, 24); c.set_source_rgba(*hx(K["ten"])); c.fill()
    koyu_ = "#5a1a20"
    if sekil == "M":
        c.move_to(-26, my + 2); c.curve_to(-9, my + 7, 9, my + 7, 26, my + 2); kont(c, 6)
        c.move_to(-15, my + 11); c.curve_to(-5, my + 14, 5, my + 14, 15, my + 11); kont(c, 2.5, (0.55, 0.3, 0.28))
        return
    if sekil == "F":
        yuv(c, -24, my - 4, 48, 18, 7); dol(c, koyu_, 3.5)
        c.rectangle(-20, my - 3, 40, 8); c.set_source_rgb(1, 1, 1); c.fill()
        c.move_to(-24, my + 12); c.curve_to(-8, my + 5, 8, my + 5, 24, my + 12); kont(c, 4.5)
        return
    m = max(m, 0.35)
    if sekil == "O":
        w, h = 13 + 7 * m, 13 + 20 * m
    elif sekil == "A":
        w, h = 26 + 12 * m, 12 + 28 * m
    elif sekil == "E":
        w, h = 32 + 8 * m, 7 + 13 * m
    else:   # S: dişler görünür, dar açıklık
        w, h = 25 + 6 * m, 6 + 8 * m
    yc = my + h * 0.35
    elips(c, 0, yc, w, h); dol(c, koyu_, 4)
    c.save(); elips(c, 0, yc, w, h); c.clip()
    if sekil in ("A", "O"):
        elips(c, 0, yc + h * 0.75, w * 0.62, h * 0.48); c.set_source_rgba(*hx("#e0707a")); c.fill()
    if sekil in ("E", "S", "A"):
        c.rectangle(-w, yc - h, 2 * w, h * (0.55 if sekil == "S" else 0.42)); c.set_source_rgb(1, 1, 1); c.fill()
    if sekil == "S":
        c.rectangle(-w, yc + h * 0.35, 2 * w, h); c.set_source_rgb(0.97, 0.97, 0.97); c.fill()
    c.restore()
