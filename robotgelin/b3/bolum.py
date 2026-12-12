"""ROBOT GELİN – Bölüm 3 "Mıknatıs".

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
    "N12": ["Gel bakalım teneke gelin...", "bu sefer kaçışın yok."],
    "L13": ["Anneciğim,", "o elinizdeki mıknatıs mı?"],
    "N13": ["Yok kızım...", "masaj aleti."],
    "L14": ["Gövdem titanyum ve plastik.", "Manyetik değilim."],
    "N14": ["Aaa! Bileziklerim!", "Kolum gidiyor!"],
    "L15": ["Gerçek altın mıknatısa yapışmaz.", "Bilezikleriniz sahte."],
    "N15": ["Kırk yıllık düğün bileziklerim!", "Mehmet!!"],
    "M04": ["Ne oldu anne?!"],
    "N16": ["Baban bana düğünde çakma bilezik takmış!"],
    "M05": ["Babam hep", "'kuyumcu tanıdık' derdi..."],
    "L16": ["Üzülmeyin anneciğim.", "Gerçek altınlarınızı buldum.", "Yatağınızın altında, çorabın içinde."],
    "N17": ["SUS!"],
    "M06": ["Anne?!"],
}
SIRA = list(LINES)


def _sure0(k):
    import wave
    w = wave.open(os.path.join(VP, k + ".wav")); return w.getnframes() / w.getframerate()


def _bos0(k):
    return json.load(open(os.path.join(VP, "bosluk.json")))[k]


def _plan():
    B, E = {}, {}
    son = lambda k: B[k] + _sure0(k)  # noqa: E731
    E["MUTFAK"] = 0.0
    B["N12"] = 0.3
    B["L13"] = son("N12") + 0.15; E["TARA"] = B["L13"] - 0.25
    B["N13"] = son("L13") + 0.1
    E["SARJ"] = son("N13") + 0.5                       # ba-dum-tss + gülme, sonra mıknatıs şarj olur
    E["DUGME"] = E["SARJ"] + 0.75
    E["UCUS"] = E["DUGME"] + 0.18; E["TONK"] = E["DUGME"] + 0.85; E["KAPI"] = E["DUGME"] + 0.35
    E["FRZ"] = 0.55                                   # tencere çarpınca görüntü donar
    B["L14"] = E["TONK"] + E["FRZ"] + 0.45
    E["YAPIS"] = son("L14") + 0.1; B["N14"] = E["YAPIS"] + 0.05
    E["CEKIL"] = B["N14"] + 0.25; E["CARP"] = B["N14"] + 1.05
    B["L15"] = son("N14") + 0.25; E["TARA2"] = B["L15"] - 0.15
    B["N15"] = son("L15") + 0.4
    E["MEHMET_GEL"] = son("N15") + 0.05
    B["M04"] = E["MEHMET_GEL"] + 0.35
    B["N16"] = son("M04") + 0.1
    E["FOTO"] = B["N16"] + 0.25; E["FOTO_SON"] = son("N16") + 0.25
    B["M05"] = son("N16") + 0.3
    B["L16"] = son("M05") + 0.6
    E["CORAP"] = B["L16"] + sum(_bos0("L16")[0]) / 2
    B["N17"] = son("L16") + 0.1
    B["M06"] = son("N17") + 0.15
    E["SKOR1"] = son("M06") + 0.15
    E["KART"] = son("M06") + 1.3; E["TOPLAM"] = E["KART"] + 3.0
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
    s = BASLA[k]
    sinir = [s + (a + b) / 2 for a, b in bosluk().get(k, [])]
    i = sum(1 for x in sinir if t >= x)
    return LINES[k][min(i, len(LINES[k]) - 1)]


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


@functools.lru_cache(None)
def kelimeler(k):
    """Repliğin kelimeleri: (parça no, kelime, başlangıç, bitiş) — ElevenLabs hizalamasından."""
    w = [x for x in json.load(open(os.path.join(VP, k + ".hiza.json")))["words"] if x["text"].strip()]
    out, i = [], 0
    for pi, ph in enumerate(LINES[k]):
        for tok in ph.split():
            out.append((pi, tok, w[i]["start"], w[i]["end"])); i += 1
    return out


VURGU = {"L": "#29d3ff", "N": "#ff3b3b", "M": "#ffd02a"}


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
    y = 1290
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
    robot = ad.startswith("lina")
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
    boy = 108; c.set_font_size(boy)
    bosl = 34
    satirlar = {0: [], 1: []}
    for (k, sat, renk), t0 in zip(GUM_KEL, GUM_T):
        satirlar[sat].append((k, renk, t0, c.text_extents(k).x_advance))
    for sat, kel in satirlar.items():
        gen = sum(e for *_, e in kel) + bosl * (len(kel) - 1)
        olc = min(1.0, 940 / gen)
        c.save(); c.translate(W / 2, GUM_Y + sat * 130); c.scale(olc, olc); c.translate(-W / 2, -(GUM_Y + sat * 130))
        x = W / 2 - gen / 2
        y = GUM_Y + sat * 130
        for k, renk, t0, e in kel:
            if t >= t0:
                p = ease(ramp(t, t0, t0 + 0.07))
                sc = 2.8 - 1.8 * p
                c.save(); c.translate(x + e / 2, y - boy * 0.35); c.rotate((-0.05 if sat else 0.03) * (1 - p) * 4)
                c.scale(sc, sc); c.translate(-e / 2, boy * 0.35)
                c.move_to(0, 0); c.text_path(k)
                c.set_source_rgba(0, 0, 0, min(1, p * 2)); c.set_line_width(20); c.set_line_join(1); c.stroke_preserve()
                c.set_source_rgba(*hx(renk, min(1, p * 2))); c.fill()
                c.restore()
            x += e + bosl
        c.restore()
    c.restore()



# ================================================================ B3'e özgü
M.KARAKTER["lina_k"] = dict(M.KARAKTER["lina"], goz="#ff2a2a", far="#ff6060")
M.KARAKTER["nazife_g"] = dict(M.KARAKTER["nazife"], gozluk=False)
M.KARAKTER["gelin85"] = dict(M.KARAKTER["nazife"], gozluk=False, yazma="#ffffff", yazma_desen="#f2d8e0", ust="#fbf6ee",
                             ust_tip="elbise", sac="#3a2418", yanak=0.45)
M.KARAKTER["baba85"] = dict(M.KARAKTER["mehmet"], sakal=False, ust="#2b2b38", ust_tip="takim", sac="#1d1612")


def _uc(k):
    return BASLA[k] + sure(k)


SKOR = [(-9, 1, 3), (SKOR1, 1, 4)]   # (zaman, kaynana, lina)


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
    if ad == "n":
        if BASLA["L14"] <= t < YAPIS:
            d["ofke"] = 0.5 * ramp(t, BASLA["L14"] + 0.4, BASLA["L14"] + 1.2)
        elif BASLA["L15"] + 2.0 <= t < BASLA["N15"]:
            d["kizar"] = 0.5
        elif BASLA["N16"] - 0.1 <= t < BASLA["M05"]:
            d["ofke"] = 0.7
        elif BASLA["L16"] + 1.2 <= t < KART:
            d["kizar"] = 0.9 * ramp(t, BASLA["L16"] + 1.2, BASLA["L16"] + 2.4)
            if t >= BASLA["N17"]:
                d["ofke"] = 1.0
    elif ad == "lina":
        nk = konusan(t)
        if nk and nk[0] == "N" and d.get("_k") is None:
            d["bas_aci"] = d.get("bas_aci", 0) + 9 * (1 if int((t - BASLA[nk]) * 1.5) % 2 else -1)
    return d


def st(ifade, t, k=None, ad="", **kw):
    d = dict(ifade=ifade, agiz=agiz(t, k) if k else 0.0, kirp=kirp(t, len(ad) * 0.37), bob=3 * math.sin(t * 2.2 + len(ad)),
             _k=k, _ad=ad, vis=vis(t, k) if k else None)
    d.update(kw)
    return tepki(ad, t, d)


POP.update(nazife=(DUGME + 0.05, TONK, CARP, BASLA["N17"]),
           lina=(BASLA["L16"] + 1.0,),
           mehmet=(MEHMET_GEL + 0.35, BASLA["M06"]))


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
    {"mutfak": _mutfak, "banyo": _banyo, "salon": _salon}[ad](c)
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


# ---------------------------------------------------------------- B3 nesneleri
def kargo_kutu(c, x, y, s=1.0, acik=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-150, -170, 300, 170); dol(c, "#c89a5c", 5)
    c.rectangle(-150, -170, 300, 30); c.set_source_rgba(0.45, 0.3, 0.12, 0.25); c.fill()
    for sx in (-1, 1):                               # kapaklar
        a = 1.1 * acik
        c.save(); c.translate(sx * 150, -170); c.rotate(-sx * a)
        c.rectangle(-150 if sx > 0 else 0, -10, 150, 20); dol(c, "#d6a96a", 4); c.restore()
    c.rectangle(-60, -120, 120, 70); dol(c, "#ffffff", 3)
    yazi(c, "MADE IN", 0, -95, 20, "#333333", 0, font="DejaVu Sans Mono")
    yazi(c, "CHINA", 0, -64, 26, "#c0202a", 0, font="DejaVu Sans Mono")
    c.restore()


def miknatis_parla(c, x, y, s, aci, guc, t):
    """Mıknatıs çalışırken: kutuplarda parlama ve elektrik."""
    if guc <= 0:
        return
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    for sx in (-1, 1):
        rg = cairo.RadialGradient(sx * 70, 70, 0, sx * 70, 70, 120)
        rg.add_color_stop_rgba(0, 0.6, 0.9, 1, 0.75 * guc); rg.add_color_stop_rgba(1, 0.3, 0.6, 1, 0)
        c.arc(sx * 70, 70, 120, 0, 2 * math.pi); c.set_source(rg); c.fill()
    r = np.random.default_rng(int(t * 30))
    for _ in range(3):
        px, py = -70, 80
        c.move_to(px, py)
        for j in range(6):
            px += 140 / 6; py = 80 + r.normal(0, 22)
            c.line_to(px, py)
        c.set_source_rgba(0.8, 0.95, 1, 0.9 * guc); c.set_line_width(4); c.stroke()
    c.restore()
    # manyetik alan halkaları (kutupların önünde)
    for k in range(3):
        f = (t * 2.2 + k / 3) % 1
        px, py = x + math.sin(aci) * 110 * s * -1 * -1, y
        px = x - math.sin(aci) * (80 + 260 * f) * s * -1 if False else x + (-1 if aci > 0.5 else 0) * (90 + 260 * f) * s
        py = y + (0 if aci > 0.5 else (90 + 260 * f) * s)
        c.save(); c.translate(px, py); c.scale(0.35 if aci > 0.5 else 1, 1 if aci > 0.5 else 0.35)
        c.arc(0, 0, 60 + 120 * f, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(0.5, 0.85, 1, 0.55 * guc * (1 - f)); c.set_line_width(6); c.stroke()


def catal(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.rectangle(-6, -10, 12, 90); dol(c, "#c9ced6", 3)
    for k in range(4):
        c.rectangle(-16 + k * 9, -60, 5, 52); dol(c, "#c9ced6", 2)
    c.rectangle(-17, -14, 34, 10); dol(c, "#c9ced6", 2)
    c.restore()


def bicak(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.move_to(-9, -70); c.curve_to(10, -60, 10, -20, 9, 0); c.line_to(-9, 0); c.close_path(); dol(c, "#dfe4ea", 3)
    c.rectangle(-10, 0, 20, 60); dol(c, "#3a2a20", 3)
    c.restore()


def kasik(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    elips(c, 0, -45, 18, 26); dol(c, "#c9ced6", 3)
    c.rectangle(-5, -20, 10, 90); dol(c, "#c9ced6", 3)
    c.restore()


def kepce(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.rectangle(-6, -110, 12, 120); dol(c, "#b9bec6", 3)
    c.arc(0, 30, 34, 0, math.pi); c.close_path(); dol(c, "#b9bec6", 3)
    c.restore()


def tencere(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.move_to(-80, -40); c.line_to(80, -40); c.line_to(70, 50); c.curve_to(40, 62, -40, 62, -70, 50); c.close_path()
    dol(c, "#9aa3ae", 5)
    elips(c, 0, -40, 82, 16); dol(c, "#5f6873", 4)
    for sx in (-1, 1):
        c.rectangle(sx * 80 + (0 if sx > 0 else -26), -30, 26, 14); dol(c, "#2b2b2b", 3)
    c.move_to(-50, -10); c.line_to(-46, 36); c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(6); c.stroke()
    c.restore()


def tava(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    elips(c, 0, 0, 75, 75); dol(c, "#2d2f33", 5)
    elips(c, 0, 0, 58, 58); c.set_source_rgba(0.35, 0.37, 0.4, 1); c.fill()
    c.rectangle(70, -10, 110, 20); dol(c, "#3a2a20", 4)
    c.restore()


def kevgir(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.arc(0, 0, 62, 0, math.pi); c.close_path(); dol(c, "#c9ced6", 4)
    for k in range(-2, 3):
        for j in (1, 2):
            elips(c, k * 20, 18 * j, 4, 4); c.set_source_rgb(0.3, 0.3, 0.35); c.fill()
    c.restore()


def bilezikler(c, k_, el, t, sahte=0.0, n=3):
    """Elin bileğinde altın bilezikler (yerel el koordinatı -> bilek)."""
    x, y, s = k_
    sx = -SH if el[0] < 0 else SH
    ex, ey, hx_, hy_ = M._ik(sx, 34, el[0], el[1], 1 if el[0] < 0 else -1)
    dx, dy = ex - hx_, ey - hy_
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    ang = math.atan2(uy, ux)
    renk = "#f0c341" if sahte < 0.5 else "#8a8d93"
    for i in range(n):
        bx, by = hx_ + ux * (34 + i * 13), hy_ + uy * (34 + i * 13)
        c.save(); c.translate(x + s * bx, y + s * by); c.rotate(ang); c.scale(s, s)
        elips(c, 0, 0, 8, 32); c.set_source_rgba(*hx(renk)); c.set_line_width(9); c.stroke()
        elips(c, 0, 0, 8, 32); c.set_source_rgba(0, 0, 0, 0.6); c.set_line_width(2); c.stroke()
        c.restore()
    if sahte < 0.5 and int(t * 4 + n) % 5 == 0:
        M.parilti(c, x + s * (hx_ + ux * 40), y + s * (hy_ + uy * 40) - 20, 0.8, 0.9)


SH = 92


def corap(c, x, y, s, t, sallan=0.0):
    c.save(); c.translate(x, y); c.rotate(0.12 * math.sin(t * 5) * sallan); c.scale(s, s)
    c.move_to(-34, 0); c.line_to(34, 0); c.line_to(36, 150); c.curve_to(40, 200, 0, 215, -60, 205)
    c.curve_to(-110, 195, -100, 150, -60, 150); c.line_to(-34, 150); c.close_path()
    dol(c, "#f4f1ea", 5)
    for k in range(4):
        c.rectangle(-35, 18 + k * 30, 71, 12); c.set_source_rgba(*hx("#c0303a" if k % 2 else "#2a5aa8")); c.fill()
    c.rectangle(-38, -14, 76, 24); dol(c, "#e2ddd2", 4)
    c.restore()
    for k in range(5):                               # ağzından taşan çeyrekler
        ax = x + (-20 + k * 12) * s; ay = y - (8 + (k % 2) * 12) * s
        elips(c, ax, ay, 16 * s, 16 * s); dol(c, "#f2c43a", 3)
        elips(c, ax, ay, 9 * s, 9 * s); c.set_source_rgba(0.8, 0.55, 0.1, 0.8); c.set_line_width(2); c.stroke()


def altin_dusus(c, x, y, t, t0, n=4):
    for k in range(n):
        f = t - t0 - k * 0.15
        if f <= 0:
            continue
        yy = y + 900 * f * f
        if yy > 1700:
            yy = 1700; xx = x + k * 40 + 160 * min(1, f)
        else:
            xx = x + k * 18
        elips(c, xx, yy, 18, 18 * abs(math.cos(f * 12))); dol(c, "#f2c43a", 3)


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


def gozyasi(c, k_, t, a=1.0):
    x, y, s = k_
    for sx in (-1, 1):
        damlalar(c, x + sx * 42 * s, y - 150 * s, t, n=3, yay=6, a=a, hiz=700, seed=3 + sx)


def buzdolabi_ic(c, ac):
    """Mutfak (ox=480): buzdolabının alt kapısı ac (0..1) kadar açık."""
    if ac <= 0:
        return
    x0, x1, y0, y1 = 760, 1080, 860, 1520
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source_rgb(0.86, 0.95, 1.0); c.fill()
    rg = cairo.RadialGradient(920, 1000, 20, 920, 1100, 400)
    rg.add_color_stop_rgba(0, 1, 1, 0.9, 0.8); rg.add_color_stop_rgba(1, 1, 1, 0.9, 0)
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source(rg); c.fill()
    for yy in (1040, 1230, 1400):
        c.move_to(x0 + 10, yy); c.line_to(x1, yy); c.set_source_rgba(0.6, 0.75, 0.85, 0.9); c.set_line_width(6); c.stroke()
    for k, (bx, renk) in enumerate(((800, "#3aa04a"), (860, "#e8e2d0"), (930, "#ffb030"))):
        c.rectangle(bx, 940, 40, 100); dol(c, renk, 3)
    elips(c, 980, 1200, 50, 30); dol(c, "#ff6040", 3)
    # kapı: menteşe sağda, sola doğru açılır
    w = 320 * math.cos(ac * math.pi * 0.45)
    c.move_to(x1, y0); c.line_to(x1 - w, y0 - 30 * ac); c.line_to(x1 - w, y1 + 30 * ac); c.line_to(x1, y1); c.close_path()
    dol(c, "#e9edf1", 5)
    c.rectangle(x1 - w + 20 * (1 - ac), y0 + 60, 14, 240); dol(c, "#b8bec8", 2)


def foto85(c, t):
    """1985 düğün fotoğrafı: sepya, damat bilezik takıyor; ÇAKMA damgası."""
    p = ease(ramp(t, FOTO, FOTO + 0.18))
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.08, 0.05, 0.02, 0.85 * p); c.fill()
    c.save(); c.translate(540, 830); c.rotate(-0.06 + 0.02 * math.sin(t)); s = 0.6 + 0.2 * p; c.scale(s, s)
    c.rectangle(-430, -560, 860, 1060); dol(c, "#f6efe0", 4)
    c.rectangle(-390, -520, 780, 860); c.set_source_rgb(0.62, 0.5, 0.36); c.fill()
    c.save(); c.rectangle(-390, -520, 780, 860); c.clip()
    for k in range(9):                               # düğün salonu süsleri
        elips(c, -340 + k * 85, -470, 26, 26); c.set_source_rgba(0.95, 0.88, 0.75, 0.5); c.fill()
    takma = ease(ramp(t, FOTO + 0.2, FOTO + 0.6))
    el = (150 - 40 * takma, 160)
    kisi(c, -150, -40, 0.95, "gelin85", st("gulumse", t, None, "g85", bak=(0.6, 0.2), eller={"sol": (-128, 380), "sag": (150, 160)}), t)
    bilezikler(c, (-150, -40, 0.95), (150, 160), t, n=4)
    kisi(c, 160, -60, 0.98, "baba85", st("gulumse", t, None, "b85", bak=(-0.8, 0.3), eller={"sol": (-180 - 40 * takma, 170), "sag": (128, 380)}), t)
    yazi(c, "♥", 0, -330, 70, "#ffd0d8", 6)
    # sepya
    c.rectangle(-390, -520, 780, 860); c.set_source_rgba(0.55, 0.38, 0.18, 0.38); c.fill()
    c.restore()
    yazi(c, "DÜĞÜN · 1985", 0, 440, 54, "#5a4630", 0)
    c.restore()
    if t >= FOTO + 0.95:
        damga(c, "ÇAKMA!", 560, 900, FOTO + 0.95, t, "#e8202a", 120, -0.18)


# ---------------------------------------------------------------- çekimler
K_N = (560, 1180, 1.12)
K_L = (215, 1170, 1.1)
K_F = (875, 1120, 1.08)
K_M = (555, 1200, 1.06)
MIK_S = 0.75


def kaynana_konum(t):
    """(x, y, s, eğim, eller, mıknatıs (x, y, açı))."""
    x, y, s = K_N
    if t < SARJ:
        if t < BASLA["N13"]:
            el = {"sol": (-60, 300), "sag": (200, -70)}
            mx, my, ma = x + s * 230, y - s * 150, 0.0
        else:                                        # masaj aleti: omzunda ovuyor
            w = math.sin((t - BASLA["N13"]) * 14)
            el = {"sol": (-60, 300), "sag": (40 + 15 * w, 30 + 20 * w)}
            mx, my, ma = x + s * (70 + 15 * w), y - s * (20 - 20 * w), -0.5
        return x, y, s, 0, el, (mx, my, ma)
    if t < CEKIL:                                    # nişan aldı: iki elle Lina'ya
        el = {"sol": (-250, 120), "sag": (-130, 150)}
        geri = 1 if t < UCUS else max(0, 1 - (t - UCUS) / 0.3)
        if t < DUGME:
            el = {"sol": (-250 + 90 * (1 - ease(ramp(t, SARJ, SARJ + 0.2))), 120), "sag": (-130, 150)}
        mx, my = x + s * (-300 - 20 * (1 - geri)), y + s * 120
        return x, y, s, 0, el, (mx, my, math.pi / 2)
    if t < CARP:                                     # sağa, buzdolabına çekiliyor
        p = ramp(t, CEKIL, CARP)
        dir_ = ease(ramp(t, CEKIL, CEKIL + 0.2))
        xx = x + 60 * p + (K_F[0] - x - 60) * ease(ramp(t, CARP - 0.28, CARP)) ** 2
        el = {"sol": (-250 + 480 * dir_, 120 - 40 * dir_), "sag": (-130 + 420 * dir_, 150 - 60 * dir_)}
        mx = xx + s * (-300 + 620 * dir_); my = y + s * (120 - 40 * dir_)
        return xx, y, s, 12 * dir_ + 6 * math.sin(t * 30) * (1 - p), el, (mx, my, math.pi / 2 - math.pi * dir_)
    xf, yf, sf = K_F                                 # yapıştı: kollar yukarıda, ayaklar yerden kesik
    el = {"sol": (-152, -255), "sag": (150, -266)}
    return xf, yf - 85, sf, 4 * math.sin(t * 1.3), el, (xf + sf * 5, yf - 85 - sf * 440, 0.0)


_HOOK = [False]


def vt(t):
    """Görsel zaman: tencere çarpınca FRZ kadar donar."""
    return t if t < TONK else (TONK if t < TONK + FRZ else t - FRZ)


def kamera(c, t):
    """Çekim planı: (yakınlık, odak x, odak y); kesmeler ani, bazıları yumuşak itme."""
    L16b = bosluk()["L16"]
    if _HOOK[0] and t < BASLA["L15"] + 2.3:
        z = (1.15 + 0.05 * ramp(t, H_T0, BASLA["L15"] + 2.3), 840, 1000)
    elif t < BASLA["L13"]:
        z = (1.18, 560, 900)
    elif t < BASLA["N13"]:
        z = (1.0, 540, 960)
    elif t < SARJ:
        z = (1 + 0.12 * ease(ramp(t, BASLA["N13"], BASLA["N13"] + 0.18)), 520, 950)
    elif t < DUGME:
        z = (1 + 0.22 * ease(ramp(t, SARJ, DUGME)), 430, 1020)
    elif t < TONK:
        z = (1.0, 540, 960)
    elif t < TONK + FRZ:
        z = (1.5 + 0.08 * ramp(t, TONK, TONK + FRZ), 560, 860)
    elif t < BASLA["L15"] + 2.3:
        z = (1.0, 540, 960)
    elif t < BASLA["N15"]:
        z = (1.35, 860, 950)
    elif t < MEHMET_GEL:
        z = (1.55 + 0.06 * ramp(t, BASLA["N15"], MEHMET_GEL), 870, 850)
    elif t < BASLA["M05"]:
        z = (1.0, 540, 960)
    elif t < BASLA["L16"]:
        z = (1.5, 555, 930)
    elif t < BASLA["L16"] + L16b[0][1] - 0.05:
        z = (1.3, 300, 960)
    elif t < BASLA["L16"] + L16b[1][1] - 0.05:
        z = (1.55 + 0.05 * ramp(t, BASLA["L16"] + 1.0, BASLA["L16"] + 2.6), 400, 1060)
    elif t < BASLA["N17"]:
        z = (1.3, 720, 960)
    elif t < BASLA["M06"]:
        z = (1.6, 880, 800)
    elif t < SKOR1 + 0.3:
        z = (1.32, 720, 950)
    else:
        z = (1.0, 540, 960)
    zz, fx_, fy_ = z
    c.translate(fx_, fy_); c.scale(zz, zz); c.translate(-fx_, -fy_)
    sars(c, t, DUGME, 0.4, 14); sars(c, t, TONK, 0.25, 30); sars(c, t, TONK + FRZ, 0.4, 16)
    sars(c, t, CARP, 0.45, 34); sars(c, t, BASLA["N17"], 0.35, 30)


def ayaklar(c, x, y, s, t):
    """Yapışınca: çıplak ayaklar çırpınır, terlikler yere düşer."""
    K = M.KARAKTER["nazife"]
    for i, sx in enumerate((-1, 1)):
        tek = 22 * math.sin(t * 11 + i * 2.1)
        ax = x + sx * 48 * s
        c.move_to(ax, y + 500 * s); c.line_to(ax + tek * s, y + 590 * s)
        c.set_source_rgb(0.1, 0.07, 0.1); c.set_line_width(30 * s); c.set_line_cap(1); c.stroke()
        c.move_to(ax, y + 500 * s); c.line_to(ax + tek * s, y + 590 * s)
        c.set_source_rgba(*hx(K["ten"])); c.set_line_width(22 * s); c.stroke()
        elips(c, ax + tek * s + sx * 14 * s, y + 600 * s, 26 * s, 14 * s); dol(c, K["ten"], 3)
        # terlik: düşer, sıçrar
        f = t - CARP - i * 0.06
        yer = 1780 + i * 14
        y0 = y + 610 * s
        if f < 0.35:
            ty = y0 + (yer - y0) * (f / 0.35) ** 2
        else:
            ty = yer - 50 * max(0, math.sin((f - 0.35) * 14)) * math.exp(-(f - 0.35) * 6)
        tx = ax + sx * (30 + 90 * min(1, f / 0.5))
        c.save(); c.translate(tx, ty); c.rotate(sx * 0.4 * min(1, f / 0.4))
        elips(c, 0, 0, 42, 15); dol(c, "#8a2a3a", 3)
        c.move_to(-14, -10); c.curve_to(-6, -26, 10, -26, 18, -10)
        c.set_source_rgba(*hx("#d84a5a")); c.set_line_width(10); c.stroke()
        c.restore()


def ucan_esyalar(t, mx, my):
    """(çizici, x, y, açı, yapıştı mı) listesi."""
    r = np.random.default_rng(11)
    out = []
    turler = [catal, bicak, kasik, catal, kepce, kevgir, bicak, kasik, tava, catal]
    for i, f in enumerate(turler):
        sx = r.uniform(620, 1060) if i % 3 else r.uniform(-40, 140)
        sy = r.uniform(950, 1150)
        t0 = UCUS + i * 0.05
        p = ease(ramp(t, t0, t0 + 0.6))
        ox = math.cos(i * 2.4) * (55 + 12 * (i % 3)); oy = math.sin(i * 2.4) * (50 + 10 * (i % 2))
        ex, ey = mx + ox, my + oy
        x = sx + (ex - sx) * p; y = sy + (ey - sy) * p - 160 * math.sin(p * math.pi)
        aci = r.uniform(-1, 1) + p * r.uniform(4, 9) if p < 1 else math.atan2(oy, ox) + math.pi / 2
        out.append((f, x, y, aci, p >= 1))
    return out


def tencere_yol(t, k_, mx, my):
    x, y, s = k_
    bx, by = x, y - s * 300                          # kafanın üstü
    if t < TONK:
        p = ramp(t, TONK - 0.5, TONK)
        return 1000 + (bx - 1000) * p, 1080 + (by - 1080) * p - 120 * math.sin(p * math.pi), p * 8
    p = ease(ramp(t, TONK + 0.05, TONK + 0.3))
    return bx + (mx - 70 - bx) * p, by - 60 * math.sin(p * math.pi) + (my - 40 - by) * p, 8 + p * 4


def c_mutfak(c, t, bas=False):
    mekan(c, "mutfak", 480)
    kamera(c, t)
    # buzdolabı kapısı
    ac = 0.0
    if KAPI <= t < CARP:
        ac = ease(ramp(t, KAPI, KAPI + 0.2)) * (1 - ease(ramp(t, CARP - 0.1, CARP)))
    buzdolabi_ic(c, ac)
    x, y, s, egim, el, (mx, my, ma) = kaynana_konum(t)
    guc = 1.0 if UCUS - 0.1 <= t else (0.65 * ramp(t, SARJ, DUGME) if t >= SARJ else 0.0)
    if t < DUGME:
        kargo_kutu(c, 720, 1640, 0.9, 1.0)
    # Lina
    if t < BASLA["L16"] + 0.8:
        l_el = None
    else:
        kalk = ease(ramp(t, BASLA["L16"] + 0.8, BASLA["L16"] + 1.1))
        l_el = {"sol": (-128, 380), "sag": (150 + 25 * kalk, 360 - 480 * kalk)}
    l_ifade = "gulumse" if t >= BASLA["L16"] else "bos"
    lst = st(l_ifade, t, konusan(t) if (konusan(t) or "X")[0] == "L" else None, "lina",
             bak=(0.9, -0.2 if t >= CARP else 0.1), kirp=False)
    if l_el:
        lst["eller"] = l_el; lst["el_sag"] = "acik"
    kisi(c, *K_L, "lina", lst, t)
    if l_el:
        hx_, hy_ = dunya(K_L, *l_el["sag"])
        corap(c, hx_ - 6, hy_ + 18, 1.1, t, 1.0)
        if t >= CORAP:
            altin_dusus(c, hx_ - 30, hy_ + 200, t, CORAP + 0.6)
    # Mehmet
    if t >= MEHMET_GEL:
        p = ease(ramp(t, MEHMET_GEL, MEHMET_GEL + 0.35))
        mx_ = K_M[0] - 700 * (1 - p)
        mk = konusan(t) if (konusan(t) or "X")[0] == "M" else None
        if t < BASLA["N16"]:
            m_if = "panik"
        elif t < BASLA["M05"]:
            m_if = "saskin"
        elif t < BASLA["L16"]:
            m_if = "uzgun"
        elif t < BASLA["N17"]:
            m_if = "saskin"
        else:
            m_if = "saskin"
        m_bak = (0.9, -0.2) if t < BASLA["L16"] + 1.0 or t >= BASLA["N17"] else (-0.9, 0)
        mst = st(m_if, t, mk, "mehmet", bak=m_bak, oval=t >= BASLA["L16"] + 3.0)
        if BASLA["M05"] <= t < BASLA["L16"]:         # ensesini kaşıyor
            mst["eller"] = {"sol": (-128, 380), "sag": (90, -150 + 10 * math.sin(t * 18))}
        if t < MEHMET_GEL + 0.35:
            mst["eller"] = {"sol": (-160 + 80 * math.sin(t * 20), 300), "sag": (160 - 80 * math.sin(t * 20), 300)}
            mst["bob"] = -20 * abs(math.sin(t * 20))
        kisi(c, mx_, K_M[1], K_M[2], "mehmet", mst, t)
        if BASLA["M05"] <= t < BASLA["L16"] + 0.3:
            ter(c, mx_ + 90, K_M[1] - 260, t)
    # kaynana
    nk = konusan(t) if (konusan(t) or "X")[0] == "N" else None
    if t < BASLA["L13"]:
        n_if = "sinsi"
    elif t < BASLA["N13"]:
        n_if = "gulumse"
    elif t < DUGME:
        n_if = "sinsi"
    elif t < TONK:
        n_if = "kizgin"
    elif t < YAPIS:
        n_if = "saskin"
    elif t < BASLA["L15"]:
        n_if = "panik"
    elif t < BASLA["L15"] + 1.9:
        n_if = "saskin"
    elif t < BASLA["L16"] + 1.2:
        n_if = "uzgun" if t < BASLA["N16"] or t >= BASLA["M05"] else "kizgin"
    elif t < BASLA["N17"]:
        n_if = "panik"
    else:
        n_if = "kizgin"
    if t < DUGME:
        n_bak = (0.0, 0.0) if t < BASLA["L13"] else (-0.9, 0)
    elif t < CARP:
        n_bak = (-0.9, 0.1)
    elif BASLA["L15"] + 1.6 <= t < BASLA["N15"]:
        n_bak = (-0.3, -0.9)                         # bileziklerine bakıyor
    elif MEHMET_GEL <= t < BASLA["L16"]:
        n_bak = (-0.9, 0.2)
    else:
        n_bak = (-0.9, 0)
    nst = st(n_if, t, nk, "n", bak=n_bak, eller=el, el_sol="acik", el_sag="acik", bas_aci=egim,
             oval=n_if in ("panik", "saskin"))
    if t >= CARP:
        ayaklar(c, x, y, s, t)
    c.save()
    c.translate(x, y + 520 * s); c.rotate(math.radians(egim)); c.translate(-x, -(y + 520 * s))
    kisi(c, x, y, s, "nazife", nst, t)
    bilezikler(c, (x, y, s), el["sol"], t, sahte=1.0 if t >= BASLA["L15"] + 2.3 else 0.0)
    bilezikler(c, (x, y, s), el["sag"], t, sahte=1.0 if t >= BASLA["L15"] + 2.3 else 0.0)
    c.restore()
    # mıknatıs + uçan eşyalar
    if t >= DUGME - 99:
        if guc > 0 and t >= UCUS:
            for f, ex, ey, aci, yap in ucan_esyalar(vt(t), mx, my) if t < CARP else ucan_esyalar(UCUS + 2, mx, my):
                f(c, ex, ey, 0.9, aci)
        miknatis(c, mx, my, MIK_S, ma)
        if guc > 0:
            miknatis_parla(c, mx, my, MIK_S, ma, 0.6 + 0.4 * math.sin(t * 40), t)
        if t >= TONK - 0.5:
            tx, ty, ta = tencere_yol(min(vt(t), CARP - 0.3), (x, y, s), mx, my) if t < CARP else (mx - 70, my - 40, 12)
            tencere(c, tx, ty, 0.85, ta)
        if TONK <= t < TONK + FRZ + 0.1:
            p = ease(ramp(t, TONK, TONK + 0.08))
            c.save(); c.translate(x + 120, y - s * 400); c.rotate(-0.12); c.scale(0.5 + 0.6 * p, 0.5 + 0.6 * p)
            yazi(c, "TONK!", 0, 0, 110, "#ffe14a", 14); c.restore()
        if TONK + FRZ <= t < CARP:
            yildizlar(c, x, y - s * 300, t, min(1, 3 * (CARP - t)))
    if t >= BASLA["N15"] and t < MEHMET_GEL + 0.6:
        gozyasi(c, (x, y, s), t)
    if BASLA["N16"] <= t < BASLA["M05"] + 0.2 or t >= BASLA["L16"] + 1.5:
        c.save()                                     # buhar: sinirden
        for sx in (-1, 1):
            f = (t * 1.8 + (sx + 1) * 0.3) % 1
            elips(c, x + sx * 130 * s, y - (330 + 140 * f) * s, (25 + 30 * f) * s, (20 + 24 * f) * s)
            c.set_source_rgba(1, 1, 1, 0.75 * (1 - f)); c.fill()
        c.restore()


def c_mutfak_ust(c, t):
    x, y, s, egim, el, (mx, my, ma) = kaynana_konum(t)
    c.save(); kamera(c, t)
    if TARA <= t < BASLA["N13"]:
        hedef(c, mx, my + 20, 95, t, "SÜPER MIKNATIS · 900 KG", kilit=ramp(t, TARA, TARA + 0.3))
    if BASLA["L14"] <= t < YAPIS:
        lx, ly = K_L[0] + 20, K_L[1] + 40
        hedef(c, lx, ly, 110, t, "TİTANYUM + PLASTİK ✓", renk=(0.2, 0.85, 1), kilit=ramp(t, BASLA["L14"], BASLA["L14"] + 0.3))
    if TARA2 <= t < BASLA["N15"]:
        k = ramp(t, TARA2, TARA2 + 0.3)
        for e in ("sol", "sag"):
            bx, by = dunya((x, y, s), el[e][0], el[e][1] + 40)
            hedef(c, bx, by, 60, t, "", kilit=k)
    if BASLA["L16"] + 1.1 <= t < BASLA["N17"]:
        hx_, hy_ = dunya(K_L, 175, -120)
        hedef(c, hx_ - 6, hy_ + 110, 90, t, "23 ÇEYREK ALTIN", renk=(1, 0.75, 0.1),
              kilit=ramp(t, BASLA["L16"] + 1.1, BASLA["L16"] + 1.4))
    c.restore()
    if TARA2 + 0.3 <= t < BASLA["N15"]:
        yazi(c, "ALTIN: %0 · DEMİR: %100", 540, 1480, 50, "#ff4a4a", 10, ramp(t, TARA2 + 0.3, TARA2 + 0.45), font="DejaVu Sans Mono")
    if BASLA["L15"] + 2.3 <= t < BASLA["N15"]:
        damga(c, "SAHTE", 540, 1080, BASLA["L15"] + 2.3, t, "#e8202a", 120, -0.1)


def c_kart(c, t):
    p = t - KART
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.08, 0.05, 0.07); c.fill()
    for k in range(16):
        a = k * math.pi / 8 + t * 0.15
        c.move_to(540, 900); c.arc(540, 900, 1500, a, a + 0.1); c.close_path(); c.set_source_rgba(0.9, 0.2, 0.3, 0.08); c.fill()
    s = 1 + 0.5 * (1 - ease(ramp(t, KART, KART + 0.25)))
    c.save(); c.translate(540, 520); c.scale(s, s)
    yazi(c, "ROBOT GELİN", 0, 0, 120, "#ff4a5a", 16); c.restore()
    kisi(c, 300, 1000, 0.8, "nazife", st("sinsi", t, None, "n", bak=(0.9, 0), eller={"sol": (-128, 380), "sag": (170, 150)}), t)
    kargo_kutu(c, 470, 1300, 0.7, 0.3)
    kisi(c, 780, 1000, 0.8, "lina", st("gulumse", t, None, "lina", bak=(-0.9, 0)), t)
    skor_tabela(c, t, 690, True)
    a = ramp(t, KART + 0.3, KART + 0.55)
    yazi(c, "YARIN: KAYNANA ROBOTU SATIYOR!", 540, 1330, 50, "#ff6b6b", 9, a)
    b = ramp(t, KART + 0.8, KART + 1.05)
    yazi(c, "Sizin bilezikler gerçek mi?", 540, 1430, 54, "#ffffff", 10, b)
    yazi(c, "Yorumlara yaz!", 540, 1505, 54, "#ffe14a", 10, b)
    d = ramp(t, KART + 1.3, KART + 1.5)
    yazi(c, "4. BÖLÜM YARIN 20:00", 540, 1600, 44, "#ffffff", 8, d * (0.75 + 0.25 * math.sin(p * 6)))


# ---------------------------------------------------------------- kare
def kare(t, skorsuz=False, bas=False, altsiz=False):
    s = M.yuzey()
    c = cairo.Context(s)
    c.save()
    c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
    c.translate(-W / 2 + 5 * math.sin(t * 1.13) + 2 * math.sin(t * 3.7), -H / 2 + 4 * math.sin(t * 1.71 + 1))
    if t < KART:
        c_mutfak(c, t)
    else:
        c_kart(c, t)
    c.restore()
    if t < KART and not altsiz:
        c_mutfak_ust(c, t)
    if FOTO <= t < FOTO_SON:
        foto85(c, t)
    if UCUS <= t < TONK:                             # ağır çekim: soğuk ton
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        a[..., 0] = np.clip(a[..., 0].astype(np.int16) + 18, 0, 255).astype(np.uint8); s.mark_dirty()
        c = cairo.Context(s)
    if TONK <= t < TONK + FRZ:                       # donma: hafif soluk + çerçeve
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.95, 0.6, 0.10); c.fill()
    if DUGME - 0.02 <= t < DUGME + 0.08 or TONK <= t < TONK + 0.08 or CARP <= t < CARP + 0.08:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.35); c.fill()
    if t < KART and not skorsuz:
        skor_tabela(c, t)
    if t < KART and not altsiz:
        altyazi(c, t)
    for i, kt in enumerate((DUGME, YAPIS, MEHMET_GEL, FOTO, FOTO_SON, KART)):
        if kt <= t < kt + 0.12 and not skorsuz:
            import cv2
            p = (t - kt) / 0.12
            a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            w_ = int(140 * (1 - p) ** 1.5) * 2 + 1
            b = cv2.blur(a, (w_, 1))
            b = np.roll(b, int((1 if i % 2 else -1) * 160 * (1 - p) ** 2), axis=1)
            a[:] = b; s.mark_dirty()
            c = cairo.Context(s)
    filigran(c)
    return s


# ---------------------------------------------------------------- ses
def kes(x, d, f=0.15):
    n = min(len(x), _n(d)); y = x[:n].copy(); k = min(n, _n(f))
    y[n - k:] *= np.linspace(1, 0, k)
    return y


def miks(yol):
    m = Miks2(TOPLAM)
    sfx = lambda x, t0, g=1.0, pan=0.0: m.put(m.sfx, x, t0, g, pan)  # noqa: E731
    muz = lambda x, t0, g=1.0: m.put(m.muz, x, t0, g)  # noqa: E731
    L = _uc
    sfx(fx("kutu_kapak"), 0.0, 0.5)
    sfx(fx("dun_dun"), BASLA["N12"] + 1.4, 0.35)
    sfx(fx("hud_tarama"), TARA, 0.45, -0.3)
    sfx(fx("reddedildi"), TARA + 0.35, 0.2)
    sfx(fx("rimshot"), L("N13") + 0.0, 0.6)
    sfx(fx("gulme_kisa"), L("N13") + 0.1, 0.55)
    # düğme
    sfx(kes(fx("miknatis_vin"), DUGME - SARJ + 0.05), SARJ, 0.55)
    sfx(S.whoosh(0.3), SARJ, 0.25)
    sfx(fx("dugme_klik"), DUGME - 0.02, 0.9)
    sfx(fx("bas_vurus"), DUGME, 0.4)
    sfx(fx("agir_cekim"), UCUS - 0.05, 0.7)
    sfx(fx("metal_ucus"), UCUS, 0.85)
    sfx(fx("buzdolabi_kapi"), KAPI, 0.5, 0.5)
    sfx(fx("tencere_tonk"), TONK - 0.01, 1.0)
    sfx(fx("crash_zoom"), TONK - 0.05, 0.5)
    sfx(fx("seyirci_ooo"), TONK + FRZ - 0.1, 0.45)
    sfx(fx("metal_yapis"), TONK + FRZ + 0.25, 0.5)
    sfx(kes(dongu("miknatis_vin", CARP - DUGME), CARP - TONK - FRZ), TONK + FRZ, 0.22)
    sfx(fx("robot_servo"), BASLA["L14"] + 0.1, 0.3, -0.3)
    sfx(fx("gulme_kisa"), L("L14") - 0.05, 0.45)
    # yapışma
    sfx(fx("bilezik_sikirti"), CEKIL, 0.7, 0.2)
    sfx(fx("kayma_surukle"), CEKIL + 0.1, 0.6, 0.2)
    sfx(fx("metal_yapis"), CARP - 0.02, 0.9, 0.4); sfx(fx("bas_vurus"), CARP, 0.45)
    sfx(fx("gulme_buyuk"), CARP + 0.15, 0.5)
    sfx(fx("hud_tarama"), TARA2, 0.4, -0.3)
    sfx(fx("reddedildi"), BASLA["L15"] + 2.3, 0.4)
    sfx(fx("seyirci_ooo"), L("L15") - 0.1, 0.6)
    sfx(fx("bilezik_sikirti"), BASLA["N15"] + 0.2, 0.35, 0.3)
    # Mehmet
    sfx(fx("kosu_adim"), MEHMET_GEL - 0.1, 0.5, -0.4)
    sfx(S.whoosh(0.2), MEHMET_GEL + 0.1, 0.4)
    sfx(fx("foto_flash"), FOTO, 0.7)
    sfx(fx("dun_dun"), FOTO + 0.9, 0.3); sfx(fx("bas_vurus"), FOTO + 0.95, 0.35)
    sfx(fx("rimshot"), L("M05") + 0.05, 0.7)
    sfx(fx("seyirci_kahkaha2"), L("M05") + 0.15, 0.6)
    # çorap
    sfx(fx("para_sikirti"), BASLA["L16"] + 0.9, 0.6, -0.3)
    sfx(fx("hud_tarama"), BASLA["L16"] + 1.1, 0.3, -0.3)
    sfx(fx("para_sikirti"), CORAP + 0.6, 0.45, -0.2)
    sfx(fx("seyirci_ooo"), BASLA["L16"] + 3.3, 0.4)
    sfx(fx("crash_zoom"), BASLA["N17"] - 0.1, 0.6); sfx(fx("sus_vurus"), BASLA["N17"] - 0.02, 0.6)
    sfx(fx("crash_zoom"), BASLA["M06"] - 0.08, 0.45)
    sfx(S.ding(), SKOR1, 0.45)
    sfx(fx("gulme_buyuk"), SKOR1 + 0.05, 0.7)
    sfx(fx("seyirci_alkis"), SKOR1 + 0.5, 0.35)
    # kart
    sfx(fx("kart_gecis"), KART - 0.1, 0.6)
    sfx(fx("seyirci_alkis"), KART + 0.3, 0.45)
    # müzik
    muz(dongu("sinsi_muzik", SARJ + 0.3), 0.0, 0.55)
    muz(dongu("muzik_sitcom", MEHMET_GEL - YAPIS), YAPIS, 0.45)
    robot_arp(BASLA["L15"], BASLA["L15"] + 2.0, m, 0.05)
    muz(dongu("muzik_sitcom", KART - MEHMET_GEL), MEHMET_GEL, 0.45)
    muz(fx("muzik_final", 0.6), KART, 0.8)
    for k, t0 in BASLA.items():
        m.ses(vox(k), t0, {"N17": 1.2, "M06": 1.1}.get(k, 1.0))
    m.yaz(yol)


# ---------------------------------------------------------------- soğuk açılış: tek çekim
GUM_Y = 470
GUM_KEL = [("KAYNANANIN", 0, "#ffffff"), ("ALTINLARI", 0, "#ffe14a"), ("MIKNATISA", 1, "#ff3b3b"), ("YAPIŞTI!", 1, "#6fe0ff")]
GUM_T = [0.04 + 0.17 * i for i in range(len(GUM_KEL))]
PRE = 0.75                                          # kelimeler, Lina konuşmadan önce
H_T0 = BASLA["L15"] - PRE                           # buzdolabına yapışmış kaynana, çırpınıyor
SOGUK = PRE + sure("L15") + 0.55                    # Lina'nın tam repliği + "ooo"
SARMA = 0.42
GOVDE_T0 = max(0.0, BASLA["N12"] - 0.25)
TOPLAM2 = SOGUK + SARMA + TOPLAM - GOVDE_T0


def kare_final(t):
    if t < SOGUK:
        T = H_T0 + t
        _HOOK[0] = True
        s = kare(T, skorsuz=True, altsiz=T < BASLA["L15"])
        _HOOK[0] = False
        c = cairo.Context(s)
        if any(g <= t < g + 0.1 for g in GUM_T):
            g = max(g for g in GUM_T if g <= t)
            a = 1 - (t - g) / 0.1
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.22 * a); c.fill()
        kelime_gum(c, t)
        return s
    t0 = SOGUK
    if t < t0 + SARMA:
        p = (t - t0) / SARMA
        s = kare(CARP + 0.5 - 2.5 * p, skorsuz=True, altsiz=True)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        for y in range(int(p * 900) % 240, H, 240):
            a[y:y + 14] = 255 - a[y:y + 14]
        a[..., :3] = np.clip(a[..., :3].astype(np.int16) * 0.75, 0, 255).astype(np.uint8)
        s.mark_dirty()
        c = cairo.Context(s)
        yazi(c, "◄◄", 540, 760, 110, "#ffffff", 12, 0.9)
        yazi(c, "NASIL OLDU?", 540, 930, 104, "#ffe14a", 16)
        return s
    return kare(t - t0 - SARMA + GOVDE_T0)


def miks_final(yol, tam_wav):
    import wave

    def oku(p_):
        w = wave.open(p_); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32); w.close()
        return x
    tam = oku(tam_wav)
    sr = S.SR
    f = int(0.03 * sr)
    p1 = np.zeros((int(PRE * sr), 2), np.float32)
    p2 = tam[int(BASLA["L15"] * sr - f):int((H_T0 + SOGUK) * sr)].copy()
    p2[:f] *= np.linspace(0, 1, f)[:, None]; p2[-f:] *= np.linspace(1, 0, f)[:, None]
    bas = np.vstack([p1, p2])[:int(SOGUK * sr)]
    bas = np.vstack([bas, np.zeros((int(SOGUK * sr) - len(bas) + int(SARMA * sr), 2), np.float32)])
    m = Miks2(SOGUK + SARMA)
    on = lambda x, t0, g: m.put(m.vox, x, t0, g)  # noqa: E731
    for g in GUM_T:
        on(gum_ses(), g - 0.005, 0.8)
    on(fx("bilezik_sikirti"), 0.0, 0.5)
    on(kes(fx("miknatis_vin"), PRE), 0.0, 0.2)
    on(fx("kayit_cizik"), SOGUK - 0.02, 0.45); on(fx("geri_sar"), SOGUK, 0.55)
    tmp = yol + ".ek.wav"; m.yaz(tmp)
    ek = oku(tmp)[:len(bas)]
    ek = np.vstack([ek, np.zeros((len(bas) - len(ek), 2), np.float32)]) if len(ek) < len(bas) else ek
    govde = tam[int(GOVDE_T0 * sr):].copy()
    f2 = int(0.03 * sr); govde[:f2] *= np.linspace(0, 1, f2)[:, None]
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
        cik = os.path.join(RENDER, "ROBOT_GELIN_B3.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
        os.remove(ham); os.remove(tam)
        print(cik)
