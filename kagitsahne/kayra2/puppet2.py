"""Layered, cached cut-out puppets: Kayra (front / back), the Guard, townsfolk.
Figure units: canvas 620 x 1500, centre x = 310, head centre y = 250."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
import puppet as pp
from puppet import Pen, draw_head, arm, SKIN, SKIN_D, HAIR, OUT

FW, FH, CXU, HYU = 820, 1500, 410, 250

PAL = {
    "hoodie": dict(top=(64, 92, 84), top_d=(48, 70, 64), pants=(58, 70, 96), shoe=(230, 230, 228)),
    "tunic": dict(top=(196, 176, 140), top_d=(168, 148, 112), pants=(104, 78, 58), shoe=(70, 50, 38)),
}

POSES = {  # (back arm), (front arm): (shoulder angle, elbow bend) from straight down
    "rest": ((6, 6), (6, 6)),
    "relaxed": ((8, 10), (10, 14)),
    "look_hands": ((28, -172), (28, -172)),
    "head": ((158, 52), (158, 52)),
    "fist_up": ((8, 8), (60, 100)),
    "point": ((8, 8), (95, -10)),
    "shrug": ((40, -70), (40, -70)),
    "run_a": ((-35, 70), (40, 80)),
    "run_b": ((40, 80), (-35, 70)),
    "reach": ((8, 8), (85, 5)),
    "sword_low": ((8, 8), (10, -6)),
}

def _canvas(w, h, scale):
    S = 3 if scale <= 1.2 else 2
    im = Image.new("RGBA", (int(w * scale * S), int(h * scale * S)), (0, 0, 0, 0))
    pp.S = S
    return im, ImageDraw.Draw(im), S

def _down(im, w, h, scale):
    return im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)

def _legs(pen, outfit, pal, cx, run=0):
    for sx in (-1, 1):
        off = 0
        if run: off = run * sx * 40
        pen.rrect((cx + sx * 64 - 46, 800 - abs(off) * 0.3, cx + sx * 64 + 46, 1260 - (off if off > 0 else 0)), 22, pal["pants"])
        yb = 1260 - (off if off > 0 else 0)
        if outfit == "hoodie":
            pen.ell((cx + sx * 74 - 64, yb - 20, cx + sx * 74 + 64, yb + 46), pal["shoe"])
            pen.line([(cx + sx * 74 - 50, yb + 28), (cx + sx * 74 + 50, yb + 28)], fill=(200, 60, 60), k=1.2)
        else:
            pen.rrect((cx + sx * 64 - 52, yb - 110, cx + sx * 64 + 52, yb + 40), 18, pal["shoe"])
            pen.line([(cx + sx * 64 - 52, yb - 90), (cx + sx * 64 + 52, yb - 90)], fill=(46, 32, 24), k=1.2)

def _torso(pen, outfit, pal, cx):
    if outfit == "hoodie":
        pen.poly([(cx - 150, 470), (cx + 150, 470), (cx + 168, 850), (cx - 168, 850)], pal["top"])
        pen.rrect((cx - 168, 820, cx + 168, 870), 14, pal["top_d"])
        pen.poly([(cx - 90, 690), (cx + 90, 690), (cx + 110, 800), (cx - 110, 800)], pal["top_d"])
        pen.poly([(cx - 70, 450), (cx + 70, 450), (cx + 40, 540), (cx - 40, 540)], pal["top_d"])
        for sx in (-1, 1):
            pen.line([(cx + sx * 26, 520), (cx + sx * 30, 640)], fill=(236, 236, 230), k=1.6)
            pen.ell((cx + sx * 30 - 7, 636, cx + sx * 30 + 7, 652), (236, 236, 230), k=0.7)
        pen.ell((cx + 40, 580, cx + 110, 640), (226, 190, 90), k=0.8)
        pen.poly([(cx + 60, 596), (cx + 90, 596), (cx + 75, 626)], (90, 60, 40), outline=None)
    else:
        pen.poly([(cx - 146, 470), (cx + 146, 470), (cx + 160, 880), (cx + 120, 860), (cx + 90, 900), (cx + 40, 870), (cx, 905),
                  (cx - 50, 872), (cx - 96, 902), (cx - 128, 862), (cx - 160, 880)], pal["top"])
        pen.poly([(cx - 40, 470), (cx + 40, 470), (cx, 560)], SKIN)
        pen.line([(cx - 40, 470), (cx, 560), (cx + 40, 470)], k=1.0)
        pen.rrect((cx - 160, 740, cx + 160, 772), 8, (120, 90, 60))
        pen.line([(cx + 30, 772), (cx + 20, 840)], fill=(120, 90, 60), k=3)
        for (x0, y0, x1, y1) in [(cx - 110, 560, cx - 80, 600), (cx + 70, 640, cx + 104, 690), (cx - 60, 800, cx - 30, 830)]:
            pen.line([(x0, y0), (x1, y1)], fill=pal["top_d"], k=1.4)

def _sword(pen, hx, hy, up=False):
    if up:
        bx, by = hx, hy - 30
        blade = [(bx - 9, by), (bx + 9, by), (bx + 14, by - 320), (bx + 2, by - 300), (bx + 4, by - 345), (bx - 8, by - 330)]
        pen.poly(blade, (150, 140, 134))
        for k in range(6):
            yy = by - 40 - k * 45; pen.ell((bx - 5, yy - 5, bx + 6, yy + 5), (150, 84, 40), outline=None)
        pen.rrect((bx - 44, by - 8, bx + 44, by + 8), 5, (96, 72, 52))
    else:
        bx, by = hx + 4, hy + 30
        blade = [(bx - 9, by), (bx + 9, by), (bx + 40, by + 330), (bx + 22, by + 300), (bx + 30, by + 350), (bx + 20, by + 345)]
        pen.poly(blade, (150, 140, 134))
        for k in range(6):
            yy = by + 40 + k * 45; xx = bx + 4 + (yy - by) * 0.09
            pen.ell((xx - 6, yy - 5, xx + 5, yy + 5), (150, 84, 40), outline=None)
        pen.rrect((bx - 44, by - 8, bx + 44, by + 8), 5, (96, 72, 52))
    pen.ell((hx - 30, hy - 26, hx + 30, hy + 34), SKIN)

def _stick(pen, hx, hy, up=False):
    col, col_d = (110, 78, 52), (84, 58, 40)
    if up:
        pts = [(hx - 12, hy + 20), (hx + 10, hy + 20), (hx + 18, hy - 300), (hx + 4, hy - 310)]
        twig = [(hx + 12, hy - 180), (hx + 70, hy - 240), (hx + 62, hy - 250), (hx + 8, hy - 200)]
    else:
        pts = [(hx - 10, hy - 10), (hx + 10, hy - 14), (hx + 60, hy + 300), (hx + 42, hy + 304)]
        twig = [(hx + 34, hy + 160), (hx + 100, hy + 200), (hx + 96, hy + 212), (hx + 36, hy + 180)]
    pen.poly(pts, col); pen.poly(twig, col_d)
    pen.ell((hx - 30, hy - 26, hx + 30, hy + 34), SKIN)

@lru_cache(maxsize=64)
def kayra_back_layer(outfit, pose, scale, run=0):
    pal = PAL[outfit]; a = POSES[pose]
    im, d, S = _canvas(FW, FH, scale); pen = Pen(d, 0, 0, scale)
    _legs(pen, outfit, pal, CXU, run)
    arm(pen, CXU - 120, 500, a[0][0], a[0][1], pal["top_d"], pal["top_d"], side=-1, bandage=(outfit != "hoodie"))
    _torso(pen, outfit, pal, CXU)
    return _down(im, FW, FH, scale)

@lru_cache(maxsize=64)
def kayra_front_layer(outfit, pose, scale, sword=False):
    pal = PAL[outfit]; a = POSES[pose]
    im, d, S = _canvas(FW, FH, scale); pen = Pen(d, 0, 0, scale)
    hx, hy = arm(pen, CXU + 120, 500, a[1][0], a[1][1], pal["top"], pal["top_d"], side=1, bandage=(outfit != "hoodie"))
    if sword == "stick": _stick(pen, hx, hy, up=(pose in ("fist_up",)))
    elif sword: _sword(pen, hx, hy, up=(pose in ("fist_up",)))
    if pose == "head" or pose == "look_hands":  # second hand also in front of the face/body
        arm(pen, CXU - 120, 500, a[0][0], a[0][1], pal["top"], pal["top_d"], side=-1, bandage=(outfit != "hoodie"))
    return _down(im, FW, FH, scale)

HB = (210, 20, 610, 470)  # head box in figure units
@lru_cache(maxsize=512)
def kayra_head_layer(expr, mouth, blink, look, scale, tears=False):
    w, h = HB[2] - HB[0], HB[3] - HB[1]
    im, d, S = _canvas(w, h, scale); pen = Pen(d, -HB[0] * scale, -HB[1] * scale, scale)
    draw_head(pen, CXU, HYU, expr, mouth, blink, look)
    if tears:
        for sx in (-1, 1):
            ex = CXU + sx * 56
            pen.poly([(ex - 6, HYU + 52), (ex + 6, HYU + 52), (ex + 9, HYU + 110), (ex, HYU + 120), (ex - 9, HYU + 110)], (150, 205, 245), k=0.6)
    return _down(im, w, h, scale)

def kayra(outfit="tunic", pose="rest", expr="neutral", mouth=None, blink=0.0, look=(0, 0), scale=0.6, sword=False, tears=False, run=0):
    q = lambda v: round(v * 4) / 4
    base = kayra_back_layer(outfit, pose, scale, run).copy()
    head = kayra_head_layer(expr, mouth, q(blink), (int(look[0]), int(look[1])), scale, tears)
    base.alpha_composite(head, (int(HB[0] * scale), int(HB[1] * scale)))
    base.alpha_composite(kayra_front_layer(outfit, pose, scale, sword))
    return base

@lru_cache(maxsize=16)
def kayra_back_view(outfit, scale, run=0):
    """Kayra seen from behind (for over-the-shoulder / walking-away shots)."""
    pal = PAL[outfit]
    im, d, S = _canvas(FW, FH, scale); pen = Pen(d, 0, 0, scale); cx = CXU
    _legs(pen, outfit, pal, cx, run)
    for sx in (-1, 1):
        arm(pen, cx + sx * 120, 500, 8, 6, pal["top_d"], pal["top_d"], side=sx, bandage=(outfit != "hoodie"))
    pen.poly([(cx - 150, 470), (cx + 150, 470), (cx + 166, 860), (cx - 166, 860)], pal["top"])
    if outfit == "hoodie":
        pen.poly([(cx - 110, 440), (cx + 110, 440), (cx + 90, 620), (cx, 660), (cx - 90, 620)], pal["top_d"])  # hood down
    else:
        pen.rrect((cx - 160, 740, cx + 160, 772), 8, (120, 90, 60))
        pen.line([(cx - 60, 560), (cx - 20, 640)], fill=pal["top_d"], k=1.4)
    pen.rrect((cx - 34, 380, cx + 34, 470), 10, SKIN_D)
    pen.ell((cx - 150, 220, cx - 112, 288), SKIN); pen.ell((cx + 112, 220, cx + 150, 288), SKIN)
    pen.ell((cx - 140, 70, cx + 140, 410), HAIR)
    for k in range(5):
        x = cx - 100 + k * 50
        pen.line([(x, 120), (x + 14, 250)], fill=(70, 54, 50), k=0.8)
    return _down(im, FW, FH, scale)

# ---------------- the Guard ----------------
STEEL, STEEL_D, CAPE = (150, 156, 170), (110, 116, 132), (140, 38, 44)
GSKIN, GSKIN_D = (214, 160, 124), (184, 130, 98)

def guard_head(pen, cx, cy, expr="smirk", mouth=None, blink=0.0):
    pen.rrect((cx - 40, cy + 120, cx + 40, cy + 210), 10, GSKIN_D)
    face = [(cx - 136, cy - 20), (cx - 130, cy + 80), (cx - 100, cy + 150), (cx - 40, cy + 186), (cx + 40, cy + 186), (cx + 100, cy + 150),
            (cx + 130, cy + 80), (cx + 136, cy - 20)]
    pen.poly(face + [(cx + 120, cy - 60), (cx - 120, cy - 60)], GSKIN)
    # stubble
    for k in range(40):
        a = k / 40 * math.pi; x = cx + math.cos(a) * 100 * (0.6 + 0.4 * ((k * 7) % 5) / 5); y = cy + 120 + math.sin(a) * 50
        pen.ell((x - 2, y - 2, x + 2, y + 2), (150, 110, 90), outline=None)
    laugh = expr == "laugh"
    for sx in (-1, 1):
        ex, ey = cx + sx * 54, cy + 30
        if laugh or blink > 0.7:
            pen.arc((ex - 28, ey - 6, ex + 28, ey + 26), 200, 340, k=1.8)
        else:
            pen.ell((ex - 26, ey - 14, ex + 26, ey + 14), (250, 248, 240), k=0.9)
            pen.ell((ex - 9 + 4 * sx * 0, ey - 9, ex + 9, ey + 9), (60, 70, 90), outline=None)
            pen.ell((ex - 4, ey - 4, ex + 4, ey + 4), (20, 20, 24), outline=None)
            pen.arc((ex - 26, ey - 14, ex + 26, ey + 14), 190, 350, k=1.6)
        by = ey - 40 + (8 if laugh else 0)
        tilt = -12 if expr == "smirk" and sx < 0 else (6 if expr == "smirk" else 0)
        pen.line([(ex - 34, by + tilt * (sx > 0) ), (ex + 34, by + tilt * (sx < 0))], fill=(60, 40, 30), k=3.6)
    pen.line([(cx + 4, cy + 44), (cx - 14, cy + 86), (cx + 10, cy + 92)], fill=GSKIN_D, k=1.4)
    my = cy + 128
    m = mouth or ("laugh" if laugh else "smirk")
    if m in ("laugh", "open"):
        hgt = 46 if m == "laugh" else 30
        pen.chord((cx - 44, my - 14, cx + 44, my + hgt), 0, 180, (110, 34, 38), k=1.2)
        pen.rrect((cx - 34, my - 10, cx + 34, my + 4), 3, (250, 248, 240), outline=None)
    elif m == "mid":
        pen.ell((cx - 26, my - 6, cx + 26, my + 18), (110, 34, 38), k=1.1)
    else:
        pen.line([(cx - 34, my + 6), (cx + 10, my + 6), (cx + 38, my - 8)], k=1.4)
    # big moustache
    pen.poly([(cx - 70, my - 4), (cx - 40, my - 26), (cx, my - 20), (cx + 40, my - 26), (cx + 70, my - 4), (cx + 40, my - 10), (cx, my - 6), (cx - 40, my - 10)], (70, 46, 34), k=1.0)
    # open-faced helmet
    pen.chord((cx - 160, cy - 190, cx + 160, cy + 90), 180, 360, STEEL, k=1.3)
    pen.rrect((cx - 162, cy - 64, cx + 162, cy - 30), 10, STEEL_D, k=1.2)
    for sx in (-1, 1):
        pen.poly([(cx + sx * 150, cy - 40), (cx + sx * 160, cy - 40), (cx + sx * 150, cy + 130), (cx + sx * 124, cy + 120)], STEEL_D, k=1.1)
    pen.rrect((cx - 12, cy - 210, cx + 12, cy - 150), 6, CAPE)
    for k in range(5):
        x = cx - 120 + k * 60
        pen.ell((x - 5, cy - 56, x + 5, cy - 46), (210, 214, 222), outline=None)

@lru_cache(maxsize=256)
def guard(expr="smirk", mouth=None, blink=0.0, scale=0.6, shake=0):
    W_, H_ = 760, 1560
    im, d, S = _canvas(W_, H_, scale); pen = Pen(d, 0, 0, scale); cx = W_ / 2
    # cape behind
    pen.poly([(cx - 190, 470), (cx + 190, 470), (cx + 250, 1260), (cx - 250, 1260)], CAPE)
    # legs
    for sx in (-1, 1):
        pen.rrect((cx + sx * 74 - 54, 860, cx + sx * 74 + 54, 1300), 20, (70, 60, 56))
        pen.rrect((cx + sx * 74 - 62, 1180, cx + sx * 74 + 62, 1340), 18, STEEL_D)
    # spear (behind arm)
    pen.rrect((cx + 236, 120, cx + 254, 1330), 6, (110, 80, 56))
    pen.poly([(cx + 245, 40), (cx + 275, 140), (cx + 245, 160), (cx + 215, 140)], (190, 196, 208))
    # torso armour
    pen.poly([(cx - 190, 470), (cx + 190, 470), (cx + 170, 900), (cx - 170, 900)], STEEL)
    pen.poly([(cx - 150, 500), (cx - 40, 500), (cx - 70, 760), (cx - 140, 720)], (196, 200, 212), outline=None)
    pen.line([(cx, 500), (cx, 880)], fill=STEEL_D, k=1.4)
    pen.rrect((cx - 180, 840, cx + 180, 890), 10, (96, 70, 50))
    pen.ell((cx - 26, 845, cx + 26, 885), (220, 190, 90))
    for sx in (-1, 1):
        pen.ell((cx + sx * 190 - 80, 440, cx + sx * 190 + 80, 560), STEEL_D)
        pen.ell((cx + sx * 190 - 60, 450, cx + sx * 190 + 40, 530), STEEL)
        # arms
        x0 = cx + sx * 200
        pen.rrect((x0 - 44, 520, x0 + 44, 860), 30, STEEL_D)
        pen.ell((x0 - 36, 830, x0 + 36, 910), GSKIN)
    guard_head(pen, cx, 260, expr, mouth, blink)
    return _down(im, W_, H_, scale)

# ---------------- townsfolk extras ----------------
@lru_cache(maxsize=16)
def villager(kind=0, scale=0.4):
    cols = [((120, 80, 70), (96, 60, 52), (60, 50, 44)), ((70, 90, 120), (54, 70, 96), (50, 44, 40)), ((130, 110, 70), (104, 86, 52), (70, 54, 40))][kind % 3]
    W_, H_ = 620, 1500
    im, d, S = _canvas(W_, H_, scale); pen = Pen(d, 0, 0, scale); cx = 310
    for sx in (-1, 1): pen.rrect((cx + sx * 60 - 44, 820, cx + sx * 60 + 44, 1280), 20, cols[2])
    pen.poly([(cx - 140, 470), (cx + 140, 470), (cx + 190, 1180), (cx - 190, 1180)], cols[0])  # robe
    pen.poly([(cx - 140, 470), (cx - 60, 470), (cx - 110, 1180), (cx - 190, 1180)], cols[1], outline=None)
    for sx in (-1, 1): pen.rrect((cx + sx * 170 - 36, 500, cx + sx * 170 + 36, 860), 28, cols[1])
    hair = [(90, 64, 50), (200, 180, 140), (40, 30, 28)][kind % 3]
    pen.ell((cx - 120, 90, cx + 120, 420), SKIN)
    pen.chord((cx - 128, 70, cx + 128, 330), 180, 360, hair)
    for sx in (-1, 1):
        ex = cx + sx * 46; pen.ell((ex - 10, 250, ex + 10, 270), (40, 30, 28), outline=None)
    pen.line([(cx - 20, 350), (cx + 20, 350)], k=1.0)
    return _down(im, W_, H_, scale)

if __name__ == "__main__":
    W, H = 1080, 1920
    sheet = Image.new("RGBA", (W, H), (238, 226, 204, 255))
    poses = ["rest", "look_hands", "head", "fist_up", "point", "shrug", "run_a", "reach"]
    for k, p in enumerate(poses):
        im = kayra("tunic", p, "scared" if p == "head" else "neutral", scale=0.36, sword=(p in ("fist_up", "rest")))
        sheet.alpha_composite(im, ((k % 4) * 270 + 20, (k // 4) * 560 + 10))
    sheet.alpha_composite(kayra_back_view("hoodie", 0.36), (20, 1130))
    sheet.alpha_composite(guard("laugh", scale=0.4), (230, 1120))
    sheet.alpha_composite(guard("smirk", scale=0.4), (530, 1120))
    for k in range(3): sheet.alpha_composite(villager(k, 0.22), (820 + (k % 2) * 120, 1200 + (k // 2) * 340))
    sheet.convert("RGB").save("pose_sheet.png")
    print("ok")

# ---------------- Umay ----------------
U_HAIR, U_HAIR_D = (226, 186, 110), (190, 148, 80)
U_SKIN = (236, 196, 164)
DRESS, DRESS_D, APRON = (92, 128, 104), (70, 100, 80), (236, 228, 206)

def umay_head(pen, cx, cy, expr="whisper", mouth=None, blink=0.0, tears=0):
    # braids behind
    for sx in (-1, 1):
        for k in range(6):
            bx = cx + sx * (128 + k * 4); by = cy + 40 + k * 52
            pen.ell((bx - 26, by - 28, bx + 26, by + 30), U_HAIR, k=0.9)
        pen.rrect((cx + sx * 150 - 14, cy + 340, cx + sx * 150 + 14, cy + 360), 5, (180, 60, 70), k=0.8)
    pen.ell((cx - 136, cy - 160, cx + 136, cy + 60), U_HAIR)
    pen.rrect((cx - 30, cy + 120, cx + 30, cy + 196), 10, U_SKIN)
    face = [(cx - 118, cy - 30), (cx - 112, cy + 70), (cx - 80, cy + 136), (cx - 30, cy + 168), (cx, cy + 172), (cx + 30, cy + 168),
            (cx + 80, cy + 136), (cx + 112, cy + 70), (cx + 118, cy - 30), (cx + 90, cy - 116), (cx, cy - 140), (cx - 90, cy - 116)]
    pen.poly(face, U_SKIN)
    # fringe parted in the middle
    pen.poly([(cx - 126, cy - 10), (cx - 120, cy - 110), (cx - 60, cy - 160), (cx, cy - 150), (cx - 20, cy - 90), (cx - 70, cy - 60), (cx - 104, cy - 20)], U_HAIR)
    pen.poly([(cx + 126, cy - 10), (cx + 120, cy - 110), (cx + 60, cy - 160), (cx, cy - 150), (cx + 20, cy - 90), (cx + 70, cy - 60), (cx + 104, cy - 20)], U_HAIR)
    cry = expr == "cry"
    for sx in (-1, 1):
        ex, ey = cx + sx * 50, cy + 30
        if cry and blink < 0.5:
            pen.ell((ex - 30, ey - 18, ex + 30, ey + 18), (252, 250, 245), k=0.9)
            pen.ell((ex - 14 + 2, ey - 12, ex + 14 + 2, ey + 14), (80, 120, 150), outline=None)
            pen.ell((ex - 6, ey - 4, ex + 6, ey + 8), (20, 20, 24), outline=None)
            pen.ell((ex - 10, ey - 10, ex - 2, ey - 2), (255, 255, 255), outline=None)
            pen.d.rectangle([0, 0, 0, 0])
            pen.line([(ex - 32, ey + 14), (ex + 32, ey + 14)], fill=(250, 250, 255), k=2.2)  # welling tears
            pen.arc((ex - 30, ey - 18, ex + 30, ey + 18), 190, 350, k=1.6)
        elif blink >= 0.6:
            pen.arc((ex - 30, ey - 6, ex + 30, ey + 14), 10, 170, k=1.4)
        else:
            h = 24
            pen.ell((ex - 30, ey - h, ex + 30, ey + h), (252, 250, 245), k=0.9)
            pen.ell((ex - 16, ey - 16, ex + 16, ey + 16), (80, 120, 150), outline=None)
            pen.ell((ex - 7, ey - 7, ex + 7, ey + 7), (20, 20, 24), outline=None)
            pen.ell((ex - 12, ey - 12, ex - 3, ey - 3), (255, 255, 255), outline=None)
            pen.arc((ex - 30, ey - h, ex + 30, ey + h), 190, 350, k=1.6)
        # lashes
        for k in range(3):
            a = math.radians(200 + k * 25 if sx < 0 else 340 - k * 25)
            x0, y0 = ex + math.cos(a) * 30, ey + math.sin(a) * 22
            pen.line([(x0, y0), (x0 + math.cos(a) * 12, y0 + math.sin(a) * 12)], k=1.0)
        # worried brows (inner ends raised)
        bi, bo = ex - sx * 24, ex + sx * 30
        pen.line([(bi, ey - 50), (bo, ey - 34)], fill=U_HAIR_D, k=2.2)
        if tears:
            pen.poly([(ex - 6, ey + 24), (ex + 6, ey + 24), (ex + 8, ey + 24 + 70 * tears), (ex, ey + 34 + 70 * tears), (ex - 8, ey + 24 + 70 * tears)], (150, 205, 245), k=0.6)
    for k in range(6):  # freckles
        for sx in (-1, 1):
            x = cx + sx * (70 + (k % 3) * 12); y = cy + 78 + (k // 3) * 12
            pen.ell((x - 3, y - 3, x + 3, y + 3), (200, 140, 110), outline=None)
    pen.line([(cx + 2, cy + 56), (cx - 6, cy + 80), (cx + 6, cy + 84)], fill=(204, 160, 130), k=1.0)
    for sx in (-1, 1):  # flushed cheeks
        pen.ell((cx + sx * 76 - 22, cy + 90, cx + sx * 76 + 22, cy + 106), (240, 160, 150), outline=None)
    my = cy + 120
    m = mouth or ("wobble" if cry else "small")
    if m == "open":
        pen.chord((cx - 24, my - 10, cx + 24, my + 24), 0, 180, (130, 44, 50), k=1.1)
        pen.line([(cx - 24, my + 7), (cx + 24, my + 7)], k=1.1)
    elif m == "mid":
        pen.ell((cx - 16, my - 6, cx + 16, my + 12), (130, 44, 50), k=1.0)
    elif m == "wobble":
        pen.line([(cx - 22, my + 6), (cx - 11, my), (cx, my + 6), (cx + 11, my), (cx + 22, my + 6)], k=1.2)
    else:
        pen.ell((cx - 8, my - 4, cx + 8, my + 6), (150, 60, 66), k=0.8)

@lru_cache(maxsize=256)
def umay(expr="whisper", mouth=None, blink=0.0, scale=0.6, tears=0.0):
    W_, H_ = 700, 1400
    im, d, S = _canvas(W_, H_, scale); pen = Pen(d, 0, 0, scale); cx = W_ / 2
    for sx in (-1, 1):
        pen.rrect((cx + sx * 44 - 30, 1040, cx + sx * 44 + 30, 1260), 14, U_SKIN)
        pen.rrect((cx + sx * 44 - 40, 1220, cx + sx * 44 + 44, 1290), 18, (110, 80, 60))
    pen.poly([(cx - 110, 440), (cx + 110, 440), (cx + 200, 1080), (cx - 200, 1080)], DRESS)        # dress
    pen.poly([(cx - 80, 600), (cx + 80, 600), (cx + 130, 1050), (cx - 130, 1050)], APRON)           # apron
    pen.poly([(cx - 110, 440), (cx + 110, 440), (cx + 70, 600), (cx - 70, 600)], DRESS_D)            # bodice
    for k in range(3): pen.ell((cx - 6, 470 + k * 40, cx + 6, 482 + k * 40), (236, 228, 206), outline=None)
    for sx in (-1, 1):  # arms bent, holding the flowers at the chest
        pen.rrect((cx + sx * 130 - 34, 460, cx + sx * 130 + 34, 680), 28, DRESS)
        pen.poly([(cx + sx * 130 - 26, 650), (cx + sx * 130 + 26, 680), (cx + sx * 30, 760), (cx + sx * 4, 730)], U_SKIN)
    # wildflower bouquet
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.22
        x1, y1 = cx + math.cos(a) * 150, 760 + math.sin(a) * 150
        pen.line([(cx, 790), (x1, y1)], fill=(80, 120, 70), k=1.4)
        col = [(240, 240, 250), (250, 210, 90), (190, 150, 230), (240, 140, 160)][k % 4]
        pen.ell((x1 - 18, y1 - 18, x1 + 18, y1 + 18), col, k=0.8)
        pen.ell((x1 - 6, y1 - 6, x1 + 6, y1 + 6), (250, 200, 60), outline=None)
    pen.ell((cx - 40, 730, cx + 40, 800), U_SKIN)
    umay_head(pen, cx, 260, expr, mouth, blink, tears)
    return _down(im, W_, H_, scale)
