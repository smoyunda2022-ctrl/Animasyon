"""Bölüm 5 kapağı: 2160x3840. -> render/GECE_BEKCISI_B5_kapak.png"""
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "kapak"]
sys.path.insert(0, HERE)
import bolum as BB  # noqa: E402
from bolum import O, M, W, H, yuv  # noqa: E402

S = 2
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * S, H * S)
c = cairo.Context(surf)
c.scale(S, S)
T = BB.C["T03"][0] + 1.7

# alt: çukurdaki sırıtan Cemil; üst: taşta kazınmış "5. GECE"
BB.set_taklit_yakin(c, T, 3.0)
g = cairo.LinearGradient(0, 300, 0, 900)
g.add_color_stop_rgba(0, 0.01, 0.01, 0.02, 1); g.add_color_stop_rgba(1, 0.01, 0.01, 0.02, 0)
c.rectangle(0, 0, W, 900); c.set_source(g); c.fill()
# sağ altta küçük taş: 5. GECE
BB.kazi_tas(c, 9.0, 900, 1640, 0.38)
c.rectangle(0, 1690, W, 230); c.set_source_rgba(0, 0, 0, 0.55); c.fill()

surf.flush()
g = cairo.RadialGradient(540, 1150, 420, 540, 1150, 1300)
g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.75)
c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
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


g = cairo.RadialGradient(540, 330, 20, 540, 330, 520)
g.add_color_stop_rgba(0, 0.6, 0.0, 0.0, 0.35); g.add_color_stop_rgba(1, 0.6, 0, 0, 0)
c.rectangle(0, 50, W, 600); c.set_source(g); c.fill()
yazi("GECE BEKÇİSİ", 540, 215, 60, (0.95, 0.15, 0.1, 1), 10)
yazi("ÇUKURDAKİ", 540, 360, 140, (1, 1, 1, 1))
yazi("BENDİM.", 540, 520, 170, (0.9, 0.06, 0.05, 1))
yazi("Aynı yüz, aynı ses… ama nefesi çıkmıyor.", 540, 1745, 42, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1825)
yuv(c, -280, -48, 560, 88, 44); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 5 · KENDİ MEZARI", 540, 1840, 40, (1, 1, 1, 1), 6, 520)

out = os.path.join(HERE, "render", "GECE_BEKCISI_B5_kapak.png")
surf.write_to_png(out)
print(out)
