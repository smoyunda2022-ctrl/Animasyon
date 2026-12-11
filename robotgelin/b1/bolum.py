"""ROBOT GELİN – Bölüm 1 "Hoş Geldin Gelin".

Kullanım:  python3 sesler.py  ->  python3 bolum.py still 0.3 3.5 ..  ->  python3 bolum.py render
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

M.KARAKTER["kargocu"] = dict(ten="#d9a07a", sac="#3a2a20", sacstil="emre", ust="#c8782c", ust_tip="gomlek",
                             goz="#3a2a20", kadin=False, biyik=True)
M.KARAKTER["lina_k"] = dict(M.KARAKTER["lina"], goz="#ff2a2a", far="#ff6060")

# ---------------------------------------------------------------- replikler ve zamanlama
LINES = {
    "L01": ["Terlik algılandı.", "Bu bir sevgi gösterisi mi?"],
    "N01": ["Mehmet!", "Bu ne biçim gelin?!"],
    "M01": ["Anne, bak!", "Geldi! Gelinin geldi!"],
    "L02": ["Merhaba Mehmet. Ben Lina.", "Sana sonsuza kadar hizmet edeceğim."],
    "N02": ["Gel bakalım gelin hanım...", "önce elimi öp."],
    "L03": ["Bakteri tespit edildi.", "Öpme işlemi reddedildi.", "Dezenfekte ediliyor."],
    "N03": ["Aaaa! Gözüm!", "Mehmet, kadın beni ilaçladı!"],
    "N04": ["Bu evde iki kadın olmaz."],
    "L04": ["Haklısınız. Ben kadın değilim.", "Siz de... yakında emekli olacaksınız."],
    "M02": ["Anne...", "Lina... lütfen...", "ikiniz de sakin."],
    "N05": ["Bu robotu nasıl bozarım...", "YouTube'a soracağım."],
    "L05": ["Ben de sizi nasıl bozarım...", "araştırıyorum."],
}
SIRA = ["L01", "N01", "M01", "L02", "N02", "L03", "N03", "N04", "L04", "M02", "N05", "L05"]


def _sure0(k):
    import wave
    w = wave.open(os.path.join(VP, k + ".wav")); return w.getnframes() / w.getframerate()


def _bos0(k):
    return json.load(open(os.path.join(VP, "bosluk.json")))[k]


def _plan():
    B, E = {}, {}
    B["L01"] = 0.40; t = B["L01"] + _sure0("L01")
    B["N01"] = t + 0.08; t = B["N01"] + _sure0("N01")
    E["DONMA"] = t + 0.04; E["KAPI"] = E["DONMA"] + 0.6
    B["M01"] = E["KAPI"] + 0.3; t = B["M01"] + _sure0("M01")
    E["MEHMET_GIR"] = B["M01"] + 0.15
    E["SALON_KUTU"] = B["M01"] + sum(_bos0("M01")[0]) / 2
    E["KUTU_AC"] = t + 0.02
    B["L02"] = E["KUTU_AC"] + 0.5; t = B["L02"] + _sure0("L02")
    E["YAN_BAKIS"] = t + 0.08; B["N02"] = E["YAN_BAKIS"] + 0.15; t = B["N02"] + _sure0("N02")
    E["TARAMA"] = t + 0.05; B["L03"] = E["TARAMA"] + 0.1; t = B["L03"] + _sure0("L03")
    E["RED"] = B["L03"] + _bos0("L03")[0][1]
    E["SPREY"] = B["L03"] + _bos0("L03")[1][1] + 0.05
    E["CIGLIK"] = t + 0.1; B["N03"] = E["CIGLIK"] + 0.05; t = B["N03"] + _sure0("N03")
    E["DUELLO"] = t + 0.45; B["N04"] = E["DUELLO"] + 0.55; t = B["N04"] + _sure0("N04")
    E["HUD_YAS"] = t + 0.08; B["L04"] = E["HUD_YAS"] + 0.1; t = B["L04"] + _sure0("L04")
    E["EMEKLI"] = B["L04"] + _bos0("L04")[0][1]
    E["MEHMET"] = t + 0.7; B["M02"] = E["MEHMET"] + 0.1; t = B["M02"] + _sure0("M02")
    E["GECE"] = t + 0.25; B["N05"] = E["GECE"] + 0.2; t = B["N05"] + _sure0("N05")
    E["TELEFON"] = B["N05"] + sum(_bos0("N05")[0]) / 2; E["TELEFON_SON"] = t + 0.75
    B["L05"] = E["TELEFON_SON"] + 0.05; E["KIRMIZI"] = B["L05"] + 0.35; t = B["L05"] + _sure0("L05")
    E["KART"] = t + 0.25; E["TOPLAM"] = E["KART"] + 3.0
    return B, E


BASLA, _E = _plan()
globals().update(_E)
SKOR_ZAMAN = [(_E["SPREY"] + 0.45, 0, 1), (_E["EMEKLI"] + 0.35, 0, 2)]


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    r = np.sqrt((x[np.abs(x) > 0.02] ** 2).mean())
    return x * (0.16 / max(r, 1e-6))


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
    y = 1290 if not (GECE <= t < KART) else 1330
    c.save()
    telefonda = TELEFON <= t < TELEFON_SON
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


SKOR = SKOR_ZAMAN   # (zaman, kaynana puanı, lina puanı)


def skor_durum(t):
    k = l = 0
    for ts, dk, dl in SKOR:
        if t >= ts:
            k, l = dk, dl
    return k, l


def skor_tabela(c, t, y=395, sabit=False):
    k, l = skor_durum(t)
    son = max([ts for ts, _, _ in SKOR if ts <= t], default=-9)
    pop = 0 if sabit else max(0, 1 - (t - son) / 0.35)
    c.save(); c.translate(540, y); c.scale(1 + 0.25 * pop, 1 + 0.25 * pop)
    yuv(c, -330, -42, 660, 84, 42); c.set_source_rgba(0.06, 0.06, 0.1, 0.82); c.fill()
    yuv(c, -330, -42, 660, 84, 42); c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(3); c.stroke()
    yazi(c, "KAYNANA", -190, 13, 34, "#ff6b6b", 0)
    yazi(c, "%d - %d" % (k, l), 0, 17, 50, "#ffffff", 0)
    yazi(c, "LİNA", 200, 13, 34, "#6fe0ff", 0)
    c.restore()
    if pop > 0 and not sabit:
        yazi(c, "+1", 715 + 40 * (1 - pop), y - 60 - 80 * (1 - pop), 56, "#6fe0ff", 8, pop)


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


def terlik(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    c.move_to(-130, 0); c.curve_to(-130, -60, 120, -70, 140, -10); c.curve_to(150, 40, -120, 60, -130, 0); c.close_path()
    dol(c, "#2b5fa8", 6)
    c.move_to(-100, 4); c.curve_to(-100, -30, 100, -40, 118, -6); c.set_source_rgba(1, 1, 1, 0.25); c.set_line_width(8); c.stroke()
    c.move_to(-10, -48); c.curve_to(0, -120, 110, -110, 120, -30); c.set_source_rgba(*hx("#f2c14e")); c.set_line_width(34); c.stroke()
    c.move_to(-10, -48); c.curve_to(0, -120, 110, -110, 120, -30); c.set_source_rgba(0.2, 0.12, 0.05, 0.5); c.set_line_width(3); c.stroke()
    c.restore()


def kutu(c, x, y, s, kapak=0.0):
    """Dev karton kutu. x,y alt orta. kapak: 0 kapalı -> 1 uçtu."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-260, -620, 520, 620); dol(c, "#c9925a", 6)
    c.rectangle(-260, -620, 520, 620); c.set_source_rgba(0.5, 0.3, 0.1, 0.12); c.fill()
    c.rectangle(-30, -620, 60, 620); c.set_source_rgba(0.85, 0.75, 0.55, 0.7); c.fill()     # bant
    yazi(c, "MADE IN CHINA", 0, -470, 54, "#2a1a10", 0)
    yazi(c, "GELİN · 1 ADET", 0, -390, 46, "#b8202a", 0)
    c.save(); c.translate(0, -250); c.rotate(-0.08)
    yuv(c, -170, -42, 340, 84, 10); c.set_source_rgba(*hx("#b8202a")); c.set_line_width(8); c.stroke()
    yazi(c, "KIRILACAK EŞYA", 0, 16, 40, "#b8202a", 0); c.restore()
    for k in range(3):                       # bu tarafı yukarı okları
        c.save(); c.translate(-150 + k * 150, -110)
        c.move_to(0, -40); c.line_to(-22, -8); c.line_to(22, -8); c.close_path(); c.set_source_rgba(0.15, 0.1, 0.05, 0.8); c.fill()
        c.rectangle(-6, -10, 12, 40); c.fill(); c.restore()
    if kapak < 1:                            # kapak
        c.save(); c.translate(-280, -620); c.rotate(-1.9 * ease(kapak)); c.translate(0, -1400 * kapak * kapak)
        c.rectangle(0, -40, 560, 50); dol(c, "#b07a45", 6); c.restore()
    c.restore()


def sprey(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -34, -40, 68, 150, 14); dol(c, "#e8f4ff", 5)
    c.rectangle(-30, 0, 60, 60); c.set_source_rgba(*hx("#3aa0e0")); c.fill()
    yazi(c, "%99,9", 0, 38, 18, "#ffffff", 0)
    c.rectangle(-14, -70, 28, 32); dol(c, "#ffffff", 4)
    c.rectangle(14, -64, 26, 12); dol(c, "#ffffff", 3)
    c.restore()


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


def tepki(ad, t, d):
    """Sesin gidişatına göre dinleyen/konuşan tepkileri."""
    if ad == "m":
        if MEHMET_GIR <= t < KUTU_AC:
            d["kizar"] = 0.55
        elif KUTU_AC <= t < YAN_BAKIS:
            d["kizar"] = 0.3 + 0.7 * ramp(t, KUTU_AC + 0.6, KUTU_AC + 1.1)
            if t >= KUTU_AC + 0.7 and d["ifade"] == "saskin":
                d["ifade"] = "gulumse"
        elif KART <= t:
            d["kizar"] = 0.7
    elif ad == "n":
        L01_2 = BASLA["L01"] + bosluk()["L01"][0][1] if bosluk().get("L01") else 1.2
        if L01_2 <= t < BASLA["N01"]:
            d["ifade"] = "kizgin"; d["ofke"] = 0.5 * ramp(t, L01_2, L01_2 + 0.4)
        elif BASLA["N01"] <= t < DONMA:
            d["ofke"] = 0.8
        elif RED <= t < SPREY:
            d["ofke"] = 0.45 * ramp(t, RED, RED + 0.3)
        elif DUELLO <= t < HUD_YAS:
            d["ofke"] = 0.65
        elif EMEKLI <= t < MEHMET:
            d["ofke"] = ramp(t, EMEKLI + 0.15, EMEKLI + 0.9)
            if t > EMEKLI + 0.9:
                d["ifade"] = "kizgin"
            d["bas_dy"] = d.get("bas_dy", 0) + 14 * (1 - ramp(t, EMEKLI, EMEKLI + 0.25)) * (t >= EMEKLI)
        elif MEHMET <= t < GECE:
            d["ofke"] = 0.4
    elif ad == "lina":
        nk = konusan(t)
        if nk and nk[0] == "N" and d.get("_k") is None:          # kaynana konuşurken: servo kafa eğme + kırpma
            d["bas_aci"] = d.get("bas_aci", 0) + 9 * (1 if int((t - BASLA[nk]) * 1.5) % 2 else -1)
    return d


def st(ifade, t, k=None, ad="", **kw):
    d = dict(ifade=ifade, agiz=agiz(t, k) if k else 0.0, kirp=kirp(t, len(ad) * 0.37), bob=3 * math.sin(t * 2.2 + len(ad)),
             _k=k, _ad=ad, vis=vis(t, k) if k else None)
    d.update(kw)
    return tepki(ad, t, d)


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


POP.update(nazife=(0.62, BASLA["N01"], YAN_BAKIS, SPREY + 0.05, CIGLIK, DUELLO + 0.35),
           mehmet=(SALON_KUTU, KUTU_AC + 0.1, MEHMET, BASLA["M02"] + 0.5, BASLA["M02"] + 1.7),
           lina=(0.62, KUTU_AC + 0.9, RED, DUELLO + 0.4, KIRMIZI),
           kargocu=(KAPI + 0.05,))


# ---------------------------------------------------------------- çekimler
YAKALA = 0.62
GUM1, GUM2 = 0.02, 0.26
NAZ_K, LIN_K = (250, 1150, 1.08), (850, 1130, 1.08)
ATIS = 0.24          # kaynananın elinden çıkış
KOL_UZA = 0.44       # teleskopik kolun fırlaması
KOL_GERI = 1.15      # kanca ikili kadrajı


YAK_XY = (575, 905)


def terlik_yol(t):
    """Kaynananın elinden Lina'nın yüzüne; teleskopik kol yarı yolda yakalar, sonra geri çeker."""
    x0, y0 = NAZ_K[0] + NAZ_K[2] * 215, NAZ_K[1] - NAZ_K[2] * 250
    if t < ATIS:
        return x0, y0, 0.95, -0.6
    if t < YAKALA:
        p = (t - ATIS) / (YAKALA - ATIS)
        return x0 + (YAK_XY[0] - x0) * p, y0 + (YAK_XY[1] - y0) * p - 70 * math.sin(p * math.pi), 0.95, -0.6 + 4.2 * p
    hx_, hy_ = kol_uc(t)
    return hx_ + 5, hy_ - 35, 0.95, 0.2


def kol_uc(t):
    """Teleskopik kolun ucu (dünya koordinatı)."""
    lx, ly, ls = LIN_K
    om = (lx - ls * 100, ly + ls * 40)
    dur = (lx - ls * 140, ly + ls * 300)
    if t < KOL_UZA:
        return dur
    if t < YAKALA:
        p = ease((t - KOL_UZA) / (YAKALA - KOL_UZA))
        return dur[0] + (YAK_XY[0] - dur[0]) * p, dur[1] + (YAK_XY[1] - dur[1]) * p
    p = ease(ramp(t, KOL_GERI, KOL_GERI + 0.35))
    son = (lx - ls * 205, ly - ls * 60)          # terliği göğsünün önünde tutar
    return YAK_XY[0] + (son[0] - YAK_XY[0]) * p, YAK_XY[1] + (son[1] - YAK_XY[1]) * p


def teleskop_kol(c, t):
    lx, ly, ls = LIN_K
    ox, oy = lx - ls * 100, ly + ls * 40
    hx_, hy_ = kol_uc(t)
    dx, dy = hx_ - ox, hy_ - oy
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    c.save(); c.set_line_cap(1)
    for i, (w, renk) in enumerate(((56, "#c9d0db"), (44, "#dfe4ec"), (34, "#eef1f6"))):
        a = L * i / 3; b = L
        c.move_to(ox + ux * a, oy + uy * a); c.line_to(ox + ux * b, oy + uy * b)
        c.set_source_rgb(0.12, 0.1, 0.12); c.set_line_width(w + 8); c.stroke()
        c.move_to(ox + ux * a, oy + uy * a); c.line_to(ox + ux * b, oy + uy * b)
        c.set_source_rgba(*hx(renk)); c.set_line_width(w); c.stroke()
        if i:                                       # boğum halkası + mavi led
            elips(c, ox + ux * a, oy + uy * a, w / 2 + 6, w / 2 + 6); dol(c, "#9aa3b2", 3.5)
            elips(c, ox + ux * a, oy + uy * a, 6, 6); c.set_source_rgba(0.3, 0.9, 1, 1); c.fill()
    elips(c, hx_, hy_, 30, 30); dol(c, "#f4f6fa", 4)
    for k in range(4):
        a = math.atan2(uy, ux) + (k - 1.5) * 0.45
        c.move_to(hx_ + 22 * math.cos(a), hy_ + 22 * math.sin(a)); c.line_to(hx_ + 44 * math.cos(a), hy_ + 44 * math.sin(a))
        c.set_source_rgb(0.12, 0.1, 0.12); c.set_line_width(17); c.stroke()
        c.move_to(hx_ + 22 * math.cos(a), hy_ + 22 * math.sin(a)); c.line_to(hx_ + 44 * math.cos(a), hy_ + 44 * math.sin(a))
        c.set_source_rgba(*hx("#f4f6fa")); c.set_line_width(10); c.stroke()
    c.restore()


def c_kanca(c, t):
    """1) Yakın plan: kaynana köpürür, terliği fırlatır. 2) Savrulma: Lina bakmadan teleskopik koluyla havada kapar."""
    salon(c, 280, True)
    nx, ny, ns = NAZ_K
    yakin = t < 0.30
    if yakin:                                       # kaynananın yüzüne çarpma yakınlaşma
        z = 2.05 - 0.15 * ease(ramp(t, 0, 0.3))
        fx_, fy_ = nx + 40, ny - ns * 175
        c.translate(540, 820); c.scale(z, z); c.translate(-fx_, -fy_)
    else:
        yakinlas(c, t, 0.3, 1.0 + 0.04 * (t - 0.3), 540, 1000, 3)
    sars(c, t, GUM1, 0.2, 16); sars(c, t, GUM2, 0.22, 30)
    yakala = t >= YAKALA
    if yakala:
        sars(c, t, YAKALA, 0.3, 22)
    geri = ease(ramp(t, -0.05, ATIS))              # kolu arkaya alıp fırlatır
    ileri = ease(ramp(t, ATIS - 0.04, ATIS + 0.06))
    el_s = (60 + 150 * ileri - 30 * geri * (1 - ileri), -330 + 90 * ileri)
    kisi(c, nx, ny, ns, "nazife", st("saskin" if t > YAKALA + 0.1 else "kizgin", t, None, "n", bak=(0.8, 0),
                                      eller={"sol": (-128, 380), "sag": el_s}, el_sag="acik",
                                      ofke=1.0 if t < YAKALA else 0.6, oval=t > YAKALA + 0.1), t)
    lx, ly, ls = LIN_K
    uza = t >= KOL_UZA
    kisi(c, lx, ly, ls, "lina", st("bos" if t < YAKALA + 0.5 else "gulumse", t, "L01", "lina", bak=(0.3, 0), kirp=False,
                                    eller={"sol": (-150, 330) if not uza else (-60, 40), "sag": (128, 380)}), t)
    if uza:
        teleskop_kol(c, t)
        if KOL_UZA <= t < YAKALA + 0.1:            # kolun fırlama izi
            hx_, hy_ = kol_uc(t)
            for k in range(3):
                c.move_to(hx_ + 40 + k * 30, hy_ + 30 + k * 18); c.line_to(hx_ + 150 + k * 40, hy_ + 100 + k * 26)
                c.set_source_rgba(0.5, 0.95, 1, 0.8); c.set_line_width(6); c.stroke()
    tx, ty, s_, aci = terlik_yol(t)
    if t >= ATIS - 0.02 or yakin:
        terlik(c, tx, ty, s_, aci)
    if ATIS <= t < YAKALA:                         # hız çizgileri
        for k in range(4):
            c.move_to(tx - 90 - k * 30, ty - 30 + k * 22); c.line_to(tx - 220 - k * 40, ty - 10 + k * 26)
            c.set_source_rgba(1, 1, 1, 0.7); c.set_line_width(6); c.stroke()
    if yakala:
        for k in range(12):                         # darbe çizgileri
            a = k * 0.53
            r0 = 90 + 300 * ramp(t, YAKALA, YAKALA + 0.25)
            c.move_to(YAK_XY[0] + math.cos(a) * r0, YAK_XY[1] + math.sin(a) * r0)
            c.line_to(YAK_XY[0] + math.cos(a) * (r0 + 90), YAK_XY[1] + math.sin(a) * (r0 + 90))
            c.set_source_rgba(1, 1, 1, 0.9 * (1 - ramp(t, YAKALA, YAKALA + 0.35))); c.set_line_width(8); c.stroke()
        q = ramp(t, YAKALA, YAKALA + 0.08) * (1 - ramp(t, YAKALA + 0.45, YAKALA + 0.6))
        if q > 0:
            c.save(); c.translate(YAK_XY[0] - 120, YAK_XY[1] - 150); c.rotate(-0.2); c.scale(0.6 + 0.4 * q, 0.6 + 0.4 * q)
            yazi(c, "ŞAK!", 0, 0, 96, "#ffe14a", 14, q); c.restore()


def c_kanca_ust(c, t):
    tx, ty, s_, _ = terlik_yol(t)
    if t < 0.3:
        pass
    elif t < YAKALA:
        hedef(c, tx, ty, 120, t, "HEDEF: TERLİK · 42 km/s")
    else:
        hedef(c, tx, ty, 120, t, "YAKALANDI", (0.3, 1, 0.5))
        hedef(c, NAZ_K[0], NAZ_K[1] - NAZ_K[2] * 165, 135, t, "SİNİR %%%d" % min(99, 70 + int((t - YAKALA) * 25)),
              kilit=ramp(t, 1.1, 1.3))
    # konu cümlesi: iki darbeyle ekrana çakılır ve kalır
    for (metin, yy, renk, t0, zemin, boy) in (("OĞLUM ÇİN'DEN", 1440, "#ffffff", GUM1, "#111111", 64),
                                             ("ROBOT GELİN ALDI!", 1545, "#ffe14a", GUM2, "#d4142a", 72)):
        if t < t0:
            continue
        p = ease(ramp(t, t0, t0 + 0.09))
        sc = 2.6 - 1.6 * p + 0.08 * math.sin(min(1, (t - t0) / 0.25) * math.pi) * (t > t0 + 0.09)
        c.save(); c.translate(540, yy); c.rotate(-0.035 if renk != "#ffffff" else 0.02); c.scale(sc, sc)
        c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(boy)
        gen = c.text_extents(metin).x_advance + 50
        yuv(c, -gen / 2, -boy * 0.95, gen, boy * 1.35, 14); c.set_source_rgba(*hx(zemin, min(1, p * 1.5))); c.fill()
        c.restore()
        c.save(); c.translate(540, yy); c.rotate(-0.035 if renk != "#ffffff" else 0.02); c.scale(sc, sc)
        yazi(c, metin, 0, boy * 0.12, boy, renk, 0, min(1, p * 1.5))
        c.restore()
        if t < t0 + 0.12:                         # çarpma flaşı
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.45 * (1 - (t - t0) / 0.12)); c.fill()


def c_nazife_sok(c, t):
    salon(c, 300, True)
    yakinlas(c, t, BASLA["N01"] - 0.04, 1.45, 540, 780)
    sars(c, t, BASLA["N01"], 0.35, 18)
    kisi(c, 540, 1080, 1.35, "nazife", st("panik", t, "N01", "n", eller={"sol": (-62 + 8 * math.sin(t * 31), -40), "sag": (62 - 8 * math.sin(t * 29), -40)}), t)


def c_donma(c, t):
    c_nazife_sok(c, DONMA - 0.02)


def donma_ust(c, t):
    p = ramp(t, DONMA + 0.1, DONMA + 0.22)
    yazi(c, "1 SAAT ÖNCE", 540, 700, 110, "#ffffff", 16, p)
    if int(t * 8) % 2 == 0:
        yazi(c, "◄◄", 540, 560, 90, "#ffffff", 12, 0.8 * p)


def kapi_sahnesi(c, t):
    """Kapı zili kamerası: apartman koridoru, kargocu + dev kutu, Mehmet koşarak gelir."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.72, 0.7, 0.66); c.fill()
    c.rectangle(0, 1250, W, 670); c.set_source_rgb(0.5, 0.48, 0.45); c.fill()
    for x in range(0, W, 120):
        c.move_to(x, 1250); c.line_to(x - 200, 1920); c.set_source_rgba(0, 0, 0, 0.2); c.set_line_width(3); c.stroke()
    c.rectangle(760, 520, 260, 740); dol(c, "#7a5a40", 5)
    c.rectangle(40, 360, 200, 140); dol(c, "#f0f0f0", 3)
    yazi(c, "AİDAT", 140, 450, 34, "#333333", 0)
    tk = t - KAPI
    kx = 370 - 30 * math.sin(min(1, tk / 0.6) * 1.6)
    kisi(c, kx, 1000, 1.05, "kargocu", st("bos", t, None, "kargo", eller={"sol": (-150, 300), "sag": (150, 300)}), t)
    kutu(c, kx + 40, 1640, 0.95)
    if t >= MEHMET_GIR:
        mx = 1300 - 560 * ease(ramp(t, MEHMET_GIR, MEHMET_GIR + 0.3))
        kisi(c, mx, 980, 1.15, "mehmet", st("gulumse", t, "M01", "m", eller={"sol": (-200, -150 + 50 * math.sin(t * 16)), "sag": (200, -150 - 50 * math.sin(t * 16))}, bob=14 * abs(math.sin(t * 16))), t)


@functools.lru_cache(None)
def balikgozu():
    import cv2
    yy, xx = np.indices((H, W), np.float32)
    nx, ny = (xx - W / 2) / (W / 2), (yy - H / 2) / (W / 2)
    r = np.sqrt(nx * nx + ny * ny)
    k = 1 + 0.32 * r * r
    return (nx / k * (W / 2) + W / 2).astype(np.float32), (ny / k * (W / 2) + H / 2).astype(np.float32), cv2


def kapi_post(s, t):
    mx, my, cv2 = balikgozu()
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    yy, xx = np.indices((H, W), np.float32)
    vin = 1 - 0.5 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    gurultu = rng.normal(0, 6, (H, W)).astype(np.float32)
    for ch in range(3):
        g = cv2.remap(a[..., ch].astype(np.float32), mx, my, cv2.INTER_LINEAR)
        a[..., ch] = np.clip(g * vin * 1.08 + gurultu, 0, 255).astype(np.uint8)
    s.mark_dirty()
    c = cairo.Context(s)
    yazi(c, "KAPI KAMERASI · 1", 80, 420, 34, "#ffffff", 5, 0.9, font="DejaVu Sans Mono", hiza=0)
    yazi(c, "19:02:%02d" % (int((t - KAPI) * 3) + 11), 1000, 420, 34, "#ffffff", 5, 0.9, font="DejaVu Sans Mono", hiza=1)
    if int(t * 2) % 2 == 0:
        elips(c, 80, 470, 12, 12); c.set_source_rgb(1, 0.2, 0.2); c.fill()
        yazi(c, "CANLI", 104, 482, 30, "#ffffff", 5, 0.9, font="DejaVu Sans Mono", hiza=0)
    zl = ramp(t, KAPI, KAPI + 0.05) * (1 - ramp(t, KAPI + 0.7, KAPI + 0.9))
    if zl > 0:
        yazi(c, "DİNG DONG!", 540, 620, 72, "#ffe14a", 10, zl)


def c_salon_kutu(c, t):
    """Salonda kutu; Mehmet sarılır, kutu açılır, Lina doğrulur."""
    salon(c, 260)
    sars(c, t, KUTU_AC, 0.35, 14)
    kp = ramp(t, KUTU_AC, KUTU_AC + 0.45)
    lina_y = 1700 - 640 * ease(ramp(t, KUTU_AC + 0.15, KUTU_AC + 0.75))
    if t >= KUTU_AC + 0.1:
        acik = t > KUTU_AC + 0.65
        kisi(c, 540, lina_y, 1.15, "lina", st("bos" if not acik else "gulumse", t, "L02", "lina",
                                              kirp=(not acik) or kirp(t, 1.1), bak=(0, 0)), t)
        if t < KUTU_AC + 1.2:
            for k in range(7):
                a = -math.pi / 2 + (k - 3) * 0.22
                c.move_to(540, 1100); c.line_to(540 + math.cos(a) * 1500, 1100 + math.sin(a) * 1500)
                c.set_source_rgba(0.6, 0.95, 1, 0.25 * (1 - ramp(t, KUTU_AC + 0.5, KUTU_AC + 1.2))); c.set_line_width(60); c.stroke()
    kutu(c, 540, 1880, 1.15, kp if t >= KUTU_AC else 0)
    sis(c, 540, 1180, 380, 0.9 * ramp(t, KUTU_AC, KUTU_AC + 0.2) * (1 - ramp(t, KUTU_AC + 0.7, KUTU_AC + 1.6)))
    if t < KUTU_AC:
        kisi(c, 860, 1120, 1.2, "mehmet", st("gulumse", t, "M01", "m", eller={"sol": (-230, 260), "sag": (-60, 300)}, bak=(-0.6, 0)), t)
        for k in range(3):
            M.kalp(c, 760 + k * 70, 760 - ((t * 160 + k * 60) % 200), 1.4, 0.9)
    else:
        kisi(c, 900, 1150, 1.15, "mehmet", st("saskin", t, None, "m", eller={"sol": (-150, -80), "sag": (150, -80)}, bak=(-0.8, 0)), t)
    if t >= KUTU_AC + 0.65:
        p = 1 - ramp(t, KUTU_AC + 0.65, KUTU_AC + 1.1)
        for sx in (-1, 1):
            M.parilti(c, 540 + sx * 48, lina_y - 1.15 * 165, 2.6 * p, p)


def lina_el(t):
    p = t - BASLA["L02"]
    if 0 <= p < 1.5:
        return dict(eller={"sol": (-60, 320), "sag": (190 + 22 * (1 if int(p * 8) % 2 else -1), -150)}, el_sag="acik")
    return dict(eller={"sol": (-60, 320), "sag": (60, 320)})


def c_lina_tanisma(c, t):
    salon(c, 260, True)
    yakinlas(c, t, BASLA["L02"] - 0.1, 1.12, 540, 800, 3.5)
    kisi(c, 300, 1220, 1.15, "mehmet", st("gulumse", t, None, "m", bak=(0.7, -0.2)), t)
    for k in range(2):
        M.kalp(c, 230 + k * 120, 740 - ((t * 140 + k * 70) % 160), 1.2, 0.8)
    kisi(c, 680, 1080, 1.35, "lina", st("gulumse", t, "L02", "lina", bak=(-0.5, 0), **lina_el(t)), t)


def c_yan_bakis(c, t):
    """Alttan açı: kaynana tepeden bakar, yüzüklü elini uzatır."""
    salon(c, 200, True, 0.25)
    yakinlas(c, t, YAN_BAKIS, 1.5, 560, 760, 0.12)
    sars(c, t, YAN_BAKIS, 0.25, 10)
    c.translate(540, 1900); c.scale(1.0, 1.06); c.translate(-540, -1900)      # alttan bakış: dikey uzama
    uzat = ease(ramp(t, BASLA["N02"] + 1.3, BASLA["N02"] + 1.7))
    el = {"sol": (-128, 380), "sag": (128 + 120 * uzat, 380 - 330 * uzat)}
    kisi(c, 540, 1080, 1.3, "nazife", st("sinsi", t, "N02", "n", bak=(0.9, 0.1), eller=el, el_sag="acik"), t)
    if uzat > 0.5:
        hx_, hy_ = 540 + 1.3 * (128 + 120 * uzat), 1080 + 1.3 * (380 - 330 * uzat)
        for k in range(3):
            elips(c, hx_ - 10 + k * 14, hy_ - 30, 9, 9); dol(c, "#f2c14e", 2.5)


TAR_N, TAR_L = (330, 1180, 1.15), (790, 1160, 1.15)


def c_tarama(c, t):
    """İkili yan kadraj: Lina uzatılan eli lazerle tarar, reddeder, kaynananın yüzüne sprey sıkar."""
    salon(c, 240, True, 0.1)
    yakinlas(c, t, TARAMA, 1.05, 540, 1000, 3)
    nx, ny, ns = TAR_N
    sprey_p = ramp(t, SPREY, SPREY + 0.15)
    bugu = ramp(t, SPREY + 0.1, SPREY + 0.5)
    el_n = (200, 140) if t < SPREY else (40 + 10 * math.sin(t * 25), -150)
    kisi(c, nx, ny, ns, "nazife", st("sinsi" if t < RED else ("saskin" if t < SPREY else "panik"), t, None, "n",
                                      bak=(0.9, 0), eller={"sol": (-128, 380), "sag": el_n}, el_sag="acik", bugu=bugu,
                                      oval=False), t)
    hx_, hy_ = nx + ns * 200, ny + ns * 140
    lx, ly, ls = TAR_L
    lina_el_ = {"sol": (-220, 0), "sag": (128, 380)} if t >= SPREY - 0.3 else {"sol": (-128, 380), "sag": (128, 380)}
    kisi(c, lx, ly, ls, "lina", st("bos", t, "L03", "lina", bak=(-0.9, 0.2 if t < SPREY else 0), kirp=False,
                                    eller=lina_el_, el_sol="acik"), t)
    if t < SPREY - 0.3 and t > TARAMA + 0.2:      # lazer tarama
        gx, gy = lx - ls * 42, ly - ls * 165
        yy = hy_ - 60 + 120 * (0.5 + 0.5 * math.sin((t - TARAMA) * 7))
        c.move_to(gx, gy); c.line_to(hx_ - 70, yy); c.line_to(hx_ + 70, yy); c.close_path()
        c.set_source_rgba(0.3, 0.9, 1, 0.22); c.fill()
        c.move_to(hx_ - 70, yy); c.line_to(hx_ + 70, yy); c.set_source_rgba(0.5, 1, 1, 0.95); c.set_line_width(5); c.stroke()
    if t < SPREY + 0.1:
        for k in range(3):
            elips(c, hx_ - 10 + k * 14, hy_ - 30, 9, 9); dol(c, "#f2c14e", 2.5)
        p = ramp(t, TARAMA + 0.2, TARAMA + 0.5)
        if p > 0:
            for k in range(14):
                a = k * 2.1 + t * 2
                r = 30 + (k * 13) % 50
                elips(c, hx_ + math.cos(a) * r, hy_ - 10 + math.sin(a) * r * 0.7, 5, 5)
                c.set_source_rgba(0.4, 1, 0.3, 0.85 * p); c.fill()
    if t >= SPREY - 0.3:                           # sprey Lina'nın elinde, kaynanaya doğru
        sx_, sy_ = lx + ls * -220, ly + ls * 0 - 30
        c.save(); c.translate(sx_, sy_); c.scale(-1, 1); sprey(c, 0, 0, 1.4); c.restore()
        for i, t0 in enumerate((SPREY, SPREY + 0.4)):
            p = ramp(t, t0, t0 + 0.4)
            if p > 0:
                fx_ = sx_ - 70 - (sx_ - 70 - nx) * p
                sis(c, fx_, sy_ - 40 - (sy_ - (ny - ns * 165)) * p, 80 + 160 * p, 1 - ramp(t, t0 + 0.5, t0 + 1.2))
    return hx_, hy_


def c_tarama_ust(c, t, hx_, hy_):
    p = ramp(t, TARAMA + 0.15, TARAMA + 0.4)
    if p > 0 and t < SPREY:
        say = int(4200000 * ease(ramp(t, TARAMA + 0.2, TARAMA + 1.1)))
        hedef(c, hx_, hy_ - 10, 95, t, "BAKTERİ: " + f"{say:,}".replace(",", "."), kilit=p)
    damga(c, "ÖPME: REDDEDİLDİ", 540, 640, RED, t)
    if t >= SPREY:
        yazi(c, "DEZENFEKSİYON %%%d" % min(100, int((t - SPREY) * 140)), 540, 520, 44, "#8ff0ff", 6, 0.95, font="DejaVu Sans Mono")


def c_ciglik(c, t):
    salon(c, 200, True, 0.1)
    yakinlas(c, t, CIGLIK, 1.3, 540, 760, 0.1)
    sars(c, t, CIGLIK, 1.4, 22)
    kisi(c, 540, 1100, 1.35, "nazife", st("panik", t, "N03", "n", kirp=False, bugu=1 - 0.5 * ramp(t, CIGLIK + 2.2, CIGLIK + 3.5),
                                          eller={"sol": (-40 + 14 * math.sin(t * 22), -150), "sag": (40 - 14 * math.sin(t * 20), -150)}), t)
    sis(c, 540, 820, 300, 0.6 * (1 - ramp(t, CIGLIK + 0.3, CIGLIK + 1.6)))
    for k in range(9):                           # tespih taneleri saçılır
        p = ramp(t, CIGLIK + 0.3, CIGLIK + 1.6)
        if 0 < p < 1:
            a = -math.pi / 2 + (k - 4) * 0.3
            x = 540 + math.cos(a) * 600 * p
            y = 1250 + math.sin(a) * 700 * p + 1500 * p * p
            elips(c, x, y, 16, 16); dol(c, "#2f7a5a", 3)


def c_duello(c, t):
    """Bölünmüş ekran düello: sol Nazife, sağ Lina; western gökyüzü, VS."""
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hx("#ffb347")[:3]); g.add_color_stop_rgb(0.6, *hx("#e2583e")[:3]); g.add_color_stop_rgb(1, *hx("#5a2030")[:3])
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(12):
        a = k * math.pi / 6 + t * 0.2
        c.move_to(540, 1000); c.arc(540, 1000, 1600, a, a + 0.12); c.close_path(); c.set_source_rgba(1, 1, 1, 0.06); c.fill()
    gir = ease(ramp(t, DUELLO, DUELLO + 0.35))
    for (ad, x0, ifade, k, bak) in (("nazife", 270, "kizgin", "N04", (0.9, 0)), ("lina", 810, "bos", "L04", (-0.9, 0))):
        x = x0 + (-600 if x0 < 540 else 600) * (1 - gir)
        c.save()
        c.move_to(0 if x0 < 540 else 540 + 80, 0); c.line_to(540 + 80 if x0 < 540 else W, 0)
        c.line_to(540 - 80 if x0 < 540 else W, H); c.line_to(0 if x0 < 540 else 540 - 80, H); c.close_path(); c.clip()
        kirp_ = False if ad == "lina" else kirp(t)
        ek = {}
        if ad == "nazife" and BASLA["N04"] <= t < BASLA["N04"] + sure("N04") + 0.3:
            ek = dict(eller={"sol": (-128, 380), "sag": (120 + 26 * math.sin(t * 15), -90)}, el_sag="acik")
        kisi(c, x, 1180, 1.7, ad, st(ifade, t, k, ad, bak=bak, kirp=kirp_, **ek), t)
        c.restore()
    c.move_to(540 + 80, 0); c.line_to(540 - 80, H); c.set_source_rgb(1, 1, 1); c.set_line_width(14); c.stroke()
    vs = ramp(t, DUELLO + 0.35, DUELLO + 0.5)
    if vs > 0:
        c.save(); c.translate(540, 1560); c.scale(0.6 + 0.4 * ease(vs) + 0.04 * math.sin(t * 20), 0.6 + 0.4 * ease(vs)); c.rotate(-0.1)
        yazi(c, "VS", 0, 50, 170, "#ffe14a", 22, vs); c.restore()
    tx = -200 + ((t - DUELLO) * 420) % 1500
    c.save(); c.translate(tx, 1760); c.rotate((t - DUELLO) * 6)
    for k in range(8):
        c.arc(0, 0, 50 + 6 * (k % 3), k * 0.8, k * 0.8 + 2.4); c.set_source_rgba(0.55, 0.38, 0.2, 0.9); c.set_line_width(5); c.stroke()
    c.restore()


def c_hud_yas(c, t):
    salon(c, 200, True, 0.15)
    yakinlas(c, t, HUD_YAS, 1.08, 540, 800, 4)
    kisi(c, 540, 1100, 1.4, "nazife", st("kizgin" if t < EMEKLI else "saskin", t, None, "n", bak=(0, 0)), t)


def c_hud_yas_ust(c, t):
    hud(c, t)
    hedef(c, 540, 1100 - 1.4 * 170, 230, t, "YAŞ ANALİZİ: %d" % int(67 * ease(ramp(t, HUD_YAS + 0.2, HUD_YAS + 1.0))),
          kilit=ramp(t, HUD_YAS, HUD_YAS + 0.3))
    if t >= EMEKLI:
        damga(c, "ÖNERİ: EMEKLİLİK", 540, 1450, EMEKLI, t, "#ffb02a", 66)


def c_mehmet(c, t):
    """Üstten açı: Mehmet ortada, kafası iki yana savrulur."""
    salon(c, 260, True)
    yakinlas(c, t, MEHMET, 1.05, 540, 900, 3)
    kisi(c, 120, 1180, 1.2, "nazife", st("kizgin", t, None, "n", bak=(0.9, 0)), t)
    kisi(c, 960, 1180, 1.2, "lina", st("bos", t, None, "lina", bak=(-0.9, 0), kirp=False), t)
    k = "M02"
    sb = bosluk()[k]
    s1 = BASLA[k] + (sb[0][0] if sb else 0.5); s2 = BASLA[k] + (sb[1][0] if len(sb) > 1 else 2)
    hedef_b = -1 if t < s1 else (1 if t < s2 else 0)
    onceki = -1 if t < s2 else 1
    gecis = ease(ramp(t, s1 if t < s2 else s2, (s1 if t < s2 else s2) + 0.1))
    b = onceki + (hedef_b - onceki) * gecis if t >= s1 else -1
    kisi(c, 540, 1060, 1.35, "mehmet", st("panik", t, k, "m", bak=(b, 0), bas_aci=-16 * b,
                                         eller={"sol": (-170, 60 + 40 * math.sin(t * 7)), "sag": (170, 60 + 40 * math.sin(t * 7 + 1.5))}, el_sol="acik", el_sag="acik"), t)
    ter(c, 640, 680, t)


@functools.lru_cache(None)
def gece_yuzey():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1600, 1920)
    c = cairo.Context(s)
    _salon(c)
    c.rectangle(0, 0, 1600, 1920); c.set_source_rgba(0.02, 0.03, 0.12, 0.86); c.fill()
    return s


def c_gece(c, t):
    c.set_source_surface(gece_yuzey(), -200, 0); c.paint()
    yakinlas(c, t, GECE, 1.04, 540, 800, 6)
    gl = ramp(t, BASLA["L05"] - 0.4, BASLA["L05"] + 0.1)
    if gl > 0:
        kir = t >= KIRMIZI
        c.save(); c.push_group()
        kisi(c, 870, 700, 0.8, "lina_k" if kir else "lina", st("bos", t, "L05", "lina", kirp=False, bak=(-0.6, 0)), t)
        c.pop_group_to_source(); c.paint_with_alpha(0.3 * gl); c.restore()
        for sx in (-1, 1):
            gx, gy = 870 + sx * 0.8 * 42, 700 - 0.8 * 165
            col = (1, 0.15, 0.15) if kir else (0.3, 0.9, 1)
            rg = cairo.RadialGradient(gx, gy, 0, gx, gy, 40)
            rg.add_color_stop_rgba(0, *col, 0.9 * gl); rg.add_color_stop_rgba(1, *col, 0)
            c.arc(gx, gy, 40, 0, 2 * math.pi); c.set_source(rg); c.fill()
            elips(c, gx, gy, 10, 7); c.set_source_rgba(*col, gl); c.fill()
    kisi(c, 470, 1220, 1.45, "nazife", st("sinsi", t, "N05", "n", bak=(0.3, 0.3)), t)
    rg = cairo.RadialGradient(470, 1100, 50, 470, 1000, 700)
    rg.add_color_stop_rgba(0, 0.5, 0.7, 1, 0.0); rg.add_color_stop_rgba(1, 0.0, 0.02, 0.1, 0.55)
    c.rectangle(0, 0, W, H); c.set_source(rg); c.fill()


def gece_ust(c, t):
    yuv(c, 40, 260, 1000, 1400, 60); c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(6); c.stroke()
    if int(t * 2) % 2 == 0:
        elips(c, 100, 420, 12, 12); c.set_source_rgb(1, 0.2, 0.2); c.fill()
    yazi(c, "KAYIT  00:%02d" % (int(t - GECE) + 3), 124, 432, 32, "#ffffff", 5, 0.95, font="DejaVu Sans Mono", hiza=0)
    yazi(c, "ÖN KAMERA", 980, 432, 28, "#ffffff", 5, 0.8, font="DejaVu Sans Mono", hiza=1)
    elips(c, 540, 1560, 52, 52); c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(7); c.stroke()
    elips(c, 540, 1560, 38, 38); c.set_source_rgba(1, 0.2, 0.2, 0.9); c.fill()


def c_telefon(c, t):
    """Telefon ekranı: video sitesinde arama, sonuç '1. YOL: SU' (genel arayüz, marka yok)."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.03, 0.03, 0.05); c.fill()
    yuv(c, 120, 250, 840, 1480, 70); c.set_source_rgb(0.1, 0.1, 0.12); c.fill()
    yuv(c, 150, 290, 780, 1400, 46); c.set_source_rgb(0.97, 0.97, 0.98); c.fill()
    p = t - TELEFON
    yuv(c, 190, 380, 700, 90, 45); dol(c, "#ffffff", 3)
    sorgu = "robot nasıl bozulur"
    n = min(len(sorgu), int(p * 22))
    yazi(c, sorgu[:n] + ("|" if int(t * 4) % 2 else ""), 240, 440, 40, "#222222", 0, hiza=0)
    elips(c, 840, 425, 22, 22); c.set_source_rgba(0.3, 0.3, 0.3, 0.9); c.set_line_width(5); c.stroke()
    sonuc = (("1. YOL: SU", "#3aa0e0", "2,1 Mn izlenme"), ("2. YOL: MIKNATIS", "#c0392b", "880 B izlenme"),
             ("3. YOL: FİŞİNİ ÇEK", "#2e8b57", "54 B izlenme"))
    for i, (bas, renk, alt) in enumerate(sonuc):
        a = ramp(t, TELEFON + 0.75 + i * 0.12, TELEFON + 0.9 + i * 0.12)
        if a <= 0:
            continue
        y = 530 + i * 360
        c.save(); c.translate(0, 40 * (1 - a))
        yuv(c, 190, y, 700, 260, 20); c.set_source_rgba(*hx(renk, a)); c.fill()
        elips(c, 540, y + 130, 50, 50); c.set_source_rgba(1, 1, 1, 0.85 * a); c.fill()
        c.move_to(528, y + 105); c.line_to(528, y + 155); c.line_to(565, y + 130); c.close_path(); c.set_source_rgba(*hx(renk, a)); c.fill()
        yazi(c, bas, 540, y + 70, 46, "#ffffff", 7, a)
        yazi(c, alt, 200, y + 300, 28, "#666666", 0, a, hiza=0)
        c.restore()
    if t >= TELEFON + 1.1:                         # parmak birinci sonuca dokunur
        q = ramp(t, TELEFON + 1.1, TELEFON + 1.35)
        fx_, fy_ = 600 + 200 * (1 - q), 700 + 500 * (1 - q)
        elips(c, fx_, fy_, 60, 75); dol(c, "#e9b996", 4)
        if q >= 1:
            elips(c, 600, 640, 40 + 30 * ramp(t, TELEFON + 1.35, TELEFON + 1.6), 40 + 30 * ramp(t, TELEFON + 1.35, TELEFON + 1.6))
            c.set_source_rgba(1, 1, 1, 0.5 * (1 - ramp(t, TELEFON + 1.35, TELEFON + 1.6))); c.fill()


def c_kart(c, t):
    p = t - KART
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.08, 0.05, 0.07); c.fill()
    for k in range(16):
        a = k * math.pi / 8 + t * 0.15
        c.move_to(540, 900); c.arc(540, 900, 1500, a, a + 0.1); c.close_path(); c.set_source_rgba(0.9, 0.2, 0.3, 0.08); c.fill()
    s = 1 + 0.5 * (1 - ease(ramp(t, KART, KART + 0.25)))
    c.save(); c.translate(540, 520); c.scale(s, s)
    yazi(c, "ROBOT GELİN", 0, 0, 120, "#ff4a5a", 16); c.restore()
    kisi(c, 300, 1000, 0.8, "nazife", st("sinsi", t, None, "n", bak=(0.9, 0)), t)
    kisi(c, 780, 1000, 0.8, "lina", st("gulumse", t, None, "lina", bak=(-0.9, 0)), t)
    # kaynananın elinde su bardağı
    c.save(); c.translate(430, 1180)
    c.move_to(-34, -60); c.line_to(34, -60); c.line_to(26, 40); c.line_to(-26, 40); c.close_path()
    c.set_source_rgba(0.75, 0.9, 1, 0.6); c.fill_preserve(); kont(c, 4)
    c.rectangle(-30, -20, 60, 58); c.set_source_rgba(0.3, 0.65, 1, 0.6); c.fill(); c.restore()
    c.save(); c.translate(0, 0); skor_tabela(c, t, 690, True); c.restore()
    a = ramp(t, KART + 0.3, KART + 0.55)
    yazi(c, "YARIN: KAYNANA SUYLA DENİYOR", 540, 1330, 50, "#7fe3ff", 9, a)
    b = ramp(t, KART + 0.8, KART + 1.05)
    yazi(c, "Sen kimin tarafındasın?", 540, 1430, 54, "#ffffff", 10, b)
    yazi(c, "KAYNANA mı, LİNA mı? Yaz!", 540, 1505, 54, "#ffe14a", 10, b)
    d = ramp(t, KART + 1.3, KART + 1.5)
    yazi(c, "2. BÖLÜM YARIN 20:00", 540, 1600, 44, "#ffffff", 8, d * (0.75 + 0.25 * math.sin(p * 6)))


# ---------------------------------------------------------------- kare
def kare(t, skorsuz=False):
    s = M.yuzey()
    c = cairo.Context(s)
    ust = None
    c.save()
    if not (KAPI <= t < SALON_KUTU):              # el kamerası: hafif nefes alan kadraj
        c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
        c.translate(-W / 2 + 5 * math.sin(t * 1.13) + 2 * math.sin(t * 3.7), -H / 2 + 4 * math.sin(t * 1.71 + 1))
    if t < BASLA["N01"] - 0.02:
        c_kanca(c, t); ust = ("kanca", None)
    elif t < DONMA:
        c_nazife_sok(c, t)
    elif t < KAPI:
        c_donma(c, t); ust = ("donma", None)
    elif t < SALON_KUTU:
        kapi_sahnesi(c, t); c.restore(); kapi_post(s, t); c = cairo.Context(s); c.save(); ust = ("bos", None)
    elif t < BASLA["L02"] + 0.35:
        c_salon_kutu(c, t)
    elif t < YAN_BAKIS:
        c_lina_tanisma(c, t)
    elif t < TARAMA:
        c_yan_bakis(c, t)
    elif t < CIGLIK:
        h = c_tarama(c, t); ust = ("tarama", h)
    elif t < DUELLO:
        c_ciglik(c, t)
    elif t < HUD_YAS:
        c_duello(c, t)
    elif t < MEHMET:
        c_hud_yas(c, t); ust = ("hud_yas", None)
    elif t < GECE:
        c_mehmet(c, t)
    elif t < TELEFON:
        c_gece(c, t); ust = ("gece", None)
    elif t < TELEFON_SON:
        c_telefon(c, t)
    elif t < KART:
        c_gece(c, t); ust = ("gece", None)
    else:
        c_kart(c, t); ust = ("kart", None)
    c.restore()
    if ust:
        if ust[0] == "kanca":
            c_kanca_ust(c, t)
        elif ust[0] == "donma":
            a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            g = (0.11 * a[..., 0] + 0.59 * a[..., 1] + 0.3 * a[..., 2]).astype(np.uint8)
            for ch in range(3):
                a[..., ch] = g
            s.mark_dirty()
            donma_ust(c, t)
        elif ust[0] == "tarama":
            c_tarama_ust(c, t, *ust[1])
        elif ust[0] == "hud_yas":
            c_hud_yas_ust(c, t)
        elif ust[0] == "gece":
            gece_ust(c, t)
    if TARAMA <= t < GECE and not skorsuz:
        skor_tabela(c, t)
    if t < KART:
        altyazi(c, t)
    # kesmelerde savrulma (whip pan): yatay hareket bulanıklığı + kayma
    for i, kt in enumerate((BASLA["N01"] - 0.02, KAPI, SALON_KUTU, YAN_BAKIS, TARAMA, CIGLIK, DUELLO, HUD_YAS, MEHMET,
                            GECE, TELEFON, TELEFON_SON, KART)):
        if kt <= t < kt + 0.12 and not skorsuz:
            import cv2
            p = (t - kt) / 0.12
            a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            w_ = int(140 * (1 - p) ** 1.5) * 2 + 1
            b = cv2.blur(a, (w_, 1))
            b = np.roll(b, int((1 if i % 2 else -1) * 160 * (1 - p) ** 2), axis=1)
            a[:] = b; s.mark_dirty()
            c = cairo.Context(s)
    if KIRMIZI <= t < KIRMIZI + 0.12:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0, 0, 0.35 * (1 - (t - KIRMIZI) / 0.12)); c.fill()
    filigran(c)
    return s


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


def miks(yol):
    m = Miks2(TOPLAM)
    sfx = lambda x, t0, g=1.0, pan=0.0: m.put(m.sfx, x, t0, g, pan)  # noqa: E731
    muz = lambda x, t0, g=1.0: m.put(m.muz, x, t0, g)  # noqa: E731
    L = lambda k: BASLA[k] + sure(k)  # noqa: E731
    # --- kanca: ağır çekim terlik, robot eli yakalar
    sfx(fx("terlik_ucus"), 0.0, 0.7)
    sfx(fx("hud_tarama"), 0.0, 0.35, 0.3)
    sfx(fx("terlik_yakala"), YAKALA - 0.05, 0.9); sfx(fx("bas_vurus"), YAKALA - 0.03, 0.45)
    sfx(S.whoosh(0.18), ATIS - 0.03, 0.6, -0.3)
    sfx(fx("robot_servo"), KOL_UZA - 0.02, 0.7, 0.3); sfx(S.whoosh(0.16), KOL_UZA, 0.5, 0.3)
    sfx(fx("robot_servo"), KOL_GERI, 0.45, 0.3)
    sfx(fx("seyirci_ooo"), YAKALA + 0.15, 0.3)
    for g in (GUM1, GUM2):                          # konu cümlesi çakılırken GÜM
        sfx(fx("bas_vurus"), g - 0.01, 1.0); sfx(fx("crash_zoom"), g - 0.12, 0.35)
    # skor tabelası
    for ts in SKOR:
        sfx(S.ding(), ts[0], 0.45); sfx(fx("seyirci_alkis"), ts[0] + 0.05, 0.18)
    sfx(fx("gulme_kisa"), L("L01") - 0.25, 0.55)
    # --- N01 ani yakınlaşma
    sfx(fx("crash_zoom"), BASLA["N01"] - 0.18, 0.7)
    # --- donma + geri sarma
    sfx(fx("kayit_cizik"), DONMA, 0.9); sfx(fx("geri_sar"), DONMA + 0.2, 0.6)
    # --- kapı kamerası
    sfx(fx("kapi_zili"), KAPI + 0.02, 0.8)
    sfx(fx("kosu_adim"), MEHMET_GIR, 0.6, 0.4)
    # --- salon, kutu
    sfx(fx("kalp_cirpinti"), SALON_KUTU + 0.1, 0.5)
    sfx(fx("bant_yirt"), KUTU_AC - 0.4, 0.7)
    sfx(fx("kapak_ucus"), KUTU_AC, 0.7); sfx(fx("kutu_ac"), KUTU_AC + 0.02, 0.6)
    sfx(fx("robot_acilis"), KUTU_AC + 0.15, 0.75)
    sfx(fx("seyirci_ooo"), KUTU_AC + 0.6, 0.45)
    # --- yan bakış
    sfx(fx("crash_zoom"), YAN_BAKIS - 0.15, 0.6)
    sfx(fx("dun_dun"), YAN_BAKIS + 0.02, 0.5)
    sfx(fx("yuzuk_parilti"), BASLA["N02"] + 1.6, 0.45)
    # --- HUD el, red, sprey
    sfx(fx("robot_servo"), TARAMA, 0.35)
    sfx(fx("hud_tarama"), TARAMA + 0.2, 0.4, 0.3)
    sfx(fx("bakteri"), TARAMA + 0.35, 0.3, -0.3)
    sfx(fx("reddedildi"), RED, 0.45)
    sfx(fx("sprey"), SPREY - 0.05, 0.75)
    sfx(fx("seyirci_ooo"), L("L03") + 0.02, 0.6)
    # --- çığlık
    sfx(fx("crash_zoom"), CIGLIK - 0.15, 0.6)
    sfx(fx("tespih"), CIGLIK + 0.3, 0.6, 0.2)
    sfx(fx("gulme_buyuk"), L("N03") - 0.1, 0.65)
    # --- düello
    sfx(fx("western"), DUELLO, 0.75)
    sfx(fx("bas_vurus"), DUELLO + 0.38, 0.4)
    # --- HUD yaş
    sfx(fx("robot_servo"), HUD_YAS, 0.3)
    sfx(fx("hud_tarama"), HUD_YAS + 0.1, 0.3, 0.3)
    sfx(fx("reddedildi"), EMEKLI, 0.25)
    sfx(fx("seyirci_ooo"), L("L04") + 0.0, 0.6)
    sfx(fx("rimshot"), L("L04") + 0.05, 0.8)
    sfx(fx("gulme_buyuk"), L("L04") + 0.55, 0.55)
    # --- Mehmet
    for x in bosluk()["M02"]:
        sfx(S.whoosh(0.14), BASLA["M02"] + x[0], 0.35)
    sfx(fx("ter_damla"), MEHMET + 0.4, 0.4)
    sfx(fx("trombon"), L("M02") - 0.05, 0.6)
    sfx(fx("seyirci_aww"), L("M02") + 0.4, 0.4)
    # --- gece
    sfx(fx("gece_cirit"), GECE, 0.5); sfx(fx("gece_cirit"), TELEFON_SON, 0.5)
    # --- telefon: yazma tıkları, sonuçlar, dokunma
    for i in range(19):
        sfx(S.tik(), TELEFON + i / 22, 0.18, 0.1)
    sfx(S.ding(), TELEFON + 0.8, 0.25)
    sfx(fx("seyirci_ooo"), TELEFON + 1.0, 0.35)
    sfx(S.tik(), TELEFON + 1.35, 0.5)
    sfx(fx("kamera_kayit"), GECE + 0.1, 0.5)
    sfx(fx("robot_servo"), BASLA["L05"] - 0.6, 0.3)
    sfx(fx("korku_sting"), KIRMIZI, 0.55)
    sfx(fx("seyirci_gasp"), KIRMIZI + 0.25, 0.45)
    # --- kart
    sfx(fx("kart_gecis"), KART - 0.1, 0.6)
    sfx(fx("seyirci_alkis"), KART + 0.3, 0.45)
    # --- müzik
    muz(dongu("muzik_sitcom", DUELLO - (KAPI + 0.9)), KAPI + 0.9, 0.55)
    robot_arp(KUTU_AC + 0.8, L("L02"), m, 0.04)
    muz(dongu("muzik_sitcom", GECE - (HUD_YAS + 0.1)), HUD_YAS + 0.1, 0.5)
    muz(dongu("muzik_gerilim", KART - GECE), GECE, 0.5)

    muz(fx("muzik_final", 0.6), KART, 0.8)
    # --- replikler
    for k, t0 in BASLA.items():
        g = {"N05": 1.15, "L05": 1.2}.get(k, 1.0)
        m.ses(vox(k), t0, g)
    m.yaz(yol)


# ---------------------------------------------------------------- soğuk açılış: çığlık + kelime kelime GÜM
SOGUK = 3.55                     # çığlık sahnesi
LINA_EK = 1.15                   # ters çekim: Lina sakin "Dezenfekte ediliyor."
SARMA = 0.42                     # "◄◄ 1 SAAT ÖNCE"
SOG_T0 = BASLA["N03"] - 0.02     # çığlık sahnesinin bölümdeki yeri
GUM_KEL = [("OĞLUM", 0, "#ffffff"), ("ÇİN'DEN", 0, "#ffffff"), ("ROBOT", 1, "#ffe14a"), ("GELİN", 1, "#ffe14a"),
           ("ALDI!", 1, "#ff3b3b")]
GUM_T = [0.66 + 0.36 * i for i in range(len(GUM_KEL))]     # "Aaaa!" bittikten sonra
TOPLAM2 = SOGUK + LINA_EK + SARMA + (TOPLAM - KAPI)


def l03_son():
    return BASLA["L03"] + bosluk()["L03"][1][1] - 0.04      # "Dezenfekte ediliyor." başı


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
        c.save(); c.translate(W / 2, 560 + sat * 130); c.scale(olc, olc); c.translate(-W / 2, -(560 + sat * 130))
        x = W / 2 - gen / 2
        y = 560 + sat * 130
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


def ilk_kare(c, t):
    """Sessiz izleyen için de ilk an dolu olsun: soldan yüze sprey jeti + 'BU NE?!' yazısı."""
    yx, yy = 540, 920                              # kaynananın yüzü (ekran)
    if t < 0.75:
        a = 1 - ramp(t, 0.45, 0.75)
        rng_ = np.random.default_rng(7)
        for i in range(70):                        # damlacıklar soldan yüze akar
            f = (t * 2.6 + rng_.random()) % 1
            x = -40 + (yx - 60 + 40) * f
            y = 760 + (yy - 760) * f + rng_.normal(0, 26) * f
            r = 3 + 5 * rng_.random()
            elips(c, x, y, r, r); c.set_source_rgba(0.85, 0.95, 1, 0.85 * a); c.fill()
        c.move_to(-40, 745); c.line_to(yx - 40, yy - 70); c.line_to(yx - 40, yy + 70); c.line_to(-40, 790); c.close_path()
        g = cairo.LinearGradient(-40, 0, yx, 0)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.75 * a); g.add_color_stop_rgba(1, 0.85, 0.95, 1, 0.25 * a)
        c.set_source(g); c.fill()
        for k in range(5):                         # yüzde patlayan bulut
            p = ramp(t, 0.0 + k * 0.05, 0.4 + k * 0.05)
            elips(c, yx - 30 + 40 * math.cos(k * 1.7), yy + 30 * math.sin(k * 2.3), 60 + 170 * p, 50 + 140 * p)
            c.set_source_rgba(0.95, 0.98, 1, 0.55 * (1 - p) * a); c.fill()
    if t < GUM_T[0]:                               # büyük kelimeler gelene kadar
        p = 0.65 + 0.35 * ease(ramp(t, 0, 0.06))      # ilk karede de görünür
        c.save(); c.translate(540 + 8 * math.sin(t * 60), 600); c.rotate(-0.06); c.scale(1.6 - 0.6 * p, 1.6 - 0.6 * p)
        yazi(c, "BU NE?!", 0, 40, 130, "#ffe14a", 20, p)
        c.restore()


def kare_final(t):
    """Yayın sırası: çığlık (soğuk açılış) -> geri sarma -> bölüm kapı zilinden devam."""
    if t < SOGUK:
        sh = sum(1 for g in GUM_T if g <= t < g + 0.1)
        s = kare(SOG_T0 + t, skorsuz=True)
        c = cairo.Context(s)
        if sh:                                   # her GÜM'de sarsıntı + flaş
            g = max(g for g in GUM_T if g <= t)
            a = 1 - (t - g) / 0.1
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.28 * a); c.fill()
            import numpy as _np
            arr = _np.ndarray((H, W, 4), _np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            arr[:] = _np.roll(arr, int(18 * a * (1 if int(g * 10) % 2 else -1)), axis=0); s.mark_dirty()
            c = cairo.Context(s)
        ilk_kare(c, t)
        kelime_gum(c, t)
        return s
    if t < SOGUK + LINA_EK:                      # ters çekim: Lina'ya yakın, ifadesiz
        T = l03_son() + (t - SOGUK)
        s = M.yuzey(); c = cairo.Context(s)
        c.save()
        z = 1.75 + 0.06 * (t - SOGUK)
        c.translate(540, 980); c.scale(z, z); c.translate(-TAR_L[0], -(TAR_L[1] - TAR_L[2] * 150))
        c_tarama(c, T)
        c.restore()
        if t < SOGUK + 0.1:
            import cv2
            a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            p = (t - SOGUK) / 0.1
            a[:] = np.roll(cv2.blur(a, (int(120 * (1 - p)) * 2 + 1, 1)), int(150 * (1 - p) ** 2), axis=1); s.mark_dirty()
            c = cairo.Context(s)
        altyazi(c, T); filigran(c)
        kelime_gum(c, t)
        return s
    t0 = SOGUK + LINA_EK
    if t < t0 + SARMA:                           # hızlı geri sarma (renkli, VHS çizgili)
        p = (t - t0) / SARMA
        s = kare(SOG_T0 + SOGUK * (1 - p), skorsuz=True)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        for y in range(int(p * 900) % 240, H, 240):
            a[y:y + 14] = 255 - a[y:y + 14]
        a[..., :3] = np.clip(a[..., :3].astype(np.int16) * 0.75, 0, 255).astype(np.uint8)
        s.mark_dirty()
        c = cairo.Context(s)
        yazi(c, "◄◄", 540, 760, 110, "#ffffff", 12, 0.9)
        yazi(c, "1 SAAT ÖNCE", 540, 930, 110, "#ffe14a", 16)
        return s
    return kare(KAPI + (t - t0 - SARMA))


def miks_final(yol, tam_wav):
    """Soğuk açılış sesi + geri sarma + bölüm sesinin kapı zilinden sonrası."""
    import wave
    m = Miks2(SOGUK + LINA_EK + SARMA)
    m.ses(vox("N03"), BASLA["N03"] - SOG_T0, 1.0)
    i0 = int((l03_son() - BASLA["L03"]) * S.SR)
    m.ses(vox("L03")[max(0, i0):], SOGUK + 0.0 + max(0, -i0) / S.SR, 1.0)
    # açılış efektleri konuşma kısmasına takılmasın: doğrudan ön kanala
    on = lambda x, t0, g: m.put(m.vox, x, t0, g)  # noqa: E731
    on(fx("sprey"), 0.0, 0.35)
    on(fx("tespih"), 0.35, 0.3)
    for g in GUM_T:                              # GÜM: kalın darbe + kısa çarpma
        on(gum_ses(), g - 0.005, 0.8)
    on(S.whoosh(0.14), SOGUK - 0.04, 0.35)
    on(fx("sprey"), SOGUK + 0.1, 0.25)
    on(fx("gulme_buyuk"), SOGUK + LINA_EK - 0.25, 0.5)
    tg = SOGUK + LINA_EK
    on(fx("kayit_cizik"), tg - 0.02, 0.45); on(fx("geri_sar"), tg, 0.55)
    tmp = yol + ".bas.wav"; m.yaz(tmp)
    def oku(p_):
        w = wave.open(p_); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32); w.close()
        return x
    a = oku(tmp); b = oku(tam_wav)[int(KAPI * S.SR):]
    n = int((SOGUK + LINA_EK + SARMA) * S.SR)
    a = a[:n]
    if len(a) < n:
        a = np.vstack([a, np.zeros((n - len(a), 2), np.float32)])
    x = np.vstack([a * 0.6, b])
    w = wave.open(yol, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(S.SR)
    w.writeframes(np.clip(x, -32767, 32767).astype(np.int16).tobytes()); w.close()
    os.remove(tmp)


# ---------------------------------------------------------------- komutlar
def still(ts):
    d = os.path.join(HERE, "kontrol"); os.makedirs(d, exist_ok=True)
    for t in ts:
        kare(float(t)).write_to_png(os.path.join(d, "k_%05.2f.png" % float(t)))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    if cmd == "still":
        still(sys.argv[2:])
    elif cmd == "still2":
        d = os.path.join(HERE, "kontrol"); os.makedirs(d, exist_ok=True)
        for t_ in sys.argv[2:]:
            kare_final(float(t_)).write_to_png(os.path.join(d, "f_%05.2f.png" % float(t_)))
    elif cmd == "ses":
        os.makedirs(RENDER, exist_ok=True); miks(os.path.join(RENDER, "ses.wav"))
    elif cmd == "render":
        os.makedirs(RENDER, exist_ok=True)
        tam = os.path.join(RENDER, "ses_tam.wav"); miks(tam)
        ses = os.path.join(RENDER, "ses.wav"); miks_final(ses, tam)
        ham = os.path.join(RENDER, "_ham.mp4")
        M.render(kare_final, TOPLAM2, ham, None, is_say=4)
        cik = os.path.join(RENDER, "ROBOT_GELIN_B1.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
        os.remove(ham)
        print(cik)
