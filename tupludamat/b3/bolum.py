"""Tüplü Damat – Bölüm 3 "Gece Yarısı".

python3 bolum.py ses          -> sesler işlenir (voices_p/), render/audio.wav
python3 bolum.py still t ...  -> kontrol/k_<t>.png
python3 bolum.py render       -> render/TUPLU_DAMAT_B3.mp4
"""
import functools
import math
import os
import random
import subprocess
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import motor as M
from motor import W, H, FPS, hx, dol, kont, elips, yuv, koyu, ease, ramp, kisi
import sesmotor as S

TEMPO = 1.08
# kod: (konuşan, metin, iç duraklamada bölünen parçalar)
LINES = {
    "T01": ("tv", "Bu evde herkes yalan söyler. Bir tek ben söylemem.", ["Bu evde herkes yalan söyler.", "Bir tek ben söylemem."]),
    "N01": ("nermin", "Baklavayı kendi ellerimle yaptım, damadım!", None),
    "T02": ("tv", "Pastaneden aldı. Kutusu çöpte.", ["PASTANEDEN ALDI.", "KUTUSU ÇÖPTE."]),
    "E01": ("emre", "Bu televizyon... ne diyor?", None),
    "R01": ("riza", "Haberleri izliyorum, damat.", None),
    "N02": ("nermin", "Zeynep'ciğim, Emre çok iyi çocuk, maşallah.", ["Zeynep'ciğim,", "Emre çok iyi çocuk, maşallah."]),
    "T03": ("tv", "3 ay dayanmaz.", ["3 AY DAYANMAZ."]),
    "E02": ("emre", "Hehe... sağ olun, anneciğim.", ["Hehe...", "Hehe... sağ olun, anneciğim."]),
    "Z01": ("zeynep", "Annem seni çok sevdi, Emre!", None),
    "T04": ("tv", "Doğru.", ["DOĞRU."]),
    "C01": ("ece", "Enişte, baklavayı yemiyor musun?", None),
    "N03": ("nermin", "Beğenmedin mi yoksa, damadım?", None),
    "E03": ("emre", "Yok yok! Çok güzel olmuş!", None),
    "T05": ("tv", "Damat da yalan söyledi.", ["DAMAT DA", "YALAN SÖYLEDİ."]),
    "T06": ("tv", "Gelecek bölüm... damadın annesi yemeğe geliyor.", ["Gelecek bölüm...", "Damadın annesi yemeğe geliyor."]),
    "T07": ("tv", "Herkes yalan söyleyecek.", None),
}
KART_SES = ["T06", "T07"]
SIRA = ["T01", "N01", "T02", "E01", "R01", "N02", "T03", "E02", "Z01", "T04", "C01", "N03", "E03", "T05"]
VP = os.path.join(HERE, "voices_p")


# ================================================================ ses hazırlığı
def _konusma_araligi(x, sr):
    hop = sr // 50
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)])
    on = np.where(e > e.max() * 0.06)[0]
    a, b = on[0] / 50, (on[-1] + 1) / 50
    bos = []
    prev = on[0]
    for i in on[1:]:
        if i - prev > 12:
            bos.append(((prev + 1) / 50, i / 50))
        prev = i
    return a, b, bos


def ses_hazirla():
    os.makedirs(VP, exist_ok=True)
    bilgi = {}
    for k in SIRA + KART_SES:
        src = os.path.join(HERE, "voices", k + ".mp3")
        x = S.load(src)
        a, b, bos = _konusma_araligi(x, S.SR)
        a0, b0 = max(0, a - 0.04), b + 0.1
        if k.startswith("T"):
            af = ("highpass=f=240,lowpass=f=3900,acompressor=threshold=-20dB:ratio=3:attack=3:release=60,"
                  "aecho=0.6:0.35:14|31:0.18|0.1")
        else:
            af = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70,aecho=0.7:0.3:22:0.1"
        out = os.path.join(VP, k + ".wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={TEMPO},{af}", "-ac", "1", "-ar", str(S.SR), out], check=True)
        bilgi[k] = [((p0 - a0) / TEMPO, (p1 - a0) / TEMPO) for p0, p1 in bos]
    import json
    json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    return x / (np.abs(x).max() + 1e-9) * 0.9


@functools.lru_cache(None)
def bosluklar():
    import json
    return json.load(open(os.path.join(VP, "bosluk.json")))


def dur(k):
    return len(vox(k)) / S.SR


@functools.lru_cache(None)
def zarf(k):
    """Kare başına ağız açıklığı 0..1."""
    x = vox(k)
    hop = S.SR // FPS
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ref = np.percentile(e[e > 0.02], 90) if (e > 0.02).any() else 1
    v = np.clip((e / ref - 0.12) / 0.8, 0, 1)
    sm = np.copy(v)
    for i in range(1, len(v)):
        sm[i] = max(v[i], sm[i - 1] * 0.55)
    return sm


# ================================================================ zaman çizelgesi
def zaman():
    t = 0.0
    C, CEK = {}, []      # CEK: (t, çekim adı, satır)
    on = {"T01": 0.5}
    for k in SIRA:
        tv = k.startswith("T")
        gap = 0.32 if tv else 0.14
        if k == "T01":
            gap = 0.5
        bas = t + gap
        CEK.append((bas - (0.3 if tv and k != "T01" else (0.5 if k == "T01" else 0.08)), CEKIM[k], k))
        C[k] = (bas, dur(k))
        t = bas + dur(k)
    CEK[0] = (0.0, CEK[0][1], CEK[0][2])
    tepki = t + 0.15
    CEK.append((tepki, "tepki", None))
    son = tepki + 1.0
    CEK.append((son, "kart", None))
    C["T06"] = (son + 0.5, dur("T06"))
    C["T07"] = (sum(C["T06"]) + 0.4, dur("T07"))
    return C, CEK, tepki, son, sum(C["T07"]) + 1.4


CEKIM = {"T01": "tv", "N01": "genis", "T02": "tv", "E01": "emre", "R01": "riza", "N02": "ikili", "T03": "tv",
         "E02": "emre", "Z01": "zeynep", "T04": "tv", "C01": "ece", "N03": "nermin", "E03": "emre", "T05": "tv"}


def aktif(t, k):
    s, d = C[k]
    return s <= t < s + d


def agiz(t, k):
    if k is None or k not in C:
        return 0.0
    s, d = C[k]
    if not (s <= t < s + d):
        return 0.0
    z = zarf(k)
    i = int((t - s) * FPS)
    return float(z[min(i, len(z) - 1)])


def parca_metin(t, k):
    s, d = C[k]
    _, metin, parcalar = LINES[k]
    if not parcalar:
        return metin
    bl = bosluklar().get(k, [])
    sinir = [s + (b0 + b1) / 2 for b0, b1 in bl]
    i = sum(1 for x in sinir if t >= x)
    return parcalar[min(i, len(parcalar) - 1)]


# ================================================================ dünya
YEMEK_Y = 1400      # masa üst kenarı
OMUZ_Y = 1170
POS = {"ece": (150, OMUZ_Y, 0.98), "emre": (405, OMUZ_Y, 1.0), "zeynep": (660, OMUZ_Y, 0.98), "nermin": (915, 1085, 1.03),
       "riza": (1570, 1165, 1.0)}
TV = (1860, 880, 2230, 1262)          # TV gövdesi
EKRAN = (1886, 910, 2140, 1172)


def bas_y(ad):
    x, y, s = POS[ad]
    return y - 160 * s


@functools.lru_cache(None)
def _arka_plan_cache():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 2400, 2000)
    c = cairo.Context(s)
    _arka_plan(c)
    return s


def _arka_plan(c):
    # duvar + çizgili duvar kağıdı
    c.rectangle(0, 0, 2400, 1090); c.set_source_rgba(*hx("#f6d98f")); c.fill()
    for x in range(0, 2400, 70):
        c.rectangle(x, 0, 26, 1090); c.set_source_rgba(1, 1, 1, 0.16); c.fill()
    for x in range(35, 2400, 140):
        for y in range(60, 1050, 120):
            elips(c, x + 13, y, 7, 7); c.set_source_rgba(0.85, 0.6, 0.35, 0.25); c.fill()
    c.rectangle(0, 0, 2400, 40); dol(c, "#e8c070", 3)
    # lambri
    c.rectangle(0, 1090, 2400, 310); dol(c, "#a3dac4", 3)
    c.rectangle(0, 1078, 2400, 26); dol(c, "#7cbfa6", 3)
    for x in range(40, 2400, 220):
        yuv(c, x, 1135, 170, 220, 10); c.set_source_rgba(*koyu("#a3dac4", 0.9)); c.set_line_width(5); c.stroke()
    # zemin
    c.rectangle(0, 1400, 2400, 600); dol(c, "#b97c4c", 3)
    for y in range(1430, 2000, 60):
        c.move_to(0, y); c.line_to(2400, y); c.set_source_rgba(0.45, 0.25, 0.12, 0.5); c.set_line_width(3); c.stroke()
    # pencere (yemek alanı)
    x0, y0, x1, y1 = 110, 290, 430, 760
    c.rectangle(x0 - 16, y0 - 16, x1 - x0 + 32, y1 - y0 + 32); dol(c, "#ffffff", 4)
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgb(0, *hx("#9fd6f5")[:3]); g.add_color_stop_rgb(1, *hx("#d9f1fb")[:3])
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source(g); c.fill_preserve(); kont(c, 4)
    for (cx, cy) in ((200, 380), (330, 470)):
        for dx, r in ((-30, 28), (0, 38), (32, 26)):
            elips(c, cx + dx, cy, r, r * 0.8); c.set_source_rgb(1, 1, 1); c.fill()
    c.move_to((x0 + x1) / 2, y0); c.line_to((x0 + x1) / 2, y1); c.move_to(x0, (y0 + y1) / 2); c.line_to(x1, (y0 + y1) / 2)
    c.set_source_rgb(1, 1, 1); c.set_line_width(14); c.stroke()
    for sx, xx in ((-1, x0 - 30), (1, x1 + 30)):
        c.move_to(xx - 50 * (sx < 0) - 10, y0 - 40); c.line_to(xx + 50 * (sx > 0) + 10, y0 - 40)
        c.curve_to(xx + sx * 40, 560, xx - sx * 10, 640, xx + sx * 20, y1 + 60); c.line_to(xx - sx * 60, y1 + 60)
        c.curve_to(xx - sx * 50, 640, xx - sx * 60, 400, xx - 50 * (sx < 0) - 10, y0 - 40); c.close_path(); dol(c, "#d9534f")
    c.rectangle(x0 - 90, y0 - 58, x1 - x0 + 180, 22); dol(c, "#8a5a3a", 3)
    # tablo
    c.rectangle(620, 380, 280, 210); dol(c, "#d9a441", 5)
    c.rectangle(642, 402, 236, 166); c.set_source_rgba(*hx("#bfe3f0")); c.fill()
    c.move_to(642, 568); c.line_to(700, 470); c.line_to(750, 520); c.line_to(810, 440); c.line_to(878, 540); c.line_to(878, 568)
    c.close_path(); dol(c, "#6aa86a", 3)
    elips(c, 840, 430, 18, 18); c.set_source_rgba(*hx("#ffd23f")); c.fill()
    # duvar saati
    elips(c, 1030, 330, 62, 62); dol(c, "#ffffff", 6)
    for k in range(12):
        a = k * math.pi / 6
        c.move_to(1030 + 48 * math.cos(a), 330 + 48 * math.sin(a)); c.line_to(1030 + 54 * math.cos(a), 330 + 54 * math.sin(a)); kont(c, 3)
    c.move_to(1030, 330); c.line_to(1030, 292); c.move_to(1030, 330); c.line_to(1058, 340); kont(c, 5)
    # tavan lambası
    c.move_to(540, 0); c.line_to(540, 150); kont(c, 4)
    c.move_to(470, 230); c.curve_to(480, 150, 600, 150, 610, 230); c.close_path(); dol(c, "#e95f5f")
    # oturma alanı: aile fotoğrafı
    c.rectangle(1300, 360, 200, 250); dol(c, "#8a5a3a", 5)
    c.rectangle(1318, 378, 164, 214); c.set_source_rgba(*hx("#f3e6c8")); c.fill()
    for k, (xx, col) in enumerate(((1360, "#7b4aa0"), (1440, "#8a6a4a"))):
        elips(c, xx, 470, 26, 28); dol(c, "#e8b48e", 3)
        c.rectangle(xx - 32, 500, 64, 92); dol(c, col, 3)
    # ayaklı lamba
    c.move_to(1230, 1400); c.line_to(1230, 650); kont(c, 8)
    c.move_to(1170, 650); c.line_to(1290, 650); c.line_to(1260, 560); c.line_to(1200, 560); c.close_path(); dol(c, "#f2c14e")
    # TV dolabı + dantel
    c.rectangle(1820, 1262, 440, 300); dol(c, "#8b5a35", 4)
    c.rectangle(1840, 1300, 190, 240); c.set_source_rgba(*koyu("#8b5a35", 0.85)); c.fill_preserve(); kont(c, 3)
    c.rectangle(2050, 1300, 190, 240); c.set_source_rgba(*koyu("#8b5a35", 0.85)); c.fill_preserve(); kont(c, 3)
    for xx in (2010, 2070):
        elips(c, xx, 1420, 8, 8); dol(c, "#e8c27a", 2)
    c.move_to(1880, 1262)
    for k in range(10):
        c.arc(1900 + k * 38, 1262, 19, 0, math.pi)
    c.set_source_rgb(1, 1, 1); c.fill()
    # koltuk (Rıza): arka yaslanma
    yuv(c, 1360, 930, 420, 560, 80); dol(c, "#4f8a6b", 4)
    yuv(c, 1395, 965, 350, 470, 60); c.set_source_rgba(*koyu("#4f8a6b", 0.88)); c.fill()
    for xx in range(1430, 1740, 70):
        for yy in range(1010, 1400, 90):
            elips(c, xx, yy, 5, 5); c.set_source_rgba(0.2, 0.35, 0.25, 0.6); c.fill()


def koltuk_on(c):
    for x0 in (1330, 1700):
        yuv(c, x0, 1240, 110, 300, 40); dol(c, "#5c9a79", 4)
    yuv(c, 1390, 1380, 380, 160, 30); dol(c, "#4f8a6b", 4)


def tv_govde(c, t, guc):
    x0, y0, x1, y1 = TV
    for (ax, ay) in ((1960, 700), (2140, 720)):
        c.move_to(2045, 880); c.line_to(ax, ay); kont(c, 7)
        elips(c, ax, ay, 12, 12); dol(c, "#e04b3a", 3)
    c.arc(2045, 884, 38, math.pi, 0); dol(c, "#5a3a26")
    yuv(c, x0, y0, x1 - x0, y1 - y0, 40); dol(c, "#8b5a35", 6)
    yuv(c, x0 + 14, y0 + 14, x1 - x0 - 28, y1 - y0 - 28, 30); c.set_source_rgba(*hx("#a8703f")); c.fill()
    for k in range(5):
        c.move_to(x0 + 20, y0 + 40 + k * 70); c.curve_to(x0 + 150, y0 + 30 + k * 70, x0 + 250, y0 + 55 + k * 70, x1 - 20, y0 + 40 + k * 70)
        c.set_source_rgba(0.35, 0.2, 0.1, 0.25); c.set_line_width(3); c.stroke()
    ex0, ey0, ex1, ey1 = EKRAN
    yuv(c, ex0 - 12, ey0 - 12, ex1 - ex0 + 24, ey1 - ey0 + 24, 34); dol(c, "#3b2a22", 4)
    for k, yy in enumerate((960, 1050)):
        elips(c, 2185, yy, 26, 26); dol(c, "#e8c27a", 4)
        a = 0.8 + k + (0.3 * math.sin(t * 2) if k == 0 else 0)
        c.move_to(2185, yy); c.line_to(2185 + 18 * math.cos(a), yy + 18 * math.sin(a)); kont(c, 5)
    for k in range(4):
        c.move_to(2162, 1110 + k * 18); c.line_to(2208, 1110 + k * 18); kont(c, 5)
    elips(c, 2185, 1200, 8, 8); c.set_source_rgba(1, 0.2, 0.15, 0.4 + 0.6 * guc); c.fill()


@functools.lru_cache(None)
def _gurultu(k):
    r = np.random.default_rng(k)
    a = (r.random((66, 64)) * 255).astype(np.uint8)
    rgb = np.zeros((66, 64, 4), np.uint8)
    rgb[..., 0] = a; rgb[..., 1] = a; rgb[..., 2] = a; rgb[..., 3] = 255
    s = cairo.ImageSurface.create_for_data(memoryview(rgb.copy()), cairo.FORMAT_RGB24, 64, 66, 64 * 4)
    return s, rgb


def _ekran_icerik(c, t, mod, k=None):
    """mod: 'kapali', 'cizirti', 'spiker', 'yazi'."""
    ex0, ey0, ex1, ey1 = EKRAN
    w, h = ex1 - ex0, ey1 - ey0
    c.save()
    yuv(c, ex0, ey0, w, h, 26); c.clip()
    g = cairo.RadialGradient((ex0 + ex1) / 2, (ey0 + ey1) / 2, 20, (ex0 + ex1) / 2, (ey0 + ey1) / 2, 200)
    if mod == "kapali":
        g.add_color_stop_rgb(0, 0.18, 0.22, 0.2); g.add_color_stop_rgb(1, 0.06, 0.08, 0.07)
    else:
        g.add_color_stop_rgb(0, 0.14, 0.32, 0.2); g.add_color_stop_rgb(1, 0.03, 0.1, 0.06)
    c.rectangle(ex0, ey0, w, h); c.set_source(g); c.fill()
    if mod == "cizirti":
        s, _ = _gurultu(int(t * 30) % 12)
        c.save(); c.translate(ex0, ey0); c.scale(w / 64, h / 66)
        p = cairo.SurfacePattern(s); p.set_filter(cairo.FILTER_NEAREST); c.set_source(p); c.paint_with_alpha(0.85); c.restore()
    elif mod == "spiker":
        c.rectangle(ex0, ey0 + h * 0.72, w, h * 0.28); c.set_source_rgba(0.1, 0.25, 0.15, 1); c.fill()   # masa
        st = dict(ifade="bos", agiz=agiz(t, k), kirp=(t * 0.37 % 1) < 0.05)
        kisi(c, (ex0 + ex1) / 2, ey0 + h * 0.62, 0.36, "spiker", st, t)
        c.rectangle(ex0, ey0 + h * 0.74, w, h * 0.26); c.set_source_rgba(0.1, 0.25, 0.15, 1); c.fill()
        c.rectangle(ex0, ey0 + h * 0.8, w, 30); c.set_source_rgba(*hx("#c0392b")); c.fill()
        c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(17)
        c.move_to(ex0 + 10, ey0 + h * 0.8 + 21); c.set_source_rgb(1, 1, 1); c.show_text("SON DAKİKA · GERÇEK KANALI")
        c.rectangle(ex0, ey0, w, h); c.set_source_rgba(0.55, 1.0, 0.7, 0.18); c.fill()
    elif mod == "yazi":
        s, d = C[k]
        satirlar = LINES[k][2]
        hepsi = " ".join(satirlar)
        bl = bosluklar().get(k, [])
        # parça parça daktilo: her parça kendi süresinde yazılır
        sinir = [s] + [s + (b0 + b1) / 2 for b0, b1 in bl] + [s + d]
        c.rectangle(ex0, ey0, w, 34); c.set_source_rgba(0.1, 0.5, 0.25, 1); c.fill()
        c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(18)
        c.move_to(ex0 + 12, ey0 + 23); c.set_source_rgb(0.85, 1, 0.9); c.show_text("KANAL 0")
        c.move_to(ex1 - 70, ey0 + 23); c.show_text("20:31")
        c.select_font_face("DejaVu Sans Mono", 0, 1); fs = 30 if max(len(x) for x in satirlar) <= 14 else 26
        c.set_font_size(fs)
        n = len(satirlar); lh = fs * 1.35
        y = (ey0 + 34 + ey1) / 2 - lh * n / 2 + fs * 0.85
        for i, sat in enumerate(satirlar):
            p0 = sinir[min(i, len(sinir) - 2)]
            p1 = p0 + max(0.25, min(0.9, (sinir[min(i + 1, len(sinir) - 1)] - p0) * 0.75))
            if len(bl) + 1 < n:      # bölünmemiş satırlar: süreye eşit yay
                p0 = s + d * i / n * 0.8; p1 = p0 + d / n * 0.7
            u = ramp(t, p0, p1)
            gor = sat[:int(round(len(sat) * u))]
            e = c.text_extents(sat)
            x = (ex0 + ex1) / 2 - e.x_advance / 2
            c.move_to(x, y + i * lh); c.text_path(gor)
            c.set_source_rgba(0.4, 1, 0.6, 0.35); c.set_line_width(6); c.stroke_preserve()
            c.set_source_rgb(0.75, 1, 0.82); c.fill()
            if 0 < u < 1 and int(t * 8) % 2 == 0:
                ce = c.text_extents(gor)
                c.rectangle(x + ce.x_advance + 3, y + i * lh - fs * 0.8, fs * 0.55, fs * 0.95); c.set_source_rgb(0.75, 1, 0.82); c.fill()
    # tarama çizgileri + cam parıltısı + kenar karartma
    if mod != "kapali":
        for yy in range(int(ey0), int(ey1), 4):
            c.rectangle(ex0, yy, w, 1.6); c.set_source_rgba(0, 0, 0, 0.22); c.fill()
        yy = ey0 + (t * 120) % (h + 60) - 30
        c.rectangle(ex0, yy, w, 18); c.set_source_rgba(1, 1, 1, 0.05); c.fill()
    g = cairo.RadialGradient((ex0 + ex1) / 2, (ey0 + ey1) / 2, 90, (ex0 + ex1) / 2, (ey0 + ey1) / 2, 190)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.45)
    c.rectangle(ex0, ey0, w, h); c.set_source(g); c.fill()
    yuv(c, ex0 + 14, ey0 + 12, 90, 34, 17); c.set_source_rgba(1, 1, 1, 0.16); c.fill()
    c.restore()


# ---------------------------------------------------------------- masa
def masa(c, t, tepsi_masada=True):
    c.move_to(-50, YEMEK_Y + 30); c.curve_to(300, YEMEK_Y - 10, 800, YEMEK_Y - 10, 1180, YEMEK_Y + 30)
    c.line_to(1180, 2000); c.line_to(-50, 2000); c.close_path(); dol(c, "#fbf6ec", 5)
    for x in range(-40, 1180, 46):                                      # dantel kenar
        c.arc(x, YEMEK_Y + 150, 23, 0, math.pi); c.set_source_rgba(*hx("#e95f5f")); c.set_line_width(5); c.stroke()
    c.move_to(-50, YEMEK_Y + 120); c.line_to(1180, YEMEK_Y + 120); c.set_source_rgba(*hx("#e95f5f")); c.set_line_width(5); c.stroke()
    for x in (150, 660, 1000):                                          # çay bardakları
        cay(c, x + 40, YEMEK_Y + 50)
    tabak(c, 405, YEMEK_Y + 60)
    if tepsi_masada:
        tepsi(c, 560, YEMEK_Y + 40, 0.75)


def cay(c, x, y):
    elips(c, x, y + 26, 34, 9); dol(c, "#ffffff", 3)
    c.move_to(x - 18, y - 40); c.curve_to(x - 10, y - 18, x - 22, y + 6, x - 12, y + 24); c.line_to(x + 12, y + 24)
    c.curve_to(x + 22, y + 6, x + 10, y - 18, x + 18, y - 40); c.close_path()
    c.set_source_rgba(0.85, 0.95, 1, 0.6); c.fill_preserve(); kont(c, 3)
    c.move_to(x - 15, y - 26); c.curve_to(x - 9, y - 12, x - 19, y + 6, x - 10, y + 22); c.line_to(x + 10, y + 22)
    c.curve_to(x + 19, y + 6, x + 9, y - 12, x + 15, y - 26); c.close_path(); c.set_source_rgba(*hx("#b8401f", 0.9)); c.fill()


def baklava_dilim(c, x, y, s=1.0):
    c.move_to(x, y - 16 * s); c.line_to(x + 22 * s, y); c.line_to(x, y + 16 * s); c.line_to(x - 22 * s, y); c.close_path()
    dol(c, "#e9b04f", 2.5)
    elips(c, x, y, 5 * s, 4 * s); c.set_source_rgba(*hx("#6aa84f")); c.fill()


def tepsi(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 8, 175, 46); dol(c, "#b86b2f", 4)
    elips(c, 0, 0, 160, 38); dol(c, "#d98a45", 3)
    for r in range(-2, 3):
        for q in range(-4, 5):
            xx, yy = q * 32 + (r % 2) * 16, r * 12
            if (xx / 150) ** 2 + (yy / 34) ** 2 < 1:
                baklava_dilim(c, xx, yy, 0.75)
    c.restore()


def tabak(c, x, y):
    elips(c, x, y, 70, 18); dol(c, "#ffffff", 3)
    elips(c, x, y - 2, 48, 11); c.set_source_rgba(0.9, 0.9, 0.95, 1); c.fill()
    baklava_dilim(c, x, y - 8, 1.1)


# ================================================================ karakter durumları
def kirp(t, ofs):
    return ((t + ofs) * 0.29) % 1.0 < 0.045


def nefes(t, ofs):
    return 2.5 * math.sin(t * 2.1 + ofs)


def durum(ad, t, cek, k):
    """Çekim + aktif satıra göre ifade, bakış, eller."""
    st = dict(ifade="sakin", bak=(0, 0), kirp=kirp(t, hash(ad) % 7), bob=nefes(t, len(ad)))
    konusan = LINES[k][0] if k else None
    a = agiz(t, k) if konusan == ad else 0.0
    st["agiz"] = a
    st["bob"] += -5 * a
    st["bas_aci"] = 2.0 * math.sin(t * 3.1 + len(ad)) * (1 if a > 0 else 0.3)
    yon = {"ece": (1, 0), "emre": (1, -0.1), "zeynep": (1, -0.1), "nermin": (-1, 0.3), "riza": (1, -0.1)}
    st["bak"] = yon.get(ad, (0, 0))
    if ad == "nermin":
        if k == "N01" or (cek == "genis"):
            st.update(ifade="gulumse", eller={"sol": (-95, 175), "sag": (95, 175)}, el_sol="acik", el_sag="acik")
            st["on_ciz"] = lambda c: tepsi(c, 0, 150, 0.9)
        elif k == "N02":
            st.update(ifade="sinsi", eller={"sol": (-150, 200), "sag": (60, 300)}, el_sol="acik")
        elif k in ("N03",):
            st.update(ifade="uzgun", eller={"sag": (10, 120), "sol": (-120, 380)}, el_sag="acik", bak=(-0.6, 0.0))
        else:
            st.update(ifade="sinsi")
    elif ad == "emre":
        st["bak"] = (1, -0.2) if cek in ("genis",) else (1, 0)
        if cek == "genis":
            st["ifade"] = "gulumse"
        if k == "E01":
            st.update(ifade="saskin", bak=(1, -0.1))
        elif k == "E02":
            st.update(ifade="endise", bak=(-1, 0))
        elif k == "E03":
            w = 18 * math.sin(t * 22)
            st.update(ifade="panik", bak=(-1, 0), eller={"sol": (-175 + w, -40), "sag": (175 - w, -40)}, el_sol="acik", el_sag="acik")
        elif k in ("T02", "T03", "T05") or cek == "tepki":
            st.update(ifade="saskin")
    elif ad == "zeynep":
        st["ifade"] = "gulumse"
        st["bak"] = (-1, 0) if k in ("Z01", "E02", "E01") else (1, -0.2)
    elif ad == "ece":
        st.update(ifade="sinsi" if k == "C01" else "bos", bak=(1, 0) if k == "C01" else (0.3, 1),
                  eller={"sag": (60, 200), "sol": (-60, 210)}, el_sag="yumruk")
        st["on_ciz"] = lambda c: telefon(c, 0, 190)
    elif ad == "riza":
        st.update(ifade="bos", eller={"sag": (150, 120), "sol": (-110, 330)})
        if k == "R01":
            st["bak"] = (1, -0.1) if t < C["R01"][0] + C["R01"][1] * 0.6 else (0, 0.1)
        st["on_ciz"] = lambda c: kumanda_ciz(c, 168, 112)
    return st


def telefon(c, x, y):
    yuv(c, x - 48, y - 75, 96, 130, 14); dol(c, "#2b2b35", 4)
    yuv(c, x - 40, y - 66, 80, 108, 8); c.set_source_rgba(*hx("#7fd3ff")); c.fill()


def kumanda_ciz(c, x, y):
    c.save(); c.translate(x, y); c.rotate(-0.5)
    yuv(c, -18, -60, 36, 110, 10); dol(c, "#3a3a40", 4)
    for k in range(3):
        elips(c, 0, -40 + k * 22, 6, 6); c.set_source_rgba(*hx("#e04b3a" if k == 0 else "#bbbbbb")); c.fill()
    c.restore()


# ================================================================ çekimler
def kamera_z(t, t0, z):
    return z * (1 + 0.06 * (1 - ease((t - t0) / 0.22))) * (1 + 0.012 * (t - t0))


def ciz_dunya(c, t, cek, k, ad_odak=None, tepsi_elde=False):
    c.set_source_surface(_arka_plan_cache(), 0, 0); c.paint()
    # oturma alanı
    tv_guc = 1.0
    if cek in ("riza", "tv"):
        st = durum("riza", t, cek, k)
        x, y, s = POS["riza"]; kisi(c, x, y, s, "riza", st, t)
        koltuk_on(c)
        cay(c, 1300 + 40, 1350)
        tv_govde(c, t, tv_guc)
        mod = ekran_modu(t, k)
        _ekran_icerik(c, t, mod, k)
        if mod != "kapali":
            g = cairo.RadialGradient(2010, 1040, 100, 2010, 1040, 900)
            g.add_color_stop_rgba(0, 0.5, 1, 0.7, 0.12); g.add_color_stop_rgba(1, 0.5, 1, 0.7, 0)
            c.rectangle(1100, 400, 1300, 1600); c.set_source(g); c.fill()
    # yemek alanı
    if cek not in ("tv", "riza"):
        nermin_elde = (k == "N01") or (cek == "genis")
        sira = ["ece", "emre", "zeynep", "nermin"]
        for ad in sira:
            st = durum(ad, t, cek, k)
            x, y, s = POS[ad]
            kisi(c, x, y, s, ad, st, t)
            if ad == "emre" and cek == "emre" and k in ("E02", "E03"):
                hb = bas_y("emre")
                M.ter(c, x + 120, hb - 60, 1.3, ((t - C[k][0]) * 0.8) % 1)
                if k == "E03":
                    M.ter(c, x - 125, hb - 80, 1.1, ((t - C[k][0]) * 0.9 + 0.5) % 1)
            if cek == "tepki" and ad == "emre":
                u = ease(ramp(t, TEPKI, TEPKI + 0.2))
                M.isaret(c, x + 150, bas_y("emre") - 170, 0.9 * u, "!")
                M.ter(c, x + 125, bas_y("emre") - 60, 1.3, 0.3)
            if k == "E01" and ad == "emre":
                u = ease(ramp(t, C["E01"][0], C["E01"][0] + 0.25))
                M.isaret(c, x + 150, bas_y("emre") - 175, 0.8 * u, "?")
            if k == "Z01" and ad == "zeynep":
                for j in range(4):
                    u = ((t - C["Z01"][0]) * 0.6 + j * 0.25) % 1
                    M.kalp(c, x - 140 + j * 70 + 15 * math.sin(t * 3 + j), bas_y("zeynep") - 150 - 220 * u, 0.9, 1 - u)
        masa(c, t, tepsi_masada=not nermin_elde)


def ekran_modu(t, k):
    if k is None:
        return "kapali"
    s, d = C[k]
    if not k.startswith("T"):
        return "kapali" if k in ("E01",) and False else "yazi_sonu"
    if t < s - 0.02:
        return "cizirti"
    if k == "T01":
        return "spiker"
    return "yazi"


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    # aktif çekim
    i = max(j for j, (t0, _, _) in enumerate(CEK) if t >= t0) if t >= CEK[0][0] else 0
    t0, cek, k = CEK[i]
    if cek == "kart":
        son_kart(c, t, t0)
        return s
    if k is None:
        k = SON_TV
    c.save()
    if cek == "tv":
        mod = ekran_modu(t, k)
        z = kamera_z(t, t0, 2.55)
        if k == "T01":            # kanca: yakın plandan yavaşça açılır
            z = 2.9 - 0.25 * ease(ramp(t, 0, C["T01"][0] + C["T01"][1]))
        M.kamera(c, 2015, 1040, z)
        ciz_dunya(c, t, "tv", k)
        if mod == "yazi_sonu":
            pass
    elif cek == "genis":
        M.kamera(c, 600, 990, kamera_z(t, t0, 0.95))
        ciz_dunya(c, t, cek, k)
    elif cek == "riza":
        M.kamera(c, 1600, 1010, kamera_z(t, t0, 1.7))
        ciz_dunya(c, t, cek, k)
    elif cek == "anneler":
        M.kamera(c, 950, 1060, kamera_z(t, t0, 1.45))
        ciz_dunya(c, t, cek, k)
    elif cek == "ikili":
        M.kamera(c, 790, 1120, kamera_z(t, t0, 1.45))
        ciz_dunya(c, t, cek, k)
    elif cek == "tepki":
        M.kamera(c, 405, bas_y("emre") + 120, kamera_z(t, t0, 2.2))
        ciz_dunya(c, t, cek, SON_TV)
    else:
        ad = cek
        x = max(300, POS[ad][0])
        M.kamera(c, x, bas_y(ad) + 175, kamera_z(t, t0, 1.8))
        ciz_dunya(c, t, cek, k)
    c.restore()
    # altyazı
    if k and C[k][0] - 0.05 <= t < C[k][0] + C[k][1] + 0.12 and cek != "tepki":
        if LINES[k][0] == "tv":
            if k == "T01":
                M.altyazi(c, parca_metin(t, k), 1330, "#ffe066", italik=True)
        else:
            M.altyazi(c, parca_metin(t, k), 1330)
    if k == "T01" and t < C["T01"][0]:      # ilk kare: kanca yazısı hemen görünsün
        M.altyazi(c, LINES["T01"][2][0], 1330, "#ffe066", italik=True)
    # geçiş: çekim başında kısa beyaz parlama yok; tv çekimlerinde cızırtı satırı
    M.filigran(c)
    return s


TEPKI = 0.0


def son_kart(c, t, t0):
    u = t - t0
    g = cairo.RadialGradient(540, 860, 50, 540, 960, 1100)
    g.add_color_stop_rgb(0, *hx("#8e6bd8")[:3]); g.add_color_stop_rgb(1, *hx("#4b2f8f")[:3])
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for j in range(18):
        a = j * math.pi / 9 + u * 0.2
        c.move_to(540, 860); c.line_to(540 + 1600 * math.cos(a), 860 + 1600 * math.sin(a))
        c.line_to(540 + 1600 * math.cos(a + 0.17), 860 + 1600 * math.sin(a + 0.17)); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.07); c.fill()
    sc = 0.6 + 0.4 * ease(u / 0.35) + 0.05 * math.sin(u * 6) * ramp(u, 0.35, 0.6)
    c.save(); c.translate(540, 960); c.scale(sc, sc)
    # çöp kovası
    c.move_to(-200, -60); c.line_to(200, -60); c.line_to(165, 330); c.line_to(-165, 330); c.close_path(); dol(c, "#9aa3ad", 6)
    for x in range(-150, 170, 60):
        c.move_to(x, -30); c.line_to(x * 0.85, 300); c.set_source_rgba(0.4, 0.45, 0.5, 0.6); c.set_line_width(6); c.stroke()
    # pastane kutusu (eğik, kovadan taşar)
    c.save(); c.translate(20, -120); c.rotate(-0.18)
    c.rectangle(-190, -120, 380, 190); dol(c, "#f7a8c4", 6)
    c.move_to(-190, -120); c.line_to(-150, -175); c.line_to(230, -175); c.line_to(190, -120); c.close_path(); dol(c, "#fbc6da", 6)
    c.rectangle(-18, -175, 36, 245); c.set_source_rgba(*hx("#e04b6a")); c.fill()
    c.select_font_face("DejaVu Sans", 1, 1); c.set_font_size(34); c.move_to(-160, 40); c.set_source_rgba(*hx("#a0305a"))
    c.show_text("PASTANE")
    c.restore()
    c.move_to(-220, -60); c.line_to(220, -60); kont(c, 14, (0.35, 0.38, 0.42))
    c.restore()
    for j in range(7):
        a = (u * 1.3 + j * 0.37) % 1
        M.parilti(c, 140 + j * 130, 520 + 160 * math.sin(j * 2.1), 0.8 + 0.4 * math.sin(u * 5 + j), 0.5 + 0.5 * math.sin(u * 6 + j))
    for k in KART_SES:
        if C[k][0] - 0.05 <= t < C[k][0] + C[k][1] + 0.15:
            M.altyazi(c, parca_metin(t, k), 1420, "#ffe066", italik=True, boyut=48)
    b = ramp(u, 0.2, 0.5)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(78)
    for j, (s_, col, y) in enumerate((("BÖLÜM 2", "#ffffff", 360), ("DÜNÜR YEMEĞİ", "#ffd23f", 460))):
        e = c.text_extents(s_); c.move_to(540 - e.x_advance / 2, y); c.text_path(s_)
        c.set_source_rgba(0.15, 0.05, 0.2, b); c.set_line_width(12); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*hx(col, b)); c.fill()
    c.restore()
    M.altyazi(c, "Takip et, kaçırma!", 1560, "#bfe6ff", a=ramp(t, sum(C["T07"]), sum(C["T07"]) + 0.3), boyut=40)
    M.filigran(c)


# ================================================================ ses miksi
def miks(yol):
    m = S.Miks(TOPLAM)
    # kanca: TV açılışı, uğultu
    m.put(m.sfx, S.tv_acilis(), 0.0, 0.55)
    n = int((C["N01"][0] - 0.1) * S.SR); tt = np.arange(n) / S.SR
    m.put(m.sfx, np.sin(2 * np.pi * 50 * tt) * 0.03 + S.hp(S.rng.standard_normal(n), 6000) * 0.01, 0.0, 1.0)
    # müzik: N01 kesmesiyle girer, T05 plak cızırtısıyla durur
    S.komik_muzik(m, C["N01"][0] - 0.12, C["T05"][0] - 0.05, 118, 0.15)
    for i, (t0, cek, k) in enumerate(CEK[1:], 1):
        if cek == "kart":
            continue
        if cek == "tv":
            m.put(m.sfx, S.cizirti(0.28, 1.0), t0, 0.28)
            m.put(m.sfx, S.tik(), t0, 0.6)
        else:
            m.put(m.sfx, S.whoosh(0.28), t0 - 0.12, 0.22, 0.2 * (1 if i % 2 else -1))
    # TV yazı daktilo tıkları
    for k in ("T02", "T03", "T04", "T05"):
        s, d = C[k]
        for j in range(int(d / 0.07)):
            m.put(m.sfx, S.tik(0.02), s + j * 0.07, 0.12, 0.3)
    # tepkiler
    m.put(m.sfx, S.gulme_ses(0.5), C["E01"][0] + 0.05, 0.35)
    m.put(m.sfx, S.kumanda(), C["R01"][0] - 0.05, 0.6, 0.4)
    m.put(m.sfx, S.boing(0.45), C["E02"][0], 0.35)
    m.put(m.sfx, S.gulp(0.3), C["E02"][0] + C["E02"][1] - 0.1, 0.4)
    m.put(m.sfx, S.parilti_ses(0.6), C["Z01"][0] + 0.1, 0.25)
    m.put(m.sfx, S.ding(1760, 1.2), C["T04"][0] + 0.15, 0.4)
    m.put(m.sfx, S.boing(0.5, 300, 150), C["N03"][0] + 0.05, 0.25)
    m.put(m.sfx, S.whoosh(0.2), C["E03"][0] + 0.2, 0.2)
    m.put(m.sfx, S.kayit_cizik(0.45), C["T05"][0] - 0.25, 0.6)
    m.put(m.sfx, S.dum_dum(), TEPKI, 0.6)
    # kart
    m.put(m.sfx, S.parilti_ses(0.8), CEK[-1][0] + 0.1, 0.3)
    S.komik_muzik(m, CEK[-1][0] + 0.3, TOPLAM - 0.2, 118, 0.12)
    m.put(m.sfx, S.ding(880, 1.5), sum(C["T07"]) + 0.05, 0.35)
    for k in SIRA + KART_SES:
        m.ses(vox(k), C[k][0], 1.0 if not k.startswith("T") else 1.4)
    m.yaz(yol)


# ================================================================ BÖLÜM 2 "Dünür Yemeği" – b1 iskeletinin üstüne yazılanlar
TEMPO = 1.1
LINES = {
    "T01": ("tv", "Bu akşam iki anne aynı sofrada. Biri yalan söyleyecek.", ["Bu akşam iki anne aynı sofrada.", "Biri yalan söyleyecek."]),
    "G01": ("gulten", "Nermin Hanım, eviniz ne kadar ferah, maşallah!", ["Nermin Hanım,", "eviniz ne kadar ferah, maşallah!"]),
    "T02": ("tv", "Dar buldu. Çok dar.", ["DAR BULDU.", "ÇOK DAR."]),
    "N01": ("nermin", "Dolmaları sizin için sabahtan sardım, Gülten Hanım!", None),
    "T03": ("tv", "Dünden kalma.", ["DÜNDEN KALMA."]),
    "G02": ("gulten", "Emre'm burada çok mutlu, belli oluyor.", None),
    "T04": ("tv", "Oğlunu geri almaya geldi.", ["OĞLUNU GERİ", "ALMAYA GELDİ."]),
    "E01": ("emre", "Beni geri mi götürecek?!", None),
    "R01": ("riza", "Kıs sesini damat, haber var.", None),
    "G03": ("gulten", "Ben de tatlı getirdim. Ev yapımı!", ["Ben de tatlı getirdim.", "Ev yapımı!"]),
    "T05": ("tv", "Aynı pastane. Aynı kutu.", ["AYNI PASTANE.", "AYNI KUTU."]),
    "C01": ("ece", "Aaa! Çöpteki kutunun aynısı!", None),
    "N02": ("nermin", "Hehe... ne tesadüf.", None),
    "G04": ("gulten", "Hıhı... ne tesadüf.", None),
    "Z01": ("zeynep", "Anneler ne kadar anlaştı, değil mi Emre?", None),
    "T06": ("tv", "İkisi de yalan söyledi. Damat... kaç.", ["İKİSİ DE", "YALAN SÖYLEDİ.", "DAMAT... KAÇ."]),
}
SIRA = list(LINES)
KART_SES = []
SON_TV = "T06"
CEKIM = {"T01": "tv", "G01": "gulten", "T02": "tv", "N01": "genis", "T03": "tv", "G02": "gulten", "T04": "tv",
         "E01": "emre", "R01": "riza", "G03": "gulten", "T05": "tv", "C01": "ece", "N02": "anneler", "G04": "anneler",
         "Z01": "zeynep", "T06": "tv"}
POS = {"ece": (130, OMUZ_Y, 0.98), "emre": (360, OMUZ_Y, 1.0), "zeynep": (590, OMUZ_Y, 0.98), "gulten": (830, OMUZ_Y, 1.0),
       "nermin": (1065, 1085, 1.03), "riza": (1570, 1165, 1.0)}


def zaman():
    t = 0.0
    C, CEK = {}, []
    for k in SIRA:
        tv = k.startswith("T")
        gap = 0.5 if k == "T01" else (0.3 if tv else 0.13)
        bas = t + gap
        CEK.append((bas - (0.28 if tv else 0.08), CEKIM[k], k))
        C[k] = (bas, dur(k))
        t = bas + dur(k)
    CEK[0] = (0.0, CEK[0][1], CEK[0][2])
    tepki = t + 0.15
    CEK.append((tepki, "tepki", None))
    son = tepki + 1.0
    CEK.append((son, "kart", None))
    return C, CEK, tepki, son, son + 2.6


def dolma_tepsi(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 8, 170, 44); dol(c, "#c9ccd4", 4)
    elips(c, 0, 0, 155, 36); dol(c, "#e3e6ec", 3)
    for r in range(-1, 2):
        for q in range(-4, 5):
            xx, yy = q * 30 + (r % 2) * 15, r * 16
            if (xx / 140) ** 2 + (yy / 30) ** 2 < 1:
                yuv(c, xx - 14, yy - 9, 28, 18, 9); dol(c, "#5f8a3a", 2.5)
                c.move_to(xx - 6, yy - 8); c.line_to(xx - 6, yy + 8); c.move_to(xx + 5, yy - 8); c.line_to(xx + 5, yy + 8)
                c.set_source_rgba(0.25, 0.4, 0.15, 0.8); c.set_line_width(1.5); c.stroke()
    elips(c, 120, -12, 16, 10); dol(c, "#ffe066", 2.5)
    c.restore()


def kutu(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-110, -70, 220, 110); dol(c, "#f7a8c4", 5)
    c.move_to(-110, -70); c.line_to(-85, -100); c.line_to(135, -100); c.line_to(110, -70); c.close_path(); dol(c, "#fbc6da", 5)
    c.rectangle(-11, -100, 22, 140); c.set_source_rgba(*hx("#e04b6a")); c.fill()
    c.select_font_face("DejaVu Sans", 1, 1); c.set_font_size(22); c.move_to(-98, 25); c.set_source_rgba(*hx("#a0305a"))
    c.show_text("PASTANE")
    c.restore()


def masa(c, t, tepsi_masada=True):
    c.move_to(-50, YEMEK_Y + 30); c.curve_to(300, YEMEK_Y - 10, 900, YEMEK_Y - 10, 1240, YEMEK_Y + 30)
    c.line_to(1240, 2000); c.line_to(-50, 2000); c.close_path(); dol(c, "#fbf6ec", 5)
    for x in range(-40, 1240, 46):
        c.arc(x, YEMEK_Y + 150, 23, 0, math.pi); c.set_source_rgba(*hx("#e95f5f")); c.set_line_width(5); c.stroke()
    c.move_to(-50, YEMEK_Y + 120); c.line_to(1240, YEMEK_Y + 120); c.set_source_rgba(*hx("#e95f5f")); c.set_line_width(5); c.stroke()
    for x in (130, 590, 1065):
        cay(c, x + 40, YEMEK_Y + 50)
    for x in (360, 830):
        elips(c, x, YEMEK_Y + 60, 70, 18); dol(c, "#ffffff", 3)
    if tepsi_masada:
        dolma_tepsi(c, 480, YEMEK_Y + 40, 0.75)
    if t >= C["G03"][0] + C["G03"][1]:
        kutu(c, 860, YEMEK_Y + 30, 0.8)


def durum(ad, t, cek, k):
    st = dict(ifade="sakin", bak=(0, 0), kirp=kirp(t, hash(ad) % 7), bob=nefes(t, len(ad)))
    konusan = LINES[k][0] if k else None
    a = agiz(t, k) if konusan == ad else 0.0
    st["agiz"] = a; st["bob"] += -5 * a
    st["bas_aci"] = 2.0 * math.sin(t * 3.1 + len(ad)) * (1 if a > 0 else 0.3)
    st["bak"] = {"ece": (1, 0), "emre": (1, -0.1), "zeynep": (1, -0.1), "gulten": (1, 0.1), "nermin": (-1, 0.3), "riza": (1, -0.1)}.get(ad, (0, 0))
    if ad == "nermin":
        if k == "N01" or cek == "genis":
            st.update(ifade="gulumse", eller={"sol": (-95, 175), "sag": (95, 175)}, el_sol="acik", el_sag="acik")
            st["on_ciz"] = lambda c: dolma_tepsi(c, 0, 150, 0.9)
        elif k in ("N02", "G04"):
            st.update(ifade="gulumse", bak=(-1, 0.1), eller={"sag": (20, 140), "sol": (-110, 380)}, el_sag="acik")
        else:
            st.update(ifade="sinsi", bak=(-1, 0.2))
    elif ad == "gulten":
        if k == "G01":
            st.update(ifade="gulumse", bak=(math.sin(t * 2.2), -0.4), eller={"sol": (-135, 120), "sag": (135, 120)}, el_sol="acik", el_sag="acik")
        elif k == "G02":
            st.update(ifade="sinsi", bak=(-1, 0), eller={"sag": (20, 130), "sol": (-110, 380)}, el_sag="acik")
        elif k == "G03":
            st.update(ifade="gulumse", bak=(0, 0), eller={"sol": (-100, 150), "sag": (100, 150)}, el_sol="acik", el_sag="acik")
            st["on_ciz"] = lambda c: kutu(c, 0, 120, 0.9)
        elif k in ("N02", "G04"):
            st.update(ifade="gulumse", bak=(1, 0.1))
        elif k in ("T05", "C01"):
            st.update(ifade="saskin", bak=(1, 0))
        else:
            st.update(ifade="sinsi", bak=(1, 0.1))
    elif ad == "emre":
        st["ifade"] = "gulumse" if cek == "genis" else "sakin"
        if k == "E01":
            w = 10 * math.sin(t * 25)
            st.update(ifade="panik", bak=(1, 0), eller={"sol": (-150 + w, -70), "sag": (150 - w, -70)}, el_sol="acik", el_sag="acik")
        elif k in ("T04", "T05", "T06") or cek == "tepki":
            st.update(ifade="saskin")
        elif k == "Z01":
            st.update(ifade="endise", bak=(1, 0))
    elif ad == "zeynep":
        st["ifade"] = "gulumse"
        st["bak"] = (-1, 0) if k == "Z01" else (1, -0.2)
    elif ad == "ece":
        if k == "C01":
            st.update(ifade="saskin" if t < C["C01"][0] + 0.6 else "sinsi", bak=(1, 0),
                      eller={"sag": (190, -30), "sol": (-60, 210)}, el_sag="acik")
        else:
            st.update(ifade="bos", bak=(0.3, 1), eller={"sag": (60, 200), "sol": (-60, 210)}, el_sag="yumruk")
            st["on_ciz"] = lambda c: telefon(c, 0, 190)
    elif ad == "riza":
        st.update(ifade="bos", eller={"sag": (150, 120), "sol": (-110, 330)})
        if k == "R01":
            st["bak"] = (-1, 0) if t < C["R01"][0] + C["R01"][1] * 0.5 else (1, -0.1)
        st["on_ciz"] = lambda c: kumanda_ciz(c, 168, 112)
    return st


def ciz_dunya(c, t, cek, k, ad_odak=None, tepsi_elde=False):
    c.set_source_surface(_arka_plan_cache(), 0, 0); c.paint()
    if cek in ("riza", "tv"):
        st = durum("riza", t, cek, k)
        x, y, s = POS["riza"]; kisi(c, x, y, s, "riza", st, t)
        koltuk_on(c); cay(c, 1340, 1350)
        tv_govde(c, t, 1.0)
        mod = ekran_modu(t, k)
        _ekran_icerik(c, t, mod, k)
        g = cairo.RadialGradient(2010, 1040, 100, 2010, 1040, 900)
        g.add_color_stop_rgba(0, 0.5, 1, 0.7, 0.12); g.add_color_stop_rgba(1, 0.5, 1, 0.7, 0)
        c.rectangle(1100, 400, 1300, 1600); c.set_source(g); c.fill()
        return
    nermin_elde = (k == "N01") or (cek == "genis")
    for ad in ["ece", "emre", "zeynep", "gulten", "nermin"]:
        st = durum(ad, t, cek, k)
        x, y, s = POS[ad]
        kisi(c, x, y, s, ad, st, t)
        hb = bas_y(ad)
        if ad == "emre" and k == "E01":
            M.ter(c, x + 120, hb - 60, 1.3, ((t - C[k][0]) * 0.8) % 1)
            M.ter(c, x - 125, hb - 80, 1.1, ((t - C[k][0]) * 0.9 + 0.5) % 1)
            M.isaret(c, x + 150, hb - 175, 0.8 * ease(ramp(t, C[k][0], C[k][0] + 0.25)), "!")
        if ad == "emre" and cek == "tepki":
            u = ease(ramp(t, TEPKI, TEPKI + 0.2))
            M.isaret(c, x + 150, hb - 170, 0.9 * u, "!")
            M.ter(c, x + 125, hb - 60, 1.3, ((t - TEPKI) * 1.5) % 1)
        if ad in ("nermin", "gulten") and k in ("N02", "G04"):
            M.ter(c, x + 115 * (1 if ad == "gulten" else -1), hb - 70, 1.2, ((t - C["N02"][0]) * 0.7 + (ad == "gulten") * 0.5) % 1)
        if ad == "ece" and k == "C01":
            M.isaret(c, x + 140, hb - 170, 0.8 * ease(ramp(t, C[k][0], C[k][0] + 0.25)), "!")
        if ad == "gulten" and k == "G03" and t > C["G03"][0] + 0.3:
            for j in range(3):
                M.parilti(c, x - 110 + j * 110, hb + 170 + 40 * math.sin(t * 4 + j), 0.7, 0.5 + 0.5 * math.sin(t * 7 + j * 2))
        if ad == "zeynep" and k == "Z01":
            for j in range(4):
                u = ((t - C["Z01"][0]) * 0.6 + j * 0.25) % 1
                M.kalp(c, x - 140 + j * 70 + 15 * math.sin(t * 3 + j), hb - 150 - 220 * u, 0.9, 1 - u)
    masa(c, t, tepsi_masada=not nermin_elde)


def son_kart(c, t, t0):
    u = t - t0
    g = cairo.RadialGradient(540, 860, 50, 540, 960, 1100)
    g.add_color_stop_rgb(0, *hx("#8e6bd8")[:3]); g.add_color_stop_rgb(1, *hx("#4b2f8f")[:3])
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for j in range(18):
        a = j * math.pi / 9 + u * 0.2
        c.move_to(540, 860); c.line_to(540 + 1600 * math.cos(a), 860 + 1600 * math.sin(a))
        c.line_to(540 + 1600 * math.cos(a + 0.17), 860 + 1600 * math.sin(a + 0.17)); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.07); c.fill()
    for j, (x, d0) in enumerate(((270, 0.0), (810, 0.25))):
        sc = 1.6 * ease(ramp(u, d0, d0 + 0.3)) + 0.04 * math.sin(u * 6 + j)
        if sc > 0.02:
            kutu(c, x, 940, sc)
    a = ramp(u, 0.5, 0.7)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(150)
    e = c.text_extents("="); c.move_to(540 - e.x_advance / 2, 960); c.text_path("=")
    c.set_source_rgba(0.15, 0.05, 0.2, a); c.set_line_width(14); c.stroke_preserve(); c.set_source_rgba(1, 0.88, 0.25, a); c.fill()
    c.restore()
    for j in range(7):
        M.parilti(c, 140 + j * 130, 560 + 160 * math.sin(j * 2.1), 0.8 + 0.4 * math.sin(u * 5 + j), 0.5 + 0.5 * math.sin(u * 6 + j))
    M.altyazi(c, "Aynı pastane... aynı kutu.", 1300, "#ffe066", italik=True, a=ramp(u, 0.6, 0.9), boyut=48)
    b = ramp(u, 0.9, 1.2)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(78)
    for s_, col, y in (("BÖLÜM 3", "#ffffff", 400), ("YAKINDA", "#ffd23f", 500)):
        e = c.text_extents(s_); c.move_to(540 - e.x_advance / 2, y); c.text_path(s_)
        c.set_source_rgba(0.15, 0.05, 0.2, b); c.set_line_width(12); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*hx(col, b)); c.fill()
    c.restore()
    M.altyazi(c, "Takip et, kaçırma!", 1500, "#bfe6ff", a=ramp(u, 1.4, 1.7), boyut=40)
    M.filigran(c)


def cirlak(d=1.6):
    """Cırcır böceği: garip sessizlik."""
    n = int(d * S.SR); out = np.zeros(n); tt = np.arange(int(0.18 * S.SR)) / S.SR
    ch = np.sin(2 * np.pi * 4600 * tt) * (np.sin(2 * np.pi * 30 * tt) > 0) * np.exp(-tt / 0.12) * 0.3
    for t0 in np.arange(0.05, d - 0.2, 0.45):
        i = int(t0 * S.SR); out[i:i + len(ch)] += ch
    return out


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.sfx, S.tv_acilis(), 0.0, 0.55)
    n = int((C["G01"][0] - 0.1) * S.SR); tt = np.arange(n) / S.SR
    m.put(m.sfx, np.sin(2 * np.pi * 50 * tt) * 0.03 + S.hp(S.rng.standard_normal(n), 6000) * 0.01, 0.0, 1.0)
    S.komik_muzik(m, C["G01"][0] - 0.12, C["T05"][0] - 0.05, 118, 0.15)
    S.komik_muzik(m, C["Z01"][0] - 0.1, C["T06"][0] - 0.1, 124, 0.13)
    for i, (t0, cek, k) in enumerate(CEK[1:], 1):
        if cek == "kart":
            continue
        if cek == "tv":
            m.put(m.sfx, S.cizirti(0.28, 1.0), t0, 0.28); m.put(m.sfx, S.tik(), t0, 0.6)
        else:
            m.put(m.sfx, S.whoosh(0.28), t0 - 0.12, 0.22, 0.2 * (1 if i % 2 else -1))
    for k in ("T02", "T03", "T04", "T05", "T06"):
        s, d = C[k]
        for j in range(int(d / 0.07)):
            m.put(m.sfx, S.tik(0.02), s + j * 0.07, 0.12, 0.3)
    m.put(m.sfx, S.parilti_ses(0.6), C["G01"][0] + 0.2, 0.2)
    m.put(m.sfx, S.boing(0.45), C["T04"][0] + C["T04"][1], 0.3)
    m.put(m.sfx, S.gulp(0.3), C["E01"][0] + C["E01"][1] - 0.05, 0.4)
    m.put(m.sfx, S.kumanda(), C["R01"][0] - 0.05, 0.6, 0.4)
    m.put(m.sfx, S.parilti_ses(0.8), C["G03"][0] + 0.3, 0.3)
    m.put(m.sfx, S.kayit_cizik(0.45), C["T05"][0] - 0.25, 0.6)
    m.put(m.sfx, S.ding(1760, 1.2), C["C01"][0] + 0.05, 0.35)
    m.put(m.sfx, cirlak(C["Z01"][0] - C["N02"][0]), C["N02"][0], 0.5, 0.3)
    m.put(m.sfx, S.dum_dum(), TEPKI, 0.6)
    m.put(m.sfx, S.parilti_ses(0.8), CEK[-1][0] + 0.1, 0.3)
    S.komik_muzik(m, CEK[-1][0] + 0.3, TOPLAM - 0.2, 118, 0.12)
    for k in SIRA:
        m.ses(vox(k), C[k][0], 1.0 if not k.startswith("T") else 1.4)
    m.yaz(yol)


# ================================================================ BÖLÜM 3 "Gece Yarısı" – karanlık salon, TV ışığı
TEMPO = 1.1
LINES = {
    "T01": ("tv", "Gece yarısı. Damat beni kapatmaya geliyor.", ["Gece yarısı.", "Damat beni kapatmaya geliyor."]),
    "E01": ("emre", "Herkes uyuyor... kimse görmez.", None),
    "T02": ("tv", "Yanlış. Biri görüyor.", ["YANLIŞ.", "BİRİ GÖRÜYOR."]),
    "E02": ("emre", "Bu kumanda neden çalışmıyor?!", None),
    "C01": ("ece", "Pilleri ben aldım, enişte.", None),
    "E03": ("emre", "Ece?! Ne zamandır oradasın?", ["Ece?!", "Ece?! Ne zamandır oradasın?"]),
    "C02": ("ece", "Yarım saattir. Annemlere söylemem... belki.", ["Yarım saattir.", "Annemlere söylemem...", "Annemlere söylemem... belki."]),
    "T03": ("tv", "Söyleyecek.", ["SÖYLEYECEK."]),
    "R01": ("riza", "Damat. Dokunma o televizyona.", ["Damat.", "Dokunma o televizyona."]),
    "E04": ("emre", "Baba?! Siz uyumuyor muydunuz?", ["Baba?!", "Baba?! Siz uyumuyor muydunuz?"]),
    "R02": ("riza", "Ben hiç uyumam, damat.", ["Ben hiç uyumam,", "Ben hiç uyumam, damat."]),
    "T04": ("tv", "Doğru.", ["DOĞRU."]),
    "T05": ("tv", "Bu evde... beni gören bir kişi daha var.", ["BU EVDE...", "BENİ GÖREN BİR", "KİŞİ DAHA VAR."]),
}
SIRA = list(LINES)
SON_TV = "T05"
CEKIM = {"T01": "tv", "E01": "emre", "T02": "tv", "E02": "emre", "C01": "ece", "E03": "emre", "C02": "ece", "T03": "tv",
         "R01": "riza", "E04": "emre", "R02": "riza", "T04": "tv", "T05": "tv"}
POS = {"ece": (640, OMUZ_Y, 0.98), "emre": (1240, 1120, 1.0), "riza": (1570, 1165, 1.0)}


def zaman():
    t = 0.0
    C, CEK = {}, []
    for k in SIRA:
        tv = k.startswith("T")
        gap = 0.6 if k == "T01" else (0.3 if tv else 0.14)
        bas = t + gap
        CEK.append((bas - (0.28 if tv else 0.08), CEKIM[k], k))
        C[k] = (bas, dur(k))
        t = bas + dur(k)
    CEK[0] = (0.0, CEK[0][1], CEK[0][2])
    tepki = t + 0.2
    CEK.append((tepki, "tepki", None))
    son = tepki + 1.8
    CEK.append((son, "kart", None))
    return C, CEK, tepki, son, son + 2.8


def kapi(c, t, goz=0.0):
    x0, y0, x1, y1 = 930, 520, 1150, 1400
    c.rectangle(x0 - 18, y0 - 18, x1 - x0 + 36, y1 - y0 + 18); dol(c, "#8b5a35", 4)
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source_rgb(0.02, 0.02, 0.05); c.fill()
    # aralık kapı kanadı
    c.move_to(x0 + 60, y0); c.line_to(x1, y0 - 10); c.line_to(x1, y1 + 10); c.line_to(x0 + 60, y1); c.close_path(); dol(c, "#c08a58", 4)
    for yy in (y0 + 60, y0 + 480):
        c.rectangle(x0 + 85, yy, 45, 330); c.set_source_rgba(*koyu("#c08a58", 0.85)); c.fill_preserve(); kont(c, 3)
    elips(c, x0 + 80, (y0 + y1) / 2, 9, 9); dol(c, "#e8c27a", 3)


def gozler(c, t, a):
    if a <= 0.01:
        return
    kr = ((t * 0.6) % 1) < 0.06
    for dx in (-16, 16):
        x, y = 960 + dx, 820
        if kr:
            c.move_to(x - 9, y); c.line_to(x + 9, y); c.set_source_rgba(1, 1, 0.85, a); c.set_line_width(3); c.stroke()
        else:
            elips(c, x, y, 10, 6); c.set_source_rgba(1, 1, 0.85, a); c.fill()
            elips(c, x + 2, y, 3.5, 4); c.set_source_rgba(0, 0, 0, a); c.fill()


def sehpa(c):
    c.move_to(1040, 1470); c.line_to(1500, 1470); c.line_to(1530, 1520); c.line_to(1010, 1520); c.close_path(); dol(c, "#a8703f", 4)
    c.rectangle(1030, 1520, 480, 480); dol(c, "#8b5a35", 4)
    elips(c, 1180, 1460, 80, 22); dol(c, "#e8e2d4", 3)
    for dx, col in ((-30, "#e04b3a"), (5, "#f2a33a"), (35, "#7cbf4a")):
        elips(c, 1180 + dx, 1440, 22, 20); dol(c, col, 3)


def konsol(c, x, y):
    yuv(c, x - 70, y - 38, 140, 76, 20); dol(c, "#3a3a48", 4)
    yuv(c, x - 34, y - 26, 68, 50, 6); c.set_source_rgba(*hx("#7fe9ff")); c.fill()
    elips(c, x - 52, y, 8, 8); c.set_source_rgb(0.85, 0.3, 0.3); c.fill()
    elips(c, x + 52, y, 8, 8); c.set_source_rgb(0.3, 0.75, 0.4); c.fill()


def masa(c, t, tepsi_masada=True):
    c.move_to(-50, YEMEK_Y + 30); c.curve_to(300, YEMEK_Y - 10, 700, YEMEK_Y - 10, 900, YEMEK_Y + 30)
    c.line_to(900, 2000); c.line_to(-50, 2000); c.close_path(); dol(c, "#fbf6ec", 5)
    elips(c, 500, YEMEK_Y + 55, 75, 24); dol(c, "#e95f5f", 3)
    for j in range(7):
        elips(c, 460 + j * 13, YEMEK_Y + 40 - (j % 2) * 8, 14, 9); dol(c, "#f2c14e", 2)


def durum(ad, t, cek, k):
    st = dict(ifade="sakin", bak=(0, 0), kirp=kirp(t, hash(ad) % 7), bob=nefes(t, len(ad)))
    konusan = LINES[k][0] if k else None
    a = agiz(t, k) if konusan == ad else 0.0
    st["agiz"] = a; st["bob"] += -5 * a
    st["bas_aci"] = 2.0 * math.sin(t * 3.1 + len(ad)) * (1 if a > 0 else 0.3)
    if ad == "emre":
        kum = {"sol": (-110, 190), "sag": (110, 380)}
        st.update(ifade="saskin", bak=(1, 0), eller=kum)
        st["on_ciz"] = lambda c: kumanda_ciz(c, -125, 175)
        if k == "E01":
            st.update(ifade="sinsi", bak=(-0.6, 0), eller={"sol": (-110, 190), "sag": (30, -95)}, el_sag="acik")
        elif k == "E02":
            w = 8 * math.sin(t * 30)
            st.update(ifade="kizgin", bak=(1, 0), eller={"sol": (-110, 380), "sag": (215 + w, 10)})
            st["on_ciz"] = lambda c: kumanda_ciz(c, 225 + w, 0)
        elif k == "E03":
            st.update(ifade="saskin", bak=(-1, 0))
        elif k == "E04":
            w = 15 * math.sin(t * 22)
            st.update(ifade="panik", bak=(1, 0), eller={"sol": (-175 + w, -40), "sag": (175 - w, -40)}, el_sol="acik", el_sag="acik")
            st["on_ciz"] = None
        elif k in ("R01", "R02", "T04"):
            st.update(ifade="endise", bak=(1, 0))
    elif ad == "ece":
        st.update(ifade="sinsi" if k in ("C01", "C02", "E03") else "bos", bak=(1, 0) if k in ("C01", "C02") else (0, 1),
                  eller={"sol": (-75, 210), "sag": (75, 210)})
        st["on_ciz"] = lambda c: konsol(c, 0, 200)
    elif ad == "riza":
        st.update(ifade="bos", bak=(-1, 0), eller={"sag": (90, 330), "sol": (-90, 330)})
        if k in ("R01", "R02") and agiz(t, k) == 0 and t < C[k][0] + 0.3:
            st["kirp"] = False
    return st


def riza_gizli(t):
    """Rıza R01'e kadar karanlıkta siluet."""
    return 1 - ramp(t, C["R01"][0] - 0.1, C["R01"][0] + 0.35)


def gece_dunya(c, t, cek, k):
    c.set_source_surface(_arka_plan_cache(), 0, 0); c.paint()
    kapi(c, t)
    if cek != "tepki":
        st = durum("ece", t, cek, k); x, y, s = POS["ece"]; kisi(c, x, y, s, "ece", st, t)
    masa(c, t)
    st = durum("riza", t, cek, k); x, y, s = POS["riza"]; kisi(c, x, y, s, "riza", st, t)
    koltuk_on(c)
    g = riza_gizli(t)
    if g > 0:
        yuv(c, 1350, 920, 440, 700, 80); c.set_source_rgba(0.02, 0.03, 0.07, 0.9 * g); c.fill()
    tv_govde(c, t, 1.0)
    _ekran_icerik(c, t, ekran_modu(t, k), k)
    if cek != "tepki":
        st = durum("emre", t, cek, k); x, y, s = POS["emre"]; kisi(c, x, y, s, "emre", st, t)
    sehpa(c)


def karanlik(c, cx, cy, z, t, cek, k):
    ms = cairo.ImageSurface(cairo.FORMAT_A8, W, H); mc = cairo.Context(ms)
    mc.set_source_rgba(0, 0, 0, 0.84); mc.paint()
    M.kamera(mc, cx, cy, z)
    mc.set_operator(cairo.OPERATOR_DEST_OUT)
    titre = 1 + 0.04 * math.sin(t * 23) + 0.03 * math.sin(t * 7.3)
    isik = [(2010, 1040, 1050, 0.8 * titre)]
    if t >= C["C01"][0] - 0.25:
        isik.append((640, bas_y("ece") + 60, 360, 0.75))
    if cek == "riza" or (k in ("R01", "R02", "E04", "T04") and cek != "tv"):
        isik.append((1570, 1000, 380, 0.35 * (1 - riza_gizli(t))))
    for x, y, r, a in isik:
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, 0, 0, 0, min(a, 0.97)); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        mc.set_source(g); mc.paint()
    c.set_source_rgb(0.02, 0.03, 0.11); c.mask_surface(ms, 0, 0)


def ust_katman(c, t, cek, k):
    g = cairo.RadialGradient(2010, 1040, 60, 2010, 1040, 900)
    g.add_color_stop_rgba(0, 0.45, 1, 0.65, 0.16); g.add_color_stop_rgba(1, 0.45, 1, 0.65, 0)
    c.rectangle(900, 300, 1500, 1700); c.set_source(g); c.fill()
    if t >= C["C01"][0] - 0.25:
        y = bas_y("ece") + 60
        g = cairo.RadialGradient(640, y, 20, 640, y, 300)
        g.add_color_stop_rgba(0, 0.45, 0.85, 1, 0.22); g.add_color_stop_rgba(1, 0.45, 0.85, 1, 0)
        c.rectangle(300, y - 300, 700, 600); c.set_source(g); c.fill()
    x, hb = POS["emre"][0], bas_y("emre")
    if k == "E03":
        M.isaret(c, x - 150, hb - 175, 0.8 * ease(ramp(t, C[k][0], C[k][0] + 0.25)), "!")
    if k == "E04":
        M.ter(c, x + 120, hb - 60, 1.3, ((t - C[k][0]) * 0.8) % 1)
        M.ter(c, x - 125, hb - 80, 1.1, ((t - C[k][0]) * 0.9 + 0.5) % 1)
    if k == "E02":
        M.isaret(c, x + 140, hb - 180, 0.7 * ease(ramp(t, C[k][0] + 0.5, C[k][0] + 0.7)), "?")
    if k == "R01" and cek == "riza":
        u = ramp(t, C["R01"][0] + 0.1, C["R01"][0] + 0.5)
        for dx in (-45, 45):
            M.parilti(c, 1570 + dx, bas_y("riza") + 8, 1.0 * math.sin(math.pi * u), math.sin(math.pi * u))
    if cek == "tepki":
        gozler(c, t, ramp(t, TEPKI + 0.5, TEPKI + 0.8))


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    i = max(j for j, (t0, _, _) in enumerate(CEK) if t >= t0)
    t0, cek, k = CEK[i]
    if cek == "kart":
        son_kart(c, t, t0)
        return s
    if k is None:
        k = SON_TV
    if cek == "tv":
        cx, cy, z = 2015, 1040, kamera_z(t, t0, 2.55)
        if k == "T01":
            z = 2.9 - 0.25 * ease(ramp(t, 0, sum(C["T01"])))
    elif cek == "emre":
        cx, cy, z = 1240, bas_y("emre") + 175, kamera_z(t, t0, 1.8)
    elif cek == "emre_tv":
        cx, cy, z = 1650, 1060, kamera_z(t, t0, 1.0)
    elif cek == "ece":
        cx, cy, z = 640, bas_y("ece") + 175, kamera_z(t, t0, 1.8)
    elif cek == "riza":
        cx, cy, z = 1600, 1010, kamera_z(t, t0, 1.7)
    else:  # tepki: kapıya yavaş itme
        cx, cy, z = 1000, 900, 1.9 + 0.5 * ease(ramp(t, t0, t0 + 1.6))
    c.save(); M.kamera(c, cx, cy, z); gece_dunya(c, t, cek, k); c.restore()
    karanlik(c, cx, cy, z, t, cek, k)
    c.save(); M.kamera(c, cx, cy, z); ust_katman(c, t, cek, k); c.restore()
    if cek != "tepki" and C[k][0] - 0.05 <= t < C[k][0] + C[k][1] + 0.12:
        if LINES[k][0] != "tv":
            M.altyazi(c, parca_metin(t, k), 1330)
        elif k == "T01":
            M.altyazi(c, parca_metin(t, k), 1330, "#ffe066", italik=True)
    if k == "T01" and t < C["T01"][0]:
        M.altyazi(c, LINES["T01"][2][0], 1330, "#ffe066", italik=True)
    M.filigran(c)
    return s


def son_kart(c, t, t0):
    u = t - t0
    g = cairo.RadialGradient(540, 900, 50, 540, 960, 1100)
    g.add_color_stop_rgb(0, 0.12, 0.14, 0.3); g.add_color_stop_rgb(1, 0.02, 0.02, 0.08)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    c.save(); c.translate(540, 960); sc = 0.9 + 0.1 * ease(u / 0.4); c.scale(sc, sc); c.translate(-1040, -960)
    kapi(c, t); gozler(c, t, ramp(u, 0.2, 0.5))
    c.restore()
    b = ramp(u, 0.3, 0.6)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(78)
    for s_, col, y in (("BÖLÜM 4", "#ffffff", 330), ("YAKINDA", "#7fe9a0", 430)):
        e = c.text_extents(s_); c.move_to(540 - e.x_advance / 2, y); c.text_path(s_)
        c.set_source_rgba(0.02, 0.05, 0.1, b); c.set_line_width(12); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*hx(col, b)); c.fill()
    c.restore()
    M.altyazi(c, "Sence kapının arkasındaki kim?", 1480, "#ffe066", italik=True, a=ramp(u, 0.7, 1.0), boyut=48)
    M.altyazi(c, "Yorumlara yaz, takip et!", 1600, "#bfe6ff", a=ramp(u, 1.3, 1.6), boyut=40)
    M.filigran(c)


def bip():
    n = int(0.22 * S.SR); tt = np.arange(n) / S.SR
    f = np.where(tt < 0.1, 988, 1319)
    return np.sign(np.sin(2 * np.pi * f * tt)) * 0.12 * np.exp(-((tt % 0.1) / 0.08))


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.sfx, S.tv_acilis(), 0.0, 0.55)
    m.put(m.sfx, cirlak(TOPLAM - 3.5), 0.3, 0.22, -0.3)
    for j in range(int(TOPLAM - 3)):
        m.put(m.sfx, S.tik(0.015), 0.5 + j, 0.07, -0.5)
    S.komik_muzik(m, C["E01"][0] - 0.1, C["R01"][0] - 0.15, 100, 0.1, 110.0)
    for i, (t0, cek, k) in enumerate(CEK[1:], 1):
        if cek == "kart":
            continue
        if cek == "tv":
            m.put(m.sfx, S.cizirti(0.28, 1.0), t0, 0.25); m.put(m.sfx, S.tik(), t0, 0.5)
        elif cek != "tepki":
            m.put(m.sfx, S.whoosh(0.28), t0 - 0.12, 0.18, 0.2 * (1 if i % 2 else -1))
    for k in ("T02", "T03", "T04", "T05"):
        s, d = C[k]
        for j in range(int(d / 0.07)):
            m.put(m.sfx, S.tik(0.02), s + j * 0.07, 0.12, 0.3)
    for j in range(3):
        m.put(m.sfx, S.kumanda(), C["E02"][0] + 0.1 + j * 0.45, 0.6, 0.3)
    m.put(m.sfx, bip(), C["C01"][0] - 0.25, 0.6, -0.3)
    m.put(m.sfx, S.boing(0.45), C["E03"][0], 0.3)
    m.put(m.sfx, S.kayit_cizik(0.45), C["R01"][0] - 0.2, 0.5)
    m.put(m.sfx, S.ding(196, 2.0), C["R01"][0] + 0.05, 0.6)
    m.put(m.sfx, S.gulp(0.3), C["E04"][0] - 0.1, 0.4)
    n = int((CEK[-1][0] - C["T05"][0]) * S.SR); tt = np.arange(n) / S.SR
    dr = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt)) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * tt)) * np.minimum(tt / 0.8, 1) * 0.25
    m.put(m.muz, dr, C["T05"][0] - 0.2, 1.0)
    m.put(m.sfx, S.dum_dum(), TEPKI + 0.45, 0.6)
    S.komik_muzik(m, CEK[-1][0] + 0.2, TOPLAM - 0.2, 100, 0.09, 110.0)
    for k in SIRA:
        m.ses(vox(k), C[k][0], 1.0 if not k.startswith("T") else 1.4)
    m.yaz(yol)


# ================================================================ giriş
if os.path.exists(os.path.join(VP, "bosluk.json")):
    C, CEK, TEPKI, KART, TOPLAM = zaman()


def still(ts):
    os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
    for t in ts:
        kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"k_{float(t):05.2f}.png"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        C, CEK, TEPKI, KART, TOPLAM = zaman()
        miks(os.path.join(HERE, "render", "audio.wav"))
        for k in SIRA:
            print(f"{k} {C[k][0]:6.2f}-{C[k][0] + C[k][1]:6.2f}")
        print(f"tepki {TEPKI:.2f} kart {KART:.2f} toplam {TOPLAM:.2f}")
    elif cmd == "still":
        still(sys.argv[2:])
    elif cmd == "render":
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "TUPLU_DAMAT_B3.mp4"), os.path.join(HERE, "render", "audio.wav"))
        print("hazır")
