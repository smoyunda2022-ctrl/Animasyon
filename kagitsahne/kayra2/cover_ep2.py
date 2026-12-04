import math, random, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import puppet2 as P2
from wolf import wolf
W, H = 1080, 1920
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"; FI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"; FS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f = lambda p, s: ImageFont.truetype(p, s)
bg = Image.open("assets/forest.png").convert("RGBA")
cw, ch = W / 1.12, H / 1.12
img = bg.resize((W, H), Image.LANCZOS, box=(648 - cw / 2, 1180 - ch / 2, 648 + cw / 2, 1180 + ch / 2))
# blood-red night
img = Image.blend(img, Image.new("RGBA", img.size, (120, 0, 12, 255)), 0.30)
# red moon with glow
g = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
mx, my, r = 700, 820, 250
gd.ellipse([mx - r * 1.9, my - r * 1.9, mx + r * 1.9, my + r * 1.9], fill=(255, 40, 40, 120))
img.alpha_composite(g.filter(ImageFilter.GaussianBlur(70)))
d = ImageDraw.Draw(img)
d.ellipse([mx - r, my - r, mx + r, my + r], fill=(214, 42, 44), outline=(60, 10, 12), width=6)
for dx, dy, rr in [(-80, -60, 46), (60, 70, 34), (90, -90, 26), (-40, 110, 22)]:
    d.ellipse([mx + dx - rr, my + dy - rr, mx + dx + rr, my + dy + rr], fill=(186, 30, 34))
# glowing eyes in the trees behind
rnd = random.Random(4)
for _ in range(14):
    ex, ey = rnd.uniform(60, 1020), rnd.uniform(1080, 1300)
    if 250 < ex < 900 and ey < 1200: continue
    for sx in (-1, 1):
        cx = ex + sx * 14
        d.polygon([(cx - 10, ey), (cx, ey - 4), (cx + 10, ey), (cx, ey + 4)], fill=(255, 70, 60))
# the wolf leaps from the right, jaws open
wf = wolf("lunge", "open", "red", 1.25)
sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.alpha_composite(wf, (500, 700))
a = np.asarray(sh)[..., 3]; shadow = Image.new("RGBA", img.size, (0, 0, 0, 0)); shadow.putalpha(Image.fromarray((a * 0.55).astype(np.uint8)))
img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18)), (14, 26))
img.alpha_composite(wf, (500, 700))
# Kayra, sword raised, in front
k = P2.kayra("tunic", "fist_up", "angry", None, 0.0, (10, 0), 1.25, True, False)
ks = Image.new("RGBA", img.size, (0, 0, 0, 0)); ks.alpha_composite(k, (int(250 - k.width / 2), 880))
a = np.asarray(ks)[..., 3]; shadow = Image.new("RGBA", img.size, (0, 0, 0, 0)); shadow.putalpha(Image.fromarray((a * 0.6).astype(np.uint8)))
img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(20)), (18, 22))
img.alpha_composite(ks)
# rim light on Kayra from the moon
d = ImageDraw.Draw(img)
# slash arc
arc = Image.new("RGBA", img.size, (0, 0, 0, 0)); ad = ImageDraw.Draw(arc)
for w_, al in [(40, 70), (20, 160), (9, 255)]:
    ad.arc([200, 700, 960, 1460], -100, -10, fill=(255, 250, 235, al), width=w_)
img.alpha_composite(arc.filter(ImageFilter.GaussianBlur(2)))
# game HUD chip: critical HP
hud = Image.new("RGBA", img.size, (0, 0, 0, 0)); hd = ImageDraw.Draw(hud)
hd.rounded_rectangle([70, 640, 560, 742], 18, fill=(8, 12, 24, 220), outline=(255, 80, 80, 230), width=4)
hd.text((96, 670), "KAYRA", font=f(FS, 34), fill=(240, 240, 245)); hd.text((240, 670), "Sv. 1", font=f(FS, 34), fill=(190, 205, 225))
hd.rounded_rectangle([96, 708, 440, 728], 9, fill=(50, 18, 22)); hd.rounded_rectangle([96, 708, 120, 728], 9, fill=(255, 70, 70))
hd.text((456, 718), "3/50", font=f(FS, 32), fill=(255, 110, 110), anchor="lm")
img.alpha_composite(hud)
# embers
for _ in range(70):
    ex, ey = rnd.uniform(0, W), rnd.uniform(600, 1700); s = rnd.uniform(2, 6)
    d.ellipse([ex - s, ey - s, ex + s, ey + s], fill=(255, rnd.randint(90, 170), 60, rnd.randint(120, 230)))
# title (same branding as episode 1)
tf = f(FB, 210)
ttl = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(ttl).text((W / 2, 380), "KAYRA", font=tf, fill=(255, 120, 90, 255), anchor="mm")
img.alpha_composite(ttl.filter(ImageFilter.GaussianBlur(26)))
d = ImageDraw.Draw(img)
d.text((W / 2 + 8, 388), "KAYRA", font=tf, fill=(0, 0, 0, 170), anchor="mm")
d.text((W / 2, 380), "KAYRA", font=tf, fill=(250, 238, 214), anchor="mm", stroke_width=7, stroke_fill=(50, 24, 20))
d.rounded_rectangle([300, 500, 780, 568], 14, fill=(172, 52, 50), outline=(40, 24, 20), width=4)
d.text((W / 2, 534), "BÖLÜM 2 • KARA ORMAN", font=f(FS, 38), fill=(255, 240, 220), anchor="mm")
# hook line
y = 1520
for ln, col in [("Oyunda acı yoktu.", (255, 236, 210)), ("Burada var.", (255, 96, 86))]:
    d.text((W / 2 + 5, y + 5), ln, font=f(FI, 74), fill=(0, 0, 0, 200), anchor="mm")
    d.text((W / 2, y), ln, font=f(FI, 74), fill=col, anchor="mm", stroke_width=6, stroke_fill=(30, 10, 8))
    y += 92
# vignette
o = np.asarray(img.convert("RGB")).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
v = 1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - 960) / (H * 0.55)) ** 2, 0, 1)
o = o * v[..., None]
out = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
out.save("out/Kayra Bolum 2 Kapak.png")
grid = out.crop((0, 240, 1080, 1680)).resize((360, 480))
prev = Image.new("RGB", (540 + 380, 960), (20, 20, 20)); prev.paste(out.resize((540, 960)), (0, 0)); prev.paste(grid, (555, 240))
prev.save("out/cover_ep2_check.png")
