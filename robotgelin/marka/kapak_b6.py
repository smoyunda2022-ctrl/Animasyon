"""6. bölüm Reels kapağı: kaynana tencereye tuzluğu boşaltıyor, Lina kayıtta."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum6", os.path.join(os.path.dirname(HERE), "b6", "bolum.py"))
B6 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B6)
M = B6.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B6.mekan_yuzey("mutfak", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -200, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(16 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#e8402a", 0.28)); c.fill()
    g = cairo.RadialGradient(540, 1100, 40, 540, 1100, 900)
    g.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.9); g.add_color_stop_rgba(0.45, 1, 0.6, 0.3, 0.4); g.add_color_stop_rgba(1, 1, 0.4, 0.2, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(28):
        a = k * 2 * math.pi / 28
        c.move_to(540, 1100); c.arc(540, 1100, 2200, a, a + 0.07); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.10); c.fill()
    vin = cairo.RadialGradient(540, 1000, 500, 540, 1000, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.25, 0.05, 0.0, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


NX, NY, NS = 300, 1400, 1.3
LX, LY, LS = 830, 1380, 1.25
HW = (630, 1300)                       # kaynananın tuzluk tutan eli (dünya)


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict(kirp=False, bob=0, agiz=0.0, **k)  # noqa: E731
    M.kisi(c, LX, LY, LS, "lina", st(ifade="bos", bak=(-0.7, 0.3), eller={"sol": (-95, 250), "sag": (95, 250)}), 0.5)
    gx, gy = LX - 42 * LS - 40, LY - 165 * LS - 26             # göz köşesinde kayıt noktası
    elips(c, gx, gy, 18, 18); c.set_source_rgba(1, 0.15, 0.15, 0.35); c.fill()
    elips(c, gx, gy, 8, 8); c.set_source_rgb(1, 0.1, 0.1); c.fill()
    el = ((HW[0] - NX) / NS, (HW[1] - NY) / NS)
    d = st(ifade="sinsi", bak=(0.9, 0.5), eller={"sol": (-128, 380), "sag": el}, el_sag="yumruk")
    M.kisi(c, NX, NY, NS, "nazife", d, 0.5)
    M._kol(c, M.KARAKTER["nazife"], M.SHOULDER - 8, 34, el[0], el[1], -1, "yumruk") if False else None
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    tx, ty = 560, 1860
    B6.tencere(c, tx, ty, 1.45, 0.7, tuz=0.8)
    B6.tuz_akisi(c, HW[0] - 70, HW[1] + 40, tx - 10, ty - 230, 0.33, 1.0, 1.0)
    B6.tuzluk(c, HW[0], HW[1] - 10, 1.4, -2.3, kapak=False, doluluk=0.45)
    c.save(); c.translate(860, 1000); c.rotate(0.1)                 # REC rozeti
    yuv(c, -110, -40, 220, 80, 40); c.set_source_rgba(0.05, 0.05, 0.08, 0.85); c.fill()
    elips(c, -62, 0, 14, 14); c.set_source_rgb(1, 0.15, 0.15); c.fill()
    B6.yazi(c, "REC", 20, 16, 44, "#ffffff", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "YEMEĞE TUZ DÖKTÜ!"); K2.rozet(c, "6")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1890); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B6.png"))
    yap(os.path.join(HERE, "kapak_B6.jpg"))
