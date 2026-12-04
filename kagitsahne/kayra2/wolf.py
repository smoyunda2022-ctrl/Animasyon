"""Cut-out wolf (faces LEFT). Canvas 1000 x 720 units, paws on y = 640.
wolf(pose, mouth, eye, scale)  pose: stand | growl | crouch | lunge | hurt"""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
import puppet as pp
from puppet import Pen, OUT, rot

WW, WH = 1000, 720
FUR, FUR_D, FUR_L, BELLY = (92, 96, 112), (66, 70, 86), (126, 130, 146), (150, 152, 160)
GROUND = 640

def limb(pen, p0, p1, p2, w0, w1, col, paw=True):
    def seg(a, b, wa, wb):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L
        pen.poly([(a[0] + nx * wa, a[1] + ny * wa), (b[0] + nx * wb, b[1] + ny * wb), (b[0] - nx * wb, b[1] - ny * wb), (a[0] - nx * wa, a[1] - ny * wa)], col)
    seg(p0, p1, w0, (w0 + w1) / 2)
    pen.ell((p1[0] - (w0 + w1) / 2, p1[1] - (w0 + w1) / 2, p1[0] + (w0 + w1) / 2, p1[1] + (w0 + w1) / 2), col)
    seg(p1, p2, (w0 + w1) / 2, w1)
    if paw: pen.ell((p2[0] - w1 * 1.7, p2[1] - w1 * 0.9, p2[0] + w1 * 1.2, p2[1] + w1 * 0.9), col)

POSES = {
    # body centre, body tilt (deg, + = rear up), head centre, head tilt, legs: (hip, knee, paw) x4 [front-far, back-far, front-near, back-near]
    "stand": dict(b=(520, 380), tilt=0, h=(250, 280), ht=0,
                  legs=[((360, 420), (350, 520), (330, GROUND)), ((660, 420), (700, 520), (670, GROUND)),
                        ((390, 430), (380, 530), (370, GROUND)), ((690, 430), (730, 530), (710, GROUND))]),
    "walk_a": dict(b=(520, 385), tilt=0, h=(250, 290), ht=4,
                  legs=[((360, 420), (330, 520), (300, GROUND)), ((660, 420), (720, 520), (720, GROUND)),
                        ((390, 430), (410, 530), (420, GROUND)), ((690, 430), (700, 530), (660, GROUND))]),
    "walk_b": dict(b=(520, 378), tilt=0, h=(250, 284), ht=-2,
                  legs=[((360, 420), (380, 520), (400, GROUND)), ((660, 420), (680, 520), (650, GROUND)),
                        ((390, 430), (350, 530), (320, GROUND)), ((690, 430), (740, 530), (740, GROUND))]),
    "growl": dict(b=(530, 400), tilt=6, h=(250, 340), ht=12,
                  legs=[((370, 440), (340, 530), (310, GROUND)), ((670, 410), (710, 515), (690, GROUND)),
                        ((400, 450), (380, 540), (350, GROUND)), ((700, 420), (745, 525), (725, GROUND))]),
    "crouch": dict(b=(590, 460), tilt=-4, h=(330, 430), ht=16,
                   legs=[((440, 500), (380, 570), (330, GROUND)), ((740, 480), (790, 600), (720, GROUND)),
                         ((470, 505), (410, 580), (370, GROUND)), ((770, 490), (820, 605), (760, GROUND))]),
    "lunge": dict(b=(500, 300), tilt=-18, h=(210, 190), ht=-20,
                  legs=[((330, 395), (250, 420), (170, 430)), ((690, 300), (790, 350), (900, 380)),
                        ((360, 405), (280, 440), (200, 455)), ((720, 310), (820, 370), (930, 400))]),
    "hurt": dict(b=(560, 390), tilt=10, h=(320, 230), ht=-28,
                 legs=[((400, 430), (420, 530), (400, GROUND)), ((700, 400), (720, 510), (700, GROUND)),
                       ((430, 440), (460, 540), (450, GROUND)), ((730, 410), (760, 520), (740, GROUND))]),
}

def _body(pen, b, tilt):
    cx, cy = b
    pts = [(-230, -10), (-200, -70), (-120, -100), (0, -92), (120, -96), (200, -80), (240, -30), (236, 30), (200, 60),
           (100, 58), (0, 70), (-110, 80), (-190, 70), (-236, 40)]
    pts = [(cx + x, cy + y) for x, y in pts]
    pts = rot(pts, cx, cy, tilt)
    pen.poly(pts, FUR)
    belly = rot([(cx - 160, cy + 50), (cx + 120, cy + 44), (cx + 60, cy + 66), (cx - 120, cy + 76)], cx, cy, tilt)
    pen.poly(belly, BELLY, outline=None)
    back = rot([(cx - 150, cy - 96), (cx + 180, cy - 86), (cx + 200, cy - 60), (cx - 120, cy - 70)], cx, cy, tilt)
    pen.poly(back, FUR_D, outline=None)
    # ruff around the neck
    ruff = rot([(cx - 250, cy - 70), (cx - 200, cy - 120), (cx - 170, cy - 80), (cx - 130, cy - 125), (cx - 110, cy - 70),
                (cx - 90, cy + 60), (cx - 150, cy + 100), (cx - 190, cy + 70), (cx - 240, cy + 90), (cx - 250, cy + 20)], cx, cy, tilt)
    pen.poly(ruff, FUR_L)

def _tail(pen, b, tilt, pose, wag=0):
    cx, cy = b
    base = rot([(cx + 230, cy - 40)], cx, cy, tilt)[0]
    up = {"stand": -40, "walk_a": -30, "walk_b": -30, "growl": 10, "crouch": 30, "lunge": -10, "hurt": 60}[pose] + wag * 26
    tip = (base[0] + 200, base[1] + 90 + up)
    mid = (base[0] + 110, base[1] + 10 + up * 0.5)
    pen.poly([(base[0], base[1] - 20), (mid[0], mid[1] - 34), (tip[0], tip[1]), (mid[0] - 10, mid[1] + 30), (base[0] - 10, base[1] + 34)], FUR_D)
    pen.poly([(tip[0] - 50, tip[1] - 30), (tip[0], tip[1]), (tip[0] - 60, tip[1] + 2)], FUR_L, outline=None)

def _head(pen, h, ht, mouth, eye):
    hx, hy = h
    R = lambda pts: rot([(hx + x, hy + y) for x, y in pts], hx, hy, ht)
    # far ear
    pen.poly(R([(30, -70), (70, -160), (100, -60)]), FUR_D)
    # skull + snout
    jaw_drop = {"closed": 0, "snarl": 30, "open": 62}[mouth]
    pen.poly(R([(-60, 10), (-190, 30), (-196, 60 + jaw_drop * 0.9), (-120, 70 + jaw_drop), (-40, 80)]), FUR_D)   # lower jaw
    if jaw_drop:
        pen.poly(R([(-170, 42), (-185, 44 + jaw_drop * 0.8), (-80, 60 + jaw_drop * 0.7), (-60, 40)]), (120, 30, 40), outline=None)
        for k in range(4):  # teeth
            x = -175 + k * 26
            pen.poly(R([(x, 38), (x + 10, 38), (x + 5, 58)]), (240, 236, 226), k=0.5)
            pen.poly(R([(x + 4, 44 + jaw_drop * 0.75), (x + 14, 44 + jaw_drop * 0.75), (x + 9, 26 + jaw_drop * 0.75)]), (240, 236, 226), k=0.5)
    pen.poly(R([(-40, -90), (60, -80), (110, -10), (90, 60), (-40, 80), (-90, 40), (-200, 34), (-214, 10), (-190, -14), (-100, -40)]), FUR)
    pen.poly(R([(-200, 34), (-90, 40), (-40, 80), (-100, 60)]), FUR_L, outline=None)
    pen.ell(R([(-226, -6)])[0] + R([(-188, 26)])[0], (30, 26, 30))  # nose
    if mouth != "closed":  # snarl wrinkles
        for k in range(3): pen.line(R([(-150 + k * 22, -14), (-140 + k * 22, 4)]), fill=FUR_D, k=1.2)
    # near ear
    pen.poly(R([(-10, -70), (10, -170), (60, -80)]), FUR)
    pen.poly(R([(4, -84), (14, -140), (40, -86)]), (150, 100, 110), outline=None)
    # eye (glows)
    ec = {"yellow": (255, 214, 70), "red": (255, 60, 60), "squint": (255, 214, 70)}[eye]
    if eye == "squint":
        pen.line(R([(-70, -40), (-30, -34)]), k=2.2)
    else:
        pen.poly(R([(-86, -46), (-30, -50), (-40, -28), (-80, -26)]), ec, k=1.2)
        pen.ell(R([(-62, -45)])[0] + R([(-50, -31)])[0], (20, 16, 16), outline=None)
    pen.line(R([(-96, -62), (-30, -58)]), k=2.4)  # brow (angry)

@lru_cache(maxsize=64)
def wolf(pose="stand", mouth="closed", eye="yellow", scale=0.6, wag=0):
    P = POSES[pose]
    S = 3 if scale <= 1.0 else 2
    pp.S = S
    im = Image.new("RGBA", (int(WW * scale * S), int(WH * scale * S)), (0, 0, 0, 0))
    pen = Pen(ImageDraw.Draw(im), 0, 0, scale)
    L = P["legs"]
    limb(pen, *L[0], 32, 20, FUR_D); limb(pen, *L[1], 40, 20, FUR_D)
    _tail(pen, P["b"], P["tilt"], pose, wag)
    _body(pen, P["b"], P["tilt"])
    limb(pen, *L[3], 42, 22, FUR); limb(pen, *L[2], 34, 22, FUR)
    _head(pen, P["h"], P["ht"], mouth, eye)
    return im.resize((int(WW * scale), int(WH * scale)), Image.LANCZOS)

if __name__ == "__main__":
    row = Image.new("RGBA", (5 * 520, 400), (40, 60, 50, 255))
    for k, (p, m, e) in enumerate([("stand", "closed", "yellow"), ("growl", "snarl", "yellow"), ("crouch", "snarl", "yellow"), ("lunge", "open", "yellow"), ("hurt", "open", "squint")]):
        row.alpha_composite(wolf(p, m, e, 0.5), (k * 520, 20))
    row.save("out/wolf_check.png")
