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
