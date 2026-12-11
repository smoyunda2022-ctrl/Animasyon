"""Bölüm 13 kapağı: 2160x3840. -> render/GECE_BEKCISI_B13_kapak.png
Yukarıdan çukur: kırık tabut kapağından o şey çenesi açık bakıyor; tahta aralarından kırmızı ışık."""
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "kapak"]
sys.path.insert(0, HERE)
import bolum as BB  # noqa: E402
from bolum import O, W, H, yuv, elips  # noqa: E402

S = 2
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * S, H * S)
c = cairo.Context(surf)
c.scale(S, S)
t = 0.4
BB.toprak_duvar(c, -100, -100, W + 100, H + 100, 0.9)
BB.tabut_kapak(c, 540, 1150, 900, 1400, t, catlak=1.0, civi=1.0, kirmizi=1.0)
# kırık delik: içinden yaratık
c.save()
c.move_to(250, 760); c.line_to(420, 700); c.line_to(560, 760); c.line_to(700, 690); c.line_to(840, 770)
c.line_to(860, 1500); c.line_to(700, 1560); c.line_to(540, 1490); c.line_to(380, 1570); c.line_to(230, 1500); c.close_path()
c.set_source_rgb(0.02, 0.0, 0.0); c.fill_preserve(); c.clip()
O.isik_parla(c, 540, 1150, 600, (1, 0.1, 0.04), 0.4)
BB.tabut_yaratik(c, 545, 1020, 0.9, 0.85, t)
c.restore()
for (x0, y0, x1, y1) in ((250, 760, 420, 700), (420, 700, 560, 760), (560, 760, 700, 690), (700, 690, 840, 770),
                         (230, 1500, 380, 1570), (380, 1570, 540, 1490), (540, 1490, 700, 1560), (700, 1560, 860, 1500)):
    c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgb(0.55, 0.4, 0.26); c.set_line_width(14); c.stroke()
O.cam_el(c, 150, 1330, 1.05, -0.6, 1)
O.cam_el(c, 930, 1330, 1.05, 0.6, -1)
c.rectangle(0, 0, W, H); c.set_source_rgba(0.35, 0.0, 0.0, 0.1); c.fill()
g = cairo.RadialGradient(540, 1120, 420, 540, 1120, 1300)
g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.85)
c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
c.rectangle(0, 0, W, 560); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
c.rectangle(0, 1690, W, 230); c.set_source_rgba(0, 0, 0, 0.65); c.fill()
r = np.random.default_rng(9)
for _ in range(2200):
    c.rectangle(r.uniform(0, W), r.uniform(0, H), 1.2, 1.2); c.set_source_rgba(1, 1, 1, r.uniform(0.02, 0.08)); c.fill()


def yazi(s_, x, y, fs, renk, kontur=14, maxw=1000):
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(fs)
    e = c.text_extents(s_); k = min(1.0, maxw / e.x_advance)
    c.translate(x, y); c.scale(k, k)
    c.move_to(-e.x_advance / 2, 0); c.text_path(s_)
    c.set_source_rgba(0, 0, 0, 0.92); c.set_line_width(kontur); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*renk); c.fill(); c.restore()


yazi("GECE BEKÇİSİ", 540, 140, 56, (0.95, 0.15, 0.1, 1), 10)
yazi("TABUTTAN", 540, 290, 130, (1, 1, 1, 1))
yazi("USTAMIN SESİ GELDİ.", 540, 440, 110, (0.9, 0.06, 0.05, 1))
yazi("Lambadan da. Hangisi gerçek?", 540, 1745, 46, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1825)
yuv(c, -300, -48, 600, 88, 44); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 13 · TABUT", 540, 1840, 40, (1, 1, 1, 1), 6, 560)
out = os.path.join(HERE, "render", "GECE_BEKCISI_B13_kapak.png")
surf.write_to_png(out)
print(out)
