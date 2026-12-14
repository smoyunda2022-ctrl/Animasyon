"""8. bölüm Reels kapağı: çakma Lina bozuluyor, kaynana utanıyor, Lina ifadesiz."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum8", os.path.join(os.path.dirname(HERE), "b8", "bolum.py"))
B8 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B8)
M = B8.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B8.mekan_yuzey("salon", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -260, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(16 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#ff3c8e", 0.28)); c.fill()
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


Y0 = 1420
NX, NS = 190, 1.08
CX, CS = 540, 1.14
LX, LS = 890, 1.08


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    dl = st(ifade="bos", bak=(-0.9, 0.2), eller={"sol": (-95, 250), "sag": (95, 250)})
    M.kisi(c, LX, Y0, LS, "lina", dl, 0.5)
    dn = st(ifade="endise", bak=(0.8, 0.2), kizar=1.0, burus=0.4, bas_aci=-6,
            eller={"sol": (-128, 380), "sag": (12, -92)}, el_sag="acik")
    B8.kol_onde(dn, "nazife")
    M.kisi(c, NX, Y0 + 10, NS, "nazife", dn, 0.5)
    dc = st(ifade="gulumse", bak=(0, 0), agiz=0.7, bas_aci=14, eller={"sol": (-70, 250), "sag": (70, 250)})
    M.kisi(c, CX, Y0 - 20, CS, "cakma", dc, 0.5)
    B8.fiyat_etiketi(c, CX + 100 * CS, Y0 - 20 - 120 * CS, CS, 0.3)
    B8.yay_ucu(c, CX - 30 * CS, Y0 - 20 - 300 * CS, -0.3, 0.0, 2.0)
    B8.yay_ucu(c, CX + 60 * CS, Y0 - 20 - 290 * CS, 0.45, 0.0, 2.0, 140)
    B8.kivilcim(c, CX + 70 * CS, Y0 - 30 * CS, 0.4, 0.9, seed=3)
    B8.goz_yay(c, CX - 42 * CS, Y0 - 20 - 165 * CS, 0.0, 2.0, CS * 0.9)
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    c.save(); c.translate(250, 1000); c.rotate(-0.1)                 # "MADE IN CHINA" etiketi
    yuv(c, -200, -42, 400, 84, 14); c.set_source_rgba(*hx("#c98d4e", 0.95)); c.fill_preserve()
    c.set_source_rgba(0.35, 0.2, 0.08, 1); c.set_line_width(5); c.stroke()
    B8.yazi(c, "MADE IN CHINA", 0, 15, 40, "#4a2a10", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "ÇAKMA GELİN GETİRDİ!"); K2.rozet(c, "8")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1890); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B8.png"))
    yap(os.path.join(HERE, "kapak_B8.jpg"))
