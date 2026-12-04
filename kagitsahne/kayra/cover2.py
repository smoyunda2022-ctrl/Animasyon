"""Episode 1 cover v2: a torn paper page - real world above, Eldoria below, the system's red warning
ribbon across the tear. Rendered at 2x and downscaled. Text inside the 3:4 grid-safe area (y 240..1680)."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
import puppet2 as P2

W, H, SS = 1080, 1920, 2
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f = lambda p, s: ImageFont.truetype(p, int(s * SS))
CW, CH = W * SS, H * SS

def cover_fit(img, w, h, cx=0.5, cy=0.5, zoom=1.0):
    iw, ih = img.size
    sc = max(w / iw, h / ih) * zoom
    im = img.resize((int(iw * sc), int(ih * sc)), Image.LANCZOS)
    x0 = int((im.width - w) * cx); y0 = int((im.height - h) * cy)
    return im.crop((x0, y0, x0 + w, y0 + h))

def torn_line(y_left, y_right, rnd, step=14, amp=16):
    pts = []
    x = 0
    while x <= CW:
        y = y_left + (y_right - y_left) * x / CW + rnd.uniform(-amp, amp) * SS
        pts.append((x, y)); x += rnd.uniform(step * 0.6, step * 1.4) * SS
    pts.append((CW, y_right))
    return pts

def shadow(base, mask, off=(0, 18), blur=22, alpha=170):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sh.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    sh = sh.filter(ImageFilter.GaussianBlur(blur * SS))
    base.alpha_composite(sh, (int(off[0] * SS), int(off[1] * SS)))

def build(path="Kayra Bolum 1 Kapak v2.png"):
    rnd = random.Random(7)
    # ---------- lower layer: Eldoria at night (graveyard) ----------
    low = cover_fit(Image.open("assets/flat_path_notomb.png").convert("RGBA"), CW, CH, 0.45, 0.55, 1.25)
    low = Image.blend(low, Image.new("RGBA", low.size, (10, 6, 30, 255)), 0.25)
    d = ImageDraw.Draw(low)
    # red danger glow behind the stone
    g = Image.new("RGBA", low.size, (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([380 * SS, 1000 * SS, 1180 * SS, 1700 * SS], fill=(220, 40, 40, 120))
    low.alpha_composite(g.filter(ImageFilter.GaussianBlur(110 * SS)))
    # tombstone (big, right)
    tomb = Image.open("assets/flat_tomb_cu.png").convert("RGBA").crop((150, 600, 930, 1620))
    tmask = Image.new("L", tomb.size, 0)
    ImageDraw.Draw(tmask).rounded_rectangle([118, 70, 662, 1000], radius=270, fill=255)
    ImageDraw.Draw(tmask).rectangle([118, 400, 662, 965], fill=255)
    tomb.putalpha(tmask)
    tw = int(560 * SS); tomb = tomb.resize((tw, int(tomb.height * tw / tomb.width)), Image.LANCZOS)
    tx, ty = int(520 * SS), int(905 * SS)
    shadow(low, Image.new("L", low.size, 0) if False else _place_mask(tomb, low.size, tx, ty), (14, 20), 18, 150)
    low.alpha_composite(tomb, (tx, ty))
    # Umay: small, half in the dark beside the stone - the mystery
    um = P2.umay("whisper", None, 0.0, 0.24 * SS)
    um = Image.blend(um, Image.new("RGBA", um.size, (20, 20, 50, 0)), 0.0)
    a = np.asarray(um).astype(np.float32); a[..., :3] *= 0.55; a[..., 2] *= 1.25; um = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    low.alpha_composite(um, (int(940 * SS), int(1230 * SS)))
    # Kayra in Eldoria: scared, hands on his head, front left
    k2 = P2.kayra("tunic", "head", "scared", "wobble", 0.0, (16, -6), 1.12 * SS, False, True)
    shadow(low, _place_mask(k2, low.size, int(-60 * SS), int(1000 * SS)), (10, 16), 16, 140)
    low.alpha_composite(k2, (int(-60 * SS), int(1000 * SS)))

    # ---------- upper layer: the real world (blue monitor light) ----------
    up = cover_fit(Image.open("assets/flat_room.png").convert("RGBA"), CW, CH, 0.55, 0.35, 1.3)
    up = up.filter(ImageFilter.GaussianBlur(5 * SS))
    up = Image.blend(up, Image.new("RGBA", up.size, (30, 60, 140, 255)), 0.35)
    gl = Image.new("RGBA", up.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).ellipse([150 * SS, 380 * SS, 1150 * SS, 1100 * SS], fill=(90, 160, 255, 110))
    up.alpha_composite(gl.filter(ImageFilter.GaussianBlur(90 * SS)))
    k1 = P2.kayra("hoodie", "rest", "smug", None, 0.0, (-10, 4), 1.05 * SS, False, False)
    a = np.asarray(k1).astype(np.float32); a[..., :3] = a[..., :3] * np.array([0.82, 0.9, 1.15]); k1 = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    up.alpha_composite(k1, (int(400 * SS), int(470 * SS)))
    # floating game card "Seviye 87" (what he was)
    card = Image.new("RGBA", (int(330 * SS), int(150 * SS)), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([0, 0, card.width - 1, card.height - 1], 18 * SS, fill=(12, 20, 50, 220), outline=(255, 214, 110, 255), width=4 * SS)
    cd.text((24 * SS, 18 * SS), "KAYRA", font=f(FS, 40), fill=(255, 245, 225))
    cd.text((24 * SS, 76 * SS), "Seviye 87", font=f(FS, 44), fill=(255, 214, 90))
    card = card.rotate(6, expand=True, resample=Image.BICUBIC)
    up.alpha_composite(card, (int(70 * SS), int(690 * SS)))

    # ---------- the tear ----------
    top_edge = torn_line(1120 * SS, 930 * SS, rnd)
    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).polygon([(0, 0), (CW, 0)] + top_edge[::-1], fill=255)
    out = low.copy()
    # paper rim (white torn fibre) under the upper sheet
    rim = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(rim).polygon([(0, 0), (CW, 0)] + [(x, y + rnd.uniform(10, 22) * SS) for x, y in top_edge][::-1], fill=255)
    shadow(out, rim, (0, 22), 20, 200)
    out.paste(Image.new("RGBA", (CW, CH), (244, 236, 218, 255)), (0, 0), rim)
    out.paste(up, (0, 0), mask)

    # ---------- system ribbon across the tear ----------
    rib = Image.new("RGBA", (int(1500 * SS), int(120 * SS)), (0, 0, 0, 0)); rd = ImageDraw.Draw(rib)
    rd.rectangle([0, 0, rib.width, rib.height], fill=(150, 20, 28, 235))
    rd.rectangle([0, 0, rib.width, 6 * SS], fill=(255, 90, 90, 255)); rd.rectangle([0, rib.height - 6 * SS, rib.width, rib.height], fill=(255, 90, 90, 255))
    txt = "⚠  BU DÜNYADA ÖLÜM KALICIDIR  ⚠"
    rd.text((rib.width / 2, rib.height / 2), txt, font=f(FS, 52), fill=(255, 240, 240), anchor="mm")
    rib = rib.rotate(10.0, expand=True, resample=Image.BICUBIC)
    # glitch slices
    ra = np.asarray(rib).copy()
    for _ in range(6):
        y = rnd.randint(0, ra.shape[0] - 30 * SS); hh = rnd.randint(4, 14) * SS
        ra[y:y + hh] = np.roll(ra[y:y + hh], rnd.randint(-30, 30) * SS, axis=1)
    rib = Image.fromarray(ra)
    shadow(out, _place_mask(rib, out.size, int(-210 * SS), int(905 * SS)), (0, 16), 14, 180)
    out.alpha_composite(rib, (int(-210 * SS), int(905 * SS)))

    # ---------- title block (top of the safe area) ----------
    d = ImageDraw.Draw(out)
    tf = f(FB, 210)
    ttl = Image.new("RGBA", out.size, (0, 0, 0, 0)); td = ImageDraw.Draw(ttl)
    td.text((W / 2 * SS, 380 * SS), "KAYRA", font=tf, fill=(255, 220, 140, 255), anchor="mm")
    out.alpha_composite(ttl.filter(ImageFilter.GaussianBlur(26 * SS)))  # glow
    d.text((W / 2 * SS + 8 * SS, 388 * SS), "KAYRA", font=tf, fill=(0, 0, 0, 170), anchor="mm")
    d.text((W / 2 * SS, 380 * SS), "KAYRA", font=tf, fill=(250, 238, 214), anchor="mm", stroke_width=7 * SS, stroke_fill=(50, 24, 20))
    d.rounded_rectangle([395 * SS, 500 * SS, 685 * SS, 568 * SS], 14 * SS, fill=(172, 52, 50), outline=(40, 24, 20), width=4 * SS)
    d.text((W / 2 * SS, 534 * SS), "BÖLÜM 1", font=f(FS, 42), fill=(255, 240, 220), anchor="mm")
    # hook line (bottom of the safe area)
    hk = ["Mezar taşında", "benim adım yazıyordu."]
    y = 1575
    for ln in hk:
        d.text((W / 2 * SS + 5 * SS, (y + 5) * SS), ln, font=f(FI, 64), fill=(0, 0, 0, 190), anchor="mm")
        d.text((W / 2 * SS, y * SS), ln, font=f(FI, 64), fill=(255, 214, 110), anchor="mm", stroke_width=5 * SS, stroke_fill=(40, 16, 10))
        y += 80
    # ---------- finish: vignette, grain, logo ----------
    o = np.asarray(out.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    v = 1 - 0.45 * np.clip(((xx - CW / 2) / (CW * 0.75)) ** 2 + ((yy - CH * 0.5) / (CH * 0.62)) ** 2, 0, 1) ** 1.4
    o *= v[..., None]
    o += np.random.default_rng(3).normal(0, 4, o.shape[:2])[..., None]
    final = Image.fromarray(o.clip(0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS).convert("RGBA")
    wm = Image.open("assets/watermark.png")
    final.alpha_composite(wm, (int(W / 2 - wm.width / 2), 1790))
    final.convert("RGB").save(path, quality=96)
    final.crop((0, 240, 1080, 1680)).resize((360, 480)).convert("RGB").save("cover2_grid.png")

def _place_mask(img, size, x, y):
    m = Image.new("L", size, 0); m.paste(img.getchannel("A"), (x, y)); return m

if __name__ == "__main__":
    build(); print("ok")
