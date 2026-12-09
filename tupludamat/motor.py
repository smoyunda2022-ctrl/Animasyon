"""Tüplü Damat 2D motoru: düz renkli vektör karakterler (önden), salon dünyası, kamera, altyazı, render.

Dünya koordinatı: yemek alanı x 0..1100, oturma alanı (Rıza, koltuk, TV) x 1100..2300. Ekran 1080x1920.
Karakter çizimi: kisi(c, x, y, s, K, st) -> (x, y) boyun dibi (omuz hizası); baş merkezi (x, y-160s).
"""
import math
import os
import random
import subprocess
from multiprocessing import Pool

import cairo
import numpy as np

W, H, FPS = 1080, 1920, 30
OUT = (0.17, 0.11, 0.09)          # kontur
LW = 4.0


def hx(h, a=1.0):
    return (int(h[1:3], 16) / 255, int(h[3:5], 16) / 255, int(h[5:7], 16) / 255, a)


def kont(c, lw=LW, col=OUT):
    c.set_source_rgb(*col); c.set_line_width(lw); c.set_line_join(1); c.set_line_cap(1); c.stroke()


def dol(c, renk, lw=LW, kontur=True):
    c.set_source_rgba(*hx(renk) if isinstance(renk, str) else renk)
    if kontur:
        c.fill_preserve(); kont(c, lw)
    else:
        c.fill()


def elips(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()


def yuv(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()


def koyu(h, k=0.82):
    r, g, b, _ = hx(h)
    return (r * k, g * k, b * k, 1)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def ramp(t, a, b):
    return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)


# ================================================================ karakterler
KARAKTER = {
    "emre": dict(ten="#f1c39e", sac="#2a1d17", sacstil="emre", ust="#8fc3ea", ust_tip="gomlek", goz="#5a3a22", kadin=False),
    "nermin": dict(ten="#e8b48e", sac="#8a3b2a", sacstil="nermin", ust="#7b4aa0", ust_tip="elbise", goz="#3f6b3a", kadin=True,
                   ben=True, far="#9b7fc9"),
    "zeynep": dict(ten="#f3c8a5", sac="#3a2418", sacstil="zeynep", ust="#f2b84b", ust_tip="bluz", goz="#5a3a22", kadin=True),
    "ece": dict(ten="#f3c8a5", sac="#b5753c", sacstil="ece", ust="#5cb67a", ust_tip="kapsonlu", goz="#4a7aa0", kadin=True),
    "riza": dict(ten="#e2ad88", sac="#c9c4bd", sacstil="riza", ust="#8a6a4a", ust_tip="hirka", goz="#4a3a2a", kadin=False,
                 biyik=True, gozluk=True),
    "gulten": dict(ten="#efbf98", sac="#d9a650", sacstil="gulten", ust="#2f8f8a", ust_tip="elbise", goz="#4a6a8a", kadin=True,
                   far="#e58fb0"),
    "spiker": dict(ten="#cfd8cf", sac="#3a4a3e", sacstil="emre", ust="#3a4a40", ust_tip="takim", goz="#203020", kadin=False,
                   biyik=True),
}

SHOULDER = 100
UPPER, FORE = 140, 130


def _ik(sx, sy, tx, ty, yon):
    dx, dy = tx - sx, ty - sy
    d = max(1e-3, min(math.hypot(dx, dy), UPPER + FORE - 1))
    a = math.atan2(dy, dx)
    cb = (UPPER ** 2 + d ** 2 - FORE ** 2) / (2 * UPPER * d)
    b = math.acos(max(-1, min(1, cb)))
    ea = a + yon * b
    return sx + UPPER * math.cos(ea), sy + UPPER * math.sin(ea), sx + d * math.cos(a), sy + d * math.sin(a)


def _kol(c, K, sx, sy, hxp, hyp, yon, el="acik"):
    ex, ey, hx_, hy_ = _ik(sx, sy, hxp, hyp, yon)
    c.set_line_cap(1)
    for (ax, ay, bx, by) in ((sx, sy, ex, ey), (ex, ey, hx_, hy_)):
        c.move_to(ax, ay); c.line_to(bx, by)
        c.set_source_rgb(*OUT); c.set_line_width(50 + 2 * LW); c.stroke()
    for (ax, ay, bx, by) in ((sx, sy, ex, ey), (ex, ey, hx_, hy_)):
        c.move_to(ax, ay); c.line_to(bx, by)
        c.set_source_rgba(*hx(K["ust"])); c.set_line_width(50); c.stroke()
    # el
    elips(c, hx_, hy_, 25, 27); dol(c, K["ten"])
    if el == "acik":
        for k in range(3):
            a = -math.pi / 2 + (k - 1) * 0.35 + math.atan2(hy_ - ey, hx_ - ex) + math.pi / 2
            c.move_to(hx_ + 16 * math.cos(a), hy_ + 16 * math.sin(a))
            c.line_to(hx_ + 30 * math.cos(a), hy_ + 30 * math.sin(a))
            c.set_source_rgba(*hx(K["ten"])); c.set_line_width(13); c.stroke()
    return hx_, hy_


def _govde(c, K):
    u = K["ust"]
    c.move_to(-SHOULDER - 8, 40); c.curve_to(-SHOULDER - 6, 0, -80, -6, -45, -8); c.line_to(45, -8)
    c.curve_to(80, -6, SHOULDER + 6, 0, SHOULDER + 8, 40); c.line_to(128, 520); c.line_to(-128, 520); c.close_path()
    dol(c, u)
    # boyun
    c.rectangle(-26, -48, 52, 46); dol(c, K["ten"])
    elips(c, 0, -6, 30, 12); c.set_source_rgba(*koyu(K["ten"], 0.85)); c.fill()
    t = K["ust_tip"]
    if t == "gomlek":
        for sx in (-1, 1):
            c.move_to(0, -2); c.line_to(sx * 40, -14); c.line_to(sx * 32, 30); c.close_path(); dol(c, "#ffffff")
        for k in range(4):
            elips(c, 0, 50 + k * 55, 5, 5); c.set_source_rgba(*koyu(u, 0.6)); c.fill()
        c.move_to(0, 10); c.line_to(0, 300); c.set_source_rgba(*koyu(u, 0.75)); c.set_line_width(3); c.stroke()
    elif t == "elbise":
        c.move_to(-46, -6); c.curve_to(-30, 40, 30, 40, 46, -6); c.set_source_rgba(*koyu(u, 0.75)); c.set_line_width(4); c.stroke()
        c.move_to(-44, 0); c.curve_to(-30, 50, 30, 50, 44, 0); c.set_source_rgba(*hx("#e8b83a")); c.set_line_width(6); c.stroke()
        elips(c, 0, 48, 13, 13); dol(c, "#e8b83a", 3)
        elips(c, 0, 48, 6, 6); c.set_source_rgba(*hx("#c0392b")); c.fill()
        elips(c, 62, 90, 16, 16); dol(c, "#e8b83a", 3)
    elif t == "bluz":
        c.move_to(-40, -6); c.curve_to(-25, 34, 25, 34, 40, -6); c.close_path(); dol(c, K["ten"], 3)
        c.move_to(-40, -6); c.curve_to(-25, 34, 25, 34, 40, -6); c.set_source_rgba(*koyu(u, 0.7)); c.set_line_width(5); c.stroke()
    elif t == "kapsonlu":
        c.move_to(-80, -2); c.curve_to(-70, 40, 70, 40, 80, -2); c.set_source_rgba(*koyu(u, 0.8)); c.set_line_width(16); c.stroke()
        for sx in (-1, 1):
            c.move_to(sx * 22, 20); c.line_to(sx * 26, 120); c.set_source_rgba(*hx("#ffffff")); c.set_line_width(5); c.stroke()
        yuv(c, -70, 260, 140, 80, 20); c.set_source_rgba(*koyu(u, 0.85)); c.fill()
    elif t == "hirka":
        c.move_to(-36, -6); c.line_to(0, 70); c.line_to(36, -6); c.close_path(); dol(c, "#efe6d2", 3)
        for sx in (-1, 1):
            c.move_to(sx * 36, -6); c.line_to(sx * 6, 120); c.line_to(sx * 6, 520)
            c.set_source_rgba(*koyu(u, 0.7)); c.set_line_width(4); c.stroke()
        for k in range(4):
            elips(c, 14, 140 + k * 60, 7, 7); dol(c, "#d9c29a", 2)
    elif t == "takim":
        c.move_to(-36, -6); c.line_to(0, 80); c.line_to(36, -6); c.close_path(); dol(c, "#e8efe8", 3)
        c.move_to(0, 10); c.line_to(-12, 30); c.line_to(0, 110); c.line_to(12, 30); c.close_path(); dol(c, "#5a6a5e", 3)


def _sac_arka(c, K, t):
    s = K["sacstil"]; col = K["sac"]
    if s == "zeynep":
        c.move_to(-120, -170); c.curve_to(-150, -40, -150, 40, -120, 80); c.line_to(120, 80)
        c.curve_to(150, 40, 150, -40, 120, -170); c.close_path(); dol(c, col)
    elif s == "ece":
        sw = 6 * math.sin(t * 3)
        c.move_to(90, -230); c.curve_to(190 + sw, -220, 200 + sw, -60, 150 + sw, 20); c.curve_to(150, -60, 130, -160, 70, -200)
        c.close_path(); dol(c, col)
        elips(c, 100, -218, 20, 14); dol(c, "#e95f8f", 3)
    elif s == "gulten":
        elips(c, 0, -322, 56, 46); dol(c, col)
        c.move_to(-60, -330); c.curve_to(-30, -350, 30, -350, 60, -330); c.set_source_rgba(*koyu(col, 0.75)); c.set_line_width(3); c.stroke()
        c.move_to(-122, -180); c.curve_to(-165, -110, -160, -40, -128, -30); c.line_to(128, -30)
        c.curve_to(160, -40, 165, -110, 122, -180); c.close_path(); dol(c, col)
    elif s == "nermin":
        for (x, y, r) in ((-118, -150, 36), (118, -150, 36), (-112, -105, 30), (112, -105, 30)):
            elips(c, x, y, r, r); dol(c, col)


def _sac_on(c, K, t):
    s = K["sacstil"]; col = K["sac"]
    if s == "emre":
        c.move_to(-116, -150); c.curve_to(-125, -250, -40, -300, 20, -292); c.curve_to(90, -288, 128, -240, 116, -150)
        c.curve_to(100, -205, 60, -220, 10, -218); c.curve_to(-10, -235, -30, -238, -45, -235)
        c.curve_to(-60, -215, -95, -205, -116, -150); c.close_path(); dol(c, col)
        c.move_to(-20, -292); c.curve_to(-5, -320, 25, -318, 40, -300); c.set_source_rgba(*hx(col)); c.set_line_width(14); c.stroke()
        for sx in (-1, 1):
            c.rectangle(sx * 112 - 7, -170, 14, 38); c.set_source_rgba(*hx(col)); c.fill()
    elif s == "nermin":
        for k in range(11):
            a = math.pi * 1.02 + k * math.pi * 0.96 / 10
            x, y = 118 * math.cos(a), -200 + 95 * math.sin(a)
            elips(c, x, y, 40, 36); dol(c, col)
        c.move_to(-118, -205); c.curve_to(-80, -232, 80, -232, 118, -205); c.line_to(118, -260); c.line_to(-118, -260); c.close_path()
        c.set_source_rgba(*hx(col)); c.fill()
        for k in range(6):
            c.arc(-80 + k * 32, -262, 12, math.pi * 0.2, math.pi * 0.9); c.set_source_rgba(*koyu(col, 0.7)); c.set_line_width(3); c.stroke()
    elif s == "gulten":
        c.move_to(-126, -70); c.curve_to(-150, -330, 150, -330, 126, -70); c.curve_to(112, -140, 90, -200, 40, -222)
        c.curve_to(-20, -205, -90, -185, -126, -70); c.close_path(); dol(c, col)
        c.move_to(40, -222); c.curve_to(10, -260, -40, -282, -80, -270); c.set_source_rgba(*koyu(col, 0.75)); c.set_line_width(3); c.stroke()
    elif s == "zeynep":
        c.move_to(-122, -60); c.curve_to(-145, -345, 145, -345, 122, -60); c.curve_to(108, -120, 100, -190, 60, -222)
        c.curve_to(30, -236, 8, -232, 0, -226); c.curve_to(-8, -232, -30, -236, -60, -222)
        c.curve_to(-100, -190, -108, -120, -122, -60); c.close_path(); dol(c, col)
        c.arc(0, -150, 122, math.pi * 1.15, math.pi * 1.85); c.set_source_rgba(*hx("#e95f5f")); c.set_line_width(12); c.stroke()
    elif s == "ece":
        c.move_to(-118, -130); c.curve_to(-135, -335, 135, -335, 118, -130); c.line_to(100, -190); c.line_to(-100, -190); c.close_path()
        dol(c, col)
        c.move_to(-100, -192)
        for k in range(9):
            c.line_to(-100 + k * 25 + 12, -175 + (k % 2) * 6); c.line_to(-100 + (k + 1) * 25, -192)
        c.line_to(100, -230); c.line_to(-100, -230); c.close_path(); c.set_source_rgba(*hx(col)); c.fill()
    elif s == "riza":
        for sx in (-1, 1):
            c.move_to(sx * 108, -120); c.curve_to(sx * 135, -150, sx * 130, -205, sx * 90, -215)
            c.curve_to(sx * 108, -180, sx * 112, -150, sx * 100, -120); c.close_path(); dol(c, col)
        for k in range(3):
            c.move_to(-30 + k * 25, -278); c.curve_to(-20 + k * 25, -292, -5 + k * 25, -290, k * 25, -280)
            c.set_source_rgba(*OUT); c.set_line_width(2.5); c.stroke()


KAS = {   # (sol iç y, sol dış y), kaş yükseklikleri; sağ simetrik
    "sakin": (0, 0), "gulumse": (-2, 0), "saskin": (-18, -14), "endise": (-14, 4), "kizgin": (10, -8),
    "uzgun": (-16, 6), "bos": (4, 4), "sinsi": (8, -6), "panik": (-20, -6),
}


def _yuz(c, K, st, t):
    ifade = st.get("ifade", "sakin")
    bak = st.get("bak", (0.0, 0.0))
    kirp = st.get("kirp", False)
    # kulaklar + kafa
    if K["sacstil"] not in ("zeynep",):
        for sx in (-1, 1):
            elips(c, sx * 112, -150, 20, 26); dol(c, K["ten"])
    elips(c, 0, -160, 115, 122); dol(c, K["ten"])
    # yanaklar
    for sx in (-1, 1):
        elips(c, sx * 68, -112, 22, 13); c.set_source_rgba(0.95, 0.45, 0.45, K.get("yanak", 0.35 if K["kadin"] else 0.22)); c.fill()
    # gözler
    ey = -165
    yari = ifade == "bos"
    mutlu = ifade == "gulumse_kapali"
    for sx in (-1, 1):
        x = sx * 42
        if K.get("far"):
            elips(c, x, ey - 12, 30, 14); c.set_source_rgba(*hx(K["far"], 0.75)); c.fill()
        if kirp or mutlu:
            c.move_to(x - 22, ey + (2 if kirp else 6)); c.curve_to(x - 8, ey - (4 if kirp else 12), x + 8, ey - (4 if kirp else 12), x + 22, ey + (2 if kirp else 6))
            kont(c, 4.5)
        else:
            ry = 22 if ifade in ("saskin", "panik") else 19
            elips(c, x, ey, 25, ry); dol(c, "#ffffff", 3.5)
            px, py = x + bak[0] * 9, ey + bak[1] * 6
            c.save(); elips(c, x, ey, 25, ry); c.clip()
            elips(c, px, py, 13, 14); c.set_source_rgba(*hx(K["goz"])); c.fill()
            elips(c, px, py, 7, 7.5); c.set_source_rgb(0.06, 0.04, 0.04); c.fill()
            elips(c, px - 4, py - 5, 3.5, 3.5); c.set_source_rgb(1, 1, 1); c.fill()
            if yari:
                c.rectangle(x - 30, ey - 30, 60, 26); c.set_source_rgba(*hx(K["ten"])); c.fill()
                c.move_to(x - 25, ey - 4); c.line_to(x + 25, ey - 4); kont(c, 4)
            c.restore()
            if K["kadin"]:
                for k in range(3):
                    ax = x + sx * (12 + k * 7)
                    c.move_to(ax, ey - ry + 3 + k * 3); c.line_to(ax + sx * 8, ey - ry - 5 + k * 3); kont(c, 3)
        if ifade == "uzgun":
            elips(c, x + 8, ey + 16, 5, 7); c.set_source_rgba(0.6, 0.85, 1, 0.9); c.fill()
    # kaşlar
    ki, kd = KAS.get(ifade, (0, 0))
    for sx in (-1, 1):
        a_i, a_d = ki, kd
        if ifade == "sinsi" and sx == 1:
            a_i, a_d = -14, -10
        x0, x1 = sx * 20, sx * 68
        y0, y1 = -205 + a_i, -205 + a_d
        c.move_to(x0, y0); c.curve_to(x0 + sx * 15, y0 - 8, x1 - sx * 15, y1 - 8, x1, y1)
        c.set_source_rgba(*koyu(K["sac"], 0.7) if K["sacstil"] != "riza" else hx("#8a857e")); c.set_line_width(9); c.set_line_cap(1); c.stroke()
    # burun
    c.move_to(-6, -138); c.curve_to(-12, -120, 4, -116, 10, -122); kont(c, 3.5)
    if K.get("ben"):
        elips(c, 58, -108, 5, 5); c.set_source_rgb(0.25, 0.15, 0.12); c.fill()
    # ağız
    m = st.get("agiz", 0.0)
    my = -88
    if K.get("biyik"):
        c.move_to(-48, my - 14); c.curve_to(-30, my - 34, -5, my - 30, 0, my - 22); c.curve_to(5, my - 30, 30, my - 34, 48, my - 14)
        c.curve_to(30, my - 18, 10, my - 16, 0, my - 14); c.curve_to(-10, my - 16, -30, my - 18, -48, my - 14); c.close_path()
        dol(c, K["sac"] if K["sacstil"] != "emre" else "#3a4a3e", 3)
    if m < 0.12:
        sek = {"gulumse": 1, "gulumse_kapali": 1, "sinsi": 0.6, "uzgun": -0.7, "bos": 0.0, "saskin": 0.0, "endise": -0.3,
               "kizgin": -0.5, "panik": -0.4, "sakin": 0.3}.get(ifade, 0.3)
        if ifade in ("saskin", "panik"):
            elips(c, 0, my, 11, 14); dol(c, "#6b1f24", 3)
        elif ifade == "sinsi":
            c.move_to(-22, my + 2); c.curve_to(-5, my + 8, 15, my + 4, 28, my - 10); kont(c, 4.5)
        else:
            c.move_to(-26, my); c.curve_to(-10, my + 14 * sek, 10, my + 14 * sek, 26, my); kont(c, 4.5)
    else:
        w = 22 + 16 * m
        h_ = 6 + 26 * m
        sek = 6 if ifade in ("gulumse", "sinsi", "gulumse_kapali") else 0
        c.move_to(-w, my - 2); c.curve_to(-w * 0.6, my + h_ + sek, w * 0.6, my + h_ + sek, w, my - 2)
        c.curve_to(w * 0.5, my + 2, -w * 0.5, my + 2, -w, my - 2); c.close_path()
        dol(c, "#6b1f24", 3.5)
        c.save()
        c.move_to(-w, my - 2); c.curve_to(-w * 0.6, my + h_ + sek, w * 0.6, my + h_ + sek, w, my - 2)
        c.curve_to(w * 0.5, my + 2, -w * 0.5, my + 2, -w, my - 2); c.close_path(); c.clip()
        elips(c, 0, my + h_ + sek - 2, w * 0.55, h_ * 0.45); c.set_source_rgba(*hx("#e0707a")); c.fill()
        if m > 0.45:
            c.rectangle(-w, my - 4, 2 * w, 7); c.set_source_rgb(1, 1, 1); c.fill()
        c.restore()
    if K.get("gozluk"):
        for sx in (-1, 1):
            elips(c, sx * 42, -165, 34, 28); c.set_source_rgba(0.8, 0.9, 1, 0.12); c.fill_preserve(); kont(c, 4)
        c.move_to(-8, -168); c.line_to(8, -168); kont(c, 4)


def kisi(c, x, y, s, ad, st, t):
    """st: ifade, agiz (0..1), bak (x, y), kirp, eller {'sol': (x, y), 'sag': (x, y)} yerel, el_tip, bob."""
    K = KARAKTER[ad]
    c.save()
    bob = st.get("bob", 0.0)
    c.translate(x, y + bob); c.scale(s, s)
    c.save(); c.translate(0, st.get("bas_dy", 0)); c.rotate(math.radians(st.get("bas_aci", 0)))
    _sac_arka(c, K, t)
    c.restore()
    _govde(c, K)
    eller = st.get("eller", {})
    sol = eller.get("sol", (-128, 380)); sag = eller.get("sag", (128, 380))
    st["_el"] = {}
    st["_el"]["sol"] = _kol(c, K, -SHOULDER + 8, 34, sol[0], sol[1], 1, st.get("el_sol", "yumruk"))
    st["_el"]["sag"] = _kol(c, K, SHOULDER - 8, 34, sag[0], sag[1], -1, st.get("el_sag", "yumruk"))
    c.save(); c.translate(0, st.get("bas_dy", 0)); c.rotate(math.radians(st.get("bas_aci", 0)))
    _yuz(c, K, st, t)
    _sac_on(c, K, t)
    c.restore()
    if st.get("on_ciz"):
        st["on_ciz"](c)
    c.restore()


# ================================================================ efektler (yerel/dünya)
def ter(c, x, y, s=1.0, u=1.0):
    if s < 0.02:
        return
    c.save(); c.translate(x, y + 30 * u); c.scale(s, s)
    c.move_to(0, -26); c.curve_to(14, -6, 16, 10, 0, 14); c.curve_to(-16, 10, -14, -6, 0, -26); c.close_path()
    c.set_source_rgba(*hx("#9fd8ff")); c.fill_preserve(); kont(c, 3, (0.2, 0.45, 0.7)); c.restore()


def isaret(c, x, y, s, metin, col="#ffd23f"):
    if s < 0.02:
        return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(110)
    e = c.text_extents(metin)
    c.move_to(-e.width / 2 - e.x_bearing, e.height / 2); c.text_path(metin)
    c.set_source_rgb(*OUT); c.set_line_width(14); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*hx(col)); c.fill(); c.restore()


def kalp(c, x, y, s, a=1.0):
    if s < 0.02:
        return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(0, 18); c.curve_to(-40, -10, -22, -42, 0, -22); c.curve_to(22, -42, 40, -10, 0, 18); c.close_path()
    c.set_source_rgba(*hx("#ff5a7a", a)); c.fill_preserve(); c.set_source_rgba(0.4, 0.05, 0.1, a); c.set_line_width(3); c.stroke()
    c.restore()


def parilti(c, x, y, s, a=1.0):
    if s < 0.02:
        return
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(0, -30); c.curve_to(4, -4, 4, -4, 30, 0); c.curve_to(4, 4, 4, 4, 0, 30); c.curve_to(-4, 4, -4, 4, -30, 0)
    c.curve_to(-4, -4, -4, -4, 0, -30); c.close_path(); c.set_source_rgba(1, 1, 0.9, a); c.fill(); c.restore()


# ================================================================ render altyapısı
def yuzey():
    return cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)


def kamera(c, cx, cy, z):
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-cx, -cy)


def altyazi(c, metin, y=1300, renk="#ffffff", italik=False, a=1.0, boyut=52):
    if not metin or a <= 0:
        return
    c.save()
    c.select_font_face("DejaVu Sans", 1 if italik else 0, 1); c.set_font_size(boyut)
    satirlar = _sar(c, metin, 860)
    lh = boyut * 1.25
    gen = max(c.text_extents(s).x_advance for s in satirlar)
    top = y - lh * len(satirlar) / 2
    yuv(c, W / 2 - gen / 2 - 28, top - 16, gen + 56, lh * len(satirlar) + 26, 22)
    c.set_source_rgba(0, 0, 0, 0.55 * a); c.fill()
    for k, s in enumerate(satirlar):
        e = c.text_extents(s)
        c.move_to(W / 2 - e.x_advance / 2, top + lh * (k + 0.78)); c.text_path(s)
        c.set_source_rgba(0, 0, 0, a); c.set_line_width(7); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*hx(renk, a)); c.fill()
    c.restore()


def _sar(c, metin, maxw):
    kel = metin.split(); sat = []; cur = ""
    for k in kel:
        d = (cur + " " + k).strip()
        if c.text_extents(d).x_advance > maxw and cur:
            sat.append(cur); cur = k
        else:
            cur = d
    sat.append(cur)
    return sat


def filigran(c, metin="@tupludamat"):
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(30)
    c.move_to(60, 300); c.text_path(metin); c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(5); c.stroke_preserve()
    c.set_source_rgba(1, 1, 1, 0.85); c.fill(); c.restore()


def surf_np(s):
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    return a


def _parca(args):
    kare_fn, i0, i1, yol = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", yol],
                         stdin=subprocess.PIPE)
    for i in range(i0, i1):
        s = kare_fn(i / FPS)
        s.flush()
        p.stdin.write(bytes(surf_np(s)))
    p.stdin.close(); p.wait()
    return yol


def render(kare_fn, toplam, cikti, ses=None, is_say=8):
    n = int(round(toplam * FPS))
    os.makedirs(os.path.dirname(cikti) or ".", exist_ok=True)
    d = os.path.dirname(cikti) or "."
    k = (n + is_say - 1) // is_say
    isler = [(kare_fn, j * k, min(n, (j + 1) * k), os.path.join(d, f"_p{j:02d}.mp4")) for j in range(is_say) if j * k < n]
    with Pool(len(isler)) as pool:
        yollar = pool.map(_parca, isler)
    lst = os.path.join(d, "_liste.txt")
    open(lst, "w").write("".join(f"file '{os.path.basename(y)}'\n" for y in yollar))
    v = os.path.join(d, "_video.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", v], check=True)
    if ses:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", ses, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-shortest", cikti], check=True)
    else:
        os.replace(v, cikti)
    for y in yollar:
        os.remove(y)
    return cikti
