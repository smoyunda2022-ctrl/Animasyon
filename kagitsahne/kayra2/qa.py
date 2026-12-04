"""QA sheet: frames with the watermark composited and Instagram-covered zones shaded."""
import sys
import numpy as np
from PIL import Image, ImageDraw
import ep5
WM = Image.open("assets/watermark.png")
def qa_frame(t):
    im = Image.fromarray(ep5.frame_at(t)).convert("RGBA")
    w = WM.copy(); a = np.asarray(w.getchannel("A")).astype(np.float32) * 0.8; w.putalpha(Image.fromarray(a.astype(np.uint8)))
    im.alpha_composite(w, (65, 282))
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for box in [(0, 0, 1080, 270), (0, 1248, 1080, 1920), (0, 270, 65, 1248), (960, 270, 1080, 1248)]: d.rectangle(box, fill=(255, 0, 0, 60))
    d.rectangle([0, 270, 1080, 352], outline=(255, 255, 0, 255), width=3)
    im.alpha_composite(ov)
    return im.convert("RGB")
if __name__ == "__main__":
    ts = [float(x) for x in sys.argv[2:]]
    cols = 6; rows = (len(ts) + cols - 1) // cols
    s = Image.new("RGB", (270 * cols, 480 * rows))
    for k, t in enumerate(ts):
        fr = qa_frame(t).resize((270, 480)); d = ImageDraw.Draw(fr); d.text((6, 460), f"{t:.1f}", fill=(255, 255, 0))
        s.paste(fr, ((k % cols) * 270, (k // cols) * 480))
    s.save(sys.argv[1])
