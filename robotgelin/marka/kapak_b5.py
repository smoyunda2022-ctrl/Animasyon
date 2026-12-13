"""5. bölüm Reels kapağı: altın günü, kaçan misafir, sahte çeyrek, sırıtan Lina."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum5", os.path.join(os.path.dirname(HERE), "b5", "bolum.py"))
B5 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B5)
M = B5.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B5.mekan_yuzey("salon", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -260, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(16 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#f2b230", 0.30)); c.fill()
    g = cairo.RadialGradient(540, 1020, 40, 540, 1020, 900)
    g.add_color_stop_rgba(0, 1, 0.98, 0.85, 0.95); g.add_color_stop_rgba(0.45, 1, 0.8, 0.35, 0.45); g.add_color_stop_rgba(1, 1, 0.6, 0.2, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(28):
        a = k * 2 * math.pi / 28
        c.move_to(540, 1020); c.arc(540, 1020, 2200, a, a + 0.07); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.10); c.fill()
    vin = cairo.RadialGradient(540, 1000, 500, 540, 1000, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.2, 0.08, 0.0, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


NX, NY, NS = 290, 1440, 1.3
LX, LY, LS = 790, 1430, 1.3
NEL = {"sol": (-150, -40), "sag": (175, -300)}


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict(kirp=False, bob=0, agiz=0.0, **k)  # noqa: E731
    M.kisi(c, 1080, 1500, 1.15, "sevim", st(ifade="panik", bak=(0.9, 0), oval=True,
                                             eller={"sol": (-200, -120), "sag": (200, -120)}, el_sol="acik", el_sag="acik"), 0.5)
    B5.toz(c, 960, 1800, 0.3, 2)
    M.kisi(c, NX, NY, NS, "nazife", st(ifade="kizgin", bak=(0.9, -0.2), ofke=1.0, kizar=0.8, oval=True,
                                       eller=NEL, el_sol="acik", el_sag="acik"), 0.5)
    M.kisi(c, LX, LY, LS, "lina", st(ifade="bos", bak=(-0.6, 0), on_ciz=lambda cc: B5.sirit(cc),
                                     eller={"sol": (-95, 250), "sag": (95, 250)}), 0.5)
    tx, ty = LX + LS * 0, LY + LS * 250
    B5.tepsi(c, tx, ty, LS * 0.95, 0.5)
    return s


def balon(c, x, y, aci, ad, harf, msj, renk="#ff8a1f"):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(0.86, 0.86)
    c.save(); c.translate(6, 10); yuv(c, -250, -62, 500, 124, 30); c.set_source_rgba(0, 0, 0, 0.25); c.fill(); c.restore()
    yuv(c, -250, -62, 500, 124, 30); B5.dol(c, "#ffffff", 5)
    elips(c, -190, 0, 40, 40); c.set_source_rgba(*hx(renk)); c.fill()
    B5.yazi(c, harf, -190, 16, 44, "#ffffff", 0)
    B5.yazi(c, ad, -135, -18, 26, "#777780", 0, hiza=0)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(38); e = c.text_extents(msj).x_advance; c.restore()
    B5.yazi(c, msj, -135, 34, 38 * min(1, 360 / e), "#111118", 0, hiza=0)
    c.restore()


def buhar(c, x, y):
    for k, (dx, dy, r) in enumerate(((-70, 0, 42), (0, -40, 54), (75, -5, 44), (-30, -95, 38), (45, -110, 34))):
        elips(c, x + dx, y + dy, r, r); c.set_source_rgba(1, 1, 1, 0.85); c.fill_preserve()
        c.set_source_rgba(0.5, 0.5, 0.55, 0.6); c.set_line_width(4); c.stroke()


def rozet99(c):
    hx_, hy_ = NX + NS * (NEL["sag"][0] + 10), NY + NS * (NEL["sag"][1] - 20)
    elips(c, hx_ + 48, hy_ - 92, 46, 46); B5.dol(c, "#e8202a", 5)
    B5.yazi(c, "99+", hx_ + 48, hy_ - 80, 32, "#ffffff", 0)


def damga_k(c):
    c.save(); c.translate(770, 975); c.rotate(-0.12); c.scale(0.85, 0.85)
    yuv(c, -170, -62, 340, 124, 18); c.set_source_rgba(1, 1, 1, 0.9); c.fill_preserve()
    c.set_source_rgba(*hx("#e8202a")); c.set_line_width(10); c.stroke()
    B5.yazi(c, "SAHTE ✗", 0, 28, 74, "#e8202a", 0)
    c.restore()


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    cx, cy = NX + NS * 175, NY + NS * (-300)
    c.save(); c.translate(cx + 10, cy - 70); c.scale(1.7, 1.7); B5.ceyrek(c, 0, 0, B5.SAHTE + 1); c.restore()
    damga_k(c)
    buhar(c, NX - 175, NY - 380)
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "ALTIN GÜNÜNÜ BASTI!"); K2.rozet(c, "5")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1585); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B5.png"))
    yap(os.path.join(HERE, "kapak_B5.jpg"))
