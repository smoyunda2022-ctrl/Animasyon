"""Bölüm 3 kapağı: 2160x3840. -> render/GECE_BEKCISI_B3_kapak.png"""
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "kapak"]
sys.path.insert(0, HERE)
import bolum as BB  # noqa: E402
from bolum import O, M, B, W, H, yuv, kisi  # noqa: E402

S = 2
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * S, H * S)
c = cairo.Context(surf)
c.scale(S, S)
T = 3.3

B.kulube_ic(c, T)
BB.gece_disari(c, 200, 560, 680, 1360, T, (700, 760))
# kapıdaki Hayri: tam boy, yüzünde yanlış bir gülümseme, ayaklarında toynak
x, y, s = 540, 800, 0.78
st = BB.st_hayri(T, ("H08",), "sakin", bak=(0, 0.1), eller={"sol": (-130, 380), "sag": (70, -30)}, el_sag="acik", kirp=False)
st["on_ciz"] = BB.yaratik_yuz(0.45)
M.elips(c, x, y + 1000 * s, 190, 28); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
BB.bacak(c, x, y, s, toynak=0.0)
# ay ışığında parlayan yarık toynaklar
for sx in (-1, 1):
    lx, ly = x + sx * 67 * s, y + 945 * s
    for k in (-1, 1):
        cx = lx + k * 21
        c.move_to(cx - 22, ly); c.curve_to(cx - 8, ly - 5, cx + 8, ly - 5, cx + 22, ly)
        c.curve_to(cx + 20, ly + 28, cx + 13 + k * 8, ly + 46, cx + k * 12, ly + 60)
        c.curve_to(cx - 13 + k * 8, ly + 50, cx - 23, ly + 28, cx - 22, ly); c.close_path()
        c.set_source_rgb(0.05, 0.05, 0.06); c.fill_preserve()
        c.set_source_rgba(0.8, 0.86, 1, 0.9); c.set_line_width(3); c.stroke()
    for j in range(12):
        xx = lx - 44 + j * 8
        c.move_to(xx, ly - 22); c.line_to(xx + (j % 3 - 1) * 5, ly + 6); c.set_source_rgb(0.3, 0.26, 0.22); c.set_line_width(4); c.stroke()
kisi(c, x, y, s, "hayri", st, T)
hx_, hy_ = st["_el"]["sag"]
BB.anahtar(c, x + hx_ * s + 18, y + hy_ * s - 36, 1.0, -0.5)
BB.kapi_kanadi(c, 200, 560, 680, 1360, 0.88)
BB.kapi_cerceve(c, 200, 560, 680, 1360)
c.rectangle(180, 1905, 720, 30); M.dol(c, "#4a3220", 4)
B.lamba(c, 980, 1560, 1.0, T)

# karanlık maske
ms = cairo.ImageSurface(cairo.FORMAT_A8, W * S, H * S); mc = cairo.Context(ms); mc.scale(S, S)
mc.set_source_rgba(0, 0, 0, 0.86); mc.paint(); mc.set_operator(cairo.OPERATOR_DEST_OUT)
for xx, yy, r, a in ((540, 1050, 700, 0.9), (700, 760, 260, 0.95), (540, 1590, 380, 0.97), (980, 1560, 450, 0.85)):
    g = cairo.RadialGradient(xx, yy, 0, xx, yy, r)
    g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(0.6, 0, 0, 0, a * 0.6); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    mc.set_source(g); mc.paint()
c.save(); c.identity_matrix(); c.set_source_rgb(0.01, 0.012, 0.03); c.mask_surface(ms, 0, 0); c.restore()
O.isik_parla(c, 980, 1600, 500, (1, 0.72, 0.38), 0.22)
O.isik_parla(c, 540, 1600, 260, (0.6, 0.7, 1), 0.25)

# renk + vinyet + gren
surf.flush()
a = np.ndarray((H * S, W * S, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
f = a[:, :, :3].astype(np.float32)
lum = f[:, :, 0] * 0.114 + f[:, :, 1] * 0.587 + f[:, :, 2] * 0.299
f = f * 0.72 + lum[:, :, None] * 0.28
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
yazi("\"GEL\"", 540, 360, 160, (1, 1, 1, 1))
yazi("DEME.", 540, 520, 170, (0.9, 0.06, 0.05, 1))
yazi("Kapıdaki Hayri değil… ayaklarına bak.", 540, 1690, 48, (1, 0.82, 0.25, 1), 9)
c.save(); c.translate(540, 1775)
yuv(c, -260, -52, 520, 96, 48); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 3 · KARAKORŞAK", 540, 1791, 44, (1, 1, 1, 1), 6, 470)

out = os.path.join(HERE, "render", "GECE_BEKCISI_B3_kapak.png")
surf.write_to_png(out)
print(out)
