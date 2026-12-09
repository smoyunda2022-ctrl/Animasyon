"""Bölüm 4 kapağı: 2160x3840. -> render/GECE_BEKCISI_B4_kapak.png"""
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "kapak"]
sys.path.insert(0, HERE)
import bolum as BB  # noqa: E402
from bolum import O, M, B, W, H, yuv  # noqa: E402

S = 2
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * S, H * S)
c = cairo.Context(surf)
c.scale(S, S)
T = 8.0

B.kulube_ic(c, T)
x0, y0, w, h = 90, 560, 900, 1260
c.save(); c.rectangle(x0, y0, w, h); c.clip()
g = cairo.LinearGradient(0, y0, 0, y0 + h)
g.add_color_stop_rgb(0, 0.08, 0.1, 0.2); g.add_color_stop_rgb(1, 0.03, 0.04, 0.08)
c.rectangle(x0, y0, w, h); c.set_source(g); c.fill()
O.servi(c, 200, 1300, 600, renk="#060814"); O.servi(c, 900, 1350, 700, renk="#060814")
# ağlıyor ama baş fazla yana yatmış, gözler kararmaya başlamış
avuc = BB.kiz_ciz(c, 540, 1060, 2.0, T, aci=-22, kara=0.55, aglama=1.0, a_konus=0.0)
c.restore()
BB.cam_ustu(c, T, x0, y0, w, h, avuc)
BB.pencere_cerceve(c, x0, y0, w, h)
O.karanlik(c, isiklar=[(540, 1080, 820, 0.9), (540, 1500, 600, 0.6)], taban=0.8, renk=(0.02, 0.02, 0.04))
O.isik_parla(c, 540, 1100, 650, (1, 0.78, 0.5), 0.16)

surf.flush()
a = np.ndarray((H * S, W * S, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
f = a[:, :, :3].astype(np.float32)
lum = f[:, :, 0] * 0.114 + f[:, :, 1] * 0.587 + f[:, :, 2] * 0.299
f = f * 0.75 + lum[:, :, None] * 0.25
a[:, :, :3] = np.clip(f, 0, 255).astype(np.uint8)
surf.mark_dirty()
g = cairo.RadialGradient(540, 1150, 420, 540, 1150, 1300)
g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.8)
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
yazi("PENCEREYİ", 540, 360, 140, (1, 1, 1, 1))
yazi("AÇMA.", 540, 520, 170, (0.9, 0.06, 0.05, 1))
yazi("Ağlıyor… ama ayak izleri çocuk değil.", 540, 1690, 46, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1775)
yuv(c, -300, -52, 600, 96, 48); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 4 · PENCEREDEKİ ÇOCUK", 540, 1791, 40, (1, 1, 1, 1), 6, 550)

out = os.path.join(HERE, "render", "GECE_BEKCISI_B4_kapak.png")
surf.write_to_png(out)
print(out)
