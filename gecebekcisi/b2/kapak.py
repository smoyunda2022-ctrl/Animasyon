"""Bölüm 2 kapağı: 2160x3840. -> render/GECE_BEKCISI_B2_kapak.png"""
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "kapak"]
sys.path.insert(0, HERE)
import bolum as BB  # noqa: E402
from bolum import O, M, B, W, H, hx, elips, yuv, kisi  # noqa: E402

S = 2
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * S, H * S)
c = cairo.Context(surf)
c.scale(S, S)
T = 3.3

B.kulube_ic(c, T)
BB.kapi(c, 260, 420, 560, 1500, 0)
# sürgü
yuv(c, 640, 1060, 200, 70, 10); M.dol(c, "#5a5048", 4)
yuv(c, 660, 1078, 160, 34, 8); M.dol(c, "#8a8076", 3)
# Cemil sırtı kapıda, telefon kulağında
st = BB.st_cemil(T, "panik", bak=(-0.9, 0.1), eller={"sol": (-175, 200), "sag": (105, -110)}, kirp=False)
cx, cy, cs = 540, 1330, 1.9
kisi(c, cx, cy, cs, "cemil", st, T)
M.ter(c, cx - 200, cy - 560, 1.6)
hx_, hy_ = st["_el"]["sag"]
px, py = cx + hx_ * cs + 10, cy + hy_ * cs - 40
BB.telefon_ciz(c, px, py, 0.5, T, "ariyor")
B.lamba(c, 930, 1600, 1.0, T)

# karanlık
ms = cairo.ImageSurface(cairo.FORMAT_A8, W * S, H * S); mc = cairo.Context(ms); mc.scale(S, S)
mc.set_source_rgba(0, 0, 0, 0.88); mc.paint(); mc.set_operator(cairo.OPERATOR_DEST_OUT)
for x, y, r, a in ((cx, cy - 250, 620, 0.95), (930, 1600, 600, 0.9), (px, py - 60, 300, 0.9)):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(0.6, 0, 0, 0, a * 0.6); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    mc.set_source(g); mc.paint()
c.save(); c.identity_matrix(); c.set_source_rgb(0.03, 0.015, 0.0); c.mask_surface(ms, 0, 0); c.restore()
O.isik_parla(c, 930, 1640, 650, (1, 0.72, 0.38), 0.28)
O.isik_parla(c, px, py - 60, 260, (0.6, 0.9, 1), 0.35)

# kapı altından ay ışığı ve iki ayağın gölgesi
c.rectangle(260, 1905, 560, 15); c.set_source_rgba(0.6, 0.7, 1, 0.6); c.fill()
for x0 in (430, 560):
    c.rectangle(x0, 1905, 80, 15); c.set_source_rgba(0, 0, 0, 0.95); c.fill()
# kapının penceresinden (üst) bakan gözler
yuv(c, 420, 470, 240, 150, 12); c.set_source_rgb(0.05, 0.07, 0.14); c.fill_preserve(); M.kont(c, 10, (0.1, 0.06, 0.04))
O.parlayan_goz(c, 540, 545, 1.0, 1.0, (1, 0.95, 0.75))

# renk + vinyet + gren
surf.flush()
a = np.ndarray((H * S, W * S, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
f = a[:, :, :3].astype(np.float32)
lum = f[:, :, 0] * 0.114 + f[:, :, 1] * 0.587 + f[:, :, 2] * 0.299
f = f * 0.72 + lum[:, :, None] * 0.28
a[:, :, :3] = np.clip(f, 0, 255).astype(np.uint8)
surf.mark_dirty()
g = cairo.RadialGradient(540, 1100, 420, 540, 1100, 1300)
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
yazi("KAPIYI", 540, 350, 150, (1, 1, 1, 1))
yazi("AÇMA.", 540, 500, 170, (0.9, 0.06, 0.05, 1))
yazi("Hayri Dayı 3 gündür hastanede…", 540, 1690, 50, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1775)
yuv(c, -260, -52, 520, 96, 48); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 2 · KAPIYI AÇMA", 540, 1791, 44, (1, 1, 1, 1), 6, 470)

out = os.path.join(HERE, "render", "GECE_BEKCISI_B2_kapak.png")
surf.write_to_png(out)
print(out)
