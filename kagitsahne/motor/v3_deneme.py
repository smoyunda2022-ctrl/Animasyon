"""Kayra v3 deneme: pozlar + koşu döngüsü kareleri."""
import sys, math, os
import numpy as np
from PIL import Image
import kagit as K, hacim, kayra3 as K3, b3

def boya3(parcalar, L3, isik=(196, 128, 116), ortam=(74, 56, 78), karsi=(0.7, -0.7)):
    out = np.zeros_like(parcalar[0][1])
    for ad, k, g, R in parcalar:
        hacim.isikla(k, L3, R, isik, ortam, 0.12 if ad not in ("sac",) else 0.3, 20 if ad != "sac" else 40,
                     karsi, (255, 110, 90), 0.55)
        K.doku(k, abs(hash(ad)) % 997, 0.35 if ad in ("bas", "boyun") else 0.8)
        if g > 0:
            hacim.ao(k, out, 0.45, 8)
        K.yapistir(out, k, (6, 5, 6, 0.4) if g > 0 else None)
    return out

def kayra_kare(x, y, s, P, **kw):
    p = K3.kayra3_parcalar(x, y, s, P, **kw)
    L3 = (-0.35, -0.55, 0.76)
    return boya3(p, L3)

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    pozlar = [("dur", "sakin", "duz"), ("sok", "sok", "o"), ("korku", "korku", "titrek"), ("kilic", "kararli", "bagir")]
    ims = []
    for i, (pz, ifd, ag) in enumerate(pozlar):
        t = b3.orman_kizil().copy()
        k = kayra_kare(560, 900, 1.05, K3.poz(pz), ifade=ifd, agiz=ag, bak=(-0.4, 0.1))
        K.yapistir(t, k, (16, 10, 14, 0.5))
        ims.append(b3.son_islem(t, i))
    for i, f in enumerate([0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875]):
        t = b3.orman_kizil().copy()
        k = kayra_kare(560, 900, 1.05, K3.kosu(f), ifade="kararli", agiz="dis")
        K.yapistir(t, k, (16, 10, 14, 0.5))
        ims.append(b3.son_islem(t, i))
    w, h = 360, 640
    S = Image.new("RGB", (w * 4, h * 3))
    for i, im in enumerate(ims):
        S.paste(im.convert("RGB").resize((w, h)), ((i % 4) * w, (i // 4) * h))
    S.save(os.path.join(out, "v3_sayfa.png"))
    ims[1].convert("RGB").save(os.path.join(out, "v3_sok.png"))
