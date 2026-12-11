"""1. bölüm Reels kapağı — yüksek çözünürlük (2160x3840), katmanlı tasarım.
Izgarada görünen orta 4:5 / 3:4 alanı içinde başlık + iki karakter."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "b1"))
import numpy as np
import cairo
from PIL import Image, ImageFilter
import bolum as B
M, O = B.M, B.O
hx, elips, yuv = M.hx, M.elips, M.yuv
K = 2                                    # çözünürlük çarpanı
W, H = 1080, 1920


def yuzey():
    return cairo.ImageSurface(cairo.FORMAT_ARGB32, W * K, H * K)


def pil(s):
    a = np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1)).copy()
    return Image.fromarray(a[..., [2, 1, 0, 3]], "RGBA")


def cairo_of(im):
    a = np.array(im.convert("RGBA"))[..., [2, 1, 0, 3]].copy()
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, im.width, im.height)
    np.ndarray((im.height, im.width, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))[:] = a
    s.mark_dirty(); return s


def arka_plan():
    s = yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.save(); c.translate(-260, 0); c.scale(1.0, 1.0); B._salon(c); c.restore()
    im = pil(s).filter(ImageFilter.GaussianBlur(18 * K))
    s = cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    # sıcak renk düzenlemesi + merkezde ışık patlaması
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#ff6a3d", 0.38)); c.fill()
    g = cairo.RadialGradient(540, 1020, 40, 540, 1020, 900)
    g.add_color_stop_rgba(0, 1, 0.93, 0.6, 0.95); g.add_color_stop_rgba(0.45, 1, 0.75, 0.35, 0.45); g.add_color_stop_rgba(1, 1, 0.5, 0.3, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(28):                     # ışık huzmeleri
        a = k * 2 * math.pi / 28
        c.move_to(540, 1020); c.arc(540, 1020, 2200, a, a + 0.07); c.close_path()
        c.set_source_rgba(1, 1, 0.9, 0.10); c.fill()
    vin = cairo.RadialGradient(540, 1000, 500, 540, 1000, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.12, 0.02, 0.05, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


def karakterler():
    s = yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict(kirp=False, bob=0, agiz=0.0, **k)  # noqa: E731
    M.kisi(c, 300, 1330, 1.38, "nazife", st(ifade="panik", bak=(0.7, -0.1), bugu=0.9, oval=True, ofke=0.5,
                                           eller={"sol": (-200, -170), "sag": (200, -170)}, el_sol="acik", el_sag="acik"), 0.5)
    M.kisi(c, 800, 1315, 1.38, "lina", st(ifade="bos", bak=(-0.7, 0), eller={"sol": (-235, -10), "sag": (128, 380)},
                                         el_sol="acik"), 0.5)
    # sprey şişesi
    bx, by = 800 - 1.38 * 235, 1315 - 1.38 * 10
    c.save(); c.translate(bx - 6, by - 50); c.rotate(-0.28); c.scale(1.5, 1.5)
    yuv(c, -30, -16, 60, 120, 14); c.set_source_rgba(*hx("#eef8ff")); c.fill_preserve(); c.set_source_rgb(0.1, 0.07, 0.1); c.set_line_width(5); c.stroke()
    c.rectangle(-30, 24, 60, 44); c.set_source_rgba(*hx("#2b8fd9")); c.fill()
    c.set_source_rgb(1, 1, 1); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(15); c.move_to(-24, 52); c.show_text("%99,9")
    yuv(c, -14, -50, 28, 36, 6); c.set_source_rgba(*hx("#ffffff")); c.fill_preserve(); c.set_source_rgb(0.1, 0.07, 0.1); c.set_line_width(5); c.stroke()
    c.move_to(-14, -42); c.line_to(-38, -42); c.set_line_width(10); c.stroke()
    c.restore()
    return s


def sprey_bulutu(c):
    rng = np.random.default_rng(4)
    x0, y0 = 800 - 1.38 * 235 - 60, 1215
    x1, y1 = 330, 1105
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.85); g.add_color_stop_rgba(1, 0.85, 0.95, 1, 0.15)
    c.move_to(x0, y0 - 10); c.line_to(x1, y1 - 110); c.line_to(x1, y1 + 110); c.line_to(x0, y0 + 10); c.close_path()
    c.set_source(g); c.fill()
    for k in range(14):
        cx = x1 + rng.normal(0, 70); cy = y1 + rng.normal(0, 60); r = 50 + rng.random() * 90
        rg = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
        rg.add_color_stop_rgba(0, 1, 1, 1, 0.55); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.arc(cx, cy, r, 0, 2 * math.pi); c.set_source(rg); c.fill()
    for k in range(90):
        f = rng.random(); x = x0 + (x1 - x0) * f; y = y0 + (y1 - y0) * f + rng.normal(0, 40 * f)
        elips(c, x, y, 2 + 4 * rng.random(), 2 + 4 * rng.random()); c.set_source_rgba(0.9, 0.97, 1, 0.9); c.fill()


def golge(s, dx=0, dy=26, blur=16, a=0.28):
    im = pil(s); al = im.split()[3].filter(ImageFilter.GaussianBlur(blur * K))
    sh = Image.new("RGBA", im.size, (40, 5, 15, 0)); sh.putalpha(al.point(lambda v: int(v * a)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (dx * K, dy * K))
    return cairo_of(out)


def logo(c):
    """ROBOT GELİN: kalın kontur + kabartma gölge + degrade dolgu."""
    c.select_font_face("DejaVu Sans", 0, 1)
    for metin, y, boy, ust, alt in (("ROBOT", 500, 176, "#ffffff", "#bfe9ff"), ("GELİN", 668, 176, "#fff3a6", "#ffc531")):
        c.set_font_size(boy); e = c.text_extents(metin); x = 540 - e.x_advance / 2
        for d in range(16, 0, -2):                 # 3B kabartma
            c.move_to(x + d * 0.5, y + d); c.text_path(metin)
            c.set_source_rgba(*hx("#7a0f22")); c.fill()
        c.move_to(x, y); c.text_path(metin)
        c.set_source_rgba(*hx("#2a0610")); c.set_line_width(30); c.set_line_join(1); c.stroke_preserve()
        g = cairo.LinearGradient(0, y - boy * 0.75, 0, y)
        g.add_color_stop_rgba(0, *hx(ust)); g.add_color_stop_rgba(1, *hx(alt))
        c.set_source(g); c.fill()
        c.move_to(x, y); c.text_path(metin); c.set_source_rgba(1, 1, 1, 0.0); c.fill()


def serit(c):
    c.save(); c.translate(540, 808); c.rotate(-0.045)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(74)
    t = "KAYNANAYI İLAÇLADI!"; e = c.text_extents(t); w = e.x_advance + 90
    for i, (dx, dy, renk) in enumerate(((10, 12, "#5a0a18"), (0, 0, "#e3162f"))):
        c.move_to(-w / 2 + dx - 30, -64 + dy); c.line_to(w / 2 + dx + 30, -64 + dy)
        c.line_to(w / 2 + dx, 30 + dy); c.line_to(-w / 2 + dx, 30 + dy); c.close_path()
        c.set_source_rgba(*hx(renk)); c.fill()
    c.move_to(-e.x_advance / 2, 2); c.text_path(t)
    c.set_source_rgba(*hx("#2a0610")); c.set_line_width(10); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*hx("#ffe14a")); c.fill()
    c.restore()


def rozet(c):
    c.save(); c.translate(138, 600); c.rotate(-0.2); c.scale(0.8, 0.8)
    n = 16
    for k in range(n * 2):
        r = 112 if k % 2 == 0 else 96
        a = k * math.pi / n
        (c.move_to if k == 0 else c.line_to)(r * math.cos(a), r * math.sin(a))
    c.close_path(); c.set_source_rgba(*hx("#ffe14a")); c.fill_preserve()
    c.set_source_rgba(*hx("#2a0610")); c.set_line_width(8); c.stroke()
    c.select_font_face("DejaVu Sans", 0, 1)
    for t, y, b in (("BÖLÜM", -8, 34), ("1", 58, 76)):
        c.set_font_size(b); e = c.text_extents(t); c.move_to(-e.x_advance / 2, y); c.set_source_rgba(*hx("#c0102a")); c.show_text(t)
    c.restore()


def parilti(c):
    for x, y, r in ((960, 1000, 30), (1010, 1110, 18), (930, 1160, 14), (110, 1060, 20)):
        c.save(); c.translate(x, y)
        c.move_to(0, -r); c.curve_to(r * 0.15, -r * 0.15, r * 0.15, -r * 0.15, r, 0)
        c.curve_to(r * 0.15, r * 0.15, r * 0.15, r * 0.15, 0, r)
        c.curve_to(-r * 0.15, r * 0.15, -r * 0.15, r * 0.15, -r, 0)
        c.curve_to(-r * 0.15, -r * 0.15, -r * 0.15, -r * 0.15, 0, -r)
        c.set_source_rgba(1, 1, 1, 0.95); c.fill(); c.restore()


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    sprey_bulutu(c)
    parilti(c)
    logo(c); serit(c); rozet(c)
    # alt bant: kanal adı
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1585); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B1.png"))
    yap(os.path.join(HERE, "kapak_B1.jpg"))
