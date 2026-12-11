"""Gece Bekçisi – Bölüm 13 "Tabut".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B13.mp4
B12'nin kartı "MEZARI AÇ." dedi. Cemil taze mezarı kazar; kürek tabuta çarpar, içeriden Hayri'nin sesi.
Lambadaki Hayri "Açma!" der; tabuttaki "Lambadaki ben değilim!" der. "Hanginiz gerçek?" -> fener söner,
tabut içeriden aralanır, kulağının dibinde kendi sesi: "İkimiz de değiliz." -> jump scare.
"""
import functools
import importlib.util
import json
import math
import os
import re
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ortak as O  # noqa: E402
import altyazi2 as A2  # noqa: E402
from ortak import M, W, H, dol, kont, elips, yuv, ease, ramp, kisi  # noqa: E402

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402


def _yukle(ad, yol):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


B12 = _yukle("b12bolum_b13", os.path.join(HERE, "..", "b12", "bolum.py"))
B11 = B12.B11
B10 = B12.B10
B = B12.B
B3 = B12.B3
B6 = B12.B6
B9 = B12.B9

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B12.AF)
AF["tabut"] = ("highpass=f=140,lowpass=f=1150,acompressor=threshold=-26dB:ratio=4,"
               "aecho=0.6:0.5:11|23:0.4|0.25,volume=2.6")
AF["lamba13"] = ("highpass=f=200,lowpass=f=4200,acompressor=threshold=-24dB:ratio=4,"
                 "aecho=0.8:0.4:35|70:0.3|0.15,volume=1.8")

LINES = {
    "H19": ("tabut", 1.05, ["Evlat...", "aç beni.", "Nefesim daralıyor."], None),
    "C45": ("cemil", 1.05, ["Usta?!", "Sen...", "yaşıyor musun?"], None),
    "H20": ("lamba13", 1.0, ["Açma evlat!", "Tabuttaki ben değilim!"], None),
    "H21": ("tabut", 1.05, ["Lambadaki ben değilim!", "O seni kandırıyor!"], None),
    "C46": ("cemil", 1.05, ["Hanginiz...", "hanginiz gerçek Hayri?"], None),
    "F11": ("ense", 0.97, ["İkimiz de", "değiliz."], None),
}
CEMIL_L = ("C45", "C46")
HAYRI_BERE = B12.HAYRI_BERE


def ses_hazirla():
    B.LINES, B.VP, B.HERE, B.AF = LINES, VP, HERE, AF
    B.ses_hazirla()


def hizala_yerel(k, metin):
    """Kredi yoksa: kelimeleri sesli bölgelere harf sayısına göre yayar (duraklamalar korunur)."""
    x = S.load(os.path.join(VP, k + ".wav")); hop = SR // 100
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ses = e > 0.12 * np.percentile(e, 95)
    for i in range(1, len(ses) - 1):        # tek kare boşlukları doldur
        if not ses[i] and ses[i - 1] and ses[i + 1]:
            ses[i] = True
    idx = np.where(ses)[0]
    kel = metin.split()
    w = np.array([len(re.sub(r"[^\wçğıöşüÇĞİÖŞÜ]", "", q)) + 1.5 for q in kel], float)
    kum = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    out = []
    for j, q in enumerate(kel):
        a = idx[min(int(kum[j] * len(idx)), len(idx) - 1)] / 100
        b = idx[min(int(kum[j + 1] * len(idx)) - 1, len(idx) - 1)] / 100 + 0.01
        out.append([q, round(float(a), 2), round(float(max(b, a + 0.08)), 2)])
    return out


def hizala():
    yol = os.path.join(VP, "hizalama.json")
    try:
        A2.hizala(VP, LINES)
    except Exception as ex:   # noqa: BLE001
        print("ElevenLabs hizalama yok, yerel hizalama:", str(ex)[:120])
        eski = json.load(open(yol)) if os.path.exists(yol) else {}
        for k, v in LINES.items():
            metin = A2.tam_metin(v[2])
            if k in eski and eski[k].get("metin") == metin:
                continue
            eski[k] = {"metin": metin, "kelimeler": hizala_yerel(k, metin), "yerel": True}
            print("yerel", k, eski[k]["kelimeler"])
        json.dump(eski, open(yol, "w"), ensure_ascii=False, indent=1)


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    on = x[np.abs(x) > 0.02 * np.abs(x).max()]
    rms = np.sqrt((on ** 2).mean()) + 1e-9
    x = x * (0.16 / rms)
    return np.tanh(x * 1.2) / 1.2


def dur(k):
    return len(vox(k)) / SR


@functools.lru_cache(None)
def zarf(k):
    x = vox(k); hop = SR // FPS
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ref = np.percentile(e[e > 0.02], 90) if (e > 0.02).any() else 1
    v = np.clip((e / ref - 0.12) / 0.8, 0, 1)
    for i in range(1, len(v)):
        v[i] = max(v[i], v[i - 1] * 0.55)
    return v


# ================================================================ ses dosyaları
SFX_DIRS = [os.path.join(HERE, "sfx"), os.path.join(HERE, "..", "b12", "sfx"), os.path.join(HERE, "..", "b11", "sfx"),
            os.path.join(HERE, "..", "b10", "sfx"), os.path.join(HERE, "..", "sfx")]


@functools.lru_cache(None)
def fx(ad):
    for d in SFX_DIRS:
        yol = os.path.join(d, ad + ".mp3")
        if os.path.exists(yol):
            x = S.load(yol)
            return x / (np.abs(x).max() + 1e-9)
    raise FileNotFoundError(ad)


def vuruslar(x, n=3, bas=0.0):
    """Efekt dosyasındaki en belirgin n darbenin zamanları (görüntüyü sese oturtmak için)."""
    hop = SR // 100
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    d = np.maximum(np.diff(e, prepend=0), 0)
    out = []
    for i in np.argsort(-d):
        if all(abs(i - j) > 15 for j in out):
            out.append(i)
        if len(out) == n:
            break
    return sorted(bas + i / 100 for i in out)


# ================================================================ zaman
def zaman():
    C = {}; CEK = []

    def at(k, bas):
        C[k] = (bas, dur(k)); return bas + dur(k)

    def son(k):
        return C[k][0] + C[k][1] - 0.1

    def cek(t0, ad):
        CEK.append((t0, ad)); C[ad] = t0

    cek(0.0, "kanca")
    C["tok"] = 0.12
    v0 = vuruslar(fx("tabut_vurus"), 3, 0.0)
    C["vurus_kes"] = max(0.0, v0[0] - 0.05)
    C["vurus_bas"] = 0.45
    C["vurus"] = [C["vurus_bas"] + v - C["vurus_kes"] for v in v0]
    at("H19", max(C["vurus"]) + 0.25); e = son("H19") + 0.2
    C["kanca_son"] = e
    cek(e, "cemil")
    at("C45", e + 0.1); e = son("C45") + 0.1
    cek(e, "lamba")
    at("H20", e + 0.25); e = son("H20") + 0.1
    cek(e, "tabut")
    at("H21", e + 0.2); e = son("H21") + 0.1
    cek(e, "arada")
    at("C46", e + 0.15); e = son("C46") + 0.15
    cek(e, "karanlik")           # fener söner, tam karanlık, tabut aralanır
    C["son"] = e + 0.3
    C["kapak"] = e + 1.45
    e += 2.6
    cek(e, "fisilti")
    at("F11", e + 0.35); e = son("F11") + 0.15
    cek(e, "firla")
    C["kesik"] = e + 0.85
    cek(C["kesik"], "siyah")
    kart = C["kesik"] + 0.55
    cek(kart, "kart")
    return C, CEK, kart, kart + 5.6


def agiz(t, k):
    if k not in C:
        return 0.0
    s, d = C[k]
    if not (s <= t < s + d):
        return 0.0
    z = zarf(k); i = int((t - s) * FPS)
    return float(z[min(i, len(z) - 1)])


def agiz_l(t, ks):
    return max([agiz(t, k) for k in ks] + [0.0])


def aktif(t, k, pay=0.0):
    return k in C and C[k][0] - pay <= t < C[k][0] + C[k][1] + pay


def aktif_cekim(t):
    son = CEK[0]
    for e in CEK:
        if t >= e[0]:
            son = e
    return son


B9.agiz_l = agiz_l
B9.agiz = agiz
B9.CEMIL_L = CEMIL_L


def darbe(t, zamanlar, sure=0.18):
    """Darbelerden sonra hızla sönen 0..1 sarsıntı."""
    v = 0.0
    for z in zamanlar:
        if z <= t < z + sure * 3:
            v = max(v, math.exp(-(t - z) / sure))
    return v


# ================================================================ çizimler
TOPRAK = (0.24, 0.17, 0.12)


def toprak_duvar(c, x0, y0, x1, y1, isik=1.0, seed=1):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, 0.3 * isik, 0.22 * isik, 0.15 * isik)
    g.add_color_stop_rgb(1, 0.14 * isik, 0.1 * isik, 0.07 * isik)
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source(g); c.fill()
    rng = np.random.default_rng(seed)
    for _ in range(int((x1 - x0) * (y1 - y0) / 9000)):
        px, py = rng.uniform(x0, x1), rng.uniform(y0, y1)
        elips(c, px, py, rng.uniform(4, 14), rng.uniform(3, 9))
        k = rng.uniform(0.5, 1.4)
        c.set_source_rgba(0.35 * k * isik, 0.26 * k * isik, 0.18 * k * isik, 0.7); c.fill()
    for _ in range(6):   # kökler
        px = rng.uniform(x0, x1); py = rng.uniform(y0, y1)
        c.move_to(px, py)
        for j in range(5):
            px += rng.uniform(-30, 30); py += rng.uniform(15, 40); c.line_to(px, py)
        c.set_source_rgba(0.12, 0.08, 0.05, 0.8); c.set_line_width(rng.uniform(3, 7)); c.stroke()


def tabut_kapak(c, x, y, w, h, t, sars=0.0, catlak=0.0, civi=0.0, aralik=0.0, kirmizi=0.0, persp=0.12):
    """Yukarıdan bakış: eski tahta tabut kapağı. sars: içeriden darbe; civi: çiviler dışarı çıkar."""
    c.save(); c.translate(x, y - 14 * sars); c.rotate(0.02 * sars * math.sin(t * 50))
    ust, alt = w * (1 - persp), w
    pts = [(-ust / 2, -h / 2), (ust / 2, -h / 2), (alt / 2, h / 2), (-alt / 2, h / 2)]
    if aralik > 0:   # kapak aralanır: altından kırmızı ışık
        c.move_to(-alt / 2 - 10, h / 2 - 20); c.line_to(alt / 2 + 10, h / 2 - 20); c.line_to(alt / 2 + 10, h / 2 + 60 * aralik)
        c.line_to(-alt / 2 - 10, h / 2 + 60 * aralik); c.close_path()
        c.set_source_rgba(0.9, 0.08, 0.03, 0.9 * aralik); c.fill()
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    g = cairo.LinearGradient(0, -h / 2, 0, h / 2)
    g.add_color_stop_rgb(0, 0.42, 0.3, 0.19); g.add_color_stop_rgb(1, 0.3, 0.2, 0.12)
    c.set_source(g); c.fill_preserve(); kont(c, 6, (0.08, 0.05, 0.03))
    n = 5
    for k in range(1, n):   # tahta araları
        f = k / n
        xa = -ust / 2 + (-alt / 2 + ust / 2) * 0  # sol kenar üst
        ya = -h / 2
        x_ust = -ust / 2 + ust * f; x_alt = -alt / 2 + alt * f
        c.move_to(x_ust, ya); c.line_to(x_alt, h / 2)
        c.set_source_rgba(0.08, 0.05, 0.03, 0.9); c.set_line_width(5); c.stroke()
    rng = np.random.default_rng(5)
    for _ in range(40):  # damarlar ve toprak
        px, py = rng.uniform(-ust / 2 + 20, ust / 2 - 20), rng.uniform(-h / 2 + 20, h / 2 - 20)
        c.move_to(px, py); c.line_to(px + rng.uniform(-6, 6), py + rng.uniform(30, 90))
        c.set_source_rgba(0.18, 0.12, 0.07, 0.5); c.set_line_width(2); c.stroke()
    for _ in range(30):
        px, py = rng.uniform(-ust / 2, ust / 2), rng.uniform(-h / 2, h / 2)
        elips(c, px, py, rng.uniform(6, 18), rng.uniform(4, 10)); c.set_source_rgba(0.2, 0.14, 0.09, 0.85); c.fill()
    for sx in (-1, 1):   # çiviler
        for fy in (-0.42, 0.0, 0.42):
            cx, cy = sx * (ust / 2 - 26 + (alt - ust) / 2 * (fy + 0.5)), fy * h
            if civi > 0:
                c.move_to(cx, cy); c.line_to(cx + 4, cy - 40 * civi)
                c.set_source_rgb(0.45, 0.38, 0.32); c.set_line_width(6); c.stroke()
                cy -= 40 * civi
            elips(c, cx, cy, 9, 9); c.set_source_rgb(0.3, 0.27, 0.25); c.fill_preserve(); kont(c, 2)
    if catlak > 0:
        r = np.random.default_rng(11)
        for k in range(4):
            px, py = r.uniform(-ust / 3, ust / 3), r.uniform(-h / 4, h / 4)
            c.move_to(px, py)
            for j in range(4):
                px += r.uniform(-30, 30) * catlak; py += r.uniform(-40, 40) * catlak; c.line_to(px, py)
            c.set_source_rgba(0.04, 0.02, 0.01, 0.95); c.set_line_width(4); c.stroke()
            if kirmizi > 0:
                c.move_to(px, py); c.set_source_rgba(1, 0.15, 0.05, kirmizi * 0.9); c.set_line_width(2); c.stroke()
    c.restore()


def kurek(c, x0, y0, x1, y1, s=1.0):
    """x0,y0 sap ucu -> x1,y1 ağız."""
    c.move_to(x0, y0); c.line_to(x1, y1)
    c.set_source_rgb(0.42, 0.3, 0.18); c.set_line_width(26 * s); c.set_line_cap(1); c.stroke_preserve()
    kont(c, 3)
    a = math.atan2(y1 - y0, x1 - x0)
    c.save(); c.translate(x1, y1); c.rotate(a - math.pi / 2)
    c.move_to(-55 * s, -20 * s); c.line_to(55 * s, -20 * s); c.line_to(48 * s, 90 * s); c.curve_to(20 * s, 130 * s, -20 * s, 130 * s, -48 * s, 90 * s)
    c.close_path(); c.set_source_rgb(0.5, 0.52, 0.55); c.fill_preserve(); kont(c, 4)
    elips(c, 0, 50 * s, 40 * s, 30 * s); c.set_source_rgba(0.3, 0.22, 0.15, 0.6); c.fill()
    c.restore()


def ziplayan_toprak(c, t, zamanlar, x, y, w, seed=3):
    rng = np.random.default_rng(seed)
    for z in zamanlar:
        u = t - z
        if 0 <= u < 0.6:
            for _ in range(16):
                px = x + rng.uniform(-w / 2, w / 2); vy = rng.uniform(250, 650); vx = rng.uniform(-120, 120)
                py = y - vy * u + 1500 * u * u
                elips(c, px + vx * u, py, rng.uniform(5, 11), rng.uniform(4, 8)); c.set_source_rgb(0.26, 0.19, 0.13); c.fill()


def parmaklar(c, x, y, s, t, cikis=1.0):
    """Tahta aralığından dışarı kazıyan, uzun kara tırnaklı parmaklar."""
    for k in range(4):
        ph = t * 9 + k * 1.3
        L = (70 + 40 * math.sin(ph)) * cikis * s
        px = x + (k - 1.5) * 46 * s
        c.save(); c.translate(px, y); c.rotate(-0.15 + 0.1 * k + 0.12 * math.sin(ph))
        yuv(c, -15 * s, -L, 30 * s, L + 10, 14 * s); c.set_source_rgb(0.6, 0.62, 0.58); c.fill_preserve(); kont(c, 4)
        c.move_to(-11 * s, -L + 6); c.line_to(0, -L - 40 * s); c.line_to(11 * s, -L + 6); c.close_path()
        c.set_source_rgb(0.05, 0.04, 0.04); c.fill()
        c.restore()


def tabut_yaratik(c, x, y, s, acik=1.0, t=0.0):
    """Bu bölümün yaratığı: Hayri'nin beresi ve bıyığı; uzamış ceset yüzü, bomboş göz çukurlarında
    beyaz iğne ucu bebekler, aşağı doğru kopmuşçasına açılmış çene."""
    c.save(); c.translate(x, y); c.scale(s, s)
    deri = (0.6, 0.64, 0.56)
    # omuz / kefen bezi
    c.move_to(-380, 380); c.curve_to(-260, 300, 260, 300, 380, 380); c.line_to(460, 900); c.line_to(-460, 900); c.close_path()
    c.set_source_rgb(0.78, 0.76, 0.7); c.fill_preserve(); kont(c, 5, (0.1, 0.1, 0.1))
    for k in range(5):
        c.move_to(-300 + k * 150, 360); c.curve_to(-280 + k * 150, 550, -320 + k * 150, 700, -290 + k * 150, 900)
        c.set_source_rgba(0.4, 0.35, 0.3, 0.4); c.set_line_width(4); c.stroke()
    # uzamış kafa
    c.save(); c.scale(1, 1.25)
    elips(c, 0, 0, 215, 255)
    g = cairo.RadialGradient(0, 0, 30, 0, 0, 280)
    g.add_color_stop_rgb(0, *deri); g.add_color_stop_rgb(1, 0.32, 0.36, 0.3)
    c.set_source(g); c.fill_preserve(); kont(c, 6, (0.06, 0.06, 0.05))
    c.restore()
    # toprak lekeleri / çürük
    rng = np.random.default_rng(13)
    for _ in range(22):
        elips(c, rng.uniform(-180, 180), rng.uniform(-260, 280), rng.uniform(10, 34), rng.uniform(8, 22))
        c.set_source_rgba(0.22, 0.16, 0.1, rng.uniform(0.4, 0.8)); c.fill()
    # yanlarda seyrek beyaz saç
    for sx in (-1, 1):
        for k in range(6):
            c.move_to(sx * 200, -120 + k * 30); c.curve_to(sx * 260, -60 + k * 40, sx * 240, 40 + k * 40, sx * 270, 120 + k * 45)
            c.set_source_rgba(0.85, 0.85, 0.82, 0.7); c.set_line_width(3); c.stroke()
    # göz çukurları: kapkara, içinde beyaz iğne ucu
    for sx in (-1, 1):
        gx, gy = sx * 88, -70
        gg = cairo.RadialGradient(gx, gy, 10, gx, gy, 120)
        gg.add_color_stop_rgba(0, 0.0, 0.0, 0.0, 0.95); gg.add_color_stop_rgba(1, 0.05, 0.03, 0.03, 0)
        c.arc(gx, gy, 120, 0, 6.3); c.set_source(gg); c.fill()
        elips(c, gx, gy, 62, 74); c.set_source_rgb(0, 0, 0); c.fill()
        O.isik_parla(c, gx, gy + 6, 40, (1, 1, 1), 0.5)
        elips(c, gx, gy + 6, 7, 7); c.set_source_rgb(1, 1, 1); c.fill()
        c.move_to(gx - 20, gy + 70); c.curve_to(gx - 30, gy + 140, gx - 10, gy + 170, gx - 22, gy + 240)  # kara akıntı
        c.set_source_rgba(0.05, 0.03, 0.02, 0.9); c.set_line_width(9); c.stroke()
    # burun: iki yarık
    for sx in (-1, 1):
        elips(c, sx * 14, 40, 8, 16); c.set_source_rgb(0.05, 0.04, 0.03); c.fill()
    # bıyık
    c.move_to(-120, 100); c.curve_to(-80, 60, -30, 68, 0, 82); c.curve_to(30, 68, 80, 60, 120, 100)
    c.curve_to(80, 92, 40, 98, 0, 98); c.curve_to(-40, 98, -80, 92, -120, 100); c.close_path()
    c.set_source_rgb(0.66, 0.64, 0.6); c.fill_preserve(); kont(c, 4, (0.1, 0.1, 0.1))
    # aşağı uzayan çene
    L = 90 + 300 * acik
    c.move_to(-70, 112); c.curve_to(-95, 112 + L * 0.5, -60, 112 + L, 0, 112 + L)
    c.curve_to(60, 112 + L, 95, 112 + L * 0.5, 70, 112); c.close_path()
    c.set_source_rgb(0.03, 0.0, 0.0); c.fill_preserve(); kont(c, 5, (0.05, 0.05, 0.05))
    for k in range(7):   # dişler
        tx = -60 + k * 20
        c.move_to(tx - 8, 114); c.line_to(tx, 150 + (k % 2) * 18); c.line_to(tx + 8, 114); c.close_path()
        c.set_source_rgb(0.85, 0.8, 0.62); c.fill()
        c.move_to(tx - 8, 112 + L - 4); c.line_to(tx, 112 + L - 34 - (k % 2) * 14); c.line_to(tx + 8, 112 + L - 4); c.close_path()
        c.set_source_rgb(0.8, 0.75, 0.58); c.fill()
    # bere (Hayri'nin)
    ana, ken, ciz = HAYRI_BERE
    c.move_to(-225, -190); c.curve_to(-235, -470, 235, -470, 225, -190); c.close_path()
    c.set_source_rgb(*ana); c.fill_preserve(); kont(c, 6, (0.05, 0.05, 0.05))
    for k in range(8):
        c.move_to(-180 + k * 52, -200); c.line_to(-150 + k * 42, -400)
        c.set_source_rgb(*ciz); c.set_line_width(4); c.stroke()
    yuv(c, -240, -230, 480, 70, 30); c.set_source_rgb(*ken); c.fill_preserve(); kont(c, 5, (0.05, 0.05, 0.05))
    elips(c, 0, -440, 42, 34); c.set_source_rgb(*ana); c.fill_preserve(); kont(c, 4)
    c.restore()


def gece_mezarlik(c, t, ufuk=1250, kay=0.0):
    B.arka_mezarlik(c, t, ufuk, (820, 380), kay=kay)
    B9.zemin_kar(c, 1650)


def kazik_lamba(c, t, x, y, can=1.0, s=1.0):
    """Çukur kenarına çakılı kazıkta asılı fener."""
    c.move_to(x, y + 40); c.line_to(x - 10, y + 600); c.set_source_rgb(0.3, 0.22, 0.14); c.set_line_width(18 * s); c.stroke()
    B.lamba(c, x, y, can, t)


# ================================================================ setler
def set_kanca(c, t, u):
    """KANCA (yazısız): yukarıdan çukura bakış. Kürek tabuta çarpar; içeriden üç darbe; tahta aralarından buhar."""
    d = darbe(t, C["vurus"])
    z = 1.0 + 0.1 * ease(u / 4.0) + 0.03 * d
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    toprak_duvar(c, -200, -200, W + 200, H + 200, 0.9)
    # çukurun ağzı (üstte kar kenarı)
    c.move_to(-200, -200); c.line_to(W + 200, -200); c.line_to(W + 200, 260); c.curve_to(700, 330, 380, 330, -200, 260)
    c.close_path(); c.set_source_rgb(0.62, 0.66, 0.78); c.fill()
    konus = agiz(t, "H19")
    kir = 0.25 + 0.75 * ramp(t, C["H19"][0], C["H19"][0] + 1.5)
    tabut_kapak(c, 540, 1180, 760, 1180, t, sars=d, catlak=ramp(u, 0.4, 2.0), civi=0.5 * ramp(u, 0.5, 3.5),
                kirmizi=kir)
    for k in range(1, 5):   # tahta aralarından kırmızı ışık
        f = k / 5
        xa = 540 - 760 * 0.88 / 2 + 760 * 0.88 * f; xb = 540 - 760 / 2 + 760 * f
        c.move_to(xa, 1180 - 590 - 14 * d); c.line_to(xb, 1180 + 590 - 14 * d)
        c.set_source_rgba(1, 0.12, 0.04, (0.35 + 0.5 * d) * kir); c.set_line_width(5); c.stroke()
    O.isik_parla(c, 540, 1180, 520, (1, 0.1, 0.04), 0.18 * kir + 0.2 * d)
    rng = np.random.default_rng(int(t * 8))
    for _ in range(5):   # kenardan sürekli dökülen toprak
        px = rng.uniform(100, 980); py = (t * 900 + px * 3) % 1500 + 200
        elips(c, px, py, 6, 5); c.set_source_rgb(0.3, 0.22, 0.15); c.fill()
    ziplayan_toprak(c, t, C["vurus"], 540, 1000, 600)
    if t >= C["H19"][0] - 0.2:   # nefes, tahta aralarından tüter
        for k, xx in enumerate((540 - 152, 540, 540 + 152)):
            O.nefes(c, xx, 1180 - 200 + 120 * k, t + k * 0.4, 1.1, 0.45 + 0.4 * konus, 1.5)
    # kürek: ilk karede tahtaya iner, sonra kalkar
    p = 1.0 - ease(ramp(t, C["tok"], C["tok"] + 0.5))
    kurek(c, 1180, -150 + 120 * (1 - p), 760 - 40 * (1 - p), 760 - 260 * (1 - p), 1.4)
    c.restore()
    O.karanlik(c, isiklar=[(300, 380, 900, 0.95), (540, 1150, 700, 0.85)], taban=0.88, renk=(0.0, 0.01, 0.04))
    O.isik_parla(c, 300, 380, 500, (1, 0.72, 0.38), 0.3)


def cemil_cukurda(c, t, x, y, s, ifade="panik", bak=(0, 0.6), bas_aci=0, kurek_ac=0.3):
    st = B9.st_cemil(t, ifade, bak=bak, bas_aci=bas_aci, eller={"sol": (-150, 160), "sag": (150, 120)})
    kisi(c, x, y, s, "cemil", st, t)
    lx, ly = st["_el"]["sag"]
    hx, hy = x + lx * s, y + ly * s
    kurek(c, hx + 40, hy - 420, hx - 30 + 200 * kurek_ac, hy + 300, 1.1)
    O.nefes(c, x - 10 * s, y - 90 * s, t, 1.1 * s, 0.8, 1.3)


def set_cemil(c, t, u):
    """Çukurda bele kadar Cemil; önünde toprak duvar. Kazık lambası kenarda."""
    z = 1.0 + 0.07 * ease(u / 3)
    c.save(); c.translate(540, 1200); c.scale(z, z); c.translate(-540, -1200)
    gece_mezarlik(c, t)
    B9.kar_arka(c, t)
    kazik_lamba(c, t, 180, 1080)
    cemil_cukurda(c, t, 560, 1690, 2.2, "panik", bak=(0, 0.3), bas_aci=-6)
    toprak_duvar(c, -100, 1640, W + 100, H + 100, 1.0, seed=4)
    c.move_to(-100, 1640); c.curve_to(300, 1610, 800, 1670, W + 100, 1630); c.line_to(W + 100, 1660); c.line_to(-100, 1670)
    c.close_path(); c.set_source_rgb(0.62, 0.66, 0.78); c.fill()
    c.restore()
    B9.kar_on(c, t)
    O.karanlik(c, isiklar=[(180, 1120, 900, 0.95), (560, 1200, 600, 0.8)], taban=0.88, renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 180, 1120, 500, (1, 0.72, 0.38), 0.3)


def set_lamba(c, t, u):
    """Fenerin alevi birden kabarır, yeşile döner; camda Hayri bağırıyor."""
    pat = math.exp(-u / 0.35)
    can = 1.0 + 0.9 * pat + 0.25 * abs(math.sin(t * 19))
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.02, 0.02, 0.05); c.fill()
    B9.kar_arka(c, t)
    z = 1.05 + 0.1 * ease(u / 2.6)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    B6.lamba_buyuk(c, 540, 1050, 2.4, t, min(can, 1.6), 0.08 * math.sin(t * 6))
    st = B10.korku_agzi(dict(ifade="panik", bak=(0, 0), kirp=False, bob=3 * math.sin(t * 20)), agiz(t, "H20"), "hayri")
    c.push_group()
    kisi(c, 540, 1150, 0.72, "hayri", st, t)
    c.pop_group_to_source(); c.paint_with_alpha(0.85 * ramp(u, 0.0, 0.25))
    c.restore()
    O.isik_parla(c, 540, 1000, 700 * min(can, 1.6), (0.55, 1, 0.6), 0.3)
    O.isik_parla(c, 540, 1000, 400, (1, 0.72, 0.38), 0.3 * can)
    B9.kar_on(c, t)


def set_tabut(c, t, u):
    """Kapağa yakın: tahta aralığından tırnaklar kazır, çiviler yukarı itilir."""
    z = 1.15 + 0.12 * ease(u / 3.3)
    sars = 0.6 * abs(math.sin(t * 17)) * (0.5 + 0.5 * agiz(t, "H21"))
    c.save(); c.translate(540, 1050); c.scale(z, z); c.translate(-540, -1050)
    toprak_duvar(c, -200, -200, W + 200, H + 200, 0.8, seed=6)
    tabut_kapak(c, 540, 1050, 1250, 1700, t, sars=sars, catlak=1.0, civi=0.4 + 0.6 * ramp(u, 0.3, 3.0),
                kirmizi=0.3, persp=0.05)
    # aralık: iki tahta arasında kara yarık; parmaklar dışarı
    gx = 540 + 1250 * 0.1
    c.rectangle(gx - 16, 700, 32, 700); c.set_source_rgb(0.02, 0.0, 0.0); c.fill()
    O.isik_parla(c, gx, 1050, 260, (1, 0.12, 0.05), 0.25)
    c.save(); c.translate(gx, 1100); c.rotate(math.pi / 2)
    parmaklar(c, 0, 0, 1.9, t, ramp(u, 0.15, 0.7))
    c.restore()
    O.nefes(c, gx, 900, t, 1.2, 0.6, 1.4)
    c.restore()
    O.karanlik(c, isiklar=[(300, 500, 1000, 0.9), (gx, 1050, 500, 0.7)], taban=0.86, renk=(0.0, 0.01, 0.04))


def set_arada(c, t, u):
    """Cemil iki ses arasında. Kamera fenere, sonra ayağının dibindeki tabuta, sonra yüzüne."""
    p1 = ease(ramp(u, 0.0, 0.7)); p2 = ease(ramp(u, 0.75, 1.35)); p3 = ease(ramp(u, 1.45, 2.2))
    px = 260 * p1 - 520 * p2 + 260 * p3
    py = 260 * p2 - 260 * p3
    z = 1.0 + 0.25 * p3
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540 + px, -1100 - py)
    gece_mezarlik(c, t)
    B9.kar_arka(c, t)
    can = 1.0 + 0.4 * abs(math.sin(t * 13))
    kazik_lamba(c, t, 150, 1060, can)
    cemil_cukurda(c, t, 600, 1690, 2.2, "panik", bak=(-0.6 + 1.2 * p2 - 0.6 * p3, 0.3), bas_aci=8 * math.sin(u * 3))
    toprak_duvar(c, -400, 1640, W + 600, H + 600, 1.0, seed=4)
    c.move_to(-400, 1640); c.curve_to(300, 1610, 800, 1670, W + 600, 1630); c.line_to(W + 600, 1660); c.line_to(-400, 1670)
    c.close_path(); c.set_source_rgb(0.62, 0.66, 0.78); c.fill()
    d = 0.6 * abs(math.sin(t * 9))
    tabut_kapak(c, 880, 1860, 480, 260, t, sars=d, catlak=1.0, civi=1.0, kirmizi=0.5, persp=0.2)
    c.restore()
    B9.kar_on(c, t)
    O.karanlik(c, isiklar=[(150 - px, 1100 + py, 800, 0.95), (600 - px, 1150 + py, 600, 0.8)], taban=0.88,
               renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 150 - px, 1100 + py, 450, (1, 0.72, 0.38), 0.3 * can)


def set_karanlik(c, t, u):
    """Fener söner. Tam karanlık. Sonra çukurun dibinde tabut kapağı kırmızı ışıkla aralanır."""
    if t < C["son"]:
        set_arada(c, t, t - C["arada"])
        return
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.0, 0.0, 0.01); c.fill()
    # ay ışığında silik çukur kenarı
    a = 0.25 * ramp(t, C["son"] + 0.4, C["son"] + 1.2)
    c.move_to(-50, 1400); c.curve_to(300, 1370, 800, 1430, W + 50, 1390)
    c.set_source_rgba(0.5, 0.55, 0.7, a); c.set_line_width(4); c.stroke()
    ap = ease(ramp(t, C["kapak"], C["kapak"] + 1.1))
    if ap > 0:
        c.save(); c.translate(540, 1650); c.scale(1, 0.5)
        tabut_kapak(c, 0, 0, 700, 400, t, catlak=1.0, aralik=ap, persp=0.15)
        c.restore()
        O.isik_parla(c, 540, 1760, 500 * ap, (1, 0.08, 0.03), 0.45 * ap)
        if ap > 0.6:
            O.parlayan_goz(c, 540, 1760, 1.0, ramp(ap, 0.6, 1.0), (1, 1, 1))


def set_fisilti(c, t, u):
    """Kapkaranlık. Ay ışığında Cemil'in yüzü; omzunun üstünde beyaz iğne ucu gözler, kulağına soluyor."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.0, 0.0, 0.02); c.fill()
    z = 1.0 + 0.1 * ease(u / 2.5)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    st = B9.st_cemil(t, "panik", bak=(0.9, -0.1), bas_aci=-6, kirp=False,
                     eller={"sol": (-150, 260), "sag": (150, 260)})
    kisi(c, 470, 1880, 2.6, "cemil", st, t)
    # omzunun arkasında uzun ceset yüzünün silik hatları
    a = ramp(u, 0.2, 1.0)
    c.push_group()
    tabut_yaratik(c, 860, 980, 0.55, 0.15, t)
    c.pop_group_to_source(); c.paint_with_alpha(0.35 * a)
    B12.nefes_ak(c, 820, 1060, 640, 1180, t, 0.6 * a, 1.1)
    c.restore()
    O.karanlik(c, isiklar=[(470, 1250, 520, 0.85)], taban=0.94, renk=(0.0, 0.0, 0.03))
    for sx in (-1, 1):   # gözler karanlıkta parlar
        O.isik_parla(c, 860 + sx * 48 * z, 940, 40, (1, 1, 1), 0.6 * a)
        elips(c, 860 + sx * 48 * z, 940, 6, 6); c.set_source_rgba(1, 1, 1, a); c.fill()


def set_firla(c, t, u):
    """Jump scare: tabuttaki şey çenesi kopmuşçasına açık, ekrana atılır."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.03, 0.0, 0.0); c.fill()
    fl = math.exp(-u / 0.08)
    c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.5 * fl); c.fill()
    z = 1.75 - 0.35 * math.exp(-u / 0.06) + 0.1 * u
    r = np.random.default_rng(int(t * 60)).uniform(-16, 16, 2)
    tabut_yaratik(c, 540 + r[0], 900 + r[1], z, 0.6 + 0.4 * ease(ramp(u, 0.0, 0.25)), t)
    O.cam_el(c, 80, 1350, 1.4, -0.4, 1)
    O.cam_el(c, 1000, 1350, 1.4, 0.4, -1)


def set_flas(c, t, u):
    """Giriş flaşı: göz çukurları ve açılan çene, aşırı yakın, soğuk beyaz."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.0, 0.0, 0.0); c.fill()
    tabut_yaratik(c, 540, 1050, 3.0, 1.0, t)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.6, 0.8, 1, 0.18); c.fill()


def set_siyah(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    B9.kar(c, t, 0, W, 40, 21, 120, 5, 0.35, 80)
    for sx, renk in ((-1, (1, 0.6, 0.3)), (1, (1, 1, 1))):   # iki çift göz: lamba ve tabut
        O.parlayan_goz(c, 540 + sx * 170, 360, 1.0, 0.8 + 0.2 * math.sin(t * 3 + sx), renk)
    a = ramp(u, 0.0, 0.3)
    B._buyuk(c, "KURAL 10:", 540, 560, 66, (0.95, 0.12, 0.08, a))
    M.altyazi(c, "İki ses aynı kişiyim derse,", 660, "#ffffff", a=ramp(u, 0.3, 0.6), boyut=50)
    M.altyazi(c, "ikisi de yalandır.", 735, "#ff4a3a", a=ramp(u, 0.9, 1.2), boyut=56)
    a = ramp(u, 1.8, 2.0)
    if a > 0:
        sc = 0.7 + 0.3 * ease(ramp(u, 1.8, 2.1))
        c.save(); c.translate(540, 960); c.scale(sc, sc)
        B._buyuk(c, "HAYRİ'NİN", 0, -55, 82, (1, 1, 1, a))
        B._buyuk(c, "27 GECESİ KALDI.", 0, 50, 76, (0.9, 0.08, 0.06, a))
        c.restore()
    a = ramp(u, 2.5, 2.8)
    if a > 0:
        M.altyazi(c, "Gerçek Hayri nerede?", 1180, "#ffffff", a=a, boyut=56)
        M.altyazi(c, "Yorumlara yaz.", 1260, "#ffd23f", a=a, boyut=48)
    a = ramp(u, 3.2, 3.5)
    if a > 0:
        M.altyazi(c, "14. GECE YAKINDA", 1420, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1510, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1730)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kanca": set_kanca, "cemil": set_cemil, "lamba": set_lamba, "tabut": set_tabut, "arada": set_arada,
       "karanlik": set_karanlik, "fisilti": set_fisilti, "firla": set_firla, "siyah": set_siyah, "kart": set_kart}


# ================================================================ HUD / yazılar
def hud(c, t):
    m = "03:33"
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 13")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 13")
    c.restore()


VURGU = {"C": (1.0, 0.55, 0.1), "H": (1.0, 0.72, 0.38), "F": (1.0, 0.22, 0.15)}


@functools.lru_cache(None)
def hiz():
    return json.load(open(os.path.join(VP, "hizalama.json")))


def altyazilar(c, t, cek):
    y = 700 if cek in ("kanca", "fisilti") else (960 if cek in ("cemil", "arada") else min(A2.Y, 1300))
    ak = [k for k in LINES if aktif(t, k, 0.4)]
    for k in sorted(ak, key=lambda q: -C[q][0]):
        if A2.ciz(c, t, C[k][0], hiz()[k]["kelimeler"], VURGU[k[0]], y=y):
            return


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 3 * math.sin(t * 1.3), 2 * math.sin(t * 1.7 + 1)
    if cek in ("kanca", "tabut", "arada"):
        r = np.random.default_rng(int(t * 30)).uniform(-4, 4, 2); dx += r[0]; dy += r[1]
    for t_, g in [(C["tok"], 30)] + [(v, 18) for v in C["vurus"]] + [(C["lamba"], 16), (C["son"], 10), (C["kapak"], 14),
                                                                       (C["firla"], 44), (C["kesik"], 24)]:
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    egim = {"kanca": 0.015, "tabut": -0.03, "fisilti": -0.04}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek not in ("kart", "siyah", "karanlik")) else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz + (0.07 * math.exp(-t / 0.1) if cek == "kanca" else 0)
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    flash = cek == "kanca" and t < 0.1
    if flash:
        set_flas(c, t, t)
    else:
        SET[cek](c, t, u)
    c.restore()
    if cek in ("kanca", "cemil", "lamba", "tabut", "arada"):
        B.renk_ayar(s, 0.3)
    if cek not in ("kart", "siyah", "firla") and not flash:
        O.vinyet(c, 0.75)
        O.gren(c, t, 0.06)
        if cek not in ("karanlik",) or t < C["son"]:
            hud(c, t)
        altyazilar(c, t, cek)
        M.filigran(c, O.FILIGRAN)
    gl = 0.0
    for t_, d, g in ((0.0, 0.14, 0.8), (C["tok"], 0.12, 0.5), (C["lamba"], 0.15, 0.5), (C["H21"][0], 0.12, 0.4),
                     (C["son"], 0.1, 0.6), (C["firla"], 0.85, 0.7), (C["kesik"] - 0.15, 0.15, 0.9)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ miks
def zarfla(x, d, gir=0.4, cik=0.8):
    return B12.zarfla(x, d, gir, cik)


def miks(yol):
    m = B11.Miks2(TOPLAM)
    KS, FR = C["karanlik"], C["firla"]
    # ---------------------------------------------------------------- ortam ve müzik
    m.put(m.sfx, zarfla(fx("ambiyans_gece"), C["son"], 0.2, 0.2), 0.0, 0.45)
    m.put(m.sfx, zarfla(fx("ruzgar_ulu"), C["son"], 0.5, 0.2), 0.0, 0.25)
    m.put(m.muz, zarfla(fx("gerilim_13"), C["son"] - 0.3, 0.4, 0.05), 0.3, 0.5)
    m.put(m.muz, B.drone(C["son"], 36, 1.0), 0.0, 0.3)
    # ---------------------------------------------------------------- KANCA
    m.put(m.sfx, zarfla(fx("giris_13"), 0.7, 0.0, 0.3), 0.0, 1.0)
    m.put(m.sfx, fx("kurek_tabut"), C["tok"], 1.0)
    m.put(m.sfx, fx("tabut_vurus")[int(C["vurus_kes"] * SR):], C["vurus_bas"], 1.0)
    for v in C["vurus"]:
        m.put(m.sfx, fx("toprak_dokul")[:int(0.8 * SR)], v + 0.02, 0.4)
    m.put(m.sfx, zarfla(fx("bogulma"), C["H19"][1] + 0.6, 0.3, 0.5), C["H19"][0] - 0.3, 0.25)
    m.put(m.sfx, zarfla(fx("kalp_yavas"), C["lamba"], 0.3, 0.3), 0.3, 0.35)
    # ---------------------------------------------------------------- CEMİL / LAMBA / TABUT
    m.put(m.sfx, S.whoosh(0.28), C["cemil"] - 0.12, 0.3)
    m.put(m.sfx, fx("kurek_kazi")[:int(1.2 * SR)], C["cemil"], 0.3)
    m.put(m.sfx, fx("alev_buyu"), C["lamba"] - 0.05, 0.9)
    m.put(m.sfx, fx("fener_gicirti"), C["lamba"] + 0.3, 0.4)
    m.put(m.sfx, S.whoosh(0.28), C["tabut"] - 0.12, 0.3)
    m.put(m.sfx, zarfla(fx("tabut_tirmala"), C["arada"] - C["tabut"] + 0.4, 0.1, 0.4), C["tabut"], 0.6)
    m.put(m.sfx, fx("civi_gicirti"), C["tabut"] + 0.5, 0.5, 0.3)
    m.put(m.sfx, fx("tahta_catla"), C["tabut"] + 0.05, 0.5)
    # ---------------------------------------------------------------- ARADA: kalp hızlanır, kamera savrulur
    hk = zarfla(fx("kalp_hizli"), C["son"] - C["arada"], 0.2, 0.02)
    m.put(m.sfx, hk * np.linspace(0.6, 1.0, len(hk)), C["arada"], 0.55)
    for d_ in (0.0, 0.75, 1.45):
        m.put(m.sfx, S.whoosh(0.3), C["arada"] + d_, 0.4)
    m.put(m.sfx, zarfla(fx("tabut_tirmala"), C["son"] - C["arada"], 0.2, 0.05), C["arada"], 0.3, 0.5)
    m.put(m.muz, fx("riser"), C["son"] - 2.2, 0.5)
    # ---------------------------------------------------------------- KARANLIK: fener söner -> sessizlik -> kapak
    B3.sessiz(m, C["son"], FR, 0.0, 0.0)
    m.put(m.sfx, fx("fener_son"), C["son"] - 0.05, 1.0)
    m.put(m.sfx, zarfla(fx("kulak_cinlama"), C["kapak"] - C["son"], 0.3, 0.3), C["son"] + 0.15, 0.12)
    m.put(m.sfx, fx("tabut_kapak"), C["kapak"], 1.0)
    m.put(m.muz, B.drone(FR - C["kapak"], 30, 1.0), C["kapak"], 0.35)
    # ---------------------------------------------------------------- FISILTI
    m.put(m.sfx, fx("yuz_nefes"), C["fisilti"] + 0.05, 0.35, 0.7)
    m.put(m.sfx, zarfla(fx("fisilti_kalabalik"), C["F11"][1] + 0.4, 0.3, 0.3), C["F11"][0], 0.12, 0.5)
    # ---------------------------------------------------------------- JUMP SCARE
    m.put(m.sfx, fx("ciglik_13"), FR, 1.1)
    m.put(m.sfx, zarfla(fx("giris_13"), 0.8, 0.0, 0.3), FR, 1.0)
    m.put(m.sfx, fx("braam"), FR, 0.9)
    m.put(m.sfx, fx("tahta_catla"), FR + 0.05, 0.7)
    # ---------------------------------------------------------------- KART
    B3.sessiz(m, C["kesik"] + 0.3, KART, 0.0, 0.0)
    m.put(m.sfx, fx("vurus"), KART, 0.5)
    m.put(m.sfx, fx("tabut_vurus"), KART + 0.9, 0.45)
    m.put(m.muz, zarfla(fx("korku_pad")[int(10 * SR):], TOPLAM - KART, 0.3, 1.0), KART, 0.4)
    m.put(m.sfx, fx("braam"), KART + 0.9, 0.4)
    kazanc = {"H19": 1.3, "H21": 1.15, "F11": 1.8}
    for k_ in LINES:
        m.ses(vox(k_), C[k_][0], kazanc.get(k_, 1.0))
    m.yaz(yol)


def baslat():
    global C, CEK, KART, TOPLAM
    C, CEK, KART, TOPLAM = zaman()


if os.path.exists(os.path.join(VP, "bosluk.json")):
    baslat()

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        hizala()
        for f in (vox, zarf, hiz):
            f.cache_clear()
        baslat()
        os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
        miks(os.path.join(HERE, "render", "audio.wav"))
        for t0, cek in CEK:
            print(f"{t0:6.2f} {cek}")
        print(f"kart {KART:.2f} toplam {TOPLAM:.2f}")
    elif cmd == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for t in sys.argv[2:]:
            kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"k_{float(t):05.2f}.png"))
    elif cmd == "render":
        ad = sys.argv[2] if len(sys.argv) > 2 else "GECE_BEKCISI_B13.mp4"
        sure = float(sys.argv[3]) if len(sys.argv) > 3 else TOPLAM
        M.render(kare, sure, os.path.join(HERE, "render", ad), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
