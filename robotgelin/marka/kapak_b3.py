"""3. bölüm Reels kapağı: mutfak, mıknatısa yapışan kaynana, ifadesiz Lina."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP                      # b1 'bolum' modülünü yükler
import kapak_b2 as K2
import numpy as np
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum3", os.path.join(os.path.dirname(HERE), "b3", "bolum.py"))
B3 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B3)
M = B3.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B3.mekan_yuzey("mutfak", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -300, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(16 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#ff5a1f", 0.30)); c.fill()
    g = cairo.RadialGradient(540, 1020, 40, 540, 1020, 900)
    g.add_color_stop_rgba(0, 1, 0.97, 0.85, 0.95); g.add_color_stop_rgba(0.45, 1, 0.75, 0.4, 0.45); g.add_color_stop_rgba(1, 1, 0.5, 0.2, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(28):
        a = k * 2 * math.pi / 28
        c.move_to(540, 1020); c.arc(540, 1020, 2200, a, a + 0.07); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.10); c.fill()
    vin = cairo.RadialGradient(540, 1000, 500, 540, 1000, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.2, 0.03, 0.02, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


NX, NY, NS = 330, 1440, 1.32
LX, LY, LS = 830, 1430, 1.32
NEL = {"sol": (-140, -300), "sag": (150, -305)}
MX, MY = NX + 5 * NS, NY - 395 * NS


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict(kirp=False, bob=0, agiz=0.0, **k)  # noqa: E731
    c.save(); c.translate(NX, NY + 520 * NS); c.rotate(math.radians(-5)); c.translate(-NX, -(NY + 520 * NS))
    M.kisi(c, NX, NY, NS, "nazife", st(ifade="panik", bak=(0.0, -0.9), oval=True, ofke=0.4,
                                       eller=NEL, el_sol="acik", el_sag="acik"), 0.5)
    B3.bilezikler(c, (NX, NY, NS), NEL["sol"], 0.3)
    B3.bilezikler(c, (NX, NY, NS), NEL["sag"], 0.3)
    c.restore()
    M.kisi(c, LX, LY, LS, "lina", st(ifade="bos", bak=(-0.8, -0.2)), 0.5)
    return s


def miknatis_kume(c):
    for f, ex, ey, aci, yap in B3.ucan_esyalar(99, MX, MY):
        f(c, ex, ey, 1.2, aci)
    B3.tencere(c, MX - 110, MY - 10, 1.0, 12)
    B3.miknatis(c, MX, MY, 1.0, 0.0)
    B3.miknatis_parla(c, MX, MY, 1.0, 0.0, 1.0, 0.37)
    rng = np.random.default_rng(4)                 # uçarak gelen çatal-bıçak
    for k, f in enumerate((B3.catal, B3.bicak, B3.kasik, B3.catal, B3.bicak)):
        x, y = MX + 250 + k * 80, MY + 10 + (k % 2) * 70
        f(c, x, y, 1.1, rng.uniform(-1, 1))
        for j in range(3):
            c.move_to(x + 40 + j * 22, y + 10 - j * 14); c.line_to(x + 130 + j * 22, y + 50 - j * 14)
            c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(6); c.set_line_cap(1); c.stroke()


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    miknatis_kume(c)
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "BİLEZİKLER SAHTE ÇIKTI!"); K2.rozet(c, "3")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1585); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B3.png"))
    yap(os.path.join(HERE, "kapak_B3.jpg"))
