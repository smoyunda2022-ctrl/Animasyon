"""Bölüm 7 kapağı: 2160x3840. -> render/GECE_BEKCISI_B7_kapak.png"""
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
T = BB.C["O01"][0] + 0.6
BB.ortu_yuz(c, 540, 1080, 1.75, T, 0.8, 0.6, acik=0.85)
O.karanlik(c, isiklar=[(540, 1000, 820, 0.92)], taban=0.88, renk=(0.0, 0.02, 0.01))
# köşede ayak etiketi
c.save(); c.translate(790, 1520); c.rotate(-0.16)
yuv(c, -200, -26, 400, 200, 12); M.dol(c, "#e1d6ab", 4)
c.select_font_face("DejaVu Sans Mono", 0, 1)
for s_, fs, yy, col in (("CEMİL YILMAZ", 40, 52, (0.1, 0.1, 0.12)), ("ÖLÜM: 03:33", 38, 118, (0.6, 0.05, 0.04))):
    c.set_font_size(fs); e = c.text_extents(s_); c.move_to(-e.x_advance / 2, yy); c.set_source_rgba(*col, 1); c.show_text(s_)
c.restore()
c.rectangle(0, 1690, W, 230); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
c.rectangle(0, 0, W, H); c.set_source_rgba(0.0, 0.12, 0.08, 0.18); c.fill()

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
yazi("YÜZÜNE", 540, 360, 150, (1, 1, 1, 1))
yazi("BAKMA.", 540, 520, 175, (0.9, 0.06, 0.05, 1))
yazi("Örtünün altındaki ceset nefes alıyordu.", 540, 1745, 42, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1825)
yuv(c, -280, -48, 560, 88, 44); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 7 · TENEŞİR", 540, 1840, 40, (1, 1, 1, 1), 6, 520)

out = os.path.join(HERE, "render", "GECE_BEKCISI_B7_kapak.png")
surf.write_to_png(out)
print(out)
