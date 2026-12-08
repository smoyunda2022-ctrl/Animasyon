"""Profil fotoğrafı: fener ışığında Cemil, arkasında selviler, ay ve karanlıkta iki göz. -> profil.png (1080x1080)"""
import math
import os

import cairo
from PIL import Image

import ortak as O
from ortak import hx, elips, kisi

S = 2
N = 1080 * S
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N)
c = cairo.Context(surf)
c.scale(S, S)

# gök + ay
O.gok(c, 0, 0, 1080, 1080, ufuk=900)
O.ay(c, 250, 250, 105)
# selviler ve taşlar
for x, h in ((90, 620), (200, 480), (930, 560), (1030, 700)):
    O.servi(c, x, 900, h)
for x, s, tip in ((150, 0.9, 1), (300, 0.75, 0), (820, 0.8, 2), (960, 0.95, 1)):
    O.mezar_tasi(c, x, 960, s, tip, "#3f465a")
c.rectangle(0, 940, 1080, 140); c.set_source_rgb(*hx("#0d1122")[:3]); c.fill()
O.sis(c, 900, 1.0, 0.45, 160)

# karanlıkta parlayan gözler (sol arka)
O.parlayan_goz(c, 870, 590, 1.15, 0.95, (1, 0.25, 0.2))

# Cemil
st = dict(ifade="endise", bak=(1.0, 0.1), agiz=0.16, eller={"sol": (-120, 380), "sag": (10, 120)})
kisi(c, 520, 740, 1.45, "cemil", st, 0.4)
O.M.ter(c, 520 - 150, 740 - 330, 1.2)

# karanlık katman (yalnızca ay ve yüz aydınlık)
ms = cairo.ImageSurface(cairo.FORMAT_A8, N, N); mc = cairo.Context(ms); mc.scale(S, S)
mc.set_source_rgba(0, 0, 0, 0.7); mc.paint(); mc.set_operator(cairo.OPERATOR_DEST_OUT)
for x, y, r, a in ((520, 560, 360, 0.95), (250, 250, 300, 0.6)):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(0.6, 0, 0, 0, a * 0.6); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    mc.set_source(g); mc.paint()
c.save(); c.identity_matrix(); c.set_source_rgb(0.01, 0.015, 0.05); c.mask_surface(ms, 0, 0); c.restore()

# fener altından vuran sıcak ışık + gözler tekrar (karanlığın üstünde parlasın)
O.yuz_isik(c, 520, 640, 300, 0.38)
O.parlayan_goz(c, 870, 590, 1.15, 1.0, (1, 0.25, 0.2))
# elde fener (sağ el, ışık yukarı-yana değil: kameraya doğru parlıyor)
hx_, hy_ = st["_el"]["sag"]
fx, fy = 520 + hx_ * 1.45, 740 + hy_ * 1.45
O.fener(c, fx, fy, -math.pi / 2.2, 1.3)
O.isik_parla(c, fx + 8, fy - 75, 150, (1, 0.95, 0.7), 0.6)

# ince vinyet (daire kırpmada kenarlar koyu)
g = cairo.RadialGradient(540, 540, 330, 540, 540, 760)
g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.75)
c.rectangle(0, 0, 1080, 1080); c.set_source(g); c.fill()

tmp = os.path.join(O.HERE, "_profil2x.png")
surf.write_to_png(tmp)
Image.open(tmp).resize((1080, 1080), Image.LANCZOS).save(os.path.join(O.HERE, "profil.png"))
os.remove(tmp)
print("profil.png")
