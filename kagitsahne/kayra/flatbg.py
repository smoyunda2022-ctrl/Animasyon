"""Flat cut-out backgrounds matching the puppet style. Saved to assets/flat_*.png (1296 x 2304 = 1.2x frame)."""
import math, random, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import puppet as pp
from puppet import Pen, OUT

BW, BH = 1296, 2304
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
os.makedirs("assets", exist_ok=True)

def canvas(w=BW, h=BH, col=(0, 0, 0, 0)):
    pp.S = 2
    im = Image.new("RGBA", (w * 2, h * 2), col); return im, Pen(ImageDraw.Draw(im), 0, 0, 1.0)
def fin(im, w=BW, h=BH): return im.resize((w, h), Image.LANCZOS)
def glow(base, pts, r, col, a=110, blur=40):
    g = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for x, y in pts: d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,))
    base.alpha_composite(g.filter(ImageFilter.GaussianBlur(blur)))

def night_sky(pen, h, rnd, moon=(1000, 260)):
    bands = [(18, 24, 56), (26, 34, 72), (36, 44, 88), (50, 54, 100)]
    for k, c in enumerate(bands):
        pen.d.rectangle([0, k * h / 4 * 2, BW * 2, (k + 1) * h / 4 * 2 + 2], fill=c)
    for _ in range(120):
        x, y = rnd.uniform(0, BW), rnd.uniform(0, h * 0.9); r = rnd.choice([2, 2, 3])
        pen.ell((x - r, y - r, x + r, y + r), (230, 230, 245), outline=None)
    mx, my = moon
    pen.ell((mx - 70, my - 70, mx + 70, my + 70), (240, 232, 200), k=1.0)
    pen.ell((mx - 40, my - 86, mx + 96, my + 50), bands[0], outline=None)

def house(pen, x, y, w, h, wall, roof, rnd, lit=0.6):
    pen.rrect((x, y, x + w, y + h), 4, wall)
    for k in (0.33, 0.66):
        pen.line([(x, y + h * k), (x + w, y + h * k)], fill=(92, 62, 44), k=3)
    for k in (0.0, 0.5, 1.0):
        pen.line([(x + w * k, y), (x + w * k, y + h)], fill=(92, 62, 44), k=3)
    pen.line([(x, y + h * 0.33), (x + w * 0.5, y)], fill=(92, 62, 44), k=2.5)
    pen.line([(x + w, y + h * 0.33), (x + w * 0.5, y)], fill=(92, 62, 44), k=2.5)
    pen.poly([(x - 30, y + 4), (x + w / 2, y - h * 0.42), (x + w + 30, y + 4)], roof)
    for row in (0.42, 0.75):
        for col in (0.22, 0.62):
            if row > 0.7 and col < 0.5:
                pen.rrect((x + w * 0.12, y + h * 0.7, x + w * 0.38, y + h), 8, (92, 60, 40)); continue
            on = rnd.random() < lit
            wc = (255, 206, 110) if on else (40, 48, 80)
            bx, by = x + w * col, y + h * row
            pen.rrect((bx, by, bx + w * 0.2, by + h * 0.16), 4, wc)
            pen.line([(bx + w * 0.1, by), (bx + w * 0.1, by + h * 0.16)], k=1.2)
            pen.line([(bx, by + h * 0.08), (bx + w * 0.2, by + h * 0.08)], k=1.2)
    return

def town():
    rnd = random.Random(3)
    im, pen = canvas()
    night_sky(pen, 1300, rnd)
    # castle far away
    cc = (58, 52, 92)
    pen.poly([(380, 1000), (470, 760), (520, 760), (530, 620), (580, 520), (630, 620), (640, 760), (760, 760), (790, 700), (830, 760), (900, 1000)], cc, outline=None)
    for x in (560, 600): pen.rrect((x, 680, x + 16, 710), 2, (255, 210, 120), outline=None)
    # far row of houses (darker)
    x = -40
    while x < BW:
        w = rnd.uniform(220, 300); h = rnd.uniform(340, 440)
        house(pen, x, 1240 - h, w, h, (120, 104, 112), (70, 44, 60), rnd, 0.4); x += w + 10
    # near row
    x = -60
    walls = [(222, 200, 166), (206, 188, 160), (230, 210, 178), (200, 176, 150)]
    roofs = [(150, 60, 52), (120, 66, 70), (140, 84, 56)]
    while x < BW:
        w = rnd.uniform(300, 380); h = rnd.uniform(560, 700)
        house(pen, x, 1560 - h, w, h, rnd.choice(walls), rnd.choice(roofs), rnd, 0.7); x += w + 6
    # ground: cobblestones
    pen.d.rectangle([0, 1560 * 2, BW * 2, BH * 2], fill=(110, 104, 112))
    y = 1570; row = 0
    while y < BH:
        hgt = 30 + (y - 1560) * 0.06
        x = -(row % 2) * 40
        while x < BW:
            w = 70 + (y - 1560) * 0.12
            g = rnd.randint(-10, 10)
            pen.rrect((x + 4, y + 3, x + w - 4, y + hgt - 3), 10, (132 + g, 126 + g, 134 + g), k=0.8)
            x += w
        y += hgt; row += 1
    # lanterns on posts
    lamps = []
    for lx in (150, 1140):
        pen.rrect((lx - 10, 1050, lx + 10, 1600), 4, (40, 34, 40))
        pen.rrect((lx - 36, 990, lx + 36, 1070), 8, (255, 214, 130))
        pen.poly([(lx - 46, 990), (lx + 46, 990), (lx, 940)], (40, 34, 40))
        lamps.append((lx, 1030))
    im = fin(im)
    glow(im, lamps, 170, (255, 190, 90), 120, 50)
    glow(im, [(BW / 2, 1500)], 600, (255, 170, 90), 26, 120)  # warm street haze
    im.save("assets/flat_town.png")
    im.filter(ImageFilter.GaussianBlur(9)).save("assets/flat_town_blur.png")

def room():
    rnd = random.Random(5)
    im, pen = canvas(col=(214, 196, 166, 255))
    for y in range(20, BH, 52):
        for x in range(20 + (y // 52 % 2) * 26, BW, 52):
            pen.ell((x - 3, y - 3, x + 3, y + 3), (198, 180, 150), outline=None)
    # window with night city
    pen.rrect((800, 300, 1220, 900), 6, (30, 38, 70), k=1.4)
    for _ in range(16):
        bx = rnd.uniform(800, 1200); bw = rnd.uniform(40, 90); bh = rnd.uniform(120, 380)
        pen.rrect((bx, 900 - bh, bx + bw, 900), 2, (20, 26, 50), outline=None)
        for _ in range(int(bh / 40)):
            if rnd.random() < 0.6:
                wx, wy = rnd.uniform(bx + 6, bx + bw - 14), rnd.uniform(900 - bh + 8, 892)
                pen.rrect((wx, wy, wx + 8, wy + 10), 1, (255, 210, 120), outline=None)
    pen.line([(1010, 300), (1010, 900)], fill=(110, 80, 60), k=4); pen.line([(800, 600), (1220, 600)], fill=(110, 80, 60), k=4)
    pen.rrect((780, 280, 1240, 920), 8, None, outline=(110, 80, 60), k=5)
    # poster (game)
    pen.rrect((120, 300, 430, 760), 6, (40, 30, 60), k=1.4)
    pen.poly([(170, 700), (275, 380), (380, 700)], (70, 50, 90), outline=None)
    pen.d.text((275 * 2, 720 * 2), "ELDORIA", font=ImageFont.truetype(FB, 56), fill=(240, 210, 130), anchor="mm")
    # clock
    pen.ell((520, 260, 680, 420), (240, 236, 224), k=2.0)
    # desk
    pen.rrect((-20, 1480, BW + 20, 1560), 8, (150, 104, 70), k=1.6)
    pen.d.rectangle([0, 1560 * 2, BW * 2, BH * 2], fill=(110, 80, 60))
    pen.rrect((40, 1560, BW - 40, 1640), 4, (130, 92, 64), k=1.2)
    # monitor
    pen.rrect((600, 1460, 700, 1490), 6, (40, 40, 46)); pen.rrect((630, 1380, 670, 1470), 4, (40, 40, 46))
    pen.rrect((340, 900, 960, 1390), 14, (30, 30, 36), k=1.6)
    pen.rrect((366, 924, 934, 1366), 6, (60, 110, 190), outline=None)
    pen.d.text((650 * 2, 1010 * 2), "ELDORIA ONLINE", font=ImageFont.truetype(FB, 64), fill=(250, 226, 150), anchor="mm")
    pen.rrect((420, 1180, 760, 1320), 10, (20, 26, 50), k=1.2)
    pen.d.text((440 * 2, 1196 * 2), "KAYRA", font=ImageFont.truetype(FB, 56), fill=(255, 245, 225))
    pen.d.text((440 * 2, 1262 * 2), "Seviye 87  ·  #7", font=ImageFont.truetype(FB, 36), fill=(200, 210, 250))
    # keyboard, can, lamp
    pen.rrect((420, 1420, 880, 1470), 8, (44, 44, 50))
    pen.rrect((1000, 1340, 1070, 1480), 12, (60, 120, 90)); pen.rrect((1000, 1380, 1070, 1420), 2, (230, 236, 220), outline=None)
    pen.poly([(140, 1480), (170, 1200), (190, 1200), (200, 1480)], (60, 60, 66))
    pen.poly([(110, 1220), (260, 1220), (220, 1140), (150, 1140)], (240, 200, 120))
    im = fin(im)
    glow(im, [(650, 1150)], 520, (90, 150, 255), 70, 90)  # monitor light
    im.save("assets/flat_room.png")
    im.filter(ImageFilter.GaussianBlur(9)).save("assets/flat_room_blur.png")

def screen_cu():
    im, pen = canvas(1080, 1920, (24, 24, 30, 255))
    pen.rrect((40, 300, 1040, 1620), 20, (30, 30, 36), k=2)
    pen.rrect((80, 340, 1000, 1580), 8, (54, 100, 180), outline=None)
    pen.poly([(80, 1200), (300, 900), (520, 1060), (760, 840), (1000, 1080), (1000, 1580), (80, 1580)], (40, 70, 130), outline=None)
    pen.rrect((470, 760, 610, 1120), 2, (30, 52, 100), outline=None); pen.poly([(450, 760), (540, 640), (630, 760)], (30, 52, 100), outline=None)
    pen.d.text((540 * 2, 470 * 2), "ELDORIA ONLINE", font=ImageFont.truetype(FB, 120), fill=(250, 226, 150), anchor="mm")
    pen.rrect((150, 1180, 930, 1500), 16, (14, 18, 40), k=1.6)
    pen.d.text((200 * 2, 1210 * 2), "KAYRA", font=ImageFont.truetype(FB, 120), fill=(255, 245, 225))
    pen.d.text((200 * 2, 1350 * 2), "Seviye 87", font=ImageFont.truetype(FB, 92), fill=(255, 214, 90))
    pen.d.text((620 * 2, 1370 * 2), "Sıralama #7", font=ImageFont.truetype(FB, 56), fill=(180, 200, 250))
    fin(im, 1080, 1920).save("assets/flat_screen.png")

def phone_cu():
    im, pen = canvas(1080, 1920, (110, 80, 60, 255))
    for k in range(14): pen.line([(0, 140 * k), (1080, 140 * k + 60)], fill=(100, 72, 54), k=2)
    pen.rrect((260, 360, 820, 1560), 60, (20, 20, 24), k=2)
    pen.rrect((290, 400, 790, 1520), 40, (34, 44, 80), outline=None)
    pen.d.text((540 * 2, 760 * 2), "03:47", font=ImageFont.truetype(FB, 300), fill=(235, 238, 250), anchor="mm")
    pen.d.text((540 * 2, 900 * 2), "Perşembe", font=ImageFont.truetype(FB, 70), fill=(190, 200, 230), anchor="mm")
    pen.rrect((330, 1080, 750, 1240), 24, (60, 70, 110), outline=None)
    pen.d.text((360 * 2, 1110 * 2), "Takvim", font=ImageFont.truetype(FB, 46), fill=(220, 225, 245))
    pen.d.text((360 * 2, 1170 * 2), "09:00  Fizik II Vize", font=ImageFont.truetype(FB, 50), fill=(255, 255, 255))
    fin(im, 1080, 1920).save("assets/flat_phone.png")

def bus():
    rnd = random.Random(8)
    strip, pen = canvas(3600, 1100, (40, 46, 80, 255))
    for _ in range(60):
        x = rnd.uniform(0, 3600); w = rnd.uniform(120, 260); h = rnd.uniform(300, 800)
        pen.rrect((x, 1100 - h, x + w, 1100), 2, (30, 34, 60), outline=None)
    for _ in range(220):
        x = rnd.uniform(0, 3600); y = rnd.uniform(300, 1050); r = rnd.uniform(10, 36)
        c = rnd.choice([(255, 190, 100), (255, 220, 140), (140, 190, 255), (255, 120, 100)])
        pen.ell((x - r, y - r, x + r, y + r), c, outline=None)
    s = fin(strip, 3600, 1100).filter(ImageFilter.GaussianBlur(8))
    s.save("assets/flat_bus_strip.png")
    fg, pen = canvas(1080, 1920)
    pen.d.rectangle([0, 0, 2160, 380 * 2], fill=(170, 160, 150, 255))
    pen.d.rectangle([0, 1480 * 2, 2160, 3840], fill=(150, 140, 132, 255))
    pen.d.rectangle([0, 0, 60 * 2, 3840], fill=(160, 150, 142, 255)); pen.d.rectangle([1020 * 2, 0, 2160, 3840], fill=(160, 150, 142, 255))
    pen.rrect((60, 380, 1020, 1480), 40, None, outline=(80, 74, 70), k=8)
    pen.rrect((40, 160, 1040, 230), 10, (200, 60, 50), k=1.4)  # stop bar
    for k in range(5): pen.rrect((80 + k * 190, 400, 120 + k * 190, 470), 8, (230, 230, 230), k=1)  # handles
    # seat back behind Kayra
    pen.rrect((160, 1120, 920, 1920), 60, (170, 70, 70), k=2)
    for k in range(6): pen.line([(180, 1180 + k * 90), (900, 1180 + k * 90)], fill=(150, 60, 60), k=2)
    for _ in range(80):
        x, y = rnd.uniform(70, 1010), rnd.uniform(390, 1470); r = rnd.uniform(4, 10)
        pen.ell((x - r, y - r, x + r, y + r * 1.3), (220, 230, 255, 90), outline=None)
    fin(fg, 1080, 1920).save("assets/flat_bus_fg.png")

def path():
    rnd = random.Random(2)
    im, pen = canvas()
    night_sky(pen, 1250, rnd, moon=(300, 300))
    pen.poly([(0, 1250)] + [(x, 1250 - rnd.uniform(80, 220) * (1 if x % 120 else 1.2)) for x in range(0, BW + 120, 60)] + [(BW, 1250)], (30, 34, 56), outline=None)
    pen.d.rectangle([0, 1240 * 2, BW * 2, BH * 2], fill=(50, 70, 56))
    for _ in range(160):
        x, y = rnd.uniform(0, BW), rnd.uniform(1260, BH)
        pen.line([(x, y), (x + rnd.uniform(-8, 8), y - rnd.uniform(14, 34))], fill=(70, 96, 70), k=1.2)
    pen.poly([(560, 1250), (740, 1250), (1100, BH), (200, BH)], (130, 104, 80), k=1.4)
    # fence
    for k in range(8):
        x = 980 + k * 40; y = 1300 + k * 120
        pen.rrect((x, y - 140 - k * 12, x + 22, y), 4, (100, 76, 56))
    pen.line([(980, 1220), (1270, 2100)], fill=(100, 76, 56), k=5)
    # dead tree
    def br(x, y, a, l, w, n):
        if n == 0: return
        x2, y2 = x + math.cos(a) * l, y + math.sin(a) * l
        pen.line([(x, y), (x2, y2)], fill=(30, 26, 32), k=w)
        for da in (-0.45, 0.4): br(x2, y2, a + da, l * 0.7, w * 0.65, n - 1)
    br(150, 1500, -math.pi / 2, 300, 12, 7)
    # signpost
    pen.rrect((880, 1100, 900, 1420), 4, (100, 76, 56))
    pen.poly([(740, 1110), (890, 1110), (890, 1170), (740, 1170), (710, 1140)], (160, 124, 90))
    pen.d.text((805 * 2, 1140 * 2), "SOL YOL", font=ImageFont.truetype(FB, 46), fill=(60, 40, 30), anchor="mm")
    # tombstone on the path
    tomb(pen, 650, 1500, 0.55)
    im = fin(im)
    fog = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fog)
    for k in range(10):
        y = 1250 + k * 30; fd.ellipse([-200 + k * 120, y - 40, 600 + k * 120, y + 40], fill=(170, 180, 210, 30))
    im.alpha_composite(fog.filter(ImageFilter.GaussianBlur(30)))
    im.save("assets/flat_path.png")
    im.filter(ImageFilter.GaussianBlur(9)).save("assets/flat_path_blur.png")

def tomb(pen, cx, base_y, sc):
    w, h = 400 * sc, 520 * sc
    pen.d.ellipse([(cx - w * 0.75) * 2, (base_y - 20) * 2, (cx + w * 0.8) * 2, (base_y + 40) * 2], fill=(30, 40, 34))
    pen.rrect((cx - w / 2, base_y - h, cx + w / 2, base_y), w / 2.2, (150, 150, 160), k=1.6)
    pen.d.rectangle([(cx - w / 2) * 2 + 4, (base_y - h * 0.5) * 2, (cx + w / 2) * 2 - 4, base_y * 2 - 4], fill=(150, 150, 160))
    pen.line([(cx - w / 2, base_y - h * 0.5), (cx - w / 2, base_y)], k=1.6); pen.line([(cx + w / 2, base_y - h * 0.5), (cx + w / 2, base_y)], k=1.6)
    pen.line([(cx - w / 2, base_y), (cx + w / 2, base_y)], k=1.6)
    pen.line([(cx + w * 0.2, base_y - h * 0.9), (cx + w * 0.05, base_y - h * 0.7), (cx + w * 0.15, base_y - h * 0.55)], fill=(80, 80, 90), k=1.3)
    pen.d.text((cx * 2, (base_y - h * 0.5) * 2), "KAYRA", font=ImageFont.truetype(FS, int(76 * sc * 2)), fill=(56, 56, 66), anchor="mm")
    pen.d.text((cx * 2, (base_y - h * 0.3) * 2), "Sv. 87", font=ImageFont.truetype(FS, int(48 * sc * 2)), fill=(70, 70, 80), anchor="mm")
    for k in range(30):
        x = cx - w / 2 + k * w / 30
        pen.line([(x, base_y), (x + 4, base_y - 20 - (k * 7) % 18)], fill=(70, 100, 70), k=1.4)

def tomb_cu():
    rnd = random.Random(4)
    im, pen = canvas(1080, 1920)
    night_sky(pen, 1200, rnd, moon=(820, 260))
    pen.d.rectangle([0, 1200 * 2, 2160, 3840], fill=(46, 64, 52))
    for _ in range(140):
        x, y = rnd.uniform(0, 1080), rnd.uniform(1210, 1920)
        pen.line([(x, y), (x + rnd.uniform(-8, 8), y - rnd.uniform(14, 40))], fill=(66, 92, 66), k=1.4)
    tomb(pen, 540, 1560, 1.7)
    im = fin(im, 1080, 1920)
    im.save("assets/flat_tomb_cu.png")

if __name__ == "__main__":
    town(); room(); screen_cu(); phone_cu(); bus(); path(); tomb_cu()
    print("ok")
