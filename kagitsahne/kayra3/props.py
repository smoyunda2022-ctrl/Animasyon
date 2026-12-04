"""Props: red potion, Kayra's open hand holding potions, rusty sword lying on the ground, item icons."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
import puppet as pp
from puppet import Pen, OUT, SKIN, SKIN_D, rot

def _cv(w, h, scale, S=3):
    pp.S = S
    im = Image.new("RGBA", (int(w * scale * S), int(h * scale * S)), (0, 0, 0, 0))
    return im, Pen(ImageDraw.Draw(im), 0, 0, scale), S

def _potion(pen, cx, base, s=1.0, level=1.0):
    # flask: round belly + neck + cork
    r = 70 * s
    pen.rrect((cx - 22 * s, base - 2 * r - 70 * s, cx + 22 * s, base - 2 * r + 10 * s), 8 * s, (200, 220, 230))
    pen.ell((cx - r, base - 2 * r, cx + r, base), (200, 220, 230))
    pen.ell((cx - r + 7 * s, base - 2 * r + 7 * s, cx + r - 7 * s, base - 7 * s), (214, 40, 56), outline=None)
    pen.ell((cx - r * 0.55, base - r * 1.55, cx - r * 0.15, base - r * 1.05), (255, 255, 255), outline=None)  # shine
    pen.rrect((cx - 26 * s, base - 2 * r - 100 * s, cx + 26 * s, base - 2 * r - 60 * s), 6 * s, (150, 104, 70))

@lru_cache(maxsize=8)
def potion(scale=1.0, level=1.0):
    im, pen, S = _cv(200, 260, scale)
    _potion(pen, 100, 250, 1.0, level)
    return im.resize((int(200 * scale), int(260 * scale)), Image.LANCZOS)

@lru_cache(maxsize=4)
def hand_potions(n=2):
    """open palm from the bottom of the frame (1080 x 1100), potions standing on it"""
    W, H = 1080, 1100
    im, pen, S = _cv(W, H, 1.0, 2)
    sleeve, sleeve_d = (196, 176, 140), (168, 148, 112)
    # forearm with bandage
    pen.poly([(380, H + 20), (700, H + 20), (680, 820), (420, 820)], sleeve)
    for k in range(4):
        y = 860 + k * 50; pen.poly([(400, y), (690, y - 10), (690, y + 26), (400, y + 36)], (236, 226, 206), k=0.8)
    # palm (seen from above) and fingers
    pen.ell((300, 520, 780, 880), SKIN)
    for k, (fx, fy, ang, ln) in enumerate([(370, 580, -16, 190), (465, 545, -5, 225), (565, 545, 5, 225), (660, 580, 16, 190)]):
        pts = rot([(fx - 42, fy + 40), (fx - 40, fy - ln + 40), (fx - 28, fy - ln + 8), (fx, fy - ln), (fx + 28, fy - ln + 8), (fx + 40, fy - ln + 40), (fx + 42, fy + 40)], fx, fy, ang)
        pen.poly(pts, SKIN)
        mid = rot([(fx - 30, fy - ln * 0.45), (fx + 30, fy - ln * 0.45)], fx, fy, ang); pen.line(mid, fill=SKIN_D, k=1.2)
    pen.poly([(720, 700), (800, 640), (860, 560), (900, 540), (930, 566), (910, 620), (840, 730), (770, 800)], SKIN)  # thumb
    pen.ell((360, 600, 720, 860), SKIN, outline=None)
    pen.arc((380, 640, 700, 840), 200, 340, fill=SKIN_D, k=1.4)
    for k in range(n):
        _potion(pen, 450 + k * 180, 790, 1.15)
    return im.resize((W, H), Image.LANCZOS)

@lru_cache(maxsize=4)
def sword_ground(scale=1.0):
    """rusty sword lying on the ground, seen at an angle"""
    im, pen, S = _cv(700, 260, scale)
    blade = [(150, 150), (590, 92), (650, 104), (594, 120), (156, 176)]
    pen.d.ellipse([60 * scale * S, 170 * scale * S, 660 * scale * S, 240 * scale * S], fill=(0, 0, 0, 90))
    pen.poly(blade, (150, 140, 134))
    for k in range(7):
        x = 200 + k * 55; y = 158 - k * 8
        pen.ell((x - 9, y - 6, x + 9, y + 6), (150, 84, 40), outline=None)
    pen.rrect((128, 120, 150, 210), 6, (96, 72, 52))
    pen.poly([(40, 160), (130, 150), (132, 176), (44, 186)], (82, 58, 40))
    pen.ell((20, 158, 52, 190), (120, 96, 70))
    return im.resize((int(700 * scale), int(260 * scale)), Image.LANCZOS)

if __name__ == "__main__":
    bg = Image.new("RGBA", (1080, 1400), (40, 50, 60, 255))
    bg.alpha_composite(hand_potions(), (0, 300))
    bg.alpha_composite(potion(0.8), (40, 20)); bg.alpha_composite(potion(0.8, 0.3), (220, 20))
    bg.alpha_composite(sword_ground(1.0), (380, 40))
    bg.resize((540, 700)).save("out/props_check.png")
