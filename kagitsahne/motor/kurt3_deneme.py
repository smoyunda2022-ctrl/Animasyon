import sys, os
import numpy as np
from PIL import Image
import kagit as K, kurt3 as W3, b3
from v3_deneme import boya3

def kurt_k(x, y, s, P, **kw):
    w, h = int(1000 * s), int(760 * s); ax, ay = int(380 * s), int(380 * s)
    if kw.get("ters"): ax = w - ax
    p = W3.kurt3_parcalar(ax, ay, s, P, w=w, h=h, **kw)
    k = boya3(p, (-0.35, -0.55, 0.76), isik=(170, 120, 120), ortam=(70, 56, 76))
    return k, ax, ay

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    liste = [("dur", W3.poz("dur")), ("hirla", W3.poz("hirla", goz=None) if False else W3.poz("hirla")),
             ("sinsi", W3.poz("sinsi")), ("koklama", W3.poz("koklama")), ("uluma", W3.poz("uluma")), ("atil", W3.poz("atil"))]
    liste += [(f"yuru{f}", W3.yuru(f)) for f in (0, 0.25, 0.5, 0.75)]
    liste += [(f"galop{f}", W3.dortnala(f)) for f in (0, 0.25, 0.5, 0.75)]
    cw, ch = 540, 420
    S = Image.new("RGB", (cw * 4, ch * 4), (40, 20, 24))
    for i, (ad, P) in enumerate(liste):
        k, ax, ay = kurt_k(0, 0, 0.8, P, goz="kirmizi")
        im = Image.fromarray(K.bitir(K.ustune(np.full_like(k, 0) + np.array([0.25, 0.1, 0.12, 1], np.float32), k)))
        im = im.resize((cw, int(im.height * cw / im.width)))
        S.paste(im, ((i % 4) * cw, (i // 4) * ch))
    S.save(os.path.join(out, "kurt3_sayfa.png"))
