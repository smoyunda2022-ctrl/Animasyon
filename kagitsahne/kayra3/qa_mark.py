"""watermark + Instagram UI zones over a frame, for checking"""
from PIL import Image, ImageDraw
WM = Image.open("assets/watermark.png").convert("RGBA")
def mark(img):
    img = img.convert("RGBA")
    w = WM.copy(); w.putalpha(w.getchannel("A").point(lambda v: int(v * 0.8))); img.alpha_composite(w, (65, 282))
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rectangle([0, 0, 1080, 270], fill=(255, 0, 0, 40)); d.rectangle([0, 1248, 1080, 1920], fill=(255, 0, 0, 40)); d.rectangle([960, 270, 1080, 1248], fill=(255, 0, 0, 40))
    d.rectangle([65, 270, 960, 352], outline=(255, 255, 0, 200), width=3)
    img.alpha_composite(ov); return img.convert("RGB")
