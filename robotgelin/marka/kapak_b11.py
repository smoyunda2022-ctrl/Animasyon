"""11. bölüm Reels kapağı: ağlayan kaynana kumandayı Lina'ya doğrultmuş, Lina dizinin sonunu söyledi."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum11", os.path.join(os.path.dirname(HERE), "b11", "bolum.py"))
B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
M = B.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B.mekan_yuzey("salon", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -260, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(14 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.05, 0.06, 0.2, 0.45); c.fill()      # karanlık, TV ışığı
    g = cairo.RadialGradient(300, 1150, 40, 300, 1150, 950)
    g.add_color_stop_rgba(0, 0.6, 0.85, 1, 0.65); g.add_color_stop_rgba(1, 0.3, 0.5, 1, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(28):
        a = k * 2 * math.pi / 28
        c.move_to(540, 1100); c.arc(540, 1100, 2200, a, a + 0.07); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.07); c.fill()
    vin = cairo.RadialGradient(540, 1000, 500, 540, 1000, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.03, 0.02, 0.12, 0.85)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


Y0 = 1420
NX, NS = 330, 1.25
LX, LS = 840, 1.15


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    dl = st(ifade="bos", bak=(-0.9, 0.1), agiz=0.5, eller={"sol": (-95, 250), "sag": (95, 250)})
    M.kisi(c, LX, Y0 - 40, LS, "lina", dl, 0.5)
    B.kirmizi_goz(c, LX, Y0 - 40, LS, 0.3)
    dn = st(ifade="kizgin", bak=(0.9, 0.05), agiz=0.9, oval=True, kizar=1.0, burus=0.5,
            eller={"sol": (-128, 380), "sag": B.KUM_EL}, el_sag="yumruk")
    M.kisi(c, NX, Y0, NS, "nazife", dn, 0.5)
    B.gozyasi(c, NX, Y0, NS, 0.3)
    kx, ky = B.el_konum(NX, Y0, NS, B.KUM_EL)
    B.kumanda(c, kx, ky, 1.5, -0.3, isik=1.0)
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    c.save(); c.translate(540, 1010)                                  # spoiler etiketi
    yuv(c, -260, -44, 520, 88, 44); c.set_source_rgba(*hx("#e8202a", 0.95)); c.fill()
    B.yazi(c, "⚠ BU ADAM ÖLÜYOR", 0, 15, 42, "#ffffff", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "SPOİLER VERDİ!"); K2.rozet(c, "11")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1890); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B11.png"))
    yap(os.path.join(HERE, "kapak_B11.jpg"))
