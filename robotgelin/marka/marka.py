"""Instagram marka görselleri: profil fotoğrafı (2 seçenek) + 1. bölüm Reels kapağı."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ortak as O
import cairo
M = O.M
elips, hx = M.elips, M.hx


def yazi(c, t, x, y, boy, renk, kontur=0, hiza=0.5):
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(boy)
    e = c.text_extents(t); c.move_to(x - e.x_advance * hiza, y); c.text_path(t)
    if kontur:
        c.set_source_rgb(0.05, 0.03, 0.06); c.set_line_width(kontur); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*hx(renk)); c.fill(); c.restore()


def isinlar(c, cx, cy, r, renk1, renk2, n=18):
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
    g.add_color_stop_rgb(0, *hx(renk1)[:3]); g.add_color_stop_rgb(1, *hx(renk2)[:3])
    c.rectangle(0, 0, 4000, 4000); c.set_source(g); c.fill()
    for k in range(n):
        a = k * 2 * math.pi / n
        c.move_to(cx, cy); c.arc(cx, cy, r * 2, a, a + math.pi / n); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.08); c.fill()


def kisi(c, x, y, s, ad, **st):
    d = dict(kirp=False, bob=0, agiz=0.0); d.update(st)
    O.kisi(c, x, y, s, ad, d, 0.5)


def profil_a():
    """Lina'nın yüzü: daire içinde okunur, tek ikon."""
    S = 1080
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(s)
    isinlar(c, 540, 470, 760, "#3fd6ff", "#0b3a6e")
    kisi(c, 540, 1010, 3.1, "lina", ifade="gulumse", bak=(0, 0))
    s.write_to_png(os.path.join(HERE, "profil_A_lina.png"))


def profil_b():
    """Kaynana vs Lina: bölünmüş, iki taraf renkleri."""
    S = 1080
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(s)
    c.rectangle(0, 0, S, S); c.set_source_rgba(*hx("#ff4a5a")); c.fill()
    c.move_to(600, 0); c.line_to(S, 0); c.line_to(S, S); c.line_to(480, S); c.close_path()
    c.set_source_rgba(*hx("#29c6f2")); c.fill()
    c.save(); c.move_to(0, 0); c.line_to(600, 0); c.line_to(480, S); c.line_to(0, S); c.close_path(); c.clip()
    kisi(c, 300, 1000, 2.25, "nazife", ifade="kizgin", bak=(0.8, 0), ofke=0.6)
    c.restore()
    c.save(); c.move_to(600, 0); c.line_to(S, 0); c.line_to(S, S); c.line_to(480, S); c.close_path(); c.clip()
    kisi(c, 790, 990, 2.25, "lina", ifade="sinsi", bak=(-0.8, 0))
    c.restore()
    c.move_to(600, 0); c.line_to(480, S); c.set_source_rgb(1, 1, 1); c.set_line_width(16); c.stroke()
    c.save(); c.translate(540, 820); c.rotate(-0.12)
    yazi(c, "VS", 0, 50, 170, "#ffe14a", 22); c.restore()
    s.write_to_png(os.path.join(HERE, "profil_B_vs.png"))


def kapak_b1():
    """1. bölüm Reels kapağı 1080x1920; ızgarada görünen orta 1080x1350 alanına göre."""
    W, H = 1080, 1920
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    isinlar(c, 540, 960, 1100, "#ffd36b", "#e8574a")
    kisi(c, 280, 1280, 1.45, "nazife", ifade="panik", bak=(0.8, 0), bugu=0.85, oval=True)
    kisi(c, 800, 1260, 1.45, "lina", ifade="bos", bak=(-0.7, 0),
         eller={"sol": (-230, 0), "sag": (128, 380)}, el_sol="acik")
    # Lina'nın elinde sprey şişesi
    bx, by = 800 - 1.45 * 230, 1260
    c.save(); c.translate(bx - 10, by - 40); c.rotate(-0.25)
    M.yuv(c, -34, -20, 68, 150, 16); c.set_source_rgba(*hx("#eaf6ff")); c.fill_preserve()
    c.set_source_rgb(0.1, 0.08, 0.1); c.set_line_width(6); c.stroke()
    c.rectangle(-34, 30, 68, 50); c.set_source_rgba(*hx("#2a8fd8")); c.fill()
    M.yuv(c, -18, -62, 36, 44, 8); c.set_source_rgba(*hx("#f2f2f2")); c.fill_preserve()
    c.set_source_rgb(0.1, 0.08, 0.1); c.set_line_width(6); c.stroke()
    c.move_to(-18, -52); c.line_to(-46, -52); c.set_line_width(12); c.stroke()
    c.restore()
    # sprey bulutu
    for k in range(6):
        elips(c, 420 - k * 25, 1030 + 18 * math.sin(k), 90 + k * 22, 70 + k * 16)
        c.set_source_rgba(1, 1, 1, 0.35); c.fill()
    yazi(c, "BÖLÜM 1", 540, 400, 64, "#ffffff", 14)
    yazi(c, "ROBOT GELİN", 540, 530, 128, "#ffffff", 26)
    c.save(); c.translate(540, 660); c.rotate(-0.04)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(80)
    t = "KAYNANAYI İLAÇLADI!"; e = c.text_extents(t)
    M.yuv(c, -e.x_advance / 2 - 30, -78, e.x_advance + 60, 108, 18); c.set_source_rgba(*hx("#d4142a")); c.fill()
    yazi(c, t, 0, 0, 80, "#ffe14a", 0); c.restore()
    s.write_to_png(os.path.join(HERE, "kapak_B1.png"))


if __name__ == "__main__":
    profil_a(); profil_b(); kapak_b1()
