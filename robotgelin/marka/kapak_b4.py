"""4. bölüm Reels kapağı: salon, telefonlu öfkeli kaynana, SATILIK tabelalı sırıtan Lina."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum4", os.path.join(os.path.dirname(HERE), "b4", "bolum.py"))
B4 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B4)
M = B4.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B4.mekan_yuzey("salon", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -260, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(16 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#2fbf5a", 0.28)); c.fill()
    g = cairo.RadialGradient(540, 1020, 40, 540, 1020, 900)
    g.add_color_stop_rgba(0, 1, 1, 0.85, 0.95); g.add_color_stop_rgba(0.45, 0.6, 1, 0.5, 0.45); g.add_color_stop_rgba(1, 0.3, 0.8, 0.3, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(28):
        a = k * 2 * math.pi / 28
        c.move_to(540, 1020); c.arc(540, 1020, 2200, a, a + 0.07); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.10); c.fill()
    vin = cairo.RadialGradient(540, 1000, 500, 540, 1000, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.03, 0.15, 0.05, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


NX, NY, NS = 300, 1440, 1.32
LX, LY, LS = 810, 1430, 1.32
NEL = {"sol": (-150, -40), "sag": (200, -120)}


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict(kirp=False, bob=0, agiz=0.0, **k)  # noqa: E731
    M.kisi(c, NX, NY, NS, "nazife", st(ifade="kizgin", bak=(0.9, 0), ofke=1.0, kizar=0.7, oval=True,
                                       eller=NEL, el_sol="acik", el_sag="acik"), 0.5)
    hx_, hy_ = NX + NS * (NEL["sag"][0] + 10), NY + NS * (NEL["sag"][1] - 20)
    yuv(c, hx_ - 45, hy_ - 85, 90, 160, 16); B4.dol(c, "#2a2a34", 5)
    yuv(c, hx_ - 35, hy_ - 72, 70, 130, 10); c.set_source_rgba(0.6, 0.8, 1, 0.95); c.fill()
    M.kisi(c, LX, LY, LS, "lina", st(ifade="bos", bak=(-0.6, 0), on_ciz=lambda cc: B4.sirit(cc)), 0.5)
    B4.satilik_tabela(c, (LX, LY, LS), 0.0)
    return s


def etiket(c):
    c.save(); c.translate(770, 1775); c.rotate(-0.08)
    yuv(c, -215, -58, 430, 116, 22); B4.dol(c, "#ffe14a", 6)
    elips(c, -185, 0, 13, 13); c.set_source_rgb(0.2, 0.2, 0.2); c.fill()
    B4.yazi(c, "5.000.000 TL", 20, 18, 46, "#1a1a1a", 0)
    c.restore()


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    etiket(c)
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "İNTERNETTE SATTI!"); K2.rozet(c, "4")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1585); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B4.png"))
    yap(os.path.join(HERE, "kapak_B4.jpg"))
