"""Gece Bekçisi – Bölüm 8 "Evdeki".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B8.mp4
Cemil annesini arar: "Sen yarım saat önce eve geldin, odanda uyuyorsun."
İpucu: horoz öter, yataktaki kaskatı kesilir; battaniyeden toynak çıkar.
"""
import functools
import importlib.util
import json
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ortak as O  # noqa: E402
from ortak import M, W, H, hx, dol, kont, elips, yuv, koyu, ease, ramp, kisi  # noqa: E402,F401

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402


def _yukle(ad, yol):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


B = _yukle("b1bolum_b8", os.path.join(HERE, "..", "b1", "bolum.py"))
B2 = _yukle("b2bolum_b8", os.path.join(HERE, "..", "b2", "bolum.py"))
B3 = _yukle("b3bolum_b8", os.path.join(HERE, "..", "b3", "bolum.py"))
B5 = _yukle("b5bolum_b8", os.path.join(HERE, "..", "b5", "bolum.py"))
B6 = _yukle("b6bolum_b8", os.path.join(HERE, "..", "b6", "bolum.py"))

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B6.AF)
AF["anne_tel"] = ("highpass=f=350,lowpass=f=3400,acompressor=threshold=-26dB:ratio=4:attack=3:release=60,"
                  "aecho=0.8:0.3:20:0.1,volume=1.5")
AF["anne_ev"] = "highpass=f=120,lowpass=f=7000,acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.45:50|110:0.22|0.1,volume=1.2"
AF["taklit_tel"] = (f"asetrate={int(SR * 0.96)},aresample={SR},atempo=1.042,highpass=f=380,lowpass=f=3200,"
                    "acompressor=threshold=-26dB:ratio=4:attack=3:release=60,aecho=0.8:0.5:60|140:0.25|0.12,volume=1.6")

M.KARAKTER["anne"] = dict(ten="#e2c0a2", sac="#2a1d16", sacstil="zeynep", ust="#7a6a78", ust_tip="bluz",
                          goz="#3a2a20", kadin=True, yanak=0.06)

LINES = {
    "C29": ("cemil", 1.05, ["Anne...", "Anne... benim.", "Anne... benim. Ben iyiyim."], None),
    "A02": ("anne_tel", 1.08, ["Cemil?", "Cemil? Saçmalama...", "Sen yarım saat önce eve geldin.",
                               "Sen yarım saat önce eve geldin. Odanda uyuyorsun."], None),
    "C30": ("cemil", 1.08, ["Anne... odama bakma. Kapıyı kilitle."], None),
    "T07": ("taklit_tel", 1.0, ["Anne...", "Anne... kapat telefonu.", "O ben değilim."], None),
    "C31": ("cemil", 1.08, ["Anne? Anne, sesimi duyuyor musun?!"], None),
    "A03": ("anne_ev", 1.0, ["Cemil...", "Cemil... oğlum...", "Cemil... oğlum... sen misin?"], None),
    "F07": ("fisilti", 1.0, ["Artık...", "Artık... mezarlıkta değilim."], None),
}
CEMIL_L = ("C29", "C30", "C31")
ANNE_L = ("A02", "A03")


def ses_hazirla():
    B.LINES, B.VP, B.HERE, B.AF = LINES, VP, HERE, AF
    B.ses_hazirla()


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    return x / (np.abs(x).max() + 1e-9) * 0.9


@functools.lru_cache(None)
def bosluklar():
    return json.load(open(os.path.join(VP, "bosluk.json")))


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


def pbas(C, k, i):
    bl = bosluklar().get(k, [])
    if i == 0 or not bl:
        return C[k][0]
    return C[k][0] + bl[min(i, len(bl)) - 1][1]


# ================================================================ zaman
def zaman():
    C = {}; CEK = []

    def at(k, bas):
        C[k] = (bas, dur(k)); return bas + dur(k)

    def son(k):
        return C[k][0] + C[k][1] - 0.12

    # kanca: A02'nin can alıcı kısmı ilk saniyelerde (önce görüntü, sonra ses)
    CEK.append((0.0, "kanca"))
    C["kanca_ses"] = 0.25
    e = 2.6
    CEK.append((e, "doldur"))
    C["doldur"] = e
    e += 1.4
    CEK.append((e, "telefon"))
    C["telefon"] = e
    e += 1.0
    CEK.append((e, "cemil_tel"))
    at("C29", e + 0.05)
    e = son("C29")
    CEK.append((e, "anne_tel"))
    at("A02", e + 0.25)
    C["uyuyor"] = pbas(C, "A02", 3)
    e = son("A02")
    CEK.append((e, "cemil_tel2"))
    at("C30", e + 0.08)
    e = son("C30")
    CEK.append((e, "koridor"))
    C["koridor"] = e
    e += 1.7
    CEK.append((e, "oda"))
    C["oda"] = e
    C["horoz"] = e + 1.0
    C["kaskati"] = C["horoz"] + 0.35
    C["toynak"] = C["horoz"] + 1.0
    e = C["toynak"] + 1.1
    CEK.append((e, "anne_yakin"))
    at("T07", e + 0.2)
    e = son("T07")
    CEK.append((e, "cemil_sessiz"))
    at("C31", e + 0.15)
    e = son("C31")
    CEK.append((e, "kalkan"))
    at("A03", e + 0.2)
    e = C["A03"][0] + C["A03"][1] + 0.1
    C["kesik"] = e; CEK.append((e, "kesik"))
    at("F07", e + 0.6)
    e = C["F07"][0] + C["F07"][1] + 0.8
    kart = e
    CEK.append((kart, "kart"))
    return C, CEK, kart, kart + 3.8


def agiz(t, k):
    if k not in C:
        return 0.0
    s, d = C[k]
    if not (s <= t < s + d):
        return 0.0
    z = zarf(k); i = int((t - s) * FPS)
    return float(z[min(i, len(z) - 1)])


def parca(t, k):
    s, d = C[k]; p = LINES[k][2]
    bl = bosluklar().get(k, [])
    i = sum(1 for b0, b1 in bl if t >= s + (b0 + b1) / 2)
    return p[min(i, len(p) - 1)]


def aktif(t, k, pay=0.0):
    return k in C and C[k][0] - pay <= t < C[k][0] + C[k][1] + pay


def aktif_cekim(t):
    son = CEK[0]
    for e in CEK:
        if t >= e[0]:
            son = e
    return son


def st_cemil(t, ifade="endise", **kw):
    a = max(agiz(t, k) for k in CEMIL_L)
    ten = M.KARAKTER["cemil"]["ten"]

    def on(c, a=a):
        for sx in (-1, 1):
            c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
            c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        B5._agiz_ciz(c, a, ten)

    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.31) % 1.0) < 0.04 and t > 3, agiz=0.0, on_ciz=on,
              bob=3 * math.sin(t * 5.5) - 3 * a, bas_aci=0.0 if a > 0.05 else 1.5 * math.sin(t * 2.7))
    st.update(kw)
    return st


def st_anne(t, ifade="endise", **kw):
    a = max(agiz(t, k) for k in ANNE_L)
    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.27) % 1.0) < 0.04, agiz=a, bob=2 * math.sin(t * 3))
    st.update(kw)
    return st


# ================================================================ çizim
def telefon(c, x, y, s, ad, alt, ekran=(0.55, 0.95, 0.6)):
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -120, -260, 240, 520, 40); dol(c, "#1d1f24", 6)
    yuv(c, -95, -220, 190, 200, 12); c.set_source_rgb(*ekran); c.fill()
    c.select_font_face("DejaVu Sans", 0, 1)
    for s_, fs, yy in ((ad, 28, -150), (alt, 22, -100)):
        c.set_font_size(fs); e = c.text_extents(s_)
        k = min(1.0, 170 / max(e.x_advance, 1))
        c.save(); c.translate(0, yy); c.scale(k, k)
        c.move_to(-e.x_advance / 2, 0); c.set_source_rgb(0.05, 0.08, 0.05); c.show_text(s_); c.restore()
    for r_ in range(4):
        for k in range(3):
            yuv(c, -80 + k * 58, 10 + r_ * 55, 46, 38, 10); dol(c, "#3a3e46", 3)
    c.restore()


def ev_ic(c, t, gece=1.0):
    """Annenin evi: çiçekli duvar kâğıdı, ahşap süpürgelik, çerçeveli fotoğraf."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.42, 0.36, 0.38); c.fill()
    for i in range(12):
        x = i * 96
        c.rectangle(x, 0, 48, 1500); c.set_source_rgba(0.5, 0.42, 0.44, 0.5); c.fill()
        for j in range(9):
            elips(c, x + 72, 80 + j * 170 + (i % 2) * 85, 12, 12); c.set_source_rgba(0.55, 0.3, 0.32, 0.5); c.fill()
    c.rectangle(0, 1500, W, H - 1500); c.set_source_rgb(0.3, 0.2, 0.13); c.fill()
    for j in range(8):
        c.move_to(0, 1500 + j * 60); c.line_to(W, 1500 + j * 60); c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(3); c.stroke()
    c.rectangle(0, 1470, W, 40); dol(c, "#4a3020", 3)


def cerceve_foto(c, x, y, s):
    """Duvardaki fotoğraf: bereli Cemil ile annesi."""
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -130, -160, 260, 320, 8); dol(c, "#5a3a20", 6)
    c.rectangle(-105, -135, 210, 270); c.set_source_rgb(0.75, 0.7, 0.6); c.fill()
    c.save(); c.rectangle(-105, -135, 210, 270); c.clip()
    kisi(c, -45, 40, 0.32, "anne", dict(ifade="gulumse", bak=(0, 0), kirp=False, agiz=0), 0)
    kisi(c, 45, 50, 0.3, "cemil", dict(ifade="gulumse", bak=(0, 0), kirp=False, agiz=0), 0)
    c.restore()
    c.restore()


def yatak(c, x, y, s, t, kati=0.0, kay=0.0, kalk=0.0):
    """Yan görünüş yatak; battaniye altında kıvrılmış biri. kati: kaskatı (nefes durur, düz), kay: battaniye ayaktan kayar."""
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -460, -260, 50, 380, 10); dol(c, "#5a3a22", 5)  # başlık
    yuv(c, 420, -120, 40, 240, 8); dol(c, "#5a3a22", 5)
    yuv(c, -420, -20, 850, 90, 10); dol(c, "#e6e0d4", 4)  # şilte
    yuv(c, -400, -80, 200, 80, 30); dol(c, "#f0ece4", 4)  # yastık
    # yastıkta koyu saç tutamı
    elips(c, -300, -90, 70, 34); c.set_source_rgb(0.1, 0.07, 0.05); c.fill()
    nef = 0.0 if kati > 0.5 else 10 * math.sin(t * 2 * math.pi / 3.0)
    yuk = 1 - 0.35 * kati
    yuk *= 1 - 0.6 * kalk
    c.save()
    c.move_to(-330, -20)
    c.curve_to(-320, -150 * yuk, -150, -190 * yuk - nef, -20, -150 * yuk - nef)
    c.curve_to(120, -110 * yuk, 200, -150 * yuk, 300 - 180 * kay, -110 * yuk)
    c.curve_to(370 - 180 * kay, -90, 400 - 180 * kay, -50, 410 - 180 * kay, -20)
    c.close_path()
    g = cairo.LinearGradient(0, -200, 0, -20)
    g.add_color_stop_rgb(0, 0.45, 0.32, 0.4); g.add_color_stop_rgb(1, 0.3, 0.2, 0.26)
    c.set_source(g); c.fill_preserve(); kont(c, 4)
    for k in range(6):
        xx = -250 + k * 100
        c.move_to(xx, -150 * yuk); c.curve_to(xx + 20, -100, xx - 10, -60, xx + 10, -25)
        c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(5); c.stroke()
    c.restore()
    if kay > 0.05:  # açıkta kalan bacak ucu: kıllı, yarık toynak
        a = min(1, kay * 1.5)
        bx = 410 - 180 * kay + 20
        c.save(); c.translate(bx, -60); c.rotate(-0.25); c.scale(1.5, 1.5)
        c.move_to(-60, -20); c.curve_to(0, -40, 80, -30, 120, -10); c.line_to(120, 30); c.curve_to(60, 40, 0, 30, -60, 30)
        c.close_path(); c.set_source_rgba(0.12, 0.09, 0.07, a); c.fill()
        for j in range(10):
            hx0 = -50 + j * 16
            c.move_to(hx0, -24); c.line_to(hx0 + 6, -44); c.set_source_rgba(0.2, 0.15, 0.1, a); c.set_line_width(4); c.stroke()
        for k in (-1, 1):
            c.move_to(118, 5 + k * 4); c.curve_to(150, -15 + k * 10, 175, 0 + k * 18, 182, 12 + k * 22)
            c.curve_to(160, 30 + k * 8, 140, 30 + k * 4, 118, 18 + k * 4); c.close_path()
            c.set_source_rgba(0.04, 0.04, 0.05, a); c.fill_preserve()
            c.set_source_rgba(0.6, 0.65, 0.8, 0.7 * a); c.set_line_width(2.5); c.stroke()
        c.restore()
    c.restore()


def sandalye_bere(c, x, y, s):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-90, -40, 180, 30); dol(c, "#4a3020", 4)
    for sx in (-1, 1):
        c.rectangle(sx * 80 - 8, -10, 16, 200); dol(c, "#4a3020", 3)
        c.rectangle(sx * 80 - 8, -320, 16, 290); dol(c, "#4a3020", 3)
    c.rectangle(-88, -320, 176, 30); dol(c, "#4a3020", 3)
    # üstünde kırmızı bere: Cemil'in beresi
    c.move_to(-70, -40); c.curve_to(-70, -150, 70, -150, 70, -40); c.close_path(); dol(c, "#7a2630", 4)
    elips(c, 0, -150, 24, 20); dol(c, "#7a2630", 3)
    for k in range(6):
        c.move_to(-55 + k * 22, -45); c.line_to(-50 + k * 20, -120); c.set_source_rgba(0, 0, 0, 0.2); c.set_line_width(3); c.stroke()
    c.restore()


def gece_isik(c, x, y, r=900, taban=0.88, ekle=()):
    O.karanlik(c, isiklar=[(x, y, r, 0.92)] + list(ekle), taban=taban, renk=(0.01, 0.015, 0.05))


# ================================================================ setler
def set_kanca(c, t, u):
    """KANCA: aralık kapıdan Cemil'in odası; yatakta battaniye altında biri nefes alıyor.
    Sandalyede kırmızı bere. Telefon sesi: 'Odanda uyuyorsun.'"""
    ev_ic(c, t)
    z = 1.0 + 0.1 * ease(u / 2.6)
    c.save(); c.translate(560, 1200); c.scale(z, z); c.translate(-560, -1200)
    # oda içi (kapı aralığından)
    yuv(c, 650, 620, 190, 160, 8); dol(c, "#0f1a36", 6)  # pencere
    O.ay(c, 745, 690, 30)
    yatak(c, 740, 1380, 1.05, t)
    sandalye_bere(c, 930, 1560, 0.8)
    c.restore()
    # kapı kanadı ve kasa: sadece aralık görünür
    c.rectangle(0, 0, 230, H); c.set_source_rgb(0.1, 0.07, 0.05); c.fill()
    c.move_to(230, 0); c.line_to(330, 40); c.line_to(330, H - 40); c.line_to(230, H); c.close_path(); dol(c, "#3a2a1c", 5)
    c.rectangle(W - 140, 0, 140, H); c.set_source_rgb(0.1, 0.07, 0.05); c.fill()
    gece_isik(c, 600, 1250, 900, 0.86, ((745, 690, 300, 0.6),))
    O.isik_parla(c, 600, 1250, 600, (0.6, 0.7, 1), 0.15)


def set_doldur(c, t, u):
    """Kulübe: Cemil Hayri'nin lambasına gaz yağı döker; alev büyür."""
    B.kulube_ic(c, t)
    p = ease(ramp(u, 0.1, 1.2))
    B6.lamba_buyuk(c, 540, 1250, 2.2, t, 0.25 + 0.75 * p, catlak=1.0)
    # bidon ağzı ve akan yağ
    c.save(); c.translate(820, 700); c.rotate(-0.7)
    yuv(c, -90, -230, 180, 230, 20); dol(c, "#a3241c", 5)
    c.restore()
    if u < 1.3:
        c.move_to(700, 760); c.curve_to(640, 820, 600, 900, 560, 1000)
        c.set_source_rgba(0.85, 0.75, 0.3, 0.7); c.set_line_width(10); c.stroke()
    B6.kulube_isik(c, 540, 1300, 0.3 + 0.7 * p, 1100, 0.86)
    O.isik_parla(c, 540, 1250, 400 + 500 * p, (1, 0.78, 0.45), 0.2 + 0.3 * p)
    a = ramp(u, 0.6, 0.9)
    if a > 0:
        M.altyazi(c, "HAYRİ'NİN 34 GECESİ KALDI.", 1720, "#ffd23f", a=a, boyut=46)


def set_telefon(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#3a2718")[:3]); c.fill()
    for j in range(9):
        c.move_to(0, j * 230 + 40); c.line_to(W, j * 230 + 40); c.set_source_rgba(0, 0, 0, 0.4); c.set_line_width(5); c.stroke()
    alt = "Son arama: 3 gün önce" if u < 0.55 else "aranıyor..."
    telefon(c, 540, 1050, 1.9, "ANNEM", alt, (0.75, 0.9, 1.0))
    O.karanlik(c, isiklar=[(540, 700, 700, 0.9)], taban=0.88, renk=(0.02, 0.01, 0.0))
    O.isik_parla(c, 540, 700, 450, (0.6, 0.9, 1), 0.35)


def set_cemil_tel(c, t, u, mod="normal"):
    B.kulube_ic(c, t)
    x, y, s = 540, 1290, 1.9
    ifade = {"normal": "uzgun", "panik": "panik", "sessiz": "saskin"}[mod]
    st = st_cemil(t, ifade, bak=(0.5, 0), eller={"sol": (-120, 380), "sag": (105, -110)})
    if mod == "sessiz":  # kendi sesini hatta duyar; ağzı kapalı
        st["on_ciz"] = None
        st["bob"] = 0.0
    kisi(c, x, y, s, "cemil", st, t)
    hx_, hy_ = st["_el"]["sag"]
    telefon(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.42, "ANNEM", "00:%02d" % int(max(0, t - C["C29"][0] + 2)))
    if mod != "normal":
        M.ter(c, x - 190, y - 540, 1.4, ramp(u, 0, 1.0))
    O.nefes(c, x - 20, y - 150 * s, t, 1.4, 0.6, 1.5)
    B.lamba(c, 920, 1550, 1.0, t)
    O.karanlik(c, isiklar=[(820, 1300, 1100, 0.93)], taban=0.86, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 920, 1580, 650, (1, 0.72, 0.38), 0.28)


def set_anne_tel(c, t, u, yakin=False):
    """Anne mutfakta, gece lambası; telefon kulağında."""
    ev_ic(c, t)
    cerceve_foto(c, 820, 620, 1.0)
    s = 2.6 if yakin else 1.8
    x, y = 520, (1500 if yakin else 1180)
    z = 1 + 0.06 * ease(u / 3)
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    st = st_anne(t, "saskin" if not yakin else "panik", bak=(-0.3, 0) if not yakin else (0.6, 0.2),
                 eller={"sol": (-110, 380), "sag": (100, -110)})
    kisi(c, x, y, s, "anne", st, t)
    hx_, hy_ = st["_el"]["sag"]
    telefon(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.22 * s, "CEMİL", "00:%02d" % int(max(0, t - C["C29"][0] + 2)))
    c.restore()
    gece_isik(c, 560, 800, 900, 0.86, ((820, 620, 260, 0.5),))
    O.isik_parla(c, 560, 700, 500, (1, 0.8, 0.5), 0.12)


def set_koridor(c, t, u):
    """Anne karanlık koridorda yürür; sonda aralık kapının altından soğuk mavi ışık."""
    ev_ic(c, t)
    # koridor perspektifi
    c.move_to(0, 0); c.line_to(380, 600); c.line_to(380, 1300); c.line_to(0, H); c.close_path(); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
    c.move_to(W, 0); c.line_to(700, 600); c.line_to(700, 1300); c.line_to(W, H); c.close_path(); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
    c.rectangle(380, 600, 320, 700); c.set_source_rgb(0.12, 0.1, 0.1); c.fill()
    c.rectangle(470, 700, 150, 600); dol(c, "#3a2a1c", 4)  # uçtaki kapı
    c.rectangle(600, 700, 20, 600); c.set_source_rgba(0.6, 0.75, 1, 0.6); c.fill()  # aralık
    c.rectangle(470, 1290, 150, 10); c.set_source_rgba(0.6, 0.75, 1, 0.7); c.fill()
    p = ease(ramp(u, 0, 1.7))
    s = 1.7 - 0.8 * p
    x, y = 520 + 20 * math.sin(u * 3), 1500 - 280 * p
    st = dict(ifade="endise", bak=(0, -0.3), kirp=False, agiz=0, bob=-8 * abs(math.sin(u * 4)),
              eller={"sol": (-110, 380), "sag": (100, -110)})
    kisi(c, x, y, s, "anne", st, t)
    gece_isik(c, 545, 1000, 600, 0.9, ((610, 1000, 220, 0.8),))


def set_oda(c, t, u):
    """Kapı açılır: yatakta biri. Horoz öter -> kaskatı kesilir -> battaniye kayar -> toynak."""
    ev_ic(c, t)
    yuv(c, 650, 560, 220, 200, 8); dol(c, "#1a2a50", 6)  # pencere: şafak maviliği
    g = cairo.LinearGradient(0, 560, 0, 760)
    g.add_color_stop_rgba(0, 0.2, 0.3, 0.6, 0.6); g.add_color_stop_rgba(1, 0.7, 0.45, 0.35, 0.5 * ramp(t, C["horoz"] - 0.5, C["horoz"] + 1))
    yuv(c, 656, 566, 208, 188, 6); c.set_source(g); c.fill()
    kati = ramp(t, C["kaskati"], C["kaskati"] + 0.08)
    kay = ease(ramp(t, C["toynak"] - 0.3, C["toynak"] + 0.4))
    z = 1 + 0.45 * ease(ramp(t, C["toynak"] - 0.2, C["toynak"] + 0.7))
    c.save(); c.translate(760, 1300); c.scale(z, z); c.translate(-760, -1300)
    yatak(c, 400, 1380, 1.0, t, kati, kay)
    sandalye_bere(c, 940, 1560, 0.75)
    c.restore()
    # kapı açılır
    a = ease(ramp(u, 0, 0.8))
    c.move_to(0, 0); c.line_to(250 - 200 * a, 40 * a); c.line_to(250 - 200 * a, H - 40 * a); c.line_to(0, H); c.close_path()
    dol(c, "#3a2a1c", 5)
    gece_isik(c, 600, 1250, 900, 0.88, ((760, 660, 360, 0.7),))
    if t > C["kaskati"] and t < C["kaskati"] + 0.15:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.12); c.fill()


def set_kalkan(c, t, u):
    """Annenin bakış açısı: yataktaki doğrulur; yüzü karanlıkta, gözler yanar."""
    ev_ic(c, t)
    kalk = ease(ramp(u, 0.1, 1.4))
    z = 1.25 + 0.1 * ease(u / 3)
    c.save(); c.translate(330, 1250); c.scale(z, z); c.translate(-330, -1250)
    # yataktaki "Cemil" doğrulur: kaskatı, gülümseyen, gözleri yanan
    fx, fy, fs = 300, 1660 - 380 * kalk, 1.15
    st = dict(ifade="gulumse", bak=(0.6, 0), kirp=False, agiz=0.0, bob=0, bas_aci=-4 + 10 * ramp(u, 1.6, 2.6),
              eller={"sol": (-110, 380), "sag": (110, 380)})
    c.save(); c.rectangle(0, 0, W, 1370); c.clip()
    kisi(c, fx, fy, fs, "cemil", st, t)
    c.set_source_rgba(0.02, 0.02, 0.05, 0.55); c.rectangle(0, 0, W, 1370); c.fill()
    c.restore()
    yatak(c, 520, 1380, 1.0, t, 1.0, 1.0, kalk)
    sandalye_bere(c, 940, 1560, 0.75)
    c.restore()
    gece_isik(c, 420, 1100, 800, 0.9)
    if kalk > 0.5:
        ga = (kalk - 0.5) / 0.5
        for sx in (-1, 1):
            O.parlayan_goz(c, 330 + (fx - 330) * z + sx * 44 * fs * z + 12, 1250 + (fy - 165 * fs - 1250) * z, 0.9, ga, (1, 0.25, 0.15))


def set_kesik(c, t, u):
    """Telefon ekranı: BAĞLANTI KESİLDİ. Sonra karanlıkta toynak sesi."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
    a = 1 - ramp(u, 1.6, 2.4)
    if a > 0:
        c.save(); c.translate(540, 1000)
        telefon(c, 0, 0, 1.9, "ANNEM", "BAĞLANTI KESİLDİ", (0.9, 0.35, 0.3))
        c.restore()
        O.isik_parla(c, 540, 700, 450, (1, 0.4, 0.3), 0.3 * a)
    O.vinyet(c, 0.9)


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    B6.lamba_buyuk(c, 540, 380, 0.9, t, 1.0, catlak=1.0)
    O.isik_parla(c, 540, 380, 320, (1, 0.72, 0.38), 0.3)
    a = ramp(u, 0.0, 0.3)
    M.altyazi(c, "Karakorşak artık mezarlıkta değil.", 640, "#ff4a3a", a=a, boyut=44)
    sc = 0.7 + 0.3 * ease(ramp(u, 0.3, 0.65))
    c.save(); c.translate(540, 850); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN", 0, -70, 100, (1, 1, 1, ramp(u, 0.3, 0.5)))
    B._buyuk(c, "34 GECESİ KALDI.", 0, 60, 92, (0.9, 0.08, 0.06, ramp(u, 0.3, 0.5)))
    c.restore()
    a = ramp(u, 0.9, 1.3)
    if a > 0:
        M.altyazi(c, "Annen arasa, sen olduğunu", 1110, "#ffffff", a=a, boyut=46)
        M.altyazi(c, "nasıl kanıtlardın? Yorumlara yaz.", 1180, "#ffd23f", a=a, boyut=46)
    a = ramp(u, 1.5, 1.9)
    if a > 0:
        M.altyazi(c, "9. GECE YAKINDA", 1390, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1500, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1730)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kanca": set_kanca, "doldur": set_doldur, "telefon": set_telefon, "cemil_tel": set_cemil_tel,
       "anne_tel": set_anne_tel, "cemil_tel2": lambda c, t, u: set_cemil_tel(c, t, u, "panik"),
       "koridor": set_koridor, "oda": set_oda,
       "anne_yakin": lambda c, t, u: set_anne_tel(c, t, u, yakin=True),
       "cemil_sessiz": lambda c, t, u: set_cemil_tel(c, t, u, "sessiz"),
       "kalkan": set_kalkan, "kesik": set_kesik, "kart": set_kart}


# ================================================================ HUD / yazılar
def saat(t):
    if t < C["koridor"]:
        return "05:41"
    if t < C["horoz"]:
        return "05:42"
    return "05:43"


def hud(c, t):
    m = saat(t)
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 5")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 5")
    c.restore()


RENK = {"A02": "#ffe0c0", "A03": "#ffe0c0", "T07": "#ff4a3a", "F07": "#ff4a3a"}


def altyazilar(c, t):
    if t < 2.6:  # kancada A02'nin son parçası
        a = ramp(t, C["kanca_ses"], C["kanca_ses"] + 0.1)
        if a > 0:
            M.altyazi(c, "\"Odanda uyuyorsun.\"", 1500, "#ffe0c0", a=a, italik=True, boyut=60)
        return
    ak = [k for k in LINES if aktif(t, k, 0.1)]
    if ak:
        k = max(ak, key=lambda q: C[q][0])
        M.altyazi(c, parca(min(t, C[k][0] + C[k][1] - 0.01), k), 1500, RENK.get(k, "#ffffff"),
                  italik=k[0] in "ATF", boyut=56)


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("koridor", "oda", "kalkan", "cemil_tel2", "anne_yakin"):
        r = np.random.default_rng(int(t * 30)).uniform(-3, 3, 2); dx += r[0]; dy += r[1]
    for t_, g in ((0.0, 14), (C["kaskati"], 18), (C["toynak"], 26), (C["kesik"], 30)):
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    egim = {"koridor": 0.02, "oda": -0.02, "kalkan": 0.04}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek != "kart") else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    SET[cek](c, t, u)
    c.restore()
    if cek not in ("kart", "kesik"):
        B.renk_ayar(s, 0.25)
    if cek != "kart":
        O.vinyet(c, 0.72)
        O.gren(c, t, 0.05)
        hud(c, t)
        altyazilar(c, t)
        M.filigran(c, O.FILIGRAN)
    if t < 2.6:
        pul = 1 + 0.06 * math.exp(-t / 0.12) + 0.05 * math.exp(-max(0, t - C["kanca_ses"]) / 0.15) * (t >= C["kanca_ses"])
        a = 1 - ramp(t, 2.3, 2.6)
        c.save(); c.translate(540, 470); c.scale(pul, pul)
        B._buyuk(c, "ANNEMİ ARADIM.", 0, -60, 82, (1, 1, 1, a))
        B._buyuk(c, "\"ODANDA UYUYORSUN\" DEDİ.", 0, 50, 52, (0.92, 0.06, 0.05, a))
        c.restore()
    gl = 0.0
    for t_, d, g in ((0.0, 0.1, 0.5), (C["toynak"], 0.25, 0.8), (C["kesik"], 0.3, 0.9), (C["T07"][0], 0.15, 0.4)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
def horoz():
    """Uzakta tek horoz: 'ü-ü-rü-üüü' — dört hece, formantlı testere dalga, yankı."""
    sure = [(0.14, 620, 700), (0.12, 720, 760), (0.16, 760, 820), (0.75, 860, 600)]
    parcalar = []
    for d, f0, f1 in sure:
        n = int(d * SR); tt = np.arange(n) / SR
        f = np.linspace(f0, f1, n) * (1 + 0.02 * np.sin(2 * np.pi * 28 * tt))
        ph = np.cumsum(f) / SR
        saw = 2 * (ph % 1) - 1
        x = S.bp(saw, 700, 1300) * 0.8 + S.bp(saw, 1800, 3200) * 0.5 + S.bp(saw, 3500, 5000) * 0.15
        env = np.minimum(tt / 0.015, 1) * np.clip((d - tt) / 0.04, 0, 1)
        parcalar.append(x * env)
        parcalar.append(np.zeros(int(0.03 * SR)))
    x = np.concatenate(parcalar)
    x = S.lp(x, 4500)
    out = np.zeros(len(x) + int(0.9 * SR))
    out[:len(x)] += x
    for gec, g in ((0.18, 0.35), (0.42, 0.2), (0.7, 0.1)):
        i = int(gec * SR); out[i:i + len(x)] += S.lp(x, 2500) * g
    return out / (np.abs(out).max() + 1e-9) * 0.6


def cevir_sesi():
    """Eski telefon çağrı tonu: 425 Hz, 1 sn açık 3 sn kapalı (kısa)."""
    n = int(1.0 * SR); tt = np.arange(n) / SR
    return S.bp(np.sin(2 * np.pi * 425 * tt), 300, 3400) * 0.3 * np.minimum(tt / 0.01, 1) * np.clip((1.0 - tt) / 0.02, 0, 1)


def kesik_bip():
    out = []
    for _ in range(3):
        n = int(0.18 * SR); tt = np.arange(n) / SR
        out.append(np.sin(2 * np.pi * 480 * tt) * 0.3); out.append(np.zeros(int(0.12 * SR)))
    return np.concatenate(out)


def yag_dok(d):
    n = int(d * SR); r = np.random.default_rng(19); tt = np.arange(n) / SR
    g = S.bp(r.standard_normal(n), 400, 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * tt))
    return g * 0.4 * np.sin(np.pi * tt / d)


def toynak_tak(m, a_, b_):
    t = a_
    while t < b_:
        m.put(m.sfx, B3.toynak_ses(0.9), t, 0.8)
        t += 0.55


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 47, 1.0), 0.0, 0.9)
    m.put(m.muz, B7mus(TOPLAM), 0.0, 1.0)
    # kanca: telefon hattından annenin "Odanda uyuyorsun."u
    x = vox("A02"); b = bosluklar()["A02"]
    i0 = int((b[-1][1] - 0.05) * SR)
    m.ses(x[i0:], C["kanca_ses"], 1.0)
    m.put(m.sfx, B.vurgu(2.2, 1.2), 0.0, 1.1)
    m.put(m.sfx, B3.hirilti(2.2), 0.2, 0.25)  # yatakta nefes
    m.put(m.sfx, yag_dok(1.3), C["doldur"] + 0.05, 0.9)
    m.put(m.sfx, B6.alev_kukre(1.0), C["doldur"] + 0.6, 0.8)
    m.put(m.sfx, B3.klik(), C["telefon"] + 0.1, 0.8)
    m.put(m.sfx, cevir_sesi()[:int(0.5 * SR)], C["telefon"] + 0.5, 0.7)
    for t0, cek in CEK[1:]:
        if cek not in ("kart", "kesik", "cemil_tel2", "anne_yakin", "cemil_sessiz"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.35)
    m.put(m.sfx, B3.kalp_hiz(80, 150, C["kesik"] - C["A02"][0]), C["A02"][0], 0.7)
    # koridor: adımlar + gıcırtı
    tt = C["koridor"] + 0.1
    while tt < C["oda"]:
        m.put(m.sfx, B.adim(0.6), tt, 0.6); tt += 0.55
    m.put(m.sfx, B5.gicirti(0.9), C["oda"], 0.8, -0.3)
    m.put(m.sfx, B3.hirilti(1.2), C["oda"] + 0.2, 0.4)
    m.put(m.sfx, horoz(), C["horoz"], 1.0, 0.35)
    m.put(m.sfx, B.vurgu(1.4, 0.8), C["kaskati"], 0.8)
    m.put(m.sfx, B.vurgu(2.0, 1.2), C["toynak"], 1.1)
    m.put(m.sfx, B3.toynak_ses(1.2), C["toynak"] + 0.05, 1.0)
    m.put(m.sfx, B3.yukselen(C["kesik"] - C["T07"][0]), C["T07"][0], 0.55)
    m.put(m.sfx, kesik_bip(), C["kesik"] + 0.05, 0.9)
    m.put(m.sfx, B.vurgu(2.0, 1.0), C["kesik"], 0.9)
    toynak_tak(m, C["kesik"] + 1.0, KART - 0.3)
    m.put(m.sfx, B.vurgu(2.2, 0.6), KART, 0.6)
    B3.sessiz(m, C["horoz"] - 0.4, C["horoz"] + 0.3, 0.15, 0.3)
    B3.sessiz(m, C["kesik"] + 0.6, C["F07"][0], 0.3, 0.6)
    for k in LINES:
        m.ses(vox(k), C[k][0], 1.0)
    m.yaz(yol)


def B7mus(d):
    """B6'nın gerilim müziği, bu bölümün zamanına göre."""
    n = int(d * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    tepe, bitis = C["toynak"], C["kesik"]
    tt = 0.0
    while tt < bitis - 0.2:
        hiz = 0.66 - 0.36 * min(1, tt / tepe)
        k = S.lp(S.kick(0.35), 130)
        i = int(tt * SR); j = min(n, i + len(k))
        out[i:j] += k[:j - i] * (0.6 + 0.6 * min(1, tt / tepe))
        tt += hiz
    yay = np.zeros(n)
    for f in (92.5, 98, 138.6, 146.8):
        ph = np.cumsum(f * (1 + 0.003 * np.sin(2 * np.pi * 0.25 * t))) / SR
        yay += 2 * (ph % 1) - 1
    yay = S.lp(yay, 1300) * (0.6 + 0.4 * np.sin(2 * np.pi * 6.5 * t))
    z = np.clip(t / 2.0, 0, 1) * (0.35 + 0.65 * np.clip(t / tepe, 0, 1))
    z *= np.where(t > bitis, np.exp(-(t - bitis) / 0.15), 1.0)
    return out + yay * z * 0.12


if os.path.exists(os.path.join(VP, "bosluk.json")):
    C, CEK, KART, TOPLAM = zaman()
    CEKD = {k: v for v, k in CEK}

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        for f in (vox, bosluklar, zarf):
            f.cache_clear()
        C, CEK, KART, TOPLAM = zaman()
        CEKD = {k: v for v, k in CEK}
        os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
        miks(os.path.join(HERE, "render", "audio.wav"))
        for t0, cek in CEK:
            print(f"{t0:6.2f} {cek}")
        for k in LINES:
            print(k, round(C[k][0], 2), round(C[k][1], 2))
        print(f"kart {KART:.2f} toplam {TOPLAM:.2f}")
    elif cmd == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for t in sys.argv[2:]:
            kare(float(t)).write_to_png(os.path.join(HERE, "kontrol", f"k_{float(t):05.2f}.png"))
    elif cmd == "render":
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B8.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
