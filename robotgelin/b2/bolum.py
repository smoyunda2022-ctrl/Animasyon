"""ROBOT GELİN – Bölüm 2 "Su".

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
    "N06": ["Lina kızım...", "susamışsındır.", "Al, iç şu suyu."],
    "L06": ["Teşekkürler anneciğim.", "Ben elektrikle beslenirim."],
    "N07": ["Öyle mi...", "O zaman plan B."],
    "L07": ["Su...", "su algı... algılandıdıdı..."],
    "N08": ["Bozuldu! Bozuldu! Yaşasın!"],
    "L08": ["Su direnci:", "IP68."],
    "L09": ["Yıkama modu başlatılıyor."],
    "N09": ["Mehmet!", "Gelinin beni yıkadı!"],
    "L10": ["Yıkama tamamlandı.", "Kurutma başlıyor."],
    "M03": ["Anne... neden ıslaksın?"],
    "N10": ["Sorma oğlum.", "Sorma."],
    "L11": ["Annenizi yıkadım.", "Program: hassas yıkama, kırk derece."],
    "N11": ["Çin'den gelen...", "Çin'le gider."],
    "L12": ["Kargonuzu... takip ediyorum."],
}
SIRA = list(LINES)


def _l08_son():
    return json.load(open(os.path.join(VP, "bosluk.json")))["L08"][1][0] + 0.12


def _sure0(k):
    import wave
    w = wave.open(os.path.join(VP, k + ".wav")); d = w.getnframes() / w.getframerate()
    return min(d, _l08_son()) if k == "L08" else d


def _bos0(k):
    return json.load(open(os.path.join(VP, "bosluk.json")))[k]


def _plan():
    B, E = {}, {}
    son = lambda k: B[k] + _sure0(k)  # noqa: E731
    E["MUTFAK"] = 0.0
    B["N06"] = 0.25
    B["L06"] = son("N06") + 0.12
    E["PLANB"] = son("L06") + 0.3; B["N07"] = E["PLANB"] + 0.12
    E["KOVA"] = son("N07") + 0.15
    E["KAYMA"] = E["KOVA"] + 0.35; E["ATIS"] = E["KOVA"] + 0.5; E["SPLASH"] = E["KOVA"] + 1.35
    E["ARIZA"] = E["SPLASH"] + 0.3; B["L07"] = E["ARIZA"] + 0.08
    E["ZAFER"] = son("L07") + 0.05; B["N08"] = E["ZAFER"] + 0.03
    E["SKOR1"] = B["N08"] + 2.2
    E["SESSIZ"] = son("N08") + 1.1                       # replikten sonra halay müziği tek başına
    E["REBOOT"] = E["SESSIZ"] + 0.3
    B["L08"] = E["REBOOT"] + 0.4
    B["L09"] = son("L08") + 0.12; E["DRUM"] = B["L09"] + 0.15
    E["YIKAMA"] = son("L09") + 0.1
    B["N09"] = E["YIKAMA"] + 0.3
    B["L10"] = son("N09") + 0.12
    E["KURUTMA"] = B["L10"] + sum(_bos0("L10")[0]) / 2
    E["GOZLUK"] = E["KURUTMA"] + 0.5
    E["SKOR2"] = son("L10") + 0.55
    E["MEHMET_GEL"] = son("L10") + 1.25
    B["M03"] = E["MEHMET_GEL"] + 0.4
    B["N10"] = son("M03") + 0.12
    B["L11"] = son("N10") + 0.15
    E["GECE"] = son("L11") + 0.45
    E["TELEFON"] = E["GECE"]; E["SIPARIS"] = E["TELEFON"] + 0.75; E["TELEFON_SON"] = E["TELEFON"] + 1.45
    B["N11"] = E["TELEFON_SON"] + 0.15
    B["L12"] = son("N11") + 0.15; E["KIRMIZI"] = B["L12"] + 0.3
    E["KART"] = son("L12") + 0.3; E["TOPLAM"] = E["KART"] + 3.0
    return B, E


BASLA, _E = _plan()
globals().update(_E)



@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    r = np.sqrt((x[np.abs(x) > 0.02] ** 2).mean())
    x = x * (0.16 / max(r, 1e-6))
    if k == "L08":                                  # "Teşekkürler, tam yıkanma vaktiydi" kesildi
        n = int(_l08_son() * S.SR); x = x[:n].copy(); f = int(0.06 * S.SR); x[-f:] *= np.linspace(1, 0, f)[:, None] if x.ndim == 2 else np.linspace(1, 0, f)
    if k == "L07":                                  # arıza sesi: tepeleri ez, gövdeyi büyüt
        x = np.tanh(x * 2.5) * 0.55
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



# ================================================================ B2'ye özgü
M.KARAKTER["lina_k"] = dict(M.KARAKTER["lina"], goz="#ff2a2a", far="#ff6060")
M.KARAKTER["lina_off"] = dict(M.KARAKTER["lina"], goz="#2a3038", far=None)
M.KARAKTER["nazife_g"] = dict(M.KARAKTER["nazife"], gozluk=False)
M.KARAKTER["nazife_banyo"] = dict(M.KARAKTER["nazife"], yazma=None, ust="#e9b996")
M.KARAKTER["nazife_banyo_g"] = dict(M.KARAKTER["nazife_banyo"], gozluk=False)
M.KARAKTER["nazife_bornoz"] = dict(M.KARAKTER["nazife"], yazma=None, gozluk=False, ust="#f4efe4")


def _uc(k):
    return BASLA[k] + sure(k)


SKOR = [(-9, 0, 2), (SKOR1, 1, 2), (SKOR2, 1, 3)]   # (zaman, kaynana, lina)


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
        if BASLA["L06"] + 1.1 <= t < PLANB:
            d["ofke"] = 0.4 * ramp(t, BASLA["L06"] + 1.1, BASLA["L06"] + 1.5)
        elif REBOOT + 0.6 <= t < YIKAMA:
            d["ofke"] = 0.6 * ramp(t, BASLA["L08"] + 0.8, BASLA["L08"] + 1.6)
        elif BASLA["N10"] - 0.1 <= t < GECE:
            d["ofke"] = 0.75 + 0.25 * ramp(t, BASLA["L11"], BASLA["L11"] + 1.2)
    elif ad == "m":
        if BASLA["L11"] <= t < GECE:
            d["kizar"] = 0.6 * ramp(t, BASLA["L11"] + 0.3, BASLA["L11"] + 0.9)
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


POP.update(nazife=(KAYMA, ZAFER + 0.05, YIKAMA + 0.3, BASLA["N10"]),
           nazife_g=(BASLA["N10"],),
           lina=(SPLASH, REBOOT, BASLA["L11"] + 0.9),
           mehmet=(MEHMET_GEL + 0.35,))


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


# ---------------------------------------------------------------- çekimler
MUT_N, MUT_L = (300, 1180, 1.15), (800, 1160, 1.15)


def c_mutfak(c, t):
    mekan(c, "mutfak", 260)
    yakinlas(c, t, MUTFAK, 1.06, 540, 1000, 5)
    sars(c, t, BASLA["L06"] + 1.2, 0.2, 6)
    uzat = ease(ramp(t, BASLA["N06"] + 1.9, BASLA["N06"] + 2.3))
    el_s = (110 + 110 * uzat, 170 - 30 * uzat)
    kisi(c, *MUT_N, "nazife", st("gulumse" if t < BASLA["L06"] + 1.1 else "sinsi", t, "N06", "n", bak=(0.9, 0),
                                 eller={"sol": (40, 200), "sag": el_s}, el_sol="acik", el_sag="acik",
                                 kizar=0.25 if t < BASLA["L06"] else 0.0), t)
    tx, ty = dunya(MUT_N, el_s[0] - 40, el_s[1] + 10)
    tepsi(c, tx, ty, 1.0)
    for k in range(2) if t < BASLA["L06"] else ():   # yapmacık sevimlilik: parıltı
        M.parilti(c, MUT_N[0] - 80 + k * 160, MUT_N[1] - 290 + 15 * math.sin(t * 6 + k), 1.4, 0.7)
    sarj = BASLA["L06"] + 1.15
    kisi(c, *MUT_L, "lina", st("bos" if t < sarj else "gulumse", t, "L06", "lina", bak=(-0.9, 0.25 if t < sarj else 0),
                               kirp=False, eller={"sol": (-60, 320), "sag": (128, 380)} if t < sarj else
                               {"sol": (-60, 320), "sag": (190, -120)}, el_sag="acik"), t)
    return tx + 20, ty - 50


def c_mutfak_ust(c, t, gx, gy):
    p = ramp(t, BASLA["N06"] + 0.6, BASLA["N06"] + 0.9)
    if p > 0 and t < BASLA["L06"] + 0.9:
        hedef(c, gx, gy, 85, t, "H2O · %100 · ŞÜPHELİ", kilit=p, alt=True)
    sarj = BASLA["L06"] + 1.15
    q = ramp(t, sarj, sarj + 0.15)
    if q > 0:                                       # şarj göstergesi + fiş
        x, y = MUT_L[0] - 40, MUT_L[1] - MUT_L[2] * 380
        c.save(); c.translate(x + 20, y - 120); c.scale(0.6 + 0.4 * ease(q), 0.6 + 0.4 * ease(q))
        yuv(c, -110, -50, 220, 100, 18); dol(c, "#1a2230", 5)
        c.rectangle(110, -20, 16, 40); dol(c, "#1a2230", 3)
        dolu = min(1, (t - sarj) * 1.6)
        c.rectangle(-96, -36, 192 * dolu, 72); c.set_source_rgba(0.3, 1, 0.5, 0.95); c.fill()
        c.move_to(-14, -40); c.line_to(-30, 6); c.line_to(0, 6); c.line_to(-12, 44); c.line_to(30, -6); c.line_to(2, -6); c.line_to(14, -40)
        c.close_path(); c.set_source_rgb(1, 0.95, 0.3); c.fill_preserve(); kont(c, 3)
        c.restore()
        yazi(c, "ŞARJ %%%d" % int(100 * min(1, (t - sarj) * 1.6)), x + 20, y - 20, 40, "#7dff9a", 7, q, font="DejaVu Sans Mono")


def c_planb(c, t):
    """Kameraya dönük yakın plan: kaynana fısıldar. Yan ışık, karanlık kenarlar."""
    mekan(c, "mutfak", 300, True, 0.35)
    z = 1.0 + 0.05 * (t - PLANB)
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    sars(c, t, PLANB, 0.2, 10)
    kisi(c, 540, 1120, 1.75, "nazife", st("sinsi", t, "N07", "n", bak=(0, 0), kirp=False, ofke=0.15), t)
    c.restore()
    rg = cairo.RadialGradient(620, 820, 150, 540, 900, 900)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0); rg.add_color_stop_rgba(1, 0.12, 0.0, 0.05, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(rg); c.fill()
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.9, 0.5, 0.2, 0.08); c.fill()


KOV_N, KOV_L = (300, 1180, 1.12), (820, 1160, 1.12)


def su_yolu(p):
    """Kovadan çıkan suyun Lina'nın kafasına uçuşu (p: 0..1)."""
    kx, ky = dunya(KOV_N, 200, -40)                # kovanın Lina'ya dönük ağzı
    x0, y0 = kx + 105, ky + 3
    x1, y1 = KOV_L[0], KOV_L[1] - KOV_L[2] * 200
    return x0 + (x1 - x0) * p, y0 + (y1 - y0) * p - 380 * math.sin(p * math.pi)


def c_kova(c, t):
    mekan(c, "mutfak", 240)
    yavas = ATIS <= t < SPLASH
    yakinlas(c, t, ATIS, 1.12, 700, 900, SPLASH - ATIS)
    sars(c, t, SPLASH, 0.4, 26)
    yuru = ease(ramp(t, KOVA, KAYMA))
    nx = KOV_N[0] - 160 * (1 - yuru)
    kay = ramp(t, KAYMA, ATIS)
    egik = -14 * kay if t < SPLASH + 0.3 else -14 + 14 * ramp(t, SPLASH + 0.3, SPLASH + 0.6)
    k_n = (nx, KOV_N[1] + 20 * math.sin(kay * math.pi), KOV_N[2])
    ifade = "gulumse" if t < KAYMA else ("panik" if t < ATIS + 0.2 else "sinsi")
    el = {"sol": (120, 120 - 120 * kay), "sag": (230, 120 - 200 * kay)}
    kisi(c, *k_n, "nazife", st(ifade, t, None, "n", bak=(0.9, 0), bas_aci=egik, eller=el, el_sol="acik", el_sag="acik",
                               oval=t >= KAYMA, agiz=0.5 if KAYMA <= t < ATIS + 0.3 else 0.0), t)
    kx, ky = dunya(k_n, 200, 80 - 120 * kay)
    kova(c, kx, ky, 0.95, 1.6 * ease(kay), 1.0 - ramp(t, ATIS, ATIS + 0.2))
    islak_l = t >= SPLASH
    kisi(c, *KOV_L, "lina", st("bos", t, None, "lina", bak=(-0.9, 0.1), kirp=False,
                               bas_aci=6 if islak_l else 0, eller={"sol": (-128, 380), "sag": (128, 380)}), t)
    if yavas:                                       # ağır çekim su kütlesi + damlacıklar
        p = ramp(t, ATIS, SPLASH)
        for i in range(26):
            q = max(0, p - i * 0.012)
            x, y = su_yolu(q)
            r = 46 - i * 1.3
            elips(c, x + 14 * math.sin(i * 2.1 + t * 4), y + 10 * math.cos(i * 1.7), r, r * 0.8)
            c.set_source_rgba(0.45, 0.78, 1, 0.75); c.fill_preserve(); c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(3); c.stroke()
        x, y = su_yolu(p)
        for k in range(4):                          # hız çizgileri
            c.move_to(x - 80 - k * 40, y + 20 + k * 18); c.line_to(x - 220 - k * 50, y + 60 + k * 24)
            c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(6); c.stroke()
    if islak_l:
        p = ramp(t, SPLASH, SPLASH + 0.35)
        hx_, hy_ = KOV_L[0], KOV_L[1] - KOV_L[2] * 200
        for i in range(22):                         # sıçrama patlaması
            a = -math.pi * (0.05 + 0.9 * i / 21)
            d = 60 + 340 * p
            elips(c, hx_ + math.cos(a) * d, hy_ + math.sin(a) * d * 0.8 + 300 * p * p, 16 * (1 - p) + 4, 16 * (1 - p) + 4)
            c.set_source_rgba(0.55, 0.85, 1, 0.9 * (1 - p)); c.fill()
        damlalar(c, hx_, hy_ - 40, t, 8, 110, 1.0, seed=7)
        islak(c, KOV_L, t)


def c_kova_ust(c, t):
    if ATIS <= t < SPLASH:
        a = min(1, ramp(t, ATIS, ATIS + 0.1)) * (1 - ramp(t, SPLASH - 0.1, SPLASH))
        yazi(c, "AĞIR ÇEKİM", 540, 560, 54, "#ffffff", 8, 0.85 * a, font="DejaVu Sans Mono")
        x, y = su_yolu(ramp(t, ATIS, SPLASH))
        hedef(c, x, y, 90, t, "HEDEF: ROBOT", kilit=ramp(t, ATIS + 0.1, ATIS + 0.35))
    if SPLASH <= t < SPLASH + 0.1:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.5 * (1 - (t - SPLASH) / 0.1)); c.fill()


ARZ_L = (540, 1140, 1.55)


def c_ariza(c, t):
    mekan(c, "mutfak", 300, True, 0.2)
    rr = np.random.default_rng(int(t * 12))
    jit = rr.normal(0, 7, 2) if rr.random() < 0.6 else (0, 0)
    c.translate(*jit)
    acik = int(t * 9) % 3 != 0
    k = "lina" if acik else "lina_off"
    kisi(c, *ARZ_L, k, st("bos", t, "L07", "lina", kirp=False, bak=(rr.uniform(-0.6, 0.6), rr.uniform(-0.3, 0.3)),
                          bas_aci=round(math.sin(t * 7) * 3) * 6), t)
    x, y, s = ARZ_L
    for sx in (-1, 1):
        if int(t * 14 + sx) % 3 == 0:
            kivilcim(c, x + sx * 132 * s, y - 150 * s, t, 1.0, seed=sx + 3)
    islak(c, ARZ_L, t, 0.9)


def c_ariza_ust(c, t):
    p = t - ARIZA
    yazi(c, "⚠ HATA: SU ALGILANDI", 540, 560, 52, "#ff3b3b", 9, 1.0 if int(t * 6) % 2 else 0.55, font="DejaVu Sans Mono")
    yazi(c, "SİSTEM %%%d" % max(3, int(97 - p * 30)), 540, 640, 44, "#ffd02a", 8, 0.9, font="DejaVu Sans Mono")


def glitch(s, guc, seed):
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    r = np.random.default_rng(seed)
    kay = int(18 * guc)
    a[..., 2] = np.roll(a[..., 2], kay, axis=1)
    a[..., 0] = np.roll(a[..., 0], -kay, axis=1)
    for _ in range(int(6 * guc) + 1):
        y0 = r.integers(0, H - 80); h = r.integers(8, 70)
        a[y0:y0 + h] = np.roll(a[y0:y0 + h], int(r.normal(0, 60 * guc)), axis=1)
    a[::4, :, :3] = (a[::4, :, :3] * 0.8).astype(np.uint8)
    s.mark_dirty()


def mendil(c, x, y, t, s=1.0, aci=0.0):
    """Halay mendili: beyaz, kenarı renkli oyalı; elde döndürülür."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    pts_u, pts_a = [], []
    for i in range(9):
        f = i / 8
        dx = 20 + 165 * f; dy = 38 * f * math.sin(t * 16 - f * 5)
        pts_u.append((dx, -34 + dy - 8 * f)); pts_a.append((dx - 18 * f, 34 + dy + 26 * f))
    c.move_to(0, -16)
    for p_ in pts_u:
        c.line_to(*p_)
    for p_ in reversed(pts_a):
        c.line_to(*p_)
    c.line_to(0, 16); c.close_path(); dol(c, "#fbf8f0", 4)
    oya = ("#e8417a", "#2fae5a", "#f5b622", "#3a86d8")
    for i, (u, a_) in enumerate(zip(pts_u, pts_a)):   # oya kenarı
        if i % 1 == 0 and i > 0:
            for q, (px, py) in enumerate((u, a_)):
                elips(c, px, py, 8, 8); c.set_source_rgba(*hx(oya[(i + q) % 4])); c.fill()
    for i in (3, 5, 7):                              # ortada küçük çiçek nakış
        cx, cy = (pts_u[i][0] + pts_a[i][0]) / 2, (pts_u[i][1] + pts_a[i][1]) / 2
        for k in range(5):
            elips(c, cx + 7 * math.cos(k * 1.26), cy + 7 * math.sin(k * 1.26), 5, 5); c.set_source_rgba(*hx("#e8417a", 0.9)); c.fill()
        elips(c, cx, cy, 3.5, 3.5); c.set_source_rgba(*hx("#f5b622")); c.fill()
    c.restore()


def c_zafer(c, t):
    """Kaynananın zafer halayı: bir el belde, diğerinde mendil; omuz titretme, yana adım."""
    mekan(c, "mutfak", 260)
    yakinlas(c, t, ZAFER, 1.12, 420, 900, 0.15)
    kisi(c, 860, 1180, 1.0, "lina_off", st("bos", t, None, "lina", kirp=True, bas_aci=-18, bas_dy=24,
                                          eller={"sol": (-110, 400), "sag": (110, 400)}), t)
    islak(c, (860, 1180, 1.0), t, 0.7)
    p = t - ZAFER
    vur = p * 2.6 * math.pi                         # halay ritmi: adım-adım-diz kırma
    adim = 34 * math.sin(vur / 2)                   # yana sallanarak adım
    diz = 26 * abs(math.sin(vur))                   # her vuruşta diz kırıp yaylanma
    omuz = 13 * math.sin(p * 34) * min(1, p / 0.3)  # sürekli omuz titretme
    x, y, s_ = 400 + adim, 1150 + diz, 1.3
    vurus = (p * 2.6) % 1                           # davul vuruşunda kamera nabzı
    if p > 0:
        z = 1 + 0.035 * math.exp(-vurus * 7)
        c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    c.save()                                        # gövde ritimle sağa sola yatar, vuruşta basılır
    egim = 0.09 * math.sin(vur / 2)
    c.translate(x, y + 520); c.rotate(egim); c.scale(1 + 0.03 * abs(math.sin(vur)), 1 - 0.04 * abs(math.sin(vur)))
    c.translate(-x, -(y + 520))
    w = p * 10                                      # mendil başın üstünde daire çizer
    el_m = (215 + 35 * math.cos(w), -380 + 28 * math.sin(w))
    kisi(c, x + omuz, y, s_, "nazife", st("sinsi" if p > 0.7 else "gulumse", t, "N08", "n", bak=(0.2, 0), bob=0, kirp=False,
                                          bas_aci=-6 + 7 * math.sin(vur / 2),
                                          eller={"sol": (-95, 215), "sag": el_m}, el_sag="acik"), t)
    mx, my = dunya((x + omuz, y, s_), *el_m)
    mendil(c, mx, my - 6, t, 1.15, -1.1 + w)
    c.restore()
    for k in range(2):                              # yerde ritimle ses dalgası halkaları
        f = (vurus + k * 0.5) % 1
        elips(c, x, 1720, 120 + 260 * f, 22 + 40 * f); c.set_source_rgba(1, 0.85, 0.3, 0.5 * (1 - f)); c.set_line_width(6); c.stroke()
    for k in range(3):                              # müzik notaları
        f = (p * 0.8 + k * 0.33) % 1
        nx, ny = 160 + k * 300 + 40 * math.sin(p * 3 + k), 900 - 500 * f
        a = math.sin(math.pi * f)
        elips(c, nx, ny, 20, 15); c.set_source_rgba(0.15, 0.1, 0.12, 0.8 * a); c.fill()
        c.move_to(nx + 18, ny); c.line_to(nx + 18, ny - 70); c.line_to(nx + 46, ny - 52)
        c.set_source_rgba(0.15, 0.1, 0.12, 0.8 * a); c.set_line_width(6); c.stroke()


RB_N, RB_L = (230, 1220, 1.15), (720, 1140, 1.3)


def c_reboot(c, t):
    mekan(c, "mutfak", 260, True, 0.15 * (1 - ramp(t, REBOOT, REBOOT + 0.4)))
    yakinlas(c, t, REBOOT, 1.08, 700, 900, 1.5)
    acik = t >= REBOOT
    if acik and t < REBOOT + 0.5:
        acik = int((t - REBOOT) * 16) % 2 == 0 or t > REBOOT + 0.3
    k = "lina" if acik else "lina_off"
    dogrul = ease(ramp(t, REBOOT + 0.1, REBOOT + 0.5))
    drum = t >= DRUM
    kol = ramp(t, DRUM + 0.3, DRUM + 0.8)
    el = {"sol": (-128, 380), "sag": (128, 380)}
    if kol > 0:
        th = (t - DRUM) * 9 * kol
        el = {"sol": (-150 + 110 * math.cos(th), 120 + 110 * math.sin(th)),
              "sag": (150 - 110 * math.cos(th), 120 - 110 * math.sin(th))}
    kisi(c, *RB_L, k, st("bos" if t < BASLA["L08"] + 2.0 else "gulumse", t, "L08" if t < BASLA["L09"] else "L09", "lina",
                         kirp=False, bas_aci=-18 * (1 - dogrul), bas_dy=24 * (1 - dogrul), bak=(-0.4, 0), eller=el,
                         el_sol="acik", el_sag="acik"), t)
    x, y, s = RB_L
    if drum:
        tambur(c, x, y + 190 * s, s * ease(ramp(t, DRUM, DRUM + 0.25)), t, 0.3 + kol, 1.0)
    islak(c, RB_L, t, 0.5 * (1 - ramp(t, REBOOT, REBOOT + 3)))
    if REBOOT <= t < REBOOT + 0.7:                  # açılış halkaları
        p = ramp(t, REBOOT, REBOOT + 0.7)
        for k_ in range(3):
            q = min(1, p * 1.4 - k_ * 0.2)
            if q > 0:
                elips(c, x, y - 160 * s, 80 + 500 * q, 80 + 500 * q)
                c.set_source_rgba(0.3, 0.9, 1, 0.7 * (1 - q)); c.set_line_width(10); c.stroke()
    kisi(c, *RB_N, "nazife", st("gulumse" if t < REBOOT + 0.3 else "saskin", t, None, "n", bak=(0.9, 0),
                                oval=t > REBOOT + 0.3, agiz=0.45 if REBOOT + 0.3 < t < BASLA["L08"] else 0.0), t)


def c_reboot_ust(c, t):
    if REBOOT - 0.1 <= t < BASLA["L08"] + 0.2:
        p = ramp(t, REBOOT, BASLA["L08"])
        yazi(c, "YENİDEN BAŞLATILIYOR", 540, 560, 48, "#8ff0ff", 8, 0.95, font="DejaVu Sans Mono")
        yuv(c, 240, 600, 600, 46, 23); c.set_source_rgba(0, 0.1, 0.2, 0.8); c.fill()
        yuv(c, 246, 606, 588 * p, 34, 17); c.set_source_rgba(0.3, 0.9, 1, 0.95); c.fill()
    elif t < BASLA["L09"]:
        damga(c, "SU DİRENCİ: IP68 ✓", 540, 620, BASLA["L08"] + 0.9, t, "#2fd07a", 62, -0.08)
    else:
        damga(c, "MOD: YIKAMA · 40°C", 540, 620, BASLA["L09"] + 0.3, t, "#29d3ff", 62, -0.08)


YK_N, YK_L = (380, 1150, 1.22), (860, 1110, 1.1)


def c_yikama(c, t, bas=False):
    """Banyo: kaynana buharın içinde, sadece omuzdan yukarısı görünür; Lina kollarını döndürüp su fışkırtır."""
    mekan(c, "banyo", 220)
    if bas:                                         # açılış: ikisine yakın, kaynananın yüzü büyük
        c.translate(540, 980); c.scale(1.38, 1.38); c.translate(-600, -960)
    else:
        yakinlas(c, t, YIKAMA, 1.05, 540, 900, 4)
        if t >= KURUTMA + 0.45:                     # saç kabarınca kaynananın yüzüne ani yakınlaşma
            yakinlas(c, t, KURUTMA + 0.45, 1.55, YK_N[0], YK_N[1] - YK_N[2] * 190, 0.1)
            sars(c, t, KURUTMA + 0.45, 0.35, 22)
    sars(c, t, BASLA["N09"], 0.3, 14)
    kur = t >= KURUTMA
    gl = t >= GOZLUK
    # kaynana
    x, y, s = YK_N
    titre = 6 * math.sin(t * 40) if t >= BASLA["N09"] else 0
    kabarik_sac(c, x + titre, y, s, ease(ramp(t, KURUTMA + 0.15, KURUTMA + 0.55)), t)
    if not kur:
        dus(c, x, y, s, t)
    ad = "nazife_banyo_g" if gl else "nazife_banyo"
    kisi(c, x + titre, y, s, ad, st("panik", t, "N09" if t < BASLA["L10"] else None, "n", bak=(0.6, 0), oval=True,
                                    kirp=kur, bugu=0.0 if gl else 0.8,
                                    eller={"sol": (-60 + 14 * math.sin(t * 22), -150), "sag": (60 - 14 * math.sin(t * 20), -150)},
                                    el_sol="acik", el_sag="acik",
                                    **({"agiz": 0.55 + 0.25 * math.sin(t * 17)} if kur and t >= BASLA["L10"] else {})), t)
    kopuk_dag(c, x + titre * 0.3, y, s, t)
    if not kur:
        bone(c, x + titre, y, s, t)
        kopuk(c, x + 40 * s, y - s * 330, s * 0.55, t)
    elif t < KURUTMA + 1.2:                         # bone uçar
        p = ramp(t, KURUTMA + 0.1, KURUTMA + 1.0)
        bone(c, x - 500 * p, y - 700 * p + 200 * p * p, s * (1 - 0.3 * p), t, -3 * p)
    damlalar(c, x, y - s * 260, t, 6, 120 * s, 0.9 if not kur else 0.3, seed=21)
    if gl:                                          # gözlük uçar
        p = ramp(t, GOZLUK, GOZLUK + 0.7)
        gozluk(c, x - 30 - 520 * p, y - s * 165 - 300 * p + 500 * p * p, s, -6 * p)
    # Lina: dönen kollar, su jetleri
    lx, ly, ls = YK_L
    yik = t < BASLA["L10"] + 0.35
    th = (t - YIKAMA) * 10
    if yik:
        el = {"sol": (-150 + 110 * math.cos(th), 100 + 110 * math.sin(th)),
              "sag": (150 - 110 * math.cos(th), 100 - 110 * math.sin(th))}
    elif kur:
        el = {"sol": (-260, -40), "sag": (-200, 40)}
    else:
        el = {"sol": (-128, 380), "sag": (128, 380)}
    kisi(c, lx, ly, ls, "lina", st("gulumse" if yik else "bos", t, "L10" if t >= BASLA["L10"] else None, "lina",
                                   kirp=False, bak=(-0.9, 0), eller=el, el_sol="acik", el_sag="acik"), t)
    if yik:
        tambur(c, lx, ly + 190 * ls, ls, t, 1.6)
        for nm in ("sol", "sag"):
            hx_, hy_ = dunya(YK_L, *el[nm])
            for k in range(3):                     # kol izleri
                c.arc(lx + (-150 if nm == "sol" else 150) * ls, ly + 100 * ls, 110 * ls, th - 0.6 - k * 0.3, th - 0.3 - k * 0.3)
                c.set_source_rgba(1, 1, 1, 0.35 - k * 0.1); c.set_line_width(14); c.stroke()
            hedx = x + (40 if nm == "sol" else -30) + 30 * math.sin(t * 9)
            su_jeti(c, hx_, hy_, hedx, y - s * (210 if nm == "sol" else 120), t)
        baloncuklar(c, t, (0, 300, 1080, 1350), 22, 1.0)
    if kur:
        hx_, hy_ = dunya(YK_L, -260, -40)
        sicak_hava(c, hx_ - 20, hy_, x + 120, y - s * 170, t, ramp(t, KURUTMA, KURUTMA + 0.2))
    # buhar: göğüsten aşağısı görünmez + buzlu cam
    buhar(c, t, 1420, 0.6)
    kuvet_on(c, 30, 740, 1330, t)
    if yik and not bas:
        lens_damla(c, t, 0.6, seed=int((t - YIKAMA) * 2) % 5)


def c_yikama_ust(c, t):
    if t < BASLA["L10"]:
        yazi(c, "MOD: HASSAS YIKAMA · 40°C", 540, 560, 44, "#8ff0ff", 8, 0.95, font="DejaVu Sans Mono")
    elif t < KURUTMA:
        damga(c, "YIKAMA TAMAMLANDI ✓", 540, 600, BASLA["L10"] + 0.4, t, "#2fd07a", 60, -0.06)
    elif t < KURUTMA + 0.45:
        damga(c, "KURUTMA: 90°C", 540, 600, KURUTMA + 0.05, t, "#ff8a2a", 66, -0.06)
    else:
        p = ease(ramp(t, KURUTMA + 0.45, KURUTMA + 0.6))
        c.save(); c.translate(330, 650); c.rotate(-0.2); c.scale(0.4 + 0.6 * p * (1 + 0.15 * math.sin((t - KURUTMA) * 30) * (1 - ramp(t, KURUTMA + 0.6, KURUTMA + 1.0))), 0.4 + 0.6 * p)
        yazi(c, "POF!", 0, 0, 170, "#ffe14a", 18)
        c.restore()
        yazi(c, "SAÇ HACMİ: %400", 540, 1650, 62, "#ff8a2a", 9, ramp(t, KURUTMA + 0.75, KURUTMA + 0.9), font="DejaVu Sans Mono")


MH_N, MH_L, MH_M = (520, 1160, 1.2), (160, 1160, 1.1), (930, 1170, 1.15)


def c_mehmet(c, t):
    mekan(c, "salon", 260)
    yakinlas(c, t, BASLA["L11"], 1.08, 540, 900, 0.2)
    # kapı (sağda) açılır
    p = ease(ramp(t, MEHMET_GEL, MEHMET_GEL + 0.3))
    c.rectangle(860, 520, 300, 780); dol(c, "#5a3a24", 5)
    c.rectangle(860, 520, 300, 780); c.set_source_rgba(0.98, 0.95, 0.85, p * 0.9); c.fill()
    mx = MH_M[0] + 260 * (1 - p)
    m_ifade = "saskin" if t < BASLA["L11"] + 0.4 else "gulumse"
    kisi(c, mx, MH_M[1], MH_M[2], "mehmet", st(m_ifade, t, "M03", "m", bak=(-0.9, 0), oval=t < BASLA["L11"],
                                               eller={"sol": (-150, 330), "sag": (170, 200)}), t)
    if t < BASLA["L11"]:                             # anahtarlık
        kx, ky = dunya((mx, MH_M[1], MH_M[2]), 170, 200)
        elips(c, kx, ky + 20, 14, 14); dol(c, "#c9a24a", 3)
        c.rectangle(kx - 4, ky + 30, 8, 40); dol(c, "#c9a24a", 2)
    # kaynana: sırılsıklam, yazma kaymış, gözlük yamuk elde
    kabarik_sac(c, MH_N[0], MH_N[1], MH_N[2], 1.0, t)
    kisi(c, *MH_N, "nazife_bornoz", st("kizgin", t, "N10", "n", bak=(0.5, 0), bas_aci=-8,
                                  eller={"sol": (-128, 380), "sag": (150, 120)}), t)
    gozluk(c, *dunya(MH_N, 150, 90), MH_N[2] * 0.95, 0.5)
    x_, y_, s_ = MH_N                               # bornoz kuşağı ve yaka
    c.move_to(x_ - 120 * s_, y_ + 250 * s_); c.line_to(x_ + 120 * s_, y_ + 260 * s_)
    c.set_source_rgba(*hx("#d9cfbd")); c.set_line_width(26 * s_); c.stroke()
    for sx in (-1, 1):
        c.move_to(x_ + sx * 50 * s_, y_ - 6 * s_); c.line_to(x_ + sx * 5 * s_, y_ + 250 * s_)
        c.set_source_rgba(0.75, 0.7, 0.6, 0.9); c.set_line_width(7); c.stroke()
    islak(c, MH_N, t)
    kisi(c, *MH_L, "lina", st("gulumse", t, "L11", "lina", bak=(0.9, 0), kirp=False,
                              eller={"sol": (-128, 380), "sag": (150, 330)}), t)


def c_mehmet_ust(c, t):
    if t >= BASLA["L11"] + 1.1:
        damga(c, "HASSAS YIKAMA ✓ 40°C", 540, 600, BASLA["L11"] + 1.1, t, "#29d3ff", 50, -0.1)


def c_telefon(c, t):
    """Telefon: '2. YOL: MIKNATIS' videosu, ardından genel bir alışveriş sayfasında sipariş."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.03, 0.03, 0.05); c.fill()
    yuv(c, 120, 250, 840, 1480, 70); c.set_source_rgb(0.1, 0.1, 0.12); c.fill()
    yuv(c, 150, 290, 780, 1400, 46); c.set_source_rgb(0.97, 0.97, 0.98); c.fill()
    if t < SIPARIS:
        yuv(c, 190, 340, 700, 420, 24); c.set_source_rgba(*hx("#c0392b")); c.fill()
        miknatis(c, 540, 520, 1.1, 0.15 * math.sin(t * 4))
        yazi(c, "2. YOL: MIKNATIS", 540, 720, 50, "#ffffff", 8)
        for k in range(3):
            c.move_to(380 - k * 40, 470); c.curve_to(350 - k * 40, 520, 350 - k * 40, 560, 380 - k * 40, 610)
            c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(5); c.stroke()
        yazi(c, "Robotlar bundan korkuyor!", 200, 820, 34, "#222222", 0, hiza=0)
        yazi(c, "880 B izlenme · 2 gün önce", 200, 870, 28, "#777777", 0, hiza=0)
        q = ramp(t, TELEFON + 0.4, TELEFON + 0.65)
        if q > 0:
            fx_, fy_ = 620 + 180 * (1 - q), 600 + 500 * (1 - q)
            elips(c, fx_, fy_, 60, 75); dol(c, "#e9b996", 4)
    else:
        p = t - SIPARIS
        c.save(); c.translate(80 * (1 - ease(ramp(t, SIPARIS, SIPARIS + 0.15))), 0)
        yazi(c, "SÜPER MIKNATIS", 540, 400, 54, "#222222", 0)
        yuv(c, 240, 440, 600, 420, 24); c.set_source_rgba(0.93, 0.93, 0.95, 1); c.fill()
        miknatis(c, 540, 660, 1.6, 0.05 * math.sin(t * 3))
        yazi(c, "★★★★★  (12.408)", 540, 920, 34, "#e0a020", 0)
        yazi(c, "ÇİN'DEN · 3 GÜNDE KARGODA", 540, 990, 36, "#2e8b57", 0)
        bas = ramp(t, SIPARIS + 0.45, SIPARIS + 0.55)
        yuv(c, 220, 1060, 640, 120, 60); c.set_source_rgba(*hx("#2e8b57" if bas >= 1 else "#ff7a1a")); c.fill()
        yazi(c, "SİPARİŞ VERİLDİ ✓" if bas >= 1 else "SİPARİŞ VER", 540, 1138, 46, "#ffffff", 0)
        if p < 0.6:
            q = ramp(t, SIPARIS + 0.15, SIPARIS + 0.45)
            fx_, fy_ = 560 + 160 * (1 - q), 1140 + 300 * (1 - q)
            elips(c, fx_, fy_, 60, 75); dol(c, "#e9b996", 4)
        c.restore()


@functools.lru_cache(None)
def gece_yuzey():
    return mekan_yuzey("salon", False, 0.86)


def c_gece(c, t):
    c.set_source_surface(gece_yuzey(), -200, 0); c.paint()
    yakinlas(c, t, TELEFON_SON, 1.04, 540, 800, 6)
    gl = ramp(t, BASLA["L12"] - 0.4, BASLA["L12"] + 0.1)
    if gl > 0:
        kir = t >= KIRMIZI
        c.save(); c.push_group()
        kisi(c, 870, 700, 0.8, "lina_k" if kir else "lina", st("bos", t, "L12", "lina", kirp=False, bak=(-0.6, 0)), t)
        c.pop_group_to_source(); c.paint_with_alpha(0.3 * gl); c.restore()
        for sx in (-1, 1):
            gx, gy = 870 + sx * 0.8 * 42, 700 - 0.8 * 165
            col = (1, 0.15, 0.15) if kir else (0.3, 0.9, 1)
            rg = cairo.RadialGradient(gx, gy, 0, gx, gy, 40)
            rg.add_color_stop_rgba(0, *col, 0.9 * gl); rg.add_color_stop_rgba(1, *col, 0)
            c.arc(gx, gy, 40, 0, 2 * math.pi); c.set_source(rg); c.fill()
            elips(c, gx, gy, 10, 7); c.set_source_rgba(*col, gl); c.fill()
    kisi(c, 470, 1220, 1.45, "nazife", st("sinsi", t, "N11", "n", bak=(0.3, 0.3)), t)
    miknatis(c, 760, 1480, 0.8, -0.3)               # elinde kargo resmi gibi
    rg = cairo.RadialGradient(470, 1100, 50, 470, 1000, 700)
    rg.add_color_stop_rgba(0, 0.5, 0.7, 1, 0.0); rg.add_color_stop_rgba(1, 0.0, 0.02, 0.1, 0.55)
    c.rectangle(0, 0, W, H); c.set_source(rg); c.fill()


def gece_ust(c, t):
    yuv(c, 40, 260, 1000, 1400, 60); c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(6); c.stroke()
    if int(t * 2) % 2 == 0:
        elips(c, 100, 420, 12, 12); c.set_source_rgb(1, 0.2, 0.2); c.fill()
    yazi(c, "KAYIT  00:%02d" % (int(t - TELEFON_SON) + 3), 124, 432, 32, "#ffffff", 5, 0.95, font="DejaVu Sans Mono", hiza=0)
    yazi(c, "ÖN KAMERA", 980, 432, 28, "#ffffff", 5, 0.8, font="DejaVu Sans Mono", hiza=1)
    yuv(c, 140, 470, 800, 70, 35); c.set_source_rgba(0.1, 0.5, 0.25, 0.8); c.fill()
    yazi(c, "KARGO: YOLDA · 3 GÜN", 540, 518, 36, "#ffffff", 0, 0.95, font="DejaVu Sans Mono")
    if t >= KIRMIZI + 0.2:                          # Lina'nın kırmızı ekranı: karşı plan
        for i, m_ in enumerate(("TEHDİT: MIKNATIS", "KARŞI PLAN: HAZIR", "HEDEF: KAYNANA")):
            t0 = KIRMIZI + 0.2 + i * 0.45
            n = int(max(0, t - t0) * 28)
            if n > 0:
                yazi(c, m_[:n] + ("_" if n < len(m_) and int(t * 8) % 2 else ""), 70, 600 + i * 62, 44, "#ff3b3b", 7, 0.95,
                     font="DejaVu Sans Mono", hiza=0)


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
    kisi(c, 780, 1000, 0.8, "lina", st("gulumse", t, None, "lina", bak=(-0.9, 0)), t)
    miknatis(c, 450, 1080, 0.7, -0.4 + 0.1 * math.sin(p * 5))
    skor_tabela(c, t, 690, True)
    a = ramp(t, KART + 0.3, KART + 0.55)
    yazi(c, "YARIN: MIKNATIS GELİYOR", 540, 1330, 54, "#ff6b6b", 9, a)
    b = ramp(t, KART + 0.8, KART + 1.05)
    yazi(c, "Mıknatıs işe yarar mı?", 540, 1430, 54, "#ffffff", 10, b)
    yazi(c, "EVET mi, HAYIR mı? Yaz!", 540, 1505, 54, "#ffe14a", 10, b)
    d = ramp(t, KART + 1.3, KART + 1.5)
    yazi(c, "3. BÖLÜM YARIN 20:00", 540, 1600, 44, "#ffffff", 8, d * (0.75 + 0.25 * math.sin(p * 6)))


# ---------------------------------------------------------------- kare
KESMELER = None


def kare(t, skorsuz=False, bas=False):
    s = M.yuzey()
    c = cairo.Context(s)
    ust = None
    c.save()
    if not (TELEFON <= t < TELEFON_SON):
        c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
        c.translate(-W / 2 + 5 * math.sin(t * 1.13) + 2 * math.sin(t * 3.7), -H / 2 + 4 * math.sin(t * 1.71 + 1))
    if t < PLANB:
        g = c_mutfak(c, t); ust = ("mutfak", g)
    elif t < KOVA:
        c_planb(c, t)
    elif t < ARIZA:
        c_kova(c, t); ust = ("kova", None)
    elif t < ZAFER:
        c_ariza(c, t); ust = ("ariza", None)
    elif t < SESSIZ:
        c_zafer(c, t)
    elif t < YIKAMA:
        c_reboot(c, t); ust = ("reboot", None)
    elif t < MEHMET_GEL:
        c_yikama(c, t, bas); ust = ("yikama", None)
    elif t < GECE:
        c_mehmet(c, t); ust = ("mehmet", None)
    elif t < TELEFON_SON:
        c_telefon(c, t)
    elif t < KART:
        c_gece(c, t); ust = ("gece", None)
    else:
        c_kart(c, t)
    c.restore()
    if ust:
        {"mutfak": lambda: c_mutfak_ust(c, t, *ust[1]), "kova": lambda: c_kova_ust(c, t),
         "ariza": lambda: None if skorsuz else c_ariza_ust(c, t), "reboot": lambda: c_reboot_ust(c, t),
         "yikama": lambda: None if skorsuz else c_yikama_ust(c, t), "mehmet": lambda: c_mehmet_ust(c, t),
         "gece": lambda: gece_ust(c, t)}[ust[0]]()
    if ARIZA <= t < ZAFER:                           # arıza: görüntü bozulması
        guc = 0.4 + 0.6 * abs(math.sin(t * 5.3))
        if int(t * 10) % 3 != 1:
            glitch(s, guc, int(t * 30)); c = cairo.Context(s)
    if ATIS <= t < SPLASH:                           # ağır çekim: soğuk ton
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        a[..., 0] = np.clip(a[..., 0].astype(np.int16) + 18, 0, 255).astype(np.uint8); s.mark_dirty()
        c = cairo.Context(s)
    if t < GECE and not skorsuz:
        skor_tabela(c, t)
    if t < KART:
        altyazi(c, t)
    for i, kt in enumerate((PLANB, KOVA, ARIZA, ZAFER, SESSIZ, YIKAMA, MEHMET_GEL, GECE, TELEFON_SON, KART)):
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


# ---------------------------------------------------------------- ses
def kes(x, d, f=0.15):
    """Efekti d saniyede yumuşakça bitir."""
    n = min(len(x), _n(d)); y = x[:n].copy(); k = min(n, _n(f))
    y[n - k:] *= np.linspace(1, 0, k)
    return y


def miks(yol):
    m = Miks2(TOPLAM)
    sfx = lambda x, t0, g=1.0, pan=0.0: m.put(m.sfx, x, t0, g, pan)  # noqa: E731
    muz = lambda x, t0, g=1.0: m.put(m.muz, x, t0, g)  # noqa: E731
    L = _uc
    # mutfak
    sfx(fx("yuzuk_parilti"), BASLA["N06"] + 0.1, 0.35)
    sfx(fx("hud_tarama"), BASLA["N06"] + 0.6, 0.4, 0.3)
    sfx(fx("reddedildi"), BASLA["N06"] + 1.0, 0.3)
    sfx(fx("robot_servo"), BASLA["L06"] + 1.0, 0.4, 0.3)
    sfx(S.ding(1320, 0.5), BASLA["L06"] + 1.2, 0.35)
    sfx(fx("gulme_kisa"), L("L06") - 0.1, 0.5)
    # plan B
    sfx(fx("crash_zoom"), PLANB - 0.15, 0.6)
    sfx(fx("dun_dun"), PLANB + 0.05, 0.35)
    # kova
    sfx(fx("kosu_adim"), KOVA, 0.35)
    sfx(fx("kayma"), KAYMA, 0.8)
    sfx(fx("agir_cekim"), ATIS - 0.05, 0.8)
    sfx(fx("kova_firlat"), ATIS, 0.6)
    sfx(kes(fx("su_sicrama"), 0.55), SPLASH - 0.03, 1.0); sfx(fx("bas_vurus"), SPLASH - 0.02, 0.45)
    sfx(kes(fx("seyirci_ooo"), 0.6), SPLASH + 0.05, 0.35)
    # arıza
    sfx(kes(fx("kivilcim"), 0.4), ARIZA, 0.45, 0.3); sfx(fx("robot_ariza"), ARIZA + 0.2, 0.3, -0.2)
    sfx(fx("kivilcim"), ARIZA + 1.8, 0.3, -0.3)
    sfx(fx("robot_ariza"), ARIZA + 2.4, 0.25, 0.2)
    # zafer
    sfx(fx("mendil_whoosh"), ZAFER + 0.1, 0.4)
    sfx(fx("mendil_whoosh"), ZAFER + 1.0, 0.35)
    sfx(S.ding(), SKOR1, 0.45); sfx(fx("seyirci_alkis"), SKOR1 + 0.05, 0.25)
    # sessizlik -> yeniden başlatma
    sfx(fx("robot_acilis"), REBOOT - 0.05, 0.85)
    sfx(fx("dun_dun"), BASLA["L08"] + 0.85, 0.35)
    sfx(fx("seyirci_ooo"), L("L08") - 0.1, 0.45)
    sfx(fx("robot_servo"), DRUM, 0.45, 0.3)
    sfx(fx("camasir_makinesi"), DRUM + 0.2, 0.5, 0.3)
    # yıkama
    sfx(kes(fx("su_fiskirma"), BASLA["L10"] + 0.3 - YIKAMA), YIKAMA, 0.85)
    sfx(kes(dongu("camasir_makinesi", 6), BASLA["L10"] + 0.3 - YIKAMA), YIKAMA, 0.7, 0.3)
    sfx(fx("kopuk"), YIKAMA + 0.4, 0.5, -0.3)
    sfx(fx("banyo_buhar"), YIKAMA, 0.4)
    sfx(kes(fx("dus_akis"), KURUTMA - YIKAMA), YIKAMA, 0.4, -0.3)
    sfx(fx("lastik_ordek"), YIKAMA + 0.15, 0.5, -0.4)
    sfx(fx("gulme_buyuk"), L("N09") - 0.15, 0.6)
    sfx(fx("reddedildi"), BASLA["L10"] + 0.4, 0.2)
    sfx(fx("sac_kurutma"), KURUTMA, 0.45, 0.2)
    sfx(fx("gozluk_ucus"), GOZLUK, 0.7, -0.4)
    sfx(fx("crash_zoom"), KURUTMA + 0.4, 0.6)
    sfx(fx("kopuk"), KURUTMA + 0.45, 0.8)
    sfx(fx("rimshot"), KURUTMA + 0.5, 0.45)
    sfx(fx("gulme_buyuk"), KURUTMA + 0.65, 0.65)
    sfx(S.ding(), SKOR2, 0.45); sfx(fx("seyirci_kahkaha2"), SKOR2 + 0.05, 0.5)
    # Mehmet
    sfx(fx("kapi_zili"), MEHMET_GEL - 0.3, 0.0)
    sfx(S.whoosh(0.2), MEHMET_GEL, 0.4)
    sfx(fx("damla"), MEHMET_GEL + 0.1, 0.5)
    sfx(fx("trombon"), L("N10") - 0.1, 0.35)
    sfx(fx("rimshot"), L("L11") + 0.0, 0.75)
    sfx(fx("seyirci_kahkaha2"), L("L11") + 0.3, 0.65)
    # gece
    sfx(fx("gece_cirit"), GECE, 0.5)
    sfx(S.tik(), TELEFON + 0.9, 0.5)
    sfx(S.tik(), SIPARIS + 0.5, 0.5)
    sfx(fx("siparis_onay"), SIPARIS + 0.55, 0.6)
    sfx(fx("seyirci_ooo"), SIPARIS + 0.9, 0.35)
    sfx(fx("kamera_kayit"), TELEFON_SON + 0.05, 0.5)
    sfx(fx("gece_cirit"), TELEFON_SON, 0.5)
    sfx(fx("robot_servo"), BASLA["L12"] - 0.6, 0.3)
    sfx(fx("korku_sting"), KIRMIZI, 0.55)
    sfx(fx("seyirci_gasp"), KIRMIZI + 0.25, 0.45)
    # kart
    sfx(fx("kart_gecis"), KART - 0.1, 0.6)
    sfx(fx("seyirci_alkis"), KART + 0.3, 0.45)
    # müzik
    muz(dongu("muzik_sitcom", PLANB - 0.0), 0.0, 0.5)
    muz(dongu("sinsi_muzik", KOVA + 0.2 - PLANB), PLANB, 0.6)
    muz(dongu("muzik_sitcom", ARIZA - KOVA), KOVA, 0.45)
    hz = kes(dongu("halay_zurna1", SESSIZ - ZAFER + 0.4), SESSIZ - ZAFER, 0.06)
    env = np.clip((np.arange(len(hz)) / S.SR - (BASLA["N08"] + sure("N08") - ZAFER)) / 0.25, 0.35, 1.0)
    m.put(m.vox, hz * (env[:, None] if hz.ndim == 2 else env), ZAFER, 1.2)
    muz(dongu("muzik_sitcom", YIKAMA - REBOOT), REBOOT, 0.4)
    robot_arp(REBOOT, BASLA["L08"] + 0.6, m, 0.05)
    muz(dongu("yikama_muzik", MEHMET_GEL - YIKAMA), YIKAMA, 0.6)
    muz(dongu("muzik_sitcom", GECE - MEHMET_GEL), MEHMET_GEL, 0.45)
    muz(dongu("muzik_gerilim", KART - GECE), GECE, 0.5)
    muz(fx("muzik_final", 0.6), KART, 0.8)
    for k, t0 in BASLA.items():
        m.ses(vox(k), t0, {"N11": 1.15, "L12": 1.2, "N07": 1.1, "L07": 2.0}.get(k, 1.0))
    m.yaz(yol)


# ---------------------------------------------------------------- soğuk açılış: kova anı
SOG_T0 = MEHMET_GEL + 0.12               # açılış: bornozlu, kabarık saçlı, sırılsıklam kaynana
GUM_Y = 470
GUM_KEL = [("KAYNANA", 0, "#ffffff"), ("ROBOTU", 0, "#ffffff"), ("SUYLA", 1, "#6fe0ff"), ("BOZMAYA", 1, "#ffe14a"),
           ("ÇALIŞTI!", 1, "#ff3b3b")]
GUM_T = [0.04 + 0.2 * i for i in range(len(GUM_KEL))]
PRE = 1.05                               # kelimeler konuşmadan önce, kendi başına çakılsın
SOGUK = PRE + (BASLA["M03"] + sure("M03") + 0.2) - SOG_T0      # "Sorma oğlum. Sorma." bitene kadar
IP_T0 = BASLA["L08"] - 0.1                               # ters çekim: "Su direnci: IP68."
IP_SON = BASLA["L08"] + bosluk()["L08"][1][0] + 0.05
LINA_EK = 0.0
SARMA = 0.42
GOVDE_T0 = BASLA["N06"] + kelimeler("N06")[3][2] - 0.16   # bölüm "Al, iç şu suyu." ile başlar
TOPLAM2 = SOGUK + LINA_EK + SARMA + TOPLAM - GOVDE_T0


def kare_final(t):
    if t < SOGUK:
        if t < PRE:                                 # konuşma başlamadan: sırılsıklam kaynanaya yavaş yaklaşma
            s = M.yuzey(); c = cairo.Context(s)
            z = 1.12 - 0.12 * ease(t / PRE)
            c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
            c.set_source_surface(kare(SOG_T0, skorsuz=True), 0, 0); c.paint()
        else:
            s = kare(SOG_T0 + t - PRE, skorsuz=True)
        c = cairo.Context(s)
        if any(g <= t < g + 0.1 for g in GUM_T):
            g = max(g for g in GUM_T if g <= t)
            a = 1 - (t - g) / 0.1
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.28 * a); c.fill()
            arr = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            arr[:] = np.roll(arr, int(18 * a * (1 if int(g * 10) % 2 else -1)), axis=0); s.mark_dirty()
            c = cairo.Context(s)
        kelime_gum(c, t)
        return s
    if t < SOGUK + LINA_EK:                         # ters çekim: Lina yeniden açılır, ifadesiz "Su direnci: IP68."
        T = IP_T0 + (t - SOGUK)
        s = M.yuzey(); c = cairo.Context(s)
        c.save()
        z = 1.55 + 0.05 * (t - SOGUK)
        c.translate(540, 980); c.scale(z, z); c.translate(-RB_L[0], -(RB_L[1] - RB_L[2] * 165))
        c_reboot(c, T)
        c.restore()
        damga(c, "SU DİRENCİ: IP68 ✓", 540, 1500, BASLA["L08"] + 0.9, T, "#2fd07a", 62, -0.08)
        if t < SOGUK + 0.1:
            import cv2
            a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            p = (t - SOGUK) / 0.1
            a[:] = np.roll(cv2.blur(a, (int(120 * (1 - p)) * 2 + 1, 1)), int(150 * (1 - p) ** 2), axis=1); s.mark_dirty()
            c = cairo.Context(s)
        if T < IP_SON:
            altyazi(c, T)
        filigran(c)
        kelime_gum(c, t)
        return s
    t0 = SOGUK + LINA_EK
    if t < t0 + SARMA:
        p = (t - t0) / SARMA
        s = kare(SOG_T0 + (SOGUK - PRE) * (1 - p), skorsuz=True)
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
    """Açılış sesi: bölüm sesinden kova+arıza ve IP68 parçaları + GÜM'ler, ardından bölümün tamamı."""
    import wave

    def oku(p_):
        w = wave.open(p_); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32); w.close()
        return x
    tam = oku(tam_wav)
    sr = S.SR
    p1 = np.vstack([np.zeros((int(PRE * sr), 2), np.float32), tam[int(SOG_T0 * sr):int((SOG_T0 + SOGUK - PRE) * sr)]])
    p1 = p1[:int(SOGUK * sr)].copy()
    p2 = tam[int(IP_T0 * sr):int((IP_T0 + LINA_EK) * sr)].copy()
    f = int(0.04 * sr)
    p1[-f:] *= np.linspace(1, 0, f)[:, None]
    if len(p2) > f:
        p2[:f] *= np.linspace(0, 1, f)[:, None]
        son = int((IP_SON - IP_T0) * sr)
        p2[son:] *= np.linspace(1, 0.15, len(p2) - son)[:, None]
    p3 = np.zeros((int(SARMA * sr), 2), np.float32)
    bas = np.vstack([p1, p2, p3])
    m = Miks2(SOGUK + LINA_EK + SARMA)
    on = lambda x, t0, g: m.put(m.vox, x, t0, g)  # noqa: E731
    for g in GUM_T:
        on(gum_ses(), g - 0.005, 0.8)
    on(S.whoosh(0.14), SOGUK - 0.04, 0.35)
    on(fx("gulme_kisa"), SOGUK - 0.25, 0.45)
    tg = SOGUK + LINA_EK
    on(fx("kayit_cizik"), tg - 0.02, 0.45); on(fx("geri_sar"), tg, 0.55)
    tmp = yol + ".ek.wav"; m.yaz(tmp)
    ek = oku(tmp)[:len(bas)]
    ek = np.vstack([ek, np.zeros((len(bas) - len(ek), 2), np.float32)]) if len(ek) < len(bas) else ek
    tam = tam[int(GOVDE_T0 * sr):].copy()
    f2 = int(0.03 * sr); tam[:f2] *= np.linspace(0, 1, f2)[:, None]
    x = np.vstack([bas + ek * 0.55, tam])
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
        print({k: round(v, 2) for k, v in _E.items()}, "SOGUK", round(SOGUK, 2), "LINA_EK", round(LINA_EK, 2), "TOPLAM2", round(TOPLAM2, 2))
    elif cmd == "render":
        os.makedirs(RENDER, exist_ok=True)
        tam = os.path.join(RENDER, "ses_tam.wav"); miks(tam)
        ses = os.path.join(RENDER, "ses.wav"); miks_final(ses, tam)
        ham = os.path.join(RENDER, "_ham.mp4")
        M.render(kare_final, TOPLAM2, ham, None, is_say=4)
        cik = os.path.join(RENDER, "ROBOT_GELIN_B2.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
        os.remove(ham); os.remove(tam)
        print(cik)

