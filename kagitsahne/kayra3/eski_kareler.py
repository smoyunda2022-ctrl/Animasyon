"""Bölüm 2'nin eski motorundan 'önceki bölümde' + seçim kareleri (render/eski/NNNNN.png, B2 zamanı*100)."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
D2 = os.path.join(HERE, "..", "kayra2")
os.chdir(D2); sys.path.insert(0, D2)
import ep2
OUT = os.path.join(HERE, "render", "eski")
FPS = 30
ts = [96.57]  # kart arkası
ts += [96.57 + (n / FPS - 5.99) for n in range(round(5.89 * FPS), round(9.76 * FPS))]
ts += [108.82 + (n / FPS - 9.86) for n in range(round(9.76 * FPS), round(12.79 * FPS))]
ts += [106.0]
part, parts = int(sys.argv[1]), int(sys.argv[2])
for t in ts[part::parts]:
    p = os.path.join(OUT, f"{round(t * 100):05d}.png")
    if not os.path.exists(p):
        Image.fromarray(np.asarray(ep2.frame_at(round(t * 100) / 100))).save(p)
print("ok", part)
