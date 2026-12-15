"""1520'de Uyandık – Instagram profil fotoğrafı (2160x2160, daire kırpımına uygun)."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import saray as O
import cairo
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
M = O.M
K = 2
S = 1080


def arka():
    im = Image.open(os.path.join(os.path.dirname(HERE), "leonardo", "bg06.jpg")).convert("RGB")
    w, h = im.size
    k = min(w, h)
    im = im.crop(((w - k) // 2, int(h * 0.12), (w - k) // 2 + k, int(h * 0.12) + k)).resize((S * K, S * K))
    im = im.filter(ImageFilter.GaussianBlur(6 * K))
    im = ImageEnhance.Brightness(im).enhance(0.8)
    a = np.dstack([np.asarray(im)[..., ::-1], np.full((S * K, S * K), 255, np.uint8)]).copy()
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S * K, S * K)
    np.ndarray((S * K, S * K, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))[:] = a
    s.mark_dirty()
    return s


def yap(yol):
    s = arka(); c = cairo.Context(s); c.scale(K, K)
    g = cairo.RadialGradient(540, 430, 30, 540, 430, 620)              # arkadan altın ışık
    g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.75); g.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
    c.rectangle(0, 0, S, S); c.set_source(g); c.fill()
    for k in range(24):
        a = k * 2 * math.pi / 24
        c.move_to(540, 430); c.arc(540, 430, 1200, a, a + 0.08); c.close_path(); c.set_source_rgba(1, 0.95, 0.8, 0.10); c.fill()
    st = lambda **k: dict({"kirp": False, "bob": 0}, **k)  # noqa: E731
    O.kisi(c, 340, 720, 1.55, "emre_s", st(ifade="panik", bak=(0.35, -0.05), oval=True, agiz=0.8,
                                           eller={"sol": (-120, 300), "sag": (120, 300)}), 0.5)
    O.kisi(c, 745, 730, 1.55, "burak", st(ifade="saskin", bak=(-0.35, -0.05), oval=True, agiz=0.6,
                                          eller={"sol": (-120, 300), "sag": (120, 300)}), 0.5)
    c.save(); c.translate(540, 975); c.rotate(-0.03); c.scale(0.85, 0.85)                  # "1520" rozeti
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(150)
    t = "1520"; e = c.text_extents(t)
    M.yuv(c, -e.x_advance / 2 - 50, -140, e.x_advance + 100, 180, 40)
    c.set_source_rgb(0.62, 0.1, 0.12); c.fill_preserve(); c.set_source_rgb(0.98, 0.8, 0.3); c.set_line_width(10); c.stroke()
    c.move_to(-e.x_advance / 2, 0); c.text_path(t)
    c.set_source_rgb(0.15, 0.04, 0.02); c.set_line_width(14); c.set_line_join(1); c.stroke_preserve()
    gg = cairo.LinearGradient(0, -120, 0, 0); gg.add_color_stop_rgb(0, 1, 0.95, 0.6); gg.add_color_stop_rgb(1, 0.95, 0.65, 0.15)
    c.set_source(gg); c.fill()
    c.restore()
    vin = cairo.RadialGradient(540, 540, 380, 540, 540, 800)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.1, 0.03, 0.02, 0.7)
    c.rectangle(0, 0, S, S); c.set_source(vin); c.fill()
    a = np.ndarray((S * K, S * K, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    Image.fromarray(a[..., [2, 1, 0]].copy()).save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "profil_1520.png"))
    yap(os.path.join(HERE, "profil_1520.jpg"))
