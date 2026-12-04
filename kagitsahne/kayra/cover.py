"""Reels cover for Episode 1 (1080x1920; all text inside the centre 3:4 area that the profile grid shows)."""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import puppet2 as P2

W, H = 1080, 1920
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def build(path="Kayra Bolum 1 Kapak.png"):
    bg = Image.open("assets/flat_tomb_cu.png").convert("RGBA")
    img = bg.resize((int(W * 1.25), int(H * 1.25)), Image.LANCZOS).crop((0, 247, W, 247 + H))
    # red danger glow behind the tombstone
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([300, 500, 1100, 1300], fill=(200, 40, 40, 90))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(120)))
    # Kayra, scared, in the foreground
    k = P2.kayra("tunic", "head", "scared", None, 0.0, (14, -4), 1.0, False, False)
    img.alpha_composite(k, (int(190 - k.width / 2), int(1260 - 250 * 1.0)))
    # darken top & bottom for the text
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    for y in range(H):
        a = max(0, 1 - y / 640) * 200 + max(0, (y - 1300) / 620) * 230
        d.line([(0, y), (W, y)], fill=(8, 10, 24, int(min(230, a))))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    # title (inside the 3:4 safe area: y 240..1680)
    d.text((W / 2 + 6, 386), "KAYRA", font=ImageFont.truetype(FB, 190), fill=(0, 0, 0, 160), anchor="mm")
    d.text((W / 2, 380), "KAYRA", font=ImageFont.truetype(FB, 190), fill=(244, 232, 206), anchor="mm", stroke_width=6, stroke_fill=(60, 30, 26))
    d.rounded_rectangle([390, 495, 690, 565], 14, fill=(172, 52, 50), outline=(40, 30, 28), width=4)
    d.text((W / 2, 530), "BÖLÜM 1", font=ImageFont.truetype(FS, 44), fill=(255, 240, 220), anchor="mm")
    # hook line at the bottom of the safe area
    hook = ["Kendi mezarımın", "başında uyandım."]
    y = 1530
    for ln in hook:
        d.text((W / 2 + 4, y + 4), ln, font=ImageFont.truetype(FI, 76), fill=(0, 0, 0, 170), anchor="mm")
        d.text((W / 2, y), ln, font=ImageFont.truetype(FI, 76), fill=(255, 214, 110), anchor="mm", stroke_width=4, stroke_fill=(40, 20, 10))
        y += 96
    # small logo
    wm = Image.open("assets/watermark.png")
    img.alpha_composite(wm, (int(W / 2 - wm.width / 2), 1760))
    img.convert("RGB").save(path, quality=95)

    # preview of how the profile grid crops it (3:4)
    prev = img.crop((0, 240, 1080, 1680)).resize((360, 480))
    prev.convert("RGB").save("cover_grid_preview.png")

if __name__ == "__main__":
    build(); print("ok")
