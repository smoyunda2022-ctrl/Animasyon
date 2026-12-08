"""@tupludamat profil logosu: eski tüplü TV, ekranda şaşkın damat, alt bant."""
import math, cairo
S = 1080
sur = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(sur)
def rgb(h): return tuple(int(h[i:i+2], 16) / 255 for i in (1, 3, 5))
def yuvarlak(x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
def boya(f, kont="#2b1a12", lw=10):
    c.set_source_rgb(*rgb(f)); c.fill_preserve(); c.set_source_rgb(*rgb(kont)); c.set_line_width(lw); c.stroke()
# arka plan: sıcak turuncu-sarı ışınlar
g = cairo.RadialGradient(540, 480, 60, 540, 540, 760); g.add_color_stop_rgb(0, *rgb("#ffd45c")); g.add_color_stop_rgb(1, *rgb("#ff8a3d"))
c.rectangle(0, 0, S, S); c.set_source(g); c.fill()
for k in range(24):
    a = k * math.pi / 12
    c.move_to(540, 500); c.line_to(540 + 900*math.cos(a), 500 + 900*math.sin(a)); c.line_to(540 + 900*math.cos(a+0.13), 500 + 900*math.sin(a+0.13))
    c.close_path(); c.set_source_rgba(1, 1, 1, 0.12); c.fill()
c.translate(540, 560); c.scale(0.8, 0.8); c.translate(-540, -560)   # yuvarlak profil kırpmasına sığsın
# anten
c.set_line_cap(1)
for x2, y2 in ((380, 110), (720, 90)):
    c.move_to(540, 250); c.line_to(x2, y2); c.set_source_rgb(*rgb("#2b1a12")); c.set_line_width(14); c.stroke()
    c.arc(x2, y2, 20, 0, 2*math.pi); boya("#e04b3a", lw=8)
c.arc(540, 255, 50, math.pi, 0); boya("#5a3a26")
# kasa
yuvarlak(170, 250, 740, 560, 70); boya("#8b5a35", lw=14)
yuvarlak(200, 280, 680, 500, 55); c.set_source_rgb(*rgb("#a8703f")); c.fill()
for k in range(6):
    c.move_to(210, 300 + k*80); c.curve_to(400, 290 + k*80, 600, 315 + k*80, 870, 300 + k*80)
    c.set_source_rgba(0.35, 0.2, 0.1, 0.25); c.set_line_width(4); c.stroke()
# ekran çerçevesi + ekran
yuvarlak(225, 305, 500, 440, 60); boya("#3b2a22", lw=10)
yuvarlak(250, 330, 450, 390, 50)
g = cairo.RadialGradient(470, 500, 30, 475, 525, 330); g.add_color_stop_rgb(0, *rgb("#bff5d0")); g.add_color_stop_rgb(1, *rgb("#3e8f63"))
c.set_source(g); c.fill_preserve(); c.save(); c.clip()
# ekranda damat (şaşkın)
cx, cy = 475, 560
c.arc(cx, cy + 260, 210, math.pi, 0); boya("#2f5fa8", lw=8)                 # takım ceket
c.move_to(cx-40, cy+60); c.line_to(cx, cy+130); c.line_to(cx+40, cy+60); c.close_path(); boya("#ffffff", lw=6)
c.move_to(cx-28, cy+90); c.line_to(cx, cy+110); c.line_to(cx+28, cy+90); c.line_to(cx, cy+125); c.close_path(); boya("#c0392b", lw=5)  # papyon
c.save(); c.translate(cx, cy-40); c.scale(1, 1.12); c.arc(0, 0, 125, 0, 2*math.pi); c.restore(); boya("#f2c09a", lw=8)   # yüz
for sx in (-1, 1):                                                         # kulak
    c.arc(cx + sx*128, cy-30, 26, 0, 2*math.pi); boya("#eab08a", lw=7)
c.move_to(cx-130, cy-60); c.curve_to(cx-140, cy-200, cx+140, cy-215, cx+132, cy-70)     # saç
c.curve_to(cx+100, cy-140, cx+20, cy-120, cx-10, cy-150); c.curve_to(cx-40, cy-110, cx-100, cy-120, cx-130, cy-60)
boya("#2a1d17", lw=7)
for sx in (-1, 1):                                                         # şaşkın gözler + kalkık kaş
    c.arc(cx + sx*48, cy-40, 30, 0, 2*math.pi); boya("#ffffff", lw=6)
    c.arc(cx + sx*48, cy-38, 13, 0, 2*math.pi); c.set_source_rgb(*rgb("#2a1d17")); c.fill()
    c.arc(cx + sx*44, cy-43, 4, 0, 2*math.pi); c.set_source_rgb(1, 1, 1); c.fill()
    c.move_to(cx + sx*20, cy-100); c.curve_to(cx + sx*40, cy-120, cx + sx*60, cy-120, cx + sx*80, cy-102)
    c.set_source_rgb(*rgb("#2a1d17")); c.set_line_width(11); c.stroke()
c.save(); c.translate(cx, cy+35); c.scale(1, 1.3); c.arc(0, 0, 20, 0, 2*math.pi); c.restore(); boya("#7a2a2a", lw=6)   # "O" ağız
c.move_to(cx+95, cy-115); c.curve_to(cx+115, cy-90, cx+108, cy-70, cx+95, cy-70); c.curve_to(cx+82, cy-70, cx+78, cy-92, cx+95, cy-115)
boya("#9fd8ff", "#3d7bb0", 5)                                              # ter damlası
for k in range(0, 400, 8):                                                 # tarama çizgileri
    c.rectangle(250, 330 + k, 450, 3); c.set_source_rgba(0, 0.15, 0.05, 0.18); c.fill()
c.restore()
yuvarlak(250, 330, 450, 390, 50); c.set_source_rgb(*rgb("#3b2a22")); c.set_line_width(10); c.stroke()
yuvarlak(275, 345, 150, 60, 30); c.set_source_rgba(1, 1, 1, 0.25); c.fill()   # cam parıltısı
# düğmeler + hoparlör
for y in (390, 520):
    c.arc(810, y, 46, 0, 2*math.pi); boya("#e8c27a", lw=9)
    c.move_to(810, y); c.line_to(810 + 30*math.cos(-1 + y), y + 30*math.sin(-1 + y)); c.set_source_rgb(*rgb("#2b1a12")); c.set_line_width(9); c.stroke()
for k in range(4):
    c.move_to(770, 620 + k*30); c.line_to(850, 620 + k*30); c.set_source_rgb(*rgb("#3b2a22")); c.set_line_width(8); c.stroke()
# ayaklar
for x in (260, 780):
    c.move_to(x, 805); c.line_to(x - 20 if x < 500 else x + 20, 870); c.set_source_rgb(*rgb("#3b2a22")); c.set_line_width(22); c.stroke()
# alt bant
yuvarlak(110, 845, 860, 150, 40); boya("#e04b3a", "#2b1a12", 12)
c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(108)
t = "TÜPLÜ DAMAT"; e = c.text_extents(t)
x0, y0 = 540 - e.width/2 - e.x_bearing, 920 - e.height/2 - e.y_bearing
c.move_to(x0, y0); c.text_path(t); c.set_source_rgb(*rgb("#2b1a12")); c.set_line_width(14); c.set_line_join(1); c.stroke_preserve()
c.set_source_rgb(*rgb("#ffe066")); c.fill()
sur.write_to_png("logo.png")
print("ok")
