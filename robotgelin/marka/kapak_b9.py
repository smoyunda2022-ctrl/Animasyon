"""9. bölüm Reels kapağı: Lina kaynananın sesiyle konuşuyor, kaynana şokta."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum9", os.path.join(os.path.dirname(HERE), "b9", "bolum.py"))
B9 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B9)
B8 = B9
M = B9.M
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
NX, NS = 300, 1.2
LX, LS = 800, 1.2


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    dl = st(ifade="bos", bak=(-0.9, 0.1), agiz=0.9, eller={"sol": (-95, 250), "sag": (95, 250)})
    M.kisi(c, LX, Y0, LS, "lina", dl, 0.5)
    dn = st(ifade="endise", bak=(0.9, 0.1), agiz=1.0, kizar=0.9, burus=0.5, bas_aci=-5,
            eller={"sol": (-128, 380), "sag": B9.TEL_EL}, el_sag="yumruk")
    M.kisi(c, NX, Y0 + 10, NS, "nazife", dn, 0.5)
    B9.rec_tel(c, NX + (B9.TEL_EL[0] + 10) * NS, Y0 + 10 + (B9.TEL_EL[1] - 40) * NS, 1.4, 0.0)
    B9.ses_dalga(c, LX - 60, Y0 - 150 * LS, NX + 170, Y0 - 200 * NS, 0.37, gen=70)
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    c.save(); c.translate(540, 1010)                                  # "SES KOPYALANDI" etiketi
    yuv(c, -250, -44, 500, 88, 44); c.set_source_rgba(*hx("#e8202a", 0.95)); c.fill()
    B8.yazi(c, "● SES KOPYALANDI", 0, 15, 42, "#ffffff", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "SESİNİ KOPYALADI!"); K2.rozet(c, "9")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1890); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B9.png"))
    yap(os.path.join(HERE, "kapak_B9.jpg"))
