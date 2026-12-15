"""10. bölüm Reels kapağı: kaynana bardakla kapıyı dinliyor, kapının altından Lina'nın kırmızı ışığı."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum10", os.path.join(os.path.dirname(HERE), "b10", "bolum.py"))
B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
M = B.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H
OX = 120                                     # mekan kaydırma: kapı sağda


def arka_plan():
    m = B.mekan_yuzey("koridor", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -OX, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(5 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    x, y, w, h = B.KAPI; x -= OX
    g = cairo.LinearGradient(0, y + h, 0, y + h + 160)               # kapının altından kırmızı ışık
    g.add_color_stop_rgba(0, 1, 0.1, 0.1, 0.85); g.add_color_stop_rgba(1, 1, 0.1, 0.1, 0)
    c.move_to(x - 40, y + h); c.line_to(x + w + 40, y + h); c.line_to(x + w + 200, y + h + 160); c.line_to(x - 200, y + h + 160)
    c.close_path(); c.set_source(g); c.fill()
    c.rectangle(x, y + h - 10, w, 12); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.fill()
    vin = cairo.RadialGradient(540, 1050, 450, 540, 1050, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.08, 0.02, 0.12, 0.85)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


NX, NY, NS = 470, 1420, 1.3


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    d = st(ifade="sinsi", bak=(0.95, -0.05), kizar=0.4, bas_aci=-9,
           eller={"sol": (-110, 200), "sag": B.BARDAK_EL}, el_sol="acik", el_sag="yumruk")
    d = B.kol_onde(d, "nazife")
    c.save(); c.translate(NX, NY); c.rotate(0.09); c.translate(-NX, -NY)
    M.kisi(c, NX, NY, NS, "nazife", d, 0.5)
    bx, by = B.el_konum(NX, NY, NS, B.BARDAK_EL)
    B.bardak(c, bx + 20, by + 20, 1.3, -1.45)
    c.restore()
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    c.save(); c.translate(790, 1290)                                  # termal etiketi
    yuv(c, -200, -40, 400, 80, 40); c.set_source_rgba(*hx("#e8202a", 0.95)); c.fill()
    B.yazi(c, "● 36,5°C TESPİT", 0, 14, 38, "#ffffff", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "KAPIDA YAKALANDI!"); K2.rozet(c, "10")
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1890); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B10.png"))
    yap(os.path.join(HERE, "kapak_B10.jpg"))
