"""Kağıt Sahne logo: paper-cut stage with curtains, spotlight and a small cut-out figure."""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
NAVY, NAVY2 = (22, 28, 58), (34, 42, 82)
PAPER, PAPER_D = (240, 228, 204), (214, 198, 168)
RED, RED_D = (172, 52, 50), (132, 36, 38)
GOLD = (255, 210, 120)
OUT = (40, 30, 28)

def torn(cx, cy, r, n=64, amp=0.014, seed=1):
    rnd = random.Random(seed)
    return [(cx + math.cos(a) * r * (1 + rnd.uniform(-amp, amp)), cy + math.sin(a) * r * (1 + rnd.uniform(-amp, amp)))
            for a in [k / n * 2 * math.pi for k in range(n)]]

def layer_shadow(base, shape_fn, off=(0, 14), blur=14, alpha=110):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    shape_fn(d, (0, 0, 0, alpha), off)
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))

def icon(size=2048):
    S = size
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = S / 2
    d.ellipse([0, 0, S, S], fill=NAVY)
    rnd = random.Random(4)
    for _ in range(40):  # stars
        a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(0.55, 0.92) * S / 2
        x, y = c + math.cos(a) * rr, c + math.sin(a) * rr
        if y < c * 1.0:
            s = rnd.choice([4, 5, 7]); d.ellipse([x - s, y - s, x + s, y + s], fill=(230, 230, 245))
    # paper stage (torn circle) with shadow
    R = S * 0.36
    pts = torn(c, c + S * 0.03, R, seed=2)
    layer_shadow(im, lambda dd, col, off: dd.polygon([(x + off[0], y + off[1]) for x, y in pts], fill=col))
    d.polygon(pts, fill=PAPER, outline=OUT, width=int(S * 0.006))
    # stage opening (dark)
    ox0, oy0, ox1, oy1 = c - R * 0.72, c - R * 0.55, c + R * 0.72, c + R * 0.62
    d.rounded_rectangle([ox0, oy0, ox1, oy1], radius=int(R * 0.5), fill=NAVY2, outline=OUT, width=int(S * 0.006))
    d.rectangle([ox0, c, ox1, oy1], fill=NAVY2)
    d.line([(ox0, c), (ox0, oy1)], fill=OUT, width=int(S * 0.006)); d.line([(ox1, c), (ox1, oy1)], fill=OUT, width=int(S * 0.006))
    # spotlight cone
    cone = Image.new("RGBA", im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cone)
    cd.polygon([(c - R * 0.08, oy0 + R * 0.05), (c + R * 0.08, oy0 + R * 0.05), (c + R * 0.42, oy1), (c - R * 0.42, oy1)], fill=GOLD + (110,))
    im.alpha_composite(cone.filter(ImageFilter.GaussianBlur(S * 0.01)))
    # floor
    d.rectangle([ox0, oy1 - R * 0.14, ox1, oy1], fill=(120, 84, 60), outline=OUT, width=int(S * 0.005))
    d.ellipse([c - R * 0.34, oy1 - R * 0.2, c + R * 0.34, oy1 - R * 0.06], fill=(255, 222, 150))
    # little cut-out figure (paper doll) in the light
    fx, fy = c, oy1 - R * 0.13
    h = R * 0.62
    fig = [(fx - h * 0.16, fy), (fx - h * 0.12, fy - h * 0.42), (fx - h * 0.22, fy - h * 0.44), (fx - h * 0.2, fy - h * 0.72),
           (fx - h * 0.08, fy - h * 0.76), (fx + h * 0.08, fy - h * 0.76), (fx + h * 0.2, fy - h * 0.72), (fx + h * 0.22, fy - h * 0.44),
           (fx + h * 0.12, fy - h * 0.42), (fx + h * 0.16, fy)]
    layer_shadow(im, lambda dd, col, off: dd.polygon([(x + 10, y + 6) for x, y in fig], fill=col), blur=6, alpha=90)
    d.polygon(fig, fill=PAPER, outline=OUT, width=int(S * 0.005))
    hr = h * 0.13
    d.ellipse([fx - hr, fy - h * 0.76 - hr * 2.1, fx + hr, fy - h * 0.76 - hr * 0.1], fill=PAPER, outline=OUT, width=int(S * 0.005))
    d.chord([fx - hr * 1.05, fy - h * 0.76 - hr * 2.2, fx + hr * 1.05, fy - h * 0.76 - hr * 0.6], 180, 360, fill=(44, 32, 30))  # hair
    # curtains (paper, scalloped)
    for sx in (-1, 1):
        x_out, x_in = c + sx * R * 0.74, c + sx * R * 0.34
        cur = [(x_out, oy0 - R * 0.02), (x_out, oy1), (x_out + (x_in - x_out) * 0.35, oy1),
               (x_in, c + R * 0.05), (x_in + sx * R * 0.04, oy0 + R * 0.3), (x_in + sx * R * 0.1, oy0)]
        layer_shadow(im, lambda dd, col, off, cur=cur: dd.polygon([(x + sx * 8, y + 10) for x, y in cur], fill=col), blur=10, alpha=100)
        d.polygon(cur, fill=RED, outline=OUT, width=int(S * 0.005))
        for k in range(3):
            t = 0.25 + k * 0.22
            xa = x_out + (x_in - x_out) * t * 0.7
            d.line([(xa, oy0 + R * 0.05), (xa + (x_in - x_out) * 0.25, oy1 - R * 0.05)], fill=RED_D, width=int(S * 0.006))
        d.ellipse([x_in - R * 0.07, c - R * 0.02, x_in + R * 0.07, c + R * 0.12], fill=GOLD, outline=OUT, width=int(S * 0.004))
    # valance
    val = [(ox0 - R * 0.06, oy0 - R * 0.12), (ox1 + R * 0.06, oy0 - R * 0.12), (ox1 + R * 0.06, oy0 + R * 0.08)]
    n = 7
    for k in range(n, -1, -1):
        x = ox0 - R * 0.06 + (ox1 - ox0 + R * 0.12) * k / n
        val.append((x, oy0 + (R * 0.08 if k % 2 == 0 else R * 0.17)))
    d.polygon(val, fill=RED, outline=OUT, width=int(S * 0.005))
    # mask to circle (clean edge)
    mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).ellipse([0, 0, S, S], fill=255)
    im.putalpha(mask)
    return im

def profile(path="Kagit Sahne Profil Fotografi.png"):
    ic = icon(2048).resize((1080, 1080), Image.LANCZOS)
    bg = Image.new("RGB", (1080, 1080), NAVY)
    bg.paste(ic, (0, 0), ic)
    bg.save(path)

def watermark(path="assets/watermark.png", h=96):
    ic = icon(1024).resize((h, h), Image.LANCZOS)
    f = ImageFont.truetype(FB, int(h * 0.36))
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = int(tmp.textlength("@kagitsahne", font=f))
    im = Image.new("RGBA", (h + 16 + tw + 8, h), (0, 0, 0, 0))
    im.alpha_composite(ic, (0, 0))
    d = ImageDraw.Draw(im)
    d.text((h + 16, h / 2), "@kagitsahne", font=f, fill=(255, 255, 255, 235), anchor="lm", stroke_width=3, stroke_fill=(20, 16, 20, 200))
    im.save(path)

if __name__ == "__main__":
    profile(); watermark(); print("ok")
