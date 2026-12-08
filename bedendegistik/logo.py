"""Beden Değiştik – profil logosu: gelin + kaynana, ortada değişim okları, altın bant."""
import math, os, sys
import cairo
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tupludamat"))
import motor as M
from motor import hx

S = 1080
sur = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(sur)
# arka plan: sol pembe / sağ mor, çapraz ayrım
c.rectangle(0, 0, S, S); c.set_source_rgba(*hx("#ff8fb8")); c.fill()
c.move_to(620, 0); c.line_to(S, 0); c.line_to(S, S); c.line_to(460, S); c.close_path(); c.set_source_rgba(*hx("#8e5ad8")); c.fill()
for k in range(28):
    a = k * math.pi / 14
    c.move_to(540, 500); c.line_to(540 + 900 * math.cos(a), 500 + 900 * math.sin(a))
    c.line_to(540 + 900 * math.cos(a + 0.11), 500 + 900 * math.sin(a + 0.11)); c.close_path()
    c.set_source_rgba(1, 1, 1, 0.12); c.fill()
c.translate(540, 560); c.scale(0.8, 0.8); c.translate(-540, -560)
# iki karakter (büst)
for ad, x, ifade, bak in (("zeynep", 330, "saskin", (1, 0)), ("nermin", 760, "panik", (-1, 0))):
    st = dict(ifade=ifade, bak=bak, agiz=0.7, eller={"sol": (-150, 420), "sag": (150, 420)})
    M.kisi(c, x, 610, 1.55, ad, st, 0.0)
# değişim okları (ortada)
c.save(); c.translate(545, 470)
for k in (0, 1):
    c.save(); c.rotate(k * math.pi)
    c.arc(0, 0, 95, math.radians(200), math.radians(330))
    c.set_source_rgb(0.12, 0.06, 0.15); c.set_line_width(40); c.set_line_cap(1); c.stroke_preserve()
    c.set_source_rgba(*hx("#ffe066")); c.set_line_width(24); c.stroke()
    a = math.radians(330); x, y = 95 * math.cos(a), 95 * math.sin(a)
    c.save(); c.translate(x, y); c.rotate(a + math.pi / 2)
    c.move_to(-38, -12); c.line_to(38, -12); c.line_to(0, 40); c.close_path()
    c.set_source_rgba(*hx("#ffe066")); c.fill_preserve(); c.set_source_rgb(0.12, 0.06, 0.15); c.set_line_width(9); c.set_line_join(1); c.stroke()
    c.restore(); c.restore()
c.restore()
for (x, y, s) in ((150, 170, 1.6), (930, 210, 1.3), (880, 640, 1.0), (190, 620, 1.1), (560, 170, 1.0)):
    M.parilti(c, x, y, s, 0.95)
# alt bant
M.yuv(c, 90, 840, 900, 170, 50); M.dol(c, "#e0386f", 12)
c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(112)
t = "BEDEN DEĞİŞTİK"; e = c.text_extents(t)
sc = min(1, 820 / e.width)
c.save(); c.translate(540, 925); c.scale(sc, sc)
c.move_to(-e.width / 2 - e.x_bearing, -e.height / 2 - e.y_bearing); c.text_path(t)
c.set_source_rgb(0.15, 0.05, 0.12); c.set_line_width(16); c.set_line_join(1); c.stroke_preserve()
c.set_source_rgba(*hx("#ffe066")); c.fill(); c.restore()
sur.write_to_png(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png"))
print("ok")
