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


sahte_yuz = O.sahte_yuz
cam_el = O.cam_el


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
