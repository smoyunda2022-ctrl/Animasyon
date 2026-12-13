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


def balon(c, x, y, aci, ad, harf, msj, renk="#ff8a1f"):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(0.86, 0.86)
    c.save(); c.translate(6, 10); yuv(c, -250, -62, 500, 124, 30); c.set_source_rgba(0, 0, 0, 0.25); c.fill(); c.restore()
    yuv(c, -250, -62, 500, 124, 30); B4.dol(c, "#ffffff", 5)
    elips(c, -190, 0, 40, 40); c.set_source_rgba(*hx(renk)); c.fill()
    B4.yazi(c, harf, -190, 16, 44, "#ffffff", 0)
    B4.yazi(c, ad, -135, -18, 26, "#777780", 0, hiza=0)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(38); e = c.text_extents(msj).x_advance; c.restore()
    B4.yazi(c, msj, -135, 34, 38 * min(1, 360 / e), "#111118", 0, hiza=0)
    c.restore()


def buhar(c, x, y):
    for k, (dx, dy, r) in enumerate(((-70, 0, 42), (0, -40, 54), (75, -5, 44), (-30, -95, 38), (45, -110, 34))):
        elips(c, x + dx, y + dy, r, r); c.set_source_rgba(1, 1, 1, 0.85); c.fill_preserve()
        c.set_source_rgba(0.5, 0.5, 0.55, 0.6); c.set_line_width(4); c.stroke()


def rozet99(c):
    hx_, hy_ = NX + NS * (NEL["sag"][0] + 10), NY + NS * (NEL["sag"][1] - 20)
    elips(c, hx_ + 48, hy_ - 92, 46, 46); B4.dol(c, "#e8202a", 5)
    B4.yazi(c, "99+", hx_ + 48, hy_ - 80, 32, "#ffffff", 0)


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    etiket(c)
    rozet99(c)
    buhar(c, NX - 175, NY - 380)
    balon(c, 790, 912, -0.05, "Ahmet B.", "A", "Kaynanasız kaça?")
    balon(c, 700, 1030, 0.04, "Selim K.", "S", "Kaynanayı alırım. 5 TL", "#2f9ae0")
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
