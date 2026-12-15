"""SARAYA DÜŞTÜK – Bölüm 1 "Uyanış".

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
import saray as SRY  # noqa: E402
O = SRY.O
M = SRY.M
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S  # noqa: E402
from motor import W, H, FPS, hx, dol, kont, elips, yuv, koyu  # noqa: E402

FILIGRAN = "@1520deuyandik"
VP = os.path.join(HERE, "voices_p")
RENDER = os.path.join(HERE, "render")
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- replikler ve zamanlama
LINES = {
    "E01": ["Kanka...", "burası neresi?"],
    "B01": ["Topkapı... Müze.", "Gezi turunda uyuyakalmışız."],
    "Y01": ["Kimsiniz siz?!", "Sultan Süleyman Han'ın", "sarayına nasıl girdiniz?!"],
    "E02": ["Sultan Süleyman mı?!", "Kanka... biz 1520'deyiz!|4"],
    "B02": ["Abi rahat ol,", "biz figüranız.", "Dizi çekiliyor."],
    "B04": ["Abi bi selfie çekilelim,", "kimse inanmaz!"],
    "Y03": ["Gözüm!", "Büyücü bunlar!"],
    "E05": ["Kanka...", "şimdi kesin idam edileceğiz."],
    "B05": ["Rahat ol kanka,", "story'de paylaştım."],
    "Y02": ["Tutun şunları!"],
    "E03": ["Koş kanka koş!"],
    "E04": ["Dün akşam", "o çayı içmeyecektik!"],
    "B03": ["Bence çay bozuktu kanka."],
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
    B["E01"] = 0.45
    E["KALK"] = B["E01"] - 0.15
    B["B01"] = son("E01") + 0.15
    E["YENI"] = son("B01") + 0.1
    B["Y01"] = E["YENI"] + 0.45
    B["E02"] = son("Y01") + 0.15
    E["TAKIP"] = B["E02"] + 0.2
    B["B02"] = son("E02") + 0.2
    B["B04"] = son("B02") + 0.1
    E["SELFIE"] = son("B04") + 0.25
    B["Y03"] = E["SELFIE"] + 0.35
    B["E05"] = son("Y03") + 0.15
    B["B05"] = son("E05") + 0.1
    E["SEYIR"] = son("B05") + 0.1
    B["Y02"] = E["SEYIR"] + 0.5
    E["KOS"] = son("Y02") + 0.1
    B["E03"] = E["KOS"] + 0.25
    E["TELDUS"] = E["KOS"] + 0.55
    E["DONUS"] = son("E03") + 0.75
    E["KAPI_AC"] = E["DONUS"] - 0.45
    B["E04"] = E["DONUS"] + 0.45
    E["ONDEN"] = E["DONUS"] + 1.0
    E["TEL"] = son("E04") + 0.05
    B["B03"] = E["TEL"] + 1.05
    E["FLASH"] = son("B03") + 0.15
    E["PAYLAS"] = E["FLASH"] + 0.3
    E["TAKIP2"] = E["FLASH"] + 0.2
    E["GOZ"] = E["FLASH"] + 1.35
    E["GIRDAP"] = E["FLASH"] + 1.75
    E["BEYAZ"] = E["GIRDAP"] + 0.9
    E["SAHNE_SON"] = E["BEYAZ"]                      # son sahne burada donar
    E["KART_T"] = E["SAHNE_SON"] - 2.0               # "SEN SEÇ" kartı son sahnenin üstünde başlar
    E["TOPLAM"] = E["SAHNE_SON"] + 2.0               # kart okunsun diye 1,7 sn uzar
    return B, E


BASLA, _E = _plan()
globals().update(_E)
POV_AC, POV_NET, DAVUL = 0.0, 0.4, 1.0          # göz aralanır / netleşir / davulla geri çekilme
_ws = [x for x in json.load(open(os.path.join(VP, "B02.hiza.json")))["words"] if x["text"].strip()]
FACE0 = BASLA["B02"] + _ws[5]["start"] - 0.05            # "Dizi"
FACE1 = BASLA["B02"] + _ws[6]["end"] + 0.1               # "çekiliyor."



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


@functools.lru_cache(None)
def kelimeler(k):
    """Repliğin kelimeleri: (parça no, kelime, başlangıç, bitiş) — ElevenLabs hizalamasından."""
    w = [x for x in json.load(open(os.path.join(VP, k + ".hiza.json")))["words"] if x["text"].strip()]
    out, i = [], 0
    for pi, ph in enumerate(LINES[k]):
        for tok in ph.split():
            n = 1
            if "|" in tok:
                tok, n = tok.split("|"); n = int(n)
            out.append((pi, tok, w[i]["start"], w[i + n - 1]["end"])); i += n
    return out


VURGU = {"E": "#6fd0ff", "B": "#ffe14a", "Y": "#ff4a4a"}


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
    # Reels güvenli alanı: 260–1350 arası (altta profil adı/açıklama, üstte başlık)
    y = 470 if k in ("Y01", "B01", "B04") else 1260                         # replik boyunca sabit konum (zıplamasın)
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
SFX_RG = os.path.join(HERE, "..", "..", "robotgelin", "sfx")


@functools.lru_cache(None)
def fx(ad, tepe=0.8):
    """ElevenLabs efekti: tepe değerine normalize (önce bu dizinin efektleri, yoksa Robot Gelin'inkiler)."""
    p = os.path.join(SFX, ad + ".mp3")
    x = yukle(p if os.path.exists(p) else os.path.join(SFX_RG, ad + ".mp3"))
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
                p = ease(ramp(t, t0, t0 + 0.06))
                sc = 1.35 - 0.35 * p
                c.save(); c.translate(x + e / 2, y - boy * 0.35)
                c.scale(sc, sc); c.translate(-e / 2, boy * 0.35)
                c.move_to(0, 0); c.text_path(k)
                c.set_source_rgba(0, 0, 0, min(1, p * 2)); c.set_line_width(20); c.set_line_join(1); c.stroke_preserve()
                c.set_source_rgba(*hx(renk, min(1, p * 2))); c.fill()
                c.restore()
            x += e + bosl
        c.restore()
    c.restore()



# ================================================================ SARAYA DÜŞTÜK B1'e özgü
M.KARAKTER["emre_s"].update(pantolon="#1d2c4e", serit="#ffffff", ayakkabi="#f2f2f2", taban="#c8c8c8")
M.KARAKTER["burak"].update(pantolon="#3b4150", ayakkabi="#f4f1ea", taban="#e0782c")
M.KARAKTER["yeniceri"].update(pantolon="#6e1218", ayakkabi="#9a1c22", taban="#5a0f14", cizme=True)
# kovalayan yeniçeriler: aynı üniforma, farklı yüzler (ten, bıyık biçimi/rengi, sakal)
M.KARAKTER["yeniceri2"] = dict(M.KARAKTER["yeniceri"], ten="#e6b893", biyik_renk="#6b4424", biyik_tip="pala", ust="#9a1b24", goz="#4a3420")
M.KARAKTER["yeniceri3"] = dict(M.KARAKTER["yeniceri"], ten="#a8714f", biyik_renk="#14100c", tam_sakal="#14100c", ust="#b0262e")
M.KARAKTER["yeniceri4"] = dict(M.KARAKTER["yeniceri"], ten="#d49a74", biyik_renk="#2e2018", biyik_tip="kalin", ust="#8a1820")
M.KARAKTER["yeniceri5"] = dict(M.KARAKTER["yeniceri"], ten="#c9916c", biyik_renk="#8a4e26", biyik_tip="ince", ust="#a3222a", goz="#3a5a3a")
NOBET = ["yeniceri2", "yeniceri3", "yeniceri4", "yeniceri5"]

_yuz_onceki = M._yuz


def _yuz_biyik(c, K, st_, t):
    _yuz_onceki(c, K, st_, t)
    tip = K.get("biyik_tip")
    if not tip:
        return
    my = -88; col = K.get("biyik_renk", "#222222")
    if tip == "pala":                                              # uçları kıvrık pala bıyık
        c.move_to(0, my - 26); c.curve_to(-30, my - 40, -70, my - 30, -84, my - 56); c.curve_to(-96, my - 70, -76, my - 80, -70, my - 62)
        c.curve_to(-60, my - 30, -30, my - 12, 0, my - 14)
        c.curve_to(30, my - 12, 60, my - 30, 70, my - 62); c.curve_to(76, my - 80, 96, my - 70, 84, my - 56)
        c.curve_to(70, my - 30, 30, my - 40, 0, my - 26); c.close_path(); dol(c, col, 3)
    elif tip == "kalin":                                           # gür, aşağı sarkan bıyık
        c.move_to(-56, my - 24); c.curve_to(-30, my - 44, 30, my - 44, 56, my - 24); c.curve_to(64, my + 4, 60, my + 26, 50, my + 34)
        c.curve_to(36, my + 10, 20, my - 8, 0, my - 6); c.curve_to(-20, my - 8, -36, my + 10, -50, my + 34)
        c.curve_to(-60, my + 26, -64, my + 4, -56, my - 24); c.close_path(); dol(c, col, 3)
    elif tip == "ince":                                            # ince, düz bıyık
        c.move_to(-44, my - 18); c.curve_to(-20, my - 28, 20, my - 28, 44, my - 18)
        c.set_source_rgb(0.1, 0.07, 0.06); c.set_line_width(12); c.set_line_cap(1); c.stroke()
        c.move_to(-44, my - 18); c.curve_to(-20, my - 28, 20, my - 28, 44, my - 18)
        c.set_source_rgba(*hx(col)); c.set_line_width(7); c.stroke()


M._yuz = _yuz_biyik
M.KARAKTER["dede"] = dict(ten="#c99a7c", sac="#e6e2da", sacstil="takke", ust="#3a2c24", ust_tip="hirka",
                          goz="#2a1e16", kadin=False, biyik=True, biyik_renk="#ece8e0", uzun_sakal="#e6e2da", yanak=0.1)

_sac_on_onceki = M._sac_on


def _sac_on_dede(c, K, t):
    if K["sacstil"] == "takke":                                   # dede: koyu örgü takke
        c.move_to(-104, -212); c.curve_to(-110, -300, 110, -300, 104, -212); c.curve_to(40, -230, -40, -230, -104, -212)
        c.close_path(); dol(c, "#2a201a")
        for k in range(5):
            c.move_to(-90 + k * 45, -222); c.curve_to(-60 + k * 30, -260, -30 + k * 15, -280, 0, -286)
            c.set_source_rgba(0.45, 0.35, 0.28, 0.6); c.set_line_width(3); c.stroke()
        return
    return _sac_on_onceki(c, K, t)


M._sac_on = _sac_on_dede
_sac_arka_onceki = M._sac_arka


def _sac_arka_dede(c, K, t):
    if K["sacstil"] == "takke":
        return
    return _sac_arka_onceki(c, K, t)


M._sac_arka = _sac_arka_dede


def bacaklar(c, K, mod, faz=0.0):
    """Gövdenin altından bacaklar (yerel koordinat, gövdeden önce çizilir). mod: dur / kos."""
    p = hx(K.get("pantolon", "#333a48")); a_ = hx(K.get("ayakkabi", "#eeeeee"))
    if mod.startswith("adim"):                                    # yandan koşu: uyluk öne-arkaya, diz bükülür
        yon = -1 if mod.endswith("-") else 1
        for i in (1, 0):                                          # arkadaki bacak önce
            ph = faz + i * math.pi
            a = 0.75 * math.sin(ph)
            b = 0.15 + 1.35 * max(0.0, math.cos(ph)) ** 1.3
            hx0, hy0 = yon * 8 * (1 if i else -1), 470
            kx, ky = hx0 + yon * 210 * math.sin(a), hy0 + 210 * math.cos(a)
            fx_, fy_ = kx + yon * 200 * math.sin(a - b), ky + 200 * math.cos(a - b)
            koyu_ = 0.75 if i else 1.0
            c.set_line_cap(1); c.set_line_join(1)
            for w_, col in ((86, (0.1, 0.07, 0.06)), (78, tuple(v * koyu_ for v in p[:3]))):
                c.move_to(hx0, hy0); c.line_to(kx, ky); c.line_to(fx_, fy_)
                c.set_source_rgb(*col); c.set_line_width(w_); c.stroke()
            if K.get("serit"):
                c.move_to(hx0, hy0); c.line_to(kx, ky); c.line_to(fx_, fy_)
                c.set_source_rgba(*hx(K["serit"], 0.9)); c.set_line_width(6); c.stroke()
            if K.get("cizme"):
                c.move_to(kx, ky); c.line_to(fx_, fy_); c.set_source_rgb(0.1, 0.07, 0.06); c.set_line_width(90); c.stroke()
                c.move_to(kx, ky); c.line_to(fx_, fy_); c.set_source_rgb(*[v * koyu_ for v in a_[:3]]); c.set_line_width(82); c.stroke()
            c.save(); c.translate(fx_, fy_ + 10); c.rotate(-yon * (a - b) * 0.6)
            elips(c, yon * 34, 14, 74, 30); dol(c, K.get("ayakkabi", "#eeeeee"), 4)
            c.rectangle(yon * 34 - 70, 34, 140, 10); c.set_source_rgba(*hx(K.get("taban", "#bbbbbb"))); c.fill()
            c.restore()
        return
    for i, sx in enumerate((-1, 1)):
        kalk = max(0.0, math.sin(faz + i * math.pi)) if mod == "kos" else 0.0
        acik = (70 + 30 * (i == faz % 2)) if mod == "yat" else 0
        hx0, hy0 = sx * 52, 470
        fx_, fy_ = sx * (60 - 14 * kalk + acik), 820 - 210 * kalk - 0.3 * acik
        diz_x, diz_y = sx * (62 + 22 * kalk + acik * 0.55), 650 - 110 * kalk
        c.set_line_cap(1); c.set_line_join(1)
        c.move_to(hx0, hy0); c.line_to(diz_x, diz_y); c.line_to(fx_, fy_)
        c.set_source_rgb(0.1, 0.07, 0.06); c.set_line_width(84); c.stroke()
        c.move_to(hx0, hy0); c.line_to(diz_x, diz_y); c.line_to(fx_, fy_)
        c.set_source_rgba(*p); c.set_line_width(76); c.stroke()
        if K.get("serit"):
            c.move_to(hx0 + sx * 34, hy0); c.line_to(diz_x + sx * 34, diz_y); c.line_to(fx_ + sx * 34, fy_)
            c.set_source_rgba(*hx(K["serit"])); c.set_line_width(7); c.stroke()
        if K.get("cizme"):                                         # yeniçeri: kırmızı çizme
            c.move_to(diz_x, diz_y + 40); c.line_to(fx_, fy_); c.set_source_rgb(0.1, 0.07, 0.06); c.set_line_width(88); c.stroke()
            c.move_to(diz_x, diz_y + 40); c.line_to(fx_, fy_); c.set_source_rgba(*a_); c.set_line_width(80); c.stroke()
        on = 0.45 + 0.55 * (1 - kalk)
        elips(c, fx_ + sx * 18, fy_ + 18, 62, 26 + 8 * on); dol(c, K.get("ayakkabi", "#eeeeee"), 4)
        c.rectangle(fx_ + sx * 18 - 58, fy_ + 30 + 6 * on, 116, 10); c.set_source_rgba(*hx(K.get("taban", "#bbbbbb"))); c.fill()


_kisi_onceki = kisi


def kisi(c, x, y, s, ad, stt, t):  # noqa: F811
    bac = stt.pop("bacak", None)
    if bac:
        K = M.KARAKTER[ad]
        c.save(); c.translate(x, y + stt.get("bob", 0)); c.scale(s, s)
        bacaklar(c, K, bac[0], bac[1])
        c.restore()
    _kisi_onceki(c, x, y, s, ad, stt, t)


_kisi_bacakli = kisi
ISIK_YON = {"default": 1.0}   # +1: ışık sağ üstten, -1: sol üstten


def kisi(c, x, y, s, ad, stt, t):  # noqa: F811
    """Hacim ve canlılık: nefes alıp verme, ağırlık aktarımı, sahne ışığıyla gölgelendirme ve kenar ışığı."""
    faz = (sum(map(ord, ad)) % 17) * 0.37
    nefes = 1 + 0.014 * math.sin(t * 2.3 + faz)                     # göğüs inip kalkar
    sway = 2.2 * math.sin(t * 0.8 + faz)                             # ağırlık bir ayaktan diğerine
    stt = dict(stt)
    stt["bas_aci"] = stt.get("bas_aci", 0) + 0.6 * sway
    ayak_y = y + 850 * s
    c.save()
    c.push_group()
    c.save()
    c.translate(x, ayak_y); c.scale(1, nefes); c.rotate(math.radians(0.35 * sway)); c.translate(-x, -ayak_y)
    _kisi_bacakli(c, x, y, s, ad, stt, t)
    c.restore()
    yon = ISIK_YON["default"]
    c.set_operator(cairo.OPERATOR_ATOP)
    w = 330 * s
    g = cairo.LinearGradient(x - yon * w, 0, x + yon * w, 0)          # yan ışık: aydınlık taraf sıcak, karşı taraf gölge
    g.add_color_stop_rgba(0, 0.12, 0.05, 0.12, 0.34)
    g.add_color_stop_rgba(0.45, 0.1, 0.05, 0.1, 0.05)
    g.add_color_stop_rgba(0.82, 1.0, 0.82, 0.55, 0.0)
    g.add_color_stop_rgba(1, 1.0, 0.85, 0.55, 0.32)
    c.set_source(g); c.paint()
    g = cairo.LinearGradient(0, y - 420 * s, 0, ayak_y)                # tepeden ışık, aşağı doğru ortam gölgesi
    g.add_color_stop_rgba(0, 1, 0.92, 0.75, 0.12)
    g.add_color_stop_rgba(0.45, 0, 0, 0, 0.0)
    g.add_color_stop_rgba(1, 0.08, 0.03, 0.06, 0.38)
    c.set_source(g); c.paint()
    c.set_operator(cairo.OPERATOR_OVER)
    c.pop_group_to_source(); c.paint()
    c.restore()


def _uc(k):
    return BASLA[k] + sure(k)


def st(ifade, t, k=None, ad="", **kw):
    d = dict(ifade=ifade, agiz=agiz(t, k) if k else 0.0, kirp=kirp(t, len(ad) * 0.37), bob=3 * math.sin(t * 2.2 + len(ad)),
             _k=k, _ad=ad, vis=vis(t, k) if k else None, konus=bool(k))
    d.update(kw)
    return d


def _k(t, harf):
    k = konusan(t)
    return k if k and k[0] == harf else None


def zoom(c, z, fx_=540, fy_=960):
    c.translate(fx_, fy_); c.scale(z, z); c.translate(-fx_, -fy_)


POP = {"emre_s": (BASLA["E02"],), "burak": (BASLA["B02"],), "yeniceri": (BASLA["Y02"], TEL + 0.42)}
globals()["POP"].update(POP)


# ---------------------------------------------------------------- mekân: Topkapı'da bir salon
ZEMIN = 1330


def _kemer(c, x, w, y0, h):
    """Sivri kemer yolu (x merkez, y0 taban, h yükseklik)."""
    c.move_to(x - w / 2, y0); c.line_to(x - w / 2, y0 - h * 0.62)
    c.curve_to(x - w / 2, y0 - h * 0.9, x - w * 0.12, y0 - h * 0.98, x, y0 - h)
    c.curve_to(x + w * 0.12, y0 - h * 0.98, x + w / 2, y0 - h * 0.9, x + w / 2, y0 - h * 0.62)
    c.line_to(x + w / 2, y0); c.close_path()


def _cini(c, x0, y0, x1, y1, boy=64):
    """İznik çinisi: beyaz zemin, mavi-turkuaz lale/rumi motifleri."""
    c.save(); c.rectangle(x0, y0, x1 - x0, y1 - y0); c.clip()
    c.set_source_rgb(*hx("#eef1f2")[:3]); c.paint()
    for yy in range(int(y0), int(y1) + boy, boy):
        for xx in range(int(x0), int(x1) + boy, boy):
            cx, cy = xx + boy / 2, yy + boy / 2
            for a in range(4):
                c.save(); c.translate(cx, cy); c.rotate(a * math.pi / 2)
                c.move_to(0, -4); c.curve_to(10, -12, 12, -26, 0, -30); c.curve_to(-12, -26, -10, -12, 0, -4)
                c.set_source_rgb(*hx("#1f5fa8")[:3]); c.fill()
                c.restore()
            elips(c, cx, cy, 6, 6); c.set_source_rgb(*hx("#c8312c")[:3]); c.fill()
            c.save(); c.translate(xx, yy)
            for a in range(4):
                c.rotate(math.pi / 2)
                c.move_to(0, 0); c.curve_to(8, 4, 10, 10, 6, 16)
                c.set_source_rgb(*hx("#2aa39a")[:3]); c.set_line_width(3.5); c.stroke()
            c.restore()
    c.restore()


@functools.lru_cache(None)
def salon_yuzey(gen=2600):
    """Geniş salon arka planı (önbellek): çini duvar, alacalı kemerler, pencereler, kandiller, halı."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, gen, H)
    c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, ZEMIN)
    g.add_color_stop_rgb(0, *hx("#2b2433")[:3]); g.add_color_stop_rgb(1, *hx("#4a3a3a")[:3])
    c.set_source(g); c.paint()
    _cini(c, 0, 760, gen, ZEMIN, 72)                                   # alt duvar çinisi
    c.rectangle(0, 740, gen, 26); c.set_source_rgb(*hx("#c9953a")[:3]); c.fill()     # altın silme
    c.rectangle(0, 300, gen, 440); c.set_source_rgb(*hx("#e9dcc4")[:3]); c.fill()    # üst duvar (sıva)
    for xx in range(0, gen, 40):
        c.rectangle(xx, 300, 20, 18); c.set_source_rgb(*hx("#8a2a26")[:3]); c.fill()
    for i, x in enumerate(range(260, gen, 520)):                       # kemerler ve pencereler
        _kemer(c, x, 330, ZEMIN - 380, 760); c.set_source_rgb(*hx("#1c1620")[:3]); c.fill()
        c.save(); _kemer(c, x, 330, ZEMIN - 380, 760); c.clip()
        g2 = cairo.LinearGradient(0, ZEMIN - 1140, 0, ZEMIN - 380)
        g2.add_color_stop_rgb(0, *hx("#ffe9b0")[:3]); g2.add_color_stop_rgb(1, *hx("#f2b560")[:3])
        _kemer(c, x, 250, ZEMIN - 420, 660); c.set_source(g2); c.fill()
        for k in range(-3, 4):                                         # pencere kafesi (şebeke)
            c.move_to(x + k * 36, ZEMIN - 1100); c.line_to(x + k * 36, ZEMIN - 420)
            c.move_to(x - 130, ZEMIN - 1100 + (k + 3) * 100); c.line_to(x + 130, ZEMIN - 1100 + (k + 3) * 100)
        c.set_source_rgba(0.25, 0.15, 0.1, 0.8); c.set_line_width(7); c.stroke()
        c.restore()
        for k in range(14):                                            # alacalı (kırmızı-beyaz) kemer taşları
            a0 = math.pi * (k / 14); a1 = math.pi * ((k + 1) / 14)
            c.save(); c.translate(x, ZEMIN - 380 - 760 * 0.62); c.scale(1, 1.45)
            c.arc_negative(0, 0, 210, -a0, -a1); c.arc(0, 0, 170, -a1, -a0); c.close_path()
            c.set_source_rgb(*hx("#a8282a" if k % 2 else "#f1e6d2")[:3]); c.fill()
            c.restore()
        c.rectangle(x - 225, ZEMIN - 380, 450, 380); c.set_source_rgba(0, 0, 0, 0)
    c.rectangle(0, ZEMIN, gen, H - ZEMIN)                              # halı
    c.set_source_rgb(*hx("#7e1d22")[:3]); c.fill()
    for yy in range(ZEMIN + 40, H, 120):
        for xx in range(0, gen, 120):
            ox = 60 if ((yy - ZEMIN) // 120) % 2 else 0
            c.save(); c.translate(xx + ox, yy)
            c.move_to(0, -34); c.line_to(34, 0); c.line_to(0, 34); c.line_to(-34, 0); c.close_path()
            c.set_source_rgb(*hx("#b8862e")[:3]); c.set_line_width(5); c.stroke()
            elips(c, 0, 0, 9, 9); c.set_source_rgb(*hx("#1f3c6e")[:3]); c.fill()
            c.restore()
    c.rectangle(0, ZEMIN, gen, 34); c.set_source_rgb(*hx("#1f3c6e")[:3]); c.fill()
    for xx in range(0, gen, 34):
        c.rectangle(xx, ZEMIN + 8, 16, 18); c.set_source_rgb(*hx("#e8b83a")[:3]); c.fill()
    g3 = cairo.LinearGradient(0, ZEMIN, 0, ZEMIN + 260)
    g3.add_color_stop_rgba(0, 0, 0, 0, 0.45); g3.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, ZEMIN, gen, 260); c.set_source(g3); c.fill()
    return s


def kandil(c, x, y, s, t, faz=0.0):
    """Asılı cam kandil: zincir + titreyen alev ışığı."""
    c.move_to(x, -20); c.line_to(x, y - 60 * s); c.set_source_rgba(0.35, 0.28, 0.2, 0.9); c.set_line_width(4 * s); c.stroke()
    titre = 0.85 + 0.15 * math.sin(t * 13 + faz) * math.sin(t * 7.3 + faz)
    g = cairo.RadialGradient(x, y, 4, x, y, 180 * s)
    g.add_color_stop_rgba(0, 1, 0.8, 0.4, 0.35 * titre); g.add_color_stop_rgba(1, 1, 0.6, 0.2, 0)
    c.set_source(g); c.arc(x, y, 180 * s, 0, 2 * math.pi); c.fill()
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-44, -50); c.curve_to(-60, 10, -30, 50, 0, 54); c.curve_to(30, 50, 60, 10, 44, -50); c.close_path()
    c.set_source_rgba(0.55, 0.85, 0.8, 0.55); c.fill_preserve(); c.set_source_rgba(0.9, 0.75, 0.35, 0.9); c.set_line_width(4); c.stroke()
    elips(c, 0, 10, 9, 15 * titre); c.set_source_rgba(1, 0.85, 0.4, 0.95); c.fill()
    c.restore()


def isik_huzmesi(c, t, ox, a=1.0):
    """Pencerelerden süzülen güneş huzmeleri + havada uçuşan toz."""
    for x in range(260, 2600, 520):
        X = x - ox
        if -400 < X < 1500:
            c.move_to(X - 110, 300); c.line_to(X + 110, 300); c.line_to(X + 520, ZEMIN + 380); c.line_to(X + 120, ZEMIN + 380); c.close_path()
            g = cairo.LinearGradient(X, 300, X + 300, ZEMIN + 380)
            g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.20 * a); g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
            c.set_source(g); c.fill()
    r = np.random.default_rng(5)
    for i in range(46):
        bx, by, hz = r.uniform(0, 1080), r.uniform(300, 1500), r.uniform(0.3, 1)
        xx = (bx + 18 * math.sin(t * hz + i)) % 1080
        yy = (by - 14 * t * hz) % 1300 + 300
        elips(c, xx, yy, 2.6, 2.6); c.set_source_rgba(1, 0.95, 0.75, 0.5 * a); c.fill()


def salon(c, t, ox=760, oy=0, z=1.0, fx_=540, fy_=960, kandiller=True, huzme=1.0):
    c.save()
    zoom(c, z, fx_, fy_)
    c.set_source_surface(salon_yuzey(), -ox, oy); c.paint()
    if kandiller:
        for i, x in enumerate(range(520, 2600, 520)):
            kandil(c, x - ox, 560 + oy + 30 * math.sin(i), 0.9, t, i)
    isik_huzmesi(c, t, ox, huzme)
    c.restore()


def mizrak(c, x0, y0, x1, y1, parla=0.0):
    """Mızrak: ahşap sap, çelik uç (x1, y1 ucun dibi)."""
    c.set_line_cap(1)
    c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgb(0.12, 0.08, 0.05); c.set_line_width(20); c.stroke()
    c.move_to(x0, y0); c.line_to(x1, y1); c.set_source_rgb(*hx("#7a4e2a")[:3]); c.set_line_width(13); c.stroke()
    a = math.atan2(y1 - y0, x1 - x0)
    c.save(); c.translate(x1, y1); c.rotate(a)
    c.move_to(0, -16); c.line_to(110, 0); c.line_to(0, 16); c.line_to(-14, 0); c.close_path()
    c.set_source_rgb(*hx("#d9dde2")[:3]); c.fill_preserve(); c.set_source_rgb(0.15, 0.15, 0.18); c.set_line_width(4); c.stroke()
    c.rectangle(-24, -12, 18, 24); c.set_source_rgb(*hx("#e8b83a")[:3]); c.fill()
    c.restore()
    if parla > 0:
        tx, ty = x1 + 100 * math.cos(a), y1 + 100 * math.sin(a)
        M.parilti(c, tx, ty, 1.6 * parla, parla)


def zzz(c, x, y, t, a=1.0):
    for i in range(3):
        ph = (t * 0.7 + i / 3) % 1
        yazi(c, "z", x + 40 * ph + 14 * math.sin(ph * 6), y - 160 * ph, 40 + 40 * ph, "#ffffff", 6, a * math.sin(ph * math.pi))


def golge(c, x, y, w, a=0.35):
    c.save(); c.translate(x, y); c.scale(1, 0.22)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, w)
    g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.arc(0, 0, w, 0, 2 * math.pi); c.fill(); c.restore()


def vinyet(c, a=0.55, renk=(0, 0, 0)):
    g = cairo.RadialGradient(540, 960, 500, 540, 960, 1250)
    g.add_color_stop_rgba(0, *renk, 0); g.add_color_stop_rgba(1, *renk, a)
    c.set_source(g); c.paint()


# ---------------------------------------------------------------- karakter durumları
def emre_st(t):
    ek = _k(t, "E")
    if t < KALK:
        return st("bos", t, None, "emre_s", kirp=True, bob=0)
    if t < BASLA["B01"]:
        return st("saskin", t, ek, "emre_s", bak=(0.5 * math.sin(t * 2.5), -0.2), oval=True)
    if t < YENI:
        return st("endise", t, None, "emre_s", bak=(0.8, 0))
    if t < BASLA["E02"]:
        return st("panik", t, None, "emre_s", bak=(0.2, -0.8), oval=True)
    if t < BASLA["B02"]:
        return st("panik", t, ek, "emre_s", bak=(0, 0), oval=True)
    return st("panik", t, ek, "emre_s", bak=(0.6, 0), oval=True)


def burak_st(t):
    bk = _k(t, "B")
    if t < BASLA["B01"]:
        return st("bos", t, None, "burak", kirp=True, bob=0)
    if t < YENI:
        u = t - BASLA["B01"]
        esne = u < 1.25                                                  # sesin başındaki esneme
        ger = ease(ramp(u, 0.15, 0.5)) * (1 - ease(ramp(u, 1.1, 1.5)))
        d = st("sakin", t, bk, "burak", kirp=u < 1.6 or kirp(t), bak=(0.3, 0),
               eller={"sol": (-150 - 40 * ger, 380 - 520 * ger), "sag": (150 + 40 * ger, 380 - 520 * ger)},
               el_sol="acik", el_sag="acik", bas_aci=-8 * ger)
        if esne:
            d["agiz"] = 0.9 * math.sin(min(1, u / 1.2) * math.pi); d["vis"] = "O"; d["oval"] = True
        return d
    if t < BASLA["B02"]:
        return st("saskin", t, None, "burak", bak=(-0.2, -0.8), oval=True)
    if t < SEYIR:
        u = t - BASLA["B02"]
        if t < BASLA["B04"]:                                             # el sallıyor, rahat
            return st("gulumse", t, bk, "burak", bak=(-0.5, 0),
                      eller={"sol": (-128, 380), "sag": (220, -60 + 40 * math.sin(u * 14))}, el_sag="acik")
        if t < SELFIE + 0.35:                                            # selfie: sol kol yukarıda, telefon elinde
            kal = ease(ramp(t, BASLA["B04"], BASLA["B04"] + 0.35))
            return st("gulumse", t, bk, "burak", bak=(-0.25, -0.15), bas_aci=-12 * kal,
                      eller={"sol": (-128 - 110 * kal, 380 - 560 * kal), "sag": (128, 380)}, el_sol="yumruk")
        return st("saskin", t, None, "burak", bak=(-0.5, 0), oval=True)
    return st("endise", t, bk, "burak", bak=(0, 0))


def ofke(d, guc=1.0):
    """Öfke: alında koyu kızıl gölge (pembe yanak değil) + kaş arası kırışık."""
    onceki = d.get("on_ciz")

    def ciz(cc):
        g = cairo.LinearGradient(0, -280, 0, -130)
        g.add_color_stop_rgba(0, 0.45, 0.05, 0.02, 0.55 * guc); g.add_color_stop_rgba(1, 0.45, 0.05, 0.02, 0)
        cc.save(); elips(cc, 0, -160, 112, 118); cc.clip()
        cc.rectangle(-130, -290, 260, 160); cc.set_source(g); cc.fill(); cc.restore()
        if onceki:
            onceki(cc)
    d["on_ciz"] = ciz
    d["burus"] = 0.75 * guc
    return d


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


def yeniceri_st(t):
    yk = _k(t, "Y")
    if t < YENI:
        return st("sakin", t, None, "yeniceri", bak=(-0.3, 0.6), eller={"sol": (-128, 380), "sag": (150, 250)})
    if t < BASLA["Y02"]:
        return ofke(st("kizgin", t, yk, "yeniceri", bak=(0, 0.5), eller={"sol": (-128, 380), "sag": (150, 250)}), 0.6)
    return ofke(st("kizgin", t, yk, "yeniceri", bak=(0, 0.1), eller={"sol": (-200, 120), "sag": (150, 120)}, el_sol="acik",
                   bas_dy=-8 * abs(math.sin(t * 18))), 1.0)


# ---------------------------------------------------------------- çekimler
def cekim(t):
    if t < BASLA["B01"]:
        return "UYANIS"
    if t < YENI:
        return "IKILI"
    if t < BASLA["E02"]:
        return "YENICERI"
    if t < BASLA["B02"]:
        return "EMRE"
    if t < SEYIR:
        return "FIGURAN"
    if t < BASLA["Y02"]:
        return "SEYIR"
    if t < KOS:
        return "TUTUN"
    if t < DONUS:
        return "YAN"
    if t < ONDEN:
        return "DONUS"
    if t < TEL:
        return "KOSU"
    if t < BASLA["B03"] - 0.15:
        return "TEL"
    if t < FLASH:
        return "KOSU"
    return "FLASH"


def _cekim_bas(t):
    ad = cekim(t); t0 = t
    while t0 > 0 and cekim(t0 - 0.02) == ad:
        t0 -= 0.02
    return t0


def yatan(c, x, y, s, ad, d, t, aci):
    """Yerde yatan / doğrulan karakter: boyun noktası etrafında döner."""
    c.save(); c.translate(x, y); c.rotate(math.radians(aci))
    kisi(c, 0, 0, s, ad, d, t)
    c.restore()


@functools.lru_cache(None)
def hali_yuzey():
    """Kuşbakışı Osmanlı halısı: madalyon, köşebent, bordür."""
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1400, 2300)
    c = cairo.Context(s_)
    c.set_source_rgb(*hx("#5a3a2a")[:3]); c.paint()                                  # ahşap zemin
    for xx in range(0, 1400, 110):
        c.rectangle(xx, 0, 106, 2300); c.set_source_rgba(0.45, 0.28, 0.18, 0.5 + 0.2 * ((xx // 110) % 2)); c.fill()
    x0, y0, x1, y1 = 90, 120, 1310, 2180
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source_rgb(*hx("#1f3c6e")[:3]); c.fill()    # bordür
    for k in range(0, int(y1 - y0), 70):
        for xx in (x0 + 45, x1 - 45):
            c.save(); c.translate(xx, y0 + k + 35); c.rotate(math.pi / 4)
            c.rectangle(-16, -16, 32, 32); c.set_source_rgb(*hx("#e8b83a")[:3]); c.fill(); c.restore()
    for k in range(0, int(x1 - x0), 70):
        for yy in (y0 + 45, y1 - 45):
            c.save(); c.translate(x0 + k + 35, yy); c.rotate(math.pi / 4)
            c.rectangle(-16, -16, 32, 32); c.set_source_rgb(*hx("#e8b83a")[:3]); c.fill(); c.restore()
    c.rectangle(x0 + 95, y0 + 95, x1 - x0 - 190, y1 - y0 - 190); c.set_source_rgb(*hx("#8e1f26")[:3]); c.fill()
    r = np.random.default_rng(2)
    for _ in range(140):                                                           # dağınık çiçek motifleri
        xx, yy = r.uniform(x0 + 120, x1 - 120), r.uniform(y0 + 120, y1 - 120)
        for a in range(6):
            c.save(); c.translate(xx, yy); c.rotate(a * math.pi / 3)
            elips(c, 0, -12, 6, 11); c.set_source_rgba(*hx(["#e8b83a", "#f1e6d2", "#2aa39a"][_ % 3], 0.85)); c.fill(); c.restore()
    cx, cy = 700, 1150                                                             # orta madalyon
    for rr, col in ((330, "#1f3c6e"), (300, "#f1e6d2"), (250, "#b8282a"), (150, "#e8b83a"), (80, "#1f3c6e")):
        c.save(); c.translate(cx, cy); c.scale(1, 1.5)
        c.move_to(0, -rr); c.line_to(rr * 0.8, 0); c.line_to(0, rr); c.line_to(-rr * 0.8, 0); c.close_path()
        c.set_source_rgb(*hx(col)[:3]); c.fill(); c.restore()
    for qx, qy in ((x0 + 95, y0 + 95), (x1 - 95, y0 + 95), (x0 + 95, y1 - 95), (x1 - 95, y1 - 95)):   # köşebentler
        c.save(); c.translate(qx, qy); c.arc(0, 0, 200, 0, 2 * math.pi); c.clip()
        c.arc(0, 0, 190, 0, 2 * math.pi); c.set_source_rgb(*hx("#1f3c6e")[:3]); c.fill()
        c.arc(0, 0, 130, 0, 2 * math.pi); c.set_source_rgb(*hx("#e8b83a")[:3]); c.fill(); c.restore()
    c.rectangle(x0 + 95, y0 + 95, x1 - x0 - 190, y1 - y0 - 190); c.set_source_rgb(*hx("#e8b83a")[:3]); c.set_line_width(10); c.stroke()
    return s_


def yatan_golge(c, x, y, s):
    c.save(); c.translate(x + 18 * s, y + 230 * s); c.scale(1, 2.2)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 230 * s)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.4); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.set_source(g); c.arc(0, 0, 230 * s, 0, 2 * math.pi); c.fill(); c.restore()


def nobetci(c, x, y, s, ad, t, hedef, d=None, on=True):
    """Mızrağını hedefe doğrultmuş yeniçeri."""
    d = d or ofke(st("kizgin", t, None, ad, bak=(0.4 if hedef[0] > x else -0.4, 0.5)), 0.5)
    yon = 1 if hedef[0] >= x else -1
    d.setdefault("eller", {"sol": (-128, 380), "sag": (130, 210)} if yon > 0 else {"sol": (-130, 210), "sag": (128, 380)})
    d.setdefault("bacak", ("dur", 0))
    kisi(c, x, y, s, ad, d, t)
    hx_, hy_ = x + yon * 130 * s, y + 210 * s
    dx, dy = hedef[0] - hx_, hedef[1] - hy_
    L = math.hypot(dx, dy) or 1; dx, dy = dx / L, dy / L
    uz = min(L - 110, 520 * s / 0.5 * 0.5 + 200)
    mizrak(c, hx_ - dx * 260 * s, hy_ - dy * 260 * s, hx_ + dx * uz, hy_ + dy * uz, 0)


def yatan2(c, x, y, s, ad, d, t, bacak):
    """Yandan görünüm: yerde yatan karakter (baş sağda, ayaklar solda) ve başının altında minder."""
    hx_ = x + 160 * s
    c.save(); c.translate(hx_ + 10 * s, y + 70 * s)                       # minder
    yuv(c, -150 * s, -40 * s, 300 * s, 80 * s, 30 * s); dol(c, "#2f6f5a", 5)
    for k in range(3):
        c.move_to(-110 * s + k * 110 * s, -40 * s); c.line_to(-110 * s + k * 110 * s, 40 * s)
        c.set_source_rgba(*hx("#e8b83a", 0.7)); c.set_line_width(5); c.stroke()
    c.restore()
    golge(c, x - 160 * s, y + 130 * s, 520 * s, 0.4)
    c.save(); c.translate(x, y); c.rotate(math.pi / 2)
    kisi(c, 0, 0, s, ad, dict(d, bacak=bacak), t)
    c.restore()


def atmosfer(c, guc=1.0):
    """Loş sabah: koyu sıcak ton, pencereden soğuk ışık, köşeler karanlık."""
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.06, 0.03, 0.04, 0.38 * guc); c.fill()
    g = cairo.RadialGradient(420, 420, 40, 420, 420, 900)
    g.add_color_stop_rgba(0, 1, 0.78, 0.45, 0.22 * guc); g.add_color_stop_rgba(1, 1, 0.7, 0.4, 0)
    c.set_source(g); c.paint()
    vinyet(c, 0.75 * guc)


def sahne_pov(c, t):
    """Emre'nin gözünden: tepesine eğilmiş dev yeniçeri, mızrağın ucu kameraya dayanmış."""
    u = t - POV_AC
    c.save()
    zoom(c, 1.0 + 0.05 * u, 540, 900)
    c.translate(540, 960); c.rotate(math.radians(-6 + 3 * math.sin(t * 1.3))); c.translate(-540, -960)
    salon(c, t, ox=760, z=1.7, fx_=540, fy_=300, huzme=1.6)            # alttan yukarı: tavan, kemerler
    egil = ease(ramp(u, 0.0, 1.0))
    d = ofke(st("kizgin", t, None, "yeniceri", bak=(0, 1), bas_aci=-8 * egil, bas_dy=20 * egil), 0.8)
    d["eller"] = {"sol": (-128, 380), "sag": (60, 120)}
    kisi(c, 540, 1180 + 60 * egil, 2.5 + 0.3 * egil, "yeniceri", d, t)
    c.restore()
    atmosfer(c, 1.1)
    c.save(); c.translate(600, 1520); c.scale(3.2, 3.2)                 # kameraya dayanmış mızrak ucu
    mizrak(c, 120, 140, -10, -10, 0)
    c.restore()
    M.parilti(c, 470, 1360, 2.2, 0.6 + 0.4 * math.sin(t * 7))


def sahne_uyanis(c, t, T=None):
    """Geniş açı: sarayın büyük salonunda eşofmanlı iki kanka yerde uyuyor; arkada mızraklı yeniçeri sırası,
    sağda dev yeniçeri. Kamera yukarıdan iner; Emre uyanınca mızrak burnunun ucuna iner."""
    T = t if T is None else T
    if t < DAVUL:
        sahne_pov(c, t)
        return
    geri = 1 - ease(ramp(t, DAVUL, DAVUL + 0.4))                       # davulla ani geri çekilme
    c.save()
    zoom(c, 1.0 + 1.4 * geri, 760, 1640)
    zoom(c, 1.12 + 0.025 * t, 560, 1480)
    salon(c, t, ox=700, z=1.0, fx_=540, fy_=1330, huzme=1.3)
    ex, ey, es = 600, 1650, 0.6                                          # Emre (önde)
    bx, by, bs = 470, 1480, 0.55                                         # Burak (arkada)
    eh = (ex + 160 * es, ey); bh = (bx + 160 * bs, by)
    for i, gx in enumerate((150, 380, 610)):                             # arka sıra: mızraklar eğik, kankalara dönük
        ad = NOBET[i]
        d = ofke(st("kizgin", t, None, ad, bak=(0.5, 0.6)), 0.5)
        d["eller"] = {"sol": (-128, 380), "sag": (140, 200)}; d["bacak"] = ("dur", 0)
        gy = 1400 - 425 * 0.5
        kisi(c, gx, gy, 0.5, ad, d, t)
        hx_, hy_ = gx + 70, gy + 100
        mizrak(c, hx_ - 60, hy_ - 330, hx_ + 95, hy_ + 120, 0)
    uyku_b = st("bos", T, None, "burak", kirp=True, bob=0, agiz=0.45 + 0.25 * math.sin(t * 3), oval=True, bak=(-1, 0),
                eller={"sol": (-200, 330), "sag": (160, 380)}, el_sol="acik", el_sag="acik")
    yatan2(c, bx, by, bs, "burak", uyku_b, t, ("yat", 1))
    if T < KALK:
        de = st("bos", T, None, "emre_s", kirp=True, bob=0, eller={"sol": (-128, 380), "sag": (128, 380)})
    else:
        de = st("panik", T, _k(T, "E"), "emre_s", bob=0, oval=True, bak=(-1, 0.2 * math.sin(T * 3)),
                eller={"sol": (-128, 380), "sag": (128, 380)})
    yatan2(c, ex, ey, es, "emre_s", de, t, ("dur", 0))
    if T >= KALK + 0.6:
        M.ter(c, eh[0] + 40, eh[1] - 110, 1.2, 0)
    zzz(c, bh[0] + 40, bh[1] - 100, t, 1.0)
    if T < KALK + 0.2:
        zzz(c, eh[0] + 40, eh[1] - 110, t + 0.5, 0.8)
    ana = ofke(st("kizgin", t, None, "yeniceri", bak=(-0.6, 0.6)), 0.7)     # sağda dev yeniçeri
    ana["eller"] = {"sol": (-130, 160), "sag": (128, 380)}; ana["bacak"] = ("dur", 0)
    gx_, gy_ = 1010, 1120
    kisi(c, gx_, gy_, 0.85, "yeniceri", ana, t)
    inme = ease(ramp(T, KALK + 0.1, KALK + 0.8))                       # mızrak Emre'nin burnuna iner
    titre = 4 * math.sin(t * 23) * inme
    tip = (eh[0] + 150 + titre - 60 * inme, eh[1] - 260 + 140 * inme)
    el = (gx_ - 130 * 0.85, gy_ + 160 * 0.85)
    dx, dy = tip[0] - el[0], tip[1] - el[1]; L = math.hypot(dx, dy); dx, dy = dx / L, dy / L
    mizrak(c, el[0] - dx * 200, el[1] - dy * 200, tip[0] - dx * 110, tip[1] - dy * 110, inme * (0.5 + 0.5 * math.sin(t * 5)))
    c.restore()
    atmosfer(c, 0.9)


def sahne_ikili(c, t):
    """Aynı karede: Burak esneyip geriniyor, yanında panik Emre yeniçerileri gösteriyor, arkada nöbetçiler."""
    u = t - BASLA["B01"]
    salon(c, t, ox=1180, z=1.12 + 0.02 * u, fx_=540, fy_=1100)
    for gx, ad in ((330, NOBET[1]), (820, NOBET[0])):                     # arkada dik dik bakan nöbetçiler
        d = ofke(st("kizgin", t, None, ad, bak=(0.3 if gx < 540 else -0.3, 0.3)), 0.5)
        d["eller"] = {"sol": (-128, 380), "sag": (140, 200)}
        kisi(c, gx, 900, 0.62, ad, d, t)
        mizrak(c, gx + 140 * 0.62, 900 + 520, gx + 140 * 0.62, 900 - 520, 0)
    ger = ease(ramp(u, 0.15, 0.5)) * (1 - ease(ramp(u, 1.1, 1.5)))
    gost = ease(ramp(u, 1.3, 1.6))                                        # Emre yeniçerileri gösteriyor
    d = st("panik", t, None, "emre_s", bak=(0.8 - 1.4 * gost, -0.3 * gost), oval=True,
           eller={"sol": (-128, 380), "sag": (128 + 60 * gost, 380 - 520 * gost)}, el_sag="acik",
           bas_aci=-6 * gost)
    kisi(c, 230, 1310, 1.02, "emre_s", d, t)
    if u > 0.8:
        M.ter(c, 230 + 120, 1310 - 260, 1.2, 0)
    kisi(c, 690, 1250 - 30 * ger, 1.15, "burak", burak_st(t), t)
    vinyet(c, 0.4)


def sahne_yeniceri(c, t):
    """Alt açıdan yükselen kamera: dev gibi yeniçeri, arkadan güneş."""
    u = t - YENI
    tilt = 1 - ease(ramp(u, 0.0, 0.9))
    c.save(); c.translate(0, 700 * tilt)
    salon(c, t, ox=520, z=1.35, fx_=540, fy_=700, huzme=1.4)
    g = cairo.RadialGradient(540, 420, 40, 540, 420, 700)                # arkadan ışık
    g.add_color_stop_rgba(0, 1, 0.92, 0.7, 0.55); g.add_color_stop_rgba(1, 1, 0.8, 0.5, 0)
    c.set_source(g); c.paint()
    x, y, s = 540, 1020, 1.5
    mizrak(c, x + 150 * s, y + 900, x + 150 * s, y - 760 * s, ease(ramp(u, 0.1, 0.25)) * (1 - ramp(u, 0.5, 0.9)))
    kisi(c, x, y, s, "yeniceri", yeniceri_st(t), t)
    c.restore()
    for xx, ad in ((95, "emre_s"), (985, "burak")):                      # önde, kadraj köşelerinde yukarı bakan kankalar
        d = st("panik", t, None, ad, bak=(0.6 if xx < 500 else -0.6, -1), oval=True)
        kisi(c, xx, 1880 + 120 * tilt, 1.05, ad, d, t)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.05, 0.02, 0.1, 0.18); c.fill()
    vinyet(c, 0.6)


def sayac(c, t):
    """2026 → 1520 geri sayan yıl."""
    ws = kelimeler("E02")
    w = [x for x in ws if x[1].startswith("1520")][0]
    a, b = BASLA["E02"] + w[2] - 0.35, BASLA["E02"] + w[3]
    if t < a:
        return
    p = ease(ramp(t, a, b))
    yil = int(round(2026 - 506 * p))
    sc = 1.0 + 0.4 * max(0, 1 - (t - b) / 0.2) if t >= b else 1.0
    c.save(); c.translate(540, 560); c.scale(sc, sc)
    yuv(c, -230, -110, 460, 150, 26); c.set_source_rgba(0.05, 0.03, 0.08, 0.85); c.fill()
    yuv(c, -230, -110, 460, 150, 26); c.set_source_rgba(*hx("#e8b83a")); c.set_line_width(5); c.stroke()
    yazi(c, str(yil), 0, 10, 120, "#ffe14a" if t < b else "#ff4a4a", 10)
    c.restore()


def sahne_emre(c, t):
    """Vertigo: Emre sabit, arka plan geri kaçıyor."""
    u = t - BASLA["E02"]
    vz = 1.0 + 0.7 * ease(ramp(u, 0.0, 1.6))
    salon(c, t, ox=300, z=vz, fx_=540, fy_=900)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.1, 0.05, 0.2, 0.25 * min(1, u * 2)); c.fill()
    for i in range(24):                                                  # hız çizgileri (merkeze)
        a = i / 24 * 2 * math.pi + 0.3
        r0 = 560 + 60 * math.sin(t * 20 + i)
        c.move_to(540 + r0 * math.cos(a), 960 + r0 * math.sin(a)); c.line_to(540 + 1400 * math.cos(a), 960 + 1400 * math.sin(a))
        c.set_source_rgba(1, 1, 1, 0.14 * min(1, u * 3)); c.set_line_width(10); c.stroke()
    db = st("sakin", t, None, "burak", bak=(-0.9, 0), agiz=0.25 * abs(math.sin(t * 9)),        # sakız çiğneyip kafa kaşıyor
            eller={"sol": (-128, 380), "sag": (40, -200 + 14 * math.sin(t * 16))}, el_sag="acik")
    kisi(c, 960, 1300, 1.25, "burak", kol_onde(db, "burak"), t)
    titre = 6 * math.sin(t * 60) * ramp(u, 0.6, 0.7)
    kisi(c, 470 + titre, 1430, 2.3, "emre_s", emre_st(t), t)
    vinyet(c, 0.5)
    sayac(c, t)


def sahne_figuran(c, t):
    u = t - BASLA["B02"]
    salon(c, t, ox=980 + 20 * u, z=1.1)
    p = ease(ramp(t, FACE0, FACE0 + 0.18))
    sall = math.sin((t - FACE0) * 9) * ramp(t, FACE1, FACE1 + 0.2)
    de = st("bos" if p > 0.5 else "panik", t, None, "emre_s", bak=(-0.8, 0), kirp=p > 0.5, oval=p <= 0.5,
            eller={"sol": (-128, 380), "sag": (128 - 110 * p, 380 - 540 * p)}, el_sag="acik",
            bas_aci=-6 * p + 8 * sall, bas_dy=8 * p)
    kisi(c, 930, 1270, 1.05, "emre_s", kol_onde(de, "emre_s"), t)
    if p <= 0.5:
        M.ter(c, 930 - 130, 1270 - 250, 1.1, 0)
    kisi(c, 600, 1230, 1.25, "burak", dict(burak_st(t), bacak=("dur", 0)), t)
    c.save(); c.push_group()                                              # solda kızgın yeniçeri (yarı gölgede)
    kisi(c, 110, 1100, 1.25, "yeniceri", ofke(st("kizgin", t, None, "yeniceri", bak=(1, 0.1)), 0.7), t)
    c.pop_group_to_source(); c.paint_with_alpha(0.97); c.restore()
    c.rectangle(0, 0, 330, H); g = cairo.LinearGradient(0, 0, 330, 0)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.35); g.add_color_stop_rgba(1, 0, 0, 0, 0); c.set_source(g); c.fill()
    vinyet(c, 0.4)


def sahne_facepalm(c, t):
    """Emre, Burak'ın 'dizi çekiliyor' yalanına elini yüzüne kapatır."""
    u = t - FACE0
    salon(c, t, ox=640, z=1.3, fx_=540, fy_=800)
    p = ease(ramp(u, 0.0, 0.18))
    d = st("bos", t, None, "emre_s", bak=(0, 0.3), kirp=True,
           eller={"sol": (-128, 380), "sag": (128 - 110 * p, 380 - 540 * p)}, el_sag="acik", bas_aci=-6 * p, bas_dy=8 * p)
    kisi(c, 540, 1450 + 10 * math.sin(u * 3), 2.0, "emre_s", kol_onde(d, "emre_s"), t)
    vinyet(c, 0.5)


def sahne_seyir(c, t):
    """Yeniçerinin gözü seğiriyor."""
    u = t - SEYIR
    salon(c, t, ox=420, z=1.6, fx_=540, fy_=700)
    sey = int(u * 16) % 3 == 0 and u < 0.4
    d = ofke(st("kizgin" if sey else "sakin", t, None, "yeniceri", bak=(0, 0), bas_aci=3 if sey else 0), 0.5 + 0.5 * sey)
    kisi(c, 540, 1500, 2.6, "yeniceri", d, t)
    vinyet(c, 0.55)


def muhafizlar(c, t, t0, a=1.0):
    """Arka planda koşarak gelen muhafız siluetleri."""
    for i, (sx, y) in enumerate(((-1, 1080), (1, 1060), (-1, 1000), (1, 980))):
        p = ease(ramp(t, t0 + 0.1 * i, t0 + 0.6 + 0.1 * i))
        x = 540 + sx * (900 - 520 * p - 80 * i)
        c.save(); c.push_group()
        sc = 0.42 - 0.04 * i
        golge(c, x, y + 850 * sc + 6, 190 * sc, 0.45)                          # ayak altı gölge
        kisi(c, x, y + 12 * abs(math.sin(t * 12 + i)), sc, NOBET[i],
             st("kizgin", t, None, NOBET[i], bak=(-sx, 0), bacak=("kos", t * 14 + i)), t)
        c.pop_group_to_source(); c.paint_with_alpha(a * p); c.restore()


def sahne_tutun(c, t):
    u = t - BASLA["Y02"]
    c.save()
    sars(c, t, BASLA["Y02"], 0.6, 22)
    salon(c, t, ox=560, z=1.2, fx_=540, fy_=800)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.25, 0, 0, 0.25); c.fill()
    muhafizlar(c, t, BASLA["Y02"])
    kalk = ease(ramp(u, 0, 0.2))
    mizrak(c, 540 + 330, 1700 - 260 * kalk, 540 + 330 + 60 * kalk, 300 - 300 * kalk, 0)
    kisi(c, 540, 1420, 2.2, "yeniceri", yeniceri_st(t), t)
    c.restore()
    vinyet(c, 0.6, (0.2, 0, 0))


@functools.lru_cache(None)
def koridor_kemer():
    """Koridor için tek kemer kesiti (önden), önbellek."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1600, 2400)
    c = cairo.Context(s)
    c.rectangle(0, 0, 1600, 2400)
    _kemer(c, 800, 1100, 2300, 1900); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    c.set_source_rgb(*hx("#e9dcc4")[:3]); c.fill()
    c.set_fill_rule(cairo.FILL_RULE_WINDING)
    for k in range(18):
        a0 = math.pi * (k / 18); a1 = math.pi * ((k + 1) / 18)
        c.save(); c.translate(800, 2300 - 1900 * 0.62); c.scale(1, 1.3)
        c.arc_negative(0, 0, 620, -a0, -a1); c.arc(0, 0, 550, -a1, -a0); c.close_path()
        c.set_source_rgb(*hx("#a8282a" if k % 2 else "#f1e6d2")[:3]); c.fill()
        c.restore()
    for sx in (-1, 1):
        c.rectangle(800 + sx * 550 - (100 if sx > 0 else 0) * 0 - (0 if sx > 0 else 100), 1000, 100, 1300)
    c.set_source_rgb(*hx("#c9953a")[:3]); c.fill()
    _cini(c, 0, 1700, 250, 2300, 60); _cini(c, 1350, 1700, 1600, 2300, 60)
    return s


def koridor(c, t, hiz=3.2):
    """Sonsuz koridor: kemerler kameraya doğru akar (öne koşma hissi)."""
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hx("#2a2030")[:3]); g.add_color_stop_rgb(0.5, *hx("#5a3a30")[:3]); g.add_color_stop_rgb(1, *hx("#7e1d22")[:3])
    c.set_source(g); c.paint()
    vx, vy = 540, 900
    c.move_to(vx - 30, vy + 20); c.line_to(vx + 30, vy + 20); c.line_to(vx + 700, H); c.line_to(vx - 700, H); c.close_path()
    c.set_source_rgb(*hx("#9a2228")[:3]); c.fill()                                   # halı yolluk
    d = (t * hiz) % 1.0
    for i in range(9, -1, -1):
        z = (i + 1 - d) * 0.9
        if z < 0.25:
            continue
        sc = 1.0 / z
        c.save(); c.translate(vx, vy + 520 * sc); c.scale(sc * 0.75, sc * 0.75); c.translate(-800, -2300)
        c.set_source_surface(koridor_kemer(), 0, 0)
        c.paint_with_alpha(min(1, 1.6 - 0.15 * z))
        c.restore()
        kx = vx; ky = vy - 700 * sc                                                    # kandiller
        if 0 < ky < H:
            kandil(c, kx, ky, 0.9 * sc, t, i)
    c.rectangle(0, 0, W, H)
    g2 = cairo.RadialGradient(vx, vy, 30, vx, vy, 420)
    g2.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.5); g2.add_color_stop_rgba(1, 1, 0.9, 0.7, 0)
    c.set_source(g2); c.fill()


def sahne_kosu(c, t):
    """Bel planı koşu: kemerler kameraya akar, kollar pompalar, gövde öne eğik ve zıplar."""
    u = t - KOS
    c.save()
    c.translate(8 * math.sin(t * 31), 6 * math.sin(t * 27))                     # koşan kamera sarsıntısı
    koridor(c, t, 3.6)
    for i, (x, s_) in enumerate(((330, 0.42), (750, 0.4), (540, 0.36))):      # arkadan kovalayan yeniçeriler
        yy = 820 + 36 * abs(math.sin(t * 13 + i))
        mizrak(c, x + 150 * s_, yy + 700 * s_, x + 150 * s_ + 30, yy - 760 * s_, 0)
        kisi(c, x, yy, s_, NOBET[i], st("kizgin", t, None, NOBET[i], bak=(0, 0), bacak=("kos", t * 15 + i),
                                          agiz=0.6, oval=True, eller={"sol": (-170, 120), "sag": (150, 230)}, el_sol="acik"), t)
    for ad, x, faz, k in (("emre_s", 290, 0.0, "E"), ("burak", 800, 1.9, "B")):
        f = t * 14 + faz
        bob = -46 * abs(math.sin(f))
        kol = math.sin(f)
        ifd = "panik" if ad == "emre_s" else "endise"
        d = st(ifd, t, _k(t, k), ad, bak=(0.3 if x < 540 else -0.3, 0), oval=True, bob=bob,
               eller={"sol": (-150 - 30 * kol, 150 - 230 * kol), "sag": (150 - 30 * kol, 150 + 230 * kol)},
               el_sol="yumruk", el_sag="yumruk", bas_aci=7 * math.sin(f * 0.5) + (4 if x < 540 else -4), bas_dy=-10 * abs(math.sin(f)))
        c.save(); c.translate(x, 1700); c.scale(1, 0.94 + 0.06 * abs(math.sin(f))); c.translate(-x, -1700)
        kisi(c, x, 1180, 1.25, ad, d, t)
        c.restore()
        for j in range(3):                                                      # uçuşan ter damlaları
            ph = (t * 2.2 + j / 3 + faz) % 1
            M.ter(c, x + (130 + 90 * ph) * (1 if x < 540 else -1), 1180 - 300 - 60 * j + 120 * ph, 1.1, 0)
    c.restore()
    for i in range(16):                                                         # kenar hız çizgileri
        a = i / 16 * 2 * math.pi
        r0 = 700 + 160 * ((t * 7 + i * 0.37) % 1)
        c.move_to(540 + r0 * math.cos(a), 900 + r0 * math.sin(a)); c.line_to(540 + (r0 + 340) * math.cos(a), 900 + (r0 + 340) * math.sin(a))
        c.set_source_rgba(1, 1, 1, 0.4); c.set_line_width(9); c.set_line_cap(1); c.stroke()
    vinyet(c, 0.5)


def toz(c, x, y, t0, t, n=7, yon=-1, a=1.0):
    """Ayak altından kalkan toz bulutu."""
    ph = t - t0
    if not 0 <= ph < 0.6:
        return
    for k in range(n):
        r = 18 + 70 * ph + 8 * k
        xx = x + yon * (20 + 140 * ph) * (0.4 + k / n) + 10 * math.sin(k * 3)
        yy = y - 30 * ph * (k % 3) - 6 * k
        elips(c, xx, yy, r, r * 0.7); c.set_source_rgba(0.9, 0.82, 0.7, a * 0.45 * (1 - ph / 0.6)); c.fill()


def kosan(c, x, ayak_y, s, ad, t, faz, egim, ifd, k=None, yon=1, kol_guc=1.0, iz=True):
    """Yandan koşan karakter: adım döngüsü, ters sallanan kollar, öne eğik gövde, iniş sıkışması, hareket izi."""
    f = t * 13 + faz
    bob = -34 * s * abs(math.sin(f))
    kol = math.sin(f) * kol_guc
    ezil = 1 - 0.06 * max(0, 1 - abs(math.sin(f)) * 4)                           # ayak basınca sıkışma

    def ciz(cc, tt):
        d = st(ifd, tt, k, ad, bak=(yon * 0.9, 0), oval=True, bob=0,
               eller={"sol": (-50 - yon * 170 * kol, 250 - 90 * abs(kol)), "sag": (50 + yon * 170 * kol, 250 - 90 * abs(kol))},
               el_sol="yumruk", el_sag="yumruk", bas_aci=yon * 6 + 3 * math.sin(f * 2), bas_dy=-6 * abs(math.cos(f)),
               bacak=("adim" + ("" if yon > 0 else "-"), f))
        cc.save(); cc.translate(x, ayak_y + bob); cc.rotate(math.radians(egim * yon)); cc.scale(1, ezil)
        kisi(cc, 0, -840 * s, s, ad, d, tt)
        cc.restore()
    if iz:                                                                         # hız izi (arkada soluk kopyalar)
        for g_, a_ in ((90, 0.12), (45, 0.22)):
            c.save(); c.translate(-yon * g_ * s, 0); c.push_group(); ciz(c, t - g_ / 2000)
            c.pop_group_to_source(); c.paint_with_alpha(a_); c.restore()
    ciz(c, t)
    if abs(math.sin(f)) < 0.15:
        toz(c, x - yon * 40, ayak_y, t - 0.02, t, 5, -yon, 0.7)


def telefon_ciz(c, x, y, s=1.0, aci=0.0, isik=0.0):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    yuv(c, -30, -58, 60, 116, 12); dol(c, "#15161a", 4)
    yuv(c, -24, -50, 48, 100, 7)
    c.set_source_rgba(0.35 + 0.5 * isik, 0.6 + 0.35 * isik, 1.0, 0.35 + 0.65 * isik); c.fill()
    c.restore()


def sahne_yan(c, t):
    """Yandan takip: salon akıyor, öndeki sütunlar hızla geçiyor, arkadan yeniçeriler."""
    u = t - KOS
    ox = (u * 1900) % 1560 + 150
    c.save()
    c.translate(5 * math.sin(t * 29), 4 * math.sin(t * 23))
    c.set_source_surface(salon_yuzey(2800), -ox, -60); c.paint()
    isik_huzmesi(c, t, ox, 0.8)
    for i in range(3):                                                             # kovalayan yeniçeriler (solda)
        kosan(c, -60 + 110 * i + 30 * math.sin(t * 3 + i), 1640 - 60 * i, 0.62 - 0.07 * i, NOBET[(i + 1) % 4], t, i * 1.3, 12, "kizgin")
    kosan(c, 470, 1760, 0.82, "emre_s", t, 0.0, 14, "panik", _k(t, "E"))
    kosan(c, 790, 1730, 0.8, "burak", t, 1.7, 12, "endise", _k(t, "B"))
    if t >= TELDUS:                                                               # Emre'nin cebinden telefon düşer, yerde kalır
        v = t - TELDUS
        if v < 0.35:
            px_, py_ = 470 - 120 * v + 0 * v, 1430 + 330 * (v / 0.35) ** 2
            telefon_ciz(c, px_, py_, 1.3, v * 14, 0.8)
        else:
            px_ = 428 - (v - 0.35) * 1900
            zip_ = 30 * abs(math.sin((v - 0.35) * 18)) * math.exp(-(v - 0.35) * 8)
            telefon_ciz(c, px_, 1770 - zip_, 1.3, 1.57, 0.6 + 0.4 * math.sin(t * 20))
    for j in range(7):                                                             # yatay hız çizgileri
        yy = 700 + 140 * j + 30 * math.sin(j * 5)
        x0 = (1400 - ((u * 2600 + j * 410) % 1800))
        c.move_to(x0, yy); c.line_to(x0 + 260, yy); c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(7); c.set_line_cap(1); c.stroke()
    for i in range(2):                                                             # ön planda hızla geçen sütunlar
        x = 1300 - ((u * 3400 + i * 1350) % 2700)
        g = cairo.LinearGradient(x, 0, x + 110, 0)
        g.add_color_stop_rgb(0, 0.12, 0.07, 0.06); g.add_color_stop_rgb(0.5, 0.35, 0.18, 0.12); g.add_color_stop_rgb(1, 0.1, 0.06, 0.05)
        c.rectangle(x, 0, 110, H); c.set_source(g); c.fill()
    c.restore()
    vinyet(c, 0.45)


def vazo_govde(c):
    c.move_to(-40, -300); c.curve_to(-40, -250, -110, -220, -110, -130); c.curve_to(-110, -40, -60, 0, -50, 0)
    c.line_to(50, 0); c.curve_to(60, 0, 110, -40, 110, -130); c.curve_to(110, -220, 40, -250, 40, -300); c.close_path()
    dol(c, "#f2f4f6", 5)
    c.save(); c.move_to(-40, -300); c.curve_to(-40, -250, -110, -220, -110, -130); c.curve_to(-110, -40, -60, 0, -50, 0)
    c.line_to(50, 0); c.curve_to(60, 0, 110, -40, 110, -130); c.curve_to(110, -220, 40, -250, 40, -300); c.close_path(); c.clip()
    for k in range(3):
        c.save(); c.translate(0, -150); c.rotate(k * 2.1)
        c.move_to(0, 0); c.curve_to(30, -40, 20, -80, 0, -100); c.curve_to(-20, -80, -30, -40, 0, 0)
        c.set_source_rgb(*hx("#1f5fa8")[:3]); c.fill(); c.restore()
    c.rectangle(-120, -60, 240, 14); c.set_source_rgb(*hx("#c8312c")[:3]); c.fill()
    c.rectangle(-120, -250, 240, 10); c.set_source_rgb(*hx("#2aa39a")[:3]); c.fill()
    c.restore()


def vazo(c, t, u):
    """Köşedeki İznik vazosu: Burak çarpar, sallanır, düşüp kırılır."""
    x, y = 960, 1480
    c.rectangle(x - 80, y, 160, 260); dol(c, "#5a3a26", 4)                      # kaide
    c.rectangle(x - 96, y, 192, 20); dol(c, "#7a5232", 4)
    carp = DONUS + 0.3
    if t < carp + 0.5:
        sal = 0.0 if t < carp else 0.35 * math.sin((t - carp) * 22) * (1 + (t - carp) * 3)
        c.save(); c.translate(x, y); c.rotate(sal); vazo_govde(c); c.restore()
    elif t < carp + 0.85:
        q = ease(ramp(t, carp + 0.5, carp + 0.85))
        c.save(); c.translate(x - 160 * q, y + 330 * q * q); c.rotate(0.6 + 1.6 * q); vazo_govde(c); c.restore()
    else:
        ph = t - (carp + 0.85)                                                     # parçalar saçılır
        r = np.random.default_rng(11)
        for k in range(12):
            a = r.uniform(-3.0, -0.1); v = r.uniform(200, 700)
            px_ = x - 160 + v * math.cos(a) * min(ph, 0.4)
            py_ = y + 330 + min(0, v * math.sin(a) * min(ph, 0.4) + 1600 * min(ph, 0.4) ** 2)
            c.save(); c.translate(px_, min(py_, y + 330)); c.rotate(r.uniform(0, 6) + ph * 4)
            c.move_to(0, -26); c.line_to(22, 10); c.line_to(-18, 16); c.close_path()
            dol(c, "#f2f4f6" if k % 3 else "#1f5fa8", 3); c.restore()


def sahne_donus(c, t):
    """Koridor köşesi: kankalar sağdan kayarak girer, döner, kameraya doğru fırlar; yeniçeriler köşede çarpışır."""
    u = t - DONUS
    salon(c, t, ox=1040, z=1.12, fx_=540, fy_=1000)
    _kemer(c, 540, 380, ZEMIN + 10, 820); c.set_source_rgba(0.06, 0.04, 0.05, 0.85); c.fill()     # karşıdaki koridor ağzı
    vazo(c, t, u)
    w = u - 0.55                                                                    # yeniçeriler köşede birbirine çarpar
    if w > 0:
        for i in range(3):
            q = ease(ramp(w, 0.08 * i, 0.25 + 0.08 * i))
            x = 1150 - 480 * q + 40 * i
            c.save(); c.translate(x, 1420); c.rotate(math.radians(-25 * q + 10 * i))
            kisi(c, 0, -840 * 0.45, 0.45, NOBET[(i + 2) % 4], st("panik" if q > 0.9 else "kizgin", t, None, NOBET[(i + 2) % 4], bak=(-1, 0), oval=True,
                                                    bacak=("kos", t * 15 + i), eller={"sol": (-200, 100), "sag": (200, 80)}, el_sol="acik", el_sag="acik"), t)
            c.restore()
        if w > 0.3:
            for k in range(5):
                a = t * 6 + k * 1.25
                M.parilti(c, 700 + 90 * math.cos(a), 1000 + 30 * math.sin(a), 0.6, 0.9)
    for ad, faz, gec, dy in (("emre_s", 0.0, 0.0, 0), ("burak", 1.7, 0.12, 30)):
        v = u - gec
        if v < 0:
            continue
        kay = ease(ramp(v, 0.0, 0.26))                                             # sağdan kayarak gelir
        don = ease(ramp(v, 0.3, 0.45))                                             # döner
        gel = ease(ramp(v, 0.42, 0.85)) ** 1.6                                     # kameraya fırlar
        hedef = 600 if ad == "emre_s" else 760
        son_x = 270 if ad == "emre_s" else 820
        x = 920 - (920 - hedef) * kay
        x = x + (son_x - hedef) * ease(ramp(v, 0.3, 0.6))
        s_ = 0.62 + 1.3 * gel
        ayak = 1520 + dy + 520 * gel
        egim = -18 * (1 - don) if kay < 1 else -18 * (1 - don)
        yon = -1 if don < 0.5 else 0
        if gel < 0.98:
            kosan(c, x, ayak, s_ * (0.92 if ad == "burak" else 1.0), ad, t, faz, egim if yon else 8 * math.sin(t * 9),
                  "panik" if ad == "emre_s" else "endise", None, yon if yon else 1, 1.0)
        if 0.18 < v < 0.5:
            toz(c, x + 60, ayak, gec + DONUS + 0.18, t, 9, 1, 1.0)
            for k in range(3):                                                     # fren izi çizgileri
                c.move_to(x + 40, ayak - 10 + 12 * k); c.line_to(x + 260 * (1 - kay) + 120, ayak - 10 + 12 * k)
                c.set_source_rgba(0.2, 0.1, 0.08, 0.5); c.set_line_width(6); c.stroke()
    if u > 0.75:                                                                    # kameranın yanından geçiş: savrulma
        p = ramp(u, 0.75, 1.0)
        c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 0.35 * p); c.fill()
    vinyet(c, 0.45)


def sahne_tel(c, t):
    """Yeniçeri yerden aldığı telefona bakar; ekran yanar, bildirim çalar, irkilir."""
    u = t - TEL
    bg_ciz(c, 2, z=1.4, fy_=760, blur=6)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.04, 0.03, 0.08, 0.35); c.fill()
    isik = ease(ramp(u, 0.35, 0.45))
    irk = u >= 0.42
    d = st("panik" if irk else "saskin", t, None, "yeniceri", bak=(0.1, 0.8), oval=True,
           eller={"sol": (-60, 120), "sag": (60, 130)}, el_sol="acik", el_sag="acik",
           bas_dy=-30 * ease(ramp(u, 0.42, 0.5)) * (1 - ramp(u, 0.6, 0.9)))
    x, y, s_ = 540, 1500, 2.2
    sx_, sy_ = (_pop_olcek("yeniceri", t))
    kisi(c, x, y, s_, "yeniceri", d, t)
    if isik > 0:                                                                  # ekran ışığı yüze vurur
        g = cairo.RadialGradient(x, y + 120 * s_ - 140, 20, x, y - 160 * s_, 520)
        g.add_color_stop_rgba(0, 0.6, 0.85, 1, 0.45 * isik); g.add_color_stop_rgba(1, 0.6, 0.85, 1, 0)
        c.set_source(g); c.paint()
    titre = 10 * math.sin(t * 50) * ramp(u, 0.42, 0.5) * (1 - ramp(u, 0.5, 0.8))
    telefon_ciz(c, x + titre, y + 125 * s_ - 120, 2.0, 0.05, isik)
    if isik > 0.5:                                                                # bildirim balonu
        c.save(); c.translate(x + 230, y - 40 - 30 * ease(ramp(u, 0.4, 0.55)))
        yuv(c, -170, -48, 340, 96, 26); c.set_source_rgba(1, 1, 1, 0.95 * isik); c.fill()
        elips(c, -128, 0, 26, 26); c.set_source_rgba(*hx("#2fbf5a", isik)); c.fill()
        yazi(c, "1 yeni mesaj", 30, 12, 36, "#222222", 0, isik)
        c.restore()
    vinyet(c, 0.55)


def caydanlik(c, x, y, s, aci=0.0, ayna=False):
    """Demlik (porselen, kırmızı lale desenli). ayna: emzik sola bakar."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(-s if ayna else s, s)
    c.move_to(60, -20); c.curve_to(120, -30, 140, -80, 170, -100); c.line_to(178, -90); c.curve_to(150, -60, 130, 0, 70, 20)
    c.close_path(); dol(c, "#f6f3ee", 4)                                                # emzik
    elips(c, 0, 0, 92, 78); dol(c, "#f6f3ee", 5)
    for k in (-1, 1):
        c.move_to(k * 30, 30); c.curve_to(k * 30 - 14, 0, k * 30 + 14, -16, k * 30, -34); c.curve_to(k * 30 - 4, -10, k * 30 + 4, 10, k * 30, 30)
        c.set_source_rgb(*hx("#c8312c")[:3]); c.fill()
    c.rectangle(-60, -82, 120, 14); c.set_source_rgb(*hx("#e8b83a")[:3]); c.fill()
    elips(c, 0, -90, 46, 16); dol(c, "#f6f3ee", 4)
    elips(c, 0, -112, 12, 12); dol(c, "#e8b83a", 3)
    c.move_to(-80, -40); c.curve_to(-150, -40, -150, 40, -80, 40); c.set_source_rgb(0.12, 0.08, 0.06); c.set_line_width(18); c.stroke()
    c.move_to(-80, -40); c.curve_to(-150, -40, -150, 40, -80, 40); c.set_source_rgb(*hx("#f6f3ee")[:3]); c.set_line_width(11); c.stroke()
    c.restore()


def ince_belli(c, x, y, s, dolu):
    """İnce belli çay bardağı (y = taban)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-26, -110); c.curve_to(-26, -70, -12, -60, -14, -40); c.curve_to(-16, -20, -24, -8, -22, 0); c.line_to(22, 0)
    c.curve_to(24, -8, 16, -20, 14, -40); c.curve_to(12, -60, 26, -70, 26, -110); c.close_path()
    c.save(); c.clip()
    c.rectangle(-40, -110 * dolu, 80, 110 * dolu); c.set_source_rgba(*hx("#a8321c", 0.92)); c.fill()
    c.restore()
    c.move_to(-26, -110); c.curve_to(-26, -70, -12, -60, -14, -40); c.curve_to(-16, -20, -24, -8, -22, 0); c.line_to(22, 0)
    c.curve_to(24, -8, 16, -20, 14, -40); c.curve_to(12, -60, 26, -70, 26, -110)
    c.set_source_rgba(1, 1, 1, 0.75); c.set_line_width(4); c.stroke()
    elips(c, 0, 4, 44, 10); dol(c, "#d9c9a0", 3)                                          # tabak
    c.restore()


def buhar_girdap(c, x, y, t, guc=0.0, a=1.0):
    """Bardaktan yükselen buhar; guc arttıkça sarmal girdaba döner."""
    for i in range(10):
        ph = (t * 0.45 + i / 10) % 1
        r = 20 + 260 * ph * (1 + 3 * guc)
        ang = ph * 6 + t * (1 + 6 * guc) + i
        bx = x + (14 * math.sin(ph * 9 + i)) * (1 - guc) + guc * r * math.cos(ang)
        by = y - 300 * ph * (1 - guc) + guc * (r * math.sin(ang) * 0.6 - 300)
        elips(c, bx, by, 26 + 40 * ph + 60 * guc, 20 + 30 * ph + 40 * guc)
        c.set_source_rgba(1, 0.96, 0.9, a * 0.22 * math.sin(ph * math.pi) * (1 + guc)); c.fill()


def sahne_flash(c, t):
    """Dün gece: gizemli dede çay dolduruyor (sepya, gren). Sonda buhar girdaba dönüp başa bağlar."""
    u = t - FLASH
    gir = ease(ramp(t, GIRDAP, BEYAZ))
    c.save()
    zoom(c, 1.0 + 0.06 * u + 1.2 * gir, 600, 1300)
    c.translate(540, 1200); c.rotate(gir * 2.2); c.translate(-540, -1200)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hx("#120c14")[:3]); g.add_color_stop_rgb(1, *hx("#2a1a12")[:3])
    c.set_source(g); c.paint()
    for yy in range(0, 1400, 140):                                         # ahşap duvar tahtaları
        c.rectangle(0, yy, W, 136); c.set_source_rgba(0.32, 0.2, 0.12, 0.6); c.fill()
    _kemer(c, 820, 260, 760, 420); c.set_source_rgb(*hx("#0a1030")[:3]); c.fill()      # pencere: dolunay
    elips(c, 850, 520, 60, 60); c.set_source_rgba(1, 0.97, 0.85, 0.95); c.fill()
    lx, ly = 250, 640
    tit = 0.85 + 0.15 * math.sin(t * 17) * math.sin(t * 9)
    g2 = cairo.RadialGradient(lx, ly, 10, lx, ly, 900)                    # gaz lambası ışığı
    g2.add_color_stop_rgba(0, 1, 0.7, 0.35, 0.55 * tit); g2.add_color_stop_rgba(1, 1, 0.5, 0.2, 0)
    c.set_source(g2); c.paint()
    elips(c, lx, ly, 30, 46); c.set_source_rgba(1, 0.85, 0.5, 0.9 * tit); c.fill()
    dx, dy, ds = 560, 1080, 1.3                                           # dede
    c.move_to(dx - 190 * ds, dy + 60 * ds); c.curve_to(dx - 200 * ds, dy - 300 * ds, dx - 130 * ds, dy - 360 * ds, dx, dy - 370 * ds)
    c.curve_to(dx + 130 * ds, dy - 360 * ds, dx + 200 * ds, dy - 300 * ds, dx + 190 * ds, dy + 60 * ds); c.close_path()
    dol(c, "#1c1410")                                                     # kapüşonlu pelerin (arkadan)
    dok = ease(ramp(u, 0.2, 0.6)) * (1 - ease(ramp(t, GIRDAP - 0.2, GIRDAP + 0.2)))
    d = st("gulumse_kapali" if t >= GOZ else "sakin", t, None, "dede", bak=(0.1, 0.6), bob=2 * math.sin(t * 1.5),
           eller={"sol": (-60, 230), "sag": (200, 60 - 160 * dok)}, el_sag="yumruk")
    kisi(c, dx, dy, ds, "dede", d, t)
    c.move_to(dx - 150 * ds, dy - 250 * ds); c.curve_to(dx - 110 * ds, dy - 330 * ds, dx + 110 * ds, dy - 330 * ds, dx + 150 * ds, dy - 250 * ds)
    c.set_source_rgb(*hx("#1c1410")[:3]); c.set_line_width(34 * ds); c.stroke()            # kapüşon kenarı
    hx_, hy_ = dx + 200 * ds, dy + (60 - 160 * dok) * ds - 30                              # demlik elde
    caydanlik(c, hx_ + 40, hy_ - 40, 0.9, -0.75 * dok, ayna=True)
    ic = ease(ramp(u, 0.85, 1.1)) * (1 - ease(ramp(u, 1.35, 1.55)))       # kankalar dedenin çayını içiyor
    sars_ = t >= GOZ
    for ad, x, ifd, yon in (("emre_s", 150, "gulumse", 1), ("burak", 940, "gulumse", -1)):
        hxl, hyl = 150 - 110 * ic, 260 - 330 * ic
        el = {"sol": (-128, 380), "sag": (yon * hxl, hyl)} if yon > 0 else {"sol": (yon * hxl, hyl), "sag": (128, 380)}
        d = st("saskin" if sars_ else ifd, t, None, ad, bak=(-0.7 * yon * 0 + 0.6 * yon, 0.1), oval=sars_, kirp=0.2 < ic,
               eller=el, el_sag="yumruk", el_sol="yumruk", bas_aci=(-10 * yon * ic) + (7 * math.sin(t * 11) if sars_ else 0))
        kisi(c, x, 1180, 1.0, ad, d, t)
        gx, gy = x + yon * hxl, 1180 + hyl - 10
        c.save(); c.translate(gx, gy); c.rotate(-yon * 1.1 * ic)
        ince_belli(c, 0, 0, 1.15, 0.8 * (1 - ic * 0.9))
        c.restore()
    c.rectangle(0, 1420, W, 520); dol(c, "#4a2e1c")                       # masa
    for k in range(6):
        c.move_to(0, 1450 + k * 70); c.line_to(W, 1440 + k * 72); c.set_source_rgba(0.2, 0.12, 0.06, 0.5); c.set_line_width(3); c.stroke()
    elips(c, 600, 1440, 300, 46); dol(c, "#b8862e", 4)                    # bakır tepsi
    dolu = ease(ramp(u, 0.6, 1.8))
    ince_belli(c, 470, 1440, 1.4, 0.85)
    ince_belli(c, 730, 1440, 1.4, 0.15 + 0.7 * dolu)
    if 0.55 < u and dok > 0.3:                                            # çay akışı
        ac_ = -0.75 * dok
        lx_, ly_ = -0.9 * 174, -0.9 * 95
        sx_ = hx_ + 40 + lx_ * math.cos(ac_) - ly_ * math.sin(ac_)
        sy_ = hy_ - 40 + lx_ * math.sin(ac_) + ly_ * math.cos(ac_)
        c.move_to(sx_, sy_); c.curve_to(sx_ - 20, sy_ + 40, 730, sy_ + 120, 730, 1300)
        c.set_source_rgba(*hx("#a8321c", 0.9)); c.set_line_width(9); c.set_line_cap(1); c.stroke()
    buhar_girdap(c, 470, 1290, t, 0, 1.0)
    buhar_girdap(c, 730, 1290, t + 0.5, gir, 1.0)
    if t >= GOZ:                                                          # gözlerde parıltı
        p = ease(ramp(t, GOZ, GOZ + 0.2)) * (1 - ramp(t, GOZ + 0.6, GOZ + 0.9))
        for ex in (-42, 42):
            M.parilti(c, dx + ex * ds, dy - 160 * ds, 0.9 * p, p)
    c.restore()
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.35, 0.2, 0.05, 0.12); c.fill()
    vinyet(c, 0.75)
    a = 1 - ramp(u, 1.2, 1.5)
    if a > 0:                                                             # "DÜN GECE..." daktilo
        metin = "DÜN GECE..."
        n = int(len(metin) * min(1, u / 0.5))
        yazi(c, metin[:n], 540, 470, 84, "#ffe9b0", 10, a)
    b = ease(ramp(t, BEYAZ - 0.35, BEYAZ))
    if b > 0:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, b); c.fill()


def gren(s, guc=14):
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    n = np.random.default_rng().integers(-guc, guc, (H // 2, W // 2, 1), dtype=np.int16)
    n = np.repeat(np.repeat(n, 2, 0), 2, 1)
    a[..., :3] = np.clip(a[..., :3].astype(np.int16) + n, 0, 255).astype(np.uint8)
    s.mark_dirty()


def c_sahne(c, t):
    ad = cekim(t)
    if ad == "UYANIS":
        sahne_uyanis(c, t)
    elif ad == "IKILI":
        sahne_ikili(c, t)
    elif ad == "YENICERI":
        sahne_yeniceri(c, t)
    elif ad == "EMRE":
        sahne_emre(c, t)
    elif ad == "FIGURAN":
        sahne_figuran(c, t)
    elif ad == "FACEPALM":
        sahne_facepalm(c, t)
    elif ad == "SEYIR":
        sahne_seyir(c, t)
    elif ad == "TUTUN":
        sahne_tutun(c, t)
    elif ad == "YAN":
        sahne_yan(c, t)
    elif ad == "DONUS":
        sahne_donus(c, t)
    elif ad == "KOSU":
        sahne_kosu(c, t)
    elif ad == "TEL":
        sahne_tel(c, t)
    else:
        sahne_flash(c, t)


# ---------------------------------------------------------------- GÖZDEN ÇEKİM (POV) + Leonardo arka planları
LEO = os.path.join(HERE, "..", "leonardo")


@functools.lru_cache(None)
def bg(n, blur=0):
    from PIL import Image, ImageFilter
    im = Image.open(os.path.join(LEO, "bg%02d.jpg" % n)).convert("RGB")
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    a = np.array(im)
    bgra = np.dstack([a[..., 2], a[..., 1], a[..., 0], np.full(a.shape[:2], 255, np.uint8)]).copy()
    return cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, W, H)


def bg_ciz(c, n, z=1.0, fx_=540, fy_=960, dx=0.0, dy=0.0, aci=0.0, blur=0, clip_y=None):
    c.save()
    if clip_y is not None:
        c.rectangle(-500, clip_y, W + 1000, H + 1000); c.clip()
    c.translate(fx_ + dx, fy_ + dy); c.rotate(aci); c.scale(z, z); c.translate(-fx_, -fy_)
    c.set_source_surface(bg(n, blur), 0, 0)
    c.get_source().set_extend(cairo.EXTEND_PAD)
    c.paint()
    c.restore()


def isik(c, a=1.0, sicak=True):
    """Karakterleri arka planla kaynaştıran ışık: sıcak ton + kenar karartma."""
    c.rectangle(0, 0, W, H)
    c.set_source_rgba(1.0, 0.55, 0.25, 0.10 * a) if sicak else c.set_source_rgba(0.3, 0.4, 0.8, 0.10 * a)
    c.fill()
    vinyet(c, 0.6 * a)



def _ten_tonu(ten, f):
    r, g, b = hx(ten)[:3]
    if f >= 1:
        return (min(1, r + (1 - r) * (f - 1)), min(1, g + (1 - g) * (f - 1)), min(1, b + (1 - b) * (f - 1)))
    return (r * f, g * f, b * f)


def parmak(c, x0, y0, L, w, aci, ten, s=1.0, egik=0.0):
    """Taban (x0, y0)'dan aci yönünde uzanan parmak: incelen boğumlar, eklem çizgileri, tırnak."""
    c.save(); c.translate(x0, y0); c.rotate(aci); c.scale(s, s)
    w2 = w * 0.86
    c.new_path()
    c.move_to(-w / 2, 0); c.line_to(-w2 / 2, -L + w2 / 2)
    c.arc(0, -L + w2 / 2, w2 / 2, math.pi, 2 * math.pi)
    c.line_to(w / 2, 0); c.close_path()
    g = cairo.LinearGradient(-w / 2, 0, w / 2, 0)
    g.add_color_stop_rgb(0, *_ten_tonu(ten, 0.86)); g.add_color_stop_rgb(0.45, *_ten_tonu(ten, 1.06))
    g.add_color_stop_rgb(1, *_ten_tonu(ten, 0.8))
    c.set_source(g); c.fill_preserve()
    c.set_source_rgb(*_ten_tonu(ten, 0.55)); c.set_line_width(3.2); c.stroke()
    for q in (0.38, 0.7):                                                     # eklem kırışıkları
        yy = -L * q
        c.new_path(); c.move_to(-w * 0.28, yy); c.curve_to(-w * 0.1, yy - 4, w * 0.1, yy - 4, w * 0.28, yy)
        c.set_source_rgba(*_ten_tonu(ten, 0.62), 0.75); c.set_line_width(2.2); c.stroke()
    tw, th = w2 * 0.62, w2 * 0.72                                             # tırnak
    yuv(c, -tw / 2, -L + w2 * 0.2, tw, th, tw * 0.45)
    c.set_source_rgb(*_ten_tonu(ten, 1.32)); c.fill_preserve()
    c.set_source_rgba(*_ten_tonu(ten, 0.7), 0.8); c.set_line_width(1.6); c.stroke()
    c.new_path(); c.move_to(-tw * 0.32, -L + w2 * 0.3); c.line_to(-tw * 0.1, -L + w2 * 0.3)
    c.set_source_rgba(1, 1, 1, 0.55); c.set_line_width(2); c.stroke()
    c.restore()


def el_gercek(c, el, sag, ten, s=1.0):
    """Gerçekçi el (yerel koordinat: parmaklar -y yönünde). el: 'acik' ya da 'yumruk'."""
    yon = 1 if sag else -1                                                    # başparmak tarafı
    koyu_ = _ten_tonu(ten, 0.55)
    c.save(); c.scale(s, s)
    if el == "acik":
        boy = [100, 114, 106, 84]                                             # işaret, orta, yüzük, serçe
        xs = [26, 2, -22, -46]
        for i in range(4):
            parmak(c, yon * xs[i] * 1.0, -52, boy[i], 31 - 2 * i, yon * math.radians(4 - 4 * i), ten)
        c.new_path()                                                          # avuç / el sırtı
        c.move_to(-62, -58); c.curve_to(-30, -70, 30, -70, 62, -58)
        c.curve_to(70, -10, 64, 40, 50, 62); c.curve_to(20, 76, -20, 76, -50, 62)
        c.curve_to(-66, 40, -70, -10, -62, -58); c.close_path()
        g = cairo.RadialGradient(0, -10, 10, 0, -10, 90)
        g.add_color_stop_rgb(0, *_ten_tonu(ten, 1.08)); g.add_color_stop_rgb(1, *_ten_tonu(ten, 0.82))
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(*koyu_); c.set_line_width(3.5); c.stroke()
        for i in range(3):                                                    # parmak araları / tendonlar
            xx = yon * (14 - 24 * i)
            c.new_path(); c.move_to(xx, -50); c.curve_to(xx * 0.9, -20, xx * 0.7, 10, xx * 0.5, 30)
            c.set_source_rgba(*_ten_tonu(ten, 0.7), 0.35); c.set_line_width(2.5); c.stroke()
        parmak(c, yon * 56, 10, 78, 34, yon * math.radians(52), ten)          # başparmak
    else:
        c.new_path()                                                          # yumruk: el sırtı
        c.move_to(-60, -62); c.curve_to(-20, -76, 20, -76, 60, -62)
        c.curve_to(70, -20, 66, 30, 50, 56); c.curve_to(20, 70, -20, 70, -52, 56)
        c.curve_to(-68, 30, -70, -20, -60, -62); c.close_path()
        g = cairo.RadialGradient(0, -20, 10, 0, -20, 90)
        g.add_color_stop_rgb(0, *_ten_tonu(ten, 1.08)); g.add_color_stop_rgb(1, *_ten_tonu(ten, 0.8))
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(*koyu_); c.set_line_width(3.5); c.stroke()
        for i in range(4):                                                    # kıvrık parmaklar: boğum sırası
            xx = yon * (39 - 26 * i)
            yuv(c, xx - 15, -112 + 4 * abs(i - 1.5), 30, 56, 14)
            g = cairo.LinearGradient(0, -112, 0, -56)
            g.add_color_stop_rgb(0, *_ten_tonu(ten, 1.04)); g.add_color_stop_rgb(1, *_ten_tonu(ten, 0.8))
            c.set_source(g); c.fill_preserve(); c.set_source_rgb(*koyu_); c.set_line_width(3); c.stroke()
            elips(c, xx, -96 + 4 * abs(i - 1.5), 9, 6); c.set_source_rgba(1, 1, 1, 0.3); c.fill()   # boğum parlaması
            c.new_path(); c.move_to(xx - 9, -74); c.curve_to(xx - 3, -70, xx + 3, -70, xx + 9, -74)
            c.set_source_rgba(*_ten_tonu(ten, 0.6), 0.8); c.set_line_width(2); c.stroke()
        parmak(c, yon * 60, 20, 66, 34, yon * math.radians(-12), ten)         # başparmak yanda, yukarı
    c.restore()


_KOL0 = M._kol


def _kol_gercek(c, K, sx, sy, hxp, hyp, yon, el="acik"):
    """Motorun kolu + yuvarlak el yerine: kol ağzı ve parmaklı gerçekçi el."""
    ex, ey, hx_, hy_ = M._ik(sx, sy, hxp, hyp, yon)
    if hyp < sy:                                                       # kol yukarıdaysa dirsek dışa baksın (kollar çaprazlanmasın)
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
    c.move_to(hx_ - 14 * ux, hy_ - 14 * uy); c.line_to(hx_ - 2 * ux, hy_ - 2 * uy)       # kol ağzı
    c.set_source_rgb(*_ten_tonu(K["ust"], 0.72)); c.set_line_width(54); c.stroke()
    c.save(); c.translate(hx_ + 10 * ux, hy_ + 10 * uy); c.rotate(a + math.pi / 2)
    el_gercek(c, "acik" if el == "acik" else "yumruk", yon < 0, K["ten"], 0.36)
    c.restore()
    return hx_, hy_


M._kol = _kol_gercek

def pov_el(c, x, y, sag=True, el="yumruk", aci=None, s=1.0):
    """Emre'nin kadraja giren kolu ve eli (lacivert eşofman, beyaz şerit)."""
    K = M.KARAKTER["emre_s"]
    ox, oy = (W + 260, H + 360) if sag else (-260, H + 360)
    if aci is None:
        aci = math.atan2(y - oy, x - ox)
    c.save(); c.set_line_cap(1)
    c.move_to(ox, oy); c.line_to(x - 60 * s * math.cos(aci), y - 60 * s * math.sin(aci))
    c.set_source_rgb(0.08, 0.06, 0.06); c.set_line_width(190 * s); c.stroke()
    c.move_to(ox, oy); c.line_to(x - 60 * s * math.cos(aci), y - 60 * s * math.sin(aci))
    c.set_source_rgba(*hx(K["ust"])); c.set_line_width(176 * s); c.stroke()
    nx, ny = -math.sin(aci), math.cos(aci)
    for k in (-1, 1):                                                         # beyaz şeritler
        o = k * 58 * s * (1 if sag else -1)
        c.move_to(ox + nx * o, oy + ny * o); c.line_to(x - 70 * s * math.cos(aci) + nx * o, y - 70 * s * math.sin(aci) + ny * o)
        c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(10 * s); c.stroke()
    c.translate(x, y); c.rotate(aci + math.pi / 2)
    el_gercek(c, "acik" if el == "acik" else "yumruk", sag, K["ten"], s)
    c.restore()


def kamera_kos(c, t, guc=1.0):
    """Koşan göz: zıplama + yalpalama."""
    f = t * 13
    c.translate(540, 960); c.rotate(math.radians(2.2 * guc * math.sin(f * 0.5)))
    c.translate(-540 + 14 * guc * math.sin(f * 0.5), -960 - 26 * guc * abs(math.sin(f)))


def sahne_pov(c, t):  # noqa: F811
    """Gözler açılır: tepesine eğilmiş dev yeniçeri, mızrağın ucu kameraya dayanmış."""
    u = t - POV_AC
    bg_ciz(c, 1, z=1.15 + 0.05 * u, fx_=540, fy_=700, aci=math.radians(-6 + 3 * math.sin(t * 1.3)))
    egil = ease(ramp(u, 0.0, 1.0))
    d = ofke(st("kizgin", t, None, "yeniceri", bak=(0, 1), bas_aci=-8 * egil, bas_dy=20 * egil), 0.8)
    d["eller"] = {"sol": (-128, 380), "sag": (60, 120)}
    kisi(c, 540, 1180 + 60 * egil, 2.5 + 0.3 * egil, "yeniceri", d, t)
    isik(c, 1.2)
    c.save(); c.translate(600, 1520); c.scale(3.2, 3.2)
    mizrak(c, 120, 140, -10, -10, 0)
    c.restore()
    M.parilti(c, 470, 1360, 2.2, 0.6 + 0.4 * math.sin(t * 7))


def sahne_dogrul(c, t):
    """Doğrulurken etrafa bakış: yeniçeri halkası, yanında horlayan Burak; elleri yere dayalı."""
    u = t - DAVUL
    kalk = ease(ramp(u, 0.0, 0.5))
    bak_ = math.sin(u * 2.4)
    c.save()
    c.translate(540, 960); c.rotate(math.radians(-10 * (1 - kalk) + 3 * bak_)); c.translate(-540, -960)
    c.translate(-60 * bak_, 260 * (1 - kalk))
    bg_ciz(c, 2, z=1.08, fy_=1100)
    for gx, ad, s_ in ((210, NOBET[0], 0.85), (540, NOBET[1], 0.75), (880, NOBET[2], 0.85)):
        d = ofke(st("kizgin", t, None, ad, bak=(0, 0.6)), 0.6)
        d["eller"] = {"sol": (-128, 380), "sag": (130, 210)}; d["bacak"] = ("dur", 0)
        kisi(c, gx, 900, s_, ad, d, t)
        mizrak(c, gx + 110 * s_ - 40, 900 + 210 * s_ - 300, gx + 110 * s_ + 90, 900 + 210 * s_ + 260, 0)
    uyku = st("bos", t, None, "burak", kirp=True, bob=0, agiz=0.5 + 0.25 * math.sin(t * 3), oval=True,
              eller={"sol": (-200, 330), "sag": (160, 380)}, el_sol="acik", el_sag="acik")
    c.save(); c.translate(860, 1620); c.rotate(math.pi / 2 - 0.25)
    kisi(c, 0, 0, 0.9, "burak", dict(uyku, bacak=("yat", 1)), t)
    c.restore()
    zzz(c, 900, 1440, t, 1.0)
    c.restore()
    isik(c, 1.0)
    pov_el(c, 230 - 30 * kalk, 1820 - 60 * kalk, sag=False, el="acik", aci=math.radians(-80))
    pov_el(c, 830 + 20 * kalk, 1840 - 40 * kalk, sag=True, el="acik", aci=math.radians(-100))


def sahne_burak2(c, t):
    """Burak doğrulmuş, esneyip geriniyor; arkada nöbetçiler. Emre'nin eli onu dürtüyor."""
    u = t - BASLA["B01"]
    bg_ciz(c, 2, z=1.1 + 0.015 * u, fy_=1000, dx=-20 * math.sin(u * 0.6))
    for gx, ad in ((180, NOBET[1]), (900, NOBET[0])):
        d = ofke(st("kizgin", t, None, ad, bak=(0.3 if gx < 540 else -0.3, 0.3)), 0.5)
        d["eller"] = {"sol": (-128, 380), "sag": (140, 200)}
        kisi(c, gx, 820, 0.7, ad, d, t)
        mizrak(c, gx + 140 * 0.7, 820 + 560, gx + 140 * 0.7, 820 - 560, 0)
    ger = ease(ramp(u, 0.15, 0.5)) * (1 - ease(ramp(u, 1.1, 1.5)))
    kisi(c, 560, 1180 - 30 * ger, 1.45, "burak", burak_st(t), t)
    isik(c, 0.9)
    durt = ease(ramp(u, 1.5, 1.8)) * (1 - ease(ramp(u, 2.6, 2.9)))
    salla = 18 * math.sin(u * 22) * durt
    if durt > 0.01:
        pov_el(c, 200 + 160 * durt + salla, 1950 - 420 * durt, sag=False, el="acik")


def sahne_yeniceri2(c, t):
    """Alttan: dev yeniçeri tepeden kameraya bağırıyor; yanlarda nöbetçiler."""
    u = t - YENI
    v = t - BASLA["Y01"]
    if 0.95 <= v < 2.05:                                              # geniş: mızrak kankalara doğrulur
        w = v - 0.95
        c.save()
        sars(c, t, BASLA["Y01"] + 0.95, 0.25, 8)
        uzay(c, 1.02 + 0.03 * w, 540, 1200)
        bg_ciz(c, 2)
        for gx, ad in ((150, NOBET[2]), (930, NOBET[3])):
            d = ofke(st("kizgin", t, None, ad, bak=(0.4 if gx < 540 else -0.4, 0.2)), 0.6)
            d["eller"] = {"sol": (-128, 380), "sag": (140, 200)}
            s_ = ayakta(c, gx, 1380, ad, d, t)
            mizrak(c, gx + 140 * s_, 1370, gx + 140 * s_, 1380 - 1550 * s_, 0)
        de = st("panik", t, None, "emre_s", bak=(0.7, -0.3), oval=True, agiz=0.5,
                eller={"sol": (-150, 120), "sag": (150, 120)}, el_sol="acik", el_sag="acik")
        ayakta(c, 230, 1820, "emre_s", de, t)
        db = st("saskin", t, None, "burak", bak=(0.7, -0.3), oval=True, agiz=0.4)
        ayakta(c, 420, 1830, "burak", db, t)
        dy = ofke(st("kizgin", t, _k(t, "Y"), "yeniceri", bak=(-0.7, 0.3), bas_aci=-6,
                     eller={"sol": (-200, 120), "sag": (-60, 140)}), 0.8)
        s_ = ayakta(c, 820, 1800, "yeniceri", dy, t)
        it = ease(ramp(w, 0.0, 0.3))
        mizrak(c, 860, 1800 - 700 * s_, 640 - 90 * it, 1800 - 760 * s_, 0.6 * it)
        c.restore()
        isik(c, 1.0)
        return
    if v >= 2.05:                                                     # sert yakın: "sarayına nasıl girdiniz?!"
        w = v - 2.05
        c.save()
        sars(c, t, BASLA["Y01"] + 2.05, 0.35, 18)
        bg_ciz(c, 2, z=1.7, fy_=650, blur=9)
        dy = ofke(st("kizgin", t, _k(t, "Y"), "yeniceri", bak=(0, 0), bas_aci=3 * math.sin(w * 9)), 1.0)
        kisi(c, 540, 1720 - 30 * ease(ramp(w, 0, 0.25)), 3.0 + 0.2 * ease(ramp(w, 0, 0.6)), "yeniceri", dy, t)
        c.restore()
        isik(c, 1.0)
        vinyet(c, 0.45, (0.25, 0, 0))
        return
    tilt = 1 - ease(ramp(u, 0.0, 0.9))
    c.save(); c.translate(0, 600 * tilt)
    bg_ciz(c, 1, z=1.2, fx_=540, fy_=600)
    for gx, ad in ((90, NOBET[2]), (990, NOBET[3])):
        d = ofke(st("kizgin", t, None, ad, bak=(0.6 if gx < 540 else -0.6, 1)), 0.6)
        kisi(c, gx, 900, 1.2, ad, d, t)
    x, y, s = 540, 1050, 1.6
    mizrak(c, x + 150 * s, y + 900, x + 150 * s, y - 760 * s, ease(ramp(u, 0.1, 0.25)) * (1 - ramp(u, 0.5, 0.9)))
    kisi(c, x, y, s, "yeniceri", yeniceri_st(t), t)
    c.restore()
    isik(c, 1.1)


def sahne_telefon(c, t):
    """Emre telefonuna bakıyor: çekmiyor, tarih geri sayıyor; yanında Burak bakıyor."""
    u = t - BASLA["E02"]
    bg_ciz(c, 2, z=1.15, fy_=1000, blur=10)
    db = st("saskin", t, None, "burak", bak=(-0.7, 0.8), oval=True, bas_aci=10)
    kisi(c, 930, 1250, 1.5, "burak", db, t)
    isik(c, 0.9)
    tit = 5 * math.sin(t * 40) * ramp(u, 1.2, 1.4)
    px, py = 520 + tit, 1100 - 40 * ease(ramp(u, 0, 0.3))
    pov_el(c, px - 170, py + 420, sag=False, el="yumruk", aci=math.radians(-70))
    pov_el(c, px + 170, py + 440, sag=True, el="yumruk", aci=math.radians(-110))
    c.save(); c.translate(px, py)
    yuv(c, -250, -460, 500, 920, 60); dol(c, "#111216", 8)                    # telefon
    yuv(c, -222, -430, 444, 860, 40)
    g = cairo.LinearGradient(0, -430, 0, 430)
    g.add_color_stop_rgb(0, 0.12, 0.2, 0.4); g.add_color_stop_rgb(1, 0.05, 0.08, 0.18)
    c.set_source(g); c.fill()
    yazi(c, "SERVİS YOK", 0, -330, 40, "#ff5a5a", 0)
    for k in range(4):                                                        # sinyal çubukları (boş)
        c.rectangle(-60 + k * 34, -260 - 18 * k, 22, 18 + 18 * k); c.set_source_rgba(1, 1, 1, 0.18); c.fill()
    ws = kelimeler("E02")
    w = [x for x in ws if x[1].startswith("1520")][0]
    a_, b_ = BASLA["E02"] + w[2] - 0.6, BASLA["E02"] + w[3]
    q = ease(ramp(t, a_, b_))
    yil = int(round(2026 - 506 * q))
    sc = 1.0 + 0.35 * max(0, 1 - (t - b_) / 0.2) if t >= b_ else 1.0
    yazi(c, "BUGÜN", 0, -60, 46, "#c8d4ff", 0)
    c.save(); c.translate(0, 80); c.scale(sc, sc)
    yazi(c, str(yil), 0, 0, 150, "#ffe14a" if t < b_ else "#ff4a4a", 8)
    c.restore()
    c.restore()


def sahne_figuran2(c, t):
    """Burak yeniçeriye 'figüranız' diyor; 'Dizi çekiliyor'da Emre elini yüzüne kapatır (kadrajı eli kapatır)."""
    u = t - BASLA["B02"]
    bg_ciz(c, 2, z=1.12, fy_=1000, dx=10 * u)
    d = ofke(st("kizgin", t, None, "yeniceri", bak=(0.7, 0.1)), 0.5 + 0.4 * ramp(u, 1, 3))
    d["eller"] = {"sol": (-128, 380), "sag": (150, 250)}
    kisi(c, 270, 1150, 1.3, "yeniceri", d, t)
    mizrak(c, 270 + 150 * 1.3, 1150 + 800, 270 + 150 * 1.3, 1150 - 700, 0)
    kisi(c, 780, 1200, 1.3, "burak", dict(burak_st(t), bacak=("dur", 0)), t)
    isik(c, 0.9)
    p = ease(ramp(t, FACE0, FACE0 + 0.15)) * (1 - ease(ramp(t, FACE1 + 0.5, FACE1 + 0.75)))
    if p > 0.01:                                                              # Emre'nin eli yüzünü (kamerayı) kapatır
        c.save(); c.translate(540, 1000 + 1100 * (1 - p)); c.rotate(-0.12)
        c.scale(3.6, 3.6)
        K = M.KARAKTER["emre_s"]
        for k in range(4):
            fx_ = -66 + k * 44
            yuv(c, fx_ - 17, -230, 34, 170, 17); dol(c, K["ten"], 2)
        yuv(c, -90, -90, 180, 200, 60); dol(c, K["ten"], 2)
        yuv(c, 80, -60, 40, 120, 20); dol(c, K["ten"], 2)
        c.rectangle(-90, 100, 180, 400); dol(c, K["ust"], 2)
        c.restore()
        c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 0.15 * p); c.fill()


def sahne_seyir2(c, t):
    """Flaştan kendine gelen yeniçeri: gözlerini kırpıştırır, sonra öfkeyle kaşları çatılır."""
    u = t - SEYIR
    c.save()
    sars(c, t, SEYIR + 0.25, 0.3, 8)
    bg_ciz(c, 2, z=1.6, fy_=700, blur=8)
    kirpis = u < 0.3 and int(u * 14) % 2 == 0
    of = ease(ramp(u, 0.2, 0.45))
    d = ofke(st("kizgin", t, None, "yeniceri", bak=(0, 0), kirp=kirpis, bas_aci=4 * math.sin(u * 30) * (1 - of)), 0.4 + 0.6 * of)
    kisi(c, 540, 1500 - 20 * of, 2.6 + 0.15 * of, "yeniceri", d, t)
    c.restore()
    isik(c, 1.0)
    vinyet(c, 0.4 * of, (0.25, 0, 0))


def sahne_tutun2(c, t):
    u = t - BASLA["Y02"]
    c.save()
    sars(c, t, BASLA["Y02"], 0.6, 22)
    bg_ciz(c, 2, z=1.2, fy_=800)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.25, 0, 0, 0.25); c.fill()
    muhafizlar(c, t, BASLA["Y02"])
    kalk = ease(ramp(u, 0, 0.2))
    mizrak(c, 540 + 330, 1700 - 260 * kalk, 540 + 330 + 60 * kalk, 300 - 300 * kalk, 0)
    kisi(c, 540, 1420, 2.2, "yeniceri", yeniceri_st(t), t)
    c.restore()
    isik(c, 1.0)
    vinyet(c, 0.5, (0.2, 0, 0))


def _burak_yan(c, t, x=930, y=1250, s=1.35):
    f = t * 13 + 1.9
    kol = math.sin(f)
    d = st("endise", t, _k(t, "B"), "burak", bak=(-0.6, 0), oval=True, bob=-30 * abs(math.sin(f)),
           eller={"sol": (-170 - 20 * kol, 260 - 90 * kol), "sag": (170 - 20 * kol, 260 + 90 * kol)},
           el_sol="yumruk", el_sag="yumruk", bas_aci=-5)
    kisi(c, x, y, s, "burak", d, t)
    for j in range(2):
        ph = (t * 2.2 + j / 2) % 1
        M.ter(c, x - 160 - 80 * ph, y - 320 + 120 * ph, 1.1, 0)



def takilma(t):
    """Halıya takılma eğrisi (0..1..0): telefonun düştüğü an."""
    return math.sin(math.pi * ramp(t, TELDUS - 0.12, TELDUS + 0.32)) if TELDUS - 0.12 <= t <= TELDUS + 0.32 else 0.0


def ayaklar(c, t):
    """Kamera her adımda inerken Emre'nin spor ayakkabıları ekranın altında görünür."""
    f = t * 13
    a = math.sin(f)
    for yan, g in ((-1, max(0.0, a)), (1, max(0.0, -a))):
        g = ramp(g, 0.35, 1.0)
        if g <= 0.01:
            continue
        x = 540 + yan * 150
        y = H + 170 - 470 * g
        c.save(); c.translate(x, y); c.rotate(yan * math.radians(6))
        yuv(c, -96, -200, 192, 380, 92); dol(c, "#9aa1a8", 5)               # taban (kenarda görünür)
        yuv(c, -84, -190, 168, 350, 82)                                     # ayakkabı üstü
        g_ = cairo.LinearGradient(-84, 0, 84, 0)
        g_.add_color_stop_rgb(0, 0.82, 0.83, 0.85); g_.add_color_stop_rgb(0.45, 0.98, 0.98, 0.97); g_.add_color_stop_rgb(1, 0.8, 0.81, 0.83)
        c.set_source(g_); c.fill_preserve(); c.set_source_rgb(0.25, 0.26, 0.3); c.set_line_width(4); c.stroke()
        c.move_to(-70, -120); c.curve_to(-40, -200, 40, -200, 70, -120)    # burun dikişi
        c.set_source_rgba(0.5, 0.52, 0.56, 0.8); c.set_line_width(4); c.stroke()
        yuv(c, -40, -110, 80, 200, 30); c.set_source_rgb(0.9, 0.9, 0.9); c.fill()   # dil
        for k in range(5):                                                  # bağcıklar
            yy = -95 + 34 * k
            c.move_to(-46, yy); c.line_to(46, yy + 14); c.move_to(-46, yy + 14); c.line_to(46, yy)
            c.set_source_rgb(0.32, 0.34, 0.4); c.set_line_width(6); c.stroke()
        c.move_to(-84, 40); c.curve_to(-40, 10, 20, 60, 84, 20); c.set_source_rgb(0.85, 0.18, 0.2); c.set_line_width(12); c.stroke()
        elips(c, 0, 150, 70, 30); c.set_source_rgb(0.15, 0.15, 0.18); c.fill()   # bilek ağzı
        c.rectangle(-92, 150, 184, 420); dol(c, "#24365e", 5)               # eşofman paçası
        for k in (-1, 1):
            c.move_to(k * 62, 160); c.line_to(k * 62, 570); c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(9); c.stroke()
        c.restore()


def kenar_bulanik(s, guc=1.0):
    """Koşu hızı: ekranın kenarları bulanık, orta net."""
    import cv2
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    kucuk = cv2.resize(a, (W // 4, H // 4))
    kucuk = cv2.GaussianBlur(kucuk, (0, 0), 6 * guc)
    b = cv2.resize(kucuk, (W, H))
    m = _KENAR_MASKE()
    a[:] = (a * (1 - m) + b * m).astype(np.uint8)
    s.mark_dirty()


@functools.lru_cache(None)
def _KENAR_MASKE():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dy = (yy - 900) / 960
    dy = np.where(dy > 0, dy * 0.45, dy)                                       # alt kenar (ayaklar, eller) daha net
    r = np.sqrt(((xx - 540) / 540) ** 2 + dy ** 2)
    return np.clip((r - 0.55) / 0.5, 0, 1)[..., None] ** 1.5 * 0.95

def _kos_kollar(c, t, dus=None):
    f = t * 13
    a = math.sin(f)
    ayaklar(c, t)
    pov_el(c, 250 + 40 * a, 1700 - 230 * max(0, a), sag=False, el="yumruk")
    if dus is None:
        pov_el(c, 830 - 40 * a, 1700 - 230 * max(0, -a), sag=True, el="yumruk")
    else:
        pov_el(c, 830 - 40 * a, 1700 - 230 * max(0, -a), sag=True, el="acik")
        if dus < 0.6:                                                         # telefon elden uçar
            telefon_ciz(c, 820 + 120 * dus, 1500 + 900 * dus * dus - 300 * dus, 2.4, dus * 12, 0.7)


def sahne_kos2(c, t):
    """Koridorda koşu: kamera zıplıyor, kollar pompalıyor, yanında Burak."""
    u = t - KOS
    c.save()
    kamera_kos(c, t)
    bg_ciz(c, 3, z=1.1 + 0.25 * ((u * 0.35) % 1), fy_=760)
    _burak_yan(c, t)
    c.restore()
    for i in range(14):                                                       # kenar hız çizgileri
        a = i / 14 * 2 * math.pi
        r0 = 650 + 180 * ((t * 7 + i * 0.37) % 1)
        c.move_to(540 + r0 * math.cos(a), 760 + r0 * math.sin(a)); c.line_to(540 + (r0 + 320) * math.cos(a), 760 + (r0 + 320) * math.sin(a))
        c.set_source_rgba(1, 1, 1, 0.3); c.set_line_width(8); c.set_line_cap(1); c.stroke()
    isik(c, 1.0)
    _kos_kollar(c, t, (t - TELDUS) if TELDUS <= t < TELDUS + 1.2 else None)


def sahne_kose2(c, t):
    """Köşede vazo: Burak çarpar, vazo devrilir; kamera sola savrulur."""
    u = t - DONUS
    don = ease(ramp(u, 0.65, 1.0))
    c.save()
    kamera_kos(c, t)
    c.translate(-700 * don, 0); c.rotate(math.radians(-6 * don))
    bg_ciz(c, 4, z=1.15 + 0.2 * u, fx_=540, fy_=900)
    vx, vy = 300, 1180                                                         # bizim vazo, görseldekinin üstüne
    carp = DONUS + 0.3
    c.save(); c.translate(vx, vy)
    if t < carp:
        vazo_govde(c)
    elif t < carp + 0.45:
        c.rotate(0.4 * math.sin((t - carp) * 22) * (1 + (t - carp) * 3)); vazo_govde(c)
    else:
        q = ease(ramp(t, carp + 0.45, carp + 0.7))
        c.translate(-40 * q, 260 * q * q); c.rotate(0.6 + 1.4 * q); vazo_govde(c)
    c.restore()
    _burak_yan(c, t, x=650 - 200 * ease(ramp(u, 0, 0.3)), y=1250, s=1.25)
    c.restore()
    isik(c, 1.0)
    _kos_kollar(c, t)
    fl = 1 - ease(ramp(u, 0.0, 0.3))                                         # kapıdan ışığa dalış
    if fl > 0:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.93, 0.78, 0.55 * fl); c.fill()


def sahne_geri(c, t):
    """Omzunun üstünden geriye bakış: yeniçeriler koridordan üstüne koşuyor."""
    u = t - ONDEN
    c.save()
    kamera_kos(c, t, 1.3)
    c.translate(540, 960); c.rotate(math.radians(-5)); c.translate(-540, -960)
    bg_ciz(c, 3, z=1.15, fy_=760, blur=2)
    for i, (x, s_, y0) in enumerate(((300, 0.6, 760), (760, 0.6, 770), (540, 0.75, 820), (180, 0.9, 900), (900, 0.95, 920))):
        yak = 1 + 0.25 * u
        yy = y0 + 28 * abs(math.sin(t * 13 + i))
        ad = NOBET[i % 4] if i != 2 else "yeniceri"
        kisi(c, 540 + (x - 540) * yak, yy, s_ * yak, ad, st("kizgin", t, None, ad, bak=(0, 0), bacak=("kos", t * 15 + i), agiz=0.6, oval=True,
                                                           eller={"sol": (-170, 120), "sag": (150, 230)}, el_sol="acik"), t)
    c.restore()
    isik(c, 1.1)
    vinyet(c, 0.4, (0.25, 0, 0))
    pov_el(c, 200, 1640 + 40 * math.sin(t * 13), sag=False, el="yumruk")


def sahne_cay(c, t):
    """Dün gece: dedenin çay ocağı. Dede karşıda çay döker, Burak yanda; Emre çay bardağını kameraya kaldırır."""
    u = t - FLASH
    gir = ease(ramp(t, GIRDAP, BEYAZ))
    c.save()
    zoom(c, 1.0 + 0.04 * u + 1.1 * gir, 540, 1300)
    c.translate(540, 1300); c.rotate(gir * 2.2); c.translate(-540, -1300)
    bg_ciz(c, 5, z=1.0, fy_=960)
    dx, dy, ds = 540, 1080, 1.15
    c.move_to(dx - 190 * ds, dy + 60 * ds); c.curve_to(dx - 200 * ds, dy - 300 * ds, dx - 130 * ds, dy - 360 * ds, dx, dy - 370 * ds)
    c.curve_to(dx + 130 * ds, dy - 360 * ds, dx + 200 * ds, dy - 300 * ds, dx + 190 * ds, dy + 60 * ds); c.close_path()
    dol(c, "#1c1410")
    dok = ease(ramp(u, 0.15, 0.45)) * (1 - ease(ramp(u, 1.0, 1.3)))
    d = st("gulumse_kapali" if t >= GOZ else "sakin", t, None, "dede", bak=(0, 0.4), bob=2 * math.sin(t * 1.5),
           eller={"sol": (-60, 230), "sag": (200, 60 - 160 * dok)}, el_sag="yumruk")
    kisi(c, dx, dy, ds, "dede", d, t)
    c.move_to(dx - 150 * ds, dy - 250 * ds); c.curve_to(dx - 110 * ds, dy - 330 * ds, dx + 110 * ds, dy - 330 * ds, dx + 150 * ds, dy - 250 * ds)
    c.set_source_rgb(*hx("#1c1410")[:3]); c.set_line_width(34 * ds); c.stroke()
    hx_, hy_ = dx + 200 * ds, dy + (60 - 160 * dok) * ds - 30
    caydanlik(c, hx_ + 40, hy_ - 40, 0.9, -0.75 * dok, ayna=True)
    db = st("gulumse" if t < GOZ else "saskin", t, None, "burak", bak=(-0.6, 0.2), oval=t >= GOZ,
            bas_aci=(7 * math.sin(t * 11) if t >= GOZ else 0))
    kisi(c, 930, 1250, 1.1, "burak", db, t)
    bg_ciz(c, 5, z=1.0, fy_=960, clip_y=1440)                               # masa önde kalsın
    if 0.35 < u < 1.05:                                                       # çay akışı (ortadaki bardağa)
        ac_ = -0.75 * dok
        lx_, ly_ = -0.9 * 174, -0.9 * 95
        sx_ = hx_ + 40 + lx_ * math.cos(ac_) - ly_ * math.sin(ac_)
        sy_ = hy_ - 40 + lx_ * math.sin(ac_) + ly_ * math.cos(ac_)
        c.move_to(sx_, sy_); c.curve_to(sx_ - 20, sy_ + 40, 560, sy_ + 120, 560, 1470)
        c.set_source_rgba(*hx("#a8321c", 0.9)); c.set_line_width(9); c.set_line_cap(1); c.stroke()
    buhar_girdap(c, 560, 1380, t + 0.5, gir, 1.0)
    if t >= GOZ:
        pq = ease(ramp(t, GOZ, GOZ + 0.2)) * (1 - ramp(t, GOZ + 0.6, GOZ + 0.9))
        for ex in (-42, 42):
            M.parilti(c, dx + ex * ds, dy - 160 * ds, 0.9 * pq, pq)
    c.restore()
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.35, 0.2, 0.05, 0.12); c.fill()
    vinyet(c, 0.7)
    kald = ease(ramp(u, 0.9, 1.25)) * (1 - ease(ramp(t, GIRDAP - 0.1, GIRDAP + 0.2)))  # Emre bardağı kameraya kaldırır
    if kald > 0.01:
        gx, gy = 600, 1950 - 650 * kald
        pov_el(c, gx + 40, gy + 120, sag=True, el="yumruk", aci=math.radians(-100))
        c.save(); c.translate(gx, gy); c.rotate(-0.45 * ease(ramp(u, 1.2, 1.5)))
        c.save(); c.translate(0, -10); c.scale(1, 0.0001 + 1); ince_belli(c, 0, 0, 2.6, 0.85 * (1 - 0.8 * ramp(u, 1.25, 1.6))); c.restore()
        c.restore()
    a = 1 - ramp(u, 1.2, 1.5)
    if a > 0:
        metin = "DÜN GECE..."
        n = int(len(metin) * min(1, u / 0.5))
        yazi(c, metin[:n], 540, 470, 84, "#ffe9b0", 10, a)
    b = ease(ramp(t, BEYAZ - 0.35, BEYAZ))
    if b > 0:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, b); c.fill()


# ---- derinlik: karakterleri zemine bastır (göz hizası ufuk çizgisi)
UFUK = {2: 950, 3: 970, 4: 900, 6: 1160, 7: 1110}


def ayakta(c, x, yf, ad, d, t, n=2, golge_a=0.45):
    """Ayakları zeminde (yf) duran tam boy karakter; ölçek derinlikten gelir."""
    s_ = max(0.08, (yf - UFUK[n]) / 1045)
    d = dict(d); d.setdefault("bacak", ("dur", 0))
    golge(c, x, yf + 6 * s_, 190 * s_, golge_a)
    kisi(c, x, yf - 850 * s_, s_, ad, d, t)
    return s_


def uzay(c, z=1.0, fx_=540, fy_=960, dx=0.0, dy=0.0, aci=0.0):
    c.translate(fx_ + dx, fy_ + dy); c.rotate(aci); c.scale(z, z); c.translate(-fx_, -fy_)


# ---- koridorda sürekli ileri koşu: çapraz geçişli sonsuz yakınlaşma + yanımızdan geçen lambalar/sütunlar
KVP = (540, 975)


def koridor_ileri(c, t, hiz=1.0, blur=0):
    P = 0.55 / hiz
    ph = (t / P) % 1.0
    r, Z0 = 1.3, 1.3
    for z, a in ((Z0 * r ** (ph - 1), 1.0), (Z0 * r ** ph, 1 - ph)):
        c.save(); c.push_group()
        uzay(c, z, KVP[0], KVP[1])
        c.set_source_surface(bg(3, blur), 0, 0); c.get_source().set_extend(cairo.EXTEND_PAD); c.paint()
        c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()


def gecen_katman(c, t, hiz=1.0, zmax=99.0):
    """Kameranın yanından akan duvar lambaları, sütunlar ve zemin çizgileri (derinliğe göre)."""
    N = 6.0
    la = max(0.0, min(1.0, (zmax - 3.7) / 1.3))   # son duvar ekranı kaplayınca yan duvar lambaları görünmez
    for i in range(6):
        z = ((i - t * 3.2 * hiz) % N) + 0.35
        if z > zmax - 0.05:                                                    # son duvarın arkasında kalanı çizme
            continue
        k = 1 / z
        for yan in (-1, 1):
            x = KVP[0] + yan * 520 * k
            y = KVP[1] - 240 * k
            if la > 0.01 and -300 < x < W + 300:                              # duvar lambası
                c.push_group()
                g = cairo.RadialGradient(x, y, 0, x, y, 260 * k)
                g.add_color_stop_rgba(0, 1, 0.8, 0.45, min(0.75, 0.9 * k)); g.add_color_stop_rgba(1, 1, 0.6, 0.3, 0)
                c.set_source(g); c.arc(x, y, 260 * k, 0, 2 * math.pi); c.fill()
                c.rectangle(x - 10 * k, y, 20 * k, 70 * k); c.set_source_rgba(0.25, 0.15, 0.08, 0.9); c.fill()
                elips(c, x, y - 8 * k, 22 * k, 30 * k); c.set_source_rgba(1, 0.95, 0.75, min(1, 1.2 * k)); c.fill()
                c.pop_group_to_source(); c.paint_with_alpha(la)
            if z < 1.6:                                                        # yakın geçen sütun (bulanık şerit)
                xs = KVP[0] + yan * 760 * k
                w_ = 160 * k
                g = cairo.LinearGradient(xs - w_, 0, xs + w_, 0)
                g.add_color_stop_rgba(0, 0.15, 0.08, 0.06, 0); g.add_color_stop_rgba(0.5, 0.22, 0.12, 0.08, min(0.85, 0.7 * k))
                g.add_color_stop_rgba(1, 0.15, 0.08, 0.06, 0)
                c.rectangle(xs - w_, 0, 2 * w_, H); c.set_source(g); c.fill()
        yz = KVP[1] + 950 * k                                                   # zemin derzi
        if yz < H + 50:
            c.move_to(KVP[0] - 900 * k, yz); c.line_to(KVP[0] + 900 * k, yz)
            c.set_source_rgba(0.1, 0.08, 0.08, min(0.5, 0.35 * k)); c.set_line_width(max(1, 8 * k)); c.stroke()
    for j in range(18):                                                        # uçuşan toz
        a = j * 2.39996
        z = ((j * 0.37 - t * 2.5 * hiz) % 3.0) + 0.2
        if z > zmax:
            continue
        x = KVP[0] + 380 * math.cos(a) / z; y = KVP[1] + 300 * math.sin(a) / z
        elips(c, x, y, 3 / z, 3 / z); c.set_source_rgba(1, 0.9, 0.7, min(0.7, 0.4 / z)); c.fill()


@functools.lru_cache(None)
def son_duvar():
    """Son duvarın tekrar eden çini hücresi (288 x 288)."""
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 288, 288)
    c = cairo.Context(s_)
    _cini(c, 0, 0, 288, 288, 72)
    c.rectangle(0, 0, 288, 288); c.set_source_rgba(0.12, 0.16, 0.38, 0.55); c.fill()
    return s_


def kapi_ciz(c, p, ac=0.0):
    """Koridorun sonundaki kapı: koştukça büyür (p: 0 -> 1); ac: kanatlar içeri açılır (0 -> 1)."""
    Zd = 8 / (1 + 3.6 * p)
    k = 1 / Zd
    w = 640 * k; h = w * 2.15
    xb, yb = KVP[0], KVP[1] + 945 * k
    YW = 2.13 * 945 * k                                                        # koridorun o derinlikteki yarı genişliği (görselden ölçüldü)
    yk = yb - 3.1 * 945 * k                                                    # kemerin başladığı yükseklik
    def kesit():                                                               # koridorun o derinlikteki kesiti (sivri kemerli)
        c.move_to(xb - YW, yb); c.line_to(xb - YW, yk)
        c.curve_to(xb - YW, yk - 0.75 * YW, xb - 0.35 * YW, yk - 1.05 * YW, xb, yk - 1.15 * YW)
        c.curve_to(xb + 0.35 * YW, yk - 1.05 * YW, xb + YW, yk - 0.75 * YW, xb + YW, yk)
        c.line_to(xb + YW, yb); c.close_path()
    c.save()                                                                   # koridoru duvardan duvara kapatan son duvar
    kesit(); c.clip()
    c.translate(xb - YW, yb); c.scale(k, k)
    pat = cairo.SurfacePattern(son_duvar()); pat.set_extend(cairo.EXTEND_REPEAT)
    c.set_source(pat); c.paint()
    c.restore()
    lh = 420 * k                                                               # alt lambri + altın silme
    c.rectangle(xb - YW, yb - lh, 2 * YW, lh); c.set_source_rgb(0.42, 0.14, 0.12); c.fill()
    for q in range(-8, 9):
        c.rectangle(xb + q * 150 * k + 14 * k, yb - lh + 30 * k, 120 * k, lh - 60 * k); c.set_source_rgba(0.2, 0.3, 0.2, 0.55); c.fill()
    c.rectangle(xb - YW, yb - lh - 28 * k, 2 * YW, 28 * k); c.set_source_rgb(0.75, 0.55, 0.25); c.fill()
    g = cairo.LinearGradient(xb - YW, 0, xb + YW, 0)                           # köşeler gölgede
    g.add_color_stop_rgba(0, 0, 0, 0, 0.55); g.add_color_stop_rgba(0.2, 0, 0, 0, 0)
    g.add_color_stop_rgba(0.8, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    kesit(); c.set_source(g); c.fill()
    kesit(); c.set_source_rgba(0.1, 0.05, 0.04, 0.9); c.set_line_width(max(2, 30 * k)); c.stroke()
    c.rectangle(xb - YW, yb - 4 * k, 2 * YW, 36 * k); c.set_source_rgba(0, 0, 0, 0.4); c.fill()      # zemin birleşim gölgesi
    pw = w * 1.75; ph = h * 1.25                                               # alacalı kemerli portal
    c.save()
    c.move_to(xb - pw / 2, yb); c.line_to(xb - pw / 2, yb - ph + pw / 2)
    c.arc(xb, yb - ph + pw / 2, pw / 2, math.pi, 0); c.line_to(xb + pw / 2, yb); c.close_path()
    c.set_source_rgb(0.12, 0.07, 0.06); c.fill()
    n = 13
    for i in range(n):                                                         # kemer taşları
        a0 = math.pi + i * math.pi / n; a1 = a0 + math.pi / n
        r0, r1 = pw / 2, pw / 2 * 0.8
        cx_, cy_ = xb, yb - ph + pw / 2
        c.move_to(cx_ + r0 * math.cos(a0), cy_ + r0 * math.sin(a0)); c.arc(cx_, cy_, r0, a0, a1)
        c.line_to(cx_ + r1 * math.cos(a1), cy_ + r1 * math.sin(a1)); c.arc_negative(cx_, cy_, r1, a1, a0); c.close_path()
        c.set_source_rgb(*((0.62, 0.1, 0.12) if i % 2 else (0.93, 0.86, 0.74))); c.fill()
    g = cairo.RadialGradient(xb, yb - h / 2, 0, xb, yb - h / 2, h)              # kapı aralığından sızan ışık
    g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.55); g.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
    c.set_source(g); c.arc(xb, yb - h / 2, h, 0, 2 * math.pi); c.fill()
    if ac > 0.001:
        c.save()                                                               # kapı aralığı: arkadaki aydınlık salon
        c.new_path(); c.move_to(xb - w / 2, yb); c.line_to(xb - w / 2, yb - h + w / 2)
        c.arc(xb, yb - h + w / 2, w / 2, math.pi, 2 * math.pi); c.line_to(xb + w / 2, yb); c.close_path()
        c.clip()
        c.save(); c.translate(xb, yb - h * 0.45); c.scale(w / W * 1.6, w / W * 1.6); c.translate(-540, -900)
        c.set_source_surface(bg(4, 4), 0, 0); c.paint()
        c.restore()
        g = cairo.RadialGradient(xb, yb - h * 0.5, 0, xb, yb - h * 0.5, h)
        g.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.55 * ac); g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0.15 * ac)
        c.set_source(g); c.paint()
        for yan in (-1, 1):                                                    # içeri dönen kanatlar (perspektif)
            hx_ = xb + yan * w / 2
            fx = hx_ - yan * (w / 2) * (1 - 0.88 * ac)
            dk = 0.1 * h * ac
            c.new_path(); c.move_to(hx_, yb); c.line_to(hx_, yb - h * 0.95)
            c.line_to(fx, yb - h * 0.95 + dk); c.line_to(fx, yb - dk * 0.6); c.close_path()
            c.set_source_rgb(0.33 - 0.12 * ac, 0.18 - 0.07 * ac, 0.09 - 0.04 * ac); c.fill_preserve()
            c.set_source_rgb(0.12, 0.06, 0.03); c.set_line_width(max(2, 0.03 * w)); c.stroke()
            for r_ in range(5):
                xx = hx_ + (fx - hx_) * 0.55
                elips(c, xx, yb - h * (0.15 + 0.15 * r_), 0.02 * w * (1 - 0.6 * ac), 0.022 * w)
                c.set_source_rgb(0.85, 0.66, 0.25); c.fill()
        c.restore()
        golge(c, xb, yb + 4, pw * 0.7, 0.35)
        c.restore()
        return
    c.new_path()                                                               # çift kanat ahşap kapı
    c.move_to(xb - w / 2, yb); c.line_to(xb - w / 2, yb - h + w / 2)
    c.arc(xb, yb - h + w / 2, w / 2, math.pi, 2 * math.pi); c.line_to(xb + w / 2, yb); c.close_path()
    c.set_source_rgb(0.33, 0.18, 0.09); c.fill_preserve()
    c.set_source_rgb(0.12, 0.06, 0.03); c.set_line_width(max(2, 0.03 * w)); c.stroke()
    for yan in (-1, 1):
        for r_ in range(5):                                                    # pirinç çiviler
            for q in range(2):
                elips(c, xb + yan * (0.13 + 0.22 * q) * w, yb - h * (0.15 + 0.15 * r_), 0.022 * w, 0.022 * w)
                c.set_source_rgb(0.85, 0.66, 0.25); c.fill()
    c.move_to(xb, yb - h); c.line_to(xb, yb)
    c.set_source_rgba(1, 0.9, 0.6, 0.9); c.set_line_width(max(2, 0.03 * w)); c.stroke()      # aralıktan ışık çizgisi
    for yan in (-1, 1):
        elips(c, xb + yan * 0.08 * w, yb - h * 0.45, 0.035 * w, 0.035 * w); c.set_source_rgb(0.9, 0.7, 0.3); c.fill()
    golge(c, xb, yb + 4, pw * 0.7, 0.35)
    c.restore()


def sahne_kos2(c, t):  # noqa: F811
    """Koridorda ileri koşu: sonsuz yakınlaşma, yanımızdan akan lambalar, pompalayan kollar, yanda Burak."""
    if t >= DONUS:
        return sahne_avlu(c, t)
    c.save()
    kamera_kos(c, t)
    tk = takilma(t)
    if tk > 0:
        c.translate(540, 960); c.rotate(math.radians(10 * tk)); c.translate(-540, -960 + 110 * tk)
    koridor_ileri(c, t)
    t0, t1 = KOS, DONUS
    pk = ease(ramp(t, t0, t1 + 0.4)) * 0.85 + 0.15 * ramp(t, t0, t1) + 0.75 * ease(ramp(t, KAPI_AC - 0.55, KAPI_AC + 0.1))
    ac = ease(ramp(t, KAPI_AC, KAPI_AC + 0.22))
    if t > KAPI_AC + 0.22:                                                     # kanatlar duvara çarpıp geri seker
        v = t - KAPI_AC - 0.22
        ac = 1 - 0.22 * abs(math.sin(v * 18)) * math.exp(-v * 9)
    kapi_ciz(c, pk, ac)
    if t > KAPI_AC + 0.2:                                                      # çarpmadan kalkan toz
        v = t - KAPI_AC - 0.2
        for j in range(14):
            yan = -1 if j % 2 else 1
            ang = j * 0.9
            x = 540 + yan * (330 + 260 * v * (0.6 + 0.4 * math.sin(ang)))
            y = 1150 - 500 * (j / 14) - 120 * v
            r = 40 + 160 * v
            g = cairo.RadialGradient(x, y, 0, x, y, r)
            g.add_color_stop_rgba(0, 0.92, 0.85, 0.72, 0.35 * math.exp(-v * 3)); g.add_color_stop_rgba(1, 0.9, 0.82, 0.7, 0)
            c.set_source(g); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
    gecen_katman(c, t, zmax=8 / (1 + 3.6 * pk))
    _burak_yan(c, t)
    c.restore()
    isik(c, 1.0)
    it = ramp(t, KAPI_AC - 0.3, KAPI_AC) * (1 - ramp(t, KAPI_AC + 0.15, KAPI_AC + 0.35))
    if it > 0.01:                                                              # iki elle kapıyı it
        sars(c, t, KAPI_AC, 0.2, 14)
        pov_el(c, 330 + 60 * it, 1900 - 620 * it, sag=False, el="acik", s=1.1)
        pov_el(c, 750 - 60 * it, 1900 - 620 * it, sag=True, el="acik", s=1.1)
    else:
        _kos_kollar(c, t, (t - TELDUS) if TELDUS <= t < TELDUS + 1.2 else None)
    if t >= KAPI_AC:                                                           # aralıktan taşan ışık
        q = ramp(t, KAPI_AC, DONUS)
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.93, 0.78, 0.55 * q * q); c.fill()


MVP = (540, 1110)   # mutfak kaçış noktası
AVP = (540, 1160)   # avlu yolunun kaçış noktası (Babüsselam kapısı)


def sahne_avlu(c, t):
    """Kapıdan güneşli avluya fırlama: servilerin arasından Babüsselam kapısına koşu."""
    t0 = BASLA["B03"] - 0.15
    u = t - t0
    p = ramp(t, t0, FLASH)
    c.save()
    kamera_kos(c, t)
    uzay(c, 1.05 + 0.55 * ease(p), AVP[0], AVP[1])
    bg_ciz(c, 6)
    c.restore()
    for j in range(10):                                                        # yerde yanımızdan akan taş derzleri / gölge
        z = ((j * 0.31 - t * 2.6) % 3.0) + 0.25
        k = 1 / z
        yz = AVP[1] + 760 * k
        if yz < H + 60:
            c.move_to(AVP[0] - 900 * k, yz); c.line_to(AVP[0] + 900 * k, yz)
            c.set_source_rgba(0.25, 0.2, 0.15, min(0.35, 0.25 * k)); c.set_line_width(max(1, 6 * k)); c.stroke()
    g = cairo.RadialGradient(860, 120, 0, 860, 120, 700)                       # güneş parlaması
    g.add_color_stop_rgba(0, 1, 0.95, 0.75, 0.55); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
    c.set_source(g); c.paint()
    c.save(); kamera_kos(c, t); _burak_yan(c, t); c.restore()
    fl = 1 - ease(ramp(u, 0.0, 0.35))                                          # kapı açılır: beyaz ışık patlaması
    if fl > 0:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.97, 0.88, fl); c.fill()
    _kos_kollar(c, t, None)


def sahne_geri(c, t):  # noqa: F811
    """Omzunun üstünden geriye: yeniçeriler saray mutfağından, kazanların arasından kovalıyor."""
    u = t - ONDEN
    c.save()
    kamera_kos(c, t, 1.3)
    uzay(c, 1.08, MVP[0], MVP[1], aci=math.radians(-4))
    bg_ciz(c, 7, blur=1)
    sira = []
    for i, (xw, z0) in enumerate(((-0.3, 3.0), (0.3, 2.8), (0.0, 2.4), (-0.45, 2.0), (0.45, 1.9))):
        z = z0 - 0.8 * u
        sira.append((z, i, xw))
    for z, i, xw in sorted(sira, reverse=True):
        k = 1 / max(z, 0.6)
        yf = MVP[1] + 760 * k
        x = MVP[0] + xw * 620 * k
        ad = NOBET[i % 4] if i != 2 else "yeniceri"
        uzan = ease(ramp(u, 0.3, 0.9)) if i == 2 else 0.0                       # en öndeki: "Durun!" diye el uzatır
        d = st("kizgin", t, None, ad, bak=(0, 0), agiz=0.6 + 0.3 * uzan, oval=True, bacak=("kos", t * 15 + i),
               eller={"sol": (-170, 120), "sag": (150 - 60 * uzan, 230 - 420 * uzan)}, el_sol="acik", el_sag="acik",
               bob=-24 * abs(math.sin(t * 13 + i)))
        ayakta(c, x, yf, ad, d, t, n=7)
    for j in range(6):                                                         # kazan buharı
        x = 140 + j * 170; y = 1000 - ((t * 120 + j * 90) % 500)
        g = cairo.RadialGradient(x, y, 0, x, y, 160)
        g.add_color_stop_rgba(0, 1, 0.95, 0.9, 0.18); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(g); c.arc(x, y, 160, 0, 2 * math.pi); c.fill()
    c.restore()
    isik(c, 1.1)
    vinyet(c, 0.4, (0.25, 0, 0))
    pov_el(c, 200, 1640 + 40 * math.sin(t * 13), sag=False, el="yumruk")


def _sahne_geri_koridor(c, t):  # noqa: F811
    """Omzunun üstünden geriye: yeniçeriler koridorda tam boy, gittikçe yaklaşarak kovalıyor."""
    u = t - ONDEN
    c.save()
    kamera_kos(c, t, 1.3)
    uzay(c, 1.1, KVP[0], KVP[1], aci=math.radians(-4))
    bg_ciz(c, 3, blur=2)
    sira = []
    for i, (xw, z0) in enumerate(((-0.45, 3.2), (0.4, 3.0), (0.0, 2.6), (-0.6, 2.2), (0.55, 2.0))):
        z = z0 - 0.9 * u
        sira.append((z, i, xw))
    for z, i, xw in sorted(sira, reverse=True):
        k = 1 / max(z, 0.6)
        yf = KVP[1] + 900 * k
        x = KVP[0] + xw * 700 * k
        ad = NOBET[i % 4] if i != 2 else "yeniceri"
        d = st("kizgin", t, None, ad, bak=(0, 0), agiz=0.6, oval=True, bacak=("kos", t * 15 + i),
               eller={"sol": (-170, 120), "sag": (150, 230)}, el_sol="acik", bob=-24 * abs(math.sin(t * 13 + i)))
        ayakta(c, x, yf, ad, d, t, n=3)
    c.restore()
    isik(c, 1.1)
    vinyet(c, 0.4, (0.25, 0, 0))
    pov_el(c, 200, 1640 + 40 * math.sin(t * 13), sag=False, el="yumruk")


def sahne_dogrul(c, t):  # noqa: F811
    """Doğrulurken etrafa bakış: tam boy yeniçeri halkası, yanında horlayan Burak; elleri yere dayalı."""
    u = t - DAVUL
    kalk = ease(ramp(u, 0.0, 0.5))
    bak_ = math.sin(u * 2.4)
    c.save()
    uzay(c, 1.08, 540, 1100, dx=-60 * bak_, dy=260 * (1 - kalk), aci=math.radians(-10 * (1 - kalk) + 3 * bak_))
    bg_ciz(c, 2)
    for gx, yf, ad in ((220, 1470, NOBET[0]), (540, 1400, NOBET[1]), (860, 1470, NOBET[2])):
        d = ofke(st("kizgin", t, None, ad, bak=(0, 0.6)), 0.6)
        d["eller"] = {"sol": (-128, 380), "sag": (140, 200)}
        s_ = ayakta(c, gx, yf, ad, d, t)
        ny = yf - 850 * s_
        mizrak(c, gx + 140 * s_, yf - 10, gx + 140 * s_, ny - 700 * s_, 0)
    uyku = st("bos", t, None, "burak", kirp=True, bob=0, agiz=0.5 + 0.25 * math.sin(t * 3), oval=True,
              eller={"sol": (-200, 330), "sag": (160, 380)}, el_sol="acik", el_sag="acik")
    golge(c, 700, 1790, 420, 0.5)
    c.save(); c.translate(900, 1700); c.rotate(math.pi / 2 - 0.12)
    kisi(c, 0, 0, 0.85, "burak", dict(uyku, bacak=("yat", 1)), t)
    c.restore()
    zzz(c, 940, 1520, t, 1.0)
    c.restore()
    isik(c, 1.0)
    pov_el(c, 230 - 30 * kalk, 1820 - 60 * kalk, sag=False, el="acik", aci=math.radians(-80))
    pov_el(c, 830 + 20 * kalk, 1840 - 40 * kalk, sag=True, el="acik", aci=math.radians(-100))


def sahne_burak2(c, t):  # noqa: F811
    """Burak doğrulmuş, esneyip geriniyor; arkada tam boy nöbetçiler. Emre'nin eli onu dürtüyor."""
    u = t - BASLA["B01"]
    c.save()
    uzay(c, 1.06 + 0.012 * u, 540, 1000, dx=-20 * math.sin(u * 0.6))
    bg_ciz(c, 2)
    for gx, yf, ad in ((170, 1420, NOBET[1]), (910, 1420, NOBET[0])):
        d = ofke(st("kizgin", t, None, ad, bak=(0.3 if gx < 540 else -0.3, 0.3)), 0.5)
        d["eller"] = {"sol": (-128, 380), "sag": (140, 200)}
        s_ = ayakta(c, gx, yf, ad, d, t)
        mizrak(c, gx + 140 * s_, yf - 10, gx + 140 * s_, yf - 850 * s_ - 700 * s_, 0)
    c.restore()
    if u >= 2.5:                                                      # yakın: Burak rahat, arkasında yeniçeri eğilip dik dik bakıyor
        v = u - 2.5
        bg_ciz(c, 2, z=1.55, fy_=760, blur=7)
        eg = ease(ramp(v, 0.3, 1.1))
        dn = ofke(st("kizgin", t, None, NOBET[0], bak=(-0.5, 0.2), bas_aci=-10 * eg), 0.6 + 0.3 * eg)
        kisi(c, 940 - 50 * eg, 1400, 1.7, NOBET[0], dn, t)
        db = st("gulumse", t, _k(t, "B"), "burak", bak=(-0.3, 0), bas_aci=-4,
                eller={"sol": (-128, 380), "sag": (128, 380)})
        kisi(c, 420, 1520, 2.0, "burak", db, t)
        isik(c, 0.9)
        return
    ger = ease(ramp(u, 0.15, 0.5)) * (1 - ease(ramp(u, 1.1, 1.5)))
    kisi(c, 560, 1180 - 30 * ger, 1.45, "burak", burak_st(t), t)
    isik(c, 0.9)
    durt = ease(ramp(u, 1.5, 1.8)) * (1 - ease(ramp(u, 2.6, 2.9)))
    salla = 18 * math.sin(u * 22) * durt
    if durt > 0.01:
        pov_el(c, 200 + 160 * durt + salla, 1950 - 420 * durt, sag=False, el="acik")


def sahne_figuran2(c, t):  # noqa: F811
    """Geniş: Burak yeniçerinin yanına yürüyüp el sallıyor, ikisi tam boy; 'Dizi'de Emre'nin avucu ekranı kapatır."""
    u = t - BASLA["B02"]
    c.save()
    uzay(c, 1.04, 540, 1100, dx=8 * u)
    bg_ciz(c, 2)
    d = ofke(st("kizgin", t, None, "yeniceri", bak=(0.7, 0.1)), 0.5 + 0.4 * ramp(u, 1, 3))
    d["eller"] = {"sol": (-128, 380), "sag": (150, 250)}
    s_ = ayakta(c, 330, 1740, "yeniceri", d, t)
    mizrak(c, 330 + 150 * s_, 1730, 330 + 150 * s_, 1740 - 850 * s_ - 750 * s_, 0)
    yur = ease(ramp(u, 0.0, 0.6))
    bx = 1060 - 300 * yur
    db = burak_st(t)
    db["bacak"] = ("kos", u * 12) if yur < 1 else ("dur", 0)
    if t >= SELFIE:                                                            # flaş: yeniçeri gözünü sımsıkı kapar, geri sıçrar
        d["kirp"] = True
    sb = ayakta(c, bx, 1760, "burak", db, t)
    if BASLA["B04"] <= t < SELFIE + 0.35:                                      # selfie telefonu Burak'ın kaldırdığı elde
        e = db["eller"]["sol"]; ny = 1760 - 850 * sb
        px, py = bx + e[0] * sb, ny + e[1] * sb - 40 * sb
        fl = ramp(t, SELFIE - 0.5, SELFIE) * (1 - ramp(t, SELFIE + 0.05, SELFIE + 0.3))
        telefon_ciz(c, px, py, 1.9 * sb / 0.775, -0.25, 0.3 + 0.7 * fl)
        if t >= SELFIE - 0.5:
            r = 60 + 900 * ramp(t, SELFIE, SELFIE + 0.12)
            g = cairo.RadialGradient(px, py, 0, px, py, r)
            g.add_color_stop_rgba(0, 1, 1, 1, 0.95 * max(fl, 0.4)); g.add_color_stop_rgba(1, 1, 1, 1, 0)
            c.set_source(g); c.arc(px, py, r, 0, 2 * math.pi); c.fill()
    c.restore()
    isik(c, 0.9)
    fl2 = ramp(t, SELFIE, SELFIE + 0.03) * (1 - ease(ramp(t, SELFIE + 0.05, SELFIE + 0.35)))
    if fl2 > 0:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, fl2); c.fill()
    p = 0.0   # ekranı kapatan avuç kaldırıldı
    if p > 0.01:
        c.save(); c.translate(540, 1000 + 1100 * (1 - p)); c.rotate(-0.12)
        c.scale(3.6, 3.6)
        K = M.KARAKTER["emre_s"]
        for k in range(4):
            fx_ = -66 + k * 44
            yuv(c, fx_ - 17, -230, 34, 170, 17); dol(c, K["ten"], 2)
        yuv(c, -90, -90, 180, 200, 60); dol(c, K["ten"], 2)
        yuv(c, 80, -60, 40, 120, 20); dol(c, K["ten"], 2)
        c.rectangle(-90, 100, 180, 400); dol(c, K["ust"], 2)
        c.restore()
        c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 0.15 * p); c.fill()



def _selfie_ekran(c, t, x0, y0, w, h, cekildi):
    """Telefonun ön kamera önizlemesi: Burak sırıtıyor, yanında öfkeli yeniçeri; kamera arayüzü."""
    c.save()
    yuv(c, x0, y0, w, h, 46); c.clip()
    bg_ciz(c, 2, z=1.9, fx_=540, fy_=760, blur=3)
    c.rectangle(x0, y0, w, h); c.set_source_rgba(1.0, 0.6, 0.3, 0.08); c.fill()
    cx = x0 + w / 2
    u = t - BASLA["B04"]
    don = ease(ramp(u, 1.05, 1.45))                                   # "kimse inanmaz": yeniçeri kameraya döner
    dy = ofke(st("kizgin", t, None, "yeniceri", bak=(-0.8 + 0.8 * don, 0.05), bas_aci=-6 + 10 * don,
                 kirp=cekildi), 0.45 + 0.5 * don)
    dy["eller"] = {"sol": (-128, 380), "sag": (128, 380)}
    kisi(c, cx + 150, y0 + h * 0.80, 1.55, "yeniceri", dy, t)
    db = st("gulumse", t, None if cekildi else _k(t, "B"), "burak", bak=(0.05, 0.05), bas_aci=9,
            eller={"sol": (-128, 380), "sag": (60, -150)}, el_sag="acik")
    if cekildi:
        db["agiz"] = 0.55; db["vis"] = "E"
    kisi(c, cx - 140, y0 + h * 0.86, 1.75, "burak", db, t)
    c.rectangle(x0, y0 + h - 300, w, 300); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
    c.rectangle(x0, y0, w, 120); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
    c.select_font_face("DejaVu Sans", 0, 1)
    for i, (yz, al) in enumerate((("VİDEO", 0.55), ("FOTOĞRAF", 1.0), ("PORTRE", 0.55))):
        c.set_font_size(30); e = c.text_extents(yz)
        c.move_to(cx + (i - 1) * 190 - e.x_advance / 2, y0 + h - 230)
        c.set_source_rgba(1, 0.85 if i == 1 else 1, 0.2 if i == 1 else 1, al); c.show_text(yz)
    c.set_font_size(30); c.move_to(x0 + 40, y0 + 78); c.set_source_rgba(1, 1, 1, 0.9); c.show_text("⚡")
    c.set_font_size(26); e = c.text_extents("1x"); c.move_to(cx - e.x_advance / 2, y0 + 78); c.show_text("1x")
    bas = ramp(t, SELFIE - 0.12, SELFIE - 0.04) * (1 - ramp(t, SELFIE + 0.02, SELFIE + 0.12))
    r = 64 * (1 - 0.15 * bas)
    c.new_path()
    c.arc(cx, y0 + h - 115, 78, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.95); c.set_line_width(8); c.stroke()
    c.arc(cx, y0 + h - 115, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.95); c.fill()
    yuv(c, x0 + 60, y0 + h - 160, 90, 90, 18); c.set_source_rgba(0.3, 0.2, 0.15, 0.9); c.fill()
    c.new_path(); c.arc(x0 + w - 105, y0 + h - 115, 44, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.25); c.fill()
    c.restore()


def sahne_selfie(c, t):
    """Burak'ın telefonu kameraya dönük: ön kamera önizlemesinde yan yana Burak ve öfkeli yeniçeri; deklanşör, flaş."""
    u = t - BASLA["B04"] - 0.55
    cekildi = t >= SELFIE
    c.save()
    sars(c, t, SELFIE, 0.3, 10)
    bg_ciz(c, 2, z=1.35, fy_=820, blur=12)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.05, 0.02, 0.02, 0.35); c.fill()
    gir = ease(ramp(u, 0.0, 0.35))
    sal = 6 * math.sin(t * 2.3) + 3 * math.sin(t * 5.1)
    px, py = 540 + sal, 930 + 900 * (1 - gir) + 4 * math.sin(t * 3.1)
    pw, ph = 660, 1260
    c.save(); c.translate(px, py); c.rotate(math.radians(-3 + 0.6 * math.sin(t * 1.7)))
    K = M.KARAKTER["burak"]
    for lw, renk in ((214, (0.1, 0.06, 0.04)), (200, hx(K["ust"])[:3])):        # kol, alttan telefona uzanır
        c.new_path(); c.move_to(-pw / 2 - 380, ph / 2 + 600); c.line_to(-pw / 2 - 40, ph / 2 - 260)
        c.set_source_rgb(*renk); c.set_line_width(lw); c.set_line_cap(1); c.stroke()
    c.save(); c.translate(-pw / 2 + 30, ph / 2 - 330); c.rotate(math.radians(70))       # avuç telefonun arkasında
    el_gercek(c, "acik", False, K["ten"], 1.55)
    c.restore()
    yuv(c, -pw / 2 - 10, -ph / 2 + 18, pw + 20, ph, 70); c.set_source_rgba(0, 0, 0, 0.45); c.fill()
    yuv(c, -pw / 2, -ph / 2, pw, ph, 70); dol(c, "#17181d", 6)
    yuv(c, -pw / 2 + 8, -ph / 2 + 8, pw - 16, ph - 16, 64); c.set_source_rgba(1, 1, 1, 0.08); c.set_line_width(3); c.stroke()
    _selfie_ekran(c, t, -pw / 2 + 22, -ph / 2 + 22, pw - 44, ph - 44, cekildi)
    yuv(c, -70, -ph / 2 + 34, 140, 38, 19); c.set_source_rgb(0, 0, 0); c.fill()        # çentik + ön kamera
    c.arc(30, -ph / 2 + 53, 9, 0, 2 * math.pi); c.set_source_rgb(0.12, 0.14, 0.22); c.fill()
    fl = ramp(t, SELFIE, SELFIE + 0.02) * (1 - ease(ramp(t, SELFIE + 0.04, SELFIE + 0.3)))
    if fl > 0:                                                         # ekran flaşı
        yuv(c, -pw / 2 + 22, -ph / 2 + 22, pw - 44, ph - 44, 46); c.set_source_rgba(1, 1, 1, fl); c.fill()
    bas = ramp(t, SELFIE - 0.22, SELFIE - 0.05) * (1 - ramp(t, SELFIE + 0.05, SELFIE + 0.25))
    bx0, by0 = -pw / 2 - 30, ph / 2 - 170                              # başparmak: çerçevede durur, basınca deklanşöre
    tx = -pw / 2 + 30 + (pw / 2 - 30) * bas
    ty = ph / 2 - 330 + (330 - 137) * bas
    L_ = math.hypot(tx - bx0, ty - by0) + 26
    parmak(c, bx0, by0, L_, 50, math.atan2(ty - by0, tx - bx0) + math.pi / 2, K["ten"])
    c.restore()
    c.restore()
    isik(c, 0.7)
    fl2 = ramp(t, SELFIE + 0.02, SELFIE + 0.05) * (1 - ease(ramp(t, SELFIE + 0.08, SELFIE + 0.35)))
    if fl2 > 0:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, fl2); c.fill()

def sahne_goz(c, t):
    """Flaştan sonra: yeniçeri elleriyle gözlerini kapatmış, sendeliyor; 'Gözüm! Büyücü bunlar!'"""
    u = t - SELFIE - 0.35
    c.save()
    sars(c, t, SELFIE + 0.35, 0.5, 16)
    bg_ciz(c, 2, z=1.5, fy_=700, blur=8)
    for gx, ad in ((150, NOBET[0]), (930, NOBET[3])):                         # arkadakiler korkuyla geri kaçar
        geri_ = ease(ramp(t, BASLA["Y03"] + 0.6, BASLA["Y03"] + 1.0))
        d = st("saskin", t, None, ad, bak=(0.5 if gx < 540 else -0.5, 0), oval=True, agiz=0.5)
        kisi(c, gx + (-90 if gx < 540 else 90) * geri_, 1150 - 40 * geri_, 1.0 - 0.15 * geri_, ad, d, t)
    sal = math.sin(u * 6)
    d = st("saskin", t, _k(t, "Y"), "yeniceri", bak=(0, 0), bas_aci=8 * sal, oval=True, kirp=True,
           eller={"sol": (-62, -175), "sag": (62, -175)}, el_sol="acik", el_sag="acik")
    d = kol_onde(ofke(d, 0.4), "yeniceri")
    kisi(c, 540 + 40 * sal, 1500, 2.6, "yeniceri", d, t)
    for k in range(6):                                                         # gözde kalan flaş lekeleri
        a = k * 1.05 + u * 2
        elips(c, 540 + 300 * math.cos(a), 700 + 160 * math.sin(a), 26, 26)
        c.set_source_rgba(1, 1, 0.85, 0.5 * (1 - ramp(u, 0.5, 1.4))); c.fill()
    c.restore()
    isik(c, 1.0)


def sahne_tehdit(c, t):
    """Gözden: yeniçeriler mızraklarını Emre'ye doğrultup yaklaşıyor; Emre'nin elleri teslim olmuş, titriyor."""
    u = t - BASLA["E05"]
    c.save()
    uzay(c, 1.1 + 0.05 * u, 540, 1100, dx=6 * math.sin(t * 31), dy=4 * math.sin(t * 27))
    bg_ciz(c, 2)
    sira = [(1500, 180, NOBET[1], 1), (1460, 900, NOBET[2], -1), (1560, 520, "yeniceri", 0), (1640, 60, NOBET[3], 1), (1660, 1030, NOBET[0], -1)]
    for yf, gx, ad, yon in sorted(sira):
        yf2 = yf + 40 * ease(ramp(u, 0, 2.0))
        d = ofke(st("kizgin", t, None, ad, bak=(-0.4 * yon, 0.5), eller={"sol": (-128, 380), "sag": (150 * (1 if yon >= 0 else -1), 230)}), 0.7)
        s_ = ayakta(c, gx, yf2, ad, d, t)
        ny = yf2 - 850 * s_
        hx_, hy_ = gx + 150 * s_ * (1 if yon >= 0 else -1), ny + 230 * s_
        uc = (540 + (hx_ - 540) * 0.25, 1380)                                   # mızrak uçları kameraya
        mizrak(c, hx_ - (uc[0] - hx_) * 0.4, hy_ - (uc[1] - hy_) * 0.4, uc[0], uc[1], 0.4 + 0.4 * math.sin(t * 9 + gx))
    c.restore()
    isik(c, 1.0)
    vinyet(c, 0.5, (0.15, 0, 0))
    tit = 8 * math.sin(t * 40)
    pov_el(c, 250 + tit, 1450, sag=False, el="acik", aci=math.radians(-75))
    pov_el(c, 830 - tit, 1460, sag=True, el="acik", aci=math.radians(-105))


def story_ekran(c, x, y, s, t):
    c.save(); c.translate(x, y); c.scale(s, s); c.rotate(-0.06)
    yuv(c, -150, -290, 300, 580, 36); dol(c, "#15161a", 5)
    yuv(c, -136, -270, 272, 540, 26)
    g = cairo.LinearGradient(0, -270, 0, 270); g.add_color_stop_rgb(0, 0.98, 0.55, 0.25); g.add_color_stop_rgb(1, 0.75, 0.2, 0.55)
    c.set_source(g); c.fill()
    elips(c, -30, -40, 70, 70); c.set_source_rgba(1, 1, 1, 0.9); c.fill()                         # selfiedeki flaş
    kisi(c, -60, -10, 0.2, "burak", st("gulumse", t, None, "burak", bak=(0, 0), kirp=False), t)
    kisi(c, 55, 0, 0.2, "yeniceri", st("saskin", t, None, "yeniceri", bak=(0, 0), kirp=True, oval=True, agiz=0.8), t)
    yuv(c, -110, 120, 220, 44, 22); c.set_source_rgba(1, 1, 1, 0.92); c.fill()
    yazi(c, "Konum: Topkapı Sarayı", 0, 149, 16, "#222222", 0)
    ok = ramp(t, BASLA["B05"] + 1.0, BASLA["B05"] + 1.15)
    if ok > 0:
        yuv(c, -120, 190, 240, 56, 28); c.set_source_rgba(0.12, 0.75, 0.3, ok); c.fill()
        yazi(c, "PAYLAŞILDI ✓", 0, 228, 26, "#ffffff", 0, ok)
    c.restore()


def sahne_story(c, t):
    """Burak kendinden emin; telefonunu kameraya gösteriyor: selfie hikâyede, konum Topkapı Sarayı."""
    u = t - BASLA["B05"]
    c.save()
    uzay(c, 1.0 + 0.04 * u, 540, 1000)
    bg_ciz(c, 2, z=1.3, fy_=760, blur=6)
    d = st("gulumse", t, _k(t, "B"), "burak", bak=(0.1, 0.1), bas_aci=-6,
           eller={"sol": (-128, 380), "sag": (160, 200)})
    kisi(c, 620, 1250, 1.7, "burak", d, t)
    c.restore()
    isik(c, 0.9)
    gel = ease(ramp(u, 0.15, 0.45))
    story_ekran(c, 330, 1560 + 500 * (1 - gel), 1.25, t)


def cekim(t):  # noqa: F811
    if t < DAVUL:
        return "POV"
    if t < BASLA["B01"]:
        return "DOGRUL"
    if t < YENI:
        return "BURAK2"
    if t < BASLA["E02"]:
        return "YENICERI2"
    if t < BASLA["B02"]:
        return "TELEFON"
    if t < BASLA["B04"] + 0.55:
        return "FIGURAN2"
    if t < SELFIE + 0.35:
        return "SELFIE"
    if t < BASLA["E05"]:
        return "GOZ"
    if t < BASLA["B05"]:
        return "TEHDIT"
    if t < SEYIR:
        return "STORY"
    if t < BASLA["Y02"]:
        return "SEYIR2"
    if t < KOS:
        return "TUTUN2"
    if t < DONUS:
        return "KOS2"
    if t < ONDEN:
        return "KOSE2"
    if t < TEL:
        return "GERI"
    if t < BASLA["B03"] - 0.15:
        return "TEL"
    if t < FLASH:
        return "KOS2"
    return "FLASH"


_SAHNE = {"POV": sahne_pov, "DOGRUL": sahne_dogrul, "BURAK2": sahne_burak2, "YENICERI2": sahne_yeniceri2,
          "TELEFON": sahne_telefon, "FIGURAN2": sahne_figuran2, "GOZ": sahne_goz, "TEHDIT": sahne_tehdit, "STORY": sahne_story, "SEYIR2": sahne_seyir2, "TUTUN2": sahne_tutun2,
          "KOS2": sahne_kos2, "KOSE2": sahne_kose2, "GERI": sahne_geri, "FLASH": sahne_cay, "SELFIE": sahne_selfie}


def c_sahne(c, t):  # noqa: F811
    ad = cekim(t)
    if ad == "TEL":
        sahne_tel(c, t)
    else:
        _SAHNE[ad](c, t)


# ---------------------------------------------------------------- ekran üstü katmanlar
def takip_kutu(c, t, T0):
    p = ramp(t, T0, T0 + 0.15) * (1 - ramp(t, T0 + 1.35, T0 + 1.5))
    if p <= 0:
        return
    tik = t >= T0 + 0.75
    c.save(); c.translate(820 + 300 * (1 - ease(p)), 560)
    yuv(c, -170, -38, 340, 76, 38); c.set_source_rgba(*hx("#1fbf4a" if tik else "#e8202a", 0.92 * p)); c.fill()
    yazi(c, "TAKİP EDİLDİ ✓" if tik else "+ TAKİP ET", 0, 14, 38, "#ffffff", 0, p)
    q = ease(ramp(t, T0 + 0.3, T0 + 0.7))
    elips(c, 150 - 120 * q, 90 - 70 * q, 20, 20); c.set_source_rgba(1, 1, 1, 0.9 * p); c.fill_preserve()
    c.set_source_rgba(0, 0, 0, 0.5 * p); c.set_line_width(3); c.stroke()
    c.restore()


def c_ust(c, t):
    if t < BASLA["E02"] + 3 and not (TAKIP <= t):
        pass
    if cekim(t) != "EMRE":
        takip_kutu(c, t, TAKIP + 1.6)
    takip_kutu(c, t, TAKIP2 + 0.9)
    q = ease(ramp(t, GIRDAP - 0.35, GIRDAP - 0.1)) * (1 - ramp(t, BEYAZ - 0.05, BEYAZ + 0.05))
    if q > 0:                                                                     # bitiş: devamı için takipte kal
        c.save(); c.translate(540, 760); sc = 0.7 + 0.3 * q + 0.05 * math.sin(t * 8)
        c.scale(sc, sc)
        yuv(c, -420, -120, 840, 240, 40); c.set_source_rgba(0.05, 0.03, 0.08, 0.88 * q); c.fill()
        yuv(c, -420, -120, 840, 240, 40); c.set_source_rgba(*hx("#e8b83a", q)); c.set_line_width(6); c.stroke()
        yazi(c, "DEVAMI İÇİN", 0, -25, 70, "#ffffff", 0, q)
        yazi(c, "TAKİPTE KAL!", 0, 70, 86, "#ffe14a", 0, q)
        c.restore()
    p = ease(ramp(t, PAYLAS, PAYLAS + 0.25)) * (1 - ramp(t, GIRDAP - 0.4, GIRDAP - 0.2))
    if p > 0:
        c.save(); c.translate(540, 1310 + 40 * (1 - p))
        yuv(c, -380, -46, 760, 92, 30); c.set_source_rgba(0, 0, 0, 0.6 * p); c.fill()
        yazi(c, "Bunu kankana gönder!", 0, 16, 50, "#ffe14a", 6, p)
        c.restore()


GUM_Y = 440
GUM_KEL = [("KANKAMLA", 0, "#ffffff"), ("KANUNİ", 0, "#ffd34a"), ("DÖNEMİNDE", 1, "#ffffff"), ("UYANDIK!", 1, "#ff4a4a")]
GUM_T = [0.0 + 0.08 * i for i in range(len(GUM_KEL))]
GUM_BIT = _uc("E01") + 0.05


SECENEK = (("A", "AŞÇI KILIĞINA GİRSİNLER", "#b3161f"), ("B", "YENİÇERİYE TESLİM OLSUNLAR", "#1d4fa8"))


def secim_karti(s, t):
    """Son sahnenin üstünde: arka bulanıklaşır, 'SEN SEÇ' A/B kartı gelir."""
    import cv2
    u = t - KART_T
    b_ = ease(ramp(u, 0.0, 0.35))
    a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    k = int(30 * b_) * 2 + 1
    if k > 1:
        a[:] = cv2.GaussianBlur(a, (k, k), 0); s.mark_dirty()
    c = cairo.Context(s)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.08, 0.02, 0.02, 0.76 * b_); c.fill()
    p = ease(ramp(u, 0.1, 0.3)); pop = 1 + 0.25 * math.sin(math.pi * ramp(u, 0.1, 0.4))
    c.save(); c.translate(540, 560); c.scale(pop, pop)
    yazi(c, "SEN SEÇ!", 0, 0, 130, "#ffd23f", 16, p)
    c.restore()
    yazi(c, "Kankalar şimdi ne yapsın?", 540, 680, 52, "#ffffff", 10, p)
    for i, (h, metin, renk) in enumerate(SECENEK):
        q = ease(ramp(u, 0.45 + 0.25 * i, 0.7 + 0.25 * i))
        if q <= 0:
            continue
        y = 840 + i * 210
        yan = 0.0                                                          # şıklar sırayla yanar
        if u > 1.0:
            v = (u - 1.0) / 0.55
            if int(v) % 2 == i:
                yan = math.sin(math.pi * (v % 1))
        c.save(); c.translate(-700 * (1 - q) * (1 if i == 0 else -1), 0)
        c.translate(540, y); c.scale(1 + 0.05 * yan, 1 + 0.05 * yan); c.translate(-540, -y)
        for k_ in range(6, 0, -1):                                         # dış parıltı
            yuv(c, 90 - 6 * k_, y - 85 - 6 * k_, 900 + 12 * k_, 170 + 12 * k_, 40 + 6 * k_)
            c.set_source_rgba(1, 0.85, 0.3, 0.09 * yan); c.fill()
        yuv(c, 90, y - 85, 900, 170, 40); c.set_source_rgba(*hx(renk, 0.95)); c.fill_preserve()
        if yan > 0:
            c.set_source_rgba(1, 1, 1, 0.18 * yan); c.fill_preserve()
        c.set_source_rgba(1, 0.85 + 0.15 * yan, 0.3 + 0.5 * yan, 1); c.set_line_width(6 + 4 * yan); c.stroke()
        if yan > 0:                                                        # üzerinden geçen ışık
            c.save(); yuv(c, 90, y - 85, 900, 170, 40); c.clip()
            sx_ = 90 + 1100 * ((u - 1.0) / 0.55 % 1) - 150
            g = cairo.LinearGradient(sx_ - 80, 0, sx_ + 80, 0)
            g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(0.5, 1, 1, 1, 0.45 * yan); g.add_color_stop_rgba(1, 1, 1, 1, 0)
            c.set_source(g); c.paint(); c.restore()
        elips(c, 180, y, 58, 58); c.set_source_rgb(1, 0.85, 0.3); c.fill()
        yazi(c, h, 180, y + 30, 84, "#3a0a0a", 0)
        yazi(c, metin, 270, y + 15, 40 if len(metin) > 20 else 54, "#ffffff", 8, 1.0, hiza=0)
        c.restore()
    r = ease(ramp(u, 1.2, 1.45))
    nab = 1 + 0.05 * math.sin(u * 12) * (u > 1.45)
    c.save(); c.translate(540, 1250); c.scale(nab, nab)
    yazi(c, "Yorumlara A ya da B yaz", 0, 0, 58, "#ffd23f", 10, r)
    yazi(c, "En çok seçilen yarın oluyor!", 0, 80, 46, "#ffffff", 8, r)
    c.restore()
    filigran(c)


def kare(t, hook=False, altsiz=False):
    s = _kare_ic(min(t, GIRDAP - 0.4), hook, altsiz)
    if KOS <= t < FLASH and cekim(t) in ("KOS2", "KOSE2", "GERI"):
        kenar_bulanik(s, 1.0 if cekim(t) != "KOS2" or t < KAPI_AC else 0.6)
        filigran(cairo.Context(s))
    if t >= KART_T:
        secim_karti(s, t)
    return s


def _kare_ic(t, hook=False, altsiz=False):
    s = M.yuzey()
    c = cairo.Context(s)
    c.save()
    c.translate(W / 2, H / 2); c.scale(1.025, 1.025)
    c.translate(-W / 2 + 5 * math.sin(t * 1.13) + 2 * math.sin(t * 3.7), -H / 2 + 4 * math.sin(t * 1.71 + 1))
    c_sahne(c, t)
    c.restore()
    if cekim(t) == "FLASH":
        gren(s, 16); c = cairo.Context(s)
    if t < POV_NET:                                                       # uyanış: bulanık, çift görüntü
        import cv2
        b_ = 1 - ease(ramp(t, POV_AC, POV_NET))
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        k = int(45 * b_) * 2 + 1
        bl = cv2.GaussianBlur(a, (k, k), 0)
        cift = np.roll(bl, int(60 * b_), axis=1)
        a[:] = (bl * (1 - 0.4 * b_) + cift * 0.4 * b_).astype(np.uint8); s.mark_dirty()
        c = cairo.Context(s)
    if t < POV_NET + 0.3:                                                 # göz kapakları (kırpıştırarak açılır)
        ac = (0.35 + 0.65 * ease(ramp(t, POV_AC, POV_AC + 0.25))) * (1 - 0.5 * math.sin(math.pi * ramp(t, 0.3, 0.45)))
        if ac < 0.99:
            c.save(); c.rectangle(0, 0, W, H)
            if ac > 0.01:
                c.translate(540, 960); c.scale(1, max(0.001, ac)); c.arc(0, 0, 1150, 0, 2 * math.pi)
            c.restore(); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.set_source_rgb(0, 0, 0); c.fill()
            c.set_fill_rule(cairo.FILL_RULE_WINDING)
    ad = cekim(t)
    if t >= 0.06 and cekim(t - 0.06) != ad and ad != "FLASH":             # çekim geçişi: savrulma (yalnız görüntü)
        import cv2
        s.flush()
        t0 = _cekim_bas(t); p = min(1, (t - t0) / 0.06)
        a = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        w_ = int(40 * (1 - p) ** 1.5) * 2 + 1
        b = cv2.blur(a, (w_, 1))
        b = np.roll(b, int((1 if int(t0 * 10) % 2 else -1) * 50 * (1 - p) ** 2), axis=1)
        a[:] = b; s.mark_dirty()
        c = cairo.Context(s)
    c_ust(c, t)                                                           # yazılar geçişten etkilenmez
    filigran(c)
    if t < GUM_BIT:
        a_ = 1 - ramp(t, GUM_BIT - 0.25, GUM_BIT)
        c.push_group(); kelime_gum(c, t); c.pop_group_to_source(); c.paint_with_alpha(a_)
    if not altsiz:
        altyazi(c, t)
    if FLASH <= t < FLASH + 0.12:                                         # geçmişe flaş
        c = cairo.Context(s); c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 1 - (t - FLASH) / 0.12); c.fill()
    return s


def kare_final(t):
    return kare(t)


OFS = 0.0


def kare_ofs(t):
    """Parça yeniden çizimi için kaydırılmış kare."""
    return kare_final(t + OFS)


# ---------------------------------------------------------------- ses
def kes(x, d, f=0.15):
    n = min(len(x), _n(d)); y = x[:n].copy(); k = min(n, _n(f))
    y[n - k:] *= np.linspace(1, 0, k)
    return y


def nefes_ses(d):
    """Koşu nefesi: adım ritminde hırıltılı nefes al/ver (filtreli gürültü)."""
    n = int(d * SR)
    rng = np.random.default_rng(7)
    g = rng.standard_normal(n).astype(np.float32)
    import scipy.signal as ss
    b, a = ss.butter(2, [500 / (SR / 2), 2600 / (SR / 2)], "band")
    g = ss.lfilter(b, a, g).astype(np.float32)
    tt = np.arange(n) / SR
    faz = (tt * 13 / (2 * np.pi) * 2) % 1.0                      # adım başına bir nefes
    zarf = np.where(faz < 0.35, np.sin(np.pi * faz / 0.35), 0.0) ** 1.5
    zarf *= np.where((np.floor(tt * 13 / np.pi) % 2) == 0, 1.0, 0.7)
    y = g * zarf
    y /= np.abs(y).max() + 1e-9
    return y * 0.8


def miks(yol):
    m = Miks2(TOPLAM)
    sfx = lambda x, t0, g=1.0, pan=0.0: m.put(m.sfx, x, t0, g, pan)  # noqa: E731
    muz = lambda x, t0, g=1.0: m.put(m.muz, x, t0, g)  # noqa: E731
    L = _uc
    for g in GUM_T:
        m.put(m.vox, gum_ses(), g - 0.005, 0.55)
    sfx(kes(dongu("saray_ortam", FLASH), FLASH, 0.3), 0.0, 0.5)
    sfx(kes(fx("uzak_davul"), 1.1, 0.3), 0.0, 0.32)
    sfx(kes(fx("uyanis_ugultu"), 0.85, 0.2), 0.2, 0.3)
    sfx(fx("davul_vurus"), DAVUL - 0.02, 0.6)
    sfx(fx("horlama"), BASLA["E01"] + 1.2, 0.3, 0.3)
    sfx(fx("esneme_gerin"), BASLA["B01"] + 0.25, 0.5)
    sfx(kes(fx("gerilim_vurus"), BASLA["Y01"] - YENI + 0.3, 0.3), YENI, 0.8)
    sfx(fx("mizrak_tak"), YENI + 0.12, 0.8)
    sfx(kes(fx("vertigo"), 1.05, 0.25), BASLA["E02"] - 0.15, 0.4)
    w = [x for x in kelimeler("E02") if x[1].startswith("1520")][0]
    sfx(fx("sus_vurus"), BASLA["E02"] + w[3] - 0.02, 0.6)
    sfx(fx("takip_bip"), TAKIP + 1.6 + 0.7, 0.35)
    sfx(fx("kayit_cizik"), BASLA["B02"] - 0.08, 0.5)
    sfx(fx("flas_sarj"), SELFIE - 0.75, 0.5)
    sfx(fx("kamera_flas"), SELFIE - 0.03, 0.85)
    sfx(kes(fx("gerilim_vurus"), 1.2, 0.3), SELFIE + 0.3, 0.6)
    sfx(fx("geri_kacis"), BASLA["Y03"] + 0.6, 0.6)
    sfx(fx("mizrak_tak"), BASLA["E05"] - 0.05, 0.6)
    sfx(fx("story_ding"), BASLA["B05"] + 1.0, 0.6)
    muz(kes(dongu("muz_gizem", BASLA["Y02"] - BASLA["E05"]), BASLA["Y02"] - BASLA["E05"], 0.15), BASLA["E05"], 0.22)
    sfx(fx("kas_seyirme"), SEYIR + 0.02, 0.6)
    sfx(fx("kas_seyirme"), SEYIR + 0.22, 0.5)
    sfx(fx("kos_davul"), BASLA["Y02"] - 0.05, 0.85)
    sfx(fx("kalabalik_gel"), BASLA["Y02"] + 0.5, 0.45)
    sfx(fx("crash_zoom"), KOS - 0.05, 0.45)
    sfx(kes(dongu("kosu_adim", FLASH - KOS), FLASH - KOS, 0.2), KOS, 0.55)
    sfx(fx("telefon_dus"), TELDUS + 0.33, 0.7, -0.2)
    sfx(fx("vazo_kir"), DONUS + 0.3, 0.7, 0.5)
    sfx(fx("bas_vurus"), KAPI_AC, 0.8)                                         # kapı itilip açılır
    sfx(fx("bas_vurus"), KAPI_AC + 0.22, 0.6)                                  # kanatlar duvara çarpar
    sfx(fx("toz_bulutu"), KAPI_AC + 0.25, 0.4)
    sfx(fx("kayma"), TELDUS - 0.12, 0.55)                                      # halıya takılma
    sfx(kes(nefes_ses(FLASH - KOS), FLASH - KOS, 0.2), KOS, 0.32)              # koşu nefesi
    sfx(fx("kalabalik_gel"), ONDEN + 0.05, 0.55)                               # arkadan "durun!" kalabalığı
    sfx(fx("kos_davul"), ONDEN, 0.4)
    sfx(fx("whoosh_gecis"), KAPI_AC + 0.1, 0.5)
    sfx(fx("bildirim"), TEL + 0.38, 0.85)
    sfx(fx("saskin_nida"), TEL + 0.45, 0.6)
    sfx(fx("fren_kayma"), DONUS + 0.15, 0.7, 0.3)
    sfx(fx("whoosh_gecis"), DONUS + 0.6, 0.6)
    sfx(fx("carpisma_metal"), DONUS + 0.75, 0.6, 0.4)
    # geçmiş
    sfx(fx("sihir_girdap"), FLASH - 0.1, 0.35)
    sfx(fx("cay_dok"), FLASH + 0.6, 0.6)
    sfx(fx("yudum_glup") if os.path.exists(os.path.join(SFX_RG, "yudum_glup.mp3")) else fx("cay_dok"), FLASH + 1.0, 0.6)
    sfx(fx("takip_bip"), TAKIP2 + 0.9 + 0.7, 0.35)
    sfx(fx("bas_vurus"), KART_T + 0.1, 0.6)                      # SEN SEÇ kartı
    sfx(fx("kart_gecis"), KART_T + 0.45, 0.4); sfx(fx("kart_gecis"), KART_T + 0.7, 0.4)
    sfx(fx("ikiz_ding"), KART_T + 1.2, 0.45)
    sfx(fx("sihir_girdap"), GIRDAP - 0.1, 0.75)
    # müzik
    muz(kes(dongu("muz_sabah", YENI), YENI, 0.25), 0.0, 0.4)
    muz(kes(dongu("muz_gizem", BASLA["B02"] - YENI), BASLA["B02"] - YENI, 0.2), YENI, 0.26)
    muz(kes(dongu("muz_kovala", FLASH - BASLA["Y02"] - 0.4), FLASH - BASLA["Y02"] - 0.4, 0.1), BASLA["Y02"] + 0.4, 0.45)
    muz(kes(dongu("muz_gizem", TOPLAM - FLASH), TOPLAM - FLASH, 0.1), FLASH, 0.5)
    for k, t0 in BASLA.items():
        m.ses(vox(k), t0, 1.0)
    m.yaz(yol)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    d = os.path.join(HERE, "kontrol"); os.makedirs(d, exist_ok=True)
    if cmd == "still":
        for t_ in sys.argv[2:]:
            kare(float(t_)).write_to_png(os.path.join(d, "k_%05.2f.png" % float(t_)))
    elif cmd == "plan":
        print({k: round(v, 2) for k, v in BASLA.items()})
        print({k: round(v, 2) for k, v in _E.items()})
    elif cmd == "render":
        os.makedirs(RENDER, exist_ok=True)
        ses = os.path.join(RENDER, "ses.wav"); miks(ses)
        ham = os.path.join(RENDER, "_ham.mp4")
        M.render(kare_final, TOPLAM, ham, None, is_say=4)
        cik = os.path.join(RENDER, "1520DE_UYANDIK_B1.mp4")
        o = subprocess.run(["ffmpeg", "-hide_banner", "-i", ses, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        olc_I = float([ln for ln in o.splitlines() if ln.strip().startswith("I:")][-1].split()[1])
        kaz = -13.8 - olc_I
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "volume=%.2fdB,alimiter=limit=0.89:level=false" % kaz,
                        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
        os.remove(ham)
        print(cik)
