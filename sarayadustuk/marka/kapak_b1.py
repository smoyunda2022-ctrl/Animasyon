"""1520'de Uyandık – 1. bölüm Reels kapağı (4K: 2160x3840)."""
import os, sys, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(HERE)
sys.path.insert(0, KOK)
import saray as O
import cairo
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
M = O.M
sp = importlib.util.spec_from_file_location("bolum1", os.path.join(KOK, "b1", "bolum.py"))
B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
K, W, H = 2, 1080, 1920


def yuzey_of(im):
    a = np.dstack([np.asarray(im.convert("RGB"))[..., ::-1], np.full((im.size[1], im.size[0]), 255, np.uint8)]).copy()
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, im.size[0], im.size[1])
    np.ndarray((im.size[1], im.size[0], 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))[:] = a
    s.mark_dirty(); return s


def pil(s):
    a = np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    return Image.fromarray(a[..., [2, 1, 0, 3]].copy())


def arka():
    im = Image.open(os.path.join(KOK, "leonardo", "bg02.jpg")).resize((W * K, H * K), Image.LANCZOS)
    im = ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(3 * K))).enhance(0.85)
    s = yuzey_of(im); c = cairo.Context(s); c.scale(K, K)
    g = cairo.RadialGradient(540, 1150, 60, 540, 1150, 1000)
    g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.55); g.add_color_stop_rgba(1, 1, 0.6, 0.2, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(30):
        a = k * 2 * math.pi / 30
        c.move_to(540, 1150); c.arc(540, 1150, 2200, a, a + 0.06); c.close_path(); c.set_source_rgba(1, 0.95, 0.75, 0.08); c.fill()
    vin = cairo.RadialGradient(540, 1050, 500, 540, 1050, 1400)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.1, 0.03, 0.02, 0.85)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


def karakterler():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * K, H * K); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0}, **k)  # noqa: E731
    O.kisi(c, 540, 1300, 1.25, "yeniceri", B.ofke(st(ifade="kizgin", bak=(0, 0.25), agiz=0.95, konus=True, vis="A",
                                                     eller={"sol": (-150, 200), "sag": (150, 200)}), 0.9), 0.5)
    B.mizrak(c, 735, 1560, 770, 640, parla=1.0)
    O.kisi(c, 250, 1560, 1.15, "emre_s", st(ifade="panik", bak=(0.5, -0.3), oval=True, agiz=0.9,
                                            eller={"sol": (-150, 60), "sag": (150, 60)}, el_sol="acik", el_sag="acik"), 0.5)
    O.kisi(c, 840, 1570, 1.15, "burak", st(ifade="gulumse", bak=(-0.4, -0.2), agiz=0.5,
                                           eller={"sol": (-120, 300), "sag": (125, -10)}, el_sag="yumruk"), 0.5)
    B.telefon_ciz(c, 840 + 125 * 1.15, 1570 - 50 * 1.15 - 40, 1.3, 0.25, isik=1.0)
    return s


def golge(s):
    im = pil(s); a = im.split()[3].filter(ImageFilter.GaussianBlur(16 * K))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * 0.35)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.paste(sh, (0, 26 * K))
    a2 = np.asarray(out).copy(); a2 = a2[..., [2, 1, 0, 3]]
    s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, im.size[0], im.size[1])
    np.ndarray((im.size[1], im.size[0], 4), np.uint8, s2.get_data(), strides=(s2.get_stride(), 4, 1))[:] = a2
    s2.mark_dirty(); return s2


def logo(c):
    c.select_font_face("DejaVu Sans", 0, 1)
    for metin, y, boy, ust, alt in (("1520'DE", 470, 170, "#fff3c4", "#ffc531"), ("UYANDIK", 650, 170, "#ffffff", "#ffd9a0")):
        c.set_font_size(boy); e = c.text_extents(metin); x = 540 - e.x_advance / 2
        for d in range(16, 0, -2):
            c.move_to(x + d * 0.5, y + d); c.text_path(metin); c.set_source_rgb(0.45, 0.08, 0.08); c.fill()
        c.move_to(x, y); c.text_path(metin)
        c.set_source_rgb(0.16, 0.04, 0.03); c.set_line_width(30); c.set_line_join(1); c.stroke_preserve()
        g = cairo.LinearGradient(0, y - boy * 0.75, 0, y)
        g.add_color_stop_rgba(0, *M.hx(ust)); g.add_color_stop_rgba(1, *M.hx(alt)); c.set_source(g); c.fill()


def serit(c, t):
    c.save(); c.translate(540, 800); c.rotate(-0.045)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(70)
    e = c.text_extents(t); w = e.x_advance + 90
    for dx, dy, r in ((10, 12, "#4a0a0a"), (0, 0, "#b3161f")):
        c.move_to(-w / 2 + dx - 30, -62 + dy); c.line_to(w / 2 + dx + 30, -62 + dy)
        c.line_to(w / 2 + dx, 30 + dy); c.line_to(-w / 2 + dx, 30 + dy); c.close_path(); c.set_source_rgba(*M.hx(r)); c.fill()
    c.move_to(-e.x_advance / 2, 2); c.text_path(t)
    c.set_source_rgb(0.16, 0.04, 0.03); c.set_line_width(10); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*M.hx("#ffe14a")); c.fill()
    c.restore()


def rozet(c, no):
    c.save(); c.translate(930, 990); c.rotate(0.18); c.scale(0.75, 0.75)
    n = 16
    for k in range(n * 2):
        r = 130 if k % 2 == 0 else 105; a = k * math.pi / n
        (c.move_to if k == 0 else c.line_to)(r * math.cos(a), r * math.sin(a))
    c.close_path(); c.set_source_rgba(*M.hx("#ffd23f")); c.fill_preserve(); c.set_source_rgb(0.3, 0.1, 0.02); c.set_line_width(6); c.stroke()
    c.select_font_face("DejaVu Sans", 0, 1)
    for t, y, b in (("BÖLÜM", -18, 40), (no, 52, 84)):
        c.set_font_size(b); e = c.text_extents(t); c.move_to(-e.x_advance / 2, y); c.set_source_rgb(0.7, 0.08, 0.1); c.show_text(t)
    c.restore()


def yap(yol):
    s = arka(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    logo(c); serit(c, "KANUNİ DEVRİNDEYİZ!"); rozet(c, "1")
    return pil(s).convert("RGB").save(yol, quality=95)  # handle yok: profil zaten gösteriyor
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@1520deuyandik"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1640); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B1.png"))
    yap(os.path.join(HERE, "kapak_B1.jpg"))
