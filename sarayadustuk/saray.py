"""Saraya Düştük ortak çizim: Emre, Burak, yeniçeri (Robot Gelin motorunun üstüne)."""
import math
import os
import sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "robotgelin"))
import ortak as O  # noqa: E402
M = O.M
kisi = O.kisi
from motor import W, H, hx, dol, kont, elips, yuv, koyu  # noqa: E402,F401

FILIGRAN = "@sarayadustuk"

M.KARAKTER["emre_s"] = dict(ten="#f1c39e", sac="#2a1d17", sacstil="emre", ust="#24365e", ust_tip="esofman",
                            goz="#5a3a22", kadin=False, gozluk=True)
M.KARAKTER["burak"] = dict(ten="#e2a982", sac="#151110", sacstil="burak", kapuson=True, ust="#e0782c", ust_tip="kapsonlu",
                           goz="#3a2618", kadin=False, tam_sakal="#1f1612", biyik=True, biyik_renk="#1f1612")
M.KARAKTER["yeniceri"] = dict(ten="#dba27c", sac="#2b1e16", sacstil="bork", ust="#2c4a8a", ust_tip="kaftan",
                              goz="#3a2618", kadin=False, biyik=True, biyik_renk="#2b1e16", yanak=0.15)

_govde_eski = M._govde


def _govde(c, K):
    t = K.get("ust_tip")
    if t not in ("esofman", "kaftan"):
        return _govde_eski(c, K)
    S_ = M.SHOULDER
    u = K["ust"]
    c.move_to(-S_ - 8, 40); c.curve_to(-S_ - 6, 0, -80, -6, -45, -8); c.line_to(45, -8)
    c.curve_to(80, -6, S_ + 6, 0, S_ + 8, 40); c.line_to(128, 520); c.line_to(-128, 520); c.close_path()
    dol(c, u)
    if t == "esofman":                                   # fermuarlı eşofman ceketi, omuzdan inen beyaz şeritler
        c.move_to(-32, -6); c.curve_to(-20, 18, 20, 18, 32, -6); c.set_source_rgb(1, 1, 1); c.set_line_width(8); c.stroke()
        c.move_to(0, 12); c.line_to(0, 520); c.set_source_rgba(*koyu(u, 0.6)); c.set_line_width(4); c.stroke()
        yuv(c, -6, 40, 12, 26, 4); c.set_source_rgb(0.85, 0.85, 0.9); c.fill()
        for sx in (-1, 1):
            for k in (0, 1):
                c.move_to(sx * (S_ - 4 - 12 * k), 30); c.line_to(sx * (120 - 12 * k), 520)
                c.set_source_rgb(1, 1, 1); c.set_line_width(6); c.stroke()
    else:                                                # yeniçeri kaftanı: önü açık, kırmızı kuşak
        c.move_to(-36, -6); c.line_to(0, 90); c.line_to(36, -6); c.close_path(); dol(c, "#c9302c", 3)
        for sx in (-1, 1):
            c.move_to(sx * 36, -6); c.line_to(sx * 10, 520); c.set_source_rgba(*hx("#e8b83a")); c.set_line_width(7); c.stroke()
        c.rectangle(-128, 250, 256, 60); dol(c, "#c9302c", 4)
        for k in range(5):
            c.move_to(-110 + k * 55, 252); c.line_to(-110 + k * 55, 308); c.set_source_rgba(*koyu("#c9302c", 0.7)); c.set_line_width(3); c.stroke()
        for k in range(5):
            elips(c, -22, 110 + k * 30, 6, 6); dol(c, "#e8b83a", 2)
    c.rectangle(-26, -48, 52, 46); dol(c, K["ten"])
    elips(c, 0, -6, 30, 12); c.set_source_rgba(*koyu(K["ten"], 0.85)); c.fill()


M._govde = _govde

_sac_on_eski = M._sac_on
_sac_arka_eski = M._sac_arka


def _sac_arka(c, K, t):
    if K["sacstil"] == "bork":                           # börkün arkaya düşen kısmı
        c.move_to(60, -330); c.curve_to(170, -320, 200, -170, 150, -40); c.curve_to(120, -150, 110, -260, 30, -300)
        c.close_path(); dol(c, "#f6f1e6")
        return
    if K.get("kapuson"):                                 # arkaya düşmüş kapüşon
        c.move_to(-150, 30); c.curve_to(-170, -60, -120, -70, -60, -40); c.line_to(60, -40)
        c.curve_to(120, -70, 170, -60, 150, 30); c.close_path(); dol(c, koyu(K["ust"], 0.85))
    if K["sacstil"] == "burak":
        return
    _sac_arka_eski(c, K, t)


def _sac_on(c, K, t):
    if K["sacstil"] == "bork":                           # yeniçeri börkü + altın kaşıklık
        c.move_to(-112, -200); c.curve_to(-120, -260, -100, -300, -40, -320); c.curve_to(-20, -460, 70, -470, 90, -330)
        c.curve_to(120, -300, 122, -250, 112, -200); c.curve_to(40, -222, -40, -222, -112, -200); c.close_path()
        dol(c, "#f6f1e6")
        c.move_to(-112, -200); c.curve_to(-40, -232, 40, -232, 112, -200); c.curve_to(118, -222, 116, -238, 110, -246)
        c.curve_to(40, -268, -40, -268, -110, -246); c.curve_to(-118, -236, -118, -220, -112, -200); c.close_path()
        dol(c, "#e8b83a")
        c.move_to(-14, -250); c.line_to(-10, -330); c.line_to(10, -330); c.line_to(14, -250); c.close_path(); dol(c, "#e8b83a")
        elips(c, 0, -336, 16, 12); dol(c, "#e8b83a")
        elips(c, 0, -336, 6, 5); c.set_source_rgb(*hx("#c9302c")[:3]); c.fill()
        return
    if K["sacstil"] == "burak":                          # yanlar kısa, tepede topuz
        col = K["sac"]
        c.move_to(-116, -150); c.curve_to(-122, -250, -60, -292, 0, -292); c.curve_to(60, -292, 122, -250, 116, -150)
        c.curve_to(104, -200, 70, -228, 0, -228); c.curve_to(-70, -228, -104, -200, -116, -150); c.close_path(); dol(c, col)
        for sx in (-1, 1):
            c.rectangle(sx * 112 - 7, -175, 14, 40); c.set_source_rgba(*hx(col)); c.fill()
        elips(c, 0, -312, 38, 30); dol(c, col)
        c.move_to(-30, -300); c.line_to(30, -300); c.set_source_rgba(*hx("#c9302c")); c.set_line_width(7); c.stroke()
        return
    _sac_on_eski(c, K, t)


M._sac_arka = _sac_arka
M._sac_on = _sac_on

_yuz_once = M._yuz


def _yuz(c, K, st, t):
    _yuz_once(c, K, st, t)
    if K.get("tam_sakal"):                               # dolgun sakal: çene hattını saran
        col = K["tam_sakal"]
        c.save()
        elips(c, 0, -160, 116, 123); c.clip()
        c.move_to(-118, -150); c.curve_to(-112, -60, -60, -30, 0, -28); c.curve_to(60, -30, 112, -60, 118, -150)
        c.curve_to(104, -110, 70, -96, 40, -100); c.curve_to(20, -80, -20, -80, -40, -100)
        c.curve_to(-70, -96, -104, -110, -118, -150); c.close_path()
        c.new_sub_path(); elips(c, 0, -74, 44, 26)                     # ağız açıklığı
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.set_source_rgba(*hx(col)[:3], 0.92); c.fill()
        c.restore()
        my = -88                                         # ağız sakalın üstünde kalsın: dudak çizgisi
        c.move_to(-48, my - 14); c.curve_to(-30, my - 34, -5, my - 30, 0, my - 22); c.curve_to(5, my - 30, 30, my - 34, 48, my - 14)
        c.curve_to(30, my - 18, 10, my - 16, 0, my - 14); c.curve_to(-10, my - 16, -30, my - 18, -48, my - 14); c.close_path()
        dol(c, col, 3)


M._yuz = _yuz
