"""Kara Orman backgrounds in the same flat cut-out style. The moon is NOT drawn here (it is a render layer that can turn red)."""
import math, random
from PIL import Image, ImageDraw, ImageFilter
import puppet as pp
from puppet import Pen, OUT

BW, BH = 1296, 2304

def canvas(w=BW, h=BH):
    pp.S = 2
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); return im, Pen(ImageDraw.Draw(im), 0, 0, 1.0)
def fin(im, w=BW, h=BH): return im.resize((w, h), Image.LANCZOS)

SKY = [(14, 18, 40), (20, 26, 52), (28, 34, 64), (38, 42, 78)]
def sky(pen, w, h, rnd):
    for k, c in enumerate(SKY):
        pen.d.rectangle([0, k * h / 4 * 2, w * 2, (k + 1) * h / 4 * 2 + 2], fill=c)
    for _ in range(int(w * h / 9000)):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h * 0.95); r = rnd.choice([1.5, 2, 2, 3])
        pen.ell((x - r, y - r, x + r, y + r), (220, 224, 240), outline=None)

def pine(pen, x, base, hgt, col, col_d, trunk=(46, 34, 30), outline=OUT, tiers=5):
    tw = hgt * 0.06
    pen.rrect((x - tw, base - hgt * 0.25, x + tw, base), 4, trunk, outline=outline)
    for k in range(tiers):
        f = k / tiers
        top = base - hgt * (0.18 + 0.82 * (f + 1 / tiers)) + hgt * 0.06
        bot = base - hgt * (0.12 + 0.75 * f)
        half = hgt * 0.28 * (1 - f * 0.7)
        pts = [(x, top), (x + half * 0.55, top + (bot - top) * 0.55), (x + half * 0.4, top + (bot - top) * 0.55),
               (x + half, bot), (x - half, bot), (x - half * 0.4, top + (bot - top) * 0.55), (x - half * 0.55, top + (bot - top) * 0.55)]
        pen.poly(pts, col, outline=outline)
        pen.poly([(x, top + 6), (x + half * 0.9, bot - 2), (x + half * 0.2, bot - 2)], col_d, outline=None)

def ferns(pen, rnd, y0, y1, n, cols, w=BW, avoid=None):
    for _ in range(n):
        x, y = rnd.uniform(-40, w + 40), rnd.uniform(y0, y1); s = rnd.uniform(40, 90) * (0.6 + 0.6 * (y - y0) / max(1, y1 - y0))
        if avoid and avoid(x, y): continue
        c = rnd.choice(cols)
        for a in (-2.2, -1.9, -1.57, -1.25, -0.95):
            a += rnd.uniform(-0.1, 0.1)
            pen.poly([(x, y), (x + math.cos(a - 0.12) * s * 0.6, y + math.sin(a - 0.12) * s * 0.6), (x + math.cos(a) * s, y + math.sin(a) * s),
                      (x + math.cos(a + 0.12) * s * 0.6, y + math.sin(a + 0.12) * s * 0.6)], c, k=0.8)

def bigtrunk(pen, x, w, col=(58, 44, 40), col_d=(44, 32, 30), h=BH):
    pen.poly([(x - w / 2, -20), (x + w / 2, -20), (x + w / 2 + 30, h - 300), (x + w / 2 + 110, h + 20), (x - w / 2 - 120, h + 20), (x - w / 2 - 25, h - 300)], col, k=1.6)
    for k in range(9):
        yy = 120 + k * 230; pen.line([(x - w * 0.3 + (k % 3) * 20, yy), (x - w * 0.25 + (k % 3) * 20, yy + 150)], fill=col_d, k=2)
    pen.poly([(x + w * 0.18, -20), (x + w / 2, -20), (x + w / 2 + 30, h - 300), (x + w * 0.3, h - 280)], col_d, outline=None)

def onpath(x, y):
    f = (y - 1250) / (BH - 1250)
    return 560 + (220 - 560) * f - 20 < x < 730 + (1080 - 730) * f + 20

def forest():
    """wide: a dark path between pines, a clearing in the middle, sky at the top"""
    rnd = random.Random(7)
    im, pen = canvas()
    sky(pen, BW, 1150, rnd)
    # far tree line
    for k in range(26):
        x = k * 55 + rnd.uniform(-20, 20); pine(pen, x, 1200, rnd.uniform(340, 520), (24, 36, 52), (20, 30, 44), outline=None, tiers=4)
    pen.d.rectangle([0, 1180 * 2, BW * 2, BH * 2], fill=(28, 42, 40))
    # mid trees
    for x in [40, 190, 330, 980, 1110, 1260]:
        pine(pen, x + rnd.uniform(-20, 20), 1330 + rnd.uniform(-20, 30), rnd.uniform(700, 860), (32, 54, 56), (26, 44, 46), (40, 30, 30), tiers=5)
    # ground + path
    pen.d.rectangle([0, 1300 * 2, BW * 2, BH * 2], fill=(34, 52, 44))
    pen.poly([(590, 1250), (700, 1250), (1060, BH), (240, BH)], (84, 72, 60), k=1.2)
    for _ in range(40):
        x, y = rnd.uniform(400, 900), rnd.uniform(1400, BH)
        pen.ell((x - 8, y - 4, x + 8, y + 4), (70, 60, 50), outline=None)
    ferns(pen, rnd, 1330, 1700, 90, [(40, 70, 56), (46, 80, 60)], avoid=onpath)
    # near trees
    for x, base, hh in [(-60, 2000, 1700), (1350, 2050, 1750)]:
        pine(pen, x, base, hh, (26, 44, 44), (20, 36, 36), (36, 28, 26), tiers=6)
    ferns(pen, rnd, 1800, 2320, 110, [(30, 54, 44), (36, 62, 50)], avoid=onpath)
    im = fin(im)
    fog = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fog)
    for k in range(12):
        y = 1230 + k * 40; fd.ellipse([-300 + k * 140, y - 50, 500 + k * 140, y + 50], fill=(150, 170, 200, 26))
    im.alpha_composite(fog.filter(ImageFilter.GaussianBlur(34)))
    im.save("assets/forest.png")
    im.filter(ImageFilter.GaussianBlur(9)).save("assets/forest_blur.png")

def forest_tree():
    """close background: a huge trunk on the right (Kayra backs against it), dark ferns"""
    rnd = random.Random(9)
    im, pen = canvas()
    sky(pen, BW, 1000, rnd)
    for k in range(26):
        x = k * 55 + rnd.uniform(-20, 20); pine(pen, x, 1080, rnd.uniform(380, 560), (24, 36, 52), (20, 30, 44), outline=None, tiers=4)
    pen.d.rectangle([0, 1060 * 2, BW * 2, BH * 2], fill=(30, 46, 42))
    for x in [80, 300, 520, 760]:
        pine(pen, x + rnd.uniform(-30, 30), 1250, rnd.uniform(800, 950), (32, 54, 56), (26, 44, 46), (40, 30, 30), tiers=5)
    pen.d.rectangle([0, 1240 * 2, BW * 2, BH * 2], fill=(34, 50, 44))
    ferns(pen, rnd, 1260, 1700, 70, [(40, 70, 56), (46, 80, 60)])
    bigtrunk(pen, 1080, 360)
    ferns(pen, rnd, 1750, 2320, 60, [(30, 54, 44), (36, 62, 50)])
    im = fin(im)
    im.save("assets/forest_tree.png")
    im.filter(ImageFilter.GaussianBlur(9)).save("assets/forest_tree_blur.png")

def bushes():
    """pitch-dark undergrowth for the glowing eyes"""
    rnd = random.Random(11)
    im, pen = canvas(1080, 1920)
    pen.d.rectangle([0, 0, 2160, 3840], fill=(10, 14, 22))
    for k in range(10):
        pine(pen, rnd.uniform(0, 1080), 1300 + rnd.uniform(-60, 60), rnd.uniform(900, 1300), (16, 24, 30), (12, 18, 24), (18, 16, 18), outline=(8, 10, 14), tiers=5)
    pen.d.rectangle([0, 1250 * 2, 2160, 3840], fill=(14, 22, 22))
    ferns(pen, rnd, 1150, 1900, 220, [(18, 34, 30), (22, 40, 34), (16, 28, 26)], w=1080)
    im = fin(im, 1080, 1920)
    im.save("assets/forest_bushes.png")

if __name__ == "__main__":
    forest(); forest_tree(); bushes(); print("ok")
