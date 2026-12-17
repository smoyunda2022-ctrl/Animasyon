"""ROBOT GELİN – Bölüm 12 "Kombi Savaşı".

Kullanım:  python3 sesler.py  ->  python3 bolum.py plan / still2 0.3 ..  ->  python3 bolum.py render
"""
import functools
import json
import math
import os
import subprocess
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ortak as O  # noqa: E402
M = O.M
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S  # noqa: E402
from motor import W, H, FPS, hx, dol, kont, elips, yuv, koyu  # noqa: E402

FILIGRAN = "@robotgelinanimasyondizi"
VP = os.path.join(HERE, "voices_p")
RENDER = os.path.join(HERE, "render")
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- replikler ve zamanlama
LINES = {
    "N46": ["Bu ne?!", "Doğalgaz 5.200 lira!"],
    "L41": ["Oda sıcaklığı 14 derece.", "Mehmet Bey'in donma riski %80."],
    "N47": ["Bitti bu iş!"],
    "L42": ["Isıtma modu açıldı."],
    "N48": ["Hıh...", "biraz daha aç bakalım."],
    "M15": ["Anne...", "kombiyi kim kapattı?!"],
}
SIRA = list(LINES)


def _sure0(k):
    import wave
    w = wave.open(os.path.join(VP, k + ".wav")); return w.getnframes() / w.getframerate()


def _bos0(k):
    return json.load(open(os.path.join(VP, "bosluk.json")))[k]


def _hiza_kel(k, bas):
    w = [x for x in json.load(open(os.path.join(VP, k + ".hiza.json")))["words"] if x["text"].strip()]
    return [x for x in w if x["text"].lower().startswith(bas)][0]


def _plan():
    B, E = {}, {}
    son = lambda k: B[k] + _sure0(k)  # noqa: E731
    B["N46"] = 0.3
    E["FATURA_Y"] = B["N46"] + _hiza_kel("N46", "doğal")["start"] - 0.05      # "Doğalgaz 5.200" faturaya yakın
    E["KIS1"] = son("N46") + 0.02                                             # kaynana kombiyi kısar
    B["L41"] = E["KIS1"] + 0.75
    E["HUDM"] = B["L41"] + _hiza_kel("L41", "mehmet")["start"] - 0.08
    E["AC1"] = son("L41") + 0.05                                              # Lina geri açar
    E["SAVAS"] = E["AC1"] + 0.62                                              # kıs-aç montajı
    E["SAVAS_SON"] = E["SAVAS"] + 2.4
    B["N47"] = E["SAVAS_SON"] + 0.15
    B["L42"] = son("N47") + 0.2
    B["N48"] = son("L42") + 0.35
    E["SKOR1"] = B["N48"] + 0.9
    E["DONGU"] = son("N48") + 0.3
    E["TOPLAM"] = E["DONGU"] + 1.6
    B["M15"] = E["TOPLAM"] + 0.25                                            # yalnız kancada duyulur
    E["TAKIP"] = E["HUDM"] + 0.15
    E["SONKAPI"] = E["TOPLAM"] + 9
    for k_ in ("BEGEN", "KAFA"):
        E[k_] = -99.0
    for k_ in ("KAPAT", "KART", "ATIS", "PAYLAS"):
        E[k_] = 9999.0
    return B, E


BASLA, _E = _plan()
globals().update(_E)



@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    r = np.sqrt((x[np.abs(x) > 0.02] ** 2).mean())
    x = x * (0.16 / max(r, 1e-6))
    return x


@functools.lru_cache(None)
def bosluk():
    return json.load(open(os.path.join(VP, "bosluk.json")))


def sure(k):
    return len(vox(k)) / S.SR


@functools.lru_cache(None)
def zarf(k):
    x = vox(k)
    hop = S.SR // FPS
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ref = np.percentile(e[e > 0.01], 90) if (e > 0.01).any() else 1
    v = np.clip((e / ref - 0.12) / 0.8, 0, 1)
    for i in range(1, len(v)):
        v[i] = max(v[i], v[i - 1] * 0.55)
    return v


def konusan(t):
    for k, s in BASLA.items():
        if s <= t < s + sure(k):
            return k
    return None


def agiz(t, k):
    s = BASLA[k]
    if not (s <= t < s + sure(k)):
        return 0.0
    z = zarf(k)
    return float(z[min(int((t - s) * FPS), len(z) - 1)])


def parca(t, k):
    """Altyazı satırı: her satır, ilk kelimesinin gerçekten söylendiği anda başlar (hizalamadan)."""
    s = BASLA[k]
    ws = kelimeler(k)
    i = 0
    for pi in range(1, len(LINES[k])):
        bas_ = min(w[2] for w in ws if w[0] == pi)
        if t >= s + bas_ - 0.06:
            i = pi
    return LINES[k][i]


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def kirp(t, ofs=0.0):
    return ((t + ofs) % 3.1) < 0.12


# ---------------------------------------------------------------- yazı yardımcıları
def yazi(c, metin, x, y, boy, renk="#ffffff", kontur=10, a=1.0, font="DejaVu Sans", agir=1, hiza=0.5, kontur_renk=(0, 0, 0)):
    c.save()
    c.select_font_face(font, 0, agir); c.set_font_size(boy)
    e = c.text_extents(metin)
    c.move_to(x - e.x_advance * hiza, y); c.text_path(metin)
    if kontur:
        c.set_source_rgba(*kontur_renk, a); c.set_line_width(kontur); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*hx(renk, a)); c.fill()
    c.restore()
    return e.x_advance


KELIME_SAY = {"5.200": 4, "14": 2, "%80.": 2}


@functools.lru_cache(None)
def kelimeler(k):
    """Repliğin kelimeleri: (parça no, kelime, başlangıç, bitiş) — ElevenLabs hizalamasından."""
    w = [x for x in json.load(open(os.path.join(VP, k + ".hiza.json")))["words"] if x["text"].strip()]
    out, i = [], 0
    for pi, ph in enumerate(LINES[k]):
        for tok in ph.split():
            n_ = KELIME_SAY.get(tok, 1)                              # "36,5" = otuz altı buçuk (3 kelime)
            out.append((pi, tok, w[i]["start"], w[i + n_ - 1]["end"])); i += n_
    return out


VURGU = {"L": "#29d3ff", "N": "#ff3b3b", "M": "#ffd02a", "C": "#7be04a"}


def altyazi(c, t):
    """Kelime kelime yanan altyazı: konuşulan kelime renkli ve büyür."""
    k = konusan(t)
    if not k:
        return
    dt = t - BASLA[k]
    ws = kelimeler(k)
    pi = LINES[k].index(parca(t, k))
    satir = [w for w in ws if w[0] == pi]
    aktif = None
    for j, w in enumerate(satir):
        if dt >= w[2] - 0.02:
            aktif = j
    y = 1300
    c.save()
    telefonda = False
    c.select_font_face("DejaVu Sans", 0, 1); boy = 50 if telefonda else 62; c.set_font_size(boy)
    bosl = 36 if telefonda else 44
    sinir = 640 if telefonda else 960
    # satırlara sar
    satirlar, cur, gen = [], [], 0
    for j, w in enumerate(satir):
        e = c.text_extents(w[1]).x_advance
        if cur and gen + bosl + e > sinir:
            satirlar.append(cur); cur, gen = [], 0
        cur.append((j, w[1], e)); gen += (bosl if len(cur) > 1 else 0) + e
    if cur:
        satirlar.append(cur)
    lh = boy * 1.2
    top = y - lh * len(satirlar) / 2
    for si, sat in enumerate(satirlar):
        gen = sum(e for _, _, e in sat) + bosl * (len(sat) - 1)
        x = W / 2 - gen / 2
        yb = top + lh * (si + 0.8)
        for j, kel, e in sat:
            ak = j == aktif
            sc = 1.0
            if ak:
                p = min(1, (dt - satir[j][2]) / 0.08) if dt >= satir[j][2] else 0
                sc = 1.0 + 0.1 * math.sin(min(1, p) * math.pi / 2)
            c.save(); c.translate(x + e / 2, yb - boy * 0.35); c.scale(sc, sc); c.translate(-e / 2, boy * 0.35)
            c.move_to(0, 0); c.text_path(kel)
            c.set_source_rgb(0, 0, 0); c.set_line_width(13); c.set_line_join(1); c.stroke_preserve()
            c.set_source_rgba(*hx(VURGU[k[0]] if ak else "#ffffff")); c.fill()
            c.restore()
            x += e + bosl
    c.restore()


def filigran(c):
    yazi(c, FILIGRAN, 65, 318, 32, "#ffffff", 5, 0.85, hiza=0)


# ---------------------------------------------------------------- dekor
KAPI = (770, 420, 460, 1100)       # koridor yüzeyinde kapı (x, y, w, h); ox=260 ile ekranda x 510..970


def kapi_panel(c, x, y, w, h, ac=0.0):
    """Ahşap kapı kanadı; ac=0 kapalı, 1 tam açık (menteşe solda)."""
    ww = w * (1 - 0.88 * ac)
    if ww < 4:
        return
    g = cairo.LinearGradient(x, 0, x + ww, 0)
    g.add_color_stop_rgb(0, *hx("#8d5a36")[:3]); g.add_color_stop_rgb(1, *hx("#a8714a" if ac < 0.5 else "#6e4327")[:3])
    c.rectangle(x, y, ww, h); c.set_source(g); c.fill_preserve(); c.set_source_rgba(0.25, 0.12, 0.05, 1); c.set_line_width(5); c.stroke()
    for py, ph in ((0.07, 0.38), (0.52, 0.4)):
        c.rectangle(x + ww * 0.14, y + h * py, ww * 0.72, h * ph); c.set_source_rgba(0.3, 0.15, 0.06, 0.55); c.set_line_width(4); c.stroke()
    elips(c, x + ww * 0.86, y + h * 0.5, 16, 16); dol(c, "#e3b23c", 3)


def _koridor(c):
    g = cairo.LinearGradient(0, 0, 0, 1500)
    g.add_color_stop_rgb(0, *hx("#e9dcc0")[:3]); g.add_color_stop_rgb(1, *hx("#d8c49c")[:3])
    c.rectangle(0, 0, 1600, 1500); c.set_source(g); c.fill()
    for x in range(0, 1600, 70):                    # çizgili duvar kâğıdı
        c.rectangle(x, 0, 26, 1180); c.set_source_rgba(1, 1, 1, 0.13); c.fill()
    c.rectangle(0, 1180, 1600, 340); c.set_source_rgb(*hx("#7d5233")[:3]); c.fill()     # lambri
    for x in range(20, 1600, 180):
        c.rectangle(x, 1215, 150, 260); c.set_source_rgba(0, 0, 0, 0.15); c.set_line_width(5); c.stroke()
    c.rectangle(0, 1160, 1600, 26); c.set_source_rgb(*hx("#5e3b22")[:3]); c.fill()
    c.rectangle(0, 1500, 1600, 420); c.set_source_rgb(*hx("#6b4423")[:3]); c.fill()     # parke
    for y in range(1520, 1920, 46):
        c.move_to(0, y); c.line_to(1600, y); c.set_source_rgba(0, 0, 0, 0.12); c.set_line_width(3); c.stroke()
    c.rectangle(0, 1600, 1600, 260); c.set_source_rgb(*hx("#9b2335")[:3]); c.fill()     # yolluk
    for x in range(30, 1600, 120):
        c.move_to(x, 1730); c.line_to(x + 40, 1660); c.line_to(x + 80, 1730); c.line_to(x + 40, 1800); c.close_path()
        c.set_source_rgba(1, 0.85, 0.5, 0.45); c.fill()
    x, y, w, h = KAPI
    c.rectangle(x - 34, y - 34, w + 68, h + 34); dol(c, "#5a361d", 5)                  # kasa
    kapi_panel(c, x, y, w, h)
    c.rectangle(250, 380, 240, 300); dol(c, "#b88a3e", 6)                               # tablo
    c.rectangle(275, 405, 190, 250); c.set_source_rgb(*hx("#8fb3c9")[:3]); c.fill()
    c.move_to(275, 655); c.line_to(370, 520); c.line_to(465, 655); c.set_source_rgb(*hx("#5f8a5a")[:3]); c.fill()
    elips(c, 370, 840, 46, 30); c.set_source_rgb(*hx("#f6d77a")[:3]); c.fill()          # aplik
    rg = cairo.RadialGradient(370, 840, 10, 370, 840, 320)
    rg.add_color_stop_rgba(0, 1, 0.92, 0.6, 0.45); rg.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
    c.arc(370, 840, 320, 0, 2 * math.pi); c.set_source(rg); c.fill()


def _salon(c):
    g = cairo.LinearGradient(0, 0, 0, 1500)
    g.add_color_stop_rgb(0, *hx("#f3e3c4")[:3]); g.add_color_stop_rgb(1, *hx("#e9cfa5")[:3])
    c.rectangle(0, 0, 1600, 1500); c.set_source(g); c.fill()
    for x in range(0, 1600, 90):            # damask desenli duvar kağıdı
        for y in range(40, 1450, 130):
            ox = 45 if (y // 130) % 2 else 0
            c.save(); c.translate(x + ox, y)
            c.move_to(0, -26); c.curve_to(18, -10, 18, 10, 0, 26); c.curve_to(-18, 10, -18, -10, 0, -26)
            c.set_source_rgba(0.75, 0.55, 0.35, 0.22); c.fill(); c.restore()
    c.rectangle(0, 1180, 1600, 26); dol(c, "#c99a62", 3)              # süpürgelik çıtası
    c.rectangle(0, 1206, 1600, 714); dol(c, "#9a5f3c", 0, False)     # parke
    for y in range(1240, 1920, 70):
        c.move_to(0, y); c.line_to(1600, y); c.set_source_rgba(0.35, 0.18, 0.08, 0.45); c.set_line_width(3); c.stroke()
    # halı
    c.move_to(150, 1500); c.line_to(1450, 1500); c.line_to(1600, 1920); c.line_to(0, 1920); c.close_path(); dol(c, "#a3243a")
    c.move_to(230, 1540); c.line_to(1370, 1540); c.line_to(1490, 1900); c.line_to(110, 1900); c.close_path()
    c.set_source_rgba(*hx("#e8b04a")); c.set_line_width(10); c.stroke()
    for k in range(7):
        elips(c, 340 + k * 155, 1720, 34, 22); c.set_source_rgba(*hx("#1f4d7a")); c.fill()
    # pencere + tül
    x0, y0, x1, y1 = 900, 330, 1330, 980
    c.rectangle(x0 - 16, y0 - 16, x1 - x0 + 32, y1 - y0 + 32); dol(c, "#ffffff", 4)
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgb(0, *hx("#8fcff2")[:3]); g.add_color_stop_rgb(1, *hx("#dff3fb")[:3])
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source(g); c.fill()
    for k in range(14):                     # tül perde
        xx = x0 - 30 + k * 34
        c.move_to(xx, y0 - 30); c.curve_to(xx + 14, y0 + 200, xx - 12, y0 + 420, xx + 8, y1 + 40)
        c.set_source_rgba(1, 1, 1, 0.45); c.set_line_width(22); c.stroke()
    c.rectangle(x0 - 70, y0 - 56, x1 - x0 + 140, 20); dol(c, "#7a4a2a", 3)
    # vitrin (porselen dolabı)
    c.rectangle(80, 420, 380, 760); dol(c, "#6e4126", 5)
    for r in range(3):
        c.rectangle(110, 460 + r * 210, 320, 180); c.set_source_rgba(0.75, 0.88, 0.95, 0.55); c.fill_preserve(); kont(c, 3)
        for k in range(4):
            elips(c, 150 + k * 78, 600 + r * 210, 26, 12); dol(c, "#ffffff", 2)
            elips(c, 150 + k * 78, 585 + r * 210, 16, 20); dol(c, "#ffffff" if k % 2 else "#d6e6f5", 2)
    # duvar saati ve gelinlik fotoğrafı
    c.rectangle(560, 420, 230, 290); dol(c, "#c8a050", 6)
    c.rectangle(580, 440, 190, 250); c.set_source_rgba(*hx("#f4ead8")); c.fill()
    elips(c, 675, 520, 34, 38); dol(c, "#e9b996", 3)
    c.move_to(630, 690); c.curve_to(640, 590, 710, 590, 720, 690); dol(c, "#ffffff", 3)
    yazi(c, "1979", 675, 676, 26, "#b08040", 0)
    # kanepe (arkada)
    yuv(c, 420, 1000, 760, 260, 60); dol(c, "#5b7f6a", 5)
    for k in range(3):
        yuv(c, 450 + k * 240, 1040, 220, 140, 30); c.set_source_rgba(*koyu("#5b7f6a", 0.85)); c.fill_preserve(); kont(c, 3)
    c.move_to(470, 1000)
    for k in range(17):
        c.arc(490 + k * 40, 1000, 18, 0, math.pi)
    c.set_source_rgb(1, 1, 1); c.fill()      # dantel örtü


@functools.lru_cache(None)
def salon_yuzey(bulanik=False):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1600, 1920)
    _salon(cairo.Context(s))
    if bulanik:
        from PIL import Image, ImageFilter
        a = M.surf_np(s) if False else np.ndarray((1920, 1600, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        im = Image.fromarray(a[..., [2, 1, 0, 3]].copy()).filter(ImageFilter.GaussianBlur(9))
        b = np.asarray(im)[..., [2, 1, 0, 3]].copy()
        s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1600, 1920)
        np.ndarray((1920, 1600, 4), np.uint8, s2.get_data(), strides=(s2.get_stride(), 4, 1))[:] = b
        s2.mark_dirty()
        return s2
    return s


def salon(c, ox=260, bulanik=False, karart=0.0):
    c.set_source_surface(salon_yuzey(bulanik), -ox, 0); c.paint()
    if karart:
        c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, karart); c.fill()


def sis(c, x, y, r, a):
    if a <= 0:
        return
    for k in range(9):
        aa = k * 2.39
        rr = r * (0.35 + 0.08 * k)
        elips(c, x + math.cos(aa) * r * 0.45, y + math.sin(aa) * r * 0.3, rr, rr * 0.8)
        c.set_source_rgba(0.85, 0.95, 1, a * 0.35); c.fill()


def ter(c, x, y, t, a=1.0):
    for k in range(2):
        yy = y + ((t * 220 + k * 70) % 140)
        c.move_to(x + k * 30, yy - 20); c.curve_to(x + k * 30 + 12, yy, x + k * 30 + 12, yy + 14, x + k * 30, yy + 16)
        c.curve_to(x + k * 30 - 12, yy + 14, x + k * 30 - 12, yy, x + k * 30, yy - 20)
        c.set_source_rgba(0.6, 0.85, 1, 0.9 * a); c.fill_preserve(); kont(c, 2.5)


# ---------------------------------------------------------------- HUD (Lina'nın gözü)
def hud(c, t, baslik="LİN-4 · GÖRÜŞ"):
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.0, 0.55, 0.85, 0.14); c.fill()
    for y in range(0, H, 6):
        c.rectangle(0, y, W, 2); c.set_source_rgba(0, 0.1, 0.2, 0.10); c.fill()
    sy = (t * 900) % H                         # tarama çizgisi
    g = cairo.LinearGradient(0, sy - 80, 0, sy)
    g.add_color_stop_rgba(0, 0.3, 0.9, 1, 0); g.add_color_stop_rgba(1, 0.3, 0.9, 1, 0.35)
    c.rectangle(0, sy - 80, W, 80); c.set_source(g); c.fill()
    for (x, y, dx, dy) in ((70, 380, 1, 1), (1010, 380, -1, 1), (70, 1560, 1, -1), (1010, 1560, -1, -1)):
        c.move_to(x, y + dy * 70); c.line_to(x, y); c.line_to(x + dx * 70, y)
        c.set_source_rgba(0.4, 0.95, 1, 0.9); c.set_line_width(6); c.stroke()
    yazi(c, baslik, 100, 440, 30, "#8ff0ff", 0, 0.95, font="DejaVu Sans Mono", hiza=0)
    yazi(c, "PİL %%%d" % (97 - int(t) // 6), 980, 440, 28, "#8ff0ff", 0, 0.95, font="DejaVu Sans Mono", hiza=1)
    if int(t * 3) % 2 == 0:
        elips(c, 92, 470, 9, 9); c.set_source_rgba(1, 0.3, 0.3, 0.9); c.fill()


def hedef(c, x, y, r, t, etiket="", renk=(1, 0.25, 0.25), kilit=1.0, alt=False):
    rr = r * (1 + 1.5 * (1 - ease(kilit)))
    c.save(); c.translate(x, y); c.rotate((1 - kilit) * 1.2)
    for k in range(4):
        c.save(); c.rotate(k * math.pi / 2)
        c.move_to(-rr, -rr + 40); c.line_to(-rr, -rr); c.line_to(-rr + 40, -rr)
        c.set_source_rgba(*renk, 0.95); c.set_line_width(7); c.stroke(); c.restore()
    c.move_to(-18, 0); c.line_to(18, 0); c.move_to(0, -18); c.line_to(0, 18)
    c.set_source_rgba(*renk, 0.9); c.set_line_width(4); c.stroke()
    c.restore()
    if etiket and kilit > 0.7:
        c.save(); c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(34)
        e = c.text_extents(etiket)
        bx = min(max(x - e.x_advance / 2 - 14, 70), W - 70 - e.x_advance - 28)
        ly = y + rr + 16 if alt else y - rr - 66
        c.rectangle(bx, ly, e.x_advance + 28, 50); c.set_source_rgba(*renk, 0.85); c.fill()
        c.move_to(bx + 14, ly + 36); c.set_source_rgb(1, 1, 1); c.show_text(etiket); c.restore()


def damga(c, metin, x, y, t0, t, renk="#ff2a2a", boy=78, aci=-0.12):
    p = ramp(t, t0, t0 + 0.12)
    if p <= 0:
        return
    s = 1 + 1.4 * (1 - ease(p))
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(boy)
    e = c.text_extents(metin)
    yuv(c, -e.x_advance / 2 - 26, -boy * 0.95, e.x_advance + 52, boy * 1.25, 12)
    c.set_source_rgba(*hx(renk, p)); c.set_line_width(10); c.stroke()
    c.move_to(-e.x_advance / 2, boy * 0.02); c.text_path(metin); c.set_source_rgba(*hx(renk, p)); c.fill()
    c.restore()


# ---------------------------------------------------------------- kamera yardımcıları
def yakinlas(c, t, t0, z1, fx, fy, d=0.14):
    p = ease(ramp(t, t0, t0 + d))
    z = 1 + (z1 - 1) * p
    c.translate(fx, fy); c.scale(z, z); c.translate(-fx, -fy)


def sars(c, t, t0, d, guc):
    p = ramp(t, t0, t0 + d)
    if 0 < p < 1:
        a = guc * (1 - p)
        c.translate(a * math.sin(t * 97), a * math.cos(t * 83))


@functools.lru_cache(None)
def hiza(k):
    d = json.load(open(os.path.join(VP, k + ".hiza.json")))
    return [(ch["start"], ch["end"], ch["text"]) for ch in d["characters"]]


def vis(t, k):
    """Konuşulan harfe göre ağız şekli (A, E, O, M, F, S)."""
    if not k or not (BASLA[k] <= t < BASLA[k] + sure(k)):
        return None
    dt = math.floor((t - BASLA[k] + 0.03) * 20) / 20    # 50 ms'de bir şekil: titremesin
    for _, _, a, b in kelimeler(k):
        if a - 0.03 <= dt < b:
            break
    else:
        return "M"                                 # kelime arası: dudaklar kapalı
    for a, b, h in hiza(k):
        if a <= dt < max(b, a + 0.05):
            return O.harf_sekil(h) or "S"
    return "S"


@functools.lru_cache(None)
def _enerji_dizi(k):
    z = zarf(k)
    n = 7
    return np.convolve(z, np.ones(n) / n, "same")


def enerji(t, k):
    if not k or not (BASLA[k] <= t < BASLA[k] + sure(k)):
        return 0.0
    z = _enerji_dizi(k)
    return float(z[min(int((t - BASLA[k]) * FPS), len(z) - 1)])


# tepki anlarında esneyip zıplama (squash & stretch) — karakter -> zamanlar
POP = {}


def _pop_olcek(ad, t):
    sx = sy = 1.0
    for t0 in POP.get(ad, ()):
        ph = t - t0
        if 0 <= ph < 0.6:
            d = math.exp(-ph / 0.11) * math.cos(ph * 26)
            sx *= 1 - 0.07 * d; sy *= 1 + 0.10 * d
    return sx, sy


def kisi(c, x, y, s, ad, stt, t):
    """motor.kisi + canlılık: konuşurken el/baş hareketi, robotik kafa, tepki zıplaması."""
    k = stt.pop("_k", None); kim = stt.pop("_ad", ad)
    e = enerji(t, k)
    faz = len(kim) * 1.7
    robot = ad.startswith("lina") or ad == "cakma"
    if robot:
        adim = round(math.sin(t * 1.1 + faz) * 1.6) * 3.5          # servo: kademeli kafa açısı
        stt["bas_aci"] = stt.get("bas_aci", 0) + adim + 5 * e * (1 if int(t * 3) % 2 else -1) * 0.4
    else:
        stt["bas_aci"] = stt.get("bas_aci", 0) + 1.6 * math.sin(t * 0.9 + faz) + 4.0 * e * math.sin(t * 6.5 + faz)
        stt["bas_dy"] = stt.get("bas_dy", 0) - 6 * e * max(0, math.sin(t * 9 + faz))
    if "eller" not in stt and e > 0.05:                               # konuşma jestleri
        if robot:
            kalk = round(e * 3) / 3
            stt["eller"] = {"sol": (-128, 380), "sag": (150 + 40 * kalk, 360 - 240 * kalk)}
            stt["el_sag"] = "acik"
        else:
            a1, a2 = math.sin(t * 5.3 + faz), math.sin(t * 4.1 + faz + 1.3)
            stt["eller"] = {"sol": (-160 - 40 * e * a1, 330 - 200 * e - 50 * e * a2),
                            "sag": (160 + 40 * e * a2, 330 - 170 * e - 50 * e * a1)}
            stt["el_sol"] = stt["el_sag"] = "acik"
    sx, sy = _pop_olcek(ad if not ad.startswith("lina") else "lina", t)
    c.save()
    ay = y + 520 * s
    c.translate(x, ay); c.scale(sx, sy); c.translate(-x, -ay)
    M.kisi(c, x, y, s, ad, stt, t)
    c.restore()


# ---------------------------------------------------------------- ses tasarımı
SR = S.SR


def _n(d):
    return int(d * SR)


def tt(d):
    return np.arange(_n(d)) / SR


def gurultu(d):
    return rng.standard_normal(_n(d))


def bas_vurus(f0=70, d=0.9):
    """'Boom' tepkisi: derin, hafif distorsiyonlu bas düşüşü."""
    t = tt(d)
    f = f0 * (1 + 1.2 * np.exp(-t / 0.03))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35)
    return np.tanh(x * 2.2) * 0.8 + S.lp(gurultu(d), 400) * np.exp(-t / 0.02) * 0.6


def sapla(d=0.25):
    t = tt(d)
    return S.bp(gurultu(d), 300, 3000) * np.exp(-t / 0.03) * 1.2 + np.sin(2 * np.pi * 140 * t) * np.exp(-t / 0.05) * 0.6


def bip(f=2000, d=0.08, g=0.3):
    t = tt(d)
    return np.sin(2 * np.pi * f * t) * np.minimum(1, (d - t) / 0.01) * np.minimum(1, t / 0.003) * g


def buzzer(d=0.38):
    t = tt(d)
    x = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 151.5 * t)) * 0.5
    return S.lp(x, 2500) * np.minimum(1, (d - t) / 0.03) * 0.35


def servo(d=0.7, f0=180, f1=520):
    t = tt(d)
    f = f0 + (f1 - f0) * t / d
    x = 2 * ((np.cumsum(f) / SR) % 1) - 1
    return S.bp(x, 300, 3000) * np.sin(np.pi * t / d) ** 0.5 * 0.35


def fiss(d=0.5):
    t = tt(d)
    return S.bp(gurultu(d), 2500, 9000) * np.minimum(1, t / 0.02) * np.exp(-t / (d * 0.5)) * 0.7


def bant_yirt(d=0.35):
    t = tt(d)
    am = 0.5 + 0.5 * (rng.random(_n(d) // 200 + 1).repeat(200)[:_n(d)] > 0.4)
    return S.bp(gurultu(d), 1200, 7000) * am * np.minimum(1, (d - t) / 0.05) * 0.8


def ding_dong():
    out = np.zeros(_n(1.6))
    for f, t0 in ((660, 0), (523, 0.45)):
        x = S.ding(f, 1.1) * 1.4
        i = _n(t0); out[i:i + len(x)] += x[:len(out) - i]
    return out


def geri_sar(d=0.8):
    t = tt(d)
    f = 400 + 2600 * (t / d) ** 2
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.15 + S.bp(gurultu(d), 1500, 6000) * 0.25
    return x * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.05)


def islik():
    """Western düello ıslığı (özgün motif): kayarak yükselen ve inen ıslık + çan."""
    notlar = [(659, 1320, 0.0, 0.55), (1175, 1175, 0.6, 0.25), (988, 988, 0.88, 0.25), (880, 659, 1.16, 0.75)]
    out = np.zeros(_n(2.4))
    for f0, f1, t0, d in notlar:
        t = tt(d)
        f = f0 + (f1 - f0) * np.minimum(1, t / (d * 0.6)) + 6 * np.sin(2 * np.pi * 6 * t)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.04) * np.minimum(1, (d - t) / 0.08)
        x += S.bp(gurultu(d), 1500, 4000) * 0.03
        i = _n(t0); out[i:i + len(x)] += x[:len(out) - i] * 0.35
    eko = np.zeros_like(out); g = _n(0.22)
    eko[g:] = out[:-g] * 0.35; eko[2 * g:] += out[:-2 * g] * 0.15
    return out + eko


def ruzgar(d):
    t = tt(d)
    return S.bp(gurultu(d), 200, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.4 * t)) * 0.25


def rimshot():
    out = np.zeros(_n(1.6))
    for f, t0 in ((190, 0.0), (150, 0.16)):
        t = tt(0.3)
        x = np.sin(2 * np.pi * f * t * (1 + 0.3 * np.exp(-t / 0.02))) * np.exp(-t / 0.1) * 0.7
        x += S.bp(gurultu(0.3), 1500, 5000) * np.exp(-t / 0.04) * 0.4
        i = _n(t0); out[i:i + len(x)] += x
    t = tt(1.2)
    cym = S.hp(gurultu(1.2), 5000) * np.exp(-t / 0.35) * 0.5 + S.bp(gurultu(1.2), 1500, 4000) * np.exp(-t / 0.05) * 0.5
    i = _n(0.34); out[i:i + len(cym)] += cym[:len(out) - i]
    return out


def cirkin_trombon():
    """'Vah vah vah vaaah' hüzünlü trombon."""
    out = np.zeros(_n(2.2))
    for k, (f, t0, d) in enumerate(((233, 0, 0.3), (220, 0.35, 0.3), (208, 0.7, 0.3), (196, 1.05, 1.0))):
        t = tt(d)
        ff = f + (8 * np.sin(2 * np.pi * 6 * t) if k == 3 else 0)
        x = sum(np.sin(2 * np.pi * ff * h * t) / h for h in range(1, 7))
        x = S.lp(x, 1500) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.08)
        i = _n(t0); out[i:i + len(x)] += x[:len(out) - i] * 0.3
    return out


def cirit(d):
    """Cırcır böceği gecesi."""
    out = np.zeros(_n(d))
    t0 = 0.0
    while t0 < d - 0.3:
        for j in range(3):
            t = tt(0.03)
            x = np.sin(2 * np.pi * 4300 * t) * np.sin(np.pi * t / 0.03) * 0.06
            i = _n(t0 + j * 0.05)
            out[i:i + len(x)] += x[:len(out) - i]
        t0 += 0.55 + rng.random() * 0.25
    return out


def gerilim_pad(d):
    t = tt(d)
    x = sum(np.sin(2 * np.pi * f * t + p) for f, p in ((55, 0), (82.4, 1), (77.8, 2)))
    return S.lp(x, 500) * np.minimum(1, t / 1.0) * 0.12


def robot_arp(t0, t1, m, g=0.06):
    """Lina'ya özgü küçük 'chiptune' arpej katmanı."""
    nota = [440, 554, 659, 880, 659, 554]
    t = t0; k = 0
    while t < t1:
        d = 0.11
        tt_ = tt(d)
        x = np.sign(np.sin(2 * np.pi * nota[k % 6] * tt_)) * np.exp(-tt_ / 0.05)
        m.put(m.muz, S.lp(x, 3000) * g, t, 1.0, 0.25)
        t += 0.125; k += 1


def yukle(p):
    return S.load(p) if os.path.exists(p) else np.zeros(10)


class Miks2(S.Miks):
    """Konuşma öncelikli miks: replik sırasında müzik ~-20 dB, efekt ~-12 dB."""
    MUZ, SFX = 0.55, 0.42

    def zarf(self):
        k = np.ones(int(0.12 * SR)) / int(0.12 * SR)
        d = np.clip(np.convolve(self.maske, k, "same") * 1.5, 0, 1)
        g = np.copy(d)                       # hızlı in, yavaş çık
        for i in range(1, len(g)):
            g[i] = max(d[i], g[i - 1] * (1 - 1 / (0.25 * SR)))
        return g

    def bed(self):
        g = self.zarf()
        return self.muz * (self.MUZ * (1 - 0.9 * g))[:, None] + self.sfx * (self.SFX * (1 - 0.75 * g))[:, None]

    def yaz(self, yol):
        mix = self.vox + self.bed()
        mix = np.tanh(mix * 1.05) / np.tanh(1.05)
        mix *= 0.89 / max(np.abs(mix).max(), 1e-6)
        import wave
        w = wave.open(yol, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()


SFX = os.path.join(HERE, "..", "sfx")


@functools.lru_cache(None)
def fx(ad, tepe=0.8):
    """ElevenLabs efekti: tepe değerine normalize."""
    x = yukle(os.path.join(SFX, ad + ".mp3"))
    return x * (tepe / max(np.abs(x).max(), 1e-6))


def dongu(ad, d, fade=0.4):
    """Müzik altlığını d saniyeye çapraz geçişle uzat."""
    x = fx(ad, 0.6); n = _n(d); f = _n(fade)
    out = np.zeros(n + len(x)); i = 0
    rampa = np.linspace(0, 1, f)
    while i < n:
        y = x.copy(); y[:f] *= rampa; y[-f:] *= rampa[::-1]
        out[i:i + len(y)] += y; i += len(y) - f
    out = out[:n]
    out[-f:] *= rampa[::-1]
    return out

@functools.lru_cache(None)
def gum_ses():
    """Telefon hoparlöründe de duyulan GÜM: ElevenLabs darbesi + doyurulmuş orta frekans gövde + tık."""
    sr = S.SR
    n = int(0.55 * sr); tt = np.arange(n) / sr
    f = 320 * np.exp(-tt / 0.05) + 130                     # perdesi düşen gövde
    govde = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt / 0.16)
    govde = np.tanh(govde * 7.0) / np.tanh(7.0)             # doyurma: telefonda duyulan harmonikler
    tik = S.bp(np.random.default_rng(3).normal(0, 1, n), 1200, 4500) * np.exp(-tt / 0.012) * 0.6
    el = fx("gum1", 1.0)[:n]
    el = np.pad(el, (0, n - len(el)))
    x = 0.75 * govde + 0.45 * S.hp(el, 110) + tik
    x = S.hp(x, 125)
    return x / max(np.abs(x).max(), 1e-6) * 0.95


def kelime_gum(c, t):
    c.save()
    c.select_font_face("DejaVu Sans", 0, 1)
    boy = 74; c.set_font_size(boy)
    bosl = 34
    satirlar = {0: [], 1: [], 2: []}
    for (k, sat, renk), t0 in zip(GUM_KEL, GUM_T):
        satirlar[sat].append((k, renk, t0, c.text_extents(k).x_advance))
    for sat, kel in satirlar.items():
        if not kel:
            continue
        gen = sum(e for *_, e in kel) + bosl * (len(kel) - 1)
        olc = min(1.0, 940 / gen)
        c.save(); c.translate(W / 2, GUM_Y + sat * 90); c.scale(olc, olc); c.translate(-W / 2, -(GUM_Y + sat * 90))
        x = W / 2 - gen / 2
        y = GUM_Y + sat * 90
        for k, renk, t0, e in kel:
            if t >= t0:
                p = ease(ramp(t, t0, t0 + 0.06))
                sc = 1.35 - 0.35 * p
                c.save(); c.translate(x + e / 2, y - boy * 0.35)
                c.scale(sc, sc); c.translate(-e / 2, boy * 0.35)
                c.move_to(0, 0); c.text_path(k)
                c.set_source_rgba(0, 0, 0, min(1, p * 2)); c.set_line_width(14); c.set_line_join(1); c.stroke_preserve()
                v = ease(ramp(t, t0, t0 + 0.3))                           # düşerken maviden sarıya
                r_ = 0.44 + (1.0 - 0.44) * v; g_ = 0.88 + (0.88 - 0.88) * v; b_ = 1.0 + (0.29 - 1.0) * v
                c.set_source_rgba(r_, g_, b_, min(1, p * 2)); c.fill()
                c.restore()
            x += e + bosl
        c.restore()
    c.restore()



# ================================================================ B4'e özgü
M.KARAKTER["lina_k"] = dict(M.KARAKTER["lina"], goz="#ff2a2a", far="#ff6060")
M.KARAKTER["sevim"] = dict(M.KARAKTER["gulten"], ust="#c2366a", far="#e86fa0", yanak=0.55)
M.KARAKTER["nermin_t"] = dict(M.KARAKTER["nermin"], ust="#3f6fb0")


def _uc(k):
    return BASLA[k] + sure(k)


SKOR = [(-9, 1, 12), (SKOR1, 2, 12)]   # kaynana kazanır: hem fatura yok hem ısınıyor   # (zaman, kaynana, lina)


def skor_durum(t):
    k = l = 0
    for ts, dk, dl in SKOR:
        if t >= ts:
            k, l = dk, dl
    return k, l


def skor_tabela(c, t, y=395, sabit=False):
    k, l = skor_durum(t)
    son, kim = -9, None
    for i, (ts, dk, dl) in enumerate(SKOR):
        if 0 <= ts <= t:
            son = ts; kim = "n" if dk > SKOR[i - 1][1] else "l"
    pop = 0 if sabit else max(0, 1 - (t - son) / 0.35)
    c.save(); c.translate(540, y); c.scale(1 + 0.25 * pop, 1 + 0.25 * pop)
    yuv(c, -330, -42, 660, 84, 42); c.set_source_rgba(0.06, 0.06, 0.1, 0.82); c.fill()
    yuv(c, -330, -42, 660, 84, 42); c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(3); c.stroke()
    yazi(c, "KAYNANA", -190, 13, 34, "#ff6b6b", 0)
    yazi(c, "%d - %d" % (k, l), 0, 17, 50, "#ffffff", 0)
    yazi(c, "LİNA", 200, 13, 34, "#6fe0ff", 0)
    c.restore()
    if pop > 0 and not sabit:
        if kim == "n":
            yazi(c, "+1", 150, y + 22, 56 * (1 + 0.4 * pop), "#ff6b6b", 8, min(1, pop * 2.5))
        else:
            yazi(c, "+1", 715 + 40 * (1 - pop), y - 60 - 80 * (1 - pop), 56, "#6fe0ff", 8, pop)


def tepki(ad, t, d):
    if ad == "lina":
        nk = konusan(t)
        if nk and nk[0] != "L" and d.get("_k") is None:
            d["bas_aci"] = d.get("bas_aci", 0) + 6 * (1 if int((t - BASLA[nk]) * 1.5) % 2 else -1)
    return d


def st(ifade, t, k=None, ad="", **kw):
    d = dict(ifade=ifade, agiz=agiz(t, k) if k else 0.0, kirp=kirp(t, len(ad) * 0.37), bob=3 * math.sin(t * 2.2 + len(ad)),
             _k=k, _ad=ad, vis=vis(t, k) if k else None)
    d.update(kw)
    return tepki(ad, t, d)


POP.update(nazife=(FATURA_Y,), lina=(BASLA["L42"] + 0.3,))


def dunya(k_, lx, ly):
    """Karakterin yerel el koordinatını ekrana çevir."""
    x, y, s = k_
    return x + s * lx, y + s * ly


# ---------------------------------------------------------------- mekânlar
def _mutfak(c):
    g = cairo.LinearGradient(0, 0, 0, 1300)
    g.add_color_stop_rgb(0, *hx("#e8f1e4")[:3]); g.add_color_stop_rgb(1, *hx("#d4e4cf")[:3])
    c.rectangle(0, 0, 1600, 1300); c.set_source(g); c.fill()
    for y in range(820, 1160, 60):                 # tezgâh arası fayans
        for x in range(0, 1600, 60):
            c.rectangle(x + 2, y + 2, 56, 56); c.set_source_rgba(1, 1, 1, 0.55 if (x // 60 + y // 60) % 2 else 0.35); c.fill()
    for k in range(4):                             # üst dolaplar
        x = 60 + k * 300
        if 760 < x < 1120:
            continue
        yuv(c, x, 380, 270, 380, 12); dol(c, "#e9d3a8", 5)
        yuv(c, x + 22, 402, 226, 336, 8); c.set_source_rgba(0.6, 0.45, 0.25, 0.25); c.set_line_width(4); c.stroke()
        elips(c, x + 230, 600, 9, 9); dol(c, "#8a6a3a", 2)
    # pencere + perde
    x0, y0, x1, y1 = 780, 360, 1110, 760
    c.rectangle(x0 - 14, y0 - 14, x1 - x0 + 28, y1 - y0 + 28); dol(c, "#ffffff", 4)
    g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgb(0, *hx("#9fd4f2")[:3]); g.add_color_stop_rgb(1, *hx("#e6f5fb")[:3])
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source(g); c.fill()
    c.move_to((x0 + x1) / 2, y0); c.line_to((x0 + x1) / 2, y1); c.set_source_rgb(1, 1, 1); c.set_line_width(10); c.stroke()
    for sx in (0, 1):
        xx = x0 - 40 if sx == 0 else x1 - 60
        c.move_to(xx, y0 - 30); c.curve_to(xx + 80, y0 + 150, xx - 10, y0 + 300, xx + 100 * (1 - sx) - 0, y1 + 10)
        c.line_to(xx + 100, y1 + 10); c.line_to(xx + 100, y0 - 30); c.close_path()
        c.set_source_rgba(*hx("#e85a6a")); c.fill_preserve(); kont(c, 3)
        for k in range(5):
            elips(c, xx + 50, y0 + 40 + k * 90, 10, 10); c.set_source_rgba(1, 1, 1, 0.8); c.fill()
    # tezgâh + alt dolaplar
    c.rectangle(0, 1150, 1600, 40); dol(c, "#7a7066", 4)
    c.rectangle(0, 1190, 1600, 330); dol(c, "#d8c09a", 4)
    for x in range(0, 1600, 260):
        c.rectangle(x + 14, 1210, 232, 290); c.set_source_rgba(0.55, 0.4, 0.2, 0.25); c.set_line_width(4); c.stroke()
    # ocak + çaydanlık (çift demlik)
    c.rectangle(260, 1110, 300, 40); dol(c, "#3a3a3a", 3)
    elips(c, 410, 1060, 90, 56); dol(c, "#d9dde3", 4)
    c.move_to(490, 1050); c.curve_to(560, 1020, 560, 990, 580, 980); c.set_source_rgba(0.2, 0.2, 0.2, 1); c.set_line_width(10); c.stroke()
    elips(c, 410, 985, 60, 40); dol(c, "#e8ecf1", 4)
    elips(c, 410, 945, 16, 10); dol(c, "#3a3a3a", 2)
    # buzdolabı
    yuv(c, 1240, 520, 320, 1000, 26); dol(c, "#f3f5f7", 5)
    c.move_to(1240, 860); c.line_to(1560, 860); kont(c, 4)
    c.rectangle(1270, 600, 16, 200); dol(c, "#b8bec8", 2); c.rectangle(1270, 900, 16, 260); dol(c, "#b8bec8", 2)
    for k, renk in enumerate(("#ff6b6b", "#ffd02a", "#6fe0ff")):          # magnetler
        elips(c, 1380 + k * 50, 640 + (k % 2) * 40, 18, 18); dol(c, renk, 3)
    # yer: siyah-beyaz karo
    c.rectangle(0, 1520, 1600, 400); c.set_source_rgb(0.95, 0.95, 0.95); c.fill()
    for y in range(1520, 1920, 80):
        for x in range(0, 1600, 80):
            if (x // 80 + y // 80) % 2:
                c.rectangle(x, y, 80, 80); c.set_source_rgba(0.15, 0.15, 0.18, 0.85); c.fill()


def _banyo(c):
    c.rectangle(0, 0, 1600, 1920); c.set_source_rgb(*hx("#dff1f6")[:3]); c.fill()
    for y in range(0, 1920, 70):                   # mavi-beyaz fayans
        for x in range(0, 1600, 70):
            if (x // 70 + y // 70) % 3 == 0:
                c.rectangle(x + 2, y + 2, 66, 66); c.set_source_rgba(*hx("#7cc4dc", 0.55)); c.fill()
            c.rectangle(x, y, 70, 70); c.set_source_rgba(0.5, 0.7, 0.8, 0.35); c.set_line_width(2); c.stroke()
    # buğulu ayna
    yuv(c, 900, 380, 380, 460, 30); dol(c, "#c9d6de", 6)
    yuv(c, 920, 400, 340, 420, 24); c.set_source_rgba(0.92, 0.96, 0.98, 0.95); c.fill()
    c.move_to(960, 640); c.curve_to(1000, 600, 1080, 620, 1120, 580)
    c.set_source_rgba(0.6, 0.8, 0.9, 0.8); c.set_line_width(14); c.stroke()          # buğuya çizilmiş iz
    # duş başlığı + havlu
    c.move_to(520, 0); c.line_to(520, 260); c.line_to(440, 300); c.set_source_rgb(0.75, 0.78, 0.82); c.set_line_width(16); c.stroke()
    elips(c, 430, 310, 50, 22); dol(c, "#c0c6ce", 4)
    c.rectangle(1300, 960, 220, 16); dol(c, "#b0b6be", 2)
    c.rectangle(1320, 976, 180, 300); dol(c, "#f08aa0", 4)
    for k in range(3):
        c.rectangle(1320, 1200 + k * 24, 180, 8); c.set_source_rgba(1, 1, 1, 0.7); c.fill()
    # küvet (önü buhar ve buzlu camla örtülür)
    yuv(c, 60, 1330, 1000, 600, 60); dol(c, "#ffffff", 6)
    c.rectangle(60, 1330, 1000, 40); c.set_source_rgba(0.75, 0.85, 0.9, 0.7); c.fill()


@functools.lru_cache(None)
def mekan_yuzey(ad, bulanik=True, karanlik=0.0):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1600, 1920)
    c = cairo.Context(s)
    {"mutfak": _mutfak, "banyo": _banyo, "salon": _salon, "koridor": _koridor}[ad](c)
    if karanlik:
        c.rectangle(0, 0, 1600, 1920); c.set_source_rgba(0.02, 0.03, 0.12, karanlik); c.fill()
    if not bulanik:
        return s
    from PIL import Image, ImageFilter
    a = np.ndarray((1920, 1600, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    im = Image.fromarray(a[..., [2, 1, 0, 3]].copy()).filter(ImageFilter.GaussianBlur(7))
    s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1600, 1920)
    np.ndarray((1920, 1600, 4), np.uint8, s2.get_data(), strides=(s2.get_stride(), 4, 1))[:] = np.asarray(im)[..., [2, 1, 0, 3]]
    s2.mark_dirty()
    return s2


def mekan(c, ad, ox=260, bulanik=True, karart=0.0):
    c.set_source_surface(mekan_yuzey(ad, bulanik), -ox, 0); c.paint()
    if karart:
        c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, karart); c.fill()


# ---------------------------------------------------------------- nesneler
def bardak(c, x, y, s=1.0, dolu=0.8):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-30, -80); c.line_to(30, -80); c.line_to(24, 0); c.line_to(-24, 0); c.close_path()
    c.set_source_rgba(0.85, 0.95, 1, 0.55); c.fill_preserve(); kont(c, 4)
    c.move_to(-28, -80 + 80 * (1 - dolu)); c.line_to(28, -80 + 80 * (1 - dolu)); c.line_to(24, 0); c.line_to(-24, 0); c.close_path()
    c.set_source_rgba(0.35, 0.7, 1, 0.65); c.fill()
    c.move_to(-18, -70); c.line_to(-14, -10); c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(5); c.stroke()
    c.restore()


def tepsi(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 150, 30); dol(c, "#d9b24a", 5)
    elips(c, 0, -4, 120, 20); c.set_source_rgba(1, 0.95, 0.7, 0.6); c.fill()
    c.restore()
    bardak(c, x + 20 * s, y - 6 * s, s)


def kova(c, x, y, s=1.0, aci=0.0, su=1.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.move_to(-80, -110); c.line_to(80, -110); c.line_to(62, 40); c.line_to(-62, 40); c.close_path(); dol(c, "#9aa6b4", 5)
    for yy in (-60, -10):
        c.move_to(-76, yy); c.line_to(76, yy); c.set_source_rgba(0.4, 0.45, 0.55, 0.7); c.set_line_width(4); c.stroke()
    elips(c, 0, -110, 80, 18); dol(c, "#5a6472", 4)
    if su > 0:
        elips(c, 0, -110, 72 * su, 14 * su); c.set_source_rgba(0.35, 0.7, 1, 0.9); c.fill()
    c.arc(0, -110, 90, math.pi * 1.05, math.pi * 1.95); c.set_source_rgb(0.2, 0.2, 0.25); c.set_line_width(6); c.stroke()
    c.restore()


def damlalar(c, x, y, t, n=6, yay=60, a=1.0, hiz=520, seed=0):
    r = np.random.default_rng(seed)
    for i in range(n):
        ox = r.uniform(-yay, yay); ph = r.random()
        f = (t * hiz / 300 + ph) % 1
        yy = y + f * 300
        aa = a * (1 - f)
        c.move_to(x + ox, yy - 14); c.curve_to(x + ox + 8, yy, x + ox + 8, yy + 10, x + ox, yy + 12)
        c.curve_to(x + ox - 8, yy + 10, x + ox - 8, yy, x + ox, yy - 14)
        c.set_source_rgba(0.5, 0.8, 1, 0.9 * aa); c.fill()


def islak(c, k_, t, a=1.0):
    """Sırılsıklam: başından ve kollarından damlalar, altında birikinti."""
    x, y, s = k_
    damlalar(c, x - 70 * s, y - 40 * s, t, 4, 40 * s, a, seed=1)
    damlalar(c, x + 80 * s, y + 20 * s, t, 4, 40 * s, a, seed=2)
    damlalar(c, x, y + 380 * s, t, 5, 100 * s, a, seed=3)
    elips(c, x, y + 530 * s, 190 * s, 28 * s); c.set_source_rgba(0.5, 0.78, 1, 0.45 * a); c.fill()


def kopuk(c, x, y, s, t, a=1.0):
    """Başta şampuan köpüğü kümesi."""
    r = np.random.default_rng(5)
    for i in range(16):
        ox, oy = r.normal(0, 70), r.normal(0, 26) - abs(r.normal(0, 30))
        rr = r.uniform(18, 40) * (1 + 0.06 * math.sin(t * 5 + i))
        elips(c, x + ox * s, y + oy * s, rr * s, rr * s); c.set_source_rgba(1, 1, 1, 0.95 * a); c.fill_preserve()
        c.set_source_rgba(0.6, 0.75, 0.85, 0.6 * a); c.set_line_width(2.5); c.stroke()


def baloncuklar(c, t, alan=(0, 300, 1080, 1300), n=18, a=1.0, seed=9):
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = alan
    for i in range(n):
        bx = r.uniform(x0, x1); ph = r.random(); rr = r.uniform(12, 34)
        f = (t * 0.35 + ph) % 1
        yy = y1 - (y1 - y0) * f
        xx = bx + 30 * math.sin(t * 2 + i)
        aa = a * math.sin(math.pi * f)
        elips(c, xx, yy, rr, rr); c.set_source_rgba(0.85, 0.95, 1, 0.18 * aa); c.fill_preserve()
        c.set_source_rgba(1, 1, 1, 0.8 * aa); c.set_line_width(3); c.stroke()
        elips(c, xx - rr * 0.35, yy - rr * 0.35, rr * 0.2, rr * 0.14); c.set_source_rgba(1, 1, 1, 0.9 * aa); c.fill()


def buhar(c, t, y0=1330, a=1.0):
    """Sitcom buğusu: aşağıdan yukarı yoğunlaşan sis + kıvrılan bulutlar (göğüsten aşağısı görünmez)."""
    g = cairo.LinearGradient(0, y0 - 120, 0, y0 + 160)
    g.add_color_stop_rgba(0, 0.95, 0.98, 1, 0); g.add_color_stop_rgba(1, 0.95, 0.98, 1, 0.97 * a)
    c.rectangle(0, y0 - 120, W, H); c.set_source(g); c.fill()
    for i in range(10):
        xx = (i * 150 + t * 45 * (1 if i % 2 else -0.6)) % 1400 - 160
        yy = y0 - 20 + 30 * math.sin(t * 0.9 + i * 1.3)
        rr = 120 + 30 * math.sin(t * 0.7 + i)
        rg = cairo.RadialGradient(xx, yy, 0, xx, yy, rr)
        rg.add_color_stop_rgba(0, 1, 1, 1, 0.75 * a); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.arc(xx, yy, rr, 0, 2 * math.pi); c.set_source(rg); c.fill()
    for i in range(5):                             # yükselen buhar kıvrımları
        f = (t * 0.25 + i * 0.2) % 1
        xx = 120 + i * 210 + 40 * math.sin(t + i)
        yy = y0 - 60 - 500 * f
        rr = 60 + 90 * f
        rg = cairo.RadialGradient(xx, yy, 0, xx, yy, rr)
        rg.add_color_stop_rgba(0, 1, 1, 1, 0.35 * a * (1 - f)); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.arc(xx, yy, rr, 0, 2 * math.pi); c.set_source(rg); c.fill()


def bone(c, x, y, s, t, aci=0.0):
    """Çiçekli duş bonesi (kafanın üstü)."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    elips(c, 0, -262, 168, 96); dol(c, "#ff9fc0", 5)
    for i in range(7):
        a = i * 0.9
        px, py = 105 * math.cos(a) * (0.4 + 0.15 * i % 3), -275 + 45 * math.sin(a * 1.7)
        for k in range(5):
            elips(c, px + 13 * math.cos(k * 1.26), py + 13 * math.sin(k * 1.26), 9, 9); c.set_source_rgb(1, 1, 1); c.fill()
        elips(c, px, py, 6, 6); c.set_source_rgb(1, 0.85, 0.3); c.fill()
    for i in range(13):                             # büzgülü lastik kenar
        xx = -156 + i * 26
        elips(c, xx, -200 + 6 * math.sin(i * 1.3 + t * 3), 17, 14); dol(c, "#ffc2d6", 3)
    c.restore()


def kabarik_sac(c, x, y, s, p, t):
    """Kurutma sonrası pamuk gibi kabarmış saç (kafanın arkasında)."""
    if p <= 0:
        return
    c.save(); c.translate(x, y); c.scale(s, s)
    r = np.random.default_rng(31)
    for i in range(34):
        a = r.uniform(math.pi * 0.95, math.pi * 2.05)
        d = r.uniform(120, 250) * p
        rr = r.uniform(55, 95) * p * (1 + 0.04 * math.sin(t * 6 + i))
        elips(c, d * math.cos(a), -175 + d * math.sin(a) * 0.95, rr, rr); c.set_source_rgba(0.83, 0.81, 0.78, 1); c.fill_preserve()
        c.set_source_rgba(0.45, 0.42, 0.4, 0.6); c.set_line_width(3); c.stroke()
    c.restore()


def kopuk_dag(c, x, y, s, t):
    """Kaynananın boynuna kadar köpük dağı: gövde hiç görünmez."""
    c.save(); c.translate(x, y); c.scale(s, s)
    r = np.random.default_rng(17)
    for i in range(90):
        yy = r.uniform(10, 560); gen = 200 + 70 * min(1, yy / 200)
        xx = r.uniform(-gen, gen)
        rr = r.uniform(45, 85)
        elips(c, xx, yy, rr, rr * 0.85); c.set_source_rgba(1, 1, 1, 1); c.fill()
    for i in range(22):                             # boyun hizasında kabarık üst kenar
        xx = -230 + i * 22 + r.normal(0, 6)
        yy = 5 + 22 * abs(math.sin(i * 0.9)) + 4 * math.sin(t * 3 + i)
        rr = r.uniform(34, 58)
        elips(c, xx, yy, rr, rr * 0.85); c.set_source_rgba(1, 1, 1, 1); c.fill_preserve()
        c.set_source_rgba(0.62, 0.76, 0.86, 0.75); c.set_line_width(3); c.stroke()
    for i in range(10):                             # gölge/parıltı
        xx, yy = r.uniform(-220, 220), r.uniform(40, 400)
        elips(c, xx, yy, 22, 16); c.set_source_rgba(0.75, 0.88, 0.97, 0.6); c.fill()
    c.restore()


def kuvet_on(c, x0, x1, y0, t):
    """Küvetin ön yüzü: kenarda köpük ve lastik ördek."""
    yuv(c, x0, y0, x1 - x0, H - y0 + 80, 70); dol(c, "#ffffff", 7)
    c.rectangle(x0 + 10, y0 + 8, x1 - x0 - 20, 26); c.set_source_rgba(0.82, 0.9, 0.96, 1); c.fill()
    g = cairo.LinearGradient(0, y0 + 40, 0, y0 + 400)
    g.add_color_stop_rgba(0, 0.85, 0.9, 0.95, 0.5); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.rectangle(x0 + 7, y0 + 40, x1 - x0 - 14, 360); c.set_source(g); c.fill()
    r = np.random.default_rng(12)
    for i in range(26):                             # kenardan taşan köpük
        bx = x0 + 30 + (x1 - x0 - 60) * i / 25 + r.normal(0, 8)
        rr = r.uniform(22, 44) * (1 + 0.05 * math.sin(t * 4 + i))
        elips(c, bx, y0 - 4 + r.normal(0, 6), rr, rr * 0.8); c.set_source_rgba(1, 1, 1, 1); c.fill_preserve()
        c.set_source_rgba(0.6, 0.75, 0.85, 0.7); c.set_line_width(2.5); c.stroke()
    dx, dy = x1 - 150, y0 - 52 + 4 * math.sin(t * 3)     # lastik ördek
    elips(c, dx, dy + 18, 58, 40); dol(c, "#ffd02a", 5)
    elips(c, dx + 34, dy - 26, 30, 28); dol(c, "#ffd02a", 5)
    c.move_to(dx + 60, dy - 26); c.line_to(dx + 86, dy - 18); c.line_to(dx + 60, dy - 12); c.close_path(); dol(c, "#ff8a2a", 3)
    elips(c, dx + 42, dy - 34, 6, 6); c.set_source_rgb(0.1, 0.1, 0.1); c.fill()


def dus(c, x, y, s, t):
    """Kaynananın tepesinde duş başlığı, başına su akar."""
    c.move_to(x + 120 * s, y - 900 * s); c.line_to(x + 120 * s, y - 560 * s); c.line_to(x + 50 * s, y - 520 * s)
    c.set_source_rgb(0.7, 0.74, 0.8); c.set_line_width(22 * s); c.set_line_cap(1); c.stroke()
    c.save(); c.translate(x + 40 * s, y - 505 * s); c.rotate(0.35)
    elips(c, 0, 0, 70 * s, 26 * s); dol(c, "#c3c9d1", 5); c.restore()
    for i in range(14):
        ox = (i - 6.5) * 11 * s
        f = (t * 3 + i * 0.37) % 1
        c.move_to(x + 30 * s + ox, y - 485 * s); c.line_to(x + 30 * s + ox * 2.6, y - (485 - 160 * (0.6 + 0.4 * f)) * s)
        c.set_source_rgba(0.55, 0.82, 1, 0.7); c.set_line_width(5); c.stroke()


def buzlu_cam(c, x0, y0, x1, a=1.0):
    c.rectangle(x0, y0, x1 - x0, H - y0); c.set_source_rgba(0.88, 0.95, 1, 0.55 * a); c.fill()
    c.rectangle(x0, y0, x1 - x0, H - y0); c.set_source_rgba(0.75, 0.82, 0.88, a); c.set_line_width(10); c.stroke()
    for k in range(3):
        c.move_to(x0 + 60 + k * 70, y0 + 40); c.line_to(x0 + 200 + k * 70, y0 + 200)
        c.set_source_rgba(1, 1, 1, 0.5 * a); c.set_line_width(14); c.stroke()


def lens_damla(c, t, a=1.0, seed=4, n=12):
    """Kameranın lensine sıçrayan damlalar."""
    if a <= 0:
        return
    r = np.random.default_rng(seed)
    for i in range(n):
        x, y = r.uniform(60, 1020), r.uniform(450, 1650)
        rr = r.uniform(22, 60)
        y += 60 * min(1, t * 0.6) * r.random()
        rg = cairo.RadialGradient(x - rr * 0.3, y - rr * 0.3, rr * 0.1, x, y, rr)
        rg.add_color_stop_rgba(0, 1, 1, 1, 0.55 * a); rg.add_color_stop_rgba(0.7, 0.7, 0.85, 1, 0.22 * a)
        rg.add_color_stop_rgba(1, 0.2, 0.3, 0.45, 0.35 * a)
        elips(c, x, y, rr, rr * 1.1); c.set_source(rg); c.fill()


def su_jeti(c, x0, y0, x1, y1, t, a=1.0, kalin=26):
    mx, my = (x0 + x1) / 2, min(y0, y1) - 120
    c.save(); c.set_line_cap(1)
    for k, (w, al) in enumerate(((kalin, 0.55), (kalin * 0.45, 0.9))):
        c.move_to(x0, y0); c.curve_to(mx, my + 30 * math.sin(t * 20), mx, my, x1, y1)
        c.set_source_rgba(0.55, 0.82, 1, al * a) if k == 0 else c.set_source_rgba(0.92, 0.98, 1, al * a)
        c.set_line_width(w); c.stroke()
    c.restore()
    r = np.random.default_rng(int(t * 30) % 97)
    for i in range(10):                            # çarpma sıçraması
        ang = r.uniform(-math.pi, 0); d = r.uniform(20, 90)
        elips(c, x1 + math.cos(ang) * d, y1 + math.sin(ang) * d, 7, 7); c.set_source_rgba(0.7, 0.9, 1, 0.85 * a); c.fill()


def miknatis(c, x, y, s=1.0, aci=0.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.set_line_cap(0)
    c.arc(0, 0, 70, math.pi, 0); c.set_source_rgb(0.1, 0.08, 0.1); c.set_line_width(58); c.stroke()
    c.arc(0, 0, 70, math.pi, 0); c.set_source_rgba(*hx("#d4202a")); c.set_line_width(46); c.stroke()
    for sx in (-1, 1):
        c.rectangle(sx * 70 - 23, 0, 46, 60); dol(c, "#d4202a", 6)
        c.rectangle(sx * 70 - 23, 44, 46, 36); dol(c, "#e8ecf1", 6)
    c.restore()


def kivilcim(c, x, y, t, a=1.0, seed=0):
    r = np.random.default_rng(seed + int(t * 24))
    for i in range(5):
        ang = r.uniform(0, 2 * math.pi); L = r.uniform(40, 110)
        c.move_to(x, y)
        px, py = x, y
        for j in range(4):
            px += math.cos(ang) * L / 4 + r.normal(0, 12); py += math.sin(ang) * L / 4 + r.normal(0, 12)
            c.line_to(px, py)
        c.set_source_rgba(1, 0.95, 0.4, a); c.set_line_width(5); c.stroke()
    rg = cairo.RadialGradient(x, y, 0, x, y, 60)
    rg.add_color_stop_rgba(0, 1, 1, 0.7, 0.8 * a); rg.add_color_stop_rgba(1, 1, 0.8, 0.2, 0)
    c.arc(x, y, 60, 0, 2 * math.pi); c.set_source(rg); c.fill()


def tambur(c, x, y, s, t, hiz=1.0, a=1.0):
    """Lina'nın göğsünde çamaşır makinesi kapağı: dönen su ve köpük."""
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 92, 92); c.set_source_rgba(0.85, 0.88, 0.92, a); c.fill_preserve(); kont(c, 6)
    elips(c, 0, 0, 72, 72); c.set_source_rgba(0.15, 0.3, 0.45, 0.9 * a); c.fill()
    c.save(); elips(c, 0, 0, 72, 72); c.clip()
    c.rotate(t * 14 * hiz)
    for k in range(3):
        c.save(); c.rotate(k * 2.1)
        c.move_to(-60, 10); c.curve_to(-20, -50, 30, -40, 60, 12); c.curve_to(30, -10, -20, -10, -60, 10)
        c.set_source_rgba(0.4, 0.8, 1, 0.8 * a); c.fill()
        elips(c, 30, -20, 14, 14); c.set_source_rgba(1, 1, 1, 0.8 * a); c.fill()
        c.restore()
    c.restore()
    elips(c, -26, -30, 24, 12); c.set_source_rgba(1, 1, 1, 0.55 * a); c.fill()
    c.restore()


def yazma_bayrak(c, x, y, s, t, guc=1.0):
    """Kurutma rüzgârında bayrak gibi dalgalanan yazma ucu (başın arkasından sola uzar)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    L = 360 * guc
    pts_u, pts_a = [], []
    for i in range(13):
        f = i / 12
        xx = -40 - L * f
        dy = 40 * f * math.sin(t * 22 - f * 6)
        pts_u.append((xx, -230 + dy - 20 * f)); pts_a.append((xx, -90 + dy + 30 * f))
    c.move_to(*pts_u[0])
    for p in pts_u[1:]:
        c.line_to(*p)
    for p in reversed(pts_a):
        c.line_to(*p)
    c.close_path(); dol(c, "#efe6d2", 5)
    for i in range(2, 12, 2):
        px, py = pts_u[i][0], (pts_u[i][1] + pts_a[i][1]) / 2
        elips(c, px, py, 8, 8); c.set_source_rgba(*hx("#b04a5a", 0.8)); c.fill()
    c.restore()


def gozluk(c, x, y, s, aci=0.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    for sx in (-1, 1):
        elips(c, sx * 42, 0, 34, 28); c.set_source_rgba(0.85, 0.95, 1, 0.5); c.fill_preserve()
        c.set_source_rgb(0.2, 0.15, 0.12); c.set_line_width(7); c.stroke()
    c.move_to(-8, -4); c.curve_to(-4, -14, 4, -14, 8, -4); c.set_line_width(6); c.stroke()
    c.restore()


def sicak_hava(c, x0, y0, x1, y1, t, a=1.0):
    for k in range(6):
        oy = (k - 2.5) * 34
        c.move_to(x0, y0 + oy)
        for i in range(1, 21):
            f = i / 20
            xx = x0 + (x1 - x0) * f
            yy = y0 + (y1 - y0) * f + oy * (1 + f) + 14 * math.sin(t * 30 - f * 12 + k)
            c.line_to(xx, yy)
        c.set_source_rgba(1, 0.55 + 0.1 * (k % 2), 0.2, 0.55 * a); c.set_line_width(7); c.stroke()


def yildizlar(c, x, y, t, a=1.0, r=110):
    for k in range(4):
        ang = t * 4 + k * math.pi / 2
        px, py = x + r * math.cos(ang), y + 0.35 * r * math.sin(ang)
        c.save(); c.translate(px, py); c.rotate(t * 3)
        c.move_to(0, -22)
        for j in range(1, 10):
            rr = 22 if j % 2 == 0 else 9
            c.line_to(rr * math.sin(j * math.pi / 5), -rr * math.cos(j * math.pi / 5))
        c.close_path(); c.set_source_rgba(1, 0.86, 0.2, a); c.fill_preserve(); c.set_source_rgba(0, 0, 0, a); c.set_line_width(3); c.stroke()
        c.restore()


def sirit(c, m=1.0):
    """Lina'nın ürkütücü LED sırıtışı (kişinin yerel koordinatında)."""
    my = -92
    c.move_to(-74, my - 14); c.curve_to(-50, my + 44, 50, my + 44, 74, my - 14)
    c.curve_to(40, my + 6, -40, my + 6, -74, my - 14); c.close_path()
    c.set_source_rgb(0.1, 0.13, 0.19); c.fill_preserve(); c.set_source_rgb(0, 0, 0); c.set_line_width(3); c.stroke()
    for i in range(11):
        u = -1 + i / 5
        px = 64 * u; py = my - 4 + 26 * (1 - u * u)
        c.rectangle(px - 4, py - 8, 8, 14); c.set_source_rgba(0.35, 0.95, 1, 0.95 * m); c.fill()

# ---------------------------------------------------------------- B8 nesneleri
def fincan(c, x, y, s=1.0, aci=0.0, dolu=1.0, tabakli=True):
    """Türk kahvesi fincanı (x,y = fincanın dibi)."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    if tabakli:
        elips(c, 0, 2, 52, 11); dol(c, "#ffffff", 3)
        elips(c, 0, 0, 30, 5); c.set_source_rgba(0.85, 0.2, 0.25, 0.7); c.set_line_width(3); c.stroke()
    c.move_to(-30, -48); c.curve_to(-30, -6, -18, 0, 0, 0); c.curve_to(18, 0, 30, -6, 30, -48); c.close_path()
    dol(c, "#ffffff", 3)
    c.move_to(-28, -30); c.line_to(28, -30); c.set_source_rgba(0.85, 0.2, 0.25, 0.85); c.set_line_width(5); c.stroke()
    c.move_to(30, -40); c.curve_to(50, -42, 50, -16, 26, -14); c.set_source_rgba(0.25, 0.2, 0.2, 1); c.set_line_width(5); c.stroke()
    if dolu > 0:
        elips(c, 0, -48, 29, 7); c.set_source_rgb(*hx("#3b2414")[:3]); c.fill()
        elips(c, -4, -49, 18, 4); c.set_source_rgba(0.8, 0.6, 0.4, 0.7); c.fill()   # köpük
    c.restore()


def tepsi8(c, x, y, s=1.0, fincan_var=True):
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 150, 30); dol(c, "#d9b24a", 5)
    elips(c, 0, -4, 120, 20); c.set_source_rgba(1, 0.95, 0.7, 0.6); c.fill()
    c.restore()
    if fincan_var:
        fincan(c, x - 30 * s, y - 6 * s, s)
    elips(c, x + 70 * s, y - 8 * s, 22 * s, 6 * s); dol(c, "#ffffff", 2)            # su bardağı tabağı
    c.rectangle(x + 56 * s, y - 60 * s, 28 * s, 52 * s); c.set_source_rgba(0.75, 0.9, 1, 0.7); c.fill_preserve(); kont(c, 2)


def yay(c, x0, y0, x1, y1, n=9, gen=22, renk=(0.75, 0.75, 0.8)):
    """Zikzak metal yay."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    c.move_to(x0, y0)
    for i in range(1, n * 2):
        f = i / (n * 2)
        sgn = 1 if i % 2 else -1
        c.line_to(x0 + dx * f + nx * gen * sgn, y0 + dy * f + ny * gen * sgn)
    c.line_to(x1, y1)
    c.set_source_rgb(0.15, 0.15, 0.18); c.set_line_width(11); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgb(*renk); c.set_line_width(6); c.stroke()


def yay_ucu(c, x0, y0, aci, t0, t, boy=170):
    """t0'da fırlayan, sonra sallanan yay."""
    ph = t - t0
    if ph < 0:
        return
    uz = boy * min(1, ph / 0.08) * (1 + 0.25 * math.exp(-ph * 6) * math.sin(ph * 40))
    sal = 0.35 * math.exp(-ph * 3) * math.sin(ph * 18)
    a = aci + sal
    x1, y1 = x0 + uz * math.sin(a), y0 - uz * math.cos(a)
    yay(c, x0, y0, x1, y1)
    elips(c, x1, y1, 14, 14); dol(c, "#9a9aa4", 3)


def goz_yay(c, x0, y0, t0, t, s=1.0):
    """Gözü yayla fırlıyor."""
    ph = t - t0
    if ph < 0:
        return
    uz = 230 * s * min(1, ph / 0.09) * (1 + 0.3 * math.exp(-ph * 5) * math.sin(ph * 36))
    a = -0.9 + 0.3 * math.exp(-ph * 3) * math.sin(ph * 15)
    x1, y1 = x0 + uz * math.sin(a), y0 - uz * math.cos(a)
    yay(c, x0, y0, x1, y1, n=7, gen=16 * s)
    elips(c, x1, y1, 34 * s, 34 * s); dol(c, "#ffffff", 4)
    elips(c, x1 + 6 * s, y1 + 4 * s, 16 * s, 16 * s); c.set_source_rgb(*hx("#7be04a")[:3]); c.fill()
    elips(c, x1 + 8 * s, y1 + 6 * s, 8 * s, 8 * s); c.set_source_rgb(0.05, 0.05, 0.05); c.fill()


def fiyat_etiketi(c, x, y, s, t):
    """Çakma Lina'nın yazmasından sarkan indirim etiketi."""
    sal = 0.18 * math.sin(t * 3.1)
    c.save(); c.translate(x, y); c.rotate(sal); c.scale(s, s)
    c.move_to(0, 0); c.line_to(0, 60); c.set_source_rgb(0.3, 0.3, 0.3); c.set_line_width(3); c.stroke()
    c.move_to(-34, 60); c.line_to(34, 60); c.line_to(34, 116); c.line_to(-34, 116); c.close_path(); dol(c, "#ffe14a", 3)
    elips(c, 0, 70, 5, 5); c.set_source_rgb(0.3, 0.3, 0.3); c.fill()
    yazi(c, "%90", 0, 104, 26, "#d42a2a", 0)
    c.restore()


def telefon(c, x, y, s=1.0, isik=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -36, -70, 72, 140, 14); dol(c, "#1c1f26", 3)
    yuv(c, -30, -62, 60, 124, 8); c.set_source_rgba(0.5, 0.85, 1, 0.9 * isik); c.fill()
    c.restore()
    if isik > 0:
        g_ = cairo.RadialGradient(x, y, 10, x, y, 260 * s)
        g_.add_color_stop_rgba(0, 0.5, 0.85, 1, 0.3 * isik); g_.add_color_stop_rgba(1, 0.5, 0.85, 1, 0)
        c.set_source(g_); c.arc(x, y, 260 * s, 0, 2 * math.pi); c.fill()


def kargo_kutu(c, x, y, w, h, kapak=0.0, on=True):
    """Karton kutu: (x,y) = üst kenar ortası. on=False: sadece arka/iç."""
    if not on:
        c.move_to(x - w / 2, y); c.line_to(x - w / 2 + 30, y - 40); c.line_to(x + w / 2 + 30, y - 40); c.line_to(x + w / 2, y)
        c.close_path(); dol(c, "#8a5a2e", 4)
        return
    c.rectangle(x - w / 2, y, w, h); dol(c, "#c98d4e", 5)
    c.move_to(x - w / 2, y + h * 0.3); c.line_to(x + w / 2, y + h * 0.3); c.set_source_rgba(0.45, 0.28, 0.12, 0.5); c.set_line_width(3); c.stroke()
    yazi(c, "MADE IN CHINA", x, y + h * 0.62, 40, "#5a3a1a", 0)
    for sx in (-1, 1):                                           # kapaklar
        a = (1 - kapak) * 2.2
        c.save(); c.translate(x + sx * w / 2, y); c.rotate(-sx * a)
        c.rectangle(-sx * w / 2 if sx > 0 else 0, -10, w / 2, 20)
        c.restore()
        c.save(); c.translate(x + sx * w / 2, y); c.rotate(sx * a)
        c.move_to(0, 0); c.line_to(-sx * w / 2, 0); c.line_to(-sx * w / 2, -14); c.line_to(0, -14); c.close_path(); dol(c, "#d9a060", 4)
        c.restore()
    if kapak >= 1:
        c.rectangle(x - 26, y - 16, 52, h * 0.32); c.set_source_rgba(0.85, 0.8, 0.6, 0.85); c.fill()   # bant


def elektrik(c, x0, y0, x1, y1, t, renk=(1, 1, 0.5)):
    r = np.random.default_rng(int(t * 30))
    for kalin, a in ((14, 0.35), (5, 1.0)):
        c.move_to(x0, y0)
        for i in range(1, 9):
            f = i / 9
            c.line_to(x0 + (x1 - x0) * f + r.normal(0, 22), y0 + (y1 - y0) * f + r.normal(0, 22))
        c.line_to(x1, y1)
        c.set_source_rgba(*renk, a); c.set_line_width(kalin); c.set_line_join(1); c.stroke()


# Çakma Lina: ucuz kopya — soluk plastik, pembe başörtü, yeşil gözler
M.KARAKTER["cakma"] = dict(M.KARAKTER["lina"], ten="#efe2c8", ust="#f39ac0", goz="#7be04a", far="#b7f08a",
                           yazma="#ff8fc0", yazma_desen="#ffffff", yanak=0.55)


# ---------------------------------------------------------------- karakter durumları
def _k(t, harf):
    k = konusan(t)
    return k if k and k[0] == harf else None


def kol_onde(d, ad):
    """Elleri yüzün önüne çiz."""
    K = M.KARAKTER[ad]; e = d.get("eller", {})
    sol = e.get("sol", (-128, 380)); sag = e.get("sag", (128, 380))
    onceki = d.get("on_ciz")

    def ciz(cc):
        if sol[1] < 150:
            M._kol(cc, K, -M.SHOULDER + 8, 34, sol[0], sol[1], 1, d.get("el_sol", "yumruk"))
        if sag[1] < 150:
            M._kol(cc, K, M.SHOULDER - 8, 34, sag[0], sag[1], -1, d.get("el_sag", "yumruk"))
        if onceki:
            onceki(cc)
    d["on_ciz"] = ciz
    return d


MENDIL_EL = (40, -70)          # kaynananın mendilli eli (yerel, yüzünün önünde)
KUM_EL = (230, -40)            # kumandayı uzattığı el


def el_konum(x, y, s, el):
    return x + el[0] * s, y + (el[1] - 40) * s


BARDAK_EL = (105, -215)
LINA_BARDAK = (-60, 330)       # Lina bardağı yerdeki kaynanaya uzatır
LINA_YAKALA = (70, -30)        # havada yakaladığı yer        # bardağı kapıya dayadığı el (kulağının yanı)


def nazife_st(t):
    nk = _k(t, "N")
    if BASLA["N48"] - 0.1 <= t:                                  # battaniyeyle Lina'da ısınır
        ifd = "sinsi" if t < BASLA["N48"] + 0.75 else "gulumse_kapali"
        d = st(ifd, t, nk, "n", bak=(0.9, 0.1), kizar=0.55, kirp=t < BASLA["N48"] + 0.7,
               eller={"sol": (150, 150), "sag": (230, 110)}, el_sol="acik", el_sag="acik")
        return d
    if BASLA["N47"] - 0.35 <= t < BASLA["L42"]:                 # fişi çeker
        u = ease(ramp(t, BASLA["N47"] - 0.05, BASLA["N47"] + 0.2))
        d = st("kizgin", t, nk, "n", bak=(-0.6, 0.5), bas_aci=-6,
               eller={"sol": (-208 - 50 * u, -60 + 230 * u), "sag": (128, 380)}, el_sol="yumruk")
        return kol_onde(d, "nazife")
    if t < BASLA["L41"] - 0.05:                                 # faturaya bakar, kombiyi kısar
        return st("saskin" if t < KIS1 else "kizgin", t, nk, "n", bak=(0.0, 0.3), oval=t < KIS1,
                  eller={"sol": (-60, 150), "sag": (60, 150)}, el_sol="acik", el_sag="acik")
    return st("sinsi", t, nk, "n", bak=(0.8, 0), eller={"sol": (-40, 160), "sag": (60, 150)}, el_sol="acik", el_sag="acik")


def lina_st(t):
    lk = _k(t, "L")
    if t >= BASLA["L42"] - 0.1:
        return st("bos", t, lk, "lina_k", bak=(-0.5, 0.1), eller={"sol": (-150, 330), "sag": (150, 330)})
    return st("bos", t, lk, "lina_k", bak=(-0.6, 0), eller={"sol": (-95, 250), "sag": (95, 250)})


# ---------------------------------------------------------------- Mehmet'in kıyafetleri: mont/atkı/bere ve atlet
M.KARAKTER["mehmet_mont"] = dict(M.KARAKTER["mehmet"], ust="#2f6d9e", ust_tip="mont", bere=True)
M.KARAKTER["mehmet_buz"] = dict(M.KARAKTER["mehmet_mont"], buz=True)
M.KARAKTER["mehmet_atlet"] = dict(M.KARAKTER["mehmet"], ust=M.KARAKTER["mehmet"]["ten"], ust_tip="atlet")
_govde_12_eski = M._govde


def _govde12(c, K):
    tip = K.get("ust_tip")
    if tip not in ("mont", "atlet"):
        return _govde_12_eski(c, K)
    S_ = M.SHOULDER
    sekil = lambda: (c.move_to(-S_ - 8, 40), c.curve_to(-S_ - 6, 0, -80, -6, -45, -8), c.line_to(45, -8),  # noqa: E731
                     c.curve_to(80, -6, S_ + 6, 0, S_ + 8, 40), c.line_to(128, 520), c.line_to(-128, 520), c.close_path())
    if tip == "atlet":
        sekil(); dol(c, K["ten"])
        c.rectangle(-128, 320, 256, 200); dol(c, "#5a6270", 3)                       # gri eşofman altı
        c.move_to(0, 340); c.line_to(0, 520); c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(4); c.stroke()
        for sx in (-1, 1):
            c.move_to(sx * 118, 330); c.line_to(sx * 118, 520); c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(6); c.stroke()
        c.move_to(-62, -6); c.curve_to(-40, 90, 40, 90, 62, -6)                       # atlet: geniş yaka, ince askı, belde biter
        c.line_to(96, -2); c.line_to(104, 120); c.curve_to(116, 200, 122, 280, 124, 340)
        c.line_to(-124, 340); c.curve_to(-122, 280, -116, 200, -104, 120); c.line_to(-96, -2); c.close_path()
        dol(c, "#f6f6f2", 3)
        for yy in (318, 330):
            c.move_to(-122, yy); c.line_to(122, yy); c.set_source_rgba(0.7, 0.7, 0.68, 1); c.set_line_width(2); c.stroke()
        for sx in (-1, 1):                                                             # koltuk altı ter lekesi
            elips(c, sx * 100, 150, 22, 34); c.set_source_rgba(0.55, 0.62, 0.7, 0.35); c.fill()
    else:
        sekil(); dol(c, K["ust"])
        c.save(); sekil(); c.clip()
        for y in range(60, 540, 72):                                                   # şişme mont dikişleri
            c.move_to(-200, y); c.curve_to(-60, y + 22, 60, y + 22, 200, y)
            c.set_source_rgba(*koyu(K["ust"], 0.7)); c.set_line_width(6); c.stroke()
            c.move_to(-200, y - 30); c.curve_to(-60, y - 10, 60, y - 10, 200, y - 30)
            c.set_source_rgba(1, 1, 1, 0.16); c.set_line_width(14); c.stroke()
        c.restore()
        c.move_to(0, 20); c.line_to(0, 520); c.set_source_rgba(0.85, 0.85, 0.9, 1); c.set_line_width(6); c.stroke()
        yuv(c, -70, -40, 140, 70, 30); dol(c, K["ust"], 3)                            # dik yaka
        c.rectangle(-26, -48, 52, 20); dol(c, K["ten"])
        # atkı: kırmızı, beyaz çizgili, sağda sarkan ucu
        c.move_to(-82, -30); c.curve_to(-40, 6, 40, 6, 82, -30); c.line_to(86, 10); c.curve_to(40, 46, -40, 46, -86, 10); c.close_path()
        dol(c, "#c8283a", 3)
        c.move_to(30, 20); c.line_to(80, 260); c.line_to(30, 270); c.line_to(0, 30); c.close_path(); dol(c, "#c8283a", 3)
        for k in range(3):
            c.move_to(40 + k * 4, 110 + k * 50); c.line_to(76 + k * 1, 104 + k * 50)
            c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(9); c.stroke()
        for k in range(5):
            c.move_to(30 + k * 10, 268); c.line_to(32 + k * 10, 300); c.set_source_rgba(*hx("#c8283a")); c.set_line_width(5); c.stroke()


M._govde = _govde12
_sac_on_12_eski = M._sac_on


def _sac_on12(c, K, t):
    if K.get("bere"):                                         # örgü bere + ponpon (saçın yerine)
        c.move_to(-120, -212); c.curve_to(-128, -340, 128, -340, 120, -212); c.close_path(); dol(c, "#e2b23a", 3)
        for x in range(-100, 110, 26):
            c.move_to(x, -222); c.curve_to(x * 0.9, -270, x * 0.6, -300, x * 0.3, -318)
            c.set_source_rgba(0.6, 0.4, 0.05, 0.35); c.set_line_width(4); c.stroke()
        yuv(c, -128, -246, 256, 44, 20); dol(c, "#c8283a", 3)
        for x in range(-114, 118, 22):
            c.move_to(x, -242); c.line_to(x, -206); c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(4); c.stroke()
        elips(c, 0, -336, 32, 28); dol(c, "#ffffff", 3)
        if K.get("buz"):
            for x in (-90, -30, 40, 95):
                elips(c, x, -312 + abs(x) * 0.12, 20, 8); c.set_source_rgba(1, 1, 1, 0.95); c.fill()
    else:
        _sac_on_12_eski(c, K, t)
    if K.get("buz"):                                          # bıyıktan sarkan buz sarkıtları
        for x, L in ((-40, 30), (-22, 44), (-4, 26), (14, 48), (32, 34), (46, 22)):
            c.move_to(x - 7, -102); c.line_to(x + 7, -102); c.line_to(x, -102 + L); c.close_path()
            c.set_source_rgba(0.78, 0.93, 1, 0.95); c.fill_preserve(); c.set_source_rgba(0.35, 0.6, 0.85, 1); c.set_line_width(2); c.stroke()
            c.move_to(x - 2, -98); c.line_to(x - 1, -102 + L * 0.6); c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(2); c.stroke()
        for x, y in ((-70, -232), (-40, -228), (40, -228), (70, -232)):           # kaşlarda kırağı
            elips(c, x, y, 9, 5); c.set_source_rgba(1, 1, 1, 0.9); c.fill()


M._sac_on = _sac_on12


def mehmet_st(t, ad="mehmet", konus=True):
    mk = _k(t, "M") if konus else None
    if ad == "mehmet_atlet":                                  # sıcaktan bunalmış, elle yelpaze
        w_ = math.sin(t * 26)
        return st("uzgun", t, None, "m", bak=(0, -0.2), kizar=1.0, agiz=0.35,
                  eller={"sol": (-128, 380), "sag": (150 + 40 * w_, -90 + 30 * w_)}, el_sag="acik")
    if ad in ("mehmet_mont", "mehmet_buz"):                   # titrer, kendine sarılır
        d = st("uzgun" if mk is None else "panik", t, mk, "m", bak=(0.3, -0.1), oval=mk is not None,
               eller={"sol": (95, 150), "sag": (-95, 150)}, el_sol="yumruk", el_sag="yumruk")
        if mk is None:                                        # diş takırtısı
            d["agiz"] = 0.18 + 0.12 * (int(t * 22) % 2)
        return kol_onde(d, ad)
    d = st("uzgun", t, mk, "m", bak=(0.3, -0.1), eller={"sol": (95, 150), "sag": (-95, 150)})
    return kol_onde(d, "mehmet")


# ---------------------------------------------------------------- çekim listesi
SAVAS_KES = [("SICAK", 26), ("KADRAN_N", 15), ("SOGUK", 15), ("KADRAN_L", 28), ("SICAK", 28), ("KADRAN_N", 12), ("SOGUK_BUZ", 12)]
SAVAS_SURE = [0.36, 0.36, 0.34, 0.32, 0.3, 0.3, 0.42]


def _savas(t):
    a = SAVAS
    for i, d in enumerate(SAVAS_SURE):
        if t < a + d:
            return i, t - a, d
        a += d
    return None


def cekim(t):
    if t < FATURA_Y - 0.03:
        return "FATURA"
    if t < KIS1:
        return "FATURA_Y"
    if t < BASLA["L41"] - 0.05:
        return "KADRAN_N0"
    if t < HUDM:
        return "LINA"
    if t < AC1:
        return "HUD_M"
    if t < SAVAS:
        return "KADRAN_L0"
    s = _savas(t)
    if s:
        return SAVAS_KES[s[0]][0] + "_%d" % s[0]
    if t < BASLA["L42"] - 0.05:
        return "FIS"
    if t < BASLA["N48"] - 0.1:
        return "ISITMA"
    if t < DONGU:
        return "ISINMA"
    return "DONGU"


def _cekim_bas(t):
    ad = cekim(t); a = t
    while a > 0 and cekim(a - 0.02) == ad:
        a -= 0.02
    return a


def zoom(c, z, fx_=540, fy_=960):
    c.translate(fx_, fy_); c.scale(z, z); c.translate(-fx_, -fy_)


def kirmizi_goz(c, x, y, s, t, renk=(1, 0.15, 0.1)):
    nab = 0.6 + 0.4 * math.sin(t * 9)
    for ex in (-42, 42):
        gx_, gy_ = x + ex * s, y - 165 * s
        g_ = cairo.RadialGradient(gx_, gy_, 2, gx_, gy_, 40 * s)
        g_.add_color_stop_rgba(0, *renk, 0.9 * nab); g_.add_color_stop_rgba(1, *renk, 0)
        c.arc(gx_, gy_, 40 * s, 0, 2 * math.pi); c.set_source(g_); c.fill()


def el_konum(x, y, s, el):
    return x + el[0] * s, y + (el[1] - 40) * s


def ciz(c, ad, x, y, s, d, t, rot=0.0, sx=1.0, sy=1.0, dy=0.0, golge=True):
    ay = y + 520 * s
    if golge:
        elips(c, x, ay + 10, 150 * s * sx, 22 * s); c.set_source_rgba(0, 0, 0, 0.22); c.fill()
    c.save(); c.translate(x, ay + dy); c.rotate(rot); c.scale(sx, sy); c.translate(-x, -ay)
    kisi(c, x, y, s, ad, d, t)
    c.restore()


# ---------------------------------------------------------------- nesneler
def kombi_deger_aci(v):
    return -2.3 + (v - 10) / 20 * 4.6


def kombi(c, x, y, s, t, deger, acik=True, aci=None):
    """Duvar kombisi (markasız): ekranda ayar sıcaklığı, altta döner kadran. (x, y) = üst orta."""
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -124, 6, 248, 340, 24); c.set_source_rgba(0, 0, 0, 0.18); c.fill()
    yuv(c, -120, 0, 240, 340, 22); dol(c, "#f4f6f8", 4)
    g = cairo.LinearGradient(-120, 0, 120, 0); g.add_color_stop_rgba(0, 1, 1, 1, 0.5); g.add_color_stop_rgba(1, 0.8, 0.84, 0.9, 0.3)
    yuv(c, -120, 0, 240, 340, 22); c.set_source(g); c.fill()
    yazi(c, "KOMBİ", 0, 44, 22, "#9aa3ad", 0)
    yuv(c, -84, 62, 168, 96, 12); dol(c, "#0c161d", 3)
    if acik:
        yazi(c, "%d°" % round(deger), 18, 136, 58, "#5ef0ff", 0, font="DejaVu Sans Mono")
        c.save(); c.translate(-56, 112); fl = 1 + 0.12 * math.sin(t * 23)
        c.scale(fl, fl)
        c.move_to(0, -24); c.curve_to(16, -6, 14, 14, 0, 16); c.curve_to(-14, 14, -16, -6, 0, -24)
        c.set_source_rgba(1, 0.55, 0.1, 1); c.fill()
        c.move_to(0, -6); c.curve_to(7, 2, 6, 10, 0, 12); c.curve_to(-6, 10, -7, 2, 0, -6); c.set_source_rgba(1, 0.92, 0.4, 1); c.fill()
        c.restore()
    else:
        yazi(c, "– –", 0, 130, 52, "#5a2020", 0, font="DejaVu Sans Mono")
    yuv(c, -96, 186, 192, 132, 16); dol(c, "#e6e9ec", 3)
    for k in range(9):                                        # kadran çizgileri: mavi (soğuk) -> kırmızı (sıcak)
        a_ = -2.3 + k * 4.6 / 8 - math.pi / 2
        r_ = (0.2 + 0.8 * k / 8, 0.4, 1 - 0.8 * k / 8)
        c.move_to(math.cos(a_) * 50, 252 + math.sin(a_) * 50); c.line_to(math.cos(a_) * 60, 252 + math.sin(a_) * 60)
        c.set_source_rgba(*r_, 1); c.set_line_width(4); c.stroke()
    a_ = kombi_deger_aci(deger) if aci is None else aci
    c.save(); c.translate(0, 252); c.rotate(a_)
    elips(c, 0, 0, 42, 42); dol(c, "#ffffff", 4)
    for k in range(12):
        aa = k * math.pi / 6
        c.move_to(math.cos(aa) * 34, math.sin(aa) * 34); c.line_to(math.cos(aa) * 41, math.sin(aa) * 41)
        c.set_source_rgba(0.6, 0.65, 0.7, 1); c.set_line_width(3); c.stroke()
    c.move_to(0, -10); c.line_to(0, -36); c.set_source_rgba(0.85, 0.15, 0.15, 1); c.set_line_width(7); c.stroke()
    c.restore()
    for k, xx in enumerate((-70, -24, 24, 70)):               # alttaki bakır borular
        c.rectangle(xx - 8, 340, 16, 110); c.set_source_rgba(*hx("#c8783a")); c.fill_preserve(); kont(c, 2.5)
        c.rectangle(xx - 12, 352, 24, 14); dol(c, "#9a5a2a", 2)
    c.restore()


KOMBI_M = (200, 470, 0.95)                         # mutfakta kombi (ekran x, üst y, ölçek), ox=260
PRIZ = (330, 1000)


def kablo(c, x0, y0, x1, y1, sark=60, renk="#f2f2f2"):
    c.move_to(x0, y0); c.curve_to(x0, y0 + sark, x1, y1 - sark, x1, y1)
    c.set_source_rgba(0.2, 0.2, 0.2, 1); c.set_line_width(12); c.stroke()
    c.move_to(x0, y0); c.curve_to(x0, y0 + sark, x1, y1 - sark, x1, y1)
    c.set_source_rgba(*hx(renk)); c.set_line_width(7); c.stroke()


def priz(c, x, y, fis_takili=True):
    yuv(c, x - 40, y - 40, 80, 80, 12); dol(c, "#f6f6f6", 3)
    elips(c, x, y, 26, 26); dol(c, "#e2e4e6", 2)
    for dx in (-9, 9):
        elips(c, x + dx, y, 4, 4); c.set_source_rgb(0.2, 0.2, 0.2); c.fill()
    if fis_takili:
        yuv(c, x - 22, y - 22, 44, 44, 10); dol(c, "#ffffff", 3)


def fis(c, x, y, aci=0.0):
    c.save(); c.translate(x, y); c.rotate(aci)
    yuv(c, -22, -26, 44, 52, 10); dol(c, "#ffffff", 3)
    for dx in (-9, 9):
        c.rectangle(dx - 3, 24, 6, 22); dol(c, "#c9ccd0", 2)
    c.restore()


def fatura(c, x, y, s, aci=0.0, pop=0.0, t=0.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    yuv(c, -184, -244, 380, 500, 10); c.set_source_rgba(0, 0, 0, 0.2); c.fill()
    yuv(c, -190, -250, 380, 500, 10); dol(c, "#fbfaf4", 4)
    c.rectangle(-190, -250, 380, 70); c.set_source_rgba(*hx("#1f6fb5")); c.fill()
    yazi(c, "DOĞALGAZ FATURASI", 0, -204, 30, "#ffffff", 0)
    for k in range(5):
        c.rectangle(-150, -150 + k * 34, 200 - 40 * (k % 2), 12); c.set_source_rgba(0.6, 0.6, 0.62, 0.7); c.fill()
        c.rectangle(80, -150 + k * 34, 70, 12); c.set_source_rgba(0.6, 0.6, 0.62, 0.7); c.fill()
    yazi(c, "ÖDENECEK TUTAR", 0, 60, 30, "#333333", 0)
    sc = 1 + 0.3 * math.sin(math.pi * min(1, pop)) * (pop < 1) + 0.08 * pop
    c.save(); c.translate(0, 150); c.scale(sc, sc)
    yazi(c, "5.200 TL", 0, 0, 70, "#d81f2a", 0)
    c.restore()
    c.restore()


def battaniye(c, x, y, s, t):
    """Kaynananın omzuna sardığı ekose battaniye (gövdenin üstüne, kolların altına)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-150, 20); c.curve_to(-120, -40, 120, -40, 150, 20); c.line_to(170, 520); c.line_to(-170, 520); c.close_path()
    c.save(); c.clip()
    c.rectangle(-200, -60, 400, 600); c.set_source_rgba(*hx("#3f7a5a")); c.fill()
    for xx in range(-200, 220, 60):
        c.rectangle(xx, -60, 18, 600); c.set_source_rgba(0.95, 0.85, 0.4, 0.45); c.fill()
    for yy in range(-60, 540, 60):
        c.rectangle(-200, yy, 400, 18); c.set_source_rgba(0.95, 0.85, 0.4, 0.4); c.fill()
    c.restore()
    c.move_to(-150, 20); c.curve_to(-120, -40, 120, -40, 150, 20); c.line_to(170, 520); c.line_to(-170, 520); c.close_path()
    kont(c, 4)
    c.move_to(-20, -20); c.curve_to(-10, 150, 10, 300, -6, 520); c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(5); c.stroke()
    c.restore()


def termometre(c, x, y, deger, t, a=1.0):
    """Lina'nın HUD termometresi (y = üst)."""
    c.save()
    yuv(c, x - 30, y, 60, 360, 30); c.set_source_rgba(0.02, 0.15, 0.25, 0.7 * a); c.fill_preserve()
    c.set_source_rgba(0.4, 0.95, 1, 0.9 * a); c.set_line_width(4); c.stroke()
    elips(c, x, y + 380, 44, 44); c.set_source_rgba(0.95, 0.2, 0.2, a); c.fill_preserve()
    c.set_source_rgba(0.4, 0.95, 1, 0.9 * a); c.stroke()
    h = 330 * max(0.0, min(1.0, deger / 30))
    c.rectangle(x - 13, y + 350 - h, 26, h + 20); c.set_source_rgba(0.95, 0.2, 0.2, a); c.fill()
    for k in range(7):
        c.move_to(x + 30, y + 30 + k * 50); c.line_to(x + 46, y + 30 + k * 50)
        c.set_source_rgba(0.4, 0.95, 1, 0.8 * a); c.set_line_width(3); c.stroke()
    yazi(c, "%d°C" % round(deger), x, y - 26, 54, "#8ff0ff", 8, a, font="DejaVu Sans Mono")
    c.restore()


def buhar_nefes(c, x, y, t, a=1.0, yon=1):
    """Soğukta ağızdan çıkan buhar bulutu (her 0,8 sn'de bir)."""
    u = (t % 0.8) / 0.8
    for k in range(3):
        v = min(1, max(0, u - k * 0.08))
        elips(c, x + yon * (30 + 120 * v), y - 40 * v + k * 10, 24 + 50 * v, 18 + 36 * v)
        c.set_source_rgba(0.95, 0.98, 1, 0.65 * a * (1 - v)); c.fill()


def kar(c, t, a=1.0, n=40, seed=5):
    r = np.random.default_rng(seed)
    xs = r.uniform(0, W, n); hz = r.uniform(80, 200, n); fz = r.uniform(0, 6, n); bo = r.uniform(5, 11, n)
    for i in range(n):
        y = (t * hz[i] + fz[i] * 300) % (H + 40) - 20
        x = xs[i] + 20 * math.sin(t * 1.5 + fz[i])
        elips(c, x, y, bo[i], bo[i]); c.set_source_rgba(1, 1, 1, 0.8 * a); c.fill()


def kirag(c, a=1.0):
    """Ekran köşelerinde buz kırağısı."""
    for (x, y) in ((0, 0), (W, 0), (0, H), (W, H)):
        g = cairo.RadialGradient(x, y, 30, x, y, 420)
        g.add_color_stop_rgba(0, 0.9, 0.97, 1, 0.85 * a); g.add_color_stop_rgba(1, 0.9, 0.97, 1, 0)
        c.rectangle(0, 0, W, H); c.set_source(g); c.fill()


def soguk_ton(c, a=1.0):
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.35, 0.6, 0.95, 0.22 * a); c.fill()


def sicak_ton(c, t, a=1.0):
    c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.45, 0.1, 0.2 * a); c.fill()
    for k in range(6):                                        # sıcak hava dalgaları
        x = 120 + k * 170
        c.move_to(x, 1700)
        for j in range(12):
            c.line_to(x + 18 * math.sin(t * 8 + j + k), 1700 - j * 120)
        c.set_source_rgba(1, 0.7, 0.3, 0.18 * a); c.set_line_width(10); c.stroke()


def isitici_lina(c, x, y, s, d, t, guc=1.0):
    """Lina ısıtma modunda: arkasında turuncu hale, gövde kızıl tonlu, üstünden sıcak hava."""
    cx, cy = x, y + 140 * s
    g = cairo.RadialGradient(cx, cy, 40, cx, cy, 520 * s)
    g.add_color_stop_rgba(0, 1, 0.55, 0.1, 0.55 * guc); g.add_color_stop_rgba(1, 1, 0.3, 0.05, 0)
    c.arc(cx, cy, 520 * s, 0, 2 * math.pi); c.set_source(g); c.fill()
    c.push_group()
    ciz(c, "lina_k", x, y, s, d, t, golge=False)
    pat = c.pop_group()
    c.set_source(pat); c.paint()
    c.push_group()
    gg = cairo.LinearGradient(0, y - 300 * s, 0, y + 520 * s)
    gg.add_color_stop_rgba(0, 1, 0.75, 0.2, 1); gg.add_color_stop_rgba(1, 1, 0.25, 0.05, 1)
    c.set_source(gg); c.mask(pat)
    c.pop_group_to_source(); c.paint_with_alpha(0.5 * guc * (0.85 + 0.15 * math.sin(t * 7)))
    for k in range(5):                                        # gövdeden yükselen sıcak hava
        xx = x + (k - 2) * 70 * s
        c.move_to(xx, y - 300 * s)
        for j in range(8):
            c.line_to(xx + 14 * math.sin(t * 9 + j * 0.9 + k), y - 300 * s - j * 40)
        c.set_source_rgba(1, 0.7, 0.3, 0.45 * guc); c.set_line_width(7); c.stroke()
    kirmizi_goz(c, x, y, s, t, (1, 0.55, 0.05))


def _kapsul(c, x0, y0, x1, y1, w, ten, robot=False):
    c.move_to(x0, y0); c.line_to(x1, y1)
    c.set_source_rgba(0.12, 0.08, 0.08, 1); c.set_line_width(w + 8); c.set_line_cap(1); c.stroke()
    c.move_to(x0, y0); c.line_to(x1, y1)
    c.set_source_rgba(*hx(ten)); c.set_line_width(w); c.stroke()
    c.set_line_cap(0)
    ux, uy = x1 - x0, y1 - y0; L = math.hypot(ux, uy) or 1; ux, uy = ux / L, uy / L
    if robot:                                                     # eklem çizgileri
        for f_ in (0.35, 0.68):
            mx, my = x0 + (x1 - x0) * f_, y0 + (y1 - y0) * f_
            c.move_to(mx - uy * w * 0.45, my + ux * w * 0.45); c.line_to(mx + uy * w * 0.45, my - ux * w * 0.45)
            c.set_source_rgba(0.35, 0.4, 0.46, 1); c.set_line_width(4); c.stroke()
    else:                                                         # tırnak + boğum kırışığı
        nx_, ny_ = x1 - ux * w * 0.12, y1 - uy * w * 0.12
        c.save(); c.translate(nx_, ny_); c.rotate(math.atan2(uy, ux))
        elips(c, 0, 0, w * 0.26, w * 0.22); c.set_source_rgba(1, 0.93, 0.9, 0.9); c.fill()
        c.restore()
        mx, my = x0 + (x1 - x0) * 0.45, y0 + (y1 - y0) * 0.45
        c.move_to(mx - uy * w * 0.3, my + ux * w * 0.3); c.line_to(mx + uy * w * 0.3, my - ux * w * 0.3)
        c.set_source_rgba(0.55, 0.3, 0.25, 0.5); c.set_line_width(3); c.stroke()


def el_kadran(c, cx, cy, r, kim, aci, giris=1.0):
    """Kadranı parmak uçlarıyla kavrayan el. 'n': kaynananın mor hırkalı eli (sol alttan), 'l': Lina'nın robot eli (sağ alttan)."""
    sol = kim == "n"
    sx = -1 if sol else 1
    ten = "#eab996" if sol else "#d3dbe2"
    kol = "#6b3f6e" if sol else "#eef2f5"
    kay = 1 - giris
    ca, sa = math.cos(aci), math.sin(aci)
    P = lambda x, y: (cx + (x * ca - y * sa) * r + sx * 6 * r * kay, cy + (x * sa + y * ca) * r + 7 * r * kay)  # noqa: E731
    bilek = P(sx * 1.05, 1.55)
    omuz = (cx + sx * 3.2 * r + sx * 6 * r * kay, cy + 5.5 * r + 7 * r * kay)
    for w_, col in ((1.18 * r, "#1e1218"), (1.06 * r, kol)):                       # kol / kol yeni
        c.move_to(*omuz); c.line_to(*bilek); c.set_source_rgba(*hx(col)); c.set_line_width(w_); c.set_line_cap(1); c.stroke()
    if not sol:
        c.move_to(*omuz); c.line_to(*bilek); c.set_source_rgba(0.2, 0.85, 1, 0.9); c.set_line_width(0.1 * r); c.stroke()
    else:
        c.move_to(*P(sx * 0.62, 1.32)); c.line_to(*P(sx * 1.5, 1.78)); c.set_source_rgba(*hx("#4a2a4c")); c.set_line_width(0.16 * r); c.stroke()
    c.set_line_cap(0)
    px, py = P(sx * 0.82, 1.05)                                                     # avuç
    c.save(); c.translate(px, py); c.rotate(aci + sx * 0.5)
    elips(c, 0, 0, 0.62 * r, 0.5 * r); c.set_source_rgba(0.12, 0.08, 0.08, 1); c.fill()
    elips(c, 0, 0, 0.58 * r, 0.46 * r); c.set_source_rgba(*hx(ten)); c.fill()
    c.restore()
    w = 0.3 * r
    for k, a_ in enumerate((208, 234, 260) if sol else (332, 306, 280)):           # üç parmak kadranın üstüne
        tx, ty = math.cos(math.radians(a_)) * 0.9, math.sin(math.radians(a_)) * 0.9
        bx, by = sx * (0.55 + 0.12 * k) + (-0.25 if sol else 0.25), 0.62 - 0.1 * k
        _kapsul(c, *P(bx, by), *P(tx, ty), w, ten, not sol)
    ta = math.radians(112 if sol else 68)                                           # başparmak alttan
    _kapsul(c, *P(sx * 0.6, 1.0), *P(math.cos(ta) * 0.92, math.sin(ta) * 0.92), w * 1.08, ten, not sol)


def kadran_yakin(c, t, kim, v0, v1, t0, d):
    """Kadran yakın planı: el kadranı çevirir, ekranda rakamlar akar."""
    mekan(c, "mutfak", 0)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
    u = ease(ramp(t, t0 + 0.12, t0 + d * 0.8))
    deger = v0 + (v1 - v0) * u
    kx, ky, ks = 540, 330, 2.6
    zz = 1 + 0.06 * ramp(t, t0, t0 + d)
    c.save(); zoom(c, zz, 540, 1000)
    kombi(c, kx, ky, ks, t, int(round(deger)))
    cx, cy = kx, ky + 252 * ks
    el_kadran(c, cx, cy, 42 * ks, kim, kombi_deger_aci(deger) - kombi_deger_aci(v0), giris=ease(ramp(t, t0, t0 + 0.12)))
    c.restore()
    renk = "#ff4a3a" if v1 > v0 else "#4ab8ff"
    ok = "▲" if v1 > v0 else "▼"
    if u > 0.05:
        yazi(c, ok, 930, 680, 110, renk, 10, min(1, u * 3))


# ---------------------------------------------------------------- sahneler
def c_sahne(c, t):
    ad = cekim(t)
    t0 = _cekim_bas(t)
    yav = t - t0
    kx, ky, ks = KOMBI_M
    if ad == "FATURA":                                             # mutfak: kaynana faturayı açar
        mekan(c, "mutfak", 260)
        zoom(c, 1.12 + 0.05 * yav, 470, 980)
        kombi(c, kx, ky, ks, t, 26)
        kablo(c, kx + 95 * ks, ky + 330 * ks, PRIZ[0], PRIZ[1] - 20); priz(c, *PRIZ)
        ciz(c, "lina_k", 860, 1150, 1.2, lina_st(t), t)
        d = nazife_st(t)
        ciz(c, "nazife", 470, 1130, 1.32, d, t)
        fx_, fy_ = el_konum(470, 1130, 1.32, (0, 150))
        fatura(c, fx_, fy_ - 60, 0.5, -0.06 + 0.03 * math.sin(t * 3))
    elif ad == "FATURA_Y":                                         # fatura yakın: 5.200 TL patlar
        mekan(c, "mutfak", 260)
        c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
        u = t - FATURA_Y
        zoom(c, 1.0 + 0.06 * u, 540, 900)
        d = st("saskin", t, _k(t, "N"), "n", oval=True, bak=(0, 0.6), eller={"sol": (-60, 150), "sag": (60, 150)})
        K = M.KARAKTER["nazife"]
        ciz(c, "nazife", 540, 760, 1.9, d, t, golge=False)
        fatura(c, 540, 990, 1.25, -0.03, pop=ease(ramp(u, 0, 0.18)), t=t)
        damga(c, "ŞOK!", 860, 700, FATURA_Y + 0.05, t, "#ff2a2a", 70, 0.15)
    elif ad.startswith("KADRAN"):
        if ad == "KADRAN_N0":
            kadran_yakin(c, t, "n", 26, 14, KIS1, BASLA["L41"] - 0.05 - KIS1)
        elif ad == "KADRAN_L0":
            kadran_yakin(c, t, "l", 14, 26, AC1, SAVAS - AC1)
        else:
            i, u, d_ = _savas(t)
            onceki = [v for _, v in SAVAS_KES[:i]][-1]
            kadran_yakin(c, t, "n" if "_N" in ad else "l", onceki, SAVAS_KES[i][1], t - u, d_)
    elif ad == "LINA":                                             # Lina: oda 14 derece
        mekan(c, "mutfak", 260)
        zoom(c, 1.22 + 0.04 * yav, 560, 950)
        kombi(c, kx, ky, ks, t, 14)
        kablo(c, kx + 95 * ks, ky + 330 * ks, PRIZ[0], PRIZ[1] - 20); priz(c, *PRIZ)
        ciz(c, "nazife", 330, 1130, 1.3, nazife_st(t), t)
        ciz(c, "lina_k", 700, 1130, 1.3, lina_st(t), t)
        kirmizi_goz(c, 700, 1130, 1.3, t)
        termometre(c, 515, 545, 24 - 10 * ease(ramp(t, BASLA["L41"] + 0.2, BASLA["L41"] + 1.0)), t,
                   ease(ramp(t, BASLA["L41"], BASLA["L41"] + 0.2)))
    elif ad == "HUD_M":                                            # Lina'nın gözünden donan Mehmet
        mekan(c, "salon", 300)
        zoom(c, 1.15 + 0.05 * yav, 560, 1000)
        jit = 5 * math.sin(t * 70)
        ciz(c, "mehmet", 560 + jit, 1180, 1.3, mehmet_st(t, "mehmet"), t)
        buhar_nefes(c, 560 + 60, 1180 - 90 * 1.3, t, 0.9)
        soguk_ton(c, 0.6); hud(c, t, "LİN-4 · SICAKLIK")
        p = ease(ramp(t, HUDM + 0.1, HUDM + 0.5))
        hedef(c, 560, 1180 - 160 * 1.3, 170, t, "", (0.4, 0.9, 1), p)
        risk = 0.8 * ease(ramp(t, HUDM + 0.4, AC1 - 0.2))
    if ad == "HUD_M":                                              # risk çubuğu: zoom dışında, takip butonunun altında
        c.restore(); c.save()
        risk = 0.8 * ease(ramp(t, HUDM + 0.4, AC1 - 0.2))
        c.save(); c.translate(540, 700)
        yuv(c, -330, -42, 660, 84, 42); c.set_source_rgba(0.02, 0.1, 0.2, 0.85); c.fill()
        if risk > 0.02:
            yuv(c, -322, -34, 644 * risk, 68, 34); c.set_source_rgba(1, 0.25 + 0.4 * (1 - risk), 0.2, 0.95); c.fill()
        c.restore()
        yazi(c, "DONMA RİSKİ %%%d" % round(risk * 100), 540, 718, 44, "#ffffff", 8)
    elif ad.startswith("SICAK") or ad.startswith("SOGUK"):        # montaj: Mehmet bir terler bir donar
        i, u, d_ = _savas(t)
        derece = SAVAS_KES[i][1]
        sicak = ad.startswith("SICAK")
        mekan(c, "salon", 300)
        zoom(c, 1.25 + 0.12 * u / d_, 560, 980)
        if sicak:
            ciz(c, "mehmet_atlet", 560, 1100, 1.45, mehmet_st(t, "mehmet_atlet"), t, dy=-8 * abs(math.sin(t * 13)))
            for k_ in range(3):
                ter(c, 560 - 120 + k_ * 110, 1100 - 270 * 1.45 + 40 * k_, t + k_ * 0.3, 1.0)
            sicak_ton(c, t, 1.0)
        else:
            ad_m = "mehmet_buz" if ad.startswith("SOGUK_BUZ") else "mehmet_mont"
            ciz(c, ad_m, 560 + 6 * math.sin(t * 75), 1100, 1.45, mehmet_st(t, ad_m, konus=False), t)
            buhar_nefes(c, 560 + 70, 1100 - 88 * 1.45, t, 1.0)
            soguk_ton(c, 1.0); kar(c, t, 0.9); kirag(c, 0.8)
        renk = "#ff4a3a" if sicak else "#3aa8ff"
        c.save(); c.translate(540, 560); pp = 1 + 0.25 * (1 - ease(min(1, u / 0.12))); c.scale(pp, pp)
        yuv(c, -150, -62, 300, 124, 62); c.set_source_rgba(*hx(renk, 0.92)); c.fill()
        yazi(c, "%d°C" % derece, 0, 30, 84, "#ffffff", 0)
        c.restore()
    elif ad == "FIS":                                              # kaynana fişi çeker
        mekan(c, "mutfak", 260)
        u = ramp(t, BASLA["N47"] - 0.05, BASLA["N47"] + 0.2)
        zoom(c, 1.05 + 0.12 * ease(u), 380, 900)
        kombi(c, kx, ky, ks, t, 12, acik=u <= 0.3)
        nx, ny, ns = 600, 1130, 1.3
        d = nazife_st(t)
        ex, ey = el_konum(nx, ny, ns, d["eller"]["sol"])
        priz(c, *PRIZ, fis_takili=u <= 0.3)
        if u <= 0.3:
            kablo(c, kx + 95 * ks, ky + 330 * ks, PRIZ[0], PRIZ[1] - 20)
        else:
            kablo(c, kx + 95 * ks, ky + 330 * ks, ex, ey + 20, sark=160)
        ciz(c, "lina_k", 930, 1150, 1.15, lina_st(t), t)
        ciz(c, "nazife", nx, ny, ns, d, t)
        if u > 0.3:
            fis(c, ex, ey + 10, -0.6)
            if u < 1:
                for k_ in range(8):                                 # prizden kıvılcım
                    a_ = k_ * 0.8 + t * 20
                    c.move_to(PRIZ[0], PRIZ[1]); c.line_to(PRIZ[0] + 60 * math.cos(a_) * (1 - u), PRIZ[1] + 60 * math.sin(a_) * (1 - u))
                    c.set_source_rgba(1, 0.9, 0.3, 1 - u); c.set_line_width(5); c.stroke()
        if u > 0.3:
            c.rectangle(0, 0, W, H); c.set_source_rgba(0.1, 0.2, 0.45, 0.25 * ramp(t, BASLA["N47"] + 0.1, BASLA["N47"] + 0.5)); c.fill()
        sars(c, t, BASLA["N47"] + 0.1, 0.3, 16)
    elif ad == "ISITMA":                                           # Lina ısıtma modunu açar
        mekan(c, "mutfak", 260)
        q = ease(ramp(t, BASLA["L42"] + 0.25, BASLA["L42"] + 0.7))
        zoom(c, 1.1 + 0.1 * q, 600, 960)
        kombi(c, kx, ky, ks, t, 12, acik=False)
        priz(c, *PRIZ, fis_takili=False)
        c.rectangle(0, 0, W, H); c.set_source_rgba(0.1, 0.2, 0.45, 0.25 * (1 - q)); c.fill()
        dn = st("saskin", t, None, "n", oval=True, bak=(0.9, 0), eller={"sol": (-110, 100), "sag": (128, 380)})
        ciz(c, "nazife", 330, 1130, 1.25, dn, t)
        dl = lina_st(t)
        isitici_lina(c, 720, 1110, 1.3, dl, t, q)
        if q > 0:
            c.save(); c.translate(720, 560); c.scale(0.8 + 0.2 * q, 0.8 + 0.2 * q)
            yuv(c, -230, -48, 460, 96, 48); c.set_source_rgba(1, 0.4, 0.05, 0.9 * q); c.fill()
            yazi(c, "ISITMA MODU", 0, 18, 50, "#ffffff", 0, q)
            c.restore()
    elif ad == "ISINMA":                                           # kaynana battaniyeyle Lina'da ısınır
        mekan(c, "mutfak", 260)
        zoom(c, 1.2 + 0.04 * yav, 560, 960)
        kombi(c, kx, ky, ks, t, 12, acik=False)
        sicak_ton(c, t, 0.45)
        isitici_lina(c, 760, 1110, 1.3, lina_st(t), t, 1.0)
        nx, ny, ns = 390, 1130, 1.3
        d = nazife_st(t)
        K = M.KARAKTER["nazife"]; eller = d["eller"]
        onceki = d.get("on_ciz")

        def on(cc):
            battaniye(cc, 0, 0, 1.0, t)
            M._kol(cc, K, -M.SHOULDER + 8, 34, eller["sol"][0], eller["sol"][1], 1, "acik")
            M._kol(cc, K, M.SHOULDER - 8, 34, eller["sag"][0], eller["sag"][1], -1, "acik")
            if onceki:
                onceki(cc)
        d["on_ciz"] = on
        ciz(c, "nazife", nx, ny, ns, d, t, dy=-6 * abs(math.sin(t * 2.5)))
        g = cairo.RadialGradient(nx + 40, ny - 160 * ns, 20, nx + 40, ny - 160 * ns, 260)   # yüzüne vuran sıcak ışık
        g.add_color_stop_rgba(0, 1, 0.6, 0.2, 0.3); g.add_color_stop_rgba(1, 1, 0.6, 0.2, 0)
        c.arc(nx + 40, ny - 160 * ns, 260, 0, 2 * math.pi); c.set_source(g); c.fill()
    elif ad == "DONGU":
        dongu_kare(c, t)


def dongu_kare(c, t):
    """Döngü / kanca: önde donmuş Mehmet, arkada Lina'da ısınan kaynana. Son kare = kancanın ilk karesi."""
    mekan(c, "salon", 300)
    z = 1.18 + 0.025 * min(4.0, max(0.0, t - DONGU))
    zoom(c, z, 480, 1000)
    soguk_ton(c, 0.85)
    isitici_lina(c, 860, 980, 0.7, st("bos", t, None, "lina_k", bak=(-0.4, 0), eller={"sol": (-150, 330), "sag": (150, 330)}), t, 1.0)
    dn = st("gulumse_kapali", t, None, "n", bak=(0.9, 0.1), kizar=0.5, kirp=True,
            eller={"sol": (150, 150), "sag": (230, 110)}, el_sol="acik", el_sag="acik")
    K = M.KARAKTER["nazife"]

    def on(cc):
        battaniye(cc, 0, 0, 1.0, t)
        M._kol(cc, K, -M.SHOULDER + 8, 34, 150, 150, 1, "acik")
        M._kol(cc, K, M.SHOULDER - 8, 34, 230, 110, -1, "acik")
    dn["on_ciz"] = on
    ciz(c, "nazife", 700, 990, 0.7, dn, t)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.35, 0.6, 0.95, 0.10); c.fill()
    dm = mehmet_st(t, "mehmet_buz")
    ciz(c, "mehmet_buz", 380 + 6 * math.sin(t * 75), 1140, 1.5, dm, t)
    if _k(t, "M") is None:
        buhar_nefes(c, 380 + 70, 1140 - 88 * 1.5, t, 1.0)
    kar(c, t, 0.9); kirag(c, 0.9)


# ---------------------------------------------------------------- ekran üstü katmanlar
def takip_kutu(c, t, TAKIP=TAKIP):
    """Küçük takip hatırlatması: sağ üstte, 1,5 sn."""
    p = ramp(t, TAKIP, TAKIP + 0.15) * (1 - ramp(t, TAKIP + 1.85, TAKIP + 2.0))
    if p <= 0:
        return
    tik = t >= TAKIP + 0.75
    pop = 1 + 0.18 * math.sin(math.pi * ramp(t, TAKIP + 0.75, TAKIP + 0.95))
    c.save(); c.translate(770 + 300 * (1 - ease(p)), 560); c.scale(1.25 * pop, 1.25 * pop)
    yuv(c, -170, -38, 340, 76, 38); c.set_source_rgba(*hx("#1fbf4a" if tik else "#e8202a", 0.92 * p)); c.fill()
    yazi(c, "TAKİP EDİLDİ ✓" if tik else "+ TAKİP ET", 0, 14, 38, "#ffffff", 0, p)
    q = ease(ramp(t, TAKIP + 0.3, TAKIP + 0.7))
    elips(c, 150 - 120 * q, 90 - 70 * q, 20, 20); c.set_source_rgba(1, 1, 1, 0.9 * p); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.5 * p); c.set_line_width(3); c.stroke()
    c.restore()


def begen_ipucu(c, t, t0=None):
    """Çok küçük, köşede: dokunan parmak + dolan kalp (çift dokunma = beğen)."""
    t0 = BEGEN if t0 is None else t0
    p = ramp(t, t0, t0 + 0.15) * (1 - ramp(t, t0 + 1.0, t0 + 1.2))
    if p <= 0:
        return
    dol_ = ease(ramp(t, t0 + 0.35, t0 + 0.5))
    pop = 1 + 0.35 * math.sin(math.pi * ramp(t, t0 + 0.35, t0 + 0.6))
    c.save(); c.translate(965, 1540); c.scale(pop * 1.6, pop * 1.6)
    c.move_to(0, 14); c.curve_to(-34, -10, -18, -38, 0, -20); c.curve_to(18, -38, 34, -10, 0, 14)
    c.set_source_rgba(1, 1, 1, 0.9 * p); c.set_line_width(5); c.stroke_preserve()
    c.set_source_rgba(1, 0.15, 0.3, p * dol_); c.fill()
    c.restore()
    q = ramp(t, t0 + 0.1, t0 + 0.35)                                          # parmak iki kez dokunur
    dy = 30 * abs(math.sin(math.pi * 2 * q))
    c.save(); c.translate(1000, 1600 + dy)
    elips(c, 0, 0, 22, 30); c.set_source_rgba(1, 0.86, 0.75, 0.9 * p); c.fill_preserve(); c.set_source_rgba(0, 0, 0, 0.5 * p); c.set_line_width(3); c.stroke()
    c.restore()
    if dol_ > 0:
        yazi(c, "+1", 1030, 1470 - 40 * dol_, 34, "#ff4d6d", 4, p * dol_)


def son_takip(c, t):
    """Sonda büyük takip butonu: kaynana dinlerken ortada belirir, parmak basar."""
    t0 = DONGU + 0.15
    p = ease(ramp(t, t0, t0 + 0.2))
    if p <= 0:
        return
    bas = t0 + 0.65
    tik = t >= bas
    pop = 1 + 0.25 * math.sin(math.pi * ramp(t, t0, t0 + 0.3)) + 0.15 * math.sin(math.pi * ramp(t, bas, bas + 0.2))
    yazi(c, "Mehmet hâlâ donuyor...", 540, 1195, 50, "#bfe8ff", 10, p)
    c.save(); c.translate(540, 1288); c.scale(pop, pop)
    yuv(c, -290, -60, 580, 120, 60)
    c.set_source_rgba(*hx("#1fbf4a" if tik else "#e8202a", 0.96 * p)); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, p); c.set_line_width(6); c.stroke()
    yazi(c, "TAKİP EDİLDİ ✓" if tik else "+ TAKİP ET", 0, 20, 58, "#ffffff", 0, p)
    c.restore()
    q = ease(ramp(t, t0 + 0.2, bas))
    dy = 18 * math.sin(math.pi * ramp(t, bas - 0.08, bas + 0.12))
    fx_, fy_ = 860 - 280 * q, 1468 - 150 * q + dy
    c.save(); c.translate(fx_, fy_)
    elips(c, 0, 0, 30, 40); c.set_source_rgba(1, 0.86, 0.75, p); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.6 * p); c.set_line_width(4); c.stroke()
    c.restore()
    if tik:
        r = 60 + 260 * ramp(t, bas, bas + 0.35)
        elips(c, 540, 1288, r * 1.6, r * 0.5); c.set_source_rgba(1, 1, 1, 0.6 * (1 - ramp(t, bas, bas + 0.35))); c.set_line_width(6); c.stroke()


def c_ust(c, t, hook=False):
    if hook:
        return
    takip_kutu(c, t)
    son_takip(c, t)
    begen_ipucu(c, t)


def c_son(c, t):
    return


# ---------------------------------------------------------------- kare
def logo(c):
    """ROBOT GELİN logosu (kapaklardaki ile aynı)."""
    c.select_font_face("DejaVu Sans", 0, 1)
    for metin, y, boy, ust, alt in (("ROBOT", 500, 176, "#ffffff", "#bfe9ff"), ("GELİN", 668, 176, "#fff3a6", "#ffc531")):
        c.set_font_size(boy); e = c.text_extents(metin); x = 540 - e.x_advance / 2
        for d in range(16, 0, -2):
            c.move_to(x + d * 0.5, y + d); c.text_path(metin)
            c.set_source_rgba(*hx("#7a0f22")); c.fill()
        c.move_to(x, y); c.text_path(metin)
        c.set_source_rgba(*hx("#2a0610")); c.set_line_width(30); c.set_line_join(1); c.stroke_preserve()
        g = cairo.LinearGradient(0, y - boy * 0.75, 0, y)
        g.add_color_stop_rgba(0, *hx(ust)); g.add_color_stop_rgba(1, *hx(alt))
        c.set_source(g); c.fill()


def kart(t):
    """Bitiş kartı: kapanan TV'nin karanlığında logo, bölüm adı, beğen-yorum-gönder."""
    s = M.yuzey(); c = cairo.Context(s)
    u = (t - KART) * 1.4
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.03, 0.02, 0.06); c.fill()
    g = cairo.RadialGradient(540, 900, 50, 540, 900, 900)
    g.add_color_stop_rgba(0, 0.45, 0.12, 0.3, 0.55 * ease(ramp(u, 0.1, 0.5))); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.paint()
    for y in range(0, H, 6):                                                  # tüp ekran çizgileri
        c.rectangle(0, y, W, 2); c.set_source_rgba(1, 1, 1, 0.025); c.fill()
    nok = 1 - ramp(u, 0.0, 0.35)                                              # sönen beyaz nokta
    if nok > 0:
        elips(c, 540, 960, 18 + 30 * (1 - nok), 18 + 30 * (1 - nok)); c.set_source_rgba(1, 1, 1, nok); c.fill()
    p = ramp(u, 0.15, 0.45)
    if p > 0:
        sc = 0.6 + 0.4 * ease(p) + 0.08 * math.sin(math.pi * min(1, p * 1.4)) * (1 - p)
        c.save(); c.translate(540, 1010); c.scale(sc, sc); c.translate(-540, -600); logo(c); c.restore()
    q = ease(ramp(u, 0.45, 0.7))
    if q > 0:
        c.save(); c.translate(540, 1300 + 40 * (1 - q))
        yuv(c, -310, -50, 620, 100, 50); c.set_source_rgba(*hx("#e3162f", q)); c.fill()
        yazi(c, "BÖLÜM 12 · KOMBİ SAVAŞI", 0, 14, 40, "#ffffff", 0, q)
        c.restore()
    r = ease(ramp(u, 0.75, 1.0))                                              # beğen · yorum · gönder
    if r > 0:
        dol_ = ease(ramp(u, 0.85, 0.97)); pop = 1 + 0.3 * math.sin(math.pi * ramp(u, 0.85, 1.1))
        for i, x in enumerate((380, 540, 700)):
            c.save(); c.translate(x, 1520); c.scale(1.5 * (pop if i == 0 else 1), 1.5 * (pop if i == 0 else 1))
            if i == 0:
                c.move_to(0, 16); c.curve_to(-36, -10, -20, -40, 0, -22); c.curve_to(20, -40, 36, -10, 0, 16)
                c.set_source_rgba(1, 1, 1, r); c.set_line_width(5); c.stroke_preserve()
                c.set_source_rgba(1, 0.15, 0.3, r * dol_); c.fill()
            elif i == 1:
                c.arc(0, -4, 24, 0, 2 * math.pi); c.move_to(-14, 16); c.line_to(-22, 28); c.line_to(-4, 19)
                c.set_source_rgba(1, 1, 1, r); c.set_line_width(5); c.stroke()
            else:
                c.move_to(-26, -2); c.line_to(26, -22); c.line_to(8, 26); c.line_to(0, 4); c.close_path()
                c.set_source_rgba(1, 1, 1, r); c.set_line_width(5); c.set_line_join(1); c.stroke()
            c.restore()
    filigran(c)
    return s


def tv_kapan(s, t):
    """Tüplü TV kapanması: görüntü yatay çizgiye, sonra noktaya çöker."""
    u = ramp(t, KAPAT, KART)
    out = M.yuzey(); c = cairo.Context(out)
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.03, 0.02, 0.06); c.fill()
    if u < 0.6:
        sy = max(0.006, 1 - ease(u / 0.6)); sx = 1 + 0.08 * (u / 0.6)
    else:
        sy = 0.006; sx = max(0.02, 1 - ease((u - 0.6) / 0.4))
    c.save(); c.translate(540, 960); c.scale(sx, sy); c.translate(-540, -960)
    c.set_source_surface(s, 0, 0); c.paint()
    c.restore()
    c.rectangle(540 - 540 * sx, 960 - max(6, 960 * sy), 1080 * sx, 2 * max(6, 960 * sy))
    c.set_source_rgba(1, 1, 1, min(1, 0.25 + u)); c.fill()
    return out


def kare(t, hook=False, altsiz=False):
    if cekim(t) == "KART":
        return kart(t)
    donma = KAFA + 0.12 <= t < KAFA + 0.22                             # çarpma anı: 3 kare donar
    t_ger = t
    if donma:
        t = KAFA + 0.12
    s = M.yuzey()
    c = cairo.Context(s)
    c.save()
    c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
    c.translate(-W / 2 + 5 * math.sin(t * 1.13) + 2 * math.sin(t * 3.7), -H / 2 + 4 * math.sin(t * 1.71 + 1))
    c_sahne(c, t)
    c.restore()
    ad = cekim(t)
    if t >= 0.1 and cekim(t - 0.1) != ad:                             # çekim geçişi: savrulma (yazılardan önce)
        import cv2
        s.flush()
        t0 = _cekim_bas(t); p = min(1, (t - t0) / 0.08)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        w_ = int(70 * (1 - p) ** 1.5) * 2 + 1
        b = cv2.blur(a, (w_, 1))
        b = np.roll(b, int((1 if int(t0 * 10) % 2 else -1) * 90 * (1 - p) ** 2), axis=1)
        a[:] = b; s.mark_dirty()
        c = cairo.Context(s)
    c_ust(c, t, hook)
    if t < GUM_BIT:
        a_ = 1 - ramp(t, GUM_BIT - 0.25, GUM_BIT)
        c.push_group(); kelime_gum(c, t); c.pop_group_to_source(); c.paint_with_alpha(a_)
        if any(g <= t < g + 0.08 for g in GUM_T):
            g = max(g for g in GUM_T if g <= t)
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.18 * (1 - (t - g) / 0.08)); c.fill()
    if not hook and SKOR1 - 0.3 <= t < SONKAPI:
        skor_tabela(c, t)
    if not altsiz and cekim(t) != "HABER":
        altyazi(c, t)
    if donma:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.55 * (1 - (t_ger - t) / 0.1)); c.fill()
    filigran(c)
    if KAPAT <= t < KART:
        return tv_kapan(s, t)
    return s


# ---------------------------------------------------------------- ses
def kes(x, d, f=0.15):
    n = min(len(x), _n(d)); y = x[:n].copy(); k = min(n, _n(f))
    y[n - k:] *= np.linspace(1, 0, k)
    return y


def _sin(f, d, g=1.0):
    t = tt(d)
    return np.sin(2 * np.pi * f * t) * g


def haber_jingle():
    """Ciddi haber açılışı: üç vuruşlu akor + parlak tını."""
    x = np.zeros(_n(1.6))
    for k, (t0, fs) in enumerate(((0.0, (196, 247, 294)), (0.22, (196, 247, 294)), (0.44, (262, 330, 392, 523)))):
        d = 0.9 if k == 2 else 0.2
        n0 = _n(t0); t = tt(d); env = np.exp(-t / (0.5 if k == 2 else 0.08)) * np.minimum(1, t / 0.005)
        y = sum(np.sign(np.sin(2 * np.pi * f * t)) * 0.25 + np.sin(2 * np.pi * f * 2 * t) * 0.3 for f in fs) * env
        x[n0:n0 + len(y)] += y[:len(x) - n0]
    x = S.lp(x, 4500)
    return x / np.abs(x).max() * 0.8


def reklam_jingle():
    """Neşeli reklam: yukarı çıkan arpej + zil."""
    x = np.zeros(_n(1.4))
    notlar = [523, 659, 784, 1047, 1319]
    for k, f in enumerate(notlar):
        n0 = _n(k * 0.09); t = tt(0.5)
        y = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t / 0.18) * np.minimum(1, t / 0.004)
        x[n0:n0 + len(y)] += y[:len(x) - n0]
    return x / np.abs(x).max() * 0.7


def statik_ses(d=0.3):
    t = tt(d)
    x = S.bp(gurultu(d), 800, 7000) * np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.03)
    return x / np.abs(x).max() * 0.6


def buhar_ses(d):
    t = tt(d)
    return S.bp(gurultu(d), 2500, 9000) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.1) * 0.8


def tv_klik():
    t = tt(0.06)
    return S.bp(gurultu(0.06), 1500, 6000) * np.exp(-t / 0.006) * 1.2


def stadyum_ugultu(d):
    x = S.lp(gurultu(d), 900) * 0.5 + S.bp(gurultu(d), 300, 2500) * 0.35
    t = tt(d)
    x *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.7 * t)
    return x / np.abs(x).max() * 0.7


def tv_kapanma_ses():
    t = tt(0.45)
    f = 6000 * np.exp(-t / 0.08) + 80
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2) * 0.35
    x += S.lp(gurultu(0.45), 300) * np.exp(-t / 0.05) * 0.8
    return x / np.abs(x).max() * 0.8


def tv_acilma_ses():
    t = tt(0.35)
    f = 120 + 5000 * (t / 0.35) ** 2
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 * np.minimum(1, t / 0.02)
    x += S.bp(gurultu(0.35), 1500, 7000) * 0.4 * np.exp(-t / 0.12)
    return x / np.abs(x).max() * 0.7




def ruzgar_ses(d):
    t = tt(d)
    x = S.bp(gurultu(d), 250, 1800) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t + 1)) * np.minimum(1, t / 0.3)
    return x / np.abs(x).max() * 0.6


def dis_takirti(d):
    t = tt(d); x = np.zeros(len(t))
    for k in range(int(d * 22)):
        n0 = _n(k / 22); L = _n(0.012)
        x[n0:n0 + L] += S.bp(gurultu(0.012), 2000, 6000)[:max(0, len(x) - n0)][:L] * (0.7 + 0.3 * (k % 2))
    return x / max(np.abs(x).max(), 1e-6) * 0.6


def cirt_cirt(d, adim=0.045):
    """Kadran çevrilirken tırtıklı tıkırtı."""
    x = np.zeros(_n(d))
    k = tv_klik()
    for i in range(int(d / adim)):
        n0 = _n(i * adim); x[n0:n0 + len(k)] += k[:max(0, len(x) - n0)][:len(k)] * 0.7
    return x


def isitma_ugultu(d):
    t = tt(d)
    f = 60 + 40 * np.minimum(1, t / 0.6)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + S.bp(gurultu(d), 300, 1500) * 0.35
    x *= np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.2)
    return x / np.abs(x).max() * 0.7


def miks(yol):
    m = Miks2(TOPLAM + 4.0)
    sfx = lambda x, t0, g=1.0, pan=0.0: m.put(m.sfx, x, t0, g, pan)  # noqa: E731
    muz = lambda x, t0, g=1.0: m.put(m.muz, x, t0, g)  # noqa: E731
    L = _uc
    # müzik: sitcom altlık, montajda western düellosu
    muz(kes(dongu("muzik_sitcom", SAVAS - 0.1), SAVAS - 0.1, 0.25), 0.0, 0.22)
    muz(kes(dongu("western", SAVAS_SON - SAVAS + 0.4), SAVAS_SON - SAVAS + 0.4, 0.2), SAVAS - 0.15, 0.4)
    muz(kes(dongu("muzik_sitcom", DONGU - BASLA["L42"]), DONGU - BASLA["L42"], 0.3), BASLA["L42"] + 0.2, 0.2)
    # fatura
    sfx(fx("kagit_hisirti") if os.path.exists(os.path.join(SFX, "kagit_hisirti.mp3")) else fx("kart_gecis"), 0.05, 0.4)
    sfx(fx("goz_firla"), FATURA_Y + 0.02, 0.6)
    sfx(fx("crash_zoom"), FATURA_Y, 0.45)
    sfx(fx("korku_sting"), FATURA_Y + 0.05, 0.35)
    sfx(fx("seyirci_gasp"), FATURA_Y + 0.15, 0.4)
    # kaynana kısar
    sfx(cirt_cirt(0.45), KIS1 + 0.12, 0.55, -0.2)
    sfx(fx("dugme_klik"), KIS1 + 0.6, 0.7)
    sfx(fx("gulme_kisa"), KIS1 + 0.55, 0.3)
    # Lina: termometre / HUD
    sfx(fx("hud_tarama"), BASLA["L41"] - 0.05, 0.35)
    sfx(fx("alarm_robot"), HUDM + 0.35, 0.22)
    sfx(dis_takirti(AC1 - HUDM), HUDM, 0.25, 0.2)
    sfx(fx("kart_gecis"), TAKIP, 0.3)
    sfx(fx("takip_bip"), TAKIP + 0.75, 0.5)
    # Lina açar
    sfx(fx("robot_servo"), AC1, 0.4)
    sfx(cirt_cirt(0.4), AC1 + 0.12, 0.55, 0.2)
    sfx(fx("dugme_klik"), AC1 + 0.52, 0.7)
    sfx(fx("seyirci_ooo"), AC1 + 0.3, 0.3)
    # montaj: her kesmede ses
    a = SAVAS
    for (ad, _), d in zip(SAVAS_KES, SAVAS_SURE):
        if ad.startswith("KADRAN"):
            sfx(cirt_cirt(min(0.25, d - 0.05), 0.035), a + 0.05, 0.5, -0.2 if ad.endswith("N") else 0.2)
            sfx(fx("dugme_klik"), a + d - 0.08, 0.6)
        elif ad.startswith("SICAK"):
            sfx(fx("ter_damla"), a + 0.05, 0.5)
            sfx(fiss(0.25), a, 0.25)
        else:
            sfx(ruzgar_ses(d), a, 0.5)
            sfx(dis_takirti(d - 0.05), a + 0.03, 0.45)
        a += d
    sfx(fx("seyirci_kahkaha2"), SAVAS + 1.2, 0.4)
    # fiş çekilir
    sfx(fx("kayma_surukle") if os.path.exists(os.path.join(SFX, "kayma_surukle.mp3")) else fx("kayma"), BASLA["N47"] + 0.02, 0.4)
    sfx(fx("kivilcim"), BASLA["N47"] + 0.12, 0.6)
    sfx(tv_kapanma_ses(), BASLA["N47"] + 0.14, 0.5)
    sfx(bas_vurus(55, 0.6), BASLA["N47"] + 0.12, 0.45)
    sfx(fx("seyirci_gasp"), BASLA["N47"] + 0.3, 0.4)
    # ısıtma modu
    sfx(fx("robot_acilis"), BASLA["L42"] - 0.05, 0.45)
    sfx(isitma_ugultu(DONGU - BASLA["L42"]), BASLA["L42"] + 0.25, 0.35)
    sfx(fx("sihir_pof"), BASLA["L42"] + 0.25, 0.35)
    sfx(fx("seyirci_ooo"), L("L42") + 0.05, 0.35)
    # kaynana ısınır
    sfx(fx("ferah_ah"), BASLA["N48"] + 0.75, 0.35)
    sfx(fx("seyirci_kahkaha2"), L("N48") - 0.05, 0.55)
    sfx(fx("seyirci_alkis"), L("N48") + 0.25, 0.3)
    # döngü: Mehmet hâlâ donuyor
    sfx(fx("yay_boing"), DONGU + 0.15, 0.3)
    sfx(fx("dugme_klik"), DONGU + 0.8, 0.6)
    sfx(fx("takip_bip"), DONGU + 0.82, 0.5)
    sfx(ruzgar_ses(H_SON - DONGU + 0.3), DONGU, 0.45)
    for t_, d_ in ((DONGU + 0.2, TOPLAM - DONGU), (BASLA["M15"] + 0.9, 0.3)):
        sfx(dis_takirti(d_), t_, 0.4)
    for k, t0 in BASLA.items():
        m.ses(vox(k), t0, 1.0)
    m.yaz(yol)


GUM_Y = 450
GUM_KEL = [("KAYNANA", 0, "#ffffff"), ("KOMBİYİ", 0, "#ffffff"), ("KAPATTI!", 1, "#ffffff")]
GUM_T = [0.06 + 0.13 * i for i in range(len(GUM_KEL))]
GUM_BIT = -1.0
H_T0 = TOPLAM                                         # kanca = videonun son karesinin devamı
H_SON = BASLA["M15"] + _sure0("M15") + 0.2
SOGUK = H_SON - H_T0
SARMA = 0.5
GOVDE_T0 = 0.0
TOPLAM2 = SOGUK + SARMA + TOPLAM - GOVDE_T0


def kare_final(t):
    if t < SOGUK:
        s = kare(H_T0 + t, hook=True)
        c = cairo.Context(s)
        if any(g <= t < g + 0.08 for g in GUM_T):
            g = max(g for g in GUM_T if g <= t)
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.2 * (1 - (t - g) / 0.08)); c.fill()
        kelime_gum(c, t)
        return s
    t0 = SOGUK
    if t < t0 + SARMA:
        p = (t - t0) / SARMA
        s = kare(TOPLAM - 0.01 - 3.0 * p, hook=True, altsiz=True)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        for y in range(int(p * 900) % 240, H, 240):
            a[y:y + 14] = 255 - a[y:y + 14]
        s.mark_dirty()
        c = cairo.Context(s)
        kelime_gum(c, SOGUK)
        yazi(c, "◄◄ NASIL OLDU?", 540, 960, 96, "#ffe14a", 14)
        return s
    return kare(t - t0 - SARMA + GOVDE_T0)


def miks_final(yol, tam_wav):
    import wave

    def oku(p_):
        w = wave.open(p_); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32); w.close()
        return x
    tam = oku(tam_wav)
    sr = S.SR
    f = int(0.02 * sr)
    p1 = tam[int(H_T0 * sr):int(H_SON * sr)].copy()
    p1[-f:] *= np.linspace(1, 0, f)[:, None]
    bas = np.vstack([p1, np.zeros((int(SARMA * sr), 2), np.float32)])
    m = Miks2(SOGUK + SARMA)
    on = lambda x, t0, g: m.put(m.vox, x, t0, g)  # noqa: E731
    for g in GUM_T:
        on(gum_ses(), g - 0.005, 0.75)
    on(fx("kayit_cizik"), SOGUK - 0.02, 0.45); on(fx("geri_sar"), SOGUK, 0.55)
    tmp = yol + ".ek.wav"; m.yaz(tmp)
    ek = oku(tmp)[:len(bas)]
    ek = np.vstack([ek, np.zeros((len(bas) - len(ek), 2), np.float32)]) if len(ek) < len(bas) else ek
    govde = tam[int(GOVDE_T0 * sr):int(TOPLAM * sr)].copy()
    f2 = int(0.02 * sr); govde[:f2] *= np.linspace(0, 1, f2)[:, None]
    x = np.vstack([bas + ek * 0.55, govde])
    w = wave.open(yol, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(np.clip(x, -32767, 32767).astype(np.int16).tobytes()); w.close()
    os.remove(tmp)
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    d = os.path.join(HERE, "kontrol"); os.makedirs(d, exist_ok=True)
    if cmd == "still":
        for t_ in sys.argv[2:]:
            kare(float(t_)).write_to_png(os.path.join(d, "k_%05.2f.png" % float(t_)))
    elif cmd == "still2":
        for t_ in sys.argv[2:]:
            kare_final(float(t_)).write_to_png(os.path.join(d, "f_%05.2f.png" % float(t_)))
    elif cmd == "ses":
        os.makedirs(RENDER, exist_ok=True); miks(os.path.join(RENDER, "ses_tam.wav"))
        miks_final(os.path.join(RENDER, "ses.wav"), os.path.join(RENDER, "ses_tam.wav"))
    elif cmd == "plan":
        print({k: round(v, 2) for k, v in BASLA.items()})
        print({k: round(v, 2) for k, v in _E.items()}, "SOGUK", round(SOGUK, 2), "TOPLAM2", round(TOPLAM2, 2))
    elif cmd == "render":
        os.makedirs(RENDER, exist_ok=True)
        tam = os.path.join(RENDER, "ses_tam.wav"); miks(tam)
        ses = os.path.join(RENDER, "ses.wav"); miks_final(ses, tam)
        ham = os.path.join(RENDER, "_ham.mp4")
        M.render(kare_final, TOPLAM2, ham, None, is_say=4)
        cik = os.path.join(RENDER, "ROBOT_GELIN_B12.mp4")
        o = subprocess.run(["ffmpeg", "-hide_banner", "-i", ses, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        olc_I = float([ln for ln in o.splitlines() if ln.strip().startswith("I:")][-1].split()[1])
        kaz = -13.8 - olc_I
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "volume=%.2fdB,alimiter=limit=0.89:level=false" % kaz,
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
        os.remove(ham); os.remove(tam)
        print(cik)

