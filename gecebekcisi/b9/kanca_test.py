"""B9 kanca denemesi (3 sn): ikiye bölünmüş ekran, iki anne; kar, rüzgâr, kapı demirleri sarsılıyor."""
import importlib.util
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ortak as O  # noqa: E402
from ortak import M, W, H, dol, kont, elips, yuv, ease, ramp, kisi  # noqa: E402

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402


def _yukle(ad, yol):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


B = _yukle("b1_b9", os.path.join(HERE, "..", "b1", "bolum.py"))
B3 = _yukle("b3_b9", os.path.join(HERE, "..", "b3", "bolum.py"))
B8 = _yukle("b8_b9", os.path.join(HERE, "..", "b8", "bolum.py"))
SR = S.SR
TOPLAM = 3.0
M.KARAKTER["anne_dis"] = dict(M.KARAKTER["anne"], ust="#3b3036")


def kar(c, t, x0, x1, n, seed, hiz, boy, a, ruzgar=220):
    r = np.random.default_rng(seed)
    xs, ys, ph = r.uniform(0, 1, n), r.uniform(0, 1, n), r.uniform(0, 6.3, n)
    w = x1 - x0
    for i in range(n):
        y = (ys[i] * (H + 200) + hiz * t) % (H + 200) - 100
        x = x0 + (xs[i] * (w + 300) + ruzgar * t + 18 * math.sin(t * 2 + ph[i])) % (w + 300) - 150
        g = cairo.RadialGradient(x, y, 0, x, y, boy)
        g.add_color_stop_rgba(0, 0.95, 0.97, 1, a); g.add_color_stop_rgba(1, 0.95, 0.97, 1, 0)
        c.arc(x, y, boy, 0, 6.3); c.set_source(g); c.fill()


def demir_kapi(c, x0, x1, y0, y1, sars):
    c.rectangle(x0, y0 + 60, x1 - x0, 22); dol(c, "#15161a", 4)
    c.rectangle(x0, y1 - 300, x1 - x0, 22); dol(c, "#15161a", 4)
    for i, x in enumerate(np.arange(x0 + 20, x1, 70)):
        dx = sars * math.sin(i * 1.7)
        c.rectangle(x + dx - 9, y0, 18, y1 - y0); dol(c, "#1c1d22", 4)
        c.move_to(x + dx - 18, y0); c.line_to(x + dx, y0 - 50); c.line_to(x + dx + 18, y0); c.close_path(); dol(c, "#1c1d22", 4)
        c.rectangle(x + dx - 3, y0, 4, y1 - y0); c.set_source_rgba(0.55, 0.6, 0.75, 0.35); c.fill()


def sol(c, t):
    """Kapıdaki anne: mezarlık kapısının demirlerini sarsıyor; nefesi YOK."""
    B3.gece_disari(c, 0, 0, 540, H, t, (380, 520))
    kar(c, t, 0, 540, 70, 1, 260, 5, 0.6)
    sars = 7 * math.sin(t * 38) * (0.6 + 0.4 * math.sin(t * 5))
    x, y, s = 270 + sars * 0.6, 1230, 1.25
    a = 0.55 + 0.35 * abs(math.sin(t * 9))
    st = dict(ifade="panik", bak=(0.15, 0), kirp=False, agiz=a, bob=4 * math.sin(t * 20),
              bas_aci=3 * math.sin(t * 13), eller={"sol": (-150, -40), "sag": (150, -40)})
    kisi(c, x, y, s, "anne_dis", st, t)
    demir_kapi(c, 0, 540, 520, H, sars)
    # elleri demirin önünde: tutuşu göstermek için elleri tekrar çiz
    for hx_, hy_ in st["_el"].values():
        elips(c, x + hx_ * s, y + hy_ * s, 30, 34); dol(c, M.KARAKTER["anne"]["ten"], 4)
    kar(c, t, 0, 540, 14, 2, 520, 13, 0.5, 400)
    O.karanlik(c, isiklar=[(270, 950, 640, 0.85), (380, 520, 260, 0.8)], taban=0.82, renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 270, 900, 380, (0.6, 0.7, 1), 0.12)


def sag(c, t):
    """Telefondaki anne: evde, koridorda; yüzü telefon ışığıyla aydınlanıyor."""
    c.save(); c.translate(540, 0)
    B8.ev_ic(c, t)
    yuv(c, 300, 380, 200, 260, 8); dol(c, "#0f1a36", 6)
    c.save(); c.rectangle(306, 386, 188, 248); c.clip(); kar(c, t, 300, 500, 18, 3, 200, 4, 0.7); c.restore()
    x, y, s = 250, 1230, 1.25
    a = 0.5 + 0.4 * abs(math.sin(t * 8 + 1))
    st = dict(ifade="panik", bak=(-0.2, 0), kirp=False, agiz=a, bob=3 * math.sin(t * 14),
              bas_aci=-2 * math.sin(t * 11), eller={"sol": (-110, 380), "sag": (100, -110)})
    kisi(c, x, y, s, "anne", st, t)
    hx_, hy_ = st["_el"]["sag"]
    B8.telefon(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.28, "CEMİL", "00:07")
    c.restore()
    O.karanlik(c, isiklar=[(810, 980, 520, 0.9), (940, 510, 200, 0.6)], taban=0.86, renk=(0.02, 0.01, 0.02))
    O.isik_parla(c, 870, 940, 300, (0.6, 0.85, 1), 0.25 + 0.05 * math.sin(t * 30))


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    dx = 14 * math.exp(-t / 0.15) * math.sin(t * 60) + 3 * math.sin(t * 23)
    dy = 10 * math.exp(-t / 0.15) * math.cos(t * 55)
    z = 1.04 + 0.05 * math.exp(-t / 0.1) + 0.02 * t
    c.save(); c.translate(540 + dx, 960 + dy); c.scale(z, z); c.translate(-540, -960)
    c.save(); c.rectangle(0, 0, 535, H); c.clip(); sol(c, t); c.restore()
    c.save(); c.rectangle(545, 0, 535, H); c.clip(); sag(c, t); c.restore()
    c.restore()
    c.rectangle(533, 0, 14, H); c.set_source_rgb(0.85, 0.05, 0.05); c.fill()
    O.vinyet(c, 0.6); O.gren(c, t, 0.05)
    pul = 1 + 0.08 * math.exp(-t / 0.1)
    c.save(); c.translate(540, 300); c.scale(pul, pul)
    B._buyuk(c, "İKİSİ DE ANNEM.", 0, -50, 86, (1, 1, 1, 1))
    B._buyuk(c, "BİRİ İNSAN DEĞİL.", 0, 60, 76, (0.92, 0.06, 0.05, 1))
    c.restore()
    for xx, tag in ((270, "KAPIDA"), (810, "TELEFONDA")):
        M.altyazi(c, tag, 1720, "#ffd23f", boyut=40)
    M.filigran(c, O.FILIGRAN)
    if t < 0.08:
        B.glitch(s, t, 0.6)
    return s


def ses(yol):
    m = S.Miks(TOPLAM)
    m.put(m.sfx, B.vurgu(2.5, 1.3), 0.0, 1.0)
    m.put(m.sfx, B.zil_ses(1.3), 0.0, 0.8, -0.5)
    r = np.random.default_rng(4)
    t0 = 0.0
    while t0 < 2.9:  # demir şıngırtısı
        n = int(0.09 * SR); tt = np.arange(n) / SR
        x = S.bp(r.standard_normal(n), 1800, 6000) * np.exp(-tt / 0.03) + np.sin(2 * np.pi * 820 * tt) * np.exp(-tt / 0.05) * 0.4
        m.put(m.sfx, x * 0.6, t0, 0.7, -0.6); t0 += 0.12 + 0.05 * r.random()
    m.put(m.sfx, B3.hirilti(3.0), 0.0, 0.2)
    m.put(m.muz, B.drone(3.0, 47, 1.0), 0.0, 0.9)
    m.yaz(yol)


if __name__ == "__main__":
    if sys.argv[1] == "still":
        for t in sys.argv[2:]:
            kare(float(t)).write_to_png(os.path.join(HERE, f"k_{t}.png"))
    else:
        os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
        a = os.path.join(HERE, "render", "kanca_audio.wav"); ses(a)
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "B9_kanca_test.mp4"), a)
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
