"""Bölüm 1 kapağı: 2160x3840 (4K dikey). -> render/GECE_BEKCISI_B1_kapak.png"""
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ortak as O  # noqa: E402
from ortak import M, W, H, hx, elips, yuv, kisi  # noqa: E402

S = 2
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * S, H * S)
c = cairo.Context(surf)
c.scale(S, S)
T = 0.7

# ---------------------------------------------------------------- dünya
O.gok(c, 0, 0, W, 1300, ufuk=1260)
O.ay(c, 820, 640, 120)
for x, h in ((40, 900), (170, 640), (330, 420), (700, 470), (900, 760), (1060, 980)):
    O.servi(c, x, 1260, h)
c.rectangle(0, 1250, W, H - 1250); c.set_source_rgb(*hx("#0b0f1e")[:3]); c.fill()
rng = np.random.default_rng(4)
for j in range(16):
    O.mezar_tasi(c, rng.uniform(-40, W + 40), 1270 + rng.uniform(0, 50), rng.uniform(0.35, 0.55), int(rng.integers(0, 4)), "#454c60")
O.sis(c, 1300, T, 0.45, 190)

# büyük mezar taşı (sağ)
c.save(); c.translate(790, 1600); c.scale(0.82, 0.82)
c.move_to(-280, 0); c.line_to(-280, -430); c.curve_to(-280, -640, 280, -640, 280, -430); c.line_to(280, 0); c.close_path()
M.dol(c, "#6b7389", 6)
c.select_font_face("DejaVu Serif", 0, 1)
for s_, fs, yy, col in (("CEMİL", 74, -390, (0.06, 0.06, 0.1, 0.95)), ("YILMAZ", 74, -300, (0.06, 0.06, 0.1, 0.95)),
                        ("1999 – 2026", 46, -200, (0.06, 0.06, 0.1, 0.95)), ("03:33", 96, -50, (0.85, 0.04, 0.03, 1))):
    c.set_font_size(fs); e = c.text_extents(s_)
    c.move_to(-e.x_advance / 2 + 2, yy + 2); c.set_source_rgba(1, 1, 1, 0.2); c.show_text(s_)
    c.move_to(-e.x_advance / 2, yy); c.set_source_rgba(*col); c.show_text(s_)
for dx, ln in ((-70, 80), (10, 120), (85, 60)):
    c.move_to(dx, -55); c.line_to(dx + 2, -55 + ln); c.set_source_rgba(0.6, 0.02, 0.02, 0.9); c.set_line_width(6); c.stroke()
c.restore()
O.toprak_yigini(c, 800, 1700, 620, 150)

# zil direği (sol arka)
c.save(); c.translate(150, 1420); c.scale(1.1, 1.1)
c.move_to(0, 0); c.line_to(0, -300); c.line_to(80, -300); M.kont(c, 8, (0.3, 0.27, 0.25))
c.save(); c.translate(80, -300); c.rotate(0.3)
c.move_to(-34, 95); c.curve_to(-30, 30, -18, 28, 0, 26); c.curve_to(18, 28, 30, 30, 34, 95); c.close_path(); M.dol(c, "#8f7330", 4)
c.restore(); c.restore()

# Cemil (sol ön, fener sağa – taşa doğru)
st = dict(ifade="panik", bak=(1.0, -0.2), agiz=0.0, eller={"sol": (-120, 380), "sag": (120, 300)})


def agiz(c):
    for sx in (-1, 1):
        c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
        c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
    elips(c, 0, -86, 34, 20); c.set_source_rgba(*hx(M.KARAKTER["cemil"]["ten"])); c.fill()
    elips(c, 0, -84, 15, 24); M.dol(c, "#4a1418", 3.5)


st["on_ciz"] = agiz
cx, cy, cs = 360, 1430, 1.75
kisi(c, cx, cy, cs, "cemil", st, T)
M.ter(c, cx - 175, cy - 560, 1.6)
hx_, hy_ = st["_el"]["sag"]
fx, fy = cx + hx_ * cs, cy + hy_ * cs
O.fener(c, fx, fy, -0.32, 1.3)

# ---------------------------------------------------------------- karanlık maske
ms = cairo.ImageSurface(cairo.FORMAT_A8, W * S, H * S); mc = cairo.Context(ms); mc.scale(S, S)
mc.set_source_rgba(0, 0, 0, 0.9); mc.paint(); mc.set_operator(cairo.OPERATOR_DEST_OUT)
for x, y, r, a in ((cx, cy - 280, 480, 0.95), (800, 1250, 420, 0.95), (820, 640, 420, 0.6)):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(0.6, 0, 0, 0, a * 0.6); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    mc.set_source(g); mc.paint()
mc.save(); mc.move_to(fx, fy); mc.arc(fx, fy, 900, -0.32 - 0.3, -0.32 + 0.3); mc.close_path(); mc.clip()
g = cairo.RadialGradient(fx, fy, 0, fx, fy, 900); g.add_color_stop_rgba(0, 0, 0, 0, 0.9); g.add_color_stop_rgba(1, 0, 0, 0, 0)
mc.set_source(g); mc.paint(); mc.restore()
c.save(); c.identity_matrix(); c.set_source_rgb(0.01, 0.015, 0.05); c.mask_surface(ms, 0, 0); c.restore()

O.koni_parla(c, fx, fy, -0.32, 0.3, 900, 0.16)
O.yuz_isik(c, cx, cy - 210, 420, 0.3)
O.nefes(c, cx + 20, cy - 86 * cs, 0.45, cs, 0.8)

# hayalet: taşın arkasından, Cemil'in omzunun üstünde
c.save(); c.rectangle(560, 0, W, 1700)
c.save(); c.translate(790, 1600); c.scale(0.82, 0.82)
c.move_to(-280, 0); c.line_to(-280, -430); c.curve_to(-280, -640, 280, -640, 280, -430); c.line_to(280, 0); c.close_path()
c.restore(); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.clip(); c.set_fill_rule(cairo.FILL_RULE_WINDING)
O.hayalet(c, 800, 1000, 0.82, 0.85, 0.0, 0.6)
c.restore()
# karanlıkta kırmızı gözler
O.parlayan_goz(c, 120, 1000, 0.9, 1.0, (1, 0.2, 0.15))

# renk: soğuk/soluk
surf.flush()
a = np.ndarray((H * S, W * S, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
f = a[:, :, :3].astype(np.float32)
lum = f[:, :, 0] * 0.114 + f[:, :, 1] * 0.587 + f[:, :, 2] * 0.299
f = f * 0.62 + lum[:, :, None] * 0.38
f[:, :, 0] *= 1.05; f[:, :, 2] *= 0.94
a[:, :, :3] = np.clip(f, 0, 255).astype(np.uint8)
surf.mark_dirty()

# vinyet + gren
g = cairo.RadialGradient(540, 1050, 420, 540, 1050, 1300)
g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.8)
c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
r = np.random.default_rng(9)
for _ in range(2200):
    c.rectangle(r.uniform(0, W), r.uniform(0, H), 1.2, 1.2); c.set_source_rgba(1, 1, 1, r.uniform(0.02, 0.08)); c.fill()


# ---------------------------------------------------------------- yazılar
def yazi(s_, x, y, fs, renk, kontur=14, maxw=980):
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(fs)
    e = c.text_extents(s_); k = min(1.0, maxw / e.x_advance)
    c.translate(x, y); c.scale(k, k)
    c.move_to(-e.x_advance / 2, 0); c.text_path(s_)
    c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(kontur); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*renk); c.fill(); c.restore()


# kırmızı parlama arkalığı
g = cairo.RadialGradient(540, 420, 20, 540, 420, 520)
g.add_color_stop_rgba(0, 0.6, 0.0, 0.0, 0.35); g.add_color_stop_rgba(1, 0.6, 0, 0, 0)
c.rectangle(0, 100, W, 700); c.set_source(g); c.fill()
yazi("GECE BEKÇİSİ", 540, 300, 64, (0.95, 0.15, 0.1, 1), 10)
c.move_to(330, 330); c.line_to(750, 330); c.set_source_rgba(0.95, 0.15, 0.1, 0.8); c.set_line_width(4); c.stroke()
yazi("KENDİ MEZAR", 540, 450, 128, (1, 1, 1, 1))
yazi("TAŞINI BULDU", 540, 590, 128, (1, 1, 1, 1))
yazi("Gece 03:00'te 4 kural…", 540, 680, 54, (1, 0.82, 0.25, 1), 9)

# bölüm rozeti
c.save(); c.translate(540, 1745)
yuv(c, -250, -58, 500, 104, 52); c.set_source_rgba(0.55, 0.02, 0.02, 0.95); c.fill_preserve()
c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(5); c.stroke()
c.restore()
yazi("BÖLÜM 1 · İLK GECE", 540, 1762, 48, (1, 1, 1, 1), 6, 440)

out = os.path.join(HERE, "render", "GECE_BEKCISI_B1_kapak.png")
surf.write_to_png(out)
print(out)
