"""Cut-out style puppet for Kayra (flat colours, thin outlines) - built from parts so it can be animated:
eyes (open / pupil / lids), brows, mouth shapes, arm angles, outfit."""
import math
from PIL import Image, ImageDraw, ImageFont

S = 3  # supersampling
OUT = (52, 38, 34)          # outline colour
SKIN, SKIN_D = (226, 180, 142), (198, 150, 114)
HAIR, HAIR_D = (44, 32, 30), (30, 22, 22)
LW = 3                      # outline width (before supersampling)

def P(pts, ox, oy, sc): return [((x * sc + ox) * S, (y * sc + oy) * S) for x, y in pts]
def B(box, ox, oy, sc): return [(box[0] * sc + ox) * S, (box[1] * sc + oy) * S, (box[2] * sc + ox) * S, (box[3] * sc + oy) * S]

class Pen:
    def __init__(self, d, ox, oy, sc): self.d, self.ox, self.oy, self.sc = d, ox, oy, sc
    def w(self, k=1.0): return max(1, int(LW * k * self.sc * S))
    def poly(self, pts, fill, outline=OUT, k=1.0):
        self.d.polygon(P(pts, self.ox, self.oy, self.sc), fill=fill, outline=None)
        if outline: self.d.line(P(pts + [pts[0]], self.ox, self.oy, self.sc), fill=outline, width=self.w(k), joint="curve")
    def ell(self, box, fill, outline=OUT, k=1.0):
        self.d.ellipse(B(box, self.ox, self.oy, self.sc), fill=fill, outline=outline, width=self.w(k) if outline else 0)
    def rrect(self, box, r, fill, outline=OUT, k=1.0):
        self.d.rounded_rectangle(B(box, self.ox, self.oy, self.sc), radius=r * self.sc * S, fill=fill, outline=outline, width=self.w(k) if outline else 0)
    def line(self, pts, fill=OUT, k=1.0):
        self.d.line(P(pts, self.ox, self.oy, self.sc), fill=fill, width=self.w(k), joint="curve")
    def arc(self, box, a0, a1, fill=OUT, k=1.0):
        self.d.arc(B(box, self.ox, self.oy, self.sc), a0, a1, fill=fill, width=self.w(k))
    def chord(self, box, a0, a1, fill, outline=OUT, k=1.0):
        self.d.chord(B(box, self.ox, self.oy, self.sc), a0, a1, fill=fill, outline=outline, width=self.w(k) if outline else 0)

def rot(pts, cx, cy, ang):
    a = math.radians(ang); c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]

# ---------------- face ----------------
EXPR = {
    #            eye_open pupil_dx pupil_dy pupil_r  brow_in brow_out  mouth    extras
    "neutral":  (0.75, 0, 2, 15, 0, 0, "flat", ()),
    "tired":    (0.45, 0, 4, 15, 2, -2, "flat", ("bags",)),
    "shocked":  (1.15, 0, 0, 9, -14, -8, "O", ("sweat",)),
    "scared":   (1.0, -6, 3, 11, -10, 6, "wobble", ("sweat", "bags")),
    "smug":     (0.6, 6, 0, 15, 6, -10, "smirk", ()),
    "talk":     (0.8, 0, 2, 15, 0, 0, "open", ()),
    "angry":    (0.7, 0, 2, 14, 12, -8, "grit", ()),
}

def draw_head(pen, cx, cy, expr="neutral", mouth=None, blink=0.0, look=(0, 0), tilt=0.0):
    eo, pdx, pdy, pr, bin_, bout, mshape, extras = EXPR[expr]
    if mouth: mshape = mouth
    eo = eo * (1 - blink)
    pdx += look[0]; pdy += look[1]
    # neck + ears
    pen.rrect((cx - 34, cy + 120, cx + 34, cy + 200), 10, SKIN_D)
    pen.ell((cx - 150, cy - 10, cx - 112, cy + 58), SKIN)
    pen.ell((cx + 112, cy - 10, cx + 150, cy + 58), SKIN)
    # back hair
    pen.ell((cx - 140, cy - 175, cx + 140, cy + 70), HAIR)
    # face
    face = [(cx - 128, cy - 40), (cx - 124, cy + 60), (cx - 96, cy + 128), (cx - 40, cy + 168), (cx, cy + 176),
            (cx + 40, cy + 168), (cx + 96, cy + 128), (cx + 124, cy + 60), (cx + 128, cy - 40), (cx + 100, cy - 120),
            (cx, cy - 150), (cx - 100, cy - 120)]
    pen.poly(face, SKIN)
    # fringe: messy spikes
    fr = [(cx - 142, cy - 10), (cx - 140, cy - 120), (cx - 90, cy - 178), (cx, cy - 196), (cx + 96, cy - 176), (cx + 144, cy - 110),
          (cx + 140, cy - 6), (cx + 118, cy - 70), (cx + 96, cy - 34), (cx + 70, cy - 86), (cx + 40, cy - 40), (cx + 14, cy - 92),
          (cx - 22, cy - 44), (cx - 50, cy - 96), (cx - 84, cy - 46), (cx - 104, cy - 90), (cx - 124, cy - 30)]
    pen.poly(fr, HAIR)
    pen.line([(cx - 60, cy - 150), (cx - 20, cy - 120)], fill=(80, 62, 56), k=0.8)
    pen.line([(cx + 30, cy - 160), (cx + 60, cy - 120)], fill=(80, 62, 56), k=0.8)
    # eyes
    for sx in (-1, 1):
        ex, ey = cx + sx * 56, cy + 28
        hw, hh = 34, max(2.0, 24 * eo)
        if "bags" in extras:
            pen.arc((ex - 30, ey + 6, ex + 30, ey + 34), 20, 160, fill=(170, 120, 110), k=0.9)
        if eo > 0.08:
            pen.ell((ex - hw, ey - hh, ex + hw, ey + hh), (252, 250, 245), k=0.9)
            r = min(pr, hh + 3)
            px, py = ex + pdx, ey + pdy
            pen.ell((px - r, py - r, px + r, py + r), (92, 58, 36), outline=None)
            pen.ell((px - r * 0.5, py - r * 0.5, px + r * 0.5, py + r * 0.5), (24, 16, 14), outline=None)
            pen.ell((px - r * 0.75, py - r * 0.8, px - r * 0.2, py - r * 0.25), (255, 255, 255), outline=None)
            # clip iris overflow by redrawing skin above/below eye when eye is narrow
            if hh < 20:
                pen.chord((ex - hw - 4, ey - hh - 30, ex + hw + 4, ey - hh + 2), 180, 360, SKIN, outline=None)
                pen.chord((ex - hw - 4, ey + hh - 2, ex + hw + 4, ey + hh + 30), 0, 180, SKIN, outline=None)
            pen.arc((ex - hw, ey - hh, ex + hw, ey + hh), 190, 350, fill=OUT, k=1.6)  # upper lid
            pen.arc((ex - hw, ey - hh, ex + hw, ey + hh), 20, 160, fill=OUT, k=0.7)
        else:
            pen.arc((ex - hw, ey - 10, ex + hw, ey + 8), 10, 170, fill=OUT, k=1.4)
        # brows (inner end near the nose)
        bi = ex - sx * 26; bo = ex + sx * 32
        yi = ey - 46 + bin_ * 0.9; yo = ey - 50 + bout * 0.9
        pen.line([(bi, yi), ((bi + bo) / 2, min(yi, yo) - 6), (bo, yo)], fill=HAIR, k=2.6)
    # nose
    pen.line([(cx + 4, cy + 48), (cx - 8, cy + 82), (cx + 8, cy + 86)], fill=SKIN_D, k=1.0)
    # mouth
    my = cy + 124
    if mshape == "flat":
        pen.line([(cx - 24, my), (cx + 24, my + 2)], k=1.2)
    elif mshape == "open":
        pen.chord((cx - 28, my - 12, cx + 28, my + 26), 0, 180, (120, 40, 44), k=1.1)
        pen.line([(cx - 28, my + 7), (cx + 28, my + 7)], k=1.1)
    elif mshape == "mid":
        pen.ell((cx - 20, my - 6, cx + 20, my + 12), (120, 40, 44), k=1.1)
    elif mshape == "O":
        pen.ell((cx - 18, my - 14, cx + 18, my + 24), (110, 36, 40), k=1.1)
    elif mshape == "smirk":
        pen.line([(cx - 26, my + 4), (cx + 4, my + 4), (cx + 30, my - 10)], k=1.3)
    elif mshape == "wobble":
        pen.line([(cx - 28, my + 4), (cx - 14, my - 3), (cx, my + 4), (cx + 14, my - 3), (cx + 28, my + 4)], k=1.2)
    elif mshape == "grit":
        pen.rrect((cx - 30, my - 8, cx + 30, my + 12), 6, (250, 248, 240), k=1.1)
        pen.line([(cx - 28, my + 2), (cx + 28, my + 2)], k=0.8)
    if "sweat" in extras:
        sx_, sy_ = cx + 120, cy - 60
        pen.poly([(sx_, sy_), (sx_ - 12, sy_ + 26), (sx_, sy_ + 36), (sx_ + 12, sy_ + 26)], (170, 220, 250), k=0.8)

# ---------------- body ----------------
def arm(pen, sx, sy, ang_sh, ang_el, sleeve, sleeve_d, cuff=None, bandage=False, side=1, length=1.0):
    """two-segment arm from shoulder (sx,sy); angles in degrees from straight down."""
    L1, L2 = 150 * length, 140 * length
    a1 = math.radians(ang_sh); ex, ey = sx + math.sin(a1) * L1 * side, sy + math.cos(a1) * L1
    a2 = math.radians(ang_sh + ang_el); hx, hy = ex + math.sin(a2) * L2 * side, ey + math.cos(a2) * L2
    def seg(x0, y0, x1, y1, w0, w1, col):
        dx, dy = x1 - x0, y1 - y0; n = math.hypot(dx, dy) or 1; nx, ny = -dy / n, dx / n
        pen.poly([(x0 + nx * w0, y0 + ny * w0), (x1 + nx * w1, y1 + ny * w1), (x1 - nx * w1, y1 - ny * w1), (x0 - nx * w0, y0 - ny * w0)], col)
        pen.ell((x1 - w1, y1 - w1, x1 + w1, y1 + w1), col)
    seg(sx, sy, ex, ey, 40, 34, sleeve)
    seg(ex, ey, hx, hy, 34, 28, sleeve if not bandage else SKIN)
    if bandage:
        for k in range(4):
            t = 0.25 + k * 0.18
            bx, by = ex + (hx - ex) * t, ey + (hy - ey) * t
            pen.line([(bx - 30, by - 6), (bx + 30, by + 6)], fill=(236, 228, 210), k=4.5)
    if cuff:
        pen.ell((hx - 30, hy - 30, hx + 30, hy + 30), cuff)
    pen.ell((hx - 30, hy - 26, hx + 30, hy + 34), SKIN)  # hand
    pen.ell((hx - 14 + side * 22, hy - 16, hx + 14 + side * 22, hy + 14), SKIN)  # thumb
    return hx, hy

def kayra(outfit="hoodie", expr="neutral", mouth=None, blink=0.0, look=(0, 0), arms=((12, 8), (12, 8)), sword=False, w=620, h=1500, scale=1.0):
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pen = Pen(d, 0, 0, scale)
    cx = w / 2 / scale
    hy = 250
    if outfit == "hoodie":
        top, top_d = (64, 92, 84), (48, 70, 64)
        pants, shoe = (58, 70, 96), (230, 230, 228)
    else:
        top, top_d = (196, 176, 140), (168, 148, 112)
        pants, shoe = (104, 78, 58), (70, 50, 38)
    # legs
    for sx in (-1, 1):
        pen.rrect((cx + sx * 64 - 46, 800, cx + sx * 64 + 46, 1260), 22, pants)
        if outfit == "hoodie":
            pen.rrect((cx + sx * 64 - 56, 1235, cx + sx * 64 + 62 * sx if sx > 0 else cx + sx * 64 + 56, 1300), 24, shoe)
            pen.ell((cx + sx * 74 - 64, 1240, cx + sx * 74 + 64, 1306), shoe)
            pen.line([(cx + sx * 74 - 50, 1288), (cx + sx * 74 + 50, 1288)], fill=(200, 60, 60), k=1.2)
        else:
            pen.rrect((cx + sx * 64 - 52, 1150, cx + sx * 64 + 52, 1300), 18, shoe)
            pen.line([(cx + sx * 64 - 52, 1170), (cx + sx * 64 + 52, 1170)], fill=(46, 32, 24), k=1.2)
    # back arm (left side of screen = character's right)
    arm(pen, cx - 120, 500, arms[0][0], arms[0][1], top_d, top_d, side=-1, bandage=(outfit != "hoodie"))
    # torso
    if outfit == "hoodie":
        torso = [(cx - 150, 470), (cx + 150, 470), (cx + 168, 850), (cx - 168, 850)]
        pen.poly(torso, top)
        pen.rrect((cx - 168, 820, cx + 168, 870), 14, top_d)
        pen.poly([(cx - 90, 690), (cx + 90, 690), (cx + 110, 800), (cx - 110, 800)], top_d)  # pocket
        pen.poly([(cx - 70, 450), (cx + 70, 450), (cx + 40, 540), (cx - 40, 540)], top_d)    # hood opening
        for sx in (-1, 1):
            pen.line([(cx + sx * 26, 520), (cx + sx * 30, 640)], fill=(236, 236, 230), k=1.6)
            pen.ell((cx + sx * 30 - 7, 636, cx + sx * 30 + 7, 652), (236, 236, 230), k=0.7)
        pen.ell((cx + 40, 580, cx + 110, 640), (226, 190, 90), k=0.8)  # small game-logo badge
        pen.poly([(cx + 60, 596), (cx + 90, 596), (cx + 75, 626)], (90, 60, 40), outline=None)
    else:
        torso = [(cx - 146, 470), (cx + 146, 470), (cx + 160, 880), (cx + 120, 860), (cx + 90, 900), (cx + 40, 870), (cx, 905),
                 (cx - 50, 872), (cx - 96, 902), (cx - 128, 862), (cx - 160, 880)]  # torn hem
        pen.poly(torso, top)
        pen.poly([(cx - 40, 470), (cx + 40, 470), (cx, 560)], SKIN)  # v-neck
        pen.line([(cx - 40, 470), (cx, 560), (cx + 40, 470)], k=1.0)
        pen.rrect((cx - 160, 740, cx + 160, 772), 8, (120, 90, 60))  # rope belt
        pen.line([(cx + 30, 772), (cx + 20, 840)], fill=(120, 90, 60), k=3)
        for (x0, y0, x1, y1) in [(cx - 110, 560, cx - 80, 600), (cx + 70, 640, cx + 104, 690), (cx - 60, 800, cx - 30, 830)]:
            pen.line([(x0, y0), (x1, y1)], fill=top_d, k=1.4)  # tears / stitches
        pen.poly([(cx + 120, 540), (cx + 140, 560), (cx + 126, 590)], SKIN, k=0.8)  # hole showing skin
    # head
    draw_head(pen, cx, hy, expr, mouth, blink, look)
    # front arm
    hx, hy2 = arm(pen, cx + 120, 500, arms[1][0], arms[1][1], top, top_d, side=1, bandage=(outfit != "hoodie"))
    if sword:
        # rusty, chipped sword held low, tip toward the ground
        bx, by = hx + 4, hy2 + 30
        blade = [(bx - 9, by), (bx + 9, by), (bx + 40, by + 330), (bx + 22, by + 300), (bx + 30, by + 350), (bx + 20, by + 345)]
        pen.poly(blade, (150, 140, 134))
        for k in range(6):
            yy = by + 40 + k * 45; xx = bx + 4 + (yy - by) * 0.09
            pen.ell((xx - 6, yy - 5, xx + 5, yy + 5), (150, 84, 40), outline=None)
        pen.rrect((bx - 44, by - 8, bx + 44, by + 8), 5, (96, 72, 52))
        pen.ell((hx - 30, hy2 - 26, hx + 30, hy2 + 34), SKIN)
    return im.resize((w, h), Image.LANCZOS)

def head_only(expr, mouth=None, w=300, h=330):
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pen = Pen(d, 0, 0, 0.78)
    draw_head(pen, w / 2 / 0.78, 205, expr, mouth)
    return im.resize((w, h), Image.LANCZOS)

if __name__ == "__main__":
    FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    FI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"
    W, H = 1080, 1920
    sheet = Image.new("RGBA", (W, H), (238, 226, 204, 255))
    d = ImageDraw.Draw(sheet)
    # wallpaper dots like the reference
    for y in range(20, H, 46):
        for x in range(20 + (y // 46 % 2) * 23, W, 46):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(220, 204, 178, 255))
    d.text((W / 2, 70), "KAYRA", font=ImageFont.truetype(FB, 64), fill=(52, 38, 34), anchor="mm")
    d.text((W / 2, 130), "21 yaşında · üniversite öğrencisi · Eldoria'da Seviye 1", font=ImageFont.truetype(FI, 30), fill=(90, 70, 60), anchor="mm")
    a = kayra("hoodie", "tired", arms=((6, 6), (6, 6)), scale=0.82, w=520, h=1160)
    b = kayra("tunic", "scared", arms=((8, 8), (10, -6)), sword=True, scale=0.82, w=520, h=1160)
    sheet.alpha_composite(a, (20, 170)); sheet.alpha_composite(b, (540, 170))
    d.text((280, 1340), "Gerçek dünya", font=ImageFont.truetype(FI, 34), fill=(52, 38, 34), anchor="mm")
    d.text((800, 1340), "Eldoria", font=ImageFont.truetype(FI, 34), fill=(52, 38, 34), anchor="mm")
    labels = [("tired", None, "yorgun"), ("shocked", None, "şaşkın"), ("scared", None, "korkmuş"), ("smug", None, "kendinden emin")]
    for k, (e, m, lab) in enumerate(labels):
        hd = head_only(e, m, w=260, h=290)
        x = 10 + k * 268
        sheet.alpha_composite(hd, (x, 1400))
        d.text((x + 130, 1715), lab, font=ImageFont.truetype(FI, 30), fill=(52, 38, 34), anchor="mm")
    d.text((W / 2, 1820), "Konuşurken ağız sesle açılıp kapanır · gözler kırpar", font=ImageFont.truetype(FI, 28), fill=(110, 90, 80), anchor="mm")
    sheet.convert("RGB").save("Kayra Karakter Tasarimi.png")
    print("ok")
