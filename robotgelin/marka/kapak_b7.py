"""7. bölüm Reels kapağı: Lina sıfırlandı, kaynana moduna geçti; iki kaynana karşı karşıya."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum7", os.path.join(os.path.dirname(HERE), "b7", "bolum.py"))
B7 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B7)
M = B7.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B7.mekan_yuzey("salon", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -260, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(16 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#7a2cff", 0.30)); c.fill()
    g = cairo.RadialGradient(540, 1100, 40, 540, 1100, 900)
    g.add_color_stop_rgba(0, 1, 0.9, 0.95, 0.85); g.add_color_stop_rgba(0.45, 1, 0.4, 0.5, 0.4); g.add_color_stop_rgba(1, 0.8, 0.2, 0.4, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(28):
        a = k * 2 * math.pi / 28
        c.move_to(540, 1100); c.arc(540, 1100, 2200, a, a + 0.07); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.10); c.fill()
    vin = cairo.RadialGradient(540, 1000, 500, 540, 1000, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.12, 0.02, 0.2, 0.8)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


NX, NY, NS = 290, 1400, 1.28
LX, LY, LS = 800, 1380, 1.28


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    dl = st(ifade="kizgin", bak=(-0.8, 0.2), bas_aci=-6)
    B7.kollar_kavusuk(dl, "lina_k")
    M.kisi(c, LX, LY, LS, "lina_k", dl, 0.5)
    dn = st(ifade="panik", bak=(0.9, 0.1), kizar=0.8, burus=0.6, bas_aci=6, agiz=0.9,
            eller={"sol": (-128 - 110, 380 - 560), "sag": (128 + 110, 380 - 560)})
    M.kisi(c, NX, NY, NS, "nazife", dn, 0.5)
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    c.save(); c.translate(820, 980); c.rotate(0.08)                 # "KAYNANA MODU" rozeti
    yuv(c, -230, -44, 460, 88, 44); c.set_source_rgba(0.05, 0.05, 0.1, 0.88); c.fill()
    elips(c, -186, 0, 16, 16); c.set_source_rgb(1, 0.15, 0.15); c.fill()
    B7.yazi(c, "KAYNANA MODU", 24, 16, 42, "#6fe0ff", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "ROBOT KAYNANA OLDU!"); K2.rozet(c, "7")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1890); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B7.png"))
    yap(os.path.join(HERE, "kapak_B7.jpg"))
