"""Tüplü Damat B2 – kısa/sert kesim (~32 sn): direkt Gülten'le açılır, TV intro, Rıza ve Zeynep yok, kısa kart.

python3 kisa.py ses | still t.. | render  -> render/TUPLU_DAMAT_B2_kisa.mp4
"""
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bolum as B
import motor as M
import sesmotor as S
from motor import W, H, hx, ease, ramp

B.TEMPO = 1.16
B.VP = os.path.join(HERE, "voices_k")
B.SIRA = ["G01", "T02", "N01", "T03", "G02", "T04", "E01", "G03", "T05", "C01", "N02", "G04", "T06"]
B.KART_SES = []
for f in (B.vox, B.bosluklar, B.zarf):
    f.cache_clear()


def zaman():
    t = 0.0
    C, CEK = {}, []
    for k in B.SIRA:
        tv = k.startswith("T")
        bas = t + (0.05 if k == "G01" else (0.2 if tv else 0.06))
        CEK.append((bas - (0.15 if tv else 0.04), B.CEKIM[k], k))
        C[k] = (bas, B.dur(k))
        t = bas + B.dur(k)
    CEK[0] = (0.0, CEK[0][1], CEK[0][2])
    tepki = t + 0.08
    CEK.append((tepki, "tepki", None))
    son = tepki + 0.8
    CEK.append((son, "kart", None))
    return C, CEK, tepki, son, son + 1.6


def son_kart(c, t, t0):
    u = t - t0
    g = cairo.RadialGradient(540, 860, 50, 540, 960, 1100)
    g.add_color_stop_rgb(0, *hx("#8e6bd8")[:3]); g.add_color_stop_rgb(1, *hx("#4b2f8f")[:3])
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for j in range(18):
        a = j * math.pi / 9 + u * 0.3
        c.move_to(540, 900); c.line_to(540 + 1600 * math.cos(a), 900 + 1600 * math.sin(a))
        c.line_to(540 + 1600 * math.cos(a + 0.17), 900 + 1600 * math.sin(a + 0.17)); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.07); c.fill()
    sc = 0.7 + 0.3 * ease(u / 0.25)
    c.save(); c.translate(540, 900); c.scale(sc, sc)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(96)
    for s_, col, y in (("BÖLÜM 3", "#ffffff", -60), ("GECE YARISI", "#7fe9a0", 60)):
        e = c.text_extents(s_); c.move_to(-e.x_advance / 2, y); c.text_path(s_)
        c.set_source_rgba(0.15, 0.05, 0.2, 1); c.set_line_width(14); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*hx(col)); c.fill()
    c.restore()
    M.altyazi(c, "Takip et, kaçırma!", 1250, "#bfe6ff", a=ramp(u, 0.3, 0.5), boyut=46)
    M.filigran(c)


B.son_kart = son_kart


def kare(t):
    s = B.kare(t)
    a = 1 - ramp(t, 3.2, 3.5)
    if a > 0:      # üst kanca bandı: konsepti ilk saniyede anlatır
        c = cairo.Context(s)
        sc = 0.85 + 0.15 * ease(t / 0.2)
        c.save(); c.translate(W / 2, 250); c.scale(sc, sc)
        c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(56)
        for j, (s_, col) in enumerate((("Bu TV yalanları", "#ffffff"), ("ekrana yazıyor!", "#7dff9a"))):
            e = c.text_extents(s_); c.move_to(-e.x_advance / 2, j * 72); c.text_path(s_)
            c.set_source_rgba(0, 0, 0, a); c.set_line_width(12); c.set_line_join(1); c.stroke_preserve()
            c.set_source_rgba(*hx(col, a)); c.fill()
        c.restore()
    return s


def miks(yol):
    C, TEPKI, TOPLAM = B.C, B.TEPKI, B.TOPLAM
    m = S.Miks(TOPLAM)
    S.komik_muzik(m, 0.0, C["T05"][0] - 0.05, 124, 0.15)
    m.put(m.sfx, S.boing(0.4), 0.0, 0.3)
    for i, (t0, cek, k) in enumerate(B.CEK[1:], 1):
        if cek == "kart":
            continue
        if cek == "tv":
            m.put(m.sfx, S.cizirti(0.18, 1.0), t0, 0.28); m.put(m.sfx, S.tik(), t0, 0.6)
        else:
            m.put(m.sfx, S.whoosh(0.22), t0 - 0.1, 0.2, 0.2 * (1 if i % 2 else -1))
    for k in ("T02", "T03", "T04", "T05", "T06"):
        s, d = C[k]
        for j in range(int(d / 0.07)):
            m.put(m.sfx, S.tik(0.02), s + j * 0.07, 0.12, 0.3)
    m.put(m.sfx, S.boing(0.45), C["T04"][0] + C["T04"][1], 0.3)
    m.put(m.sfx, S.gulp(0.3), C["E01"][0] + C["E01"][1] - 0.05, 0.4)
    m.put(m.sfx, S.parilti_ses(0.8), C["G03"][0] + 0.3, 0.3)
    m.put(m.sfx, S.kayit_cizik(0.4), C["T05"][0] - 0.2, 0.6)
    m.put(m.sfx, S.ding(1760, 1.2), C["C01"][0] + 0.05, 0.35)
    m.put(m.sfx, B.cirlak(C["T06"][0] - C["N02"][0]), C["N02"][0], 0.5, 0.3)
    m.put(m.sfx, S.dum_dum(), TEPKI, 0.6)
    m.put(m.sfx, S.parilti_ses(0.6), B.CEK[-1][0], 0.3)
    for k in B.SIRA:
        m.ses(B.vox(k), C[k][0], 1.0 if not k.startswith("T") else 1.4)
    m.yaz(yol)


def kur():
    B.C, B.CEK, B.TEPKI, B.KART, B.TOPLAM = zaman()


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        B.ses_hazirla()
        kur()
        miks(os.path.join(HERE, "render", "audio_kisa.wav"))
        print(f"tepki {B.TEPKI:.2f} toplam {B.TOPLAM:.2f}")
    else:
        kur()
        if cmd == "still":
            os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
            for t in sys.argv[2:]:
                kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"kisa_{float(t):05.2f}.png"))
        elif cmd == "render":
            M.render(kare, B.TOPLAM, os.path.join(HERE, "render", "TUPLU_DAMAT_B2_kisa.mp4"), os.path.join(HERE, "render", "audio_kisa.wav"))
            print("hazır")
