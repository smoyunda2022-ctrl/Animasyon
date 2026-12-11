"""Bölüm 11 kapağı: 2160x3840. -> render/GECE_BEKCISI_B11_kapak.png
Banyo kapısının buzlu camında kırmızı gözlü bereli siluet; kapı altında toynaklar."""
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "kapak"]
sys.path.insert(0, HERE)
import bolum as BB  # noqa: E402
from bolum import O, W, H, yuv  # noqa: E402

S = 2
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * S, H * S)
c = cairo.Context(surf)
c.scale(S, S)
c.save(); c.translate(540, 1200); c.scale(1.12, 1.12); c.translate(-540, -1050)
t = 0.3
BB.fayans_duvar(c, -200, -200, W + 200, 1560)
BB.fayans_zemin(c, 1560)
BB.banyo_kapisi(c, t, 200, 330, 680, 1240, sil=1.0, goz=1.0, gol_toy=1.0)
for px in (200 + 680 * 0.35, 200 + 680 * 0.62):
    for sx in (-1, 1):
        bx = px + sx * 20
        yay = (bx - 540) * 1.6
        c.move_to(bx - 10, 1572); c.line_to(bx + 10, 1572); c.line_to(bx + 50 + yay, H + 100); c.line_to(bx - 50 + yay, H + 100)
        c.close_path(); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
BB.isik_kat(c, t, 540, 900, 1000, 0.8, ((540, 700, 420, 0.8),))
c.restore()
c.rectangle(0, 0, W, H); c.set_source_rgba(0.35, 0.0, 0.0, 0.12); c.fill()
g = cairo.RadialGradient(540, 1000, 380, 540, 1000, 1300)
g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.85)
c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
c.rectangle(0, 0, W, 560); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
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
yazi("ANNEM BANYOYA", 540, 290, 120, (1, 1, 1, 1))
yazi("KİLİTLENDİ.", 540, 440, 140, (0.9, 0.06, 0.05, 1))
yazi("Kapıda oğlumun sesi var. Ama o içeride.", 540, 1745, 44, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1825)
yuv(c, -280, -48, 560, 88, 44); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 11 · BANYO", 540, 1840, 40, (1, 1, 1, 1), 6, 520)
out = os.path.join(HERE, "render", "GECE_BEKCISI_B11_kapak.png")
surf.write_to_png(out)
print(out)
