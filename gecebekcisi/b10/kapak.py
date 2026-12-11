"""Bölüm 10 kapağı: 2160x3840. -> render/GECE_BEKCISI_B10_kapak.png
Kapı gözünden: camına yüzünü dayamış sahte Cemil. Simsiyah gözler, kulaklara uzanan sırıtış,
cama yapışmış uzun tırnaklı eller, nefesi camı buğuluyor."""
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "kapak"]
sys.path.insert(0, HERE)
import bolum as BB  # noqa: E402
from bolum import O, W, H, yuv, elips, kont, ease  # noqa: E402

T = 0.3
S = 2
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * S, H * S)
c = cairo.Context(surf)
c.scale(S, S)


def sahte_yuz(c, x, y, s):
    """Camın hemen ardındaki yüz (balık gözü: yüz şişkin, alın geniş)."""
    ten = (0.72, 0.74, 0.72)
    c.save(); c.translate(x, y); c.scale(s, s)
    # boyun / kapşonlu omuz
    c.move_to(-420, 330); c.curve_to(-300, 250, 300, 250, 420, 330); c.line_to(500, 900); c.line_to(-500, 900); c.close_path()
    c.set_source_rgb(0.18, 0.22, 0.15); c.fill()
    # kulaklar
    for sx in (-1, 1):
        elips(c, sx * 250, 0, 40, 62); c.set_source_rgb(*[v * 0.85 for v in ten]); c.fill_preserve(); kont(c, 5, (0.1, 0.1, 0.1))
    # yüz (aşağı uzamış)
    c.save(); c.scale(1, 1.12)
    elips(c, 0, 10, 245, 270)
    g = cairo.RadialGradient(0, 40, 40, 0, 40, 300)
    g.add_color_stop_rgb(0, *ten); g.add_color_stop_rgb(1, 0.45, 0.5, 0.5)
    c.set_source(g); c.fill_preserve(); kont(c, 6, (0.08, 0.08, 0.08))
    c.restore()
    # damarlar
    rng = np.random.default_rng(4)
    for sx in (-1, 1):
        for k in range(3):
            x0, y0 = sx * (150 + 25 * k), -60 + 60 * k
            c.move_to(x0, y0)
            for j in range(4):
                x0 += sx * rng.uniform(8, 25); y0 += rng.uniform(15, 35)
                c.line_to(x0, y0)
            c.set_source_rgba(0.25, 0.3, 0.4, 0.45); c.set_line_width(3); c.stroke()
    # göz çukurları
    for sx in (-1, 1):
        gg = cairo.RadialGradient(sx * 95, -40, 10, sx * 95, -40, 130)
        gg.add_color_stop_rgba(0, 0.12, 0.02, 0.05, 0.85); gg.add_color_stop_rgba(1, 0.12, 0.02, 0.05, 0)
        c.arc(sx * 95, -40, 130, 0, 6.3); c.set_source(gg); c.fill()
    # gözler: simsiyah, kırmızı iğne ucu bebek
    for sx in (-1, 1):
        gx, gy = sx * 95, -40
        elips(c, gx, gy, 62, 48); c.set_source_rgb(0, 0, 0); c.fill()
        r = cairo.RadialGradient(gx + sx * 6, gy, 0, gx + sx * 6, gy, 70)
        r.add_color_stop_rgba(0, 1, 0.12, 0.05, 0.95); r.add_color_stop_rgba(0.2, 1, 0.1, 0.05, 0.4); r.add_color_stop_rgba(1, 1, 0, 0, 0)
        c.arc(gx + sx * 6, gy, 70, 0, 6.3); c.set_source(r); c.fill()
        elips(c, gx + sx * 6, gy, 8, 8); c.set_source_rgb(1, 0.35, 0.25); c.fill()
        # kanlı gözyaşı
        c.move_to(gx - 10, gy + 42); c.curve_to(gx - 16, gy + 110, gx + 4, gy + 140, gx - 6, gy + 210)
        c.set_source_rgba(0.35, 0.0, 0.02, 0.85); c.set_line_width(9); c.stroke()
    # kaşlar: içe çatık
    for sx in (-1, 1):
        c.move_to(sx * 40, -105); c.line_to(sx * 150, -135)
        c.set_source_rgb(0.08, 0.06, 0.05); c.set_line_width(16); c.set_line_cap(1); c.stroke()
    # burun: cama bastırılmış, yassı
    c.move_to(-6, -20); c.curve_to(-14, 20, -22, 50, -26, 70); c.set_source_rgba(0.2, 0.15, 0.15, 0.5); c.set_line_width(5); c.stroke()
    for sx in (-1, 1):  # çökük burun: iki karanlık yarık
        c.move_to(sx * 6, 78); c.curve_to(sx * 14, 60, sx * 26, 66, sx * 24, 84); c.close_path()
        c.set_source_rgb(0.08, 0.02, 0.03); c.fill()
    # kulaklara uzanan sırıtış
    gw, gy, ac = 225, 150, 95
    c.move_to(-gw, gy - 40); c.curve_to(-gw * 0.5, gy + ac, gw * 0.5, gy + ac, gw, gy - 40)
    c.curve_to(gw * 0.5, gy + ac * 0.3, -gw * 0.5, gy + ac * 0.3, -gw, gy - 40); c.close_path()
    c.set_source_rgb(0.1, 0.0, 0.02); c.fill_preserve(); kont(c, 5, (0.05, 0, 0))
    n = 18
    for i in range(n):  # üst dişler
        px = -gw * 0.86 + i * (1.72 * gw / (n - 1))
        yy = gy + ac * 0.3 - 30 * (abs(px) / gw) ** 2 + 4
        c.move_to(px - 9, yy - 4); c.line_to(px + 9, yy - 4); c.line_to(px, yy + 30 - 10 * abs(px) / gw); c.close_path()
        c.set_source_rgb(0.9, 0.86, 0.72); c.fill()
    for i in range(n - 2):  # alt dişler
        px = -gw * 0.75 + i * (1.5 * gw / (n - 3))
        yy = gy + ac * 0.72 - 30 * (abs(px) / gw) ** 2
        c.move_to(px - 8, yy + 4); c.line_to(px + 8, yy + 4); c.line_to(px, yy - 24); c.close_path()
        c.set_source_rgb(0.85, 0.8, 0.66); c.fill()
    for sx in (-1, 1):  # yırtılmış yanak çizgileri
        c.move_to(sx * gw, gy - 40); c.curve_to(sx * (gw + 20), gy - 80, sx * (gw + 15), gy - 120, sx * (gw - 5), gy - 160)
        c.set_source_rgba(0.35, 0.02, 0.05, 0.8); c.set_line_width(6); c.stroke()
    # saç perçemi + kırmızı bere (karla)
    c.move_to(-235, -150); c.curve_to(-200, -230, 200, -230, 235, -150); c.curve_to(120, -185, -120, -185, -235, -150)
    c.set_source_rgb(0.05, 0.04, 0.03); c.fill()
    c.move_to(-255, -175); c.curve_to(-275, -470, 275, -470, 255, -175); c.close_path()
    c.set_source_rgb(0.42, 0.1, 0.14); c.fill_preserve(); kont(c, 6, (0.05, 0.02, 0.02))
    for k in range(9):
        xx = -200 + k * 50
        c.move_to(xx * 0.85, -400 + abs(k - 4) * 12); c.line_to(xx * 1.02, -210)
        c.set_source_rgba(0.2, 0.03, 0.06, 0.7); c.set_line_width(6); c.stroke()
    yuv(c, -265, -225, 530, 70, 30); c.set_source_rgb(0.32, 0.07, 0.1); c.fill_preserve(); kont(c, 5, (0.05, 0.02, 0.02))
    elips(c, 0, -440, 48, 38); c.set_source_rgb(0.32, 0.07, 0.1); c.fill()
    for dx, dy, rx in ((-150, -330, 50), (60, -380, 60), (180, -270, 40), (-40, -440, 30)):
        elips(c, dx, dy, rx, rx * 0.4); c.set_source_rgba(0.95, 0.97, 1, 0.9); c.fill()
    c.restore()


def cam_el(c, x, y, s, aci, sx):
    """Cama bastırılmış avuç: soluk, parmak uçları beyazlamış, uzun kara tırnaklar."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s * sx, s)
    elips(c, 0, 0, 80, 95); c.set_source_rgb(0.62, 0.64, 0.62); c.fill_preserve(); kont(c, 5, (0.08, 0.08, 0.08))
    for k, (fx, ln) in enumerate(((-62, 150), (-25, 185), (15, 190), (52, 165))):
        c.save(); c.translate(fx, -60); c.rotate(-0.12 + k * 0.08)
        yuv(c, -17, -ln, 34, ln, 16); c.set_source_rgb(0.62, 0.64, 0.62); c.fill_preserve(); kont(c, 5, (0.08, 0.08, 0.08))
        elips(c, 0, -ln + 22, 14, 18); c.set_source_rgba(0.85, 0.86, 0.85, 0.9); c.fill()  # bastırılmış uç
        c.move_to(-11, -ln + 6); c.line_to(0, -ln - 55); c.line_to(11, -ln + 6); c.close_path()
        c.set_source_rgb(0.06, 0.04, 0.04); c.fill()
        c.restore()
    c.move_to(80, 20); c.curve_to(140, -10, 160, -60, 150, -110)  # başparmak
    c.set_source_rgb(0.62, 0.64, 0.62); c.set_line_width(34); c.set_line_cap(1); c.stroke()
    c.restore()


def sahne(cc):
    # sahanlık: titrek, kırmızımsı ampul
    g = cairo.LinearGradient(0, 400, 0, 1600)
    g.add_color_stop_rgb(0, 0.22, 0.2, 0.14); g.add_color_stop_rgb(1, 0.05, 0.05, 0.04)
    cc.rectangle(0, 0, W, H); cc.set_source(g); cc.fill()
    O.isik_parla(cc, 790, 560, 420, (1, 0.75, 0.45), 0.35)
    BB.B9.kar(cc, T, 0, W, 30, 17, 180, 6, 0.6, -260)
    sahte_yuz(cc, 540, 1060, 1.12)
    cam_el(cc, 150, 1180, 1.05, -0.35, 1)
    cam_el(cc, 930, 1180, 1.05, 0.35, -1)
    for of in (0.0, 0.5):  # nefes: buhar (ağzın altından cama yayılır)
        O.nefes(cc, 470, 1420, T + of, 2.6, 1.1, 1.05)


BB.gozetleme(c, T, sahne, 540, 1000, 540, bugu=0.45)
# kırmızı ton + koyu köşeler
c.rectangle(0, 0, W, H); c.set_source_rgba(0.35, 0.0, 0.0, 0.12); c.fill()
g = cairo.RadialGradient(540, 1050, 420, 540, 1050, 1300)
g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.8)
c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
c.rectangle(0, 1690, W, 230); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
r = np.random.default_rng(9)
for _ in range(2200):
    c.rectangle(r.uniform(0, W), r.uniform(0, H), 1.2, 1.2); c.set_source_rgba(1, 1, 1, r.uniform(0.02, 0.08)); c.fill()


def yazi(s_, x, y, fs, renk, kontur=14, maxw=980):
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(fs)
    e = c.text_extents(s_); k = min(1.0, maxw / e.x_advance)
    c.translate(x, y); c.scale(k, k)
    c.move_to(-e.x_advance / 2, 0); c.text_path(s_)
    c.set_source_rgba(0, 0, 0, 0.92); c.set_line_width(kontur); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*renk); c.fill(); c.restore()


g = cairo.RadialGradient(540, 260, 20, 540, 260, 520)
g.add_color_stop_rgba(0, 0.6, 0.0, 0.0, 0.35); g.add_color_stop_rgba(1, 0.6, 0, 0, 0)
c.rectangle(0, 0, W, 460); c.set_source(g); c.fill()
yazi("GECE BEKÇİSİ", 540, 120, 56, (0.95, 0.15, 0.1, 1), 10)
yazi("KAPIDA OĞLUM VAR.", 540, 240, 110, (1, 1, 1, 1))
yazi("OĞLUM TELEFONDA.", 540, 380, 120, (0.9, 0.06, 0.05, 1))
yazi("Nefes alıyor. Kapıyı çalıyor. Ama oğlum mezarlıkta.", 540, 1745, 42, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1825)
yuv(c, -280, -48, 560, 88, 44); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 10 · TUZ", 540, 1840, 40, (1, 1, 1, 1), 6, 520)

out = os.path.join(HERE, "render", "GECE_BEKCISI_B10_kapak.png")
surf.write_to_png(out)
print(out)
