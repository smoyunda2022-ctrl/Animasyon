"""ROBOT GELİN – Bölüm 10 "Kapı Arkası".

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
    "L38": ["Kapının arkasında", "36,5 derece.", "Kaynana tespit edildi."],
    "L39": ["Mehmet!", "Annene doğum günü için", "altın bilezik aldım!"],
    "M14": ["Şşş!", "Sakın duymasın,", "sürpriz bozulur!"],
    "N44": ["Altın bilezik...", "maşallah gelinime!"],
    "N45": ["Bileziğim nerede?!"],
    "L40": ["Bilezik yok.", "Ama bardağınızı unuttunuz."],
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
    E["CAM"] = 1.15                                  # bardak kapıya dayanır
    B["L38"] = 1.55
    E["TERMAL_SON"] = B["L38"] + _hiza_kel("L38", "kaynana")["start"] - 0.05
    B["L39"] = son("L38") + 0.2
    E["ALTIN"] = B["L39"] + _hiza_kel("L39", "altın")["start"]
    B["M14"] = son("L39") + 0.12
    B["N44"] = son("M14") + 0.15
    E["ACIL"] = son("N44") + 0.1                     # Lina kapıyı bir anda açar
    B["N45"] = E["ACIL"] + 0.75
    B["L40"] = son("N45") + 0.15
    E["DONGU"] = son("L40") + 0.45                   # koridor: kaynana yine kapıyı dinler
    E["TOPLAM"] = E["DONGU"] + 1.75
    E["TAKIP"] = B["M14"] + 0.3
    E["TIK_T"] = E["DONGU"] + 0.55
    E["BARDAKK"] = B["L40"] + _hiza_kel("L40", "bardağ")["start"]
    E["SKOR1"] = B["L40"] + 0.8
    E["SONKAPI"] = E["TOPLAM"]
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


KELIME_SAY = {"36,5": 3}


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
    y = 1560 if k == "N43" else 1300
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


SKOR = [(-9, 1, 10), (SKOR1, 1, 11)]   # (zaman, kaynana, lina)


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
            yazi(c, "+1", 365 - 40 * (1 - pop), y - 60 - 80 * (1 - pop), 56, "#ff6b6b", 8, pop)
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


POP.update(nazife=(ACIL + 0.45,), mehmet=(TERMAL_SON + 0.3,))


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
    if t < CAM - 0.35:                                        # parmak uçlarında geliyor
        return st("sinsi", t, None, "n", bak=(0.9, 0), bob=10 * abs(math.sin(t * 7)),
                  eller={"sol": (-110, 170), "sag": (120, 160)}, el_sol="acik", el_sag="yumruk")
    if BASLA["N44"] - 0.05 <= t < ACIL:                       # elleri ovuşturur, sırıtır
        w_ = math.sin(t * 22) * 18
        d = st("sinsi", t, nk, "n", bak=(0.3, -0.2), kizar=0.8, bas_aci=-4,
               eller={"sol": (-38 + w_, -30), "sag": (38 + w_, -40)}, el_sol="acik", el_sag="acik")
        return kol_onde(d, "nazife")
    if t < ACIL:                                              # bardakla kapıyı dinliyor
        n44 = BASLA["N44"] <= t
        d = st("gulumse" if n44 else "sinsi", t, nk, "n", bak=(0.95, -0.05), kizar=0.7 if n44 else 0.2,
               bas_aci=-9, eller={"sol": (-110, 200), "sag": BARDAK_EL}, el_sol="acik", el_sag="yumruk")
        return kol_onde(d, "nazife")
    if t < DONGU:                                             # yere düştü
        sk = t < BASLA["N45"] or BASLA["L40"] <= t < BARDAKK + 0.3
        d = st("saskin" if sk else "kizgin", t, nk, "n", bak=(-0.2, -0.6), oval=sk,
               kirp=t < BASLA["N45"] - 0.2, eller={"sol": (-200, 60), "sag": (200, 60)}, el_sol="acik", el_sag="acik")
        return d
    d = st("sinsi", t, None, "n", bak=(0.95, -0.05), bas_aci=-9,                     # döngü: yine dinliyor
           eller={"sol": (-110, 200), "sag": BARDAK_EL}, el_sol="acik", el_sag="yumruk")
    return kol_onde(d, "nazife")


def lina_st(t):
    lk = _k(t, "L")
    if BASLA["L39"] <= t < BASLA["M14"]:                      # abartılı tiyatro
        a = ease(ramp(t, BASLA["L39"], BASLA["L39"] + 0.3))
        return st("gulumse", t, lk, "lina", bak=(0.2, 0), eller={"sol": (-95 - 135 * a, 250 - 270 * a), "sag": (95 + 135 * a, 250 - 270 * a)},
                  el_sol="acik", el_sag="acik")
    if BASLA["N44"] - 0.3 <= t < ACIL + 0.25:                 # kapı kolunu tutar, sonra çeker
        u = ease(ramp(t, ACIL, ACIL + 0.2))
        d = st("bos", t, lk, "lina", bak=(-0.8, 0), eller={"sol": (-215 + 120 * u, -150 + 400 * u), "sag": (95, 250)})
        return kol_onde(d, "lina_k")
    if ACIL + 0.6 <= t < BASLA["L40"]:                        # bardağı havada yakalar, tutar
        d = st("bos", t, lk, "lina", bak=(0.5, -0.2), eller={"sol": (-95, 250), "sag": LINA_YAKALA}, el_sag="acik")
        return kol_onde(d, "lina_k")
    if BASLA["L40"] <= t < DONGU:                             # bardağı uzatır
        d = st("bos", t, lk, "lina", bak=(0.3, 0.6), eller={"sol": (-95, 250), "sag": LINA_BARDAK})
        return kol_onde(d, "lina_k")
    if t < BASLA["L39"]:                                      # Mehmet'e fısıldar
        return st("bos", t, lk, "lina", bak=(0.8, 0), eller={"sol": (-95, 250), "sag": (95, 250)})
    return st("bos", t, lk, "lina", bak=(-0.4, 0.1), eller={"sol": (-95, 250), "sag": (95, 250)})


def mehmet_st(t):
    mk = _k(t, "M")
    if t < TERMAL_SON + 0.3:
        return st("bos", t, None, "m", bak=(-0.6, 0), eller={"sol": (-128, 380), "sag": (128, 380)})
    if BASLA["M14"] <= t < BASLA["N44"]:                      # parmağı dudağında, göz kırpar
        d = st("sinsi", t, mk, "m", bak=(-1.0, 0), kirp=int(t * 2) % 3 == 0,
               eller={"sol": (-128, 380), "sag": (25, -40)}, el_sag="yumruk")
        return kol_onde(d, "mehmet")
    return st("sinsi", t, mk, "m", bak=(-0.6, 0), eller={"sol": (-128, 380), "sag": (128, 380)})


# ---------------------------------------------------------------- çekim listesi
def cekim(t):
    if t < BASLA["L38"] - 0.05:
        return "KORIDOR"
    if t < TERMAL_SON:
        return "TERMAL"
    if t < BASLA["L39"] - 0.05:
        return "ODA"
    if ALTIN - 0.05 <= t < ALTIN + 0.9:
        return "TEPKI"
    if t < BASLA["M14"] - 0.05:
        return "LINA_Y"
    if t < BASLA["N44"] - 0.05:
        return "MEHMET_Y"
    if t < ACIL - 0.25:
        return "YAKIN"
    if t < DONGU:
        return "DUSUS"
    return "DONGU"


def _cekim_bas(t):
    ad = cekim(t); a = t
    while a > 0 and cekim(a - 0.02) == ad:
        a -= 0.02
    return a


def zoom(c, z, fx_=540, fy_=960):
    c.translate(fx_, fy_); c.scale(z, z); c.translate(-fx_, -fy_)


def kirmizi_goz(c, x, y, s, t):
    nab = 0.6 + 0.4 * math.sin(t * 9)
    for ex in (-42, 42):
        gx_, gy_ = x + ex * s, y - 165 * s
        g_ = cairo.RadialGradient(gx_, gy_, 2, gx_, gy_, 40 * s)
        g_.add_color_stop_rgba(0, 1, 0.2, 0.2, 0.75 * nab); g_.add_color_stop_rgba(1, 1, 0, 0, 0)
        c.set_source(g_); c.arc(gx_, gy_, 40 * s, 0, 2 * math.pi); c.fill()


def gozyasi(c, x, y, s, t, a=1.0):
    for ex in (-44, 44):
        for j in range(2):
            u = (t * 1.6 + j * 0.5 + (0.3 if ex > 0 else 0)) % 1.0
            yy = y - 150 * s + 130 * s * u
            c.save(); c.translate(x + ex * s + 4 * math.sin(u * 6) * s, yy); c.scale(s, s)
            c.move_to(0, -14); c.curve_to(9, 0, 9, 10, 0, 12); c.curve_to(-9, 10, -9, 0, 0, -14)
            c.set_source_rgba(0.55, 0.82, 1, 0.9 * a * (1 - u * 0.5)); c.fill_preserve(); kont(c, 2)
            c.restore()


def mendil(c, x, y, s=1.0, aci=0.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.move_to(-40, -10)
    for k in range(7):
        a = k / 6 * 2 * math.pi
        r = 46 + 10 * math.sin(k * 2.7)
        c.line_to(r * math.cos(a), r * 0.8 * math.sin(a))
    c.close_path(); dol(c, "#ffffff", 3)
    c.move_to(-14, -6); c.curve_to(-4, 8, 8, -10, 18, 6); c.set_source_rgba(0.75, 0.82, 0.9, 1); c.set_line_width(3); c.stroke()
    c.restore()


def kulak_buhar(c, x, y, s, u):
    """Kulaklardan fışkıran öfke buharı."""
    for yan in (-1, 1):
        for i in range(6):
            f = (u * 2.2 + i / 6) % 1
            bx = x + yan * (125 + 60 * f) * s
            by = y - (200 + 260 * f) * s
            r = (22 + 50 * f) * s
            elips(c, bx, by, r, r * 0.8); c.set_source_rgba(1, 1, 1, 0.8 * (1 - f)); c.fill()


def kumanda(c, x, y, s=1.0, aci=0.0, isik=0.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    yuv(c, -24, -78, 48, 156, 16); dol(c, "#262a33", 4)
    elips(c, 0, -56, 9, 9); c.set_source_rgba(0.95, 0.2, 0.2, 1); c.fill()
    for r in range(4):
        for k in range(3):
            elips(c, -12 + k * 12, -26 + r * 18, 4.5, 4.5); c.set_source_rgba(0.75, 0.78, 0.85, 1); c.fill()
    if isik > 0:                                                       # kızılötesi ışın
        elips(c, 0, -80, 9, 6); c.set_source_rgba(1, 0.3, 0.3, isik); c.fill()
    c.restore()


def ir_isin(c, x0, y0, x1, y1, a):
    if a <= 0:
        return
    for k in range(5):
        u = k / 4
        elips(c, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, 14 + 26 * u, 10 + 18 * u)
        c.set_source_rgba(1, 0.25, 0.3, a * 0.35 * (1 - 0.5 * u)); c.set_line_width(5); c.stroke()


def tv_cihaz(c, x, y, s, t, a_ekran=1.0):
    """Sehpa üstünde TV; ekranda Türk dizisi: iki siluet, yağmur, kalp kırığı."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-230, 150, 460, 150); dol(c, "#6b4126", 4)              # sehpa
    c.rectangle(-210, 170, 420, 20); c.set_source_rgba(0, 0, 0, 0.2); c.fill()
    c.rectangle(-30, 120, 60, 34); dol(c, "#1b1d22", 3)
    yuv(c, -260, -190, 520, 320, 18); dol(c, "#15171c", 5)
    c.rectangle(-238, -170, 476, 280); c.clip()
    g = cairo.LinearGradient(0, -170, 0, 110)
    g.add_color_stop_rgb(0, 0.32, 0.22, 0.45); g.add_color_stop_rgb(1, 0.85, 0.45, 0.55)
    c.rectangle(-238, -170, 476, 280); c.set_source(g); c.fill()
    for k in range(18):                                                  # yağmur
        xx = -238 + ((k * 53 + t * 260) % 476); yy = -170 + ((k * 97 + t * 700) % 280)
        c.move_to(xx, yy); c.line_to(xx - 6, yy + 22); c.set_source_rgba(1, 1, 1, 0.45); c.set_line_width(2); c.stroke()
    yak = 0.5 + 0.5 * math.sin(t * 1.3)
    for sx_, h_ in ((-70 - 18 * yak, 1), (70 + 18 * yak, 0)):           # birbirine uzanan iki siluet
        c.save(); c.translate(sx_, 40)
        elips(c, 0, -110, 26, 30); c.set_source_rgba(0.1, 0.05, 0.15, 0.95); c.fill()
        c.move_to(-36, 110); c.curve_to(-40, -40, 40, -40, 36, 110); c.fill()
        if h_:
            c.move_to(-10, 60); c.line_to(-8, 60); c.set_source_rgba(0, 0, 0, 0); c.stroke()
        c.restore()
    c.save(); c.translate(0, -70); c.scale(1.5, 1.5)                    # kırık kalp
    c.move_to(0, 12); c.curve_to(-30, -10, -16, -34, 0, -18); c.curve_to(16, -34, 30, -10, 0, 12)
    c.set_source_rgba(1, 0.3, 0.45, 0.9); c.fill()
    c.move_to(0, -18); c.line_to(-5, -6); c.line_to(5, 2); c.line_to(0, 12); c.set_source_rgba(0.3, 0.1, 0.2, 1); c.set_line_width(3); c.stroke()
    c.restore()
    c.rectangle(-238, -170, 476, 280); c.set_source_rgba(1, 1, 1, 0.08 * math.sin(t * 23) ** 2 + 0.03); c.fill()
    c.restore()


def tv_isik(c, x, y, t, a=1.0):
    """TV'nin titreyen ışığı yüzlerde."""
    f = 0.75 + 0.25 * math.sin(t * 17) * math.sin(t * 5.3)
    g = cairo.RadialGradient(x, y, 40, x, y, 1100)
    g.add_color_stop_rgba(0, 0.6, 0.5, 1, 0.38 * f * a); g.add_color_stop_rgba(1, 0.4, 0.3, 0.9, 0)
    c.set_source(g); c.paint()


def karanlik_salon(c, a):
    c.rectangle(-200, -200, 1500, 2400); c.set_source_rgba(0.05, 0.03, 0.12, a); c.fill()


def statik(c, t, kanal, etiket):
    """Kanal değişirken karlı ekran + yeşil kanal göstergesi."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 6, H // 6)
    a = np.ndarray((H // 6, W // 6, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    r = np.random.default_rng(int(t * 1000) % 99991)
    v = r.integers(0, 255, (H // 6, W // 6), dtype=np.uint8)
    a[..., 0] = v; a[..., 1] = v; a[..., 2] = v; a[..., 3] = 255
    s.mark_dirty()
    c.save(); c.scale(6, 6); c.set_source_surface(s, 0, 0); c.get_source().set_filter(cairo.FILTER_NEAREST); c.paint(); c.restore()
    y_ = (t * 2600) % H
    c.rectangle(0, y_, W, 90); c.set_source_rgba(1, 1, 1, 0.25); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1)
    for i, (tx, boy, yy) in enumerate((("CH %02d" % kanal, 110, 330), (etiket, 56, 410))):
        c.set_font_size(boy); e = c.text_extents(tx)
        c.move_to(1000 - e.x_advance, yy); c.text_path(tx)
        c.set_source_rgba(0, 0, 0, 0.7); c.set_line_width(10); c.stroke_preserve()
        c.set_source_rgb(0.3, 1, 0.35); c.fill()


def kanal_osd(c, t, t0, kanal, etiket):
    """Kanal açıldıktan sonra köşede kısa yeşil gösterge."""
    a = 1 - ramp(t, t0 + 0.8, t0 + 1.1)
    if a <= 0:
        return
    c.select_font_face("DejaVu Sans Mono", 0, 1)
    for tx, boy, yy in (("CH %02d" % kanal, 80, 330), (etiket, 44, 392)):
        c.set_font_size(boy); e = c.text_extents(tx)
        c.move_to(1000 - e.x_advance, yy); c.text_path(tx)
        c.set_source_rgba(0, 0, 0, 0.6 * a); c.set_line_width(8); c.stroke_preserve()
        c.set_source_rgba(0.3, 1, 0.35, a); c.fill()


def studyo(c, t):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.04, 0.12, 0.32); g.add_color_stop_rgb(1, 0.02, 0.05, 0.16)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(9):                                                   # ışık şeritleri
        x = -300 + k * 180 + (t * 60) % 180
        c.move_to(x, 0); c.line_to(x + 120, 0); c.line_to(x + 520, H); c.line_to(x + 400, H); c.close_path()
        c.set_source_rgba(0.3, 0.6, 1, 0.06); c.fill()
    c.save(); c.translate(540, 760)                                      # dönen dünya
    elips(c, 0, 0, 330, 330); c.set_source_rgba(0.2, 0.5, 1, 0.18); c.fill()
    for k in range(-3, 4):
        elips(c, 0, 0, 330 * abs(math.cos(t * 0.6 + k * 0.45)) + 1, 330); c.set_source_rgba(0.5, 0.8, 1, 0.18); c.set_line_width(3); c.stroke()
    for k in range(-2, 3):
        c.move_to(-330 * math.cos(math.asin(k / 3.2)), k * 103); c.line_to(330 * math.cos(math.asin(k / 3.2)), k * 103)
        c.set_source_rgba(0.5, 0.8, 1, 0.18); c.stroke()
    c.restore()


def haber_masa(c, t):
    c.move_to(80, 1420); c.line_to(1000, 1420); c.line_to(960, 1700); c.line_to(120, 1700); c.close_path()
    g = cairo.LinearGradient(0, 1420, 0, 1700); g.add_color_stop_rgb(0, 0.85, 0.9, 1); g.add_color_stop_rgb(1, 0.45, 0.55, 0.75)
    c.set_source(g); c.fill_preserve(); kont(c, 4)
    c.rectangle(80, 1420, 920, 28); c.set_source_rgba(0.1, 0.45, 1, 1); c.fill()
    yazi(c, "LİN-4 HABER", 540, 1600, 70, "#0b2a6b", 0)


def haber_ust(c, t, t0):
    p = ease(ramp(t, t0 + 0.1, t0 + 0.35))
    c.save(); c.translate(-700 * (1 - p), 0)
    yuv(c, 60, 400, 170, 64, 10); c.set_source_rgba(0.9, 0.1, 0.1, 1); c.fill()
    yazi(c, "● CANLI", 145, 446, 34, "#ffffff", 0)
    c.restore()
    q = ease(ramp(t, t0 + 0.25, t0 + 0.5))
    c.save(); c.translate(0, 300 * (1 - q))
    c.rectangle(0, 1240, W, 70); c.set_source_rgba(0.88, 0.07, 0.1, 0.97); c.fill()
    yazi(c, "SON DAKİKA", 40, 1290, 46, "#ffffff", 0, hiza=0)
    c.rectangle(0, 1310, W, 96); c.set_source_rgba(1, 1, 1, 0.97); c.fill()
    yazi(c, "KAYNANA DİZİDE AĞLADI", 40, 1376, 58, "#0b1a3a", 0, hiza=0)
    c.rectangle(0, 1406, W, 50); c.set_source_rgba(0.05, 0.1, 0.3, 0.95); c.fill()
    c.save(); c.rectangle(0, 1406, W, 50); c.clip()
    ak = "  ◆  GELİN ROBOT ÇIKTI  ◆  ÇAY DEMLENMEMİŞ  ◆  MEHMET YİNE ARADA KALDI  ◆  KUMANDA KAYIP"
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(30)
    c.move_to(W - (t - t0) * 380, 1442); c.show_text(ak); c.set_source_rgb(1, 1, 1)
    c.restore()
    c.restore()


def pip(c, t, x, y, w, h):
    """Haberin köşesinde ağlayan kaynana görüntüsü."""
    c.save()
    yuv(c, x - 8, y - 8, w + 16, h + 16, 12); c.set_source_rgba(1, 1, 1, 0.95); c.fill()
    c.rectangle(x, y, w, h); c.clip()
    c.translate(x, y); c.scale(w / 1080, w / 1080)
    mekan(c, "salon", 260)
    kisi(c, 540, 720, 1.6, "nazife", st("uzgun", t, None, "n", bak=(-0.6, 0.1),
                                          eller={"sol": (-128, 380), "sag": (128, 380)}), t)
    gozyasi(c, 540, 720, 1.6, t)
    c.restore()


def reklam_arka(c, t):
    g = cairo.RadialGradient(540, 900, 50, 540, 900, 1300)
    g.add_color_stop_rgb(0, 1, 0.97, 0.75); g.add_color_stop_rgb(0.5, 1, 0.75, 0.85); g.add_color_stop_rgb(1, 0.6, 0.75, 1)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(20):
        a = k * 2 * math.pi / 20 + t * 0.6
        c.move_to(540, 900); c.arc(540, 900, 2200, a, a + 0.12); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.22); c.fill()


def mendil_kutu(c, x, y, s, t):
    c.save(); c.translate(x, y); c.scale(s, s); c.rotate(0.06 * math.sin(t * 3))
    c.move_to(-150, -60); c.line_to(150, -60); c.line_to(170, 160); c.line_to(-170, 160); c.close_path()
    g = cairo.LinearGradient(-170, 0, 170, 0); g.add_color_stop_rgb(0, 0.2, 0.55, 1); g.add_color_stop_rgb(1, 0.55, 0.3, 1)
    c.set_source(g); c.fill_preserve(); kont(c, 5)
    for k in range(5):
        elips(c, -110 + k * 55, 120, 14, 14); c.set_source_rgba(1, 1, 1, 0.35); c.fill()
    yazi(c, "MENDİLİX", 0, 60, 58, "#ffffff", 6)
    u = (t * 2) % 1.0                                                    # kutudan fırlayan mendil
    c.move_to(-50, -60); c.curve_to(-60, -160 - 20 * u, 40, -200, 20, -110 - 40 * u)
    c.curve_to(60, -150, 70, -80, 50, -60); c.close_path(); dol(c, "#ffffff", 4)
    c.restore()


def yildiz_patlama(c, x, y, r, metin, t, renk="#ffe14a"):
    c.save(); c.translate(x, y); c.rotate(0.15 * math.sin(t * 6)); c.scale(1 + 0.06 * math.sin(t * 12), 1 + 0.06 * math.sin(t * 12))
    n = 14
    for k in range(2 * n + 1):
        a = k * math.pi / n
        rr = r if k % 2 == 0 else r * 0.72
        (c.move_to if k == 0 else c.line_to)(rr * math.cos(a), rr * math.sin(a))
    c.close_path(); dol(c, renk, 5)
    yazi(c, metin, 0, r * 0.2, r * 0.55, "#e8202a", 0)
    c.restore()


def parilti(c, t, n=10, seed=3):
    r = np.random.default_rng(seed)
    for k in range(n):
        x, y = r.uniform(80, 1000), r.uniform(350, 1450)
        p = (math.sin(t * 5 + k * 1.7) + 1) / 2
        c.save(); c.translate(x, y); c.scale(0.5 + p, 0.5 + p)
        c.move_to(0, -26); c.line_to(6, -6); c.line_to(26, 0); c.line_to(6, 6); c.line_to(0, 26); c.line_to(-6, 6); c.line_to(-26, 0); c.line_to(-6, -6)
        c.close_path(); c.set_source_rgba(1, 1, 1, 0.9 * p); c.fill(); c.restore()


def stadyum(c, t):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.02, 0.03, 0.1); g.add_color_stop_rgb(0.55, 0.08, 0.12, 0.25); g.add_color_stop_rgb(1, 0.1, 0.4, 0.15)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    r = np.random.default_rng(5)
    for k in range(420):                                                 # tribün kalabalığı + flaşlar
        x, y = r.uniform(0, W), r.uniform(560, 1250)
        sall = 6 * math.sin(t * 9 + k)
        elips(c, x, y + sall, 9, 11)
        col = (0.9, 0.15, 0.2) if k % 3 == 0 else ((1, 1, 1) if k % 3 == 1 else (0.3, 0.3, 0.4))
        c.set_source_rgba(*col, 0.7); c.fill()
        if (k * 7 + int(t * 20)) % 97 == 0:
            elips(c, x, y, 22, 22); c.set_source_rgba(1, 1, 1, 0.9); c.fill()
    for x in (130, 950):                                                 # projektörler
        g2 = cairo.RadialGradient(x, 420, 10, x, 420, 520)
        g2.add_color_stop_rgba(0, 1, 1, 0.9, 0.85); g2.add_color_stop_rgba(1, 1, 1, 0.9, 0)
        c.set_source(g2); c.paint()
    c.rectangle(0, 1250, W, 670); c.set_source_rgb(0.12, 0.55, 0.2); c.fill()
    for k in range(6):
        c.rectangle(0, 1250 + k * 120, W, 60); c.set_source_rgba(1, 1, 1, 0.05); c.fill()
    c.move_to(0, 1250); c.line_to(W, 1250); c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(6); c.stroke()


def skorbord(c, t):
    c.save(); c.translate(540, 450)
    yuv(c, -330, -50, 660, 100, 14); c.set_source_rgba(0.03, 0.05, 0.12, 0.92); c.fill()
    yuv(c, -330, -50, 130, 100, 14); c.set_source_rgba(0.9, 0.1, 0.1, 1); c.fill()
    yazi(c, "CANLI", -265, 14, 32, "#ffffff", 0)
    yazi(c, "KAYNANA  0 - 0  LİNA", 70, 16, 44, "#ffffff", 0)
    c.restore()


def mikrofon(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(0, 0); c.curve_to(-40, 10, -60, 40, -70, 70); c.set_source_rgba(0.1, 0.1, 0.1, 1); c.set_line_width(6); c.stroke()
    elips(c, -74, 76, 14, 12); dol(c, "#202020", 2)
    c.restore()


def kapi_cerceve(c, x, y, w, h):
    c.rectangle(x - 30, y - 30, w + 60, h + 30); dol(c, "#7a4a2a", 5)
    c.rectangle(x, y, w, h); c.set_source_rgba(0.95, 0.88, 0.75, 1); c.fill()
    c.rectangle(x + w - 40, y, 40, h); c.set_source_rgba(0.55, 0.32, 0.18, 1); c.fill()


def ucan_kumanda(c, x0, y0, x1, y1, u, donus=8):
    x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u - 220 * math.sin(math.pi * u)
    for k in range(1, 5):
        uu = max(0, u - k * 0.035)
        xx = x0 + (x1 - x0) * uu; yy = y0 + (y1 - y0) * uu - 220 * math.sin(math.pi * uu)
        c.move_to(xx, yy); c.line_to(x, y)
    c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(10); c.set_line_cap(1); c.stroke()
    kumanda(c, x, y, 1.3, donus * u * math.pi)


def sislik(c, x, y, s, p):
    if p <= 0:
        return
    elips(c, x, y, 34 * s * p, 26 * s * p); dol(c, "#ff8f8f", 3)
    elips(c, x - 8 * s, y - 8 * s, 10 * s * p, 7 * s * p); c.set_source_rgba(1, 1, 1, 0.6); c.fill()


def gol_yazi(c, t, t0):
    p = ramp(t, t0, t0 + 0.18)
    if p <= 0:
        return
    s = 0.4 + 0.75 * ease(p) + 0.04 * math.sin(t * 30)
    c.save(); c.translate(540, 560); c.rotate(-0.08); c.scale(s, s)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(190)
    tx = "GOOOL!"; e = c.text_extents(tx)
    c.move_to(-e.x_advance / 2, 60); c.text_path(tx)
    c.set_source_rgba(0, 0, 0, 0.8); c.set_line_width(26); c.stroke_preserve()
    g = cairo.LinearGradient(0, -90, 0, 60); g.add_color_stop_rgb(0, 1, 0.95, 0.3); g.add_color_stop_rgb(1, 1, 0.5, 0.1)
    c.set_source(g); c.fill()
    c.restore()
    r = np.random.default_rng(11)                                       # konfeti
    u = t - t0
    for k in range(60):
        x = r.uniform(0, W); vy = r.uniform(500, 900); y = -50 + vy * u
        if y > H:
            continue
        c.save(); c.translate(x + 40 * math.sin(u * 4 + k), y); c.rotate(u * 6 + k)
        c.rectangle(-10, -5, 20, 10)
        c.set_source_rgb(*[(1, 0.2, 0.2), (1, 0.9, 0.2), (0.2, 0.6, 1), (0.3, 0.9, 0.4)][k % 4]); c.fill()
        c.restore()


def ciz(c, ad, x, y, s, d, t, rot=0.0, sx=1.0, sy=1.0, dy=0.0, golge=True, bardak_el=None):
    """Karakteri ayak noktası etrafında döndürüp ezerek çiz (squash & stretch)."""
    ay = y + 520 * s
    if golge:
        elips(c, x, ay + 10, 150 * s * sx, 22 * s); c.set_source_rgba(0, 0, 0, 0.22 * max(0.3, 1 - abs(dy) / 120)); c.fill()
    c.save(); c.translate(x, ay + dy); c.rotate(rot); c.scale(sx, sy); c.translate(-x, -ay)
    kisi(c, x, y, s, ad, d, t)
    if bardak_el is not None:
        bx, by = el_konum(x, y, s, bardak_el)
        bardak(c, bx + 34, by - 20, 1.1 / max(0.5, s / 1.35) * (s / 1.35), 0.0)
    c.restore()


def bardak(c, x, y, s=1.0, aci=0.0):
    """Şeffaf su bardağı (ağzı +x yönüne bakar)."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.move_to(-36, -26); c.line_to(36, -32); c.line_to(36, 32); c.line_to(-36, 26); c.close_path()
    c.set_source_rgba(0.82, 0.93, 1, 0.42); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(4); c.stroke()
    elips(c, 36, 0, 8, 32); c.set_source_rgba(1, 1, 1, 0.75); c.set_line_width(3); c.stroke()
    c.move_to(-26, -14); c.line_to(26, -19); c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(5); c.stroke()
    c.restore()


def termal(c, t):
    """Lina'nın termal görüşü: kapının arkasında turuncu kaynana."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.03, 0.04, 0.2); c.fill()
    g = cairo.RadialGradient(540, 1000, 50, 540, 1000, 1000)
    g.add_color_stop_rgba(0, 0.1, 0.1, 0.5, 0.6); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.paint()
    nx, ny, ns = 560, 1180, 1.45
    c.push_group()
    ciz(c, "nazife", nx, ny, ns, nazife_st(t), t, rot=0.08 + 0.02 * math.sin(t * 4), golge=False)
    maske = c.pop_group()
    sc = cairo.LinearGradient(0, ny - 420 * ns, 0, ny + 500 * ns)
    sc.add_color_stop_rgb(0, 1, 0.95, 0.35); sc.add_color_stop_rgb(0.35, 1, 0.45, 0.08)
    sc.add_color_stop_rgb(0.75, 0.85, 0.1, 0.25); sc.add_color_stop_rgb(1, 0.4, 0.05, 0.45)
    c.set_source(sc); c.mask(maske)
    bx, by = el_konum(nx, ny, ns, BARDAK_EL)
    elips(c, bx + 20, by - 30, 50, 34); c.set_source_rgba(0.2, 0.6, 1, 0.9); c.fill()           # soğuk bardak
    c.rectangle(290, 300, 540, 1300); c.set_source_rgba(0.35, 0.9, 1, 0.85); c.set_line_width(6); c.stroke()  # kapı çizgisi
    elips(c, 780, 950, 14, 14); c.set_source_rgba(0.35, 0.9, 1, 0.85); c.stroke()
    for y in range(0, H, 6):
        c.rectangle(0, y, W, 2); c.set_source_rgba(1, 1, 1, 0.04); c.fill()
    hx_, hy_ = nx, ny - 250 * ns                                              # hedef halkası
    p = ease(ramp(t, BASLA["L38"] + 0.2, BASLA["L38"] + 0.6))
    r = 260 - 120 * p
    c.arc(hx_, hy_, r, 0, 2 * math.pi); c.set_source_rgba(1, 0.2, 0.2, 0.9); c.set_line_width(6); c.stroke()
    for a in range(4):
        aa = a * math.pi / 2
        c.move_to(hx_ + math.cos(aa) * (r - 30), hy_ + math.sin(aa) * (r - 30)); c.line_to(hx_ + math.cos(aa) * (r + 40), hy_ + math.sin(aa) * (r + 40))
        c.stroke()
    if p >= 1 and int(t * 4) % 2 == 0:
        yuv(c, hx_ + 120, hy_ - 210, 250, 80, 16); c.set_source_rgba(1, 0.15, 0.15, 0.9); c.fill()
        yazi(c, "36,5°C", hx_ + 245, hy_ - 152, 50, "#ffffff", 0)
    yazi(c, "● TERMAL GÖRÜŞ", 540, 480, 44, "#ff5a5a", 0)


KAPI_Z, KAPI_FX = 1.28, 480                       # kanca ve döngü sonu aynı kadraj


def kor_yakin(c, t, ac=0.0, dus=0.0, kirmizi=1.0):
    """Koridordan yakın plan: kaynana bardakla kapıyı dinler. Kanca ilk karesi = videonun son karesi."""
    mekan(c, "koridor", 260)
    zoom(c, 1.22, 680, 900)
    x, y, w, h = KAPI
    x -= 260                                                     # mekan 260 sola kaydırılı
    if ac > 0:                                                   # kapı içeri açılır: odanın ışığı
        c.rectangle(x, y, w, h); c.set_source_rgb(*hx("#f3e3bf")[:3]); c.fill()
        c.rectangle(x, y + h - 120, w, 120); c.set_source_rgb(*hx("#9b2335")[:3]); c.fill()
        kapi_panel(c, x, y, w, h, ac)
    if kirmizi > 0 and ac <= 0:                                  # kapının altından Lina'nın kırmızı ışığı
        g = cairo.LinearGradient(0, y + h, 0, y + h + 90)
        a_ = kirmizi * (0.75 + 0.25 * math.sin(t * 8))
        g.add_color_stop_rgba(0, 1, 0.1, 0.1, 0.8 * a_); g.add_color_stop_rgba(1, 1, 0.1, 0.1, 0)
        c.move_to(x - 30, y + h); c.line_to(x + w + 30, y + h); c.line_to(x + w + 120, y + h + 90); c.line_to(x - 120, y + h + 90)
        c.close_path(); c.set_source(g); c.fill()
        c.rectangle(x, y + h - 8, w, 10); c.set_source_rgba(1, 0.15, 0.1, 0.9 * a_); c.fill()
    nx, ny, ns = 470, 1220, 1.35
    if dus <= 0:
        d = st("sinsi", t, None, "n", bak=(0.95, -0.05), kizar=0.35, bas_aci=-9,
               eller={"sol": (-110, 200), "sag": BARDAK_EL}, el_sol="acik", el_sag="yumruk")
        d = kol_onde(d, "nazife")
        ciz(c, "nazife", nx, ny, ns, d, t, rot=0.09 + 0.012 * math.sin(t * 5), sy=0.97, bardak_el=d["eller"]["sag"])
    else:                                                        # kapı açılır: içeri kapaklanır, uzaklaşır
        w_ = t * 40
        d = st("panik", t, None, "n", bak=(-0.6, -0.3), oval=True, agiz=0.95,
               eller={"sol": (-150 + 70 * math.cos(w_), -80 + 90 * math.sin(w_)), "sag": (150 - 70 * math.cos(w_ + 1), -80 + 90 * math.sin(w_ + 1))},
               el_sol="acik", el_sag="acik")
        d = kol_onde(d, "nazife")
        k = dus * dus
        ciz(c, "nazife", nx + 300 * k, ny - 120 * k, ns * (1 - 0.35 * k), d, t, rot=0.09 + 0.95 * k, golge=False)
        bx, by = el_konum(nx, ny, ns, BARDAK_EL)
        bardak(c, bx + 120 * dus, by - 520 * math.sin(math.pi * min(1, dus * 1.3)) + 200 * dus, 1.2, 9 * dus)


def son_oda(c, t):
    """Döngü sonu: oda, kapı kapalı. Mehmet çıkar, kapıdan 'tık' gelir, Lina kola uzanır = kancanın ilk karesi."""
    mekan(c, "salon", 300)
    zoom(c, KAPI_Z, KAPI_FX, 1250)
    dx, dy, dw, dh = 150, 420, 360, 1140
    c.rectangle(dx - 30, dy - 30, dw + 60, dh + 30); dol(c, "#5a361d", 5)
    titre = 6 * math.sin(t * 70) * (1 - ramp(t, TIK_T, TIK_T + 0.25)) * (t >= TIK_T)
    c.save(); c.translate(titre, 0); kapi_panel(c, dx, dy, dw, dh, 0); c.restore()
    lx, ly, ls = 720, 1080, 1.1
    if t < DONGU + 0.5:                                          # Mehmet gülerek sağdan çıkar
        mx = 990 + 400 * ease(ramp(t, DONGU, DONGU + 0.5))
        dm = st("gulumse", t, None, "m", bak=(0.6, 0), kirp=True, agiz=0.5, eller={"sol": (-128, 380), "sag": (128, 380)})
        ciz(c, "mehmet", mx, 1150, 1.2, dm, t)
    u = ease(ramp(t, TOPLAM - 0.45, TOPLAM - 0.05))              # kola uzanır
    don = ease(ramp(t, TIK_T + 0.05, TIK_T + 0.3))
    d = st("bos", t, None, "lina", bak=(0.3 - 1.1 * don, 0), eller={"sol": (-95 + (-120) * u, 250 + (-400) * u), "sag": (95, 250)})
    d = kol_onde(d, "lina_k")
    ciz(c, "lina_k", lx, ly, ls, d, t)
    if t >= TIK_T + 0.05:
        kirmizi_goz(c, lx, ly, ls, t)
    if TIK_T <= t < TIK_T + 0.6:
        yazi(c, "TIK!", dx + dw * 0.5, dy + 640, 80, "#ffffff", 8, 1 - ramp(t, TIK_T + 0.3, TIK_T + 0.6))


def c_sahne(c, t):
    ad = cekim(t)
    t0 = _cekim_bas(t)
    yav = t - t0
    if ad == "DONGU":
        kor_yakin(c, t, kirmizi=ease(ramp(t, DONGU + 0.4, DONGU + 0.7)))
        return
    if ad in ("KORIDOR", "DONGU"):                                 # koridor: kaynana bardakla kapıyı dinler
        mekan(c, "koridor", 260)
        zoom(c, 1.05 + 0.04 * yav, 520, 1000)
        ny, ns = 1220, 1.35
        d = nazife_st(t)
        if ad == "KORIDOR" and t < CAM - 0.3:                     # 4 parmak ucu adımı
            u = ramp(t, 0.0, CAM - 0.3) * 4
            i, f = int(min(u, 3.999)), u - int(min(u, 3.999))
            nx = -180 + 720 * (i + ease(f)) / 4
            kalk = math.sin(math.pi * f)
            d["bak"] = (0.9 if i % 2 == 0 else -0.6, -0.1)       # sağa sola bakınır
            ciz(c, "nazife", nx, ny, ns, d, t, rot=0.05 + 0.04 * kalk, sx=1 - 0.03 * kalk, sy=1 + 0.05 * kalk - 0.06 * (1 - kalk),
                dy=-45 * kalk, bardak_el=d["eller"]["sag"])
        else:                                                     # kapıya yaslanır
            v = ease(ramp(t, CAM - 0.3, CAM)) if ad == "KORIDOR" else ease(ramp(t, DONGU + 0.2, DONGU + 0.5))
            nx = 540 if ad == "DONGU" else -180 + 720
            ciz(c, "nazife", nx, ny, ns, d, t, rot=0.09 * v + 0.012 * math.sin(t * 5), sy=1 - 0.03 * v,
                bardak_el=d["eller"]["sag"])
        if ad == "DONGU":
            sars(c, t, DONGU, 0.3, 14)
    elif ad == "TEPKI":                                            # "altın bilezik" duyulur: gözlük fırlar, gözler altın
        u = t - (ALTIN - 0.05)
        mekan(c, "koridor", 260)
        zoom(c, 1.85 + 0.25 * ease(min(1, u / 0.2)), 600, 860)
        nx, ny, ns = 540, 1220, 1.35
        d = st("saskin", t, None, "n", oval=True, agiz=0.85, bak=(0, -0.2), bas_aci=0, kizar=0.8,
               eller={"sol": (-110, 200), "sag": (130, 120) if u > 0.25 else BARDAK_EL}, el_sol="acik", el_sag="acik")
        d = kol_onde(d, "nazife")
        K = M.KARAKTER["nazife"]; eski = K.get("gozluk"); K["gozluk"] = False
        c.save(); c.translate(nx, ny + 520 * ns); c.rotate(0.06); c.translate(-nx, -ny - 520 * ns)
        kisi(c, nx, ny, ns, "nazife", d, t)
        gx, gy = nx, ny - 165 * ns
        p_ = 1 + 0.15 * math.sin(u * 30)
        for sx in (-1, 1):                                          # altın halka gözler
            elips(c, gx + sx * 42 * ns, gy, 34 * ns * p_, 30 * ns * p_); c.set_source_rgba(1, 0.78, 0.12, 1); c.set_line_width(14); c.stroke()
            elips(c, gx + sx * 42 * ns, gy, 14 * ns, 12 * ns); c.set_source_rgba(1, 0.95, 0.5, 1); c.fill()
        c.restore()
        K["gozluk"] = eski
        v = min(1, u / 0.6)                                         # gözlük havaya fırlar
        c.save(); c.translate(gx + 520 * v, gy - 800 * v + 250 * v * v); c.rotate(5 * v); c.scale(ns, ns)
        for sx in (-1, 1):
            elips(c, sx * 42, 0, 34, 28); c.set_source_rgba(0.8, 0.9, 1, 0.3); c.fill_preserve(); c.set_source_rgb(0.15, 0.1, 0.1); c.set_line_width(5); c.stroke()
        c.move_to(-8, -3); c.line_to(8, -3); c.stroke()
        c.restore()
        w_ = ramp(u, 0.25, 0.6)                                     # bardak kayar, kapıya çarpar
        bx, by = el_konum(nx, ny, ns, BARDAK_EL)
        bardak(c, bx + 40 + 120 * w_, by - 20 + 380 * w_ * w_, 1.1, 2.5 * w_)
        if 0.55 < u < 0.85:
            yazi(c, "TAK!", bx - 40, by + 330, 90, "#ffe14a", 12)
        for i in range(8):                                          # altın parıltılar
            a_ = i * math.pi / 4 + u * 2
            r_ = 150 + 260 * min(1, u / 0.4)
            yildiz_patlama(c, gx + math.cos(a_) * r_, gy + math.sin(a_) * r_ * 0.7, 26, "", t) if False else None
            elips(c, gx + math.cos(a_) * r_, gy + math.sin(a_) * r_ * 0.7, 10, 10); c.set_source_rgba(1, 0.85, 0.2, 1 - min(1, u / 0.9)); c.fill()
    elif ad == "TERMAL":
        termal(c, t)
    elif ad in ("ODA", "LINA_Y", "MEHMET_Y"):                      # oda: Lina ve Mehmet
        mekan(c, "salon", 300)
        z, fx_ = {"ODA": (1.04 + 0.03 * yav, 600), "LINA_Y": (1.3 + 0.05 * yav, 470),
                  "MEHMET_Y": (1.22 + 0.05 * yav, 620)}[ad]
        z += 0.12 * (1 - ease(ramp(t, ALTIN, ALTIN + 0.3))) * (t >= ALTIN) * (ad == "LINA_Y")     # "altın" vuruşu
        zoom(c, z, fx_, 900)
        kapi_cerceve(c, 40, 380, 300, 980); kapi_panel(c, 40, 380, 300, 980)
        if ad == "LINA_Y":                                          # spot ışığı
            q = ease(ramp(t, BASLA["L39"], BASLA["L39"] + 0.3))
            g = cairo.LinearGradient(520, 0, 520, 1700)
            g.add_color_stop_rgba(0, 1, 0.97, 0.8, 0.55 * q); g.add_color_stop_rgba(1, 1, 0.97, 0.8, 0.05 * q)
            c.move_to(430, 0); c.line_to(610, 0); c.line_to(820, 1750); c.line_to(220, 1750); c.close_path(); c.set_source(g); c.fill()
        egil = ease(ramp(t, BASLA["L38"], BASLA["L38"] + 0.4)) * (1 - ease(ramp(t, BASLA["L39"] - 0.2, BASLA["L39"])))
        mm = -0.08 * egil
        if ad == "MEHMET_Y":
            mm = -0.07 * ease(ramp(t, BASLA["M14"], BASLA["M14"] + 0.3))
        ciz(c, "mehmet", 840, 1150, 1.3, mehmet_st(t), t, rot=mm)
        hop = abs(math.sin(math.pi * ramp(t, BASLA["L39"], BASLA["L39"] + 0.35))) if ad == "LINA_Y" else 0
        ciz(c, "lina_k", 520, 1120, 1.3, lina_st(t), t, rot=0.05 * egil, dy=-50 * hop, sy=1 + 0.04 * hop)
        c.save(); c.translate(0, -50 * hop); kirmizi_goz(c, 520, 1120, 1.3, t); c.restore()
        if ad == "LINA_Y" and t >= ALTIN:                          # altın bilezik ışıltısı
            q = ease(ramp(t, ALTIN, ALTIN + 0.25))
            for i in range(3):
                a_ = t * 2 + i * 2.1
                cx, cy = 520 + 330 * math.cos(a_), 700 + 120 * math.sin(a_)
                elips(c, cx, cy, 46 * q, 30 * q); c.set_source_rgba(1, 0.78, 0.15, q); c.set_line_width(12); c.stroke()
    elif ad == "YAKIN":                                            # kaynananın yüzü kapıya yapışık
        mekan(c, "koridor", 260)
        zoom(c, 1.75 + 0.06 * yav, 640, 880)
        nx, ny, ns = 540, 1220, 1.35
        v = ease(ramp(t, BASLA["N44"] - 0.05, BASLA["N44"] + 0.35))
        ezil = 0.04 * abs(math.sin(t * 9)) * v                        # heyecandan kapıya sürtünür
        d = nazife_st(t)
        ovus = t >= BASLA["N44"] - 0.05
        ciz(c, "nazife", nx, ny, ns, d, t, rot=(0.02 if ovus else 0.09) + 0.02 * math.sin(t * 6), sx=1 - 0.02 * v - ezil * (not ovus),
            sy=1 + 0.02 * v, dy=-14 * abs(math.sin(t * 11)) * ovus, bardak_el=None if ovus else d["eller"]["sag"])
        if ovus:                                                    # bardak kapının dibinde, el ovuşturmadan kıvılcım
            bardak(c, nx + 330, ny + 300, 1.1, 1.4)
            for i in range(4):
                a_ = t * 9 + i * 1.6
                ex, ey = el_konum(nx, ny, ns, (0, -35))
                yazi(c, "✦", ex + 90 * math.cos(a_), ey - 40 + 60 * math.sin(a_), 40, "#ffd23f", 4, 0.8)
    elif ad == "DUSUS":                                            # kapı açılır, kaynana içeri yuvarlanır
        mekan(c, "salon", 300)
        q = ease(ramp(t, BASLA["L40"] - 0.2, BASLA["L40"] + 0.3))
        yok = BASLA["L40"] - 0.05 <= t < BARDAKK - 0.05             # "Bilezik yok": kaynananın yüzüne vurur
        if yok:
            zz = 1.7 + 0.08 * (t - BASLA["L40"])
            c.translate(540, 1050); c.scale(zz, zz); c.translate(-905, -1500)
        else:
            ac_ = ease(ramp(t, ACIL + 0.55, ACIL + 1.1))
            zoom(c, KAPI_Z + (1.0 + 0.04 * min(1, (t - ACIL + 0.25) / 2) - KAPI_Z) * ac_ + 0.15 * q,
                 KAPI_FX + (560 - KAPI_FX) * ac_ + 160 * q, 1300 - 50 * (1 - ac_))
        dx, dy, dw, dh = 150, 420, 360, 1140
        c.rectangle(dx - 30, dy - 30, dw + 60, dh + 30); dol(c, "#5a361d", 5)
        c.rectangle(dx, dy, dw, dh); c.set_source_rgb(*hx("#e2d1ad")[:3]); c.fill()          # koridor görünür
        for xx in range(dx, dx + dw, 70):
            c.rectangle(xx, dy, 26, dh); c.set_source_rgba(1, 1, 1, 0.15); c.fill()
        ac = ease(ramp(t, ACIL, ACIL + 0.18))
        u = ramp(t, ACIL + 0.05, ACIL + 0.5) ** 2                  # yerçekimiyle devrilme
        nx, ns = dx + dw * 0.5, 0.82
        ay = 1560; ny = ay - 520 * ns
        lx, ly, ls = 720, 1080, 1.1
        dn = nazife_st(t)
        if ACIL <= t < ACIL + 0.5:                                 # kollarını savurur
            w_ = (t - ACIL) * 40
            dn["eller"] = {"sol": (-150 + 70 * math.cos(w_), -80 + 90 * math.sin(w_)), "sag": (150 - 70 * math.cos(w_ + 1), -80 + 90 * math.sin(w_ + 1))}
            dn["el_sol"] = dn["el_sag"] = "acik"; dn["ifade"] = "panik"; dn["oval"] = True; dn["agiz"] = 0.9
            dn = kol_onde(dn, "nazife")
        carp = ramp(t, ACIL + 0.5, ACIL + 0.75)                    # yere çarpınca ezilip seker
        sq = 1 - 0.14 * math.sin(math.pi * carp) if 0 < carp < 1 else 1
        sek = -40 * math.sin(math.pi * ramp(t, ACIL + 0.55, ACIL + 0.75))
        kayma = 60 * ease(ramp(t, ACIL, ACIL + 0.5))
        if t < ACIL + 0.3:                                         # devrilmeden önce kapının içinde (kasanın dışı görünmez)
            if t >= ACIL:
                c.save(); c.rectangle(dx, dy, dw, dh); c.clip()
                ciz(c, "nazife", nx + kayma, ny, ns, dn, t, rot=1.42 * u, golge=False)
                c.restore()
            kapi_panel(c, dx, dy, dw, dh, ac)
        else:
            kapi_panel(c, dx, dy, dw, dh, ac)
        if t >= BASLA["N45"] - 0.2:                                # Mehmet gülerek gelir
            mx = 1250 - 260 * ease(ramp(t, BASLA["N45"] - 0.2, BASLA["N45"] + 0.3))
            dm = st("gulumse", t, None, "m", bak=(-0.6, 0.4), kirp=True, agiz=0.6 + 0.3 * abs(math.sin(t * 14)),
                    eller={"sol": (-60, 300), "sag": (60, 300)}, el_sol="yumruk", el_sag="yumruk")
            ciz(c, "mehmet", mx, 1150, 1.2, dm, t, rot=-0.06 + 0.04 * math.sin(t * 16), dy=-12 * abs(math.sin(t * 14)))
        ciz(c, "lina_k", lx, ly, ls, lina_st(t), t)
        kirmizi_goz(c, lx, ly, ls, t)
        if t >= ACIL + 0.3:                                        # Lina'nın önüne yığılır
            ciz(c, "nazife", nx + kayma, ny, ns, dn, t, rot=1.42 * u, sy=sq, dy=sek * (u >= 1), golge=False)
        yk = el_konum(lx, ly, ls, LINA_YAKALA)
        if ACIL + 0.05 <= t < ACIL + 0.85:                         # bardak havada dönerek uçar
            v = ramp(t, ACIL + 0.05, ACIL + 0.85)
            x0, y0 = nx + 120, ny + 60
            bardak(c, x0 + (yk[0] - x0) * v, y0 + (yk[1] - y0) * v - 520 * math.sin(math.pi * v), 1.0, 14 * v)
        elif t >= ACIL + 0.85:                                     # Lina tek eliyle yakaladı / uzatır
            el = LINA_BARDAK if t >= BARDAKK - 0.1 else LINA_YAKALA
            ex, ey = el_konum(lx, ly, ls, el)
            bardak(c, ex - 20, ey + 10, 1.1, math.pi * 0.85 if el is LINA_BARDAK else -0.3)
            if t < ACIL + 1.0:
                yildizlar(c, ex, ey, t, 1.0, r=60)
        if ACIL + 0.5 <= t < BASLA["L40"]:
            sis(c, nx + 330, ay - 40, 230, 0.9 * (1 - ramp(t, ACIL + 0.5, ACIL + 1.1)))
            yildizlar(c, nx + 480, ay - 120, t, 1 - ramp(t, BASLA["N45"] + 0.4, BASLA["N45"] + 0.9), r=100)
        sars(c, t, ACIL + 0.5, 0.35, 18)
        if yok:                                                    # şok çizgileri
            c.save(); c.identity_matrix()
            for i in range(14):
                a_ = i * math.pi / 7 + 0.2
                r0 = 620 + 40 * math.sin(t * 30 + i)
                c.move_to(540 + r0 * math.cos(a_), 1100 + r0 * math.sin(a_)); c.line_to(540 + 900 * math.cos(a_), 1100 + 900 * math.sin(a_))
            c.set_source_rgba(1, 1, 1, 0.55); c.set_line_width(10); c.stroke()
            c.restore()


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
    yazi(c, "Kaynana yine kapıda...", 540, 520, 48, "#ffe14d", 10, p)
    c.save(); c.translate(540, 640); c.scale(pop, pop)
    yuv(c, -290, -60, 580, 120, 60)
    c.set_source_rgba(*hx("#1fbf4a" if tik else "#e8202a", 0.96 * p)); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, p); c.set_line_width(6); c.stroke()
    yazi(c, "TAKİP EDİLDİ ✓" if tik else "+ TAKİP ET", 0, 20, 58, "#ffffff", 0, p)
    c.restore()
    q = ease(ramp(t, t0 + 0.2, bas))
    dy = 18 * math.sin(math.pi * ramp(t, bas - 0.08, bas + 0.12))
    fx_, fy_ = 860 - 280 * q, 820 - 150 * q + dy
    c.save(); c.translate(fx_, fy_)
    elips(c, 0, 0, 30, 40); c.set_source_rgba(1, 0.86, 0.75, p); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.6 * p); c.set_line_width(4); c.stroke()
    c.restore()
    if tik:
        r = 60 + 260 * ramp(t, bas, bas + 0.35)
        elips(c, 540, 640, r * 1.6, r * 0.5); c.set_source_rgba(1, 1, 1, 0.6 * (1 - ramp(t, bas, bas + 0.35))); c.set_line_width(6); c.stroke()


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
        yazi(c, "BÖLÜM 10 · KAPI ARKASI", 0, 14, 40, "#ffffff", 0, q)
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
    ad = cekim(t)
    if not hook and t >= 0.1 and cekim(t - 0.1) != ad:               # çekim geçişi: savrulma
        import cv2
        t0 = _cekim_bas(t); p = min(1, (t - t0) / 0.1)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        w_ = int(100 * (1 - p) ** 1.5) * 2 + 1
        b = cv2.blur(a, (w_, 1))
        b = np.roll(b, int((1 if int(t0 * 10) % 2 else -1) * 120 * (1 - p) ** 2), axis=1)
        a[:] = b; s.mark_dirty()
        c = cairo.Context(s)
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


def miks(yol):
    m = Miks2(TOPLAM + 1.0)
    sfx = lambda x, t0, g=1.0, pan=0.0: m.put(m.sfx, x, t0, g, pan)  # noqa: E731
    muz = lambda x, t0, g=1.0: m.put(m.muz, x, t0, g)  # noqa: E731
    L = _uc
    # koridor: parmak uçları, sinsi müzik, bardak kapıya
    muz(kes(dongu("sinsi_muzik", BASLA["L38"] + 0.3), BASLA["L38"] + 0.3, 0.3), 0.0, 0.5)
    for i in range(3):
        sfx(fx("parmak_uc"), 0.05 + 0.33 * i, 0.45, -0.3)
    sfx(fx("bardak_tak"), CAM - 0.05, 0.6, 0.2)
    # termal tarama
    sfx(fx("hud_tarama"), BASLA["L38"] - 0.05, 0.45)
    sfx(fx("alarm_robot"), BASLA["L38"] + 0.6, 0.18)
    sfx(fx("korku_sting"), TERMAL_SON - 0.05, 0.35)
    sfx(fx("gulme_kisa"), TERMAL_SON + 0.6, 0.35)
    sfx(fx("kasa_ching"), BASLA["N44"] + 0.05, 0.45)
    sfx(fx("crash_zoom"), BASLA["L40"] - 0.08, 0.5)
    sfx(fx("korku_sting"), BASLA["L40"] - 0.02, 0.3)
    sfx(fx("kart_gecis"), BARDAKK - 0.08, 0.3)
    # takip çağrıları
    sfx(fx("kart_gecis"), TAKIP, 0.35)
    sfx(fx("takip_bip"), TAKIP + 0.75, 0.55)
    sfx(fx("yay_boing"), DONGU + 0.15, 0.35)
    sfx(fx("dugme_klik"), DONGU + 0.8, 0.7)
    sfx(fx("takip_bip"), DONGU + 0.82, 0.6)
    # tuzak
    sfx(fx("altin_ting"), ALTIN, 0.5)
    sfx(fx("bilezik_sikirti"), ALTIN + 0.3, 0.45)
    sfx(fx("goz_firla"), ALTIN - 0.03, 0.6)
    sfx(fx("gozluk_ucus"), ALTIN + 0.02, 0.55)
    sfx(fx("bardak_tak"), ALTIN + 0.55, 0.8)
    sfx(fx("seyirci_ooo"), L("L39") - 0.1, 0.35)
    sfx(fx("goz_kirp"), BASLA["M14"] + 0.5, 0.5)
    sfx(fx("seyirci_kahkaha2"), L("M14") - 0.1, 0.35)
    # kaynana: bilezik hayali
    sfx(fx("kalp_cirpinti"), BASLA["N44"], 0.35)
    sfx(fx("yuzuk_parilti"), BASLA["N44"] + 0.2, 0.4)
    # kapı açılır, kaynana düşer
    sfx(fx("kayma"), ACIL - 0.02, 0.6)
    sfx(fx("crash_zoom"), ACIL, 0.35)
    sfx(fx("seyirci_gasp"), ACIL + 0.05, 0.5)
    sfx(fx("kanepe_cokus"), ACIL + 0.48, 0.75)
    sfx(bas_vurus(60, 0.7), ACIL + 0.5, 0.5)
    sfx(fx("bardak_devril"), ACIL + 0.55, 0.5, -0.3)
    sfx(fx("gulme_buyuk"), ACIL + 0.6, 0.5)
    sfx(fx("rimshot"), L("N45") + 0.02, 0.35)
    # son espri
    sfx(fx("robot_servo"), BASLA["L40"] - 0.15, 0.4)
    sfx(fx("seyirci_kahkaha2"), L("L40") + 0.05, 0.55)
    sfx(fx("seyirci_alkis"), L("L40") + 0.3, 0.35)
    # döngü: kapı çarpar, kaynana yine dinler
    sfx(fx("bardak_tak"), TIK_T, 0.85, -0.3)
    sfx(fx("goz_kirp"), TIK_T + 0.1, 0.4)
    muz(kes(dongu("sinsi_muzik", TOPLAM - DONGU + 0.5), TOPLAM - DONGU + 0.5, 0.2), DONGU + 0.2, 0.45)
    # müzik
    muz(kes(dongu("muzik_sitcom", ACIL - BASLA["L38"] - 0.3), ACIL - BASLA["L38"] - 0.3, 0.3), BASLA["L38"] + 0.3, 0.22)
    for k, t0 in BASLA.items():
        m.ses(vox(k), t0, 1.0)
    m.yaz(yol)


GUM_Y = 440
GUM_KEL = [("KAYNANAN", 0, "#ffffff"), ("DA", 0, "#ffffff"), ("KAPI", 1, "#ffffff"), ("DİNLİYOR", 1, "#ffffff"), ("MU?", 2, "#ffffff")]
GUM_T = [0.06 + 0.1 * i for i in range(len(GUM_KEL))]
GUM_BIT = -1.0
H_T0 = ACIL - 0.03                                   # soğuk açılış = videonun son karesinin devamı: bayılma
H_SON = BASLA["N45"] + _sure0("N45") + 0.15
KK = 0.9                                             # kanca 1. kısım: koridorda dinleyen kaynana, kapı açılır
H_B2 = ACIL + 0.45                                   # 2. kısım: odada yere çakılış
SOGUK = KK + H_SON - H_B2
SARMA = 0.5
GOVDE_T0 = 0.0
TOPLAM2 = SOGUK + SARMA + TOPLAM - GOVDE_T0


def kare_final(t):
    if t < KK:
        tw = TOPLAM + t
        s = M.yuzey(); c = cairo.Context(s); c.save()
        c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
        c.translate(-W / 2 + 5 * math.sin(tw * 1.13) + 2 * math.sin(tw * 3.7), -H / 2 + 4 * math.sin(tw * 1.71 + 1))
        ac = ease(ramp(t, 0.5, 0.62))
        kor_yakin(c, tw, ac, 0.85 * ramp(t, 0.52, 0.9), kirmizi=1.0)
        c.restore()
        filigran(c)
        sars(c, t, 0.5, 0.25, 14)
        if any(g <= t < g + 0.08 for g in GUM_T):
            g = max(g for g in GUM_T if g <= t)
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.2 * (1 - (t - g) / 0.08)); c.fill()
        kelime_gum(c, t)
        return s
    if t < SOGUK:
        T = H_B2 + (t - KK)
        s = kare(T, hook=True, altsiz=False)
        if False:                                                         # (B10: tüplü TV açılır): nokta -> çizgi -> görüntü
            u = t / 0.2
            out = M.yuzey(); cc = cairo.Context(out)
            cc.rectangle(0, 0, W, H); cc.set_source_rgb(0.03, 0.02, 0.06); cc.fill()
            sx = min(1, 0.05 + u / 0.4); sy = 0.006 if u < 0.4 else max(0.006, ease((u - 0.4) / 0.6))
            cc.save(); cc.translate(540, 960); cc.scale(sx, sy); cc.translate(-540, -960)
            cc.set_source_surface(s, 0, 0); cc.paint(); cc.restore()
            hh = max(6, 960 * sy)
            cc.rectangle(540 - 540 * sx, 960 - hh, 1080 * sx, 2 * hh); cc.set_source_rgba(1, 1, 1, 0.6 * (1 - u)); cc.fill()
            s = out
        c = cairo.Context(s)
        if any(g <= t < g + 0.08 for g in GUM_T):
            g = max(g for g in GUM_T if g <= t)
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.2 * (1 - (t - g) / 0.08)); c.fill()
        kelime_gum(c, t)
        return s
    t0 = SOGUK
    if t < t0 + SARMA:
        p = (t - t0) / SARMA
        s = kare(H_SON - 2.2 * p, hook=True, altsiz=True)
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
    if SOGUK <= 0:
        w = wave.open(yol, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.clip(tam, -32767, 32767).astype(np.int16).tobytes()); w.close()
        return
    f = int(0.02 * sr)
    p1 = tam[int(H_B2 * sr):int(H_SON * sr)].copy()
    p1[-f:] *= np.linspace(1, 0, f)[:, None]
    p1[:f] *= np.linspace(0, 1, f)[:, None]
    bas = np.vstack([np.zeros((int(KK * sr), 2), np.float32), p1, np.zeros((int(SARMA * sr), 2), np.float32)])[:int((SOGUK + SARMA) * sr)]
    if len(bas) < int((SOGUK + SARMA) * sr):
        bas = np.vstack([bas, np.zeros((int((SOGUK + SARMA) * sr) - len(bas), 2), np.float32)])
    m = Miks2(SOGUK + SARMA)
    on = lambda x, t0, g: m.put(m.vox, x, t0, g)  # noqa: E731
    on(kes(dongu("sinsi_muzik", 0.6), 0.6, 0.1), 0.0, 0.7)       # 1. kısım: dinleme, kapı açılır
    on(fx("bardak_tak"), 0.02, 0.9)
    on(fx("kayma"), 0.46, 1.0); on(fx("crash_zoom"), 0.48, 0.7); on(fx("seyirci_gasp"), 0.55, 0.9)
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
        cik = os.path.join(RENDER, "ROBOT_GELIN_B10.mp4")
        o = subprocess.run(["ffmpeg", "-hide_banner", "-i", ses, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        olc_I = float([ln for ln in o.splitlines() if ln.strip().startswith("I:")][-1].split()[1])
        kaz = -13.8 - olc_I
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "volume=%.2fdB,alimiter=limit=0.89:level=false" % kaz,
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
        os.remove(ham); os.remove(tam)
        print(cik)

