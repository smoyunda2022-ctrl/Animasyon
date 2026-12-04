"""Kayra v3 hareket denemesi: 6 sn klip (nefes + baş çevirme -> koşuya geçiş -> koşu)."""
import sys, os, math, subprocess
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kayra3"))
import kagit as K, kayra3 as K3, b3
from v3_deneme import boya3
import ep3

W, H, FPS = 1080, 1920, 30
S = 1.05

def kayra_spr(P, **kw):
    w, h = int(860 * S), int(1340 * S)
    ax, ay = int(470 * S), int(660 * S)
    p = K3.kayra3_parcalar(ax, ay, S, P, w=w, h=h, **kw)
    k = boya3(p, (-0.35, -0.55, 0.76))
    k = K.ustune(K.dusen_golge(k, 16, 10, 14, 0.5), k)
    return ep3._kirp(k, ax, ay)

def kare(n):
    t = n / FPS
    if t < 2.4:
        P = K3.poz("dinlen", govde=1 + math.sin(t * 2.2) * 0.8, bas=math.sin(t * 1.3) * 8,
                   f_omuz=4 + math.sin(t * 2.2) * 1.5)
        bak = (-0.6 + 0.9 * (0.5 + 0.5 * math.sin(t * 1.3)), 0.1)
        kw = dict(ifade="sakin" if t < 1.4 else "korku", agiz="duz", bak=bak, kapali=ep3.goz_kirp(t, 1))
        bg_dx = 0
    else:
        f = ep3.ease(ep3.ramp(t, 2.4, 2.9))
        P = K3.karis(K3.poz("korku"), K3.kosu((t - 2.4) / 0.66), f) if f < 1 else K3.kosu((t - 2.4) / 0.66)
        kw = dict(ifade="kararli", agiz="dis", bak=(-0.6, 0.1))
    F = ep3.bg_kosu().copy() if t >= 2.9 else b3.orman_kizil().copy()
    ep3.paste(F, kayra_spr(P, **kw), 560, 1020)
    if t >= 2.9:
        x = ((t - 2.9) * 1300 + 900) % 3200 - 400
        ep3.paste(F, ep3.govde_spr(90, 1), x, 0)
    ep3.kul(F, t, 6)
    return np.asarray(ep3.post(F, n))

def parca(a):
    n0, n1, i = a
    return i, [kare(n) for n in range(n0, n1)]

if __name__ == "__main__":
    out = sys.argv[1]
    N = 6 * FPS
    parts = [(k * N // 4, (k + 1) * N // 4, k) for k in range(4)]
    with Pool(4) as p:
        res = dict(p.map(parca, parts))
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for k in range(4):
        for fr in res[k]:
            pr.stdin.write(fr.tobytes())
    pr.stdin.close(); pr.wait()
    print("ok")
