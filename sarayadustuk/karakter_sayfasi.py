import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saray as O
import cairo
M = O.M; W, H = O.W, O.H
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
c = cairo.Context(s)
g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.16, 0.25, 0.42); g.add_color_stop_rgb(1, 0.55, 0.32, 0.22)
c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
for k in range(4):                                       # saray kemerleri
    x = 70 + k * 260
    c.move_to(x, 1350); c.line_to(x, 700); c.curve_to(x, 560, x + 200, 560, x + 200, 700); c.line_to(x + 200, 1350)
    c.set_source_rgba(1, 0.9, 0.7, 0.10); c.fill()
c.rectangle(0, 1350, W, H - 1350); c.set_source_rgba(0.45, 0.12, 0.14, 0.9); c.fill()
c.select_font_face("DejaVu Sans", 0, 1)
c.set_font_size(98); t = "SARAYA DÜŞTÜK"; e = c.text_extents(t); c.move_to(540 - e.x_advance / 2, 330)
c.text_path(t); c.set_source_rgb(0.1, 0.05, 0.05); c.set_line_width(14); c.stroke_preserve(); c.set_source_rgb(1, 0.85, 0.35); c.fill()
c.set_font_size(36); t = "karakterler · 1520, Topkapı Sarayı"; e = c.text_extents(t); c.move_to(540 - e.x_advance / 2, 395); c.set_source_rgb(1, 0.95, 0.85); c.show_text(t)
for ad, x, y, sc, st, ust, alt in (("emre_s", 140, 1110, 0.62, dict(ifade="panik", bak=(0.3, 0), oval=True), "EMRE", "panik olan"),
                                   ("yeniceri", 400, 1080, 0.68, dict(ifade="kizgin", bak=(0, 0)), "YENİÇERİ", "saray muhafızı"),
                                   ("pasa", 680, 1080, 0.68, dict(ifade="sakin", bak=(-0.2, 0), eller={"sol": (-30, 240), "sag": (30, 240)}), "PAŞA", "divan"),
                                   ("burak", 940, 1110, 0.62, dict(ifade="gulumse", bak=(-0.3, 0)), "BURAK", "rahat, fırsatçı")):
    st.update(kirp=False, bob=0)
    O.kisi(c, x, y, sc, ad, st, 0.5)
    c.set_font_size(44); e = c.text_extents(ust); c.move_to(x - e.x_advance / 2, 1520); c.set_source_rgb(1, 0.95, 0.85); c.show_text(ust)
    c.set_font_size(26); e = c.text_extents(alt); c.move_to(x - e.x_advance / 2, 1560); c.set_source_rgb(1, 0.8, 0.6); c.show_text(alt)
s.write_to_png(os.path.join(os.path.dirname(os.path.abspath(__file__)), "karakterler.png"))
