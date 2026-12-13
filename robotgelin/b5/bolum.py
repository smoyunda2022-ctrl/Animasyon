"""ROBOT GELİN – Bölüm 5 "Altın Günü".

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
    "N24": ["Lina!", "Misafirlerim kaçtı!"],
    "N25": ["Bugün altın günüm var.", "Sakın beni rezil etme!"],
    "L19": ["Anlaşıldı.", "Rezil etmeme modu açık."],
    "L20": ["Hoş geldiniz Sevim Hanım.", "Botoksunuz çok doğal olmuş."],
    "N26": ["Lina!", "Sus...", "sadece gülümse."],
    "L21": ["Uyarı.", "Bu çeyrek sahte."],
    "N27": ["LİNA!!"],
    "L22": ["Rezil etmeme modu...", "sahte altında kapalı."],
    "L23": ["Görev tamamlandı.", "Rezil olmadınız...", "sadece yalnız kaldınız."],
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
    gap = lambda k, i=0: B[k] + sum(_bos0(k)[i]) / 2  # noqa: E731
    B["N25"] = 0.2
    B["L19"] = son("N25") + 0.15
    E["KIBAR"] = gap("L19") + 0.1
    E["SAYAC0"] = son("L19") + 0.05
    E["ZIL"] = son("L19") + 0.25
    E["GIRIS"] = E["ZIL"] + 0.15
    E["TARA"] = E["ZIL"] + 0.55
    B["L20"] = E["ZIL"] + 0.75
    E["BOTOKS"] = gap("L20")
    E["SAYAC1"] = son("L20") + 0.1
    E["TAKIP"] = son("L20") + 0.75
    E["UTANC1"] = son("L20") + 1.3
    B["N26"] = son("L20") + 2.55
    E["GRIN"] = son("N26") + 0.05
    E["HUYLAN"] = E["GRIN"] + 0.75
    E["SAYAC2"] = E["GRIN"] + 0.9
    E["CEYREK"] = E["GRIN"] + 1.55
    B["L21"] = E["CEYREK"] + 0.55
    E["SAHTE"] = gap("L21") + 0.05
    E["UTANC2"] = son("L21") + 0.05
    B["N27"] = son("L21") + 0.85
    B["L22"] = son("N27") + 0.2
    E["SAYAC3"] = son("L22") + 0.05
    E["KACIS"] = E["SAYAC3"] + 0.45
    B["N24"] = E["KACIS"] + 0.4
    B["L23"] = son("N24") + 0.25
    E["SKOR1"] = son("L23") + 0.1
    E["CAY"] = son("L23") + 0.1
    E["SON"] = son("L23") + 2.7
    E["KART"] = 9999.0
    E["TOPLAM"] = E["SON"] + 2.4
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
    y = 1720 if telefon_an(t) else 1290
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



# ================================================================ B4'e özgü
M.KARAKTER["lina_k"] = dict(M.KARAKTER["lina"], goz="#ff2a2a", far="#ff6060")
M.KARAKTER["sevim"] = dict(M.KARAKTER["gulten"], ust="#c2366a", far="#e86fa0", yanak=0.55)
M.KARAKTER["nermin_t"] = dict(M.KARAKTER["nermin"], ust="#3f6fb0")


def _uc(k):
    return BASLA[k] + sure(k)


SKOR = [(-9, 1, 5), (SKOR1, 1, 6)]   # (zaman, kaynana, lina)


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
        if BASLA["N27"] - 0.05 <= t < KACIS:
            d["ofke"] = 1.0; d["kizar"] = 0.9
        elif t >= BASLA["N24"]:
            d["kizar"] = 0.7
        elif BASLA["L20"] <= t < BASLA["N27"]:
            d["kizar"] = 0.35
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


POP.update(nazife=(BASLA["N27"], BASLA["N24"]),
           lina=(GRIN, SAHTE),
           sevim=(BOTOKS + 0.15, KACIS),
           nermin_t=(BOTOKS + 0.2, KACIS))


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

# ---------------------------------------------------------------- B5 nesneleri
def telefon_an(t):
    return False


def cay_bardak(c, x, y, s=1.0, aci=0.0, dolu=1.0):
    """İnce belli çay bardağı + tabak (x,y = tabağın ortası)."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    elips(c, 0, 0, 46, 10); dol(c, "#f4f1ea", 3)
    c.move_to(-22, -6); c.curve_to(-30, -30, -12, -40, -18, -64); c.line_to(18, -64)
    c.curve_to(12, -40, 30, -30, 22, -6); c.close_path()
    c.set_source_rgba(1, 1, 1, 0.55); c.fill_preserve(); c.set_source_rgba(0.3, 0.2, 0.15, 0.9); c.set_line_width(3); c.stroke()
    if dolu > 0:
        c.save()
        c.move_to(-21, -8); c.curve_to(-28, -30, -13, -40, -17, -56 * dolu); c.line_to(17, -56 * dolu)
        c.curve_to(13, -40, 28, -30, 21, -8); c.close_path()
        c.set_source_rgba(0.72, 0.18, 0.05, 0.9); c.fill(); c.restore()
    c.move_to(-12, -58); c.line_to(-8, -20); c.set_source_rgba(1, 1, 1, 0.7); c.set_line_width(3); c.stroke()
    c.restore()


def tepsi(c, x, y, s, t):
    c.save(); c.translate(x, y); c.scale(s, s)
    elips(c, 0, 8, 150, 26); c.set_source_rgba(0, 0, 0, 0.18); c.fill()
    elips(c, 0, 0, 150, 26); dol(c, "#d8b45a", 4)
    elips(c, 0, -2, 128, 19); c.set_source_rgba(1, 0.92, 0.6, 0.6); c.fill()
    for k, dx in enumerate((-80, 0, 80)):
        cay_bardak(c, dx, -2, 0.72, 0.02 * math.sin(t * 3 + k))
    c.restore()


SEHPA = (540, 1560)


def sehpa(c, t):
    x, y = SEHPA
    c.rectangle(x - 330, y, 660, 34); dol(c, "#7a4a2a", 5)
    c.rectangle(x - 300, y + 34, 26, 160); dol(c, "#6a3e22", 4)
    c.rectangle(x + 274, y + 34, 26, 160); dol(c, "#6a3e22", 4)
    elips(c, x, y - 2, 300, 14); c.set_source_rgba(1, 1, 1, 0.5); c.fill()      # dantel örtü
    for k in range(13):
        elips(c, x - 288 + k * 48, y + 12, 18, 14); c.set_source_rgba(1, 1, 1, 0.75); c.fill()
    p = ramp(t, KACIS + 0.12, KACIS + 0.4)
    for k, dx in enumerate((-220, -80, 70, 210)):
        a = (1.35 if k % 2 == 0 else -1.4) * ease(p) + (0.1 * math.sin(t * 40) * (1 - p) if p > 0 else 0)
        cay_bardak(c, x + dx + 30 * ease(p) * (1 if k % 2 else -1), y - 2, 1.0, a, 1 - 0.8 * p)
        if p > 0.6:
            elips(c, x + dx + (60 if k % 2 == 0 else -60), y + 2, 50 * p, 8); c.set_source_rgba(0.72, 0.18, 0.05, 0.6); c.fill()
    # altın günü ikramları: kurabiye, börek, pasta, kuruyemiş
    kay = ease(ramp(t, KACIS + 0.1, KACIS + 0.45))
    def tabak(tx, ty, aci):
        c.save(); c.translate(tx, ty); c.rotate(aci)
        elips(c, 0, 0, 62, 13); dol(c, "#ffffff", 3)
        elips(c, 0, -2, 46, 8); c.set_source_rgba(0.85, 0.75, 0.9, 0.5); c.fill()
        return c
    tabak(x + 10 + 40 * kay, y - 4 + 6 * kay, 0.25 * kay)       # kurabiye
    for k in range(5):
        elips(c, -40 + k * 20, -12 - (k % 2) * 6, 15, 10); c.set_source_rgba(*hx("#d99a4a")); c.fill_preserve()
        c.set_source_rgba(0.45, 0.25, 0.1, 0.8); c.set_line_width(2); c.stroke()
    c.restore()
    tabak(x - 150 - 50 * kay, y - 4 + 8 * kay, -0.35 * kay)    # börek
    for k in range(3):
        c.rectangle(-44 + k * 30, -26, 26, 20); c.set_source_rgba(*hx("#e8b04a")); c.fill_preserve()
        c.set_source_rgba(0.55, 0.3, 0.1, 0.9); c.set_line_width(2); c.stroke()
        c.move_to(-40 + k * 30, -18); c.line_to(-22 + k * 30, -18); c.set_source_rgba(1, 0.9, 0.6, 0.8); c.stroke()
    c.restore()
    tabak(x + 160 + 45 * kay, y - 4 + 5 * kay, 0.3 * kay)      # pasta dilimi
    c.move_to(-34, -8); c.line_to(30, -8); c.line_to(30, -40); c.close_path()
    c.set_source_rgba(*hx("#fff3e0")); c.fill_preserve(); c.set_source_rgba(0.5, 0.35, 0.3, 1); c.set_line_width(2.5); c.stroke()
    c.move_to(-20, -14); c.line_to(30, -20); c.set_source_rgba(*hx("#e0607a")); c.set_line_width(5); c.stroke()
    elips(c, 22, -46, 7, 7); c.set_source_rgba(*hx("#d0203a")); c.fill()
    c.restore()
    c.save(); c.translate(x + 270, y - 4)                       # kuruyemiş kasesi
    c.move_to(-30, -14); c.curve_to(-26, 10, 26, 10, 30, -14); c.close_path(); dol(c, "#c9a24a", 3)
    for k in range(6):
        elips(c, -20 + k * 8, -18 - (k % 3) * 3, 6, 4); c.set_source_rgba(*hx("#8a5a2a")); c.fill()
    c.restore()


def kapi(c, t):
    p = ease(ramp(t, ZIL + 0.1, ZIL + 0.4))
    c.rectangle(860, 520, 300, 780); dol(c, "#5a3a24", 5)
    c.rectangle(860, 520, 300, 780); c.set_source_rgba(0.98, 0.95, 0.85, p * 0.9); c.fill()
    if p > 0:                                       # açık kanat
        c.move_to(860, 520); c.line_to(860 - 120 * p, 560); c.line_to(860 - 120 * p, 1260); c.line_to(860, 1300); c.close_path()
        dol(c, "#6b4428", 4)


def toz(c, x, y, p, seed=0):
    r = np.random.default_rng(seed)
    for k in range(9):
        dx, dy, rr = r.uniform(-140, 140), r.uniform(-260, 60), r.uniform(50, 110)
        elips(c, x + dx - 120 * p, y + dy, rr * (0.6 + p), rr * (0.6 + p))
        c.set_source_rgba(0.75, 0.7, 0.62, 0.75 * (1 - p)); c.fill()


def etiket(c, metin, x, y, t0, t, renk="#ffe14a", sure_=1.4):
    p = ramp(t, t0, t0 + 0.15) * (1 - ramp(t, t0 + sure_, t0 + sure_ + 0.2))
    if p <= 0:
        return
    c.save(); c.translate(x, y + 20 * (1 - p)); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents(metin).x_advance
    yuv(c, -e / 2 - 22, -34, e + 44, 56, 28); c.set_source_rgba(0.05, 0.05, 0.08, 0.85 * p); c.fill()
    c.move_to(-14, 22); c.line_to(0, 40); c.line_to(14, 22); c.close_path(); c.fill()
    c.move_to(-e / 2, 8); c.set_source_rgba(*hx(renk, p)); c.show_text(metin)
    c.restore()


def ceyrek(c, x, y, t):
    sahte = t >= SAHTE
    c.save(); c.translate(x, y)
    c.move_to(-8, -60); c.line_to(-24, -10); c.line_to(0, -22); c.line_to(24, -10); c.line_to(8, -60); c.close_path()
    c.set_source_rgba(*hx("#d0202a")); c.fill()                                           # kurdele
    elips(c, 0, 12, 40, 40); dol(c, "#9a9aa2" if sahte else "#f2c230", 5)
    elips(c, 0, 12, 28, 28); c.set_source_rgba(*hx("#7a7a82" if sahte else "#ffdc5a")); c.fill()
    if not sahte:
        c.move_to(-14, 2); c.line_to(-4, -8); c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(5); c.stroke()
    c.restore()


# ---------------------------------------------------------------- karakter durumları
def _k(t, harf):
    k = konusan(t)
    return k if (k or "X")[0] == harf else None


def kol_onde(d, ad):
    """Elleri yüzün önüne çiz (avuç alına, eller ağza, bardak ağza)."""
    K = M.KARAKTER[ad]; e = d.get("eller", {})
    sol = e.get("sol", (-128, 380)); sag = e.get("sag", (128, 380))
    def ciz(cc):
        if sol[1] < 150:
            M._kol(cc, K, -M.SHOULDER + 8, 34, sol[0], sol[1], 1, d.get("el_sol", "yumruk"))
        if sag[1] < 150:
            M._kol(cc, K, M.SHOULDER - 8, 34, sag[0], sag[1], -1, d.get("el_sag", "yumruk"))
    d["on_ciz"] = ciz
    return d


def nazife_st(t):
    nk = _k(t, "N")
    if t < BASLA["L19"]:
        return st("kizgin", t, nk, "n", bak=(0.9, 0), eller={"sol": (-128, 380), "sag": (235, 20 + 40 * math.sin(t * 13))},
                  el_sol="acik", el_sag="acik")
    if t < BASLA["N26"] and t >= UTANC1:                 # utanç: avuç alına
        e = ease(ramp(t, UTANC1, UTANC1 + 0.25))
        d = st("uzgun", t, nk, "n", kirp=e > 0.5, kizar=0.9 * e, burus=0.35 * e,
               eller={"sol": (-128, 380), "sag": (128 - 88 * e, 380 - 585 * e)}, el_sag="acik")
        d["bas_dy"] = 10 * e; d["bas_aci"] = -6 * e
        return kol_onde(d, "nazife")
    if t < BASLA["N26"]:
        return st("gulumse", t, nk, "n", bak=(0.9, 0))
    if t < GRIN:
        return st("sinsi", t, nk, "n", bak=(0.9, 0), bas_aci=-10, eller={"sol": (-128, 380), "sag": (150, 0)}, el_sag="acik")
    if t < CEYREK:
        return st("panik", t, nk, "n", bak=(0.9, 0), oval=True)
    if UTANC2 <= t < BASLA["N27"]:                         # utanç: iki el ağızda
        e = ease(ramp(t, UTANC2, UTANC2 + 0.2))
        d = st("saskin", t, nk, "n", oval=True, kizar=0.9 * e, bak=(0, 0),
               eller={"sol": (-128 + 95 * e, 380 - 470 * e), "sag": (128 - 95 * e, 380 - 470 * e)}, el_sol="acik", el_sag="acik")
        d["bas_dy"] = 6 * e
        return kol_onde(d, "nazife")
    if t < BASLA["N27"]:
        return st("gulumse", t, nk, "n", bak=(0.3, -0.9), eller={"sol": (-128, 380), "sag": (175, -300)}, el_sol="acik", el_sag="acik")
    if t < KACIS:
        return st("kizgin", t, nk, "n", bak=(0.9, 0), oval=True, eller={"sol": (-240, -90), "sag": (240, -90)}, el_sol="acik", el_sag="acik")
    if t < CAY + 1.05:
        return st("uzgun", t, nk, "n", bak=(0.9, 0.3), eller={"sol": (-70, 20), "sag": (70, 20)}, el_sol="acik", el_sag="acik")
    # çayı alıp tek dikişte içiyor
    ic = ease(ramp(t, CAY + 1.05, CAY + 1.35))
    d = st("uzgun", t, nk, "n", bak=(0.9, 0), kirp=t >= CAY + 1.35,
           eller={"sol": (-128, 380), "sag": (128 - 58 * ic, 380 - 470 * ic)}, el_sag="acik")
    d["bas_aci"] = -14 * ease(ramp(t, CAY + 1.35, CAY + 1.55)) * (1 - ease(ramp(t, CAY + 2.0, CAY + 2.2)))
    return kol_onde(d, "nazife")


def lina_st(t, bak=(-0.9, 0)):
    lk = _k(t, "L")
    grin = GRIN <= t < CEYREK
    d = st("bos", t, lk, "lina", bak=bak, kirp=False if grin else None)
    d["eller"] = {"sol": (-95, 250), "sag": (95, 250)}
    if grin:
        d["agiz"] = 0.0; d["sirit"] = True
        d["bas_aci"] = round(min(1, (t - GRIN) / 0.5) * 3) * 4
    return d


def sevim_st(t):
    if t < BOTOKS + 0.05:
        return st("gulumse", t, None, "sevim", bak=(-0.9, 0))
    if t < GRIN:                                             # yüz buruşuyor: kırgın, gücenmiş
        S0 = _uc("L20")
        p = ease(ramp(t, S0 + 0.15, S0 + 0.6))
        el = ease(ramp(t, S0 + 0.35, S0 + 0.75))
        d = st("kizgin", t, None, "sevim", bak=(-0.9, 0) if p < 0.5 else (0.6, 0.2), burus=p, kizar=0.35 * p,
               eller={"sol": (-128, 380), "sag": (128 - 100 * el, 380 - 240 * el)}, el_sag="acik")
        geri = ease(ramp(t, S0 + 0.1, S0 + 0.4))
        d["bas_dy"] = -12 * geri                              # başı geri çekiliyor
        d["bas_aci"] = 9 * geri + 3 * math.sin((t - S0) * 9) * ramp(t, S0 + 0.7, S0 + 1.0)   # çenesini kaldırıp başını çeviriyor
        return d
    if t < KACIS - 0.6:
        return st("panik", t, None, "sevim", bak=(-0.9, 0), oval=True)
    return st("kizgin", t, None, "sevim", bak=(0.9, 0), burus=1.0, kizar=0.4)


def nermin_st(t):
    if t < BOTOKS + 0.1:
        return st("gulumse", t, None, "nermin_t", bak=(-0.9, 0))
    if t < GRIN:
        return st("saskin", t, None, "nermin_t", bak=(-0.6, 0), oval=True, eller={"sol": (-128, 380), "sag": (60, -20)}, el_sag="acik")
    if t < KACIS - 0.6:
        return st("panik", t, None, "nermin_t", bak=(-0.9, 0), oval=True)
    return st("kizgin", t, None, "nermin_t", bak=(0.9, 0), ofke=0.6)


# ---------------------------------------------------------------- çekim listesi
def cekim(t):
    if t < BASLA["L19"]:
        return "N_TEK"
    if t < ZIL:
        return "L_TEK"
    if t < TARA:
        return "KAPI"
    if t < BOTOKS:
        return "SEVIM_POV"
    if t < _uc("L20"):
        return "L_TEK"
    if t < UTANC1:
        return "SEVIM_TEPKI"
    if t < BASLA["N26"]:
        return "N_UTANC"
    if t < GRIN:
        return "FISILTI"
    if t < HUYLAN:
        return "L_SIRIT"
    if t < CEYREK:
        return "KANEPE"
    if t < BASLA["L21"]:
        return "N_CEYREK"
    if t < UTANC2:
        return "CEYREK_POV"
    if t < BASLA["N27"]:
        return "N_UTANC"
    if t < BASLA["L22"]:
        return "N_BAGIR"
    if t < KACIS:
        return "KANEPE"
    if t < BASLA["N24"]:
        return "GENIS_KACIS"
    if t < BASLA["L23"]:
        return "N_KAPI"
    return "SON_IKILI"


CEKIM_BAS = {}


def _cekim_bas(t):
    """Çekimin başladığı an (yavaş yaklaşma için)."""
    ad = cekim(t)
    t0 = t
    while t0 > 0 and cekim(t0 - 0.05) == ad:
        t0 -= 0.05
    return t0


def zoom(c, z, fx_=540, fy_=960):
    c.translate(fx_, fy_); c.scale(z, z); c.translate(-fx_, -fy_)


def buhar(c, x, y, t, a=1.0):
    for k in range(4):
        ph = (t * 1.6 + k * 0.25) % 1
        elips(c, x + 30 * math.sin(k * 2 + t * 3), y - 120 * ph, 26 + 30 * ph, 26 + 30 * ph)
        c.set_source_rgba(1, 1, 1, 0.75 * a * (1 - ph)); c.fill()


def catlak(c, x, y, s, p):
    if p <= 0:
        return
    c.save(); c.translate(x, y); c.scale(s, s)
    for pts in (((-40, -60), (-20, -40), (-32, -18), (-10, 0)), ((30, -66), (18, -42), (36, -24))):
        c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)
        c.set_source_rgba(0.35, 0.15, 0.1, 0.85 * p); c.set_line_width(4); c.stroke()
    c.restore()


def balon_yazi(c, metin, x, y, t0, t, renk="#ff3b3b"):
    p = ramp(t, t0, t0 + 0.12)
    if p <= 0:
        return
    s = 0.6 + 0.4 * ease(p)
    c.save(); c.translate(x, y); c.scale(s, s); c.rotate(-0.08)
    n = 14
    c.move_to(150, 0)
    for k in range(1, 2 * n + 1):
        a = k * math.pi / n; r = 150 if k % 2 == 0 else 110
        c.line_to(r * math.cos(a), 0.6 * r * math.sin(a))
    c.close_path(); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(0, 0, 0); c.set_line_width(6); c.stroke()
    yazi(c, metin, 0, 22, 64, renk, 0)
    c.restore()


def c_sahne(c, t):
    ad = cekim(t)
    t0 = _cekim_bas(t)
    yav = (t - t0)                                   # çekim içi zaman (yavaş itme)
    if ad == "N_TEK":                                # kaynana vitrin önünde, parmak sallıyor
        mekan(c, "salon", -40)
        zoom(c, 1.0 + 0.02 * yav)
        kisi(c, 470, 1150, 1.75, "nazife", nazife_st(t), t)
        etiket(c, "KAYNANA", 470, 560, 0.15, t, "#ff8a8a")
    elif ad == "L_TEK":                              # Lina pencere önünde, tepsiyle
        mekan(c, "salon", 520)
        zoom(c, 1.0 + 0.02 * yav)
        lb = (0.0, 0) if BOTOKS <= t else (-0.9, 0)
        kisi(c, 540, 1130, 1.75, "lina", lina_st(t, lb), t)
        tepsi(c, 540, 1130 + 1.75 * 250, 1.6, t)
        etiket(c, "ROBOT GELİN", 540, 540, BASLA["L19"] + 0.05, t, "#6fe0ff")
    elif ad == "KAPI":                               # kapı açılıyor, misafirler eşikte
        c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#efe0c4")[:3]); c.fill()
        for y in range(0, H, 90):
            for x in range(-40 + (y // 90 % 2) * 60, W, 120):
                elips(c, x, y, 6, 10); c.set_source_rgba(0.85, 0.7, 0.5, 0.5); c.fill()
        c.rectangle(0, 1500, W, 420); c.set_source_rgb(*hx("#9a5e3a")[:3]); c.fill()
        p = ease(ramp(t, ZIL + 0.05, ZIL + 0.35))
        c.rectangle(250, 300, 580, 1220); dol(c, "#fff6dc", 6)            # kapı boşluğu (dışarısı aydınlık)
        g = cairo.LinearGradient(0, 300, 0, 1520); g.add_color_stop_rgba(0, 1, 1, 0.9, 1); g.add_color_stop_rgba(1, 0.95, 0.85, 0.6, 1)
        c.rectangle(256, 306, 568, 1208); c.set_source(g); c.fill()
        gir = ease(ramp(t, GIRIS, GIRIS + 0.35))
        kisi(c, 440, 1230 + 60 * (1 - gir), 1.2, "nermin_t", nermin_st(t), t)
        kisi(c, 650, 1250 + 60 * (1 - gir), 1.25, "sevim", sevim_st(t), t)
        c.save(); c.translate(250, 300); c.scale(1 - 0.85 * p, 1)       # açılan kapı kanadı
        c.rectangle(0, 0, 580, 1220); dol(c, "#6b4428", 6)
        c.rectangle(40, 60, 500, 500); c.set_source_rgba(0, 0, 0, 0.15); c.fill()
        c.rectangle(40, 640, 500, 520); c.set_source_rgba(0, 0, 0, 0.15); c.fill()
        elips(c, 520, 720, 20, 20); c.set_source_rgba(*hx("#e8c040")); c.fill()
        c.restore()
    elif ad in ("SEVIM_POV", "SEVIM_TEPKI"):        # Sevim yakın plan, yanında Nermin
        mekan(c, "salon", 360)
        zoom(c, 1.0 + 0.015 * yav)
        kisi(c, 860, 1140, 1.45, "nermin_t", nermin_st(t), t)
        kisi(c, 470, 1130, 1.8, "sevim", sevim_st(t), t)
        if ad == "SEVIM_TEPKI":
            hx_, hy_ = 470, 1130 - 160 * 1.8
    elif ad == "FISILTI":                            # kaynana Lina'nın kulağına fısıldıyor
        mekan(c, "salon", 100)
        zoom(c, 1.0 + 0.02 * yav)
        kisi(c, 720, 1160, 1.55, "lina", lina_st(t, (-0.9, 0)), t)
        c.save(); c.translate(330, 1180 + 520 * 1.6); c.rotate(math.radians(8)); c.translate(-330, -(1180 + 520 * 1.6))
        kisi(c, 330, 1180, 1.6, "nazife", nazife_st(t), t)
        c.restore()
    elif ad == "L_SIRIT":                            # aşırı yakın sırıtış
        mekan(c, "salon", 520, karart=0.25 * ramp(t, GRIN, GRIN + 0.3))
        z = 2.2 + 0.5 * ramp(t, GRIN, HUYLAN)
        zoom(c, z, 540, 820)
        kisi(c, 540, 1130, 1.75, "lina", lina_st(t, (0.0, 0)), t)
    elif ad == "KANEPE":                             # misafirler kanepede oturuyor
        mekan(c, "salon", 300)
        zoom(c, 1.12, 540, 1000)
        sok = ease(ramp(t, HUYLAN, HUYLAN + 0.25)) if t < CEYREK else 1.0
        kalk = ease(ramp(t, BASLA["L22"] + 0.6, BASLA["L22"] + 1.2)) if t >= BASLA["L22"] else 0
        kisi(c, 700 - 70 * sok, 960 - 120 * kalk, 1.15, "nermin_t", nermin_st(t), t)
        kisi(c, 380 + 60 * sok, 970 - 120 * kalk, 1.2, "sevim", sevim_st(t), t)
        c.rectangle(-50, 1380, W + 100, 600); c.set_source_rgb(*hx("#9a5e3a")[:3]); c.fill()
        c.save(); c.translate(0, -180); sehpa(c, t); c.restore()
    elif ad == "N_CEYREK":                           # kaynana çeyreği gururla gösteriyor
        mekan(c, "salon", -40)
        zoom(c, 1.0 + 0.03 * yav)
        kisi(c, 470, 1180, 1.6, "nazife", nazife_st(t), t)
        cx, cy = 470 + 1.6 * 175, 1180 - 1.6 * 300
        c.save(); c.translate(cx, cy - 70); c.scale(1.8, 1.8); ceyrek(c, 0, 0, t); c.restore()
    elif ad == "CEYREK_POV":                         # Lina'nın gözünden çeyrek
        mekan(c, "salon", -40, karart=0.35)
        c.save(); c.translate(540, 900); c.scale(5.0, 5.0); ceyrek(c, 0, 0, t); c.restore()
    elif ad == "N_UTANC":                            # kaynananın utanç yakın planı
        mekan(c, "salon", -40)
        zoom(c, 1.12 + 0.04 * yav, 470, 820)
        kisi(c, 470, 1150, 1.75, "nazife", nazife_st(t), t)
    elif ad == "N_BAGIR":
        mekan(c, "salon", -40)
        zoom(c, 1.15, 470, 760)
        kisi(c, 470, 1150, 1.75, "nazife", nazife_st(t), t)
    elif ad == "GENIS_KACIS":                        # geniş: misafirler kapıdan kaçıyor
        mekan(c, "salon", 260)
        c.rectangle(860, 520, 300, 780); dol(c, "#5a3a24", 5)
        c.rectangle(860, 520, 300, 780); c.set_source_rgba(0.98, 0.95, 0.85, 0.9); c.fill()
        kisi(c, 250, 1200, 1.1, "nazife", nazife_st(t), t)
        kisi(c, 560, 1190, 1.08, "lina", lina_st(t, (0.9, 0)), t)
        tepsi(c, 560, 1190 + 1.08 * 250, 1.03, t)
        p = ease(ramp(t, KACIS, KACIS + 0.4))
        for ad_, x0, y0, s_ in (("nermin_t", 760, 1185, 0.98), ("sevim", 640, 1210, 1.04)):
            x = x0 + 700 * p
            if x < 1400:
                kisi(c, x, y0 - 30 * math.sin(p * 9), s_, ad_, st("panik", t, None, ad_, bak=(0.9, 0), oval=True,
                     eller={"sol": (-200, -120), "sag": (200, -120)}, el_sol="acik", el_sag="acik"), t)
        if t < KACIS + 0.7:
            toz(c, 700 + 500 * p, 1500, ramp(t, KACIS, KACIS + 0.7), 3)
        sehpa(c, t)
    elif ad == "N_KAPI":                             # kaynana kapıya bakarak yıkılmış
        mekan(c, "salon", -40)
        zoom(c, 1.0 + 0.02 * yav)
        kisi(c, 470, 1150, 1.75, "nazife", nazife_st(t), t)
        ter(c, 640, 760, t)
    else:                                            # SON_IKILI: boş kanepe, kaynana çöker, Lina çay uzatır
        mekan(c, "salon", 300)
        z = 1.25 - 0.15 * ramp(t, BASLA["L23"], CAY + 0.6)
        zoom(c, z, 540, 1000)
        cok = ease(ramp(t, CAY, CAY + 0.3))
        ny = 1210 + 90 * cok
        kisi(c, 310, ny, 1.12, "nazife", nazife_st(t), t)
        yak = ease(ramp(t, CAY + 0.35, CAY + 0.8))
        lx = 760 - 190 * yak
        ld = lina_st(t, (-0.9, 0) if t < SON - 0.4 else (0.0, 0))
        uz = ease(ramp(t, CAY + 0.6, CAY + 0.95)) * (1 - ease(ramp(t, CAY + 1.05, CAY + 1.3)))
        ld["eller"] = {"sol": (-95 - 90 * uz, 250 - 140 * uz), "sag": (95, 250)}
        kisi(c, lx, 1200, 1.1, "lina", ld, t)
        tepsi(c, lx, 1200 + 1.1 * 250, 1.05, t)
        sehpa(c, KACIS + 5)
        if t >= CAY + 0.6:                               # çay bardağı: Lina'nın elinden kaynananın ağzına
            g0 = (lx + (-95 - 90) * 1.1, 1200 + (250 - 140) * 1.1 - 6)
            g1 = (310 + 70 * 1.12, ny - 60 * 1.12)
            q = ease(ramp(t, CAY + 1.05, CAY + 1.35))
            gx, gy = g0[0] + (g1[0] - g0[0]) * q, g0[1] + (g1[1] - g0[1]) * q
            egim = -1.3 * ease(ramp(t, CAY + 1.35, CAY + 1.55)) * (1 - ease(ramp(t, CAY + 2.0, CAY + 2.2)))
            dolu = 1 - ramp(t, CAY + 1.4, CAY + 1.95)
            cay_bardak(c, gx, gy, 1.15, egim, dolu)
    sars(c, t, BOTOKS, 0.25, 16); sars(c, t, _uc("L20"), 0.4, 18); sars(c, t, BASLA["N27"], 0.35, 30)
    sars(c, t, KACIS, 0.5, 26); sars(c, t, SAHTE, 0.25, 14)


# ---------------------------------------------------------------- ekran üstü katmanlar
def banner(c, t):
    p = ease(ramp(t, 0.15, 0.35)) * (1 - ramp(t, 2.9, 3.2))
    if p <= 0:
        return
    c.save(); c.translate(540 + 600 * (1 - p), 560); c.rotate(-0.04)
    yuv(c, -340, -56, 680, 112, 20); c.set_source_rgba(*hx("#f2c230")); c.fill_preserve()
    c.set_source_rgb(0.2, 0.1, 0); c.set_line_width(6); c.stroke()
    yazi(c, "BUGÜN: ALTIN GÜNÜ", 0, 22, 60, "#5a1a00", 0)
    c.restore()


def sayac(c, t):
    if t < SAYAC0:
        return
    n = sum(1 for s_ in (SAYAC1, SAYAC2, SAYAC3) if t >= s_)
    son_ = max([s_ for s_ in (SAYAC0, SAYAC1, SAYAC2, SAYAC3) if t >= s_])
    pop = max(0, 1 - (t - son_) / 0.4)
    dolu = n >= 3
    c.save(); c.translate(540, 500); c.scale(1 + 0.35 * pop, 1 + 0.35 * pop)
    yuv(c, -260, -40, 520, 80, 40); c.set_source_rgba(0.06, 0.06, 0.1, 0.85); c.fill()
    if dolu and int(t * 6) % 2 == 0:
        yuv(c, -260, -40, 520, 80, 40); c.set_source_rgba(0.9, 0.1, 0.1, 0.6); c.fill()
    yazi(c, "REZİLLİK", -125, 14, 38, "#ffffff", 0)
    for k in range(3):
        c.rectangle(0 + k * 74, -24, 62, 48)
        c.set_source_rgba(*(hx("#ff3b3b") if k < n else (0.3, 0.3, 0.35, 1))); c.fill_preserve()
        c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(3); c.stroke()
    c.restore()
    if pop > 0 and n > 0:
        yazi(c, "+1 REZİLLİK", 540, 600 - 40 * (1 - pop), 46, "#ff3b3b", 10, pop)
    if dolu and t < SAYAC3 + 1.2:
        yazi(c, "DOLDU!", 540, 640, 80, "#ff3b3b", 12, ramp(t, SAYAC3, SAYAC3 + 0.1))


def takip_kutu(c, t):
    """Küçük takip hatırlatması: sağ üstte, 1,5 sn, göze batmadan."""
    p = ramp(t, TAKIP, TAKIP + 0.15) * (1 - ramp(t, TAKIP + 1.35, TAKIP + 1.5))
    if p <= 0:
        return
    tik = t >= TAKIP + 0.75
    c.save(); c.translate(820 + 300 * (1 - ease(p)), 560)
    yuv(c, -170, -38, 340, 76, 38); c.set_source_rgba(*hx("#1fbf4a" if tik else "#e8202a", 0.92 * p)); c.fill()
    yazi(c, "TAKİP EDİLDİ ✓" if tik else "+ TAKİP ET", 0, 14, 38, "#ffffff", 0, p)
    q = ease(ramp(t, TAKIP + 0.3, TAKIP + 0.7))
    elips(c, 150 - 120 * q, 90 - 70 * q, 20, 20); c.set_source_rgba(1, 1, 1, 0.9 * p); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.5 * p); c.set_line_width(3); c.stroke()
    c.restore()


def hud_satir(c, metin, x, y, boy, renk, a, hiza=0.0):
    if a <= 0:
        return
    c.save(); c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(boy)
    e = c.text_extents(metin).x_advance; c.restore()
    x0 = x - e * hiza
    yuv(c, x0 - 18, y - boy - 6, e + 36, boy + 26, 12); c.set_source_rgba(0.02, 0.08, 0.14, 0.82 * a); c.fill()
    yazi(c, metin, x, y, boy, renk, 0, a, font="DejaVu Sans Mono", hiza=hiza)


def c_ust(c, t, hook=False):
    ad = cekim(t)
    if ad == "SEVIM_POV":
        hedef(c, 470, 1130 - 160 * 1.8, 230, t, "SEVİM HANIM", (0.3, 0.9, 1), ramp(t, TARA, TARA + 0.3))
    if ad == "CEYREK_POV":
        hedef(c, 540, 960, 260, t, "ÇEYREK ALTIN", (1, 0.85, 0.2) if t < SAHTE else (1, 0.25, 0.25), ramp(t, BASLA["L21"], BASLA["L21"] + 0.3), alt=True)
        if t >= SAHTE:
            damga(c, "SAHTE ✗", 540, 700, SAHTE, t, "#ff2a2a", 130, -0.1)
    if hook:
        return
    banner(c, t)
    takip_kutu(c, t)


def c_son(c, t):
    p = ramp(t, SON, SON + 0.2)
    if p <= 0:
        return
    c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 0.55 * p); c.fill()
    yazi(c, "Sizin altın gününüzde", 540, 760, 60, "#ffffff", 10, p)
    yazi(c, "kimin altını sahte çıktı?", 540, 845, 66, "#ffe14a", 10, p)
    yazi(c, "Yorumlara yaz!", 540, 930, 48, "#ffffff", 8, p)
    b = ramp(t, SON + 0.25, SON + 0.45)
    tik = t >= SON + 1.3
    nab = 1 + (0 if tik else 0.06 * math.sin((t - SON) * 10))
    c.save(); c.translate(540, 1260); c.scale(nab, nab)
    yuv(c, -380, -70, 760, 140, 70); c.set_source_rgba(*hx("#1fbf4a" if tik else "#e8202a", b)); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, b); c.set_line_width(6); c.stroke()
    yazi(c, "TAKİP EDİLDİ ✓" if tik else "+ TAKİP ET", 0, 26, 76, "#ffffff", 0, b)
    c.restore()
    q = ease(ramp(t, SON + 0.7, SON + 1.25))
    elips(c, 900 - 330 * q, 1480 - 200 * q, 38, 38); c.set_source_rgba(1, 1, 1, 0.95 * b); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.6 * b); c.set_line_width(4); c.stroke()


# ---------------------------------------------------------------- kare
def kare(t, hook=False, altsiz=False):
    s = M.yuzey()
    c = cairo.Context(s)
    c.save()
    c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
    c.translate(-W / 2 + 5 * math.sin(t * 1.13) + 2 * math.sin(t * 3.7), -H / 2 + 4 * math.sin(t * 1.71 + 1))
    c_sahne(c, t)
    c.restore()
    c_ust(c, t, hook)
    if not hook and t >= SKOR1 - 0.3:
        skor_tabela(c, t)
    if not altsiz and t < SON:
        altyazi(c, t)
    if not hook:
        c_son(c, t)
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
    sfx(fx("cay_tepsi"), 0.05, 0.45)
    sfx(S.whoosh(0.25), 0.25, 0.35)
    sfx(fx("robot_servo"), BASLA["L19"] - 0.1, 0.3)
    sfx(fx("hud_tarama"), BASLA["L19"], 0.3, -0.3)
    sfx(fx("kapi_zili"), ZIL - 0.2, 0.55)
    sfx(kes(dongu("misafir_ugultu", GRIN - GIRIS), GRIN - GIRIS, 0.3), GIRIS, 0.15)
    sfx(kes(dongu("kadin_sohbet", KACIS - GIRIS), KACIS - GIRIS, 0.4), GIRIS, 0.22)   # altın günü sohbeti
    for tk in (GIRIS + 1.2, HUYLAN - 0.3, CEYREK - 0.4):
        sfx(fx("cay_kasik"), tk, 0.3, 0.3)
    sfx(fx("tabak_dusme"), KACIS + 0.15, 0.55)
    sfx(fx("seyirci_ooo"), UTANC1 + 0.05, 0.45)
    sfx(fx("crash_zoom"), UTANC1 - 0.05, 0.35)
    sfx(fx("crash_zoom"), UTANC2 - 0.05, 0.35)
    sfx(fx("gulme_kisa"), UTANC2 + 0.2, 0.5)
    sfx(fx("kanepe_cokus"), CAY + 0.05, 0.6)
    sfx(fx("cay_kasik"), CAY + 0.65, 0.4)
    sfx(fx("cay_hupur"), CAY + 1.35, 0.75)
    sfx(fx("gulme_buyuk"), CAY + 2.05, 0.5)
    sfx(fx("hud_tarama"), TARA, 0.4, 0.3)
    sfx(fx("crash_zoom"), BOTOKS - 0.08, 0.55)
    sfx(fx("seyirci_ooo"), L("L20") - 0.1, 0.55)
    sfx(fx("gulme_buyuk"), L("L20") + 0.25, 0.6)
    sfx(fx("crash_zoom"), L("L20") - 0.05, 0.45)
    sfx(fx("sus_vurus"), L("L20") + 0.05, 0.4)
    sfx(fx("takip_bip"), TAKIP + 0.7, 0.35)
    sfx(fx("takip_bip"), SON + 1.25, 0.7)
    sfx(S.whoosh(0.2), TAKIP, 0.35)
    sfx(fx("led_sirit"), GRIN, 0.55)
    sfx(fx("robot_servo"), GRIN + 0.1, 0.45)
    sfx(kes(dongu("gece_cirit", CEYREK - GRIN), CEYREK - GRIN, 0.2), GRIN + 0.2, 0.5)
    sfx(fx("korku_sting"), GRIN + 0.05, 0.2)
    sfx(fx("seyirci_gasp"), HUYLAN, 0.4)
    sfx(fx("gulme_kisa"), HUYLAN + 0.35, 0.55)
    sfx(fx("altin_ting"), CEYREK + 0.05, 0.6)
    sfx(fx("hud_tarama"), CEYREK + 0.15, 0.35)
    sfx(fx("reddedildi"), SAHTE, 0.45); sfx(fx("bas_vurus"), SAHTE, 0.35)
    sfx(fx("seyirci_ooo"), L("L21") + 0.05, 0.5)
    sfx(fx("crash_zoom"), BASLA["N27"] - 0.1, 0.6)
    sfx(fx("toz_bulutu"), KACIS, 0.6)
    sfx(fx("kacis_adim"), KACIS + 0.05, 0.6, 0.4)
    sfx(fx("bardak_devril"), KACIS + 0.12, 0.6)
    sfx(fx("gulme_buyuk"), KACIS + 0.2, 0.55)
    sfx(fx("rimshot"), L("L23") + 0.02, 0.6)
    sfx(fx("gulme_buyuk"), L("L23") + 0.1, 0.7)
    sfx(S.ding(), SKOR1, 0.45)
    sfx(fx("seyirci_alkis"), SON + 0.2, 0.4)
    # müzik
    muz(kes(dongu("sitcom_altin_gunu", BASLA["N26"] + 0.3), BASLA["N26"] + 0.3, 0.4), 0.0, 0.5)
    muz(kes(dongu("sinsi_muzik", CEYREK - BASLA["N26"]), CEYREK - BASLA["N26"], 0.3), BASLA["N26"], 0.35)
    muz(kes(dongu("sitcom_altin_gunu", SON - CEYREK), SON - CEYREK, 0.3), CEYREK, 0.45)
    muz(fx("muzik_final", 0.6), SON, 0.7)
    for k, t0 in BASLA.items():
        m.ses(vox(k), t0, {"N26": 1.25}.get(k, 1.0))
    m.yaz(yol)


# ---------------------------------------------------------------- soğuk açılış: misafirler kaçıyor
GUM_Y = 470
GUM_KEL = [("ROBOT", 0, "#6fe0ff"), ("GELİN", 0, "#ffffff"), ("ALTIN", 1, "#ffe14a"), ("GÜNÜNÜ", 1, "#ffe14a"), ("BASTI!", 1, "#ff3b3b")]
GUM_T = [0.03 + 0.11 * i for i in range(len(GUM_KEL))]
H_T0 = KACIS - 0.05
H_SON = BASLA["N24"] + sure("N24") + 0.05
SOGUK = H_SON - H_T0
SARMA = 0.3
GOVDE_T0 = 0.0
TOPLAM2 = SOGUK + SARMA + TOPLAM - GOVDE_T0


def kare_final(t):
    if t < SOGUK:
        T = H_T0 + t
        s = kare(T, hook=True, altsiz=T < BASLA["N24"])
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
    f = int(0.02 * sr)
    p1 = tam[int(H_T0 * sr):int(H_SON * sr)].copy()
    p1[-f:] *= np.linspace(1, 0, f)[:, None]
    bas = np.vstack([p1[:int(SOGUK * sr)], np.zeros((int(SARMA * sr), 2), np.float32)])
    m = Miks2(SOGUK + SARMA)
    on = lambda x, t0, g: m.put(m.vox, x, t0, g)  # noqa: E731
    for g in GUM_T:
        on(gum_ses(), g - 0.005, 0.75)
    on(fx("kayit_cizik"), SOGUK - 0.02, 0.45); on(fx("geri_sar"), SOGUK, 0.55)
    tmp = yol + ".ek.wav"; m.yaz(tmp)
    ek = oku(tmp)[:len(bas)]
    ek = np.vstack([ek, np.zeros((len(bas) - len(ek), 2), np.float32)]) if len(ek) < len(bas) else ek
    govde = tam[int(GOVDE_T0 * sr):].copy()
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
        cik = os.path.join(RENDER, "ROBOT_GELIN_B5.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
        os.remove(ham); os.remove(tam)
        print(cik)
