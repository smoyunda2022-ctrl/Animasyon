"""Beden Değiştik B1 kapak: 2x çözünürlükte çizilir, 1080x1920'ye yumuşak küçültülür."""
import math, os, sys
import cairo
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bolum as B
import motor as M
from motor import hx, yuv, dol, kisi

K = 2
sur = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1080 * K, 1920 * K); c = cairo.Context(sur); c.scale(K, K)
W, H = 1080, 1920
# zemin: pembe / mor çapraz, ışınlar
for yan, col, pts in ((-1, "#ff7fb0", [(0, 0), (640, 0), (440, H), (0, H)]), (1, "#7d4ad0", [(640, 0), (W, 0), (W, H), (440, H)])):
    c.save(); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path(); c.clip()
    g = cairo.RadialGradient(540, 980, 80, 540, 980, 1200)
    g.add_color_stop_rgb(0, *hx("#ffd0e2" if yan < 0 else "#b28cff")[:3]); g.add_color_stop_rgb(1, *hx(col)[:3])
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for j in range(36):
        a = j * math.pi / 18
        c.move_to(540, 980); c.line_to(540 + 2000 * math.cos(a), 980 + 2000 * math.sin(a))
        c.line_to(540 + 2000 * math.cos(a + 0.08), 980 + 2000 * math.sin(a + 0.08)); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.13); c.fill()
    c.restore()
# karakterler: solda Zeynep bedeni (içinde Nermin), sağda Nermin bedeni (içinde Zeynep)
for x, ad, ifade, bak, eller, el in (
        (290, "zeynep", "kizgin", (1, 0), {"sol": (-150, 420), "sag": (210, 20)}, {"el_sag": "acik"}),
        (800, "nermin", "saskin", (-1, 0), {"sol": (-125, -95), "sag": (125, -95)}, {"el_sol": "acik", "el_sag": "acik"})):
    st = dict(ifade=ifade, bak=bak, agiz=(0.0 if ad == "nermin" else 0.35), eller=eller, **el)
    c.save()
    c.translate(x + 8, 1185 + 14); c.scale(1, 1)
    c.restore()
    kisi(c, x, 1190, 1.45, ad, st, 0.0)
# ter + şaşkınlık
M.ter(c, 990, 840, 1.8, 0.2); M.ter(c, 610, 830, 1.5, 0.6)
# rozetler
B.etiket(c, 290, 665, "nermin", 1.0, 1.25)
B.etiket(c, 800, 665, "zeynep", 1.0, 1.25)
# ortada değişim okları
c.save(); c.translate(545, 950)
for kk in (0, 1):
    c.save(); c.rotate(kk * math.pi + 0.3)
    c.new_path(); c.arc(0, 0, 92, math.radians(200), math.radians(330))
    c.set_source_rgb(0.1, 0.04, 0.12); c.set_line_width(44); c.set_line_cap(1); c.stroke_preserve()
    c.set_source_rgba(*hx("#ffe066")); c.set_line_width(26); c.stroke()
    a = math.radians(330); c.save(); c.translate(92 * math.cos(a), 92 * math.sin(a)); c.rotate(a + math.pi / 2)
    c.move_to(-40, -12); c.line_to(40, -12); c.line_to(0, 42); c.close_path()
    c.set_source_rgba(*hx("#ffe066")); c.fill_preserve(); c.set_source_rgb(0.1, 0.04, 0.12); c.set_line_width(10); c.set_line_join(1); c.stroke()
    c.restore(); c.restore()
c.restore()
for (x, y, s) in ((110, 760, 1.6), (980, 820, 1.3), (520, 1180, 1.1), (90, 1380, 1.0), (1000, 1420, 1.2)):
    M.parilti(c, x, y, s, 1.0)


def yazi(metin, y, boyut, renk, golge="#1a0614", maxw=1000, eg=0.0):
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(boyut)
    e = c.text_extents(metin); k = min(1.0, maxw / e.x_advance)
    c.translate(540, y); c.rotate(eg); c.scale(k, k)
    c.move_to(-e.x_advance / 2 + 8, 10); c.text_path(metin); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
    c.move_to(-e.x_advance / 2, 0); c.text_path(metin)
    c.set_source_rgba(*hx(golge)); c.set_line_width(boyut * 0.2); c.set_line_join(1); c.stroke_preserve()
    g = cairo.LinearGradient(0, -boyut, 0, 0)
    r = hx(renk)
    g.add_color_stop_rgb(0, min(1, r[0] + 0.15), min(1, r[1] + 0.15), min(1, r[2] + 0.15)); g.add_color_stop_rgb(1, *r[:3])
    c.set_source(g); c.fill(); c.restore()


# başlık bloğu (ızgara kırpmasına uygun: 300–560)
yuv(c, 50, 290, 980, 290, 46); c.set_source_rgba(0.1, 0.03, 0.1, 0.55); c.fill()
yazi("GELİN İLE KAYNANA", 395, 92, "#ffffff", eg=-0.02)
yazi("BEDEN DEĞİŞTİ!", 530, 132, "#ffe066", eg=-0.02)
# alt bant
yuv(c, 300, 1470, 480, 110, 55); dol(c, "#e0386f", 8)
yazi("BÖLÜM 1", 1550, 70, "#ffffff", maxw=420)
sur.write_to_png("/tmp/claude-0/s/196095082963/scratchpad/kapak_2x.png")
Image.open("/tmp/claude-0/s/196095082963/scratchpad/kapak_2x.png").convert("RGB").resize((1080, 1920), Image.LANCZOS).save(
    os.path.join(HERE, "render", "BEDEN_DEGISTIK_B1_kapak.png"), optimize=True)
print("ok")
