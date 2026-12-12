"""2. bölüm Reels kapağı: 1. bölüm kapağıyla aynı tasarım dili, banyo sahnesi."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP                      # b1 'bolum' modülünü yükler
import numpy as np
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum2", os.path.join(os.path.dirname(HERE), "b2", "bolum.py"))
B2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(B2)
M = B2.M
hx, elips, yuv = M.hx, M.elips, M.yuv
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B2.mekan_yuzey("banyo", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -260, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(16 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    c.rectangle(0, 0, W, H); c.set_source_rgba(*hx("#1aa8ff", 0.30)); c.fill()
    g = cairo.RadialGradient(540, 1020, 40, 540, 1020, 900)
    g.add_color_stop_rgba(0, 0.9, 1, 1, 0.95); g.add_color_stop_rgba(0.45, 0.5, 0.85, 1, 0.45); g.add_color_stop_rgba(1, 0.3, 0.6, 1, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(28):
        a = k * 2 * math.pi / 28
        c.move_to(540, 1020); c.arc(540, 1020, 2200, a, a + 0.07); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.10); c.fill()
    vin = cairo.RadialGradient(540, 1000, 500, 540, 1000, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.02, 0.06, 0.18, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


NX, NY, NS = 330, 1330, 1.38
LX, LY, LS = 810, 1315, 1.38
EL = (-235, -10)                             # Lina'nın duş başlığını tutan eli


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict(kirp=False, bob=0, agiz=0.0, **k)  # noqa: E731
    M.kisi(c, NX, NY, NS, "nazife_banyo", st(ifade="panik", bak=(0.7, -0.1), oval=True, ofke=0.6,
                                             eller={"sol": (-110, 420), "sag": (110, 420)}), 0.5)
    B2.bone(c, NX, NY, NS, 0.5)
    B2.kopuk_dag(c, NX, NY, NS, 0.5)
    M.kisi(c, LX, LY, LS, "lina", st(ifade="bos", bak=(-0.7, 0), eller={"sol": EL, "sag": (128, 380)}, el_sol="acik"), 0.5)
    # elde duş başlığı + hortum
    hx_, hy_ = LX + LS * EL[0], LY + LS * EL[1]
    c.move_to(hx_ + 30, hy_ + 20); c.curve_to(hx_ + 120, hy_ + 260, hx_ + 260, hy_ + 300, hx_ + 300, hy_ + 520)
    c.set_source_rgb(0.62, 0.66, 0.72); c.set_line_width(20); c.set_line_cap(1); c.stroke()
    c.save(); c.translate(hx_ - 10, hy_ - 20); c.rotate(-1.0)
    global HB
    HB = (hx_ - 10 + 40 * math.sin(1.0) * -1, hy_ - 20 - 40 * math.cos(1.0))
    yuv(c, -18, -10, 36, 110, 16); c.set_source_rgba(*hx("#c9d3dd")); c.fill_preserve(); c.set_source_rgb(0.1, 0.07, 0.1); c.set_line_width(5); c.stroke()
    elips(c, 0, -30, 56, 34); c.set_source_rgba(*hx("#dfe7ee")); c.fill_preserve(); c.stroke()
    for i in range(-2, 3):
        elips(c, i * 16, -34, 4, 4); c.set_source_rgb(0.3, 0.35, 0.4); c.fill()
    c.restore()
    return s


def su(c):
    """Lina'nın duş başlığından kaynananın yüzüne fışkıran su."""
    rng = np.random.default_rng(5)
    x0, y0 = HB[0] - 30, HB[1] - 20
    x1, y1 = NX + 150, NY - NS * 150
    for w, a in ((60, 0.35), (34, 0.6), (14, 0.9)):
        c.move_to(x0, y0); c.curve_to(x0 - 60, y0 - 60, x1 + 80, y1 - 60, x1, y1)
        c.set_source_rgba(0.55, 0.85, 1, a); c.set_line_width(w); c.set_line_cap(1); c.stroke()
    for k in range(70):                       # sıçrayan damlalar
        a = rng.uniform(-math.pi * 0.55, math.pi * 0.35); d = rng.uniform(30, 170)
        x, y = x1 + d * math.cos(a), y1 + d * math.sin(a) * 0.8
        elips(c, x, y, 5 + 7 * rng.random(), 7 + 9 * rng.random()); c.set_source_rgba(0.75, 0.93, 1, 0.9); c.fill_preserve()
        c.set_source_rgba(0.2, 0.5, 0.8, 0.6); c.set_line_width(2); c.stroke()


def ordek(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 70, 46); c.set_source_rgba(*hx("#ffd21f")); c.fill_preserve(); c.set_source_rgb(0.15, 0.1, 0.05); c.set_line_width(5); c.stroke()
    elips(c, 40, -50, 36, 34); c.set_source_rgba(*hx("#ffd21f")); c.fill_preserve(); c.stroke()
    c.move_to(70, -52); c.line_to(104, -44); c.line_to(70, -36); c.close_path(); c.set_source_rgba(*hx("#ff7a1a")); c.fill_preserve(); c.stroke()
    elips(c, 50, -58, 6, 7); c.set_source_rgb(0.1, 0.05, 0.05); c.fill()
    c.restore()


def serit(c, t="KAYNANAYI YIKADI!"):
    c.save(); c.translate(540, 808); c.rotate(-0.045)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(74)
    e = c.text_extents(t); w = e.x_advance + 90
    for dx, dy, renk in ((10, 12, "#0a2f5a"), (0, 0, "#1572e8")):
        c.move_to(-w / 2 + dx - 30, -64 + dy); c.line_to(w / 2 + dx + 30, -64 + dy)
        c.line_to(w / 2 + dx, 30 + dy); c.line_to(-w / 2 + dx, 30 + dy); c.close_path()
        c.set_source_rgba(*hx(renk)); c.fill()
    c.move_to(-e.x_advance / 2, 2); c.text_path(t)
    c.set_source_rgba(*hx("#061a33")); c.set_line_width(10); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*hx("#ffe14a")); c.fill()
    c.restore()


def rozet(c, no="2"):
    c.save(); c.translate(138, 600); c.rotate(-0.2); c.scale(0.8, 0.8)
    n = 16
    for k in range(n * 2):
        r = 112 if k % 2 == 0 else 96
        a = k * math.pi / n
        (c.move_to if k == 0 else c.line_to)(r * math.cos(a), r * math.sin(a))
    c.close_path(); c.set_source_rgba(*hx("#ffe14a")); c.fill_preserve()
    c.set_source_rgba(*hx("#2a0610")); c.set_line_width(8); c.stroke()
    c.select_font_face("DejaVu Sans", 0, 1)
    for t, y, b in (("BÖLÜM", -8, 34), (no, 58, 76)):
        c.set_font_size(b); e = c.text_extents(t); c.move_to(-e.x_advance / 2, y); c.set_source_rgba(*hx("#c0102a")); c.show_text(t)
    c.restore()


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    su(c)
    B2.kuvet_on(c, -120, 620, 1480, 0.5)
    KP.parilti(c)
    KP.logo(c); serit(c); rozet(c)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    t = "@robotgelinanimasyondizi"; e = c.text_extents(t)
    c.move_to(540 - e.x_advance / 2, 1585); c.text_path(t)
    c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B2.png"))
    yap(os.path.join(HERE, "kapak_B2.jpg"))
