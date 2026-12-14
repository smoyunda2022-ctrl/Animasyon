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
M.KARAKTER["yeniceri"] = dict(ten="#d49d78", sac="#2b1e16", sacstil="bork", ust="#a51f28", ust_tip="toren",
                              goz="#3a2618", kadin=False, biyik=True, biyik_renk="#2b1e16", yanak=0.15)
M.KARAKTER["pasa"] = dict(ten="#dcab8a", sac="#9a948c", sacstil="kavuk", ust="#8e1f2b", ust_tip="pasa_kaftan",
                          goz="#3a2a20", kadin=False, biyik=True, biyik_renk="#b8b2aa", uzun_sakal="#c9c3bb", yanak=0.2)

_govde_eski = M._govde


def _govde(c, K):
    t = K.get("ust_tip")
    if t not in ("esofman", "kaftan", "dolama", "pasa_kaftan", "toren"):
        return _govde_eski(c, K)
    S_ = M.SHOULDER
    u = K["ust"]
    alt = 160 if t == "toren" else 128
    c.move_to(-S_ - 8, 40); c.curve_to(-S_ - 6, 0, -80, -6, -45, -8); c.line_to(45, -8)
    c.curve_to(80, -6, S_ + 6, 0, S_ + 8, 40); c.line_to(alt, 520); c.line_to(-alt, 520); c.close_path()
    dol(c, u)
    if t == "toren":                                     # tören kaftanı: kırmızı brokar, altın sırma, geniş etek
        c.save()
        c.move_to(-S_ - 8, 40); c.curve_to(-S_ - 6, 0, -80, -6, -45, -8); c.line_to(45, -8)
        c.curve_to(80, -6, S_ + 6, 0, S_ + 8, 40); c.line_to(alt, 520); c.line_to(-alt, 520); c.close_path(); c.clip()
        for y in range(20, 540, 46):                                                         # brokar deseni (koyu kırmızı + altın)
            for x in range(-170, 180, 46):
                ox = 23 if (y // 46) % 2 else 0
                cx, cy = x + ox, y
                c.move_to(cx, cy - 14); c.curve_to(cx + 14, cy - 6, cx + 14, cy + 6, cx, cy + 14)
                c.curve_to(cx - 14, cy + 6, cx - 14, cy - 6, cx, cy - 14); c.close_path()
                c.set_source_rgba(*koyu(u, 0.72)[:3], 0.8); c.fill()
                elips(c, cx, cy, 4, 4); c.set_source_rgba(0.93, 0.74, 0.3, 0.8); c.fill()
        c.restore()
        c.move_to(-40, -10); c.curve_to(-30, 20, 30, 20, 40, -10); c.set_source_rgb(*hx("#e8b83a")[:3]); c.set_line_width(10); c.stroke()  # yaka sırması
        c.move_to(0, 14); c.line_to(0, 520); c.set_source_rgb(*hx("#e8b83a")[:3]); c.set_line_width(9); c.stroke()     # ön sırma
        for k in range(7):
            elips(c, 0, 40 + k * 30, 7, 7); dol(c, "#f2cf63", 2)                           # düğmeler
            for sx in (-1, 1):
                c.move_to(sx * 6, 40 + k * 30); c.line_to(sx * 28, 40 + k * 30)
                c.set_source_rgb(*hx("#e8b83a")[:3]); c.set_line_width(4); c.stroke()      # kaytan
        c.rectangle(-132, 262, 264, 40); dol(c, "#7d141b", 4)                              # kemer
        c.rectangle(-132, 270, 264, 6); c.set_source_rgb(*hx("#e8b83a")[:3]); c.fill()
        c.rectangle(-132, 288, 264, 6); c.set_source_rgb(*hx("#e8b83a")[:3]); c.fill()
        yuv(c, -24, 260, 48, 44, 8); dol(c, "#e8b83a", 3); elips(c, 0, 282, 9, 9); dol(c, "#c9302c", 2)
        for sx in (-1, 1):                                                                   # etek kıvrımları
            for k in range(3):
                c.move_to(sx * (30 + k * 38), 310); c.line_to(sx * (34 + k * 46), 520)
                c.set_source_rgba(*koyu(u, 0.55)[:3], 0.7); c.set_line_width(4); c.stroke()
        c.move_to(-alt, 506); c.line_to(alt, 506); c.set_source_rgb(*hx("#e8b83a")[:3]); c.set_line_width(10); c.stroke()  # etek sırması
    elif t == "esofman":                                   # fermuarlı eşofman ceketi, omuzdan inen beyaz şeritler
        c.move_to(-32, -6); c.curve_to(-20, 18, 20, 18, 32, -6); c.set_source_rgb(1, 1, 1); c.set_line_width(8); c.stroke()
        c.move_to(0, 12); c.line_to(0, 520); c.set_source_rgba(*koyu(u, 0.6)); c.set_line_width(4); c.stroke()
        yuv(c, -6, 40, 12, 26, 4); c.set_source_rgb(0.85, 0.85, 0.9); c.fill()
        for sx in (-1, 1):
            for k in (0, 1):
                c.move_to(sx * (S_ - 4 - 12 * k), 30); c.line_to(sx * (120 - 12 * k), 520)
                c.set_source_rgb(1, 1, 1); c.set_line_width(6); c.stroke()
    elif t == "dolama":                                  # yeniçeri dolaması: etekleri kuşağa sıkıştırılmış, yatağan
        c.move_to(-34, -6); c.line_to(0, 70); c.line_to(34, -6); c.close_path(); dol(c, "#b8282a", 3)   # kırmızı iç entari
        c.move_to(-34, -6); c.curve_to(-10, 120, 30, 200, 60, 250); c.set_source_rgba(*koyu(u, 0.6)); c.set_line_width(5); c.stroke()
        for k in range(6):
            elips(c, 20 + k * 7, 40 + k * 34, 5, 5); dol(c, "#e8c050", 2)                   # düğmeler
        c.rectangle(-128, 240, 256, 70); dol(c, "#e9dcc0", 4)                               # kuşak (beyaz-krem)
        for k in range(4):
            c.move_to(-128, 252 + k * 16); c.line_to(128, 252 + k * 16)
            c.set_source_rgba(0.75, 0.2, 0.15, 0.55); c.set_line_width(4); c.stroke()
        for sx in (-1, 1):                                                                   # kuşağa sıkıştırılmış etek uçları
            c.move_to(sx * 128, 310); c.curve_to(sx * 90, 380, sx * 60, 420, sx * 20, 520); c.line_to(sx * 128, 520); c.close_path()
            dol(c, koyu(u, 0.8), 3)
            c.move_to(sx * 112, 250); c.line_to(sx * 150, 330); c.line_to(sx * 96, 300); c.close_path(); dol(c, u, 3)
        c.save(); c.translate(-40, 270); c.rotate(-0.5)                                     # yatağan kabzası
        yuv(c, -10, -70, 20, 80, 8); dol(c, "#f1ead8", 3)
        elips(c, -10, -74, 14, 10); dol(c, "#f1ead8", 3)
        elips(c, 10, -74, 14, 10); dol(c, "#f1ead8", 3)
        c.rectangle(-16, 6, 32, 14); dol(c, "#e8b83a", 3)
        c.restore()
    elif t == "pasa_kaftan":                             # paşa: sırmalı brokar kaftan, kürk yaka
        c.save()
        c.move_to(-S_ - 8, 40); c.curve_to(-S_ - 6, 0, -80, -6, -45, -8); c.line_to(45, -8)
        c.curve_to(80, -6, S_ + 6, 0, S_ + 8, 40); c.line_to(128, 520); c.line_to(-128, 520); c.close_path(); c.clip()
        for y in range(30, 520, 70):                                                         # çintemani benzeri altın desen
            for x in range(-120, 140, 70):
                ox = 35 if (y // 70) % 2 else 0
                for dx in (-10, 10):
                    elips(c, x + ox + dx, y, 7, 7); c.set_source_rgba(0.95, 0.78, 0.3, 0.75); c.fill()
                elips(c, x + ox, y + 14, 7, 7); c.set_source_rgba(0.95, 0.78, 0.3, 0.75); c.fill()
        c.restore()
        c.move_to(-30, -6); c.line_to(0, 60); c.line_to(30, -6); c.close_path(); dol(c, "#f3e7c4", 3)     # iç entari
        for sx in (-1, 1):                                                                   # kürk yaka iki yanda
            c.move_to(sx * 40, -10); c.curve_to(sx * 90, -10, sx * 100, 40, sx * 70, 120); c.line_to(sx * 52, 520)
            c.line_to(sx * 8, 520); c.line_to(sx * 14, 70); c.close_path(); dol(c, "#7a5532", 3)
            for k in range(12):
                c.move_to(sx * (30 + (k % 3) * 12), 20 + k * 40); c.line_to(sx * (36 + (k % 3) * 12), 34 + k * 40)
                c.set_source_rgba(0.35, 0.22, 0.12, 0.6); c.set_line_width(3); c.stroke()
        c.rectangle(-60, 270, 120, 36); dol(c, "#e8b83a", 3)                                 # altın kemer
        elips(c, 0, 288, 18, 14); dol(c, "#2f9a5a", 3)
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
    if K["sacstil"] == "bork":                           # börkün altından yüzün iki yanına inen beyaz örtü
        c.move_to(-116, -250); c.curve_to(-150, -180, -170, -60, -160, 40); c.line_to(160, 40)
        c.curve_to(170, -60, 150, -180, 116, -250); c.close_path(); dol(c, "#f4efe4")
        for sx in (-1, 1):
            for k in range(3):
                c.move_to(sx * (120 + k * 10), -230); c.curve_to(sx * (136 + k * 10), -140, sx * (146 + k * 6), -60, sx * (140 + k * 6), 30)
                c.set_source_rgba(0.72, 0.68, 0.6, 0.6); c.set_line_width(3); c.stroke()
        return
    if K["sacstil"] == "kavuk":
        return
    if K.get("kapuson"):                                 # arkaya düşmüş kapüşon
        c.move_to(-150, 30); c.curve_to(-170, -60, -120, -70, -60, -40); c.line_to(60, -40)
        c.curve_to(120, -70, 170, -60, 150, 30); c.close_path(); dol(c, koyu(K["ust"], 0.85))
    if K["sacstil"] == "burak":
        return
    _sac_arka_eski(c, K, t)


def _sac_on(c, K, t):
    if K["sacstil"] == "bork":                           # tören börkü: sivri, altın-bronz, dikey yivli, beyaz tüy
        c.move_to(-30, -470); c.curve_to(-60, -560, -20, -640, 10, -660); c.curve_to(30, -620, 60, -560, 30, -470)
        c.close_path(); dol(c, "#fbf8f2", 3)                                                # tüy
        for k in range(5):
            c.move_to(0, -480); c.curve_to(-30 + k * 15, -540, -20 + k * 12, -600, -6 + k * 8, -640)
            c.set_source_rgba(0.75, 0.72, 0.66, 0.6); c.set_line_width(2.5); c.stroke()
        c.move_to(-108, -205); c.curve_to(-104, -300, -70, -400, -18, -480); c.line_to(18, -480)
        c.curve_to(70, -400, 104, -300, 108, -205); c.curve_to(40, -228, -40, -228, -108, -205); c.close_path()
        dol(c, "#c9953a")
        for k in range(-4, 5):                                                               # dikey yivler
            c.move_to(k * 22, -222); c.curve_to(k * 18, -320, k * 8, -420, k * 2, -476)
            c.set_source_rgba(0.55, 0.36, 0.12, 0.75); c.set_line_width(3.5); c.stroke()
        c.move_to(-104, -300); c.curve_to(-40, -320, 40, -320, 104, -300)
        c.set_source_rgba(0.98, 0.85, 0.45, 0.8); c.set_line_width(5); c.stroke()
        c.move_to(-110, -204); c.curve_to(-40, -232, 40, -232, 110, -204); c.curve_to(114, -224, 112, -238, 108, -246)
        c.curve_to(40, -266, -40, -266, -108, -246); c.curve_to(-114, -236, -114, -220, -110, -204); c.close_path()
        dol(c, "#e8b83a")                                                                    # alt bant
        elips(c, 0, -240, 12, 10); dol(c, "#c9302c", 2)
        elips(c, 0, -482, 14, 10); dol(c, "#e8b83a", 3)
        return
    if K["sacstil"] == "kavuk":                          # paşa kavuğu: katmanlı beyaz sarık, kırmızı tepe
        c.move_to(-118, -190); c.curve_to(-150, -260, -130, -420, -60, -440); c.line_to(60, -440)
        c.curve_to(130, -420, 150, -260, 118, -190); c.curve_to(40, -214, -40, -214, -118, -190); c.close_path()
        dol(c, "#fbf8f1")
        for k in range(6):                                                                   # sarık katları (çapraz)
            y0 = -210 - k * 38
            c.move_to(-128 + k * 6, y0); c.curve_to(-40, y0 - 30, 60, y0 - 10, 128 - k * 6, y0 - 34)
            c.set_source_rgba(0.72, 0.68, 0.6, 0.7); c.set_line_width(4); c.stroke()
        c.move_to(-58, -440); c.curve_to(-50, -500, 50, -500, 58, -440); c.close_path(); dol(c, "#a8202c")
        elips(c, 70, -330, 14, 18); dol(c, "#2f9a5a", 3)                                    # zümrüt
        c.move_to(70, -348); c.curve_to(90, -420, 120, -440, 140, -470); c.set_source_rgb(0.15, 0.12, 0.1); c.set_line_width(6); c.stroke()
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

_yuz_iki = M._yuz


def _yuz3(c, K, st, t):
    if K.get("uzun_sakal"):                              # paşa: göğse inen uzun sakal (yüzün altından)
        col = K["uzun_sakal"]
        c.move_to(-104, -110); c.curve_to(-100, -20, -60, 60, 0, 110); c.curve_to(60, 60, 100, -20, 104, -110)
        c.curve_to(70, -60, 30, -58, 0, -58); c.curve_to(-30, -58, -70, -60, -104, -110); c.close_path()
        dol(c, col)
    _yuz_iki(c, K, st, t)
    if K.get("uzun_sakal"):
        col = K["uzun_sakal"]
        c.save(); elips(c, 0, -160, 116, 123); c.clip()
        c.move_to(-118, -140); c.curve_to(-112, -60, -60, -30, 0, -30); c.curve_to(60, -30, 112, -60, 118, -140)
        c.curve_to(100, -100, 70, -96, 40, -100); c.curve_to(20, -82, -20, -82, -40, -100)
        c.curve_to(-70, -96, -100, -100, -118, -140); c.close_path()
        c.new_sub_path(); elips(c, 0, -74, 40, 22); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.set_source_rgb(*hx(col)[:3]); c.fill()
        c.restore()
        for k in range(5):
            c.move_to(-50 + k * 25, -40); c.curve_to(-46 + k * 24, 0, -30 + k * 16, 40, -10 + k * 6, 80)
            c.set_source_rgba(0.6, 0.57, 0.52, 0.6); c.set_line_width(3); c.stroke()


M._yuz = _yuz3
