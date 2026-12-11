"""Bölüm 12 kapağı: 2160x3840. -> render/GECE_BEKCISI_B12_kapak.png
Şafakta taze mezar; topraktan Hayri'nin beresi ve bıyığıyla o şey çıkıyor. Arkada "HAYRİ DOĞAN" tahtası."""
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
t = 0.3
BB.safak(c, t, ufuk=1000)
BB.B9.kar_arka(c, t)
BB.tahta_isaret(c, 860, 1000, 0.82)
O.sahte_yuz(c, 420, 1080, 0.95, bere=BB.HAYRI_BERE, biyik=True, kar=False)
O.cam_el(c, 110, 1360, 1.15, -0.5, 1)
O.cam_el(c, 850, 1390, 1.15, 0.5, -1)
# öndeki taze toprak yüzü belinden keser
c.move_to(-60, 1470); c.curve_to(250, 1360, 760, 1360, 1140, 1480); c.line_to(1140, H + 50); c.line_to(-60, H + 50)
c.close_path(); c.set_source_rgb(0.2, 0.15, 0.11); c.fill()
r = np.random.default_rng(3)
for _ in range(60):
    elips(c, r.uniform(0, W), r.uniform(1420, 1900), r.uniform(8, 26), r.uniform(6, 15)); c.set_source_rgb(0.3, 0.22, 0.15); c.fill()
for k in range(4):
    x0, y0 = 300 + k * 160, 1440
    c.move_to(x0, y0)
    for j in range(5):
        x0 += r.uniform(-30, 30); y0 += r.uniform(20, 45); c.line_to(x0, y0)
    c.set_source_rgba(1, 0.15, 0.05, 0.9); c.set_line_width(6); c.stroke()
O.isik_parla(c, 540, 1460, 600, (1, 0.12, 0.05), 0.35)
BB.B9.kar_on(c, t)
c.rectangle(0, 0, W, H); c.set_source_rgba(0.35, 0.0, 0.0, 0.1); c.fill()
g = cairo.RadialGradient(540, 1150, 420, 540, 1150, 1300)
g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.85)
c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
c.rectangle(0, 0, W, 560); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
c.rectangle(0, 1690, W, 230); c.set_source_rgba(0, 0, 0, 0.65); c.fill()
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
yazi("BU MEZAR", 540, 290, 130, (1, 1, 1, 1))
yazi("DÜN YOKTU.", 540, 440, 140, (0.9, 0.06, 0.05, 1))
yazi("Tahtadaki isim: ustamın adı.", 540, 1745, 46, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1825)
yuv(c, -300, -48, 600, 88, 44); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 12 · TAZE TOPRAK", 540, 1840, 40, (1, 1, 1, 1), 6, 560)
out = os.path.join(HERE, "render", "GECE_BEKCISI_B12_kapak.png")
surf.write_to_png(out)
print(out)
