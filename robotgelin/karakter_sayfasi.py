import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ortak as O
import cairo
M = O.M; W, H = O.W, O.H
s = M.yuzey() if hasattr(M, "yuzey") else cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
c = cairo.Context(s)
g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.95, 0.88, 0.76); g.add_color_stop_rgb(1, 0.82, 0.70, 0.56)
c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
c.select_font_face("DejaVu Sans", 0, 1)
c.set_font_size(96); t = "ROBOT GELİN"; e = c.text_extents(t); c.move_to(540 - e.x_advance / 2, 330); c.set_source_rgb(0.75, 0.1, 0.15); c.show_text(t)
c.set_font_size(36); t = "karakterler"; e = c.text_extents(t); c.move_to(540 - e.x_advance / 2, 390); c.set_source_rgb(0.4, 0.28, 0.22); c.show_text(t)
for ad, x, st, ust, alt in (("nazife", 205, dict(ifade="sinsi", bak=(0.4, 0)), "NAZİFE", "kaynana"),
                            ("lina", 540, dict(ifade="gulumse", bak=(0, 0)), "LİNA", "robot gelin"),
                            ("mehmet", 875, dict(ifade="uzgun", bak=(-0.4, 0)), "MEHMET", "arada kalan")):
    st.update(kirp=False, bob=0)
    O.kisi(c, x, 1050, 0.78, ad, st, 0.5)
    c.set_font_size(50); e = c.text_extents(ust); c.move_to(x - e.x_advance / 2, 1520); c.set_source_rgb(0.15, 0.1, 0.1); c.show_text(ust)
    c.set_font_size(30); e = c.text_extents(alt); c.move_to(x - e.x_advance / 2, 1565); c.set_source_rgb(0.45, 0.3, 0.25); c.show_text(alt)
s.write_to_png(os.path.join(os.path.dirname(os.path.abspath(__file__)), "karakterler.png"))
