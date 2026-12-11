"""Gece Bekçisi – Bölüm 11 "Banyo".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B11.mp4
B10'un devamı: anne banyoya kilitlendi. Buzlu camda bereli siluet, kapı altında toynaklar, dışarıda Cemil'in sesi.
Vuruşlar kesilir; buğulu aynaya "ARKANDAYIM" yazılır. Perdenin ardında, küvetteki suda toynaklar.
Fısıltı (B1 A01'e gönderme): "Anne... dön de bir bak bana." Telefonda Cemil: "DÖNME!" → kesme.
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
import altyazi2 as A2  # noqa: E402
from ortak import M, W, H, dol, kont, elips, yuv, ease, ramp, kisi  # noqa: E402

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402


def _yukle(ad, yol):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


B10 = _yukle("b10bolum_b11", os.path.join(HERE, "..", "b10", "bolum.py"))
B = B10.B
B3 = B10.B3
B8 = B10.B8
B9 = B10.B9

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B10.AF)
AF["cemil_tel"] = ("highpass=f=380,lowpass=f=3300,acompressor=threshold=-26dB:ratio=5:attack=2:release=50,"
                   "aecho=0.8:0.3:20:0.1,volume=1.7")
AF["ense"] = (f"asetrate={int(SR * 0.95)},aresample={SR},atempo=1.053,highpass=f=90,"
              "acompressor=threshold=-28dB:ratio=4,aecho=0.8:0.35:18|45:0.2|0.1,volume=2.0")

LINES = {
    "T12": ("kapi_arkasi10", 1.0, ["Anne...", "Anne... aç.", "Benim."], None),
    "A12": ("anne_ev", 1.08, ["Cemil...", "kapıda yine sen varsın..."], None),
    "C38": ("cemil", 1.1, ["Anne, ben mezarlıktayım!", "Sakın açma!"], None),
    "T13": ("kapi_arkasi10", 1.0, ["Anne...", "telefondaki ben değilim."], None),
    "F09": ("ense", 0.97, ["Anne...", "dön de bir bak bana."], None),
    "C39": ("cemil_tel", 1.0, ["Anne!", "DÖNME!"], None),
}
CEMIL_L = ("C38",)
ANNE_L = ("A12",)


def ses_hazirla():
    B.LINES, B.VP, B.HERE, B.AF = LINES, VP, HERE, AF
    B.ses_hazirla()


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    on = x[np.abs(x) > 0.02 * np.abs(x).max()]
    rms = np.sqrt((on ** 2).mean()) + 1e-9
    x = x * (0.16 / rms)                       # her replik aynı algılanan yükseklikte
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
    at("T12", 0.2); e = son("T12") + 0.35
    C["kanca_son"] = e
    cek(e, "anne_yer")
    at("A12", e + 0.15); e = son("A12") + 0.05
    cek(e, "cemil_kos")
    at("C38", e + 0.1); e = son("C38")
    cek(e, "kapi")
    at("T13", e + 0.25); e = son("T13") + 0.15
    cek(e, "sessizlik")          # vuruşlar kesilir, camdaki siluet yok
    C["damla"] = [e + 0.35, e + 0.95]
    e += 1.4
    cek(e, "ayna")               # ARKANDAYIM
    C["yazi"] = (e + 0.25, e + 2.3)
    e += 3.0
    cek(e, "perde")
    e += 2.1
    cek(e, "arkasi")
    at("F09", e + 0.35); e = son("F09") + 0.1
    cek(e, "telefon")
    at("C39", e + 0.05); e = son("C39")
    cek(e, "don")
    e += 1.05
    cek(e, "yuz")                # JUMP SCARE: yaratık yüzü ekrana çarpar
    C["kesik"] = e + 0.8
    cek(C["kesik"], "siyah")
    kart = C["kesik"] + 0.6
    cek(kart, "kart")
    return C, CEK, kart, kart + 4.4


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


def st_anne(t, ifade="uzgun", **kw):
    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.27) % 1.0) < 0.04, bob=2 * math.sin(t * 3))
    st.update(kw)
    return B10.korku_agzi(st, agiz_l(t, ANNE_L), "anne")


# ================================================================ banyo
FAYANS = (0.78, 0.82, 0.8)


def floresan(t):
    """Titrek floresan: çoğu zaman sabit, arada kısa sönmeler."""
    r = np.random.default_rng(int(t * 12))
    return 0.35 if r.random() < 0.08 else 1.0


def fayans_duvar(c, x0, y0, x1, y1, boy=90, renk=FAYANS, isik=1.0):
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source_rgb(*[v * isik for v in renk]); c.fill()
    for x in np.arange(x0, x1, boy):
        c.move_to(x, y0); c.line_to(x, y1); c.set_source_rgba(0.35, 0.4, 0.38, 0.55); c.set_line_width(3); c.stroke()
    for y in np.arange(y0, y1, boy):
        c.move_to(x0, y); c.line_to(x1, y); c.set_source_rgba(0.35, 0.4, 0.38, 0.55); c.set_line_width(3); c.stroke()
    rng = np.random.default_rng(int(x0 + y0) % 97)
    for _ in range(8):  # küf lekeleri
        elips(c, rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(20, 60), rng.uniform(10, 30))
        c.set_source_rgba(0.2, 0.25, 0.18, 0.18); c.fill()


def fayans_zemin(c, y0, isik=1.0):
    """Perspektifli zemin fayansı."""
    c.rectangle(-200, y0, W + 400, H - y0 + 200); c.set_source_rgb(0.55 * isik, 0.58 * isik, 0.56 * isik); c.fill()
    for k in range(-8, 18):
        c.move_to(540 + (k - 5) * 70, y0); c.line_to(540 + (k - 5) * 260, H + 200)
        c.set_source_rgba(0.25, 0.28, 0.27, 0.6); c.set_line_width(3); c.stroke()
    yy, d = y0, 30
    while yy < H + 200:
        c.move_to(-200, yy); c.line_to(W + 200, yy); c.set_source_rgba(0.25, 0.28, 0.27, 0.6); c.set_line_width(3); c.stroke()
        yy += d; d *= 1.35


def siluet(c, x, y, s, a, t, egik=0.0, goz=1.0):
    """Buzlu camın ardındaki bereli siluet: bulanık kara kafa, cama yapışmış avuçlar, kırmızı göz parıltısı."""
    if a <= 0.01:
        return
    c.save(); c.translate(x, y); c.rotate(egik); c.scale(s, s)
    for k, r in enumerate((1.25, 1.12, 1.0)):  # bulanıklık: iç içe yumuşak katmanlar
        al = a * (0.22 if k < 2 else 0.75)
        c.save(); c.scale(r, r)
        elips(c, 0, 0, 150, 175); c.set_source_rgba(0.04, 0.04, 0.06, al); c.fill()          # kafa
        c.move_to(-165, -60); c.curve_to(-180, -300, 180, -300, 165, -60); c.close_path()       # bere
        c.set_source_rgba(0.1, 0.02, 0.03, al); c.fill()
        elips(c, 0, -285, 36, 30); c.set_source_rgba(0.1, 0.02, 0.03, al); c.fill()
        c.move_to(-260, 200); c.curve_to(-200, 140, 200, 140, 260, 200); c.line_to(320, 700); c.line_to(-320, 700); c.close_path()
        c.set_source_rgba(0.04, 0.04, 0.06, al); c.fill()                                       # omuzlar
        for sx in (-1, 1):                                                                    # avuçlar
            elips(c, sx * 260, -40, 62, 78); c.set_source_rgba(0.06, 0.05, 0.06, al); c.fill()
            for f in range(4):
                c.save(); c.translate(sx * (225 + f * 24), -100); c.rotate(sx * (-0.15 + f * 0.1))
                yuv(c, -12, -130, 24, 130, 12); c.set_source_rgba(0.06, 0.05, 0.06, al); c.fill(); c.restore()
        c.restore()
    if goz > 0:
        for sx in (-1, 1):
            O.isik_parla(c, sx * 55, -10, 70, (1, 0.1, 0.05), 0.45 * a * goz)
            elips(c, sx * 55, -10, 9, 6); c.set_source_rgba(1, 0.25, 0.15, a * goz); c.fill()
    c.restore()


def banyo_kapisi(c, t, x, y, w, h, sars=0.0, sil=1.0, egik=0.0, goz=1.0, gol_toy=None, isik_alt=1.0, kol_aci=0.0):
    """Banyo kapısı (içeriden): krem boyalı, üstte buzlu cam; camda siluet; altında ışık aralığı."""
    dx = sars
    c.rectangle(x - 30, y - 30, w + 60, h + 30); dol(c, "#8f8a7c", 6)
    c.rectangle(x + dx, y, w, h); dol(c, "#d8d2c0", 6)
    gx, gy, gw, gh = x + dx + w * 0.14, y + h * 0.07, w * 0.72, h * 0.42
    # buzlu cam: koridor ışığı arkadan
    g = cairo.LinearGradient(0, gy, 0, gy + gh)
    g.add_color_stop_rgb(0, 0.62, 0.66, 0.72); g.add_color_stop_rgb(1, 0.45, 0.5, 0.58)
    c.rectangle(gx, gy, gw, gh); c.set_source(g); c.fill()
    c.save(); c.rectangle(gx, gy, gw, gh); c.clip()
    siluet(c, gx + gw / 2, gy + gh * 0.52, gw / 760, sil, t, egik, goz)
    rng = np.random.default_rng(3)  # buzlu cam dokusu
    for _ in range(260):
        elips(c, rng.uniform(gx, gx + gw), rng.uniform(gy, gy + gh), 6, 6); c.set_source_rgba(1, 1, 1, 0.07); c.fill()
    c.restore()
    c.rectangle(gx, gy, gw, gh); kont(c, 8, (0.3, 0.28, 0.24))
    c.rectangle(x + dx + w * 0.14, y + h * 0.6, w * 0.72, h * 0.3); kont(c, 5, (0.55, 0.5, 0.42))
    kx, ky = x + dx + w * 0.86, y + h * 0.53                                          # kol (kapı kolu)
    c.save(); c.translate(kx, ky); c.rotate(kol_aci)
    yuv(c, -w * 0.2, -9, w * 0.2 + 10, 18, 8); dol(c, "#b8ad80", 3)
    c.restore()
    elips(c, kx, ky, 20, 20); dol(c, "#a89a6a", 3)
    c.rectangle(x + dx + w * 0.8, y + h * 0.5, 50, 16); dol(c, "#8a8a8a", 2)          # sürgü kilit
    # alt aralık
    c.rectangle(x, y + h - 4, w, 12); c.set_source_rgba(0.85, 0.88, 0.8, 0.9 * isik_alt); c.fill()
    if gol_toy is not None:
        for px in (x + w * 0.35, x + w * 0.62):
            k = gol_toy
            for sx in (-1, 1):
                bx = px + sx * (14 + 6 * k)
                c.move_to(bx - 18, y + h + 8); c.line_to(bx + sx * 3, y + h - 6); c.line_to(bx + 18, y + h + 8); c.close_path()
                c.set_source_rgb(0.02, 0.02, 0.02); c.fill()


def isik_kat(c, t, x, y, r=900, taban=0.86, ekle=()):
    f = floresan(t)
    O.karanlik(c, isiklar=[(x, y, r, 0.92 * f)] + list(ekle), taban=taban if f > 0.5 else 0.95, renk=(0.0, 0.01, 0.02))


def kuvet(c, x, y, w, h, su_kirmizi=0.0):
    yuv(c, x, y, w, h, 40); dol(c, "#e8e6de", 6)
    yuv(c, x + 20, y + 10, w - 40, 60, 16)
    c.set_source_rgb(0.25 + 0.4 * su_kirmizi, 0.3 * (1 - 0.8 * su_kirmizi), 0.33 * (1 - 0.8 * su_kirmizi)); c.fill()


def perde(c, x, y, w, h, t, golge=0.0, dalga=1.0, ac=0.0, toynak=0.0):
    """Yarı saydam duş perdesi; ardında uzun bir gölge; altında suda toynaklar."""
    c.rectangle(x - 20, y - 30, w + 40, 16); dol(c, "#a0a0a0", 3)   # çubuk
    for k in range(9):
        elips(c, x + k * w / 8, y - 22, 12, 14); c.set_source_rgb(0.6, 0.6, 0.62); c.set_line_width(4); c.stroke()
    pw = w * (1 - 0.45 * ac)
    if golge > 0:  # perdenin arkasındaki uzun beden
        c.save(); c.rectangle(x, y, pw, h); c.clip()
        gx = x + pw * 0.45
        c.move_to(gx - 120, y + h); c.curve_to(gx - 140, y + 600, gx - 110, y + 330, gx - 80, y + 260)
        c.curve_to(gx - 120, y + 120, gx - 100, y - 10, gx, y - 10); c.curve_to(gx + 100, y - 10, gx + 120, y + 120, gx + 80, y + 260)
        c.curve_to(gx + 110, y + 330, gx + 140, y + 600, gx + 120, y + h); c.close_path()
        c.set_source_rgba(0.01, 0.01, 0.02, 0.95 * golge); c.fill()
        # bere tepeciği + uzun parmaklar perdeye değiyor
        elips(c, gx, y - 30, 26, 22); c.set_source_rgba(0.02, 0.02, 0.03, 0.75 * golge); c.fill()
        for k in range(4):
            c.move_to(gx + 120 + k * 18, y + 420); c.line_to(gx + 135 + k * 20, y + 600)
            c.set_source_rgba(0.02, 0.02, 0.03, 0.7 * golge); c.set_line_width(10); c.set_line_cap(1); c.stroke()
        c.restore()
    c.move_to(x, y)
    for j in range(13):
        c.line_to(x + j * pw / 12, y + 12 * math.sin(j * 1.3 + t * dalga))
    for j in range(12, -1, -1):
        c.line_to(x + j * pw / 12 + 10 * math.sin(j + t * 0.8 * dalga), y + h + 8 * math.sin(j * 0.9 + t * dalga))
    c.close_path(); c.set_source_rgba(0.82, 0.86, 0.84, 0.55); c.fill_preserve(); kont(c, 4, (0.5, 0.52, 0.5))
    for j in range(1, 12):  # kıvrım çizgileri
        xx = x + j * pw / 12
        c.move_to(xx, y + 10); c.line_to(xx + 6 * math.sin(j + t), y + h)
        c.set_source_rgba(0.5, 0.55, 0.52, 0.35); c.set_line_width(4); c.stroke()
    if toynak > 0:  # perdenin altından suda iki yarık toynak
        for px in (x + pw * 0.36, x + pw * 0.6):
            elips(c, px, y + h + 60, 110, 22); c.set_source_rgba(0.45, 0.02, 0.04, 0.8 * toynak); c.fill()  # kan halkası
            c.move_to(px - 46, y + h - 30); c.curve_to(px - 40, y + h + 5, px - 30, y + h + 20, px - 32, y + h + 40)
            c.line_to(px + 32, y + h + 40); c.curve_to(px + 30, y + h + 20, px + 40, y + h + 5, px + 46, y + h - 30)
            c.close_path(); c.set_source_rgba(0.04, 0.03, 0.03, toynak); c.fill()                     # incelen kara bacak
            for sx in (-1, 1):
                bx = px + sx * 22
                c.move_to(bx - 26, y + h + 60); c.curve_to(bx - 26, y + h + 10, bx + 24, y + h + 10, bx + 26, y + h + 60)
                c.close_path(); c.set_source_rgba(0.02, 0.02, 0.02, toynak); c.fill_preserve()
                c.set_source_rgba(0.5, 0.55, 0.6, 0.6 * toynak); c.set_line_width(3); c.stroke()


# ================================================================ setler
def set_kanca(c, t, u):
    """KANCA (yazısız): önde annenin yüzü, eli ağzında, telefon ışığında ağlıyor.
    Arkasında banyo kapısı: buzlu camda kırmızı gözlü siluet, kol deli gibi sallanıyor, altında toynaklar."""
    v = B10.vurus_egrisi(t, 0.5)
    sars_kol = 0.45 * math.sin(t * 38) * (0.6 + 0.4 * math.sin(t * 7)) if t < C["kanca_son"] - 0.6 else 0.0
    z = 1.0 + 0.1 * ease(u / 3.0) + 0.025 * v
    c.save(); c.translate(400, 900); c.scale(z, z); c.translate(-400, -900)
    fayans_duvar(c, -300, -300, W + 300, 1380)
    fayans_zemin(c, 1380)
    banyo_kapisi(c, t, 40, 180, 560, 1200, sars=5 * v, sil=1.0, egik=0.04 * math.sin(t * 2) + 0.25 * ease(ramp(u, 1.6, 2.4)),
                 goz=0.85 + 0.15 * math.sin(t * 9), gol_toy=1.0, kol_aci=sars_kol - 0.05)
    for px in (40 + 560 * 0.35, 40 + 560 * 0.62):   # kapı altından uzanan toynak gölgeleri
        for sx in (-1, 1):
            bx = px + sx * 18 + 3 * math.sin(t * 7)
            yay = (bx - 400) * 1.4
            c.move_to(bx - 9, 1390); c.line_to(bx + 9, 1390); c.line_to(bx + 45 + yay, H + 100); c.line_to(bx - 45 + yay, H + 100)
            c.close_path(); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.restore()
    # ön plan: anne
    z2 = 1.0 + 0.06 * ease(u / 3.0)
    c.save(); c.translate(760, 1500); c.scale(z2, z2); c.translate(-760, -1500)
    x, y, s = 690, 1830, 2.45
    tit = 3 * math.sin(t * 31)
    ten = M.KARAKTER["anne"]["ten"]

    def el_agiz(cc):  # titreyen el ağzını kapatıyor
        cc.save(); cc.translate(18 + 2 * math.sin(t * 40), -78); cc.rotate(-0.2)
        elips(cc, 0, 0, 62, 44); dol(cc, ten, 4)
        for k in range(4):
            yuv(cc, -70 + k * 34, -30, 30, 78, 14); dol(cc, ten, 3.5)
        cc.restore()
    st = st_anne(t, "panik", kirp=False, bak=(-0.9, -0.35), bas_aci=8, bob=tit, on_ciz=el_agiz,
                 eller={"sol": (-150, 120), "sag": (140, 200)})
    kisi(c, x + tit, y, s, "anne", st, t)
    for k in range(2):   # gözyaşı izleri
        c.move_to(x - 110 * s / 2.75 + k * 230 * s / 2.75, y - 125 * s); c.curve_to(x - 115 * s / 2.75 + k * 230 * s / 2.75, y - 90 * s,
                                                                                   x - 105 * s / 2.75 + k * 230 * s / 2.75, y - 70 * s,
                                                                                   x - 112 * s / 2.75 + k * 230 * s / 2.75, y - 40 * s)
        c.set_source_rgba(0.6, 0.85, 1, 0.7); c.set_line_width(7); c.stroke()
    c.save(); c.translate(300, 1690); c.rotate(-0.18)   # titreyen elde telefon: oğlu arıyor
    elips(c, 0, 150, 115, 120); dol(c, ten, 5)
    B10.telefon_ekran(c, 0, 0, 0.55, t + 20, "CEMİL", "arıyor...")
    c.restore()
    c.restore()
    O.karanlik(c, isiklar=[(230, 560, 430, 0.85), (690, 1420, 620, 0.9), (300, 1640, 280, 0.9)], taban=0.88,
               renk=(0.0, 0.01, 0.02))
    O.isik_parla(c, 380, 1550, 560, (0.55, 0.95, 0.6), 0.25)   # telefon ışığı yüze
    O.isik_parla(c, 230, 560, 300, (0.6, 0.7, 0.9), 0.15)


def set_anne_yer(c, t, u):
    """Anne küvetin dibinde, dizleri karnında; telefon kulağında, ağlıyor. Arkada kapalı duş perdesi."""
    z = 1.0 + 0.06 * ease(u / 3)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    fayans_duvar(c, -200, -200, W + 200, 1500, isik=floresan(t) * 0.3 + 0.7)
    fayans_zemin(c, 1500)
    kuvet(c, -100, 1050, 1300, 470)
    perde(c, -80, 120, 1250, 940, t, golge=0.0, dalga=0.6)
    x, y, s = 560, 1430, 2.0
    st = st_anne(t, "uzgun", bak=(0.3, 0.2), bas_aci=-6, eller={"sol": (-60, 260), "sag": (100, -110)},
                 bob=4 * abs(math.sin(t * 6)))
    kisi(c, x, y, s, "anne", st, t)
    hx_, hy_ = st["_el"]["sag"]
    B10.telefon_ekran(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.4, t + 20)
    c.restore()
    isik_kat(c, t, 560, 900, 950, 0.84)


def set_cemil_kos(c, t, u):
    """Mezarlıkta koşan Cemil: fener sallanır, arka plan kayar."""
    kay = -420 * u
    B.arka_mezarlik(c, t, 1300, (820, 420), kay=kay)
    B9.zemin_kar(c, 1650); B9.kar_arka(c, t)
    adim = abs(math.sin(u * 9))
    lx, ly = B9.cemil_fenerli(c, t, 540, 1430 - 30 * adim, 2.0, "panik", 1.3, bak=(0.3, 0), bas_aci=-4 + 5 * math.sin(u * 9))
    B9.kar_on(c, t)
    O.karanlik(c, isiklar=[(520, 1050, 900, 0.95), (lx, ly, 500, 0.9)], taban=0.86, renk=(0.0, 0.01, 0.05))
    O.isik_parla(c, 520, 1150, 600, (1, 0.72, 0.38), 0.3)


def set_kapi(c, t, u):
    """Banyo kapısı yakın: camdaki siluet başını yavaşça yana eğer. Ses sakin ve soğuk."""
    z = 1.25 + 0.1 * ease(u / 3)
    c.save(); c.translate(540, 760); c.scale(z, z); c.translate(-540, -760)
    fayans_duvar(c, -200, -200, W + 200, 1560)
    banyo_kapisi(c, t, 200, 330, 680, 1240, sil=1.0, egik=0.35 * ease(u / 2.2), goz=1.0)
    c.restore()
    isik_kat(c, t, 540, 760, 950, 0.82, ((540, 660, 420, 0.8),))


def set_sessizlik(c, t, u):
    """Vuruşlar biter. Camda kimse yok. Kapı altındaki ışık bozulmamış. Tam sessizlik."""
    c.save(); c.translate(540, 760); c.scale(1.35, 1.35); c.translate(-540, -760)
    fayans_duvar(c, -200, -200, W + 200, 1560)
    banyo_kapisi(c, t, 200, 330, 680, 1240, sil=0.0, goz=0.0)
    c.restore()
    isik_kat(c, t, 540, 760, 950, 0.84, ((540, 660, 420, 0.8),))


def ayna_ciz(c, t, x, y, w, h, yazi_p=0.0, yansima=1.0):
    """Buğulu ayna; görünmez parmak 'ARKANDAYIM' yazar, harflerden damlalar süzülür."""
    yuv(c, x - 24, y - 24, w + 48, h + 48, 16); dol(c, "#9aa0a0", 6)
    c.save(); c.rectangle(x, y, w, h); c.clip()
    # yansıma: karanlık banyo, annenin başı (altta), arkasında perde
    c.rectangle(x, y, w, h); c.set_source_rgb(0.2, 0.24, 0.26); c.fill()
    perde(c, x - 40, y + 40, w + 80, h, t, golge=0.6, dalga=0.4)
    st = dict(ifade="saskin", bak=(0, -0.2), kirp=False, agiz=0, bob=0)
    kisi(c, x + w * 0.5, y + h + 260, 1.6, "anne", st, t)
    # buğu
    c.rectangle(x, y, w, h); c.set_source_rgba(0.82, 0.85, 0.86, 0.86); c.fill()
    rng = np.random.default_rng(5)
    for _ in range(120):
        elips(c, rng.uniform(x, x + w), rng.uniform(y, y + h), rng.uniform(2, 6), rng.uniform(2, 6))
        c.set_source_rgba(1, 1, 1, 0.25); c.fill()
    c.restore()
    # yazı: harf harf silinmiş buğu (altındaki karanlık yansıma görünür)
    metin = "ARKANDAYIM"
    n = len(metin)
    harf = yazi_p * n
    if harf > 0:
        c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(118)
        top = c.text_extents(metin).x_advance
        k = min(1.0, (w - 60) / top)
        c.translate(x + w / 2 - top * k / 2, y + h * 0.42); c.scale(k, k)
        xx = 0
        for i, ch in enumerate(metin):
            e = c.text_extents(ch)
            if i < harf:
                a = min(1.0, harf - i)
                c.move_to(xx + 4 * math.sin(i * 1.7), 6 * math.sin(i * 2.3))
                c.text_path(ch); c.set_source_rgba(0.12, 0.14, 0.16, 0.95 * a); c.fill()
                d = max(0.0, (t - C["yazi"][0]) - i * 0.2)  # damla
                if d > 0:
                    dy = min(160, 90 * d)
                    c.move_to(xx + e.x_advance * 0.4, 10); c.line_to(xx + e.x_advance * 0.4, 10 + dy)
                    c.set_source_rgba(0.12, 0.14, 0.16, 0.8 * a); c.set_line_width(7); c.stroke()
                    elips(c, xx + e.x_advance * 0.4, 14 + dy, 7, 10); c.set_source_rgba(0.12, 0.14, 0.16, 0.8 * a); c.fill()
            xx += e.x_advance
        c.restore()


def set_ayna(c, t, u):
    z = 1.0 + 0.12 * ease(u / 3) + 0.22 * ease(ramp(t, C["yazi"][1], C["yazi"][1] + 0.12))
    c.save(); c.translate(540, 820); c.scale(z, z); c.translate(-540, -820)
    fayans_duvar(c, -200, -200, W + 200, H + 200)
    p = ramp(t, C["yazi"][0], C["yazi"][1])
    ayna_ciz(c, t, 110, 380, 860, 1040, p)
    # lavabo
    yuv(c, 160, 1480, 760, 160, 40); dol(c, "#e8e6de", 5)
    c.restore()
    isik_kat(c, t, 540, 900, 1000, 0.8)


def set_perde(c, t, u):
    """Alçak açı: perdenin ardında uzun bir gölge; altında suda iki toynak; su kırmızılaşıyor."""
    z = 1.05 + 0.1 * ease(u / 2.1)
    c.save(); c.translate(540, 1200); c.scale(z, z); c.translate(-540, -1200)
    fayans_duvar(c, -200, -200, W + 200, 1600, isik=0.85)
    fayans_zemin(c, 1600, 0.8)
    perde(c, -40, 80, 1160, 1220, t, golge=ease(ramp(u, 0.0, 0.6)), dalga=0.5, toynak=1.0)
    kuvet(c, -60, 1340, 1200, 330, su_kirmizi=ramp(u, 0.3, 1.6))
    # annenin ensesi (sağ alt, ön plan)
    c.push_group()
    elips(c, 980, 1850, 260, 300); c.set_source_rgb(0.1, 0.07, 0.05); c.fill()
    c.pop_group_to_source(); c.paint_with_alpha(0.95)
    c.restore()
    isik_kat(c, t, 540, 1100, 1000, 0.8, ((540, 1350, 500, 0.8),))


def set_arkasi(c, t, u):
    """Yakın: annenin yüzü; omzunun üstünde perdenin kenarını kavrayan uzun tırnaklı soluk el."""
    fayans_duvar(c, -200, -200, W + 200, H + 200, isik=0.6)
    perde(c, -100, -100, 700, 2200, t, golge=0.9, dalga=0.3)
    z = 1.0 + 0.1 * ease(u / 2.5)
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    # el: perde kenarını kavrar
    el_a = ease(ramp(u, 0.2, 1.0))
    if el_a > 0:
        c.push_group()
        elips(c, 330, 860, 85, 110); c.set_source_rgb(0.66, 0.68, 0.66); c.fill_preserve(); kont(c, 5, (0.1, 0.1, 0.1))
        for k in range(4):
            fx, fy = 360, 770 + k * 55
            c.move_to(fx, fy); c.curve_to(fx + 90, fy - 30, fx + 170, fy - 10, fx + 210, fy + 30)
            c.set_source_rgb(0.1, 0.1, 0.1); c.set_line_width(40); c.set_line_cap(1); c.stroke()
            c.move_to(fx, fy); c.curve_to(fx + 90, fy - 30, fx + 170, fy - 10, fx + 210, fy + 30)
            c.set_source_rgb(0.66, 0.68, 0.66); c.set_line_width(30); c.stroke()
            c.move_to(fx + 200, fy + 22); c.line_to(fx + 270, fy + 80); c.line_to(fx + 212, fy + 44); c.close_path()
            c.set_source_rgb(0.04, 0.03, 0.03); c.fill()
        c.pop_group_to_source(); c.paint_with_alpha(el_a)
    fark = t >= C["F09"][0] + 0.6
    st = st_anne(t, "saskin" if fark else "uzgun", kirp=False, bak=(-0.7, -0.1) if fark else (0.2, 0.2),
                 eller={"sol": (-90, 330), "sag": (90, 330)}, bas_aci=3)
    kisi(c, 680, 1560, 2.7, "anne", st, t)
    if fark:
        M.ter(c, 940, 840, 1.6, 1.0)
    c.restore()
    O.karanlik(c, isiklar=[(700, 1150, 760, 0.95), (470, 860, 380, 0.85 * el_a)], taban=0.9, renk=(0.0, 0.0, 0.02))
    # kulağın dibinde kırmızı göz parıltısı
    O.parlayan_goz(c, 360, 560, 0.9, 0.6 * ease(ramp(u, 0.6, 1.4)), (1, 0.2, 0.12))


def set_telefon(c, t, u):
    """Yerde titreyen telefon ekranı: CEMİL bağırıyor."""
    fayans_zemin(c, -200, 0.7)
    r = np.random.default_rng(int(t * 30)).uniform(-6, 6, 2)
    c.save(); c.translate(540 + r[0], 980 + r[1]); c.rotate(-0.15)
    B10.telefon_ekran(c, 0, 0, 2.2, t + 20, "CEMİL", "00:%02d" % (41 + int(u)))
    c.restore()
    O.karanlik(c, isiklar=[(540, 700, 700, 0.95)], taban=0.88, renk=(0.0, 0.01, 0.02))
    O.isik_parla(c, 540, 700, 500, (0.55, 0.95, 0.6), 0.25)


def set_don(c, t, u):
    """Anne başını yavaşça çevirir; perde açılmaya başlar → kesme."""
    p = ease(ramp(u, 0.0, 1.25))
    fayans_duvar(c, -200, -200, W + 200, H + 200, isik=0.6)
    perde(c, -100, -100, 700, 2200, t, golge=1.0, dalga=0.3, ac=0.5 * p)
    if p > 0.3:  # perde aralığından kara bir boşluk ve iki göz
        a = ramp(p, 0.3, 0.9)
        c.rectangle(-100 + 700 * (1 - 0.22 * p), -100, 700 * 0.22 * p + 40, 2200); c.set_source_rgba(0, 0, 0, a); c.fill()
        O.parlayan_goz(c, 520, 620, 1.1, a, (1, 0.2, 0.12))
    z = 1.08 + 0.1 * p
    c.save(); c.translate(540, 1100); c.scale(z, z); c.translate(-540, -1100)
    st = st_anne(t, "panik", kirp=False, bak=(-1.0, -0.1), bas_aci=-28 * p, eller={"sol": (-90, 330), "sag": (90, 330)})
    kisi(c, 700 - 40 * p, 1560, 2.7, "anne", st, t)
    c.restore()
    O.karanlik(c, isiklar=[(700, 1150, 760, 0.95), (520, 620, 300, 0.5 * p)], taban=0.9, renk=(0.0, 0.0, 0.02))


def set_yuz(c, t, u):
    """Jump scare: kara zeminde kırmızı flaş; yaratık yüzü ekrana çarpar, titrer."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.05, 0.0, 0.0); c.fill()
    fl = math.exp(-u / 0.08)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0.9, 0.05, 0.02, 0.55 * fl); c.fill()
    z = 1.85 - 0.25 * math.exp(-u / 0.06) + 0.08 * u
    r = np.random.default_rng(int(t * 60)).uniform(-14, 14, 2)
    O.sahte_yuz(c, 540 + r[0], 1020 + r[1], z)
    O.cam_el(c, 90, 1250, 1.3, -0.35, 1)
    O.cam_el(c, 990, 1250, 1.3, 0.35, -1)


def set_siyah(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    B9.kar(c, t, 0, W, 40, 21, 120, 5, 0.35, 80)
    O.parlayan_goz(c, 540, 380, 1.3, 0.8 + 0.2 * math.sin(t * 3), (1, 0.2, 0.12))
    a = ramp(u, 0.0, 0.3)
    M.altyazi(c, "KURAL 2: Biri adını seslenirse arkana dönme.", 620, "#ff4a3a", a=a, boyut=40)
    sc = 0.7 + 0.3 * ease(ramp(u, 0.3, 0.65))
    c.save(); c.translate(540, 830); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN", 0, -70, 100, (1, 1, 1, ramp(u, 0.3, 0.5)))
    B._buyuk(c, "29 GECESİ KALDI.", 0, 60, 92, (0.9, 0.08, 0.06, ramp(u, 0.3, 0.5)))
    c.restore()
    a = ramp(u, 0.9, 1.3)
    if a > 0:
        M.altyazi(c, "Annem dönmeli mi?", 1100, "#ffffff", a=a, boyut=54)
        M.altyazi(c, "EVET ya da HAYIR yaz.", 1180, "#ffd23f", a=a, boyut=48)
    a = ramp(u, 1.5, 1.9)
    if a > 0:
        M.altyazi(c, "12. GECE YAKINDA", 1390, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1500, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1730)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kanca": set_kanca, "anne_yer": set_anne_yer, "cemil_kos": set_cemil_kos, "kapi": set_kapi,
       "sessizlik": set_sessizlik, "ayna": set_ayna, "perde": set_perde, "arkasi": set_arkasi,
       "telefon": set_telefon, "don": set_don, "yuz": set_yuz, "siyah": set_siyah, "kart": set_kart}


# ================================================================ HUD / yazılar
def hud(c, t):
    m = "03:14"
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 11")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 11")
    c.restore()


VURGU = {"C": (1.0, 0.55, 0.1), "A": (1.0, 0.82, 0.25), "T": (1.0, 0.22, 0.15), "F": (1.0, 0.22, 0.15)}


@functools.lru_cache(None)
def hiz():
    return json.load(open(os.path.join(VP, "hizalama.json")))


def altyazilar(c, t, cek):
    y = 930 if cek == "kanca" else min(A2.Y, 1300)
    ak = [k for k in LINES if aktif(t, k, 0.4)]
    for k in sorted(ak, key=lambda q: -C[q][0]):
        if A2.ciz(c, t, C[k][0], hiz()[k]["kelimeler"], VURGU[k[0]], y=y):
            return


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 3 * math.sin(t * 1.3), 2 * math.sin(t * 1.7 + 1)
    if cek in ("kanca", "cemil_kos", "telefon", "don"):
        r = np.random.default_rng(int(t * 30)).uniform(-4, 4, 2); dx += r[0]; dy += r[1]
    for t_, g in ((0.0, 28), (C["yazi"][1], 22), (C["perde"], 20), (C["telefon"], 16), (C["yuz"], 40), (C["kesik"], 24)):
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    if cek == "kanca":
        v = B10.vurus_egrisi(t, 0.55); dx += 7 * v * math.sin(t * 90); dy += 5 * v
    egim = {"kapi": 0.02, "arkasi": -0.025, "don": -0.04}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek not in ("kart", "siyah", "sessizlik")) else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz + (0.07 * math.exp(-t / 0.1) if cek == "kanca" else 0)
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    if cek == "kanca" and t < 0.1:
        set_yuz(c, t, t)
    else:
        SET[cek](c, t, u)
    c.restore()
    if cek not in ("kart", "siyah", "kanca", "telefon", "yuz"):
        B.renk_ayar(s, 0.3)
    if cek not in ("kart", "siyah", "yuz") and not (cek == "kanca" and t < 0.1):
        O.vinyet(c, 0.75)
        O.gren(c, t, 0.06)
        hud(c, t)
        altyazilar(c, t, cek)
        M.filigran(c, O.FILIGRAN)
    gl = 0.0
    for t_, d, g in ((0.0, 0.14, 0.8), (C["yuz"], 0.8, 0.7), (C["yazi"][1], 0.15, 0.6), (C["perde"], 0.15, 0.5), (C["F09"][0], 0.12, 0.4), (C["kesik"] - 0.15, 0.15, 0.9)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if cek == "don" and floresan(t) < 0.5:
        gl = max(gl, 0.3)
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
SFX = os.path.join(HERE, "..", "sfx")
SFX10 = os.path.join(HERE, "..", "b10", "sfx")
SFX11 = os.path.join(HERE, "sfx")


@functools.lru_cache(None)
def fx(ad):
    for d in (SFX11, SFX10, SFX):
        yol = os.path.join(d, ad + ".mp3")
        if os.path.exists(yol):
            x = S.load(yol)
            return x / (np.abs(x).max() + 1e-9)
    raise FileNotFoundError(ad)


def dongu(x, d):
    n = int(d * SR); out = np.zeros(n); i = 0; f = int(0.5 * SR)
    while i < n:
        k = min(len(x), n - i); out[i:i + k] += x[:k]
        i += len(x) - f
    return out


class Miks2(S.Miks):
    """Konuşma sırasında müzik ~-14 dB, efektler ~-9 dB iner; ses önde kalır."""

    def yaz(self, yol):
        k = np.ones(int(0.12 * SR)) / int(0.12 * SR)
        duck = np.clip(np.convolve(self.maske, k, "same") * 2.0, 0, 1)
        mix = self.vox * 1.35 + self.muz * (1 - 0.8 * duck)[:, None] + self.sfx * (1 - 0.65 * duck)[:, None]
        mix = np.tanh(mix * 1.1) / np.tanh(1.1)
        mix *= 0.89 / max(np.abs(mix).max(), 1e-6)
        import wave
        w = wave.open(yol, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()


def miks(yol):
    m = Miks2(TOPLAM)
    n = int(C["kesik"] * SR)
    # ortam: banyoda floresan uğultusu; mezarlıkta rüzgâr
    dis = np.zeros(n)
    i0, i1 = int(C["cemil_kos"] * SR), int(C["kapi"] * SR)
    dis[i0:i1] = 1
    k = int(0.12 * SR); dis = np.convolve(dis, np.ones(k) / k, "same")
    m.put(m.sfx, dongu(fx("floresan"), C["kesik"]) * (1 - dis) * 0.35, 0.0, 1.0)
    m.put(m.sfx, dongu(fx("ruzgar"), C["kesik"]) * dis * 0.5, 0.0, 1.0)
    # müzik yatağı: gerilim + drone, sessizlikte kesilir, aynadan sonra yükselen
    m.put(m.muz, B.drone(TOPLAM - 0.2, 38, 1.0), 0.0, 0.5)
    yat = fx("gerilim_yatak")
    m.put(m.muz, yat, C["kanca_son"] - 0.3, 0.55)
    m.put(m.muz, fx("riser"), C["ayna"] + 0.2, 0.7)
    m.put(m.muz, fx("riser"), C["arkasi"] + 0.4, 0.45)
    # KANCA: ilk karede darbe + toynak kazıma + vuruş
    m.put(m.sfx, fx("stinger"), 0.0, 0.75)
    m.put(m.sfx, fx("toynak_fayans"), 0.0, 0.6, -0.2)
    m.put(m.sfx, fx("banyo_vur"), 0.0, 0.55, 0.1)
    m.put(m.sfx, fx("kanca_vurus"), 0.0, 0.9)
    kol = fx("kilit")
    for d_ in (0.1, 0.9, 1.7):
        m.put(m.sfx, kol, d_, 0.7, -0.4)
    m.put(m.sfx, fx("nefes_tut"), 0.3, 0.25, 0.3)
    m.put(m.sfx, fx("banyo_vur"), C["kanca_son"] + 0.4, 0.45, 0.1)
    for t0, cek in CEK[1:]:
        if cek not in ("kart", "siyah", "sessizlik", "ayna"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.25)
    kt = dongu(fx("kalp"), C["sessizlik"] - 0.6)
    kt *= np.linspace(0.3, 0.85, len(kt))
    m.put(m.sfx, kt, 0.6, 0.5)
    m.put(m.sfx, fx("kosu_kar"), C["cemil_kos"], 0.35)
    m.put(m.sfx, fx("banyo_vur"), C["kapi"] + 0.05, 0.6)
    # SESSİZLİK: her şey kesilir, sadece damla ve tutulan nefes
    B3.sessiz(m, C["sessizlik"], C["ayna"] + 0.2, 0.0, 0.0)
    for d_ in C["damla"]:
        m.put(m.sfx, fx("damla"), d_, 0.28)
    m.put(m.sfx, fx("nefes_tut"), C["sessizlik"] + 0.1, 0.22)
    m.put(m.sfx, fx("ayna_gicirti"), C["yazi"][0], 1.0)
    m.put(m.sfx, fx("ayna_gicirti"), C["yazi"][0] + 1.0, 0.7)
    m.put(m.sfx, fx("vurus"), C["yazi"][1], 1.0)
    m.put(m.sfx, fx("stinger"), C["perde"], 0.9)
    m.put(m.sfx, fx("su_kipirti"), C["perde"] + 0.2, 1.0)
    m.put(m.sfx, fx("nefes_arka"), C["arkasi"], 0.35, -0.5)
    m.put(m.sfx, fx("perde_halka"), C["don"] + 0.2, 1.0, -0.4)
    B3.sessiz(m, C["don"] + 0.85, C["yuz"], 0.05, 0.05)       # çarpmadan hemen önce boşluk
    m.put(m.sfx, fx("stinger"), C["yuz"], 1.3)
    m.put(m.sfx, fx("kanca_vurus"), C["yuz"], 1.1)
    m.put(m.sfx, fx("sub_kesik"), C["yuz"], 1.0)
    cig = S.load(os.path.join(HERE, "..", "b10", "voices_p", "T11.wav"))
    m.put(m.sfx, cig / (np.abs(cig).max() + 1e-9), C["yuz"] + 0.02, 1.2)
    B3.sessiz(m, C["kesik"] + 0.25, KART, 0.0, 0.0)
    m.put(m.sfx, fx("hat_kesik"), C["kesik"] + 0.3, 0.5)
    m.put(m.sfx, fx("vurus"), KART, 0.45)
    kazanc = {"T12": 1.5, "T13": 1.15}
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
        A2.hizala(VP, LINES)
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
        ad = sys.argv[2] if len(sys.argv) > 2 else "GECE_BEKCISI_B11.mp4"
        sure = float(sys.argv[3]) if len(sys.argv) > 3 else TOPLAM
        M.render(kare, sure, os.path.join(HERE, "render", ad), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
