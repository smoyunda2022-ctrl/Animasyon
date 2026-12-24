"""ROBOT GELİN – Bölüm 18 "Alışveriş Listesi".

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
    "N82": ["Ahh,", "bizim komşunun", "gelinine bak!", "Kadın hem yemek", "yapıyor hem evi", "temizliyor hem de", "kaynanasının bir", "dediğini iki etmiyor!"],
    "L70": ["Anladım.", "Komşunuzun gelini", "tam zamanlı", "ev personeli", "olarak çalışıyor", "demek."],
    "N83": ["Ne personeli", "kızım?", "Kadın gelin işte,", "sen de biraz", "örnek al!"],
    "L71": ["Örnek aldım.", "Ancak çalışma koşullarını", "incelediğimde", "kendisi için", "oldukça üzülüyorum."],
    "N84": ["Senin dilin de", "pek uzadı ha!", "Biraz susmayı", "öğren!"],
    "L72": ["Susma özelliğim", "mevcut.", "Ancak haksız", "karşılaştırma", "algılandığında", "otomatik olarak", "devre dışı", "kalıyor."],
    "N85": ["Sen benimle", "dalga mı", "geçiyorsun?!"],
    "L73": ["Hayır anneciğim.", "Sadece komşunun", "gelinine", "hayranlığınızı görünce", "oğlunuza da onu", "almanız gerektiğini", "düşündüm.", "Sistem önerisi:", "İkinci evlilik!"],
}
SIRA = list(LINES)


def _sure0(k):
    import wave
    w = wave.open(os.path.join(VP, k + ".wav")); return w.getnframes() / w.getframerate()


def _bos0(k):
    return json.load(open(os.path.join(VP, "bosluk.json")))[k]


def _kel(k, i):
    w = [x for x in json.load(open(os.path.join(VP, k + ".hiza.json")))["words"] if x["text"].strip()]
    return w[i]


def _plan():
    B, E = {}, {}
    son = lambda k: B[k] + _sure0(k)  # noqa: E731
    B["N82"] = 0.05
    B["L70"] = son("N82") + 0.06
    B["N83"] = son("L70") + 0.06
    B["L71"] = son("N83") + 0.06
    B["N84"] = son("L71") + 0.06
    E["TAKIP"] = B["N84"] + _kel("N84", 8)["end"] + 0.08
    B["L72"] = son("N84") + 0.06
    B["N85"] = son("L72") + 0.06
    B["L73"] = son("N85") + 0.06
    E["SKOR1"] = son("L73") + 0.1
    E["DONGU"] = son("L73") + 0.12
    E["DONGU2"] = E["DONGU"] + 0.65
    E["TOPLAM"] = E["DONGU2"] + 0.3
    E["SONKAPI"] = E["DONGU2"]
    E["SAYFL"] = (9999.0,)
    E["PATLA"] = 9999.0
    E["BEGEN"] = 9999.0
    for k_ in ("KAFA", "KAPAT", "KART", "ATIS", "PAYLAS"):
        E[k_] = 9999.0 if k_ != "KAFA" else -99.0
    return B, E


BASLA, _E = _plan()
globals().update(_E)
HK = 0.0
H_T0 = 0.0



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


KELIME_SAY = {"%100.": 2, "11": 2}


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
    if dt < min(w[2] for w in ws) - 0.1:                      # nefes/iç çekme sırasında altyazı gösterme
        return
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


SKOR = [(-9, 2, 20), (SKOR1, 2, 21)]   # Lina +1  # (zaman, kaynana, lina)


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


POP.update(mehmet=(), lina=())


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



RAF_X0 = 790

# ---------------------------------------------------------------- B13: eldiven, raf, dolap, avize, sandalye
# ---------------------------------------------------------------- gerçekçi eller (parmaklı) + eldiven
def _ten_tonu(ten, f):
    r, g, b = hx(ten)[:3]
    if f >= 1:
        return (min(1, r + (1 - r) * (f - 1)), min(1, g + (1 - g) * (f - 1)), min(1, b + (1 - b) * (f - 1)))
    return (r * f, g * f, b * f)


def parmak(c, x0, y0, L, w, aci, ten, tirnak=True, kumas=False):
    c.save(); c.translate(x0, y0); c.rotate(aci)
    w2 = w * 0.86
    c.new_path()
    c.move_to(-w / 2, 0); c.line_to(-w2 / 2, -L + w2 / 2)
    c.arc(0, -L + w2 / 2, w2 / 2, math.pi, 2 * math.pi)
    c.line_to(w / 2, 0); c.close_path()
    g = cairo.LinearGradient(-w / 2, 0, w / 2, 0)
    g.add_color_stop_rgb(0, *_ten_tonu(ten, 0.86)); g.add_color_stop_rgb(0.45, *_ten_tonu(ten, 1.06))
    g.add_color_stop_rgb(1, *_ten_tonu(ten, 0.8))
    c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*(M.OUT if kumas else _ten_tonu(ten, 0.55))); c.set_line_width(3.2); c.stroke()
    for q in (0.38, 0.7):
        yy = -L * q
        c.new_path(); c.move_to(-w * 0.28, yy); c.curve_to(-w * 0.1, yy - 4, w * 0.1, yy - 4, w * 0.28, yy)
        c.set_source_rgba(*_ten_tonu(ten, 0.62), 0.75); c.set_line_width(2.2); c.stroke()
    if kumas:                                                                # eldiven dikişi
        c.new_path(); c.move_to(0, -6); c.line_to(0, -L + w2 * 0.6)
        c.set_source_rgba(0.55, 0.55, 0.58, 0.7); c.set_line_width(1.8); c.set_dash([5, 4]); c.stroke(); c.set_dash([])
    elif tirnak:
        tw, th = w2 * 0.62, w2 * 0.72
        yuv(c, -tw / 2, -L + w2 * 0.2, tw, th, tw * 0.45)
        c.set_source_rgb(*_ten_tonu(ten, 1.32)); c.fill_preserve()
        c.set_source_rgba(*_ten_tonu(ten, 0.7), 0.8); c.set_line_width(1.6); c.stroke()
    c.restore()


def _el_govde(c, ten, kumas, yumruk):
    c.new_path()
    if yumruk:
        c.move_to(-60, -62); c.curve_to(-20, -76, 20, -76, 60, -62)
        c.curve_to(70, -20, 66, 30, 50, 56); c.curve_to(20, 70, -20, 70, -52, 56)
        c.curve_to(-68, 30, -70, -20, -60, -62)
    else:
        c.move_to(-62, -58); c.curve_to(-30, -70, 30, -70, 62, -58)
        c.curve_to(70, -10, 64, 40, 50, 62); c.curve_to(20, 76, -20, 76, -50, 62)
        c.curve_to(-66, 40, -70, -10, -62, -58)
    c.close_path()
    g = cairo.RadialGradient(0, -14, 10, 0, -14, 90)
    g.add_color_stop_rgb(0, *_ten_tonu(ten, 1.08)); g.add_color_stop_rgb(1, *_ten_tonu(ten, 0.8))
    c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*(M.OUT if kumas else _ten_tonu(ten, 0.55))); c.set_line_width(3.5); c.stroke()


def el_gercek(c, el, sag, ten, s=1.0, kumas=False, tirnak=True, kir=0.0):
    """Parmaklı el (yerel: parmaklar -y yönünde). el: acik / yumruk / isaret. kumas = beyaz eldiven."""
    yon = 1 if sag else -1
    c.save(); c.scale(s, s)
    if el == "acik":
        boy = [100, 114, 106, 84]; xs = [26, 2, -22, -46]
        for i in range(4):
            parmak(c, yon * xs[i], -52, boy[i], 31 - 2 * i, yon * math.radians(4 - 4 * i), ten, tirnak, kumas)
        _el_govde(c, ten, kumas, False)
        parmak(c, yon * 56, 10, 78, 34, yon * math.radians(52), ten, tirnak, kumas)
    else:
        if el == "isaret":                                                   # işaret parmağı dümdüz uzanır
            parmak(c, yon * 39, -56, 118, 31, yon * math.radians(2), ten, tirnak, kumas)
            if kir > 0:
                elips(c, yon * 40, -160, 17, 15); c.set_source_rgba(0.4, 0.38, 0.34, 0.9 * kir); c.fill()
                for k in range(5):
                    elips(c, yon * (32 + 4 * k), -150 + 8 * k, 6, 4); c.set_source_rgba(0.35, 0.33, 0.3, 0.7 * kir); c.fill()
        _el_govde(c, ten, kumas, True)
        for i in range(4):
            if el == "isaret" and i == 0:
                continue
            xx = yon * (39 - 26 * i)
            yuv(c, xx - 15, -112 + 4 * abs(i - 1.5), 30, 56, 14)
            g = cairo.LinearGradient(0, -112, 0, -56)
            g.add_color_stop_rgb(0, *_ten_tonu(ten, 1.04)); g.add_color_stop_rgb(1, *_ten_tonu(ten, 0.8))
            c.set_source(g); c.fill_preserve()
            c.set_source_rgb(*(M.OUT if kumas else _ten_tonu(ten, 0.55))); c.set_line_width(3); c.stroke()
            elips(c, xx, -96 + 4 * abs(i - 1.5), 9, 6); c.set_source_rgba(1, 1, 1, 0.3); c.fill()
        parmak(c, yon * 60, 20, 66, 34, yon * math.radians(-12), ten, tirnak, kumas)
    if kumas:                                                                # el sırtı dikişleri
        for k in range(3):
            xx = yon * (26 - 24 * k)
            c.new_path(); c.move_to(xx, -50); c.line_to(xx * 0.7, 30)
            c.set_source_rgba(0.55, 0.55, 0.58, 0.7); c.set_line_width(2); c.set_dash([6, 5]); c.stroke(); c.set_dash([])
    c.restore()


ELDIVEN = {"kir": 0.0}


def _kol13(c, K, sx, sy, hxp, hyp, yon, el="acik"):
    """Kol + parmaklı gerçekçi el. Kaynananın 'eldiven' tarafı beyaz eldivenli."""
    ex, ey, hx_, hy_ = M._ik(sx, sy, hxp, hyp, yon)
    if hyp < sy:                                                       # kol yukarıdaysa dirsek dışa baksın
        ex2, ey2, _, _ = M._ik(sx, sy, hxp, hyp, -yon)
        if ex2 * sx > ex * sx:
            ex, ey = ex2, ey2
    c.set_line_cap(1)
    for (ax, ay, bx, by) in ((sx, sy, ex, ey), (ex, ey, hx_, hy_)):
        c.move_to(ax, ay); c.line_to(bx, by)
        c.set_source_rgb(*M.OUT); c.set_line_width(50 + 2 * M.LW); c.stroke()
    for (ax, ay, bx, by) in ((sx, sy, ex, ey), (ex, ey, hx_, hy_)):
        c.move_to(ax, ay); c.line_to(bx, by)
        c.set_source_rgba(*hx(K["ust"])); c.set_line_width(50); c.stroke()
    a = math.atan2(hy_ - ey, hx_ - ex)
    ux, uy = math.cos(a), math.sin(a)
    eld = K.get("eldiven") == yon
    robot = K.get("robot", False)
    if eld:                                                              # fırfırlı eldiven manşeti
        c.move_to(hx_ - 22 * ux, hy_ - 22 * uy); c.line_to(hx_ + 2 * ux, hy_ + 2 * uy)
        c.set_source_rgb(*M.OUT); c.set_line_width(64); c.stroke()
        c.move_to(hx_ - 22 * ux, hy_ - 22 * uy); c.line_to(hx_ + 2 * ux, hy_ + 2 * uy)
        c.set_source_rgb(0.96, 0.96, 0.95); c.set_line_width(56); c.stroke()
    else:
        c.move_to(hx_ - 14 * ux, hy_ - 14 * uy); c.line_to(hx_ - 2 * ux, hy_ - 2 * uy)
        c.set_source_rgb(*_ten_tonu(K["ust"], 0.72)); c.set_line_width(54); c.stroke()
    c.save(); c.translate(hx_ + 10 * ux, hy_ + 10 * uy); c.rotate(a + math.pi / 2)
    tip = el if el in ("acik", "isaret") else "yumruk"
    el_gercek(c, tip, yon < 0, "#f7f7f4" if eld else K["ten"], 0.38, kumas=eld, tirnak=not robot,
              kir=ELDIVEN["kir"] if eld else 0.0)
    c.restore()
    return hx_, hy_


M._kol = _kol13
M.KARAKTER["nazife_e"] = dict(M.KARAKTER["nazife"], eldiven=-1)


def buyuk_el(c, x, y, s, aci=0.0, kir=0.0, xray=0.0, t=0.0):
    """Yakın plan eldivenli el: (x, y) işaret parmağının ucu, kol sağa uzanır."""
    k = 1.75
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    # kol (mor hırka)
    c.move_to(400, -110); c.curve_to(650, -130, 950, -150, 1350, -170); c.line_to(1350, 210)
    c.curve_to(950, 190, 650, 170, 400, 150); c.close_path(); dol(c, "#6b3f6e", 6)
    for j in range(5):
        xx = 480 + j * 95
        c.move_to(xx, -115 - j * 4); c.line_to(xx + 10, 150 + j * 3); c.set_source_rgba(0, 0, 0, 0.12); c.set_line_width(10); c.stroke()
    c.rectangle(370, -120, 64, 270); dol(c, "#f2f2f0", 6)                   # manşet
    for j in range(8):
        elips(c, 372, -106 + j * 36, 14, 18); dol(c, "#ffffff", 3)

    def el_ciz(cc):
        cc.save(); cc.scale(k, k); cc.translate(162, 26); cc.rotate(-math.pi / 2)
        el_gercek(cc, "isaret", True, "#f7f7f4", 1.0, kumas=True, kir=kir)
        cc.restore()
    el_ciz(c)
    if xray > 0:                                           # Lina'nın röntgeni: içi toz ve akar dolu
        c.push_group(); el_ciz(c); maske = c.pop_group()
        c.push_group()
        c.rectangle(-60, -260, 520, 480); c.set_source_rgba(0.33, 0.28, 0.22, 0.92); c.fill()
        r = np.random.default_rng(3)
        for j in range(90):
            px, py = r.uniform(-20, 420), r.uniform(-230, 200)
            elips(c, px, py, r.uniform(4, 12), r.uniform(3, 8)); c.set_source_rgba(0.62, 0.58, 0.5, 0.9); c.fill()
        for j in range(8):
            px = 30 + j * 45 + 8 * math.sin(t * 9 + j); py = -40 + 60 * (j % 3) * 0.5 + 6 * math.cos(t * 11 + j)
            elips(c, px, py, 11, 8); c.set_source_rgba(0.2, 0.75, 0.3, 1); c.fill()
            for q in (-1, 1):
                c.move_to(px - 4, py); c.line_to(px - 4 + 6 * math.sin(t * 20 + j), py + q * 13)
                c.move_to(px + 4, py); c.line_to(px + 4 - 6 * math.sin(t * 20 + j), py + q * 13)
            c.set_source_rgba(0.1, 0.4, 0.15, 1); c.set_line_width(2); c.stroke()
        desen = c.pop_group()
        c.push_group(); c.set_source(desen); c.mask(maske); g2 = c.pop_group()
        c.set_source(g2); c.paint_with_alpha(xray)
    c.restore()


def raf(c, t, gx, gy, kir=0.0, iz=0.0):
    """Vitrin rafı yakın plan."""
    mekan(c, "salon", 120, bulanik=True)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.08, 0.04, 0.02, 0.35); c.fill()
    g = cairo.LinearGradient(1080, 0, 300, 1200)                       # pencereden vuran ışık
    g.add_color_stop_rgba(0, 1, 0.92, 0.7, 0.35); g.add_color_stop_rgba(1, 1, 0.92, 0.7, 0)
    c.move_to(760, 0); c.line_to(1080, 0); c.line_to(560, 1400); c.line_to(120, 1400); c.close_path(); c.set_source(g); c.fill()
    # raf tahtası
    c.move_to(-20, 930); c.line_to(1100, 930); c.line_to(1100, 1040); c.line_to(-20, 1040); c.close_path(); dol(c, "#a8764a", 5)
    c.rectangle(-20, 1040, 1120, 70); dol(c, "#7a4f2c", 5)
    for k in range(6):
        c.move_to(-20, 950 + k * 15); c.curve_to(300, 945 + k * 15, 700, 958 + k * 15, 1100, 950 + k * 15)
        c.set_source_rgba(0.45, 0.27, 0.12, 0.25); c.set_line_width(3); c.stroke()
    # porselen çaydanlık + fincan + çerçeve
    elips(c, 190, 860, 110, 90); dol(c, "#f6f6fb", 5)
    for k in range(4):
        elips(c, 140 + k * 34, 855, 12, 12); c.set_source_rgba(*hx("#2e5ea8")); c.fill()
    c.move_to(80, 850); c.curve_to(30, 820, 20, 790, 0, 780); c.set_source_rgb(*M.OUT); c.set_line_width(18); c.stroke()
    c.move_to(80, 850); c.curve_to(30, 820, 20, 790, 0, 780); c.set_source_rgb(0.96, 0.96, 0.98); c.set_line_width(11); c.stroke()
    elips(c, 190, 775, 40, 16); dol(c, "#f6f6fb", 4); elips(c, 190, 757, 12, 10); dol(c, "#2e5ea8", 3)
    c.rectangle(800, 700, 200, 240); dol(c, "#c8a050", 6)
    c.rectangle(822, 722, 156, 196); c.set_source_rgba(*hx("#f4ead8")); c.fill()
    elips(c, 900, 790, 30, 34); dol(c, "#e9b996", 3)
    c.move_to(858, 918); c.curve_to(866, 830, 934, 830, 942, 918); dol(c, "#6b3f6e", 3)
    # tozsuz parlak iz
    if iz > 0:
        c.move_to(gx + 20, gy + 18); c.line_to(900, gy + 18)
        c.set_source_rgba(1, 1, 1, 0.5 * iz); c.set_line_width(14); c.stroke()
    # havada uçuşan toz zerreleri (döngü için periyodik)
    ph = 2 * math.pi * t / TOPLAM
    for k in range(26):
        px = (137 * k) % 1000 + 40 + 30 * math.sin(ph * (1 + k % 3) + k)
        py = 200 + (311 * k) % 1100 + 40 * math.sin(ph * (2 + k % 2) + k * 1.7)
        a_ = 0.25 + 0.25 * math.sin(ph * 3 + k)
        elips(c, px, py, 3 + k % 3, 3 + k % 3); c.set_source_rgba(1, 0.95, 0.8, a_); c.fill()
    buyuk_el(c, gx, gy, 1.0, -0.05, kir)
    vin = cairo.RadialGradient(540, 900, 300, 540, 900, 1150)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0, 0, 0, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()


def parilti(c, x, y, t0, t, boy=60):
    p = ramp(t, t0, t0 + 0.45)
    if not 0 < p < 1:
        return
    s = boy * math.sin(math.pi * p)
    c.save(); c.translate(x, y); c.rotate(p * 1.2)
    for k in range(4):
        c.save(); c.rotate(k * math.pi / 2)
        c.move_to(0, -s); c.line_to(s * 0.16, 0); c.line_to(0, s); c.line_to(-s * 0.16, 0); c.close_path()
        c.set_source_rgba(1, 1, 1, 0.95); c.fill(); c.restore()
    c.restore()


def dolap(c, x0, y0, w, h, toz=1.0):
    c.rectangle(x0 - 20, y0 - 40, w + 40, 44); dol(c, "#5a341c", 5)            # taç
    c.rectangle(x0, y0, w, h); dol(c, "#7a4a28", 5)
    for k in range(2):
        xx = x0 + 20 + k * (w - 40) / 2
        c.rectangle(xx, y0 + 20, (w - 40) / 2 - 10, h - 40); c.set_source_rgba(0.3, 0.16, 0.06, 0.5); c.set_line_width(5); c.stroke()
        c.rectangle(xx + 20, y0 + 50, (w - 40) / 2 - 50, h - 100); c.set_source_rgba(1, 0.85, 0.6, 0.12); c.fill()
    for xx in (x0 + w / 2 - 22, x0 + w / 2 + 12):
        elips(c, xx, y0 + h / 2, 9, 9); dol(c, "#e0b450", 3)
    if toz > 0:
        c.rectangle(x0 - 14, y0 - 52, w + 28, 14); c.set_source_rgba(0.6, 0.58, 0.54, 0.85 * toz); c.fill()


def lazer(c, x0, y0, x1, y1, t, a=1.0):
    if a <= 0:
        return
    for w_, al in ((30, 0.18), (14, 0.45), (5, 1.0)):
        c.move_to(x0, y0); c.line_to(x1, y1)
        c.set_source_rgba(1, 0.15 if w_ > 5 else 0.85, 0.1 if w_ > 5 else 0.8, al * a); c.set_line_width(w_); c.stroke()
    for k in range(6):
        aa = t * 30 + k
        c.move_to(x1, y1); c.line_to(x1 + 40 * math.cos(aa), y1 + 40 * math.sin(aa))
        c.set_source_rgba(1, 0.9, 0.4, a * 0.9); c.set_line_width(4); c.stroke()


def avize(c, x, y, s, t, aci=0.0, parla=0.0):
    """(x, y) = tavana bağlandığı nokta."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    for k in range(9):
        elips(c, 0, 14 + k * 22, 7, 11); c.set_source_rgba(0.75, 0.6, 0.25, 1); c.set_line_width(4); c.stroke()
    elips(c, 0, 250, 60, 46); dol(c, "#d9b45a", 5)
    for sx in (-1, 1):
        for j in (0, 1):
            x2 = sx * (130 + 90 * j)
            c.move_to(sx * 40, 260); c.curve_to(sx * 80, 330, x2 - sx * 40, 330, x2, 290 - 10 * j)
            c.set_source_rgb(*M.OUT); c.set_line_width(16); c.stroke()
            c.move_to(sx * 40, 260); c.curve_to(sx * 80, 330, x2 - sx * 40, 330, x2, 290 - 10 * j)
            c.set_source_rgba(*hx("#e2c060")); c.set_line_width(9); c.stroke()
            c.rectangle(x2 - 14, 240 - 10 * j, 28, 50); dol(c, "#fff8e8", 3)
            g = cairo.RadialGradient(x2, 225 - 10 * j, 2, x2, 225 - 10 * j, 70)
            g.add_color_stop_rgba(0, 1, 0.95, 0.7, 0.9); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
            c.arc(x2, 225 - 10 * j, 70, 0, 2 * math.pi); c.set_source(g); c.fill()
    for k in range(9):                                     # kristaller
        xx = -170 + k * 42; yy = 330 + 30 * math.sin(k * 0.9) ** 2
        c.move_to(xx, yy); c.line_to(xx + 12, yy + 30); c.line_to(xx, yy + 58); c.line_to(xx - 12, yy + 30); c.close_path()
        c.set_source_rgba(0.85, 0.95, 1, 0.9); c.fill_preserve(); kont(c, 2.5)
        if parla > 0 and (k + int(t * 12)) % 3 == 0:
            elips(c, xx, yy + 22, 6, 6); c.set_source_rgba(1, 1, 1, parla); c.fill()
    elips(c, 0, 360, 22, 26); dol(c, "#d9b45a", 4)
    c.restore()


def sandalye(c, x, y, s=1.0):
    """(x, y) = oturak üst orta."""
    c.save(); c.translate(x, y); c.scale(s, s)
    for lx in (-110, 110, -80, 80):
        dx_ = 1 if lx > 0 else -1
        c.move_to(lx, 20); c.line_to(lx + dx_ * 14, 330)
        c.set_source_rgb(*M.OUT); c.set_line_width(30 if abs(lx) > 90 else 22); c.stroke()
        c.move_to(lx, 20); c.line_to(lx + dx_ * 14, 330)
        c.set_source_rgba(*hx("#8a5a32" if abs(lx) > 90 else "#6b4424")); c.set_line_width(22 if abs(lx) > 90 else 14); c.stroke()
    c.move_to(-112, 200); c.line_to(112, 200); c.set_source_rgba(*hx("#6b4424")); c.set_line_width(14); c.stroke()
    yuv(c, -140, -14, 280, 40, 12); dol(c, "#9c6a3c", 5)
    c.restore()


def toz_bulut(c, x, y, r, p, t, yog=0.55):
    """Büyüyen gri toz bulutu (p 0..1)."""
    if p <= 0:
        return
    a = (1 - p) ** 0.7
    for k in range(14):
        aa = k * 2.39 + t * 0.6
        rr = r * (0.3 + 0.7 * ease(min(1, p * 1.6))) * (0.55 + 0.05 * (k % 5))
        cx_, cy_ = x + math.cos(aa) * rr * 0.9, y + math.sin(aa) * rr * 0.6 - 60 * p
        elips(c, cx_, cy_, rr * 0.55, rr * 0.5); c.set_source_rgba(0.58, 0.55, 0.5, yog * a); c.fill()


# ---------------------------------------------------------------- karakter durumları
def _k(t, harf):
    k = konusan(t)
    return k if k and k[0] == harf else None


def kol_onde(d, ad):
    """Elleri yüzün önüne çiz."""
    K = M.KARAKTER[ad]; e = d.get("eller", {})
    sol = e.get("sol", (-128, 380)); sag = e.get("sag", (128, 380))
    onceki = d.get("on_ciz")

    def ciz_(cc):
        if sol[1] < 150:
            M._kol(cc, K, -M.SHOULDER + 8, 34, sol[0], sol[1], 1, d.get("el_sol", "yumruk"))
        if sag[1] < 150:
            M._kol(cc, K, M.SHOULDER - 8, 34, sag[0], sag[1], -1, d.get("el_sag", "yumruk"))
        if onceki:
            onceki(cc)
    d["on_ciz"] = ciz_
    return d


def zoom(c, z, fx_=540, fy_=960):
    c.translate(fx_, fy_); c.scale(z, z); c.translate(-fx_, -fy_)


def kirmizi_goz(c, x, y, s, t, renk=(1, 0.15, 0.1)):
    nab = 0.6 + 0.4 * math.sin(t * 9)
    for ex in (-42, 42):
        gx_, gy_ = x + ex * s, y - 165 * s
        g_ = cairo.RadialGradient(gx_, gy_, 2, gx_, gy_, 40 * s)
        g_.add_color_stop_rgba(0, *renk, 0.9 * nab); g_.add_color_stop_rgba(1, *renk, 0)
        c.arc(gx_, gy_, 40 * s, 0, 2 * math.pi); c.set_source(g_); c.fill()


def ciz(c, ad, x, y, s, d, t, rot=0.0, sx=1.0, sy=1.0, dy=0.0, golge=True):
    ay = y + 520 * s
    if golge:
        elips(c, x, ay + 10, 150 * s * sx, 22 * s); c.set_source_rgba(0, 0, 0, 0.22); c.fill()
    c.save(); c.translate(x, ay + dy); c.rotate(rot); c.scale(sx, sy); c.translate(-x, -ay)
    kisi(c, x, y, s, ad, d, t)
    c.restore()


def yerel(x, y, s, lx, ly):
    return x + s * lx, y + s * ly


def tencere(c, x, y, s, t, tuz=0.0, buhar_=1.0):
    """Kırmızı emaye tencere, içinde fokurdayan kuru fasulye. (x, y) = dip ortası."""
    c.save(); c.translate(x, y); c.scale(s, s)
    w, h = 150, 150
    c.move_to(-w, -h); c.line_to(-w + 8, -10); c.curve_to(-w + 20, 8, w - 20, 8, w - 8, -10); c.line_to(w, -h); c.close_path()
    g = cairo.LinearGradient(-w, 0, w, 0)
    g.add_color_stop_rgb(0, *hx("#a8171e")[:3]); g.add_color_stop_rgb(0.35, *hx("#e2333a")[:3]); g.add_color_stop_rgb(1, *hx("#8a1218")[:3])
    c.set_source(g); c.fill_preserve(); kont(c, 5)
    c.move_to(-w + 30, -h + 30); c.line_to(-w + 34, -40); c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(10); c.stroke()
    for sx in (-1, 1):                                        # kulplar
        yuv(c, sx * (w + 4) - (34 if sx > 0 else 0), -h + 22, 34, 22, 10); dol(c, "#2b2b2b", 3)
    elips(c, 0, -h, w, 34); dol(c, "#f3f0ea", 5)              # emaye kenar
    # yemek yüzeyi: hafif dalgalanan, koyu-parlak sos
    yw, yh, yc = w - 14, 26, -h + 4
    c.move_to(yw, yc)
    for k in range(1, 73):
        a = k / 72 * 2 * math.pi
        rr = 1 + 0.025 * math.sin(a * 5 + t * 7) + 0.02 * math.sin(a * 3 - t * 5)
        c.line_to(yw * rr * math.cos(a), yc + yh * rr * math.sin(a))
    c.close_path()
    g2 = cairo.RadialGradient(-30, yc - 6, 10, 0, yc, w)
    g2.add_color_stop_rgb(0, *hx("#f58a48")[:3]); g2.add_color_stop_rgb(0.6, *hx("#cf4a1e")[:3]); g2.add_color_stop_rgb(1, *hx("#9a2c12")[:3])
    c.set_source(g2); c.fill()
    c.save(); elips(c, 0, yc, yw, yh); c.clip()
    r = np.random.default_rng(3)
    for k in range(22):                                       # fasulyeler (kaynamayla sallanıyor)
        bx, by = r.uniform(-120, 120), r.uniform(yc - 18, yc + 22)
        elips(c, bx + 4 * math.sin(t * 6 + k), by + 2 * math.sin(t * 9 + k * 2), 11, 6)
        c.set_source_rgba(1, 0.96, 0.88, 0.95); c.fill_preserve()
        c.set_source_rgba(0.6, 0.35, 0.2, 0.6); c.set_line_width(1.5); c.stroke()
    for k in range(26):                                       # kenar köpüğü
        a = k / 26 * 2 * math.pi + 0.3 * math.sin(t * 2 + k)
        fx_, fy_ = (yw - 10) * math.cos(a), yc + (yh - 4) * math.sin(a)
        rr = 9 + 5 * math.sin(t * 8 + k * 1.7)
        elips(c, fx_, fy_, rr, rr * 0.6); c.set_source_rgba(1, 0.82, 0.62, 0.75); c.fill()
    c.restore()
    # kabarcıklar: şişer, parlar, patlar, damla sıçratır
    for k in range(11):
        hiz = 1.1 + 0.5 * ((k * 37) % 7) / 7
        ph = (t * hiz + k * 0.173) % 1
        u = ((k * 53) % 19) / 19 * 2 - 1
        v = ((k * 29) % 13) / 13 * 2 - 1
        bx = u * (yw - 40) * 0.85
        by = yc + v * (yh - 8) * 0.7
        rmax = 16 + 14 * ((k * 31) % 5) / 5
        if ph < 0.78:
            q = ph / 0.78
            rr = rmax * (0.25 + 0.75 * q)
            c.move_to(bx - rr, by); c.curve_to(bx - rr, by - 1.5 * rr, bx + rr, by - 1.5 * rr, bx + rr, by)
            c.curve_to(bx + rr * 0.6, by + rr * 0.25, bx - rr * 0.6, by + rr * 0.25, bx - rr, by); c.close_path()
            c.set_source_rgba(*hx("#f7a060")[:3], 0.92); c.fill_preserve()
            c.set_source_rgba(0.55, 0.15, 0.05, 0.6); c.set_line_width(2); c.stroke()
            elips(c, bx - rr * 0.35, by - rr * 0.75, rr * 0.28, rr * 0.18); c.set_source_rgba(1, 1, 1, 0.75); c.fill()
        else:
            q = (ph - 0.78) / 0.22
            elips(c, bx, by, rmax * (1 + 0.8 * q), rmax * 0.35 * (1 + 0.8 * q))
            c.set_source_rgba(1, 0.7, 0.45, 0.8 * (1 - q)); c.set_line_width(3); c.stroke()
            for d_ in range(5):
                a = -math.pi * (0.15 + 0.7 * d_ / 4)
                dx_, dy_ = math.cos(a) * 60 * q, math.sin(a) * 70 * q + 90 * q * q
                if by + dy_ < yc + yh - 6:
                    elips(c, bx + dx_, by + dy_, 4.5, 5.5); c.set_source_rgba(*hx("#e25a24")[:3], 1 - q); c.fill()
    c.save(); elips(c, 0, yc, yw, yh); c.clip()
    if tuz > 0:                                               # tuz yığını
        c.move_to(-60 * tuz - 20, -h + 8); c.curve_to(-30, -h - 50 * tuz, 30, -h - 50 * tuz, 60 * tuz + 20, -h + 8); c.close_path()
        c.set_source_rgb(0.98, 0.98, 1); c.fill_preserve(); c.set_source_rgba(0.6, 0.6, 0.7, 0.8); c.set_line_width(2); c.stroke()
        for k in range(int(30 * tuz)):
            elips(c, r.uniform(-70, 70) * tuz, -h - r.uniform(0, 40) * tuz, 2.5, 2.5); c.set_source_rgba(0.75, 0.75, 0.85, 0.9); c.fill()
    c.restore()
    for k in range(5):                                        # buhar
        ph = (t * 0.55 + k * 0.2) % 1
        bx = -70 + k * 70 + 22 * math.sin(t * 2 + k)
        by = -h - 40 - 220 * ph
        elips(c, bx + 30 * math.sin(ph * 5 + k), by, 36 + 40 * ph, 26 + 30 * ph)
        c.set_source_rgba(1, 1, 1, 0.42 * buhar_ * math.sin(ph * math.pi)); c.fill()
    c.restore()




# ---------------------------------------------------------------- B14 sahne öğeleri
_govde_b13 = M._govde


def _govde14(c, K):
    """Mehmet'in göbeği: ilikli ekose gömlek şişer, düğmeler gerilir."""
    _govde_b13(c, K)
    g = K.get("_gobek", 0.0)
    if g <= 0:
        return
    u = K["ust"]
    rx, ry, cy = 118 + 82 * g, 150 + 60 * g, 345 + 12 * g
    elips(c, 0, cy, rx, ry); dol(c, u, 5)
    c.save(); elips(c, 0, cy, rx - 3, ry - 3); c.clip()
    for x in range(-260, 280, 56):
        c.rectangle(x, 100, 22, 600); c.set_source_rgba(0.08, 0.06, 0.1, 0.35); c.fill()
        c.rectangle(x + 36, 100, 4, 600); c.set_source_rgba(1, 0.85, 0.6, 0.35); c.fill()
    for y in range(112, 700, 56):
        c.rectangle(-300, y, 600, 22); c.set_source_rgba(0.08, 0.06, 0.1, 0.30); c.fill()
        c.rectangle(-300, y + 36, 600, 4); c.set_source_rgba(1, 0.85, 0.6, 0.30); c.fill()
    rg = cairo.RadialGradient(-rx * 0.3, cy - ry * 0.4, 10, 0, cy, rx * 1.1)
    rg.add_color_stop_rgba(0, 1, 1, 1, 0.22); rg.add_color_stop_rgba(0.5, 1, 1, 1, 0); rg.add_color_stop_rgba(1, 0, 0, 0, 0.28)
    c.rectangle(-rx, cy - ry, 2 * rx, 2 * ry); c.set_source(rg); c.fill()
    # ilik pervazı + düğmeler; aralar gerilip açılır
    c.move_to(0, cy - ry); c.line_to(0, cy + ry); c.set_source_rgba(*koyu(u, 0.55)); c.set_line_width(7); c.stroke()
    ys = [cy - ry + 55 + k * 72 for k in range(5)]
    ac = max(0.0, (g - 0.45) / 0.55)
    for k in range(len(ys) - 1):
        ym = (ys[k] + ys[k + 1]) / 2
        if ac > 0:
            elips(c, 0, ym, 4 + 13 * ac, 10 + 16 * ac); c.set_source_rgba(*hx(K["tisort"])); c.fill_preserve(); kont(c, 2.5)
            for sx in (-1, 1):                                         # gerilme kırışıkları
                c.move_to(sx * 8, ys[k] + 4); c.curve_to(sx * 40, ys[k] + 14, sx * 70, ym - 6, sx * (90 + 30 * ac), ym)
                c.set_source_rgba(0, 0, 0, 0.35 * ac); c.set_line_width(3); c.stroke()
    for k, y in enumerate(ys):
        if k == 1 and K.get("_dugme_yok"):
            continue
        dx = (1.5 * ac * math.sin(K.get("_t", 0) * 40 + k)) if k == 1 else 0
        elips(c, dx, y, 10, 10); dol(c, "#e9dcc0", 2.5)
        elips(c, dx - 3, y - 2, 2, 2); c.set_source_rgba(0, 0, 0, 0.5); c.fill()
        elips(c, dx + 3, y + 2, 2, 2); c.set_source_rgba(0, 0, 0, 0.5); c.fill()
    c.restore()
    elips(c, 0, cy, rx, ry); kont(c, 5)


M._govde = _govde14


def dugme_y(g):
    """2. düğmenin yerel y'si (patlayan düğme)."""
    ry, cy = 150 + 60 * g, 345 + 12 * g
    return cy - ry + 55 + 72


def gobek(t):
    g = 0.22
    g += 0.14 * ease(ramp(t, TABAK1 + 0.1, TABAK1 + 0.3))
    g += 0.16 * ease(ramp(t, BOREK + 0.12, BOREK + 0.3))
    g += 0.16 * ease(ramp(t, BAKLAVA + 0.12, BAKLAVA + 0.3))
    g += 0.14 * ease(ramp(t, YE2 + 0.12, YE2 + 0.3))
    g += 0.18 * ramp(t, BASLA["M18"], PATLA)
    T1 = BASLA["L46"] + _kel("L46", 6)["start"]
    g -= 0.2 * ease(ramp(t, T1 - 0.75, T1 - 0.45)) * (1 - ease(ramp(t, T1 + 0.08, T1 + 0.16)))
    return min(1.0, g)


def mehmet(c, x, y, s, d, t, **kw):
    K = M.KARAKTER["mehmet"]
    K["_gobek"] = gobek(t); K["_dugme_yok"] = t >= PATLA; K["_t"] = t
    ciz(c, "mehmet", x, y, s, d, t, **kw)
    K["_gobek"] = 0.0; K["_dugme_yok"] = False


def masa(c, y0):
    """Sofra: dantel örtülü masa, ekranın altını kaplar (bacakları gizler)."""
    c.rectangle(-200, y0 - 30, W + 400, 70); dol(c, "#efe2c8", 4)
    c.rectangle(-200, y0 + 40, W + 400, H - y0 + 200); dol(c, "#f6efe2", 4)
    g = cairo.LinearGradient(0, y0 + 40, 0, H)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.0); g.add_color_stop_rgba(1, 0, 0, 0, 0.22)
    c.rectangle(-200, y0 + 40, W + 400, H - y0 + 200); c.set_source(g); c.fill()
    for k in range(30):
        elips(c, -180 + k * 48, y0 + 44, 20, 14); c.set_source_rgba(1, 1, 1, 0.95); c.fill_preserve()
        c.set_source_rgba(0.75, 0.68, 0.55, 0.6); c.set_line_width(2); c.stroke()
    for k in range(10):                                     # örtü deseni
        elips(c, -40 + k * 130, y0 + 150, 26, 26); c.set_source_rgba(0.85, 0.3, 0.3, 0.18); c.fill()


def tabak(c, x, y, s):
    elips(c, x, y, 150 * s, 40 * s); dol(c, "#ffffff", 4)
    elips(c, x, y - 4 * s, 110 * s, 26 * s); c.set_source_rgba(0.9, 0.92, 0.95, 1); c.fill()


def dolma_tabak(c, x, y, s, n=7):
    tabak(c, x, y, s)
    poz = [(-70, -6), (-30, -10), (10, -12), (50, -8), (-50, 8), (-10, 6), (30, 8), (-20, -24), (20, -26)]
    for i in range(min(n, len(poz))):
        px, py = poz[i]
        c.save(); c.translate(x + px * s, y + py * s); c.rotate(0.25 * ((i % 3) - 1))
        yuv(c, -24 * s, -13 * s, 48 * s, 26 * s, 12 * s); dol(c, "#5f7a2e", 3)
        for j in range(3):
            c.move_to((-14 + j * 14) * s, -12 * s); c.line_to((-10 + j * 14) * s, 12 * s)
            c.set_source_rgba(0.85, 0.95, 0.6, 0.55); c.set_line_width(2); c.stroke()
        c.restore()
    elips(c, x + 95 * s, y - 14 * s, 20 * s, 20 * s); dol(c, "#f7e04a", 3)          # limon
    elips(c, x + 95 * s, y - 14 * s, 12 * s, 12 * s); c.set_source_rgba(1, 1, 0.8, 1); c.fill()


def tepsi_yemek(c, x, y, s, tur):
    """Yuvarlak bakır tepsi: börek ya da baklava."""
    elips(c, x, y, 175 * s, 48 * s); dol(c, "#b8752e", 4)
    elips(c, x, y - 6 * s, 155 * s, 38 * s); c.set_source_rgba(*hx("#d9964a")); c.fill()
    c.save(); elips(c, x, y - 10 * s, 150 * s, 36 * s); c.clip()
    for i in range(-4, 5):
        for j in range(-2, 2):
            px, py = x + i * 36 * s + (18 * s if j % 2 else 0), y - 10 * s + j * 18 * s
            if tur == "borek":
                c.rectangle(px - 16 * s, py - 12 * s, 32 * s, 22 * s); dol(c, "#e8b049", 2)
                c.move_to(px - 14 * s, py - 4 * s); c.line_to(px + 14 * s, py - 6 * s)
                c.set_source_rgba(0.75, 0.45, 0.1, 0.6); c.set_line_width(2); c.stroke()
            else:
                c.move_to(px, py - 14 * s); c.line_to(px + 17 * s, py); c.line_to(px, py + 14 * s); c.line_to(px - 17 * s, py); c.close_path()
                dol(c, "#d99a2b", 2)
                elips(c, px, py, 5 * s, 4 * s); c.set_source_rgba(*hx("#5aa040")); c.fill()
    c.restore()
    for k in range(5):                                         # şerbet parıltısı
        elips(c, x - 120 * s + k * 60 * s, y - 20 * s, 8 * s, 3 * s); c.set_source_rgba(1, 1, 1, 0.5); c.fill()


def dusur(c, ciz_fn, x, y, t0, t, h=520):
    """Yukarıdan düşüp yaylanarak masaya oturur."""
    if t < t0:
        return
    p = ramp(t, t0, t0 + 0.14)
    dy = -h * (1 - p) ** 2
    q = t - t0 - 0.14
    sq = 0.22 * math.exp(-q / 0.07) * math.cos(q * 40) if q > 0 else 0.0
    c.save(); c.translate(x, y + dy); c.scale(1 + sq, 1 - sq); c.translate(-x, -y)
    ciz_fn()
    c.restore()
    if 0 < q < 0.25:                                          # çarpma tozu / buharı
        a = 1 - q / 0.25
        for k in range(6):
            r = 30 + 160 * (q / 0.25)
            elips(c, x + (k - 2.5) * 45 * (0.6 + q * 3), y - 10 - 20 * q, 18 * a + 6, 10 * a + 3)
            c.set_source_rgba(1, 1, 1, 0.5 * a); c.fill()


def tencere_yigin(c, x, y, s, t, n=3):
    """Üst üste tencereler (y = en alttakinin dibi)."""
    for k in range(n):
        tencere(c, x + 6 * math.sin(t * 7 + k), y - k * 168 * s, s, t + k, 0.0, 0.7 if k == n - 1 else 0.0)


def dugme_ucus(c, t, x0, y0):
    """Patlayan düğme kameraya uçar; cam çatlar."""
    u = t - PATLA
    if u < 0:
        return
    p = ease(ramp(u, 0.0, 0.24))
    if u < 0.24:
        x = x0 + (540 - x0) * p; y = y0 + (860 - y0) * p - 120 * math.sin(math.pi * p)
        r = 10 * (1 + 16 * p ** 2)
        c.save(); c.translate(x, y); c.rotate(u * 40)
        elips(c, 0, 0, r, r); dol(c, "#e9dcc0", 2 + 6 * p)
        for dx_, dy_ in ((-0.3, -0.2), (0.3, 0.2), (-0.3, 0.2), (0.3, -0.2)):
            elips(c, dx_ * r, dy_ * r, 0.1 * r, 0.1 * r); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
        c.restore()
        return
    a = 1.0
    r_ = np.random.default_rng(14)                            # cam çatlağı
    cx, cy = 540, 860
    c.save()
    for k in range(13):
        ang = k / 13 * 2 * math.pi + r_.uniform(-0.2, 0.2)
        x, y = cx, cy
        c.move_to(x, y)
        L = r_.uniform(260, 620)
        for j in range(5):
            ang += r_.uniform(-0.35, 0.35)
            x += math.cos(ang) * L / 5; y += math.sin(ang) * L / 5
            c.line_to(x, y)
        c.set_source_rgba(0, 0, 0, 0.35 * a); c.set_line_width(7); c.stroke_preserve()
        c.set_source_rgba(1, 1, 1, 0.9 * a); c.set_line_width(3); c.stroke()
    for rr in (60, 140):
        c.new_path()
        for k in range(15):
            ang = k / 14 * 2 * math.pi
            q = rr * (1 + 0.25 * r_.uniform(-1, 1))
            (c.move_to if k == 0 else c.line_to)(cx + q * math.cos(ang), cy + q * math.sin(ang))
        c.set_source_rgba(1, 1, 1, 0.75 * a); c.set_line_width(2.5); c.stroke()
    elips(c, cx, cy, 26, 26); c.set_source_rgba(1, 1, 1, 0.8); c.fill()
    c.restore()
    if u < 0.34:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.6 * (1 - (u - 0.24) / 0.1)); c.fill()


# ---------------------------------------------------------------- çekim listesi
# ---------------------------------------------------------------- B15 nesneleri
def gobek(t):
    return 0.0


def yumurta(c, x, y, s=1.0):
    """Yumurtalık + haşlanmış yumurta (x,y = kabın dibi)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 34, 8); dol(c, "#e8d8b8", 3)
    c.move_to(-24, -2); c.curve_to(-22, -26, -16, -34, -14, -38); c.line_to(14, -38); c.curve_to(16, -34, 22, -26, 24, -2)
    c.close_path(); dol(c, "#f2d9a0", 4)
    elips(c, 0, -62, 26, 34); dol(c, "#fffdf6", 4)
    elips(c, -8, -72, 8, 12); c.set_source_rgba(1, 1, 1, 0.8); c.fill()
    c.restore()


def ekmek(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-46, 0); c.line_to(-46, -52); c.curve_to(-56, -68, -30, -84, -8, -80); c.curve_to(14, -86, 54, -70, 46, -52)
    c.line_to(46, 0); c.close_path(); dol(c, "#d9a653", 4)
    c.move_to(-36, -6); c.line_to(-36, -52); c.curve_to(-42, -62, -24, -72, -6, -70); c.curve_to(12, -74, 42, -62, 36, -52); c.line_to(36, -6)
    c.close_path(); c.set_source_rgba(1, 0.93, 0.74, 1); c.fill()
    c.restore()


def pecete(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-58, 0); c.line_to(0, -22); c.line_to(58, 0); c.line_to(0, 22); c.close_path(); dol(c, "#ffffff", 3)
    c.move_to(-58, 0); c.line_to(58, 0); c.move_to(0, -22); c.line_to(0, 22)
    c.set_source_rgba(0.6, 0.7, 0.8, 0.5); c.set_line_width(2); c.stroke()
    c.restore()


def cay_bardagi(c, x, y, s=1.0, dolu=0.85, buhar_=True, t=0.0):
    """Ince belli çay bardağı + tabak (x,y = tabağın üstü)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 4, 44, 9); dol(c, "#ffffff", 3)
    c.move_to(-26, -78); c.curve_to(-22, -52, -15, -40, -17, -8); c.line_to(17, -8); c.curve_to(15, -40, 22, -52, 26, -78); c.close_path()
    c.set_source_rgba(0.9, 0.97, 1, 0.55); c.fill_preserve(); kont(c, 3)
    yy = -78 + 70 * (1 - dolu)
    c.move_to(-24, yy); c.curve_to(-21, yy + 20, -15, -40, -16, -10); c.line_to(16, -10); c.curve_to(15, -40, 21, yy + 20, 24, yy); c.close_path()
    c.set_source_rgba(0.72, 0.18, 0.1, 0.92); c.fill()
    c.move_to(-14, -66); c.line_to(-11, -22); c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(4); c.stroke()
    if buhar_:
        for k in range(2):
            c.move_to(-8 + 16 * k, -86)
            c.curve_to(-18 + 16 * k + 6 * math.sin(t * 3 + k), -110, 2 + 16 * k, -124, -6 + 16 * k + 8 * math.sin(t * 2.4 + k), -146)
            c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(5); c.stroke()
    c.restore()


def kahvalti(c, x, y, s=1.0, t=0.0, yum=True):
    """Tepsi: yumurta, ekmek, peçete, çay."""
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 270, 48); dol(c, "#d9b24a", 5)
    elips(c, 0, -6, 232, 34); c.set_source_rgba(1, 0.95, 0.7, 0.6); c.fill()
    pecete(c, -170, -14, 0.8)
    ekmek(c, -60, -6, 0.9)
    if yum:
        yumurta(c, 60, -10, 1.0)
    cay_bardagi(c, 170, -10, 0.95, 0.85, True, t)
    c.restore()


def saat(c, x, y, r, dk):
    """Duvar saati. dk = gece yarısından beri dakika (04:59 -> 299)."""
    elips(c, x, y, r, r); dol(c, "#ffffff", 6)
    for k in range(12):
        a = k * math.pi / 6
        c.move_to(x + math.sin(a) * r * 0.82, y - math.cos(a) * r * 0.82); c.line_to(x + math.sin(a) * r * 0.94, y - math.cos(a) * r * 0.94)
        c.set_source_rgb(0.1, 0.1, 0.12); c.set_line_width(max(3, r * 0.05)); c.stroke()
    am = (dk % 60) / 60 * 2 * math.pi
    ah = (dk % 720) / 720 * 2 * math.pi
    for a, L, w in ((ah, 0.5, r * 0.09), (am, 0.78, r * 0.06)):
        c.move_to(x, y); c.line_to(x + math.sin(a) * r * L, y - math.cos(a) * r * L)
        c.set_source_rgb(0.1, 0.1, 0.12); c.set_line_width(w); c.set_line_cap(1); c.stroke()
    elips(c, x, y, r * 0.07, r * 0.07); c.set_source_rgb(0.85, 0.1, 0.15); c.fill()


def cay_kulesi(c, x, y, s, t, p=1.0):
    """Lavabodaki bardak piramidi (toplam 38). p: kaç tanesi görünür (0..1)."""
    satir = [10, 9, 8, 7, 4]
    n = 0; toplam = sum(satir); gor = int(toplam * p + 0.5)
    for ri, adet in enumerate(satir):
        for k in range(adet):
            if n >= gor:
                return
            gx = x + (k - (adet - 1) / 2) * 60 * s
            gy = y - ri * 76 * s
            cay_bardagi(c, gx, gy, 0.62 * s, 0.7, False)
            n += 1


def fener(c, x, y, s=1.0, aci=0.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.rectangle(-16, -12, 70, 24); dol(c, "#3a4a63", 4)
    c.move_to(54, -22); c.line_to(86, -34); c.line_to(86, 34); c.line_to(54, 22); c.close_path(); dol(c, "#ffe27a", 4)
    c.restore()


def fener_isik(c, x, y, aci, uz=900, gen=0.32, a=0.55):
    c.save(); c.translate(x, y); c.rotate(aci)
    g = cairo.LinearGradient(80, 0, uz, 0)
    g.add_color_stop_rgba(0, 1, 0.95, 0.6, a); g.add_color_stop_rgba(1, 1, 0.95, 0.6, 0)
    c.move_to(80, 0); c.line_to(uz, -uz * gen); c.line_to(uz, uz * gen); c.close_path(); c.set_source(g); c.fill()
    c.restore()


def bigudi_ve_fener(fener_var=True, el=(150, 120)):
    """Kaynana aksesuarı: saç bigudileri (+ elde el feneri); karakter yerel koordinatı."""
    def ciz_(cc):
        for k in range(7):
            bx = -150 + k * 50; by = -330 + 26 * abs(k - 3) * 0.55
            cc.save(); cc.translate(bx, by); cc.rotate((k - 3) * 0.12)
            cc.rectangle(-17, -26, 34, 52); dol(cc, ("#ff8fb3", "#7fd6ff", "#ffe27a")[k % 3], 4)
            for q in range(3):
                cc.move_to(-17, -14 + q * 14); cc.line_to(17, -14 + q * 14); cc.set_source_rgba(1, 1, 1, 0.55); cc.set_line_width(3); cc.stroke()
            cc.restore()
        if fener_var:
            fener(cc, el[0] - 6, el[1], 1.0, -0.1)
    return ciz_


def W0(k, i):
    return BASLA[k] + _kel(k, i)["start"]


def W1(k, i):
    return BASLA[k] + _kel(k, i)["end"]


def sayac_kutu(c, t, flash=0.0, y=395):
    return


def etiket_kisi(c, t, metin, x, y, renk):
    p = ramp(t, 0.35, 0.5) * (1 - ramp(t, 1.45, 1.6))
    if p <= 0:
        return
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    w_ = c.text_extents(metin).x_advance + 36
    yuv(c, x - w_ / 2, y - 30 - 14 * (1 - p), w_, 54, 27); c.set_source_rgba(*hx(renk, 0.95 * p)); c.fill()
    yazi(c, metin, x, y + 8 - 14 * (1 - p), 34, "#ffffff", 0, p)


# ---------------------------------------------------------------- B17 nesneleri
def vinyet(c, a=0.5):
    g = cairo.RadialGradient(540, 1000, 300, 540, 1000, 1150)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0.02, 0.03, 0.08, a)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()


def sorgu_isigi(c, hx_, a=0.34, t=0.0):
    """Tavandan sarı sorgu lambası konisi, hx_ noktasındaki karaktere düşer."""
    sal = 6 * math.sin(t * 2.3)
    g = cairo.LinearGradient(0, 300, 0, 1500)
    g.add_color_stop_rgba(0, 1, 0.95, 0.6, a); g.add_color_stop_rgba(1, 1, 0.95, 0.6, a * 0.25)
    c.move_to(hx_ - 40 + sal, 300); c.line_to(hx_ + 40 + sal, 300); c.line_to(hx_ + 330, 1560); c.line_to(hx_ - 330, 1560); c.close_path()
    c.set_source(g); c.fill()
    elips(c, hx_ + sal, 1540, 330, 46); c.set_source_rgba(1, 0.95, 0.6, a * 0.7); c.fill()


def panel(c, x, y, w, h, renk="#06263a", a=0.9, kenar="#69e3ff"):
    yuv(c, x, y, w, h, 22); c.set_source_rgba(*hx(renk, a)); c.fill_preserve()
    c.set_source_rgba(*hx(kenar, 0.9)); c.set_line_width(4); c.stroke()


def batarya(c, x, y, s, dolu=0.97, renk="#4ade80"):
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -60, -30, 120, 60, 12); c.set_source_rgba(1, 1, 1, 0.95); c.set_line_width(6); c.stroke()
    c.rectangle(60, -12, 12, 24); c.set_source_rgba(1, 1, 1, 0.95); c.fill()
    yuv(c, -52, -22, 104 * dolu, 44, 8); c.set_source_rgba(*hx(renk)); c.fill()
    c.restore()


def para(c, x, y, s=1.0, rot=0.0, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    elips(c, 0, 0, 46, 46); c.set_source_rgba(*hx("#ffd02a", a)); c.fill_preserve()
    c.set_source_rgba(0.45, 0.3, 0, a); c.set_line_width(6); c.stroke()
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(52)
    e = c.text_extents("₺"); c.move_to(-e.x_advance / 2, 18); c.set_source_rgba(0.45, 0.3, 0, a); c.show_text("₺")
    c.restore()


def maas_zarfi(c, x, y, s=1.0, rot=0.0, a=1.0, yazi_="MAAŞ"):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    yuv(c, -120, -76, 240, 152, 14); c.set_source_rgba(*hx("#f8e7b0", a)); c.fill_preserve()
    c.set_source_rgba(0.35, 0.25, 0.05, a); c.set_line_width(6); c.stroke()
    c.move_to(-120, -70); c.line_to(0, 14); c.line_to(120, -70); c.set_source_rgba(0.35, 0.25, 0.05, a); c.set_line_width(6); c.stroke()
    yazi(c, yazi_, 0, 56, 34, "#7a4a00", 0, a)
    c.restore()


def krem(c, x, y, s=1.0, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -70, -30, 140, 100, 22); c.set_source_rgba(*hx("#ffe3ee", a)); c.fill_preserve(); c.set_source_rgba(0.5, 0.2, 0.3, a); c.set_line_width(6); c.stroke()
    yuv(c, -78, -64, 156, 40, 14); c.set_source_rgba(*hx("#ec4899", a)); c.fill_preserve(); c.set_source_rgba(0.5, 0.1, 0.3, a); c.stroke()
    yazi(c, "KREM", 0, 30, 28, "#b0225f", 0, a)
    c.restore()


def terlik(c, x, y, s=1.0, rot=0.0, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.move_to(-120, 20); c.curve_to(-125, -34, -60, -48, 30, -40); c.curve_to(110, -34, 130, 10, 112, 38)
    c.curve_to(60, 56, -90, 58, -120, 20); c.close_path(); c.set_source_rgba(*hx("#ff8fb1", a)); c.fill_preserve()
    c.set_source_rgba(0.5, 0.1, 0.25, a); c.set_line_width(6); c.stroke()
    c.move_to(-20, -36); c.curve_to(10, -90, 70, -80, 70, -28); c.set_source_rgba(1, 1, 1, a); c.set_line_width(14); c.stroke()
    c.restore()


def pasta(c, x, y, r, dilim, kalan="#cbd5e1"):
    """dilim: [(yüzde, renk)] — saat yönünde, tepeden başlar."""
    elips(c, x, y, r, r); c.set_source_rgba(*hx(kalan)); c.fill()
    a0 = -math.pi / 2
    for pay, renk in dilim:
        if pay <= 0.01:
            continue
        a1 = a0 + 2 * math.pi * pay / 100.0
        c.move_to(x, y); c.arc(x, y, r, a0, a1); c.close_path(); c.set_source_rgba(*hx(renk)); c.fill_preserve()
        c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(5); c.stroke(); a0 = a1
    elips(c, x, y, r, r); c.set_source_rgba(0.1, 0.1, 0.15, 0.9); c.set_line_width(8); c.stroke()


def chip(c, x, y, metin, renk, p):
    if p <= 0:
        return
    c.save(); c.translate(x, y); sc = 0.7 + 0.3 * ease(p) + 0.1 * math.sin(math.pi * min(1, p * 1.3)) * (1 - p); c.scale(sc, sc)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(44)
    w_ = c.text_extents(metin).x_advance + 90
    yuv(c, 0, -46, w_, 92, 46); c.set_source_rgba(*hx(renk, 0.96 * min(1, p * 2))); c.fill()
    elips(c, 46, 0, 18, 18); c.set_source_rgba(1, 1, 1, min(1, p * 2)); c.fill()
    yazi(c, metin, 78, 15, 44, "#ffffff", 0, min(1, p * 2), hiza=0)
    c.restore()


def ofke(c, x, y, s, t):
    """Kızgınlık işaretleri (kırmızı yaylar)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    k = 1 + 0.18 * math.sin(t * 22)
    for a in (-0.6, 0.6):
        c.save(); c.rotate(a); c.scale(k, k)
        c.move_to(-50, -40); c.curve_to(-10, -50, -50, -10, -10, -20)
        c.move_to(-10, -70); c.curve_to(30, -80, -10, -40, 30, -50)
        c.set_source_rgba(0.95, 0.1, 0.1, 0.95); c.set_line_width(12); c.set_line_cap(1); c.stroke(); c.restore()
    c.restore()


SAYFL = (W0("L70", 6), W0("L73", 13))     # sayaç etiketi değişirken yanıp söner


def sayac21(c, t, flash=0.0, y=395):
    if t >= DONGU2:
        et, de, ren = "GELİNİN İŞİ:", "0 İŞ", "#4ade80"; kirm = False
    elif t >= W0("L73", 13):
        et, de, ren = "ÖNERİ:", "2. EVLİLİK", "#ffd02a"; kirm = True
    elif t >= W0("L70", 6):
        et, de, ren = "MAAŞ:", "₺0", "#ff7a7a"; kirm = True
    else:
        n = int(t >= W0("N82", 7)) + int(t >= W0("N82", 11)) + int(t >= W0("N82", 17))
        et, de, ren = "GELİNİN İŞİ:", "%d İŞ" % n, "#4ade80"; kirm = False
    c.save(); c.translate(540, y)
    yuv(c, -420, -44, 840, 88, 44)
    c.set_source_rgba(*hx("#7f1d1d" if kirm else "#0b1a12", 0.9)); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.5 + 0.5 * flash); c.set_line_width(3 + 5 * flash); c.stroke()
    yazi(c, et, -190, 15, 38, "#ffffff", 0)
    yazi(c, de, 160, 22, 54, ren, 0)
    c.restore()


def kanca21(c, t):
    if t >= 3.0:
        return
    a = 1 - ramp(t, 2.7, 3.0)
    for i, (m, y, col, bo) in enumerate((("KOMŞUNUN", 508, "#ffffff", 84), ("GELİNİ", 588, "#ffd02a", 96), ("ÖRNEK ALSANA!", 668, "#ffd02a", 70))):
        p = 0.7 + 0.3 * ease(ramp(t, 0.04 * i, 0.04 * i + 0.1))
        yazi(c, m, 540, y, bo * (0.85 + 0.15 * p), col, 14, a)
    q = ease(ramp(t, 0.3, 0.5)) * a
    if q > 0:
        c.save(); c.translate(540, 742)
        yuv(c, -280, -30, 560, 60, 30); c.set_source_rgba(*hx("#e3162f", 0.92 * q)); c.fill()
        yazi(c, "ROBOT GELİNİN CEVABI ↓", 0, 12, 32, "#ffffff", 0, q)
        c.restore()


# ---------------------------------------------------------------- B18 nesneleri
def liste_kagit(c, x, y, s, t, ac=1.0, rot=0.0):
    """Uzun alışveriş listesi; kalemler konuşmayla belirir."""
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.rectangle(-225, -250, 450, 500); dol(c, "#fff8dc", 5)
    for i in range(7):
        c.move_to(-180, -150 + i * 56); c.line_to(180, -150 + i * 56); c.set_source_rgba(0.55, 0.65, 0.85, 0.5); c.set_line_width(3); c.stroke()
    yazi(c, "ALIŞVERİŞ LİSTESİ", 0, -205, 34, "#7a1d1d", 0, 1.0)
    for i, (ad_, fi, k_) in enumerate((("SAFRAN", "₺1.200", 0), ("TRÜF", "₺1.400", 1), ("ANTRİKOT", "₺2.200", 2))):
        p = ease(ramp(t, W0("N70", k_), W0("N70", k_) + 0.15)) * ac
        if p > 0:
            yazi(c, ad_, -185, -130 + i * 56, 30, "#1e293b", 0, p, hiza=0)
            yazi(c, fi, 190, -130 + i * 56, 30, "#b91c1c", 0, p, hiza=1)
    for i in range(3, 7):
        yuv(c, -175, -156 + i * 56 + 14, 120 + (i * 37) % 80, 10, 5); c.set_source_rgba(0.3, 0.35, 0.5, 0.35 * ac); c.fill()
    c.restore()


def ocak(c, x, y, s, alev=1.0, induksiyon=0.0, t=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-190, -40, 380, 120); dol(c, "#475569", 5)
    c.rectangle(-190, -64, 380, 28); dol(c, "#94a3b8", 4)
    for bx in (-100, 100):
        elips(c, bx, -52, 52, 14); dol(c, "#1e293b", 3)
        if induksiyon > 0:
            for r_ in (44, 30, 16):
                elips(c, bx, -52, r_, r_ * 0.26); c.set_source_rgba(0.3, 0.85, 1, 0.85 * induksiyon); c.set_line_width(4); c.stroke()
        elif alev > 0.02:
            for k in range(7):
                fx_ = bx - 36 + k * 12; hh = (46 + 22 * math.sin(t * 17 + k * 2.1 + bx)) * alev
                c.move_to(fx_ - 7, -54); c.curve_to(fx_ - 6, -54 - hh * 0.5, fx_ + 3, -54 - hh * 0.6, fx_, -54 - hh); c.curve_to(fx_ + 9, -54 - hh * 0.5, fx_ + 8, -54 - 8, fx_ + 7, -54)
                c.close_path(); c.set_source_rgba(*hx("#ff9d1c" if k % 2 else "#ffd23a", 0.95)); c.fill()
    for kx in (-120, -40, 40, 120):
        elips(c, kx, 40, 16, 16); dol(c, "#cbd5e1", 3)
    c.restore()


def cuzdan(c, x, y, s=1.0, rot=0.0, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    yuv(c, -110, -70, 220, 140, 20); c.set_source_rgba(*hx("#7c4a21", a)); c.fill_preserve(); c.set_source_rgba(0.25, 0.12, 0.04, a); c.set_line_width(6); c.stroke()
    yuv(c, 40, -20, 80, 56, 14); c.set_source_rgba(*hx("#d9a653", a)); c.fill_preserve(); c.set_source_rgba(0.25, 0.12, 0.04, a); c.stroke()
    elips(c, 80, 8, 9, 9); c.set_source_rgba(0.25, 0.12, 0.04, a); c.fill()
    c.restore()


def banknot(c, x, y, s=1.0, rot=0.0, a=1.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.rectangle(-60, -32, 120, 64); c.set_source_rgba(*hx("#7fd08a", a)); c.fill_preserve(); c.set_source_rgba(0.1, 0.4, 0.15, a); c.set_line_width(5); c.stroke()
    elips(c, 0, 0, 20, 20); c.set_source_rgba(0.1, 0.4, 0.15, a); c.set_line_width(4); c.stroke()
    yazi(c, "₺", 0, 12, 30, "#14532d", 0, a)
    c.restore()


def firinci(c, x, y, s, t, aglama=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -90, 40, 180, 160, 30); dol(c, "#ffffff", 5)                        # önlük
    elips(c, 0, -20, 86, 92); dol(c, "#f3c9a0", 5)
    yuv(c, -80, -130, 160, 54, 22); dol(c, "#ffffff", 5)                         # şapka
    elips(c, 0, -150, 70, 52); dol(c, "#ffffff", 5)
    for ex in (-32, 32):
        elips(c, ex, -28, 14, 18); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgba(0.1, 0.1, 0.2, 1); c.set_line_width(4); c.stroke()
        elips(c, ex, -24, 6, 8); c.set_source_rgb(0.1, 0.1, 0.2); c.fill()
    c.move_to(-34, 28); c.curve_to(-14, 8, 14, 8, 34, 28); c.set_source_rgba(0.2, 0.05, 0.05, 1); c.set_line_width(6); c.stroke()
    c.move_to(-50, -62); c.line_to(-18, -52); c.move_to(50, -62); c.line_to(18, -52); c.set_source_rgba(0.2, 0.1, 0.05, 1); c.set_line_width(6); c.stroke()
    c.restore()
    for ex in (-32, 32):                                                       # fışkıran gözyaşları
        for i in range(4):
            f = (t * 2.4 + i * 0.25 + (0.1 if ex > 0 else 0)) % 1
            tx = x + ex * s + (ex / 32) * 70 * f * s; ty = y - 20 * s + 230 * f * s * f + 70 * f
            elips(c, tx, ty, 11 * s * aglama, 16 * s * aglama); c.set_source_rgba(0.5, 0.82, 1, 0.95 * (1 - f) * aglama); c.fill()


def komsu(c, x, y, s, t):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-100, 220); c.curve_to(-110, 90, -70, 50, 0, 50); c.curve_to(70, 50, 110, 90, 100, 220); c.close_path(); dol(c, "#8b5cf6", 5)
    elips(c, 0, -20, 74, 82); dol(c, "#f0bf94", 5)
    c.move_to(-76, -34); c.curve_to(-70, -110, 70, -110, 76, -34); c.curve_to(40, -64, -40, -64, -76, -34); c.close_path(); dol(c, "#475569", 5)
    for ex in (-28, 28):
        elips(c, ex, -16, 10, 13); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(0.1, 0.1, 0.2); c.set_line_width(4); c.stroke()
        elips(c, ex + 2, -14, 5, 6); c.set_source_rgb(0.1, 0.1, 0.2); c.fill()
    c.move_to(-26, 24); c.curve_to(-10, 40, 10, 40, 26, 24); c.set_source_rgb(0.4, 0.1, 0.1); c.set_line_width(6); c.stroke()
    c.restore()


def ses_paneli(c, x, y, t, p, t0):
    c.save(); c.translate(x, y); c.scale(0.8 + 0.2 * p, 0.8 + 0.2 * p)
    panel(c, -300, -130, 600, 260, a=0.93 * p)
    yazi(c, "SES KAYDI · 14 KASIM", 0, -80, 34, "#8ff0ff", 0, p, font="DejaVu Sans Mono")
    for i in range(30):
        hh = 8 + 44 * abs(math.sin(i * 0.9 + (t - t0) * 14)) * (0.4 + 0.6 * abs(math.sin(i * 0.37)))
        yuv(c, -250 + i * 17, 10 - hh / 2, 9, hh, 4); c.set_source_rgba(*hx("#4ade80", 0.95 * p)); c.fill()
    c.move_to(-282, -34); c.line_to(-282, -6); c.line_to(-260, -20); c.close_path(); c.set_source_rgba(1, 1, 1, p); c.fill()
    yazi(c, "\"Misafire en iyisini al.\"", 0, 92, 34, "#ffffff", 0, p)
    c.restore()


def zil(c, x, y, s, t, t0):
    c.save(); c.translate(x, y); c.scale(s, s)
    k = 1 + 0.12 * math.sin((t - t0) * 40) * (1 if t >= t0 else 0)
    elips(c, 0, 0, 62 * k, 62 * k); dol(c, "#fde68a", 6)
    elips(c, 0, 0, 30, 30); c.set_source_rgba(0.85, 0.5, 0.1, 1); c.fill()
    for r_ in (86, 112):
        a_ = max(0.0, 0.5 - 0.45 * ((t - t0) * 3 % 1))
        elips(c, 0, 0, r_, r_); c.set_source_rgba(1, 0.9, 0.3, a_); c.set_line_width(6); c.stroke()
    c.restore()


# ---------------------------------------------------------------- B21 nesneleri (komşunun gelini)
def komsu_gelin(c, x, y, s, t, hale=True, yorgun=0.0):
    """Komşunun 'örnek' gelini: sevimli portre; x,y = omuz altı merkezi."""
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 100, 100, 70); dol(c, "#f472b6", 5)                       # gövde
    elips(c, 0, 0, 62, 68); c.set_source_rgb(*hx("#fcd5b0")[:3]); c.fill_preserve(); kont(c, 5)
    c.move_to(-70, 12); c.curve_to(-78, -90, 78, -90, 70, 12); c.curve_to(48, -30, -48, -30, -70, 12)
    c.set_source_rgb(*hx("#db2777")[:3]); c.fill_preserve(); kont(c, 5)  # başörtüsü
    for ex in (-22, 22):
        elips(c, ex, 4, 7, 8 + 4 * yorgun); c.set_source_rgb(0.1, 0.1, 0.15); c.fill()
    if yorgun > 0:
        for ex in (-22, 22):
            c.move_to(ex - 12, 24); c.curve_to(ex, 30, ex, 30, ex + 12, 24); c.set_source_rgba(0.35, 0.3, 0.6, 0.8 * yorgun); c.set_line_width(5); c.stroke()
    c.move_to(-20, 34); c.curve_to(-8, 34 + 22 * (1 - yorgun), 8, 34 + 22 * (1 - yorgun), 20, 34)
    c.set_source_rgb(0.5, 0.1, 0.15); c.set_line_width(6); c.stroke()
    elips(c, -38, 24, 12, 8); c.set_source_rgba(1, 0.4, 0.45, 0.45); c.fill()
    elips(c, 38, 24, 12, 8); c.set_source_rgba(1, 0.4, 0.45, 0.45); c.fill()
    if hale:
        elips(c, 0, -100 + 4 * math.sin(t * 4), 55, 12); c.set_source_rgba(*hx("#ffd02a", 0.95)); c.set_line_width(10); c.stroke()
    c.restore()


def toggle(c, x, y, ac, p=1.0):
    """Açma-kapama düğmesi (x,y merkez)."""
    c.save(); c.translate(x, y)
    yuv(c, -90, -40, 180, 80, 40)
    c.set_source_rgba(*(hx("#16a34a", p) if ac else hx("#dc2626", p))); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, p); c.set_line_width(6); c.stroke()
    elips(c, 50 if ac else -50, 0, 30, 30); c.set_source_rgba(1, 1, 1, p); c.fill()
    c.restore()


# ---------------------------------------------------------------- B19 nesneleri (fal)
def chip_w(c, metin):
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(44)
    return c.text_extents(metin).x_advance + 90


def fal_panel(c, ust, a=1.0, dx=0.0):
    c.save(); c.translate(dx, 0)
    panel(c, 230, 600, 620, 490, a=0.92 * a)
    yazi(c, ust, 540, 662, 36, "#8ff0ff", 0, a, font="DejaVu Sans Mono")
    c.restore()


def telve(c, x, y, r, t, tara=-1.0, tencere_p=0.0):
    """Fincanın içi (üstten): telve lekeleri, istenirse tencere şekli."""
    elips(c, x, y, r, r); dol(c, "#ffffff", 5)
    elips(c, x, y, r * 0.84, r * 0.84); c.set_source_rgb(*hx("#4a2c17")[:3]); c.fill()
    for i, (bx, by, br) in enumerate(((-0.3, -0.35, 0.16), (0.35, -0.2, 0.12), (-0.4, 0.2, 0.1), (0.25, 0.4, 0.15), (0.0, -0.55, 0.08))):
        elips(c, x + bx * r, y + by * r, br * r, br * r * 0.8); c.set_source_rgba(0.18, 0.1, 0.05, 0.9); c.fill()
    if tencere_p > 0:
        c.save(); c.translate(x, y + 6); c.scale(r / 120, r / 120)
        c.move_to(-48, -26); c.line_to(-42, 28); c.curve_to(-30, 40, 30, 40, 42, 28); c.line_to(48, -26); c.close_path()
        c.set_source_rgba(0.95, 0.8, 0.45, tencere_p); c.set_line_width(7); c.stroke()
        c.move_to(-62, -20); c.line_to(-48, -20); c.move_to(62, -20); c.line_to(48, -20)
        c.stroke(); c.restore()
    if tara >= 0:
        yy = y - r + 2 * r * tara
        c.save(); c.rectangle(x - r, y - r, 2 * r, 2 * r); c.clip()
        c.rectangle(x - r, yy - 4, 2 * r, 8); c.set_source_rgba(0.3, 1, 0.8, 0.95); c.fill()
        c.rectangle(x - r, yy - 34, 2 * r, 30); c.set_source_rgba(0.3, 1, 0.8, 0.25); c.fill()
        c.restore()


def kus(c, x, y, s, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 0, 70, 46); c.set_source_rgba(*hx("#8ecae6", a)); c.fill_preserve(); c.set_source_rgba(0.1, 0.1, 0.2, a); c.set_line_width(6); c.stroke()
    elips(c, 62, -36, 28, 28); c.set_source_rgba(*hx("#8ecae6", a)); c.fill_preserve(); c.set_source_rgba(0.1, 0.1, 0.2, a); c.stroke()
    c.move_to(86, -40); c.line_to(120, -30); c.line_to(86, -22); c.close_path(); c.set_source_rgba(*hx("#ffb703", a)); c.fill()
    elips(c, 70, -42, 5, 5); c.set_source_rgba(0, 0, 0, a); c.fill()
    c.move_to(-70, -6); c.line_to(-130, -34); c.line_to(-124, 14); c.close_path(); c.set_source_rgba(*hx("#219ebc", a)); c.fill()
    c.move_to(-20, -6); c.curve_to(-10, -50, 40, -40, 30, -4); c.set_source_rgba(*hx("#219ebc", a)); c.set_line_width(8); c.stroke()
    for lx in (-10, 18):
        c.move_to(lx, 44); c.line_to(lx, 78); c.set_source_rgba(0.1, 0.1, 0.2, a); c.set_line_width(5); c.stroke()
    c.restore()


def takvim(c, x, y, yil):
    c.save(); c.translate(x, y)
    c.rectangle(-180, -150, 360, 300); dol(c, "#ffffff", 6)
    c.rectangle(-180, -150, 360, 70); c.set_source_rgb(*hx("#e3162f")[:3]); c.fill_preserve(); kont(c, 6)
    yazi(c, "TAKVİM", 0, -98, 40, "#ffffff", 0)
    yazi(c, str(yil), 0, 60, 120, "#1e293b", 0)
    c.restore()


def defter(c, x, y, t, t_ler):
    """Komşu defteri: x,y sol-üst."""
    c.save(); c.translate(x, y)
    c.rectangle(0, 0, 460, 400); dol(c, "#fff3c4", 6)
    c.rectangle(0, 0, 36, 400); c.set_source_rgb(*hx("#b45309")[:3]); c.fill()
    yazi(c, "KOMŞU DEFTERİ", 250, 60, 36, "#7a1d1d", 0)
    for i, (m, tt_) in enumerate((("TENCERE: 22 YIL", t_ler[0]), ("KAPAK: 3 YIL", t_ler[1]), ("TABAK: 8 YIL", t_ler[2]))):
        yy = 150 + i * 95
        c.move_to(60, yy + 14); c.line_to(440, yy + 14); c.set_source_rgba(0.4, 0.5, 0.8, 0.5); c.set_line_width(3); c.stroke()
        p = ease(ramp(t, tt_, tt_ + 0.15))
        if p > 0:
            yazi(c, m, 66, yy, 34, "#1e293b", 0, p, hiza=0)
    c.restore()


def defter_mini(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-60, -45, 120, 90); dol(c, "#fff3c4", 4)
    c.rectangle(-60, -45, 14, 90); c.set_source_rgb(*hx("#b45309")[:3]); c.fill()
    c.restore()


# ---------------------------------------------------------------- çekimler
def _sahneler():
    return [("GIRIS", 0.0), ("YEMEK", W0("N82", 5)), ("TEMIZ", W0("N82", 10)), ("ITAAT", W0("N82", 14)),
            ("ANLADIM", BASLA["L70"]), ("ISTAN", W0("L70", 1)), ("PERSONEL", W0("L70", 6)),
            ("SINIR", BASLA["N83"]), ("ORNEK", W0("N83", 3)),
            ("ORNEKALDIM", BASLA["L71"]), ("KOSUL", W0("L71", 2)), ("UZUL", W0("L71", 6)),
            ("DIL", BASLA["N84"]), ("SUS", W0("N84", 6)),
            ("OZELLIK", BASLA["L72"]), ("HAKSIZ", W0("L72", 3)), ("DEVRE", W0("L72", 9)),
            ("DALGA", BASLA["N85"]),
            ("TATLI", BASLA["L73"]), ("HAYRAN", W0("L73", 2)), ("OGLUN", W0("L73", 7)),
            ("SISTEM", W0("L73", 13)), ("IKINCI", W0("L73", 15)), ("ALARM", DONGU)]


_SAH = None


def cekim(t):
    global _SAH
    if _SAH is None:
        _SAH = _sahneler()
    if t >= DONGU2:
        return "GIRIS"
    ad = "GIRIS"
    for a_, ts in _SAH:
        if t >= ts - 0.05:
            ad = a_
    return ad


def _cekim_bas(t):
    ad = cekim(t); a = t
    while a > 0 and cekim(a - 0.02) == ad:
        a -= 0.02
    return a


def _zemin(c, t, karart=0.18):
    mekan(c, "mutfak", 300, karart=karart)


def _nz(t, ifade, **kw):
    nk = _k(t, "N")
    return st(ifade, t, nk, "n", bak=kw.pop("bak", (0.8, 0.1)), eller=kw.pop("eller", {"sol": (-98, 240), "sag": (98, 240)}),
              el_sol=kw.pop("el_sol", "acik"), el_sag=kw.pop("el_sag", "acik"), **kw)


def _ln(t, ifade="sakin", **kw):
    lk = _k(t, "L")
    return st(ifade, t, lk, "lina", bak=kw.pop("bak", (-0.8, 0.1)),
              eller=kw.pop("eller", {"sol": (-75, 200), "sag": (75, 200)}), el_sol="acik", el_sag="acik", **kw)


def _nazife(c, t, ifade, x=300, y=1180, s=1.2, **kw):
    ciz(c, "nazife", x, y, s, _nz(t, ifade, **kw), t, golge=False)


def _lina(c, t, ifade, x=880, y=1180, s=1.1, **kw):
    ciz(c, "lina", x, y, s, _ln(t, ifade, **kw), t, golge=False)


def _sat(c, y, metin, renk, p):
    chip(c, 280, y, metin, renk, p)


def c_sahne(c, t):
    ad = cekim(t)
    t0 = _cekim_bas(t)
    if t >= DONGU2:
        t = t - DONGU2; ad = "GIRIS"; t0 = 0.0
    yav = t - t0
    if ad == "GIRIS":                                              # komşunun gelinine bak!
        _zemin(c, t, 0.3)
        zoom(c, 1.0 + 0.03 * ease(ramp(t, 0.1, 1.8)), 540, 1100)
        _nazife(c, t, "gulumse", 230, 1190, 1.15, bak=(0.9, 0.1), eller={"sol": (-98, 240), "sag": (190, 80)}, el_sag="isaret")
        komsu_gelin(c, 690, 1010, 1.15, t)
        _lina(c, t, "sakin", 990, 1200, 0.85, bak=(-0.9, 0.1))
        vinyet(c, 0.35)
    elif ad == "YEMEK":                                            # kadın hem yemek yapıyor
        _zemin(c, t, 0.3)
        yakinlas(c, t, t0, 1.08, 540, 1100, 0.2)
        _nazife(c, t, "gulumse", 220, 1190, 1.15, bak=(0.9, 0.1), eller={"sol": (-98, 240), "sag": (170, 110)})
        komsu_gelin(c, 700, 1010, 1.0, t)
        _lina(c, t, "sakin", 990, 1200, 0.85, bak=(-0.9, 0.1))
        vinyet(c, 0.3)
        tencere(c, 760, 1180, 0.35, t)
        _sat(c, 790, "YEMEK ✓", "#16a34a", ramp(t, W0("N82", 7), W0("N82", 7) + 0.18))
    elif ad == "TEMIZ":                                            # hem evi temizliyor
        _zemin(c, t, 0.3)
        zoom(c, 1.0 + 0.04 * yav, 540, 1100)
        _nazife(c, t, "gulumse", 220, 1190, 1.15, bak=(0.9, 0.1), eller={"sol": (-98, 240), "sag": (170, 110)})
        komsu_gelin(c, 700, 1010, 1.0, t)
        _lina(c, t, "sakin", 990, 1200, 0.85, bak=(-0.9, 0.1))
        vinyet(c, 0.3)
        _sat(c, 790, "YEMEK ✓", "#16a34a", 1.0)
        _sat(c, 900, "TEMİZLİK ✓", "#16a34a", ramp(t, W0("N82", 11), W0("N82", 11) + 0.18))
    elif ad == "ITAAT":                                            # bir dediğini iki etmiyor
        _zemin(c, t, 0.3)
        yakinlas(c, t, t0, 1.18, 330, 1050, 0.2)
        _nazife(c, t, "gulumse", 300, 1180, 1.3, bak=(0.9, 0.1), eller={"sol": (-98, 240), "sag": (150, 110)}, bas_aci=-3)
        _lina(c, t, "sakin", 980, 1200, 0.9, bak=(-0.9, 0.1))
        vinyet(c, 0.3)
        _sat(c, 790, "YEMEK ✓", "#16a34a", 1.0)
        _sat(c, 900, "TEMİZLİK ✓", "#16a34a", 1.0)
        _sat(c, 1010, "İTAAT ✓", "#16a34a", ramp(t, W0("N82", 17), W0("N82", 17) + 0.18))
    elif ad == "ANLADIM":                                          # anladım
        _zemin(c, t, 0.35)
        yakinlas(c, t, t0, 1.25, 820, 1100, 0.2)
        _nazife(c, t, "gulumse", 140, 1190, 0.95, bak=(0.9, 0.1))
        _lina(c, t, "sakin", 790, 1200, 1.4, bak=(-0.3, 0.1))
        vinyet(c, 0.35)
    elif ad == "ISTAN":                                            # komşunuzun gelini tam zamanlı ev personeli
        _zemin(c, t, 0.55)
        hud(c, t, "LİN-4 · İŞ TANIMI")
        _nazife(c, t, "gulumse", 120, 1190, 0.95, bak=(0.9, 0.2))
        _lina(c, t, "sakin", 960, 1200, 0.95, bak=(-0.9, 0.1))
        fal_panel(c, "İŞ TANIMI")
        chip(c, 270, 770, "AŞÇI ✓", "#16a34a", ramp(t, W0("L70", 1), W0("L70", 1) + 0.15))
        chip(c, 270, 880, "TEMİZLİKÇİ ✓", "#16a34a", ramp(t, W0("L70", 3), W0("L70", 3) + 0.15))
        chip(c, 270, 990, "TAM ZAMANLI ✓", "#16a34a", ramp(t, W0("L70", 4), W0("L70", 4) + 0.15))
    elif ad == "PERSONEL":                                         # ev personeli olarak çalışıyor demek
        _zemin(c, t, 0.4)
        sars(c, t, t0, 0.3, 5)
        _nazife(c, t, "saskin", 200, 1190, 1.1, bak=(0.9, 0.1))
        _lina(c, t, "sakin", 900, 1200, 1.1, bak=(-0.9, 0.1))
        vinyet(c, 0.35)
        damga(c, "PERSONEL!", 540, 820, W0("L70", 6), t, "#ffd02a", 96, -0.06)
    elif ad == "SINIR":                                            # ne personeli kızım?
        _zemin(c, t, 0.3)
        sars(c, t, t0, 0.4, 9)
        yakinlas(c, t, t0, 1.3, 380, 1050, 0.12)
        _nazife(c, t, "kizgin", 340, 1170, 1.3, bak=(0.9, 0.1), eller={"sol": (-60, 170), "sag": (150, 120)}, el_sag="isaret", bas_aci=-4 + 3 * math.sin(t * 20))
        _lina(c, t, "sakin", 960, 1200, 1.0)
        vinyet(c, 0.35)
        damga(c, "NE PERSONELİ?!", 540, 800, W0("N83", 0), t, "#ff2a2a", 64, -0.07)
    elif ad == "ORNEK":                                            # kadın gelin işte, sen de örnek al
        _zemin(c, t, 0.3)
        zoom(c, 1.0 + 0.04 * yav, 540, 1050)
        _nazife(c, t, "kizgin", 250, 1180, 1.2, bak=(0.9, 0.1), eller={"sol": (-98, 240), "sag": (190, 70)}, el_sag="isaret", bas_aci=-4)
        komsu_gelin(c, 690, 1020, 0.9, t)
        _lina(c, t, "sakin", 990, 1200, 0.85, bak=(-0.9, 0.1))
        vinyet(c, 0.3)
        chip(c, 280, 800, "ÖRNEK AL!", "#f59e0b", ramp(t, W0("N83", 9), W0("N83", 9) + 0.18))
    elif ad == "ORNEKALDIM":                                       # örnek aldım
        _zemin(c, t, 0.35)
        yakinlas(c, t, t0, 1.2, 820, 1100, 0.2)
        _nazife(c, t, "saskin", 140, 1190, 0.95, bak=(0.9, 0.1))
        _lina(c, t, "gulumse", 790, 1200, 1.4, bak=(-0.3, 0.1))
        vinyet(c, 0.35)
        chip(c, 140, 800, "ÖRNEK ALINDI ✓", "#16a34a", ramp(t, W0("L71", 1), W0("L71", 1) + 0.15))
    elif ad == "KOSUL":                                            # çalışma koşullarını incelediğimde
        _zemin(c, t, 0.55)
        hud(c, t, "LİN-4 · İNCELEME")
        _nazife(c, t, "saskin", 120, 1190, 0.95, bak=(0.9, 0.2))
        _lina(c, t, "sakin", 960, 1200, 0.95, bak=(-0.9, 0.1))
        fal_panel(c, "ÇALIŞMA KOŞULLARI")
        chip(c, 270, 770, "MESAİ: 24 SAAT", "#dc2626", ramp(t, W0("L71", 3), W0("L71", 3) + 0.15))
        chip(c, 270, 880, "İZİN: 0 GÜN", "#dc2626", ramp(t, W0("L71", 4), W0("L71", 4) + 0.15))
        chip(c, 270, 990, "MAAŞ: ₺0", "#dc2626", ramp(t, W0("L71", 5), W0("L71", 5) + 0.15))
    elif ad == "UZUL":                                             # kendisi için oldukça üzülüyorum
        _zemin(c, t, 0.45)
        zoom(c, 1.0 + 0.05 * yav, 600, 1100)
        _nazife(c, t, "saskin", 200, 1190, 1.0, bak=(0.9, 0.1))
        komsu_gelin(c, 640, 1040, 0.9, t, hale=False, yorgun=ease(ramp(t, t0, t0 + 0.5)))
        _lina(c, t, "uzgun", 950, 1200, 1.1, bak=(-0.6, 0.2))
        vinyet(c, 0.4)
        chip(c, 280, 800, "ÜZÜLÜYORUM", "#2563eb", ramp(t, W0("L71", 9), W0("L71", 9) + 0.2))
    elif ad == "DIL":                                              # senin dilin de pek uzadı ha
        _zemin(c, t, 0.3)
        sars(c, t, t0, 0.4, 9)
        yakinlas(c, t, t0, 1.3, 380, 1050, 0.12)
        _nazife(c, t, "kizgin", 340, 1170, 1.3, bak=(0.9, 0.1), eller={"sol": (-60, 170), "sag": (150, 120)}, el_sag="isaret", el_sol="yumruk", bas_aci=-4 + 3 * math.sin(t * 20))
        _lina(c, t, "sakin", 960, 1200, 1.0)
        vinyet(c, 0.35)
        damga(c, "DİLİN UZADI!", 540, 800, W0("N84", 3), t, "#ff2a2a", 70, -0.07)
    elif ad == "SUS":                                              # biraz susmayı öğren
        _zemin(c, t, 0.3)
        zoom(c, 1.0 + 0.05 * yav, 540, 1050)
        _nazife(c, t, "kizgin", 250, 1180, 1.2, bak=(0.9, 0.1), eller={"sol": (-98, 240), "sag": (190, 70)}, el_sag="isaret", bas_aci=-4)
        _lina(c, t, "sakin", 900, 1200, 1.0, bak=(-0.9, 0.1))
        vinyet(c, 0.3)
        damga(c, "SUS!", 560, 820, W0("N84", 7), t, "#ffd02a", 110, -0.06)
    elif ad == "OZELLIK":                                          # susma özelliğim mevcut
        _zemin(c, t, 0.5)
        yakinlas(c, t, t0, 1.15, 760, 1100, 0.2)
        _nazife(c, t, "kizgin", 130, 1190, 0.95, bak=(0.9, 0.1))
        _lina(c, t, "sakin", 760, 1200, 1.35, bak=(-0.4, 0.1))
        vinyet(c, 0.4)
        toggle(c, 400, 760, True, ramp(t, W0("L72", 0), W0("L72", 0) + 0.2))
        chip(c, 230, 850, "SUSMA: MEVCUT", "#16a34a", ramp(t, W0("L72", 2), W0("L72", 2) + 0.18))
    elif ad == "HAKSIZ":                                           # haksız karşılaştırma algılandığında
        _zemin(c, t, 0.55)
        hud(c, t, "LİN-4 · TARAMA")
        _nazife(c, t, "kizgin", 120, 1190, 0.95, bak=(0.9, 0.2))
        _lina(c, t, "sakin", 960, 1200, 0.95, bak=(-0.9, 0.1))
        fal_panel(c, "KARŞILAŞTIRMA TARANIYOR")
        p = ease(ramp(t, t0 + 0.05, W1("L72", 6)))
        yuv(c, 290, 800, 500, 28, 14); c.set_source_rgba(0.1, 0.2, 0.3, 0.9); c.fill()
        yuv(c, 290, 800, max(1, 500 * p), 28, 14); c.set_source_rgba(*hx("#4ade80")); c.fill()
        q = ramp(t, W0("L72", 6), W0("L72", 6) + 0.15)
        if q > 0:
            yazi(c, "HAKSIZ ⚠", 540, 960, 90, "#ff4a4a", 12, q)
    elif ad == "DEVRE":                                            # otomatik olarak devre dışı kalıyor
        _zemin(c, t, 0.45)
        sars(c, t, t0, 0.3, 5)
        _nazife(c, t, "saskin", 200, 1190, 1.1, bak=(0.9, 0.1))
        _lina(c, t, "sakin", 900, 1200, 1.1, bak=(-0.9, 0.1))
        vinyet(c, 0.35)
        toggle(c, 540, 740, False, ramp(t, W0("L72", 9), W0("L72", 9) + 0.15))
        chip(c, 170, 830, "SUSMA: KAPALI ✗", "#dc2626", ramp(t, W0("L72", 10), W0("L72", 10) + 0.18))
    elif ad == "DALGA":                                            # sen benimle dalga mı geçiyorsun
        _zemin(c, t, 0.3)
        sars(c, t, t0, 0.5, 10)
        yakinlas(c, t, t0, 1.4, 380, 1000, 0.12)
        _nazife(c, t, "kizgin", 340, 1170, 1.4, bak=(0.9, 0.1), eller={"sol": (-60, 170), "sag": (150, 120)}, el_sag="isaret", el_sol="yumruk", bas_aci=-4 + 3 * math.sin(t * 22))
        _lina(c, t, "gulumse", 960, 1200, 1.0)
        vinyet(c, 0.4)
        damga(c, "DALGA MI?!", 540, 800, W0("N85", 2), t, "#ff2a2a", 76, -0.07)
    elif ad == "TATLI":                                            # hayır anneciğim
        _zemin(c, t, 0.35)
        yakinlas(c, t, t0, 1.25, 820, 1100, 0.2)
        _nazife(c, t, "kizgin", 140, 1190, 0.95, bak=(0.9, 0.1))
        _lina(c, t, "gulumse", 790, 1200, 1.4, bak=(-0.3, 0.1))
        vinyet(c, 0.35)
    elif ad == "HAYRAN":                                           # komşunun gelinine hayranlığınızı görünce
        _zemin(c, t, 0.35)
        zoom(c, 1.0 + 0.03 * yav, 540, 1100)
        _nazife(c, t, "gulumse", 230, 1190, 1.1, bak=(0.9, 0.1), eller={"sol": (-98, 240), "sag": (170, 110)})
        komsu_gelin(c, 690, 1020, 0.95, t)
        _lina(c, t, "gulumse", 990, 1200, 0.85, bak=(-0.9, 0.1))
        vinyet(c, 0.3)
        chip(c, 280, 800, "HAYRANLIK ♥", "#db2777", ramp(t, W0("L73", 5), W0("L73", 5) + 0.18))
    elif ad == "OGLUN":                                            # oğlunuza da onu almanız gerektiğini düşündüm
        _zemin(c, t, 0.4)
        zoom(c, 1.0 + 0.04 * yav, 540, 1100)
        _nazife(c, t, "saskin", 200, 1190, 1.1, bak=(0.9, 0.1))
        _lina(c, t, "gulumse", 900, 1200, 1.1, bak=(-0.9, 0.1))
        vinyet(c, 0.35)
        chip(c, 300, 790, "OĞLUNUZ", "#2563eb", ramp(t, W0("L73", 7), W0("L73", 7) + 0.18))
        chip(c, 300, 900, "+ YENİ GELİN", "#db2777", ramp(t, W0("L73", 10), W0("L73", 10) + 0.18))
    elif ad == "SISTEM":                                           # sistem önerisi
        _zemin(c, t, 0.55)
        hud(c, t, "LİN-4 · SİSTEM")
        _nazife(c, t, "saskin", 120, 1190, 0.95, bak=(0.9, 0.2))
        _lina(c, t, "gulumse", 960, 1200, 0.95, bak=(-0.9, 0.1))
        fal_panel(c, "SİSTEM ÖNERİSİ")
        p = ease(ramp(t, t0 + 0.05, W0("L73", 15)))
        yuv(c, 290, 880, 500, 28, 14); c.set_source_rgba(0.1, 0.2, 0.3, 0.9); c.fill()
        yuv(c, 290, 880, max(1, 500 * p), 28, 14); c.set_source_rgba(*hx("#4ade80")); c.fill()
    elif ad == "IKINCI":                                           # ikinci evlilik!
        _zemin(c, t, 0.4)
        sars(c, t, t0, 0.4, 8)
        zoom(c, 1.0 + 0.05 * yav, 540, 1100)
        _nazife(c, t, "panik", 200, 1190, 1.1, bak=(0.9, 0.1), eller={"sol": (-60, 290), "sag": (60, 290)})
        _lina(c, t, "gulumse", 900, 1200, 1.1, bak=(-0.9, 0.1))
        vinyet(c, 0.35)
        damga(c, "2. EVLİLİK!", 540, 820, W0("L73", 15), t, "#ffd02a", 100, -0.06)
    elif ad == "ALARM":                                            # kaynana şok, Lina tatlı
        _zemin(c, t, 0.4)
        u = t - DONGU
        zoom(c, 1.06 + 0.04 * u, 540, 1100)
        _nazife(c, t, "panik", 300, 1235, 1.2, bak=(0.9, 0.1), eller={"sol": (-60, 290), "sag": (60, 290)})
        _lina(c, t, "gulumse", 900, 1250, 1.1, bak=(-0.9, 0.1))
        vinyet(c, 0.4)


def B_(k):
    return BASLA[k]




# ---------------------------------------------------------------- ses efektleri (B13)
def kalp(d, bpm=78):
    x = np.zeros(_n(d)); per = 60 / bpm
    for i in range(int(d / per) + 1):
        for j, g in ((0, 1.0), (0.18, 0.7)):
            n0 = _n(i * per + j)
            y = bas_vurus(55, 0.25) * g
            x[n0:n0 + len(y)] += y[:max(0, len(x) - n0)][:len(y)]
    return x


def lastik_cit():
    t = tt(0.12)
    x = S.bp(gurultu(0.12), 600, 4000) * np.exp(-t / 0.02) + np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.04) * 0.6
    return x / np.abs(x).max() * 0.8


def lazer_ses(d=0.4):
    t = tt(d)
    f = 1800 - 1200 * t / d
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 + np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR) * 0.3
    x *= np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.05)
    return S.lp(x, 6000) * 0.7


def gicirti(d=0.5):
    """Sandalye gıcırtısı."""
    t = tt(d)
    f = 420 + 160 * np.sin(2 * np.pi * 3 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 37 * t)))
    x = S.bp(x + 0.3 * gurultu(d), 300, 3000) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.08)
    return x / np.abs(x).max() * 0.7


def oksuruk():
    x = np.zeros(_n(0.9))
    for t0 in (0.0, 0.3, 0.55):
        t = tt(0.18); y = S.bp(gurultu(0.18), 300, 2500) * np.exp(-t / 0.06) * np.minimum(1, t / 0.005)
        n0 = _n(t0); x[n0:n0 + len(y)] += y[:len(x) - n0]
    return x / np.abs(x).max() * 0.7


# ---------------------------------------------------------------- ekran üstü katmanlar
def takip_kutu(c, t, TAKIP=TAKIP):
    """Küçük takip hatırlatması: sağ üstte, 1,5 sn."""
    p = ramp(t, TAKIP, TAKIP + 0.15) * (1 - ramp(t, TAKIP + 1.85, TAKIP + 2.0))
    if p <= 0:
        return
    tik = t >= TAKIP + 0.75
    pop = 1 + 0.18 * math.sin(math.pi * ramp(t, TAKIP + 0.75, TAKIP + 0.95))
    c.save(); c.translate(770 + 300 * (1 - ease(p)), 495); c.scale(1.25 * pop, 1.25 * pop)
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
    c.save(); c.translate(150, 1150); c.scale(pop * 1.5, pop * 1.5)
    c.move_to(0, 14); c.curve_to(-34, -10, -18, -38, 0, -20); c.curve_to(18, -38, 34, -10, 0, 14)
    c.set_source_rgba(1, 1, 1, 0.9 * p); c.set_line_width(5); c.stroke_preserve()
    c.set_source_rgba(1, 0.15, 0.3, p * dol_); c.fill()
    c.restore()
    q = ramp(t, t0 + 0.1, t0 + 0.35)                                          # parmak iki kez dokunur
    dy = 30 * abs(math.sin(math.pi * 2 * q))
    c.save(); c.translate(185, 1205 + dy)
    elips(c, 0, 0, 22, 30); c.set_source_rgba(1, 0.86, 0.75, 0.9 * p); c.fill_preserve(); c.set_source_rgba(0, 0, 0, 0.5 * p); c.set_line_width(3); c.stroke()
    c.restore()
    if dol_ > 0:
        yazi(c, "+1", 230, 1090 - 40 * dol_, 34, "#ff4d6d", 4, p * dol_)


def son_takip(c, t):
    """Sonda büyük takip butonu: kaynana dinlerken ortada belirir, parmak basar."""
    t0 = DONGU + 0.05
    p = ease(ramp(t, t0, t0 + 0.2)) * (1 - ramp(t, DONGU2 - 0.15, DONGU2))
    if p <= 0:
        return
    bas = t0 + 0.65
    tik = t >= bas
    pop = 1 + 0.25 * math.sin(math.pi * ramp(t, t0, t0 + 0.3)) + 0.15 * math.sin(math.pi * ramp(t, bas, bas + 0.2))
    yazi(c, "Sizin evde de", 540, 1128, 46, "#ffd6e0", 10, p)
    yazi(c, "örnek gelin var mı?", 540, 1186, 46, "#ffd6e0", 10, p)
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
        yuv(c, -380, -50, 760, 100, 50); c.set_source_rgba(*hx("#e3162f", q)); c.fill()
        yazi(c, "BÖLÜM 21 · KOMŞUNUN GELİNİ", 0, 14, 38, "#ffffff", 0, q)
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


def kare(t, hook=False, altsiz=False, gum_t=None):
    s = M.yuzey()
    c = cairo.Context(s)
    c.save()
    c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
    ph = 2 * math.pi * t / TOPLAM                                     # el kamerası
    c.translate(-W / 2 + 5 * math.sin(ph * 4) + 2 * math.sin(ph * 14), -H / 2 + 4 * math.sin(ph * 6 + 1))
    c_sahne(c, t)
    c.restore()
    ad = cekim(t)
    if t >= 0.1 and t < DONGU2 and cekim(t - 0.1) != ad:              # çekim geçişi: savrulma (yazılardan önce)
        import cv2
        s.flush()
        t0 = _cekim_bas(t); p = min(1, (t - t0) / 0.08)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        w_ = int(70 * (1 - p) ** 1.5) * 2 + 1
        b = cv2.blur(a, (w_, 1))
        b = np.roll(b, int((1 if int(t0 * 10) % 2 else -1) * 90 * (1 - p) ** 2), axis=1)
        a[:] = b; s.mark_dirty()
        c = cairo.Context(s)
    tl = t if t < DONGU2 else t - DONGU2                              # döngü karesi = ilk kare
    kanca21(c, tl)
    if t < SKOR1 - 0.3 or t >= DONGU2:
        fl = 0.0
        for z in SAYFL:
            if 0 <= t - z < 0.25:
                fl = 1.0
        sayac21(c, t, fl)
    elif t < SONKAPI:
        skor_tabela(c, t)
    if t < DONGU2:
        c_ust(c, t, hook)
    if not altsiz:
        altyazi(c, t)
    filigran(c)
    return s


def kare_final(t):
    return kare(t)


TOPLAM2 = TOPLAM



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


def cam_catlak():
    t = tt(0.5)
    x = S.bp(gurultu(0.5), 2500, 11000) * np.exp(-t / 0.05) * 1.0
    for k, t0 in enumerate((0.0, 0.03, 0.07, 0.12, 0.2)):
        n0 = _n(t0); tk = tt(0.03)
        y = np.sin(2 * np.pi * (3200 + 700 * k) * tk) * np.exp(-tk / 0.006)
        x[n0:n0 + len(y)] += y * (0.8 - 0.12 * k)
    return x / np.abs(x).max() * 0.85


def kumas_gerilme(d=0.9):
    t = tt(d)
    f = 140 + 90 * (t / d)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * t)))
    x = S.bp(x + 0.5 * gurultu(d), 150, 2500) * np.minimum(1, t / 0.1) * np.minimum(1, (d - t) / 0.05)
    return x / np.abs(x).max() * 0.6


def miks(yol):
    m = Miks2(TOPLAM + 0.6)
    sfx = lambda x, t0, g=1.0, pan=0.0: m.put(m.sfx, x, t0, g, pan)  # noqa: E731
    muz = lambda x, t0, g=1.0: m.put(m.muz, x, t0, g)  # noqa: E731
    muz(kes(dongu("muzik_sitcom", TOPLAM), TOPLAM, 0.3), 0.0, 0.09)
    sfx(kes(dongu("mutfak_amb", TOPLAM), TOPLAM, 0.3), 0.0, 0.07)
    for a_, g_ in _sahneler()[1:-1]:
        sfx(fx("mendil_whoosh"), g_ - 0.12, 0.15)
    sfx(fx("crash_zoom"), 0.05, 0.22)
    for i in (7, 11, 17):
        sfx(fx("kasa_ching"), W0("N82", i), 0.22)
    sfx(fx("ekran_ac"), W0("L70", 1) - 0.05, 0.25)
    for i in (1, 3, 4):
        sfx(fx("kayit_bip"), W0("L70", i), 0.2)
    sfx(fx("dun_dun"), W0("L70", 6), 0.25)
    sfx(fx("rimshot"), W1("L70", 9) - 0.05, 0.3)
    sfx(fx("seyirci_kahkaha2"), W1("L70", 9) + 0.05, 0.3)
    sfx(fx("sus_vurus"), BASLA["N83"] + 0.05, 0.25)
    sfx(fx("kasa_ching"), W0("N83", 9), 0.2)
    sfx(fx("kayit_bip"), W0("L71", 1), 0.2)
    sfx(fx("ekran_ac"), W0("L71", 2) - 0.05, 0.25)
    for i in (3, 4, 5):
        sfx(fx("reddedildi"), W0("L71", i) + 0.02, 0.25)
    sfx(fx("seyirci_ooo"), W1("L71", 9), 0.3)
    sfx(fx("sus_vurus"), BASLA["N84"] + 0.05, 0.25)
    sfx(fx("sus_vurus"), W0("N84", 7), 0.25)
    sfx(fx("kart_gecis"), TAKIP, 0.3)
    sfx(fx("takip_bip"), TAKIP + 0.75, 0.5)
    sfx(fx("altin_ting"), W0("L72", 2), 0.25)
    sfx(fx("hud_tarama"), W0("L72", 3), 0.3)
    sfx(buzzer(0.4), W0("L72", 6), 0.3)
    sfx(fx("reddedildi"), W0("L72", 10), 0.3)
    sfx(fx("rimshot"), W1("L72", 11) - 0.05, 0.3)
    sfx(fx("seyirci_ooo"), W1("L72", 11) + 0.05, 0.3)
    sfx(fx("sus_vurus"), BASLA["N85"] + 0.05, 0.3)
    sfx(fx("altin_ting"), W0("L73", 5), 0.25)
    sfx(fx("kasa_ching"), W0("L73", 10), 0.22)
    sfx(fx("ekran_ac"), W0("L73", 13) - 0.05, 0.25)
    sfx(fx("hud_tarama"), W0("L73", 13), 0.3)
    sfx(fx("dun_dun"), W0("L73", 15), 0.3)
    sfx(fx("rimshot"), W1("L73", 16) - 0.05, 0.4)
    sfx(fx("seyirci_kahkaha2"), W1("L73", 16) + 0.02, 0.45)
    sfx(fx("altin_ting"), SKOR1, 0.35)
    sfx(fx("seyirci_alkis"), SKOR1 + 0.1, 0.3)
    sfx(fx("sinsi_muzik"), DONGU, 0.2)
    sfx(fx("kayma_surukle"), DONGU + 0.15, 0.25)
    sfx(fx("takip_bip"), DONGU + 0.6, 0.45)
    for k, t0 in BASLA.items():
        m.ses(vox(k), t0, 1.0)
    m.yaz(yol)


def miks_final(yol, tam_wav):
    import shutil
    shutil.copy(tam_wav, yol)



def _kare_bytes(i):
    s_ = kare_final(i / FPS); s_.flush()
    return bytes(M.surf_np(s_))


def kare_sirali(kare_fn, toplam, cikti):
    """Kareler paralel üretilir, tek ffmpeg'e sırayla yazılır (kare kaybı yok)."""
    from multiprocessing import Pool
    n = int(round(toplam * FPS))
    p_ = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", cikti],
                          stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b_ in pool.imap(_kare_bytes, range(n), chunksize=4):
            p_.stdin.write(b_)
    p_.stdin.close(); p_.wait()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    d = os.path.join(HERE, "kontrol"); os.makedirs(d, exist_ok=True)
    if cmd == "still":
        for t_ in sys.argv[2:]:
            kare(float(t_)).write_to_png(os.path.join(d, "k_%05.2f.png" % float(t_)))
    elif cmd == "still2":
        for t_ in sys.argv[2:]:
            kare_final(float(t_)).write_to_png(os.path.join(d, "f_%05.2f.png" % float(t_)))
    elif cmd == "plan":
        print({k: round(v, 2) for k, v in BASLA.items()})
        print({k: round(v, 2) for k, v in _E.items() if isinstance(v, float)}, "TOPLAM2", round(TOPLAM2, 2))
    elif cmd == "render":
        os.makedirs(RENDER, exist_ok=True)
        tam = os.path.join(RENDER, "ses_tam.wav"); miks(tam)
        ses = os.path.join(RENDER, "ses.wav"); miks_final(ses, tam)
        ham = os.path.join(RENDER, "_ham.mp4")
        kare_sirali(kare_final, TOPLAM2, ham)
        cik = os.path.join(RENDER, "ROBOT_GELIN_B21.mp4")
        o = subprocess.run(["ffmpeg", "-hide_banner", "-i", ses, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        olc_I = float([ln for ln in o.splitlines() if ln.strip().startswith("I:")][-1].split()[1])
        kaz = -13.8 - olc_I
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "volume=%.2fdB,alimiter=limit=0.89:level=false" % kaz,
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-t", "%.3f" % (round(TOPLAM2 * FPS) / FPS), cik], check=True)
        os.remove(ham); os.remove(tam)
        print(cik)
