"""Gece Bekçisi – Bölüm 1 "İlk Gece" (gerilim / hayatta kalma).

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B1.mp4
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
from ortak import M, W, H, hx, dol, kont, elips, yuv, koyu, ease, ramp, kisi  # noqa: E402,F401

sys.path.insert(0, O.TD)
import sesmotor as S  # noqa: E402

FPS = M.FPS
VP = os.path.join(HERE, "voices_p")

# anahtar: (konuşan, tempo, altyazı parçaları, ham kesim sonu)
LINES = {
    "C01": ("cemil", 1.08, ["Bu... benim adım."], None),
    "H01": ("hayri", 1.15, ["Saat 3'te mezardan zil sesi gelirse...", "sakın GİTME."], [(1.47, None)]),
    "C02": ("cemil", 1.12, ["Gitmiyorum... gitmiyorum... gitmiyorum."], None),
    "H02": ("hayri", 1.15, ["Biri adını seslenirse...", "arkana DÖNME."], [(1.47, None)]),
    "A01": ("anne", 1.06, ["Cemil...", "Cemil... oğlum...", "Cemil... oğlum... dön de bir bak bana."], None),
    "C03": ("cemil", 1.12, ["Sen değilsin...", "Sen değilsin... Sen değilsin."], None),
    "H03": ("hayri", 1.15, ["Fenerin sönerse...", "kulübe 40 adım.", "SAYARAK YÜRÜ."], [(1.55, None)]),
    "C04a": ("cemil", 1.12, [""], None),
    "C04b": ("cemil", 1.12, [""], None),
    "C04c": ("cemil", 1.12, [""], None),
    "C04d": ("cemil", 1.12, [""], None),
    "F01": ("fisilti", 1.0, ["...39...", "...40."], None),
    "C05": ("cemil", 1.08, ["Tamam...", "Bu...", "Bu... benim yazım."], [(None, 0.45), (4.12, None)]),
    "C06": ("cemil", 1.08, ["Kural 4.", "Kulübede...", "Kulübede... YALNIZ DEĞİLSİN."], None),
}
KURAL = {
    "H01": (1, "Saat 3'te mezardan zil sesi gelirse,", "GİTME."),
    "H02": (2, "Biri adını seslenirse,", "ARKANA DÖNME."),
    "H03": (3, "Fenerin sönerse kulübe 40 adım.", "SAYARAK YÜRÜ."),
}


# ================================================================ ses hazırlığı
def _konusma_araligi(x, sr):
    hop = sr // 50
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)])
    on = np.where(e > e.max() * 0.06)[0]
    a, b = on[0] / 50, (on[-1] + 1) / 50
    bos = []
    prev = on[0]
    for i in on[1:]:
        if i - prev > 12:
            bos.append(((prev + 1) / 50, i / 50))
        prev = i
    return a, b, bos


AF = {
    "cemil": "highpass=f=90,acompressor=threshold=-24dB:ratio=3:attack=4:release=80,aecho=0.8:0.4:40:0.12",
    "hayri": "highpass=f=70,lowpass=f=6500,acompressor=threshold=-22dB:ratio=2.5:attack=5:release=90,aecho=0.8:0.5:60|120:0.18|0.1",
    "anne": "highpass=f=200,lowpass=f=5000,aecho=0.8:0.7:180|360|540:0.35|0.22|0.12",
    "fisilti": "highpass=f=120,acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.6:90|200:0.3|0.18",
}


def ses_hazirla():
    import wave
    os.makedirs(VP, exist_ok=True)
    bilgi = {}
    for k, (kim, tempo, _, araliklar) in LINES.items():
        src = os.path.join(HERE, "voices", k + ".mp3")
        x = S.load(src)
        a, b, _ = _konusma_araligi(x, S.SR)
        araliklar = araliklar or [(None, None)]
        par = []
        for p0, p1 in araliklar:
            p0 = max(0, a - 0.04) if p0 is None else p0
            p1 = b + 0.12 if p1 is None else p1
            if par:
                par.append(np.zeros(int(0.3 * S.SR)))
            par.append(x[int(p0 * S.SR):int(p1 * S.SR)])
        y = np.concatenate(par)
        tmp = os.path.join(VP, "_ham.wav")
        w = wave.open(tmp, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
        d = len(y) / S.SR / tempo
        out = os.path.join(VP, k + ".wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                        f"atempo={tempo},{AF[kim]},afade=t=out:st={max(0, d - 0.08):.3f}:d=0.08",
                        "-ac", "1", "-ar", str(S.SR), out], check=True)
        kuru = os.path.join(VP, "_kuru.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"atempo={tempo}", "-ac", "1", "-ar", str(S.SR), kuru], check=True)
        z = S.load(kuru); os.remove(kuru)
        hop = S.SR // 50
        e = np.array([np.sqrt((z[i:i + hop] ** 2).mean()) for i in range(0, len(z) - hop, hop)])
        on = np.where(e > e.max() * 0.06)[0]
        bos = []; prev = on[0]
        for i in on[1:]:
            if i - prev > 9:
                bos.append(((prev + 1) / 50, i / 50))
            prev = i
        bilgi[k] = bos
        print(k, round(len(z) / S.SR, 2), [(round(p, 2), round(q, 2)) for p, q in bos], "boşluk /", len(LINES[k][2]), "parça")
    os.remove(tmp)
    json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))


@functools.lru_cache(None)
def vox(k):
    x = S.load(os.path.join(VP, k + ".wav"))
    return x / (np.abs(x).max() + 1e-9) * 0.9


@functools.lru_cache(None)
def bosluklar():
    return json.load(open(os.path.join(VP, "bosluk.json")))


def dur(k):
    return len(vox(k)) / S.SR


@functools.lru_cache(None)
def zarf(k):
    x = vox(k); hop = S.SR // FPS
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x), hop)])
    ref = np.percentile(e[e > 0.02], 90) if (e > 0.02).any() else 1
    v = np.clip((e / ref - 0.12) / 0.8, 0, 1)
    for i in range(1, len(v)):
        v[i] = max(v[i], v[i - 1] * 0.55)
    return v


def seg_bas(k, i):
    """k satırının i. parçasının (0'dan) başladığı mutlak an."""
    s = C[k][0]
    bl = bosluklar().get(k, [])
    if i == 0:
        return s
    return s + bl[min(i, len(bl)) - 1][1]


# ================================================================ zaman çizelgesi
def zaman():
    C = {}; CEK = []

    def at(k, bas):
        C[k] = (bas, dur(k)); return bas + dur(k)

    CEK.append((0.0, "tas"))
    e = at("C01", 0.45)
    CEK.append((1.2, "yuz"))
    h = e + 0.2
    CEK.append((h - 0.1, "defter"))
    e = at("H01", h)
    CEK.append((h + (e - h) * 0.6, "okuyan"))
    C["saat"] = (e + 0.05, 0.7); CEK.append((e + 0.05, "saat"))
    z = e + 0.75; C["zil"] = (z, 1.0); CEK.append((z, "zil"))
    e = at("C02", z + 0.45)
    CEK.append((C["C02"][0] - 0.1, "kapi"))
    e = at("H02", e + 0.05); CEK.append((C["H02"][0] - 0.1, "pov"))
    CEK.append((C["H02"][0] + C["H02"][1] * 0.5, "yol"))
    CEK.append((e + 0.0, "anne"))
    e = at("A01", e + 0.1)
    CEK.append((e - 0.05, "goz"))
    e = at("C03", e + 0.05)
    CEK.append((e + 0.1, "fener"))
    e = at("H03", e + 0.2)
    CEK.append((e + 0.05, "sayim"))
    e = at("C04a", e + 0.2)
    e = at("C04b", e + 0.05)
    e = at("C04c", e + 0.05)
    e = at("C04d", e + 0.1)
    e = max(e, at("F01", C["C04d"][0]))
    C["korku1"] = (e + 0.5, 0.85); CEK.append((e + 0.5, "korku1"))
    e = e + 1.35
    C["slam"] = (e + 0.25, 0.0)
    CEK.append((e, "siyah"))
    CEK.append((C["slam"][0], "kulube"))
    e = at("C05", C["slam"][0] + 0.35)
    CEK.append((seg_bas_c(C, "C05", 1) - 0.08, "not"))
    CEK.append((e + 0.1, "son"))
    e = at("C06", e + 0.2)
    C["sondu"] = (e + 0.35, 0.0)
    C["arkana"] = (e + 1.05, 1.25); CEK.append((e + 1.05, "arkana"))
    C["korku2"] = (e + 2.3, 0.8); CEK.append((e + 2.3, "korku2"))
    C["tas2"] = (e + 3.1, 2.0); CEK.append((e + 3.1, "tas2"))
    kart = e + 5.1
    CEK.append((kart, "kart"))
    return C, CEK, kart, kart + 2.6


def seg_bas_c(C, k, i):
    bl = bosluklar().get(k, [])
    return C[k][0] + (bl[min(i, len(bl)) - 1][1] if i else 0)


SAYI = ["C04a", "C04b", "C04c", "C04d"]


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


def saat_metni(t):
    tablo = [(0, "02:47"), (C["H01"][0], "02:58"), (C["saat"][0] + 0.25, "03:00"), (C["H02"][0], "03:07"),
             (C["A01"][0], "03:11"), (C["H03"][0], "03:16"), (C["C04a"][0], "03:24"), (C["slam"][0], "03:31"),
             (C["C06"][0], "03:33")]
    m = tablo[0][1]
    for t0, s in tablo:
        if t >= t0:
            m = s
    return m


def st_cemil(t, ifade="endise", **kw):
    a = max(agiz(t, k) for k in ("C01", "C02", "C03", "C04a", "C04b", "C04c", "C04d", "C05", "C06"))
    nefes = 3 * math.sin(t * 5.5)
    ten = M.KARAKTER["cemil"]["ten"]

    def agiz_ciz(c, a=a):
        # göz altı morluk / uykusuzluk
        for sx in (-1, 1):
            c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
            c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        if a < 0.08:
            return
        elips(c, 0, -86, 34, 20); c.set_source_rgba(*hx(ten)); c.fill()
        elips(c, 0, -86, 10 + 8 * a, 6 + 22 * a); dol(c, "#4a1418", 3.5)

    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.31) % 1.0) < 0.04, agiz=0.0, on_ciz=agiz_ciz,
              bob=nefes - 3 * a, bas_aci=0.0 if a > 0.05 else 1.5 * math.sin(t * 2.7))
    st.update(kw)
    return st


def sars(t, t0, guc=14, sure=0.35):
    u = t - t0
    if u < 0 or u > sure:
        return 0.0, 0.0
    k = (1 - u / sure) ** 2 * guc
    return k * math.sin(u * 95), k * math.cos(u * 77)


# ================================================================ setler
def arka_mezarlik(c, t, ufuk=1250, ay_xy=(820, 420), yogun=1.0, kay=0.0):
    O.gok(c, 0, 0, W, ufuk + 40, ufuk=ufuk)
    O.ay(c, ay_xy[0], ay_xy[1], 95)
    for x, h in ((60, 760), (190, 560), (930, 640), (1050, 820), (420, 380), (720, 420)):
        O.servi(c, x + kay * 0.3, ufuk, h * yogun)
    c.rectangle(0, ufuk - 10, W, H - ufuk + 10); c.set_source_rgb(*hx("#0c1020")[:3]); c.fill()
    rng = np.random.default_rng(8)
    for j in range(14):
        x = rng.uniform(-40, W + 40) + kay * 0.6; s = rng.uniform(0.35, 0.55)
        O.mezar_tasi(c, x, ufuk + rng.uniform(10, 60), s, int(rng.integers(0, 4)), "#4a5166")
    O.sis(c, ufuk + 40, t, 0.4, 170)


def set_tas(c, t, u, son=False):
    arka_mezarlik(c, t, 1050, (860, 330))
    z = 1.0 + 0.10 * ease(u / 1.6)
    c.save(); c.translate(540, 1250); c.scale(z, z); c.translate(-540, -1250)
    # büyük taze mezar taşı
    c.save(); c.translate(540, 1500)
    c.move_to(-280, 0); c.line_to(-280, -430); c.curve_to(-280, -640, 280, -640, 280, -430); c.line_to(280, 0); c.close_path()
    dol(c, "#6b7389", 6)
    c.move_to(-250, -20); c.line_to(-250, -420); c.curve_to(-250, -600, 250, -600, 250, -420); c.line_to(250, -20); c.close_path()
    c.set_source_rgba(0, 0, 0, 0.12); c.set_line_width(4); c.stroke()
    c.select_font_face("DejaVu Serif", 0, 1)
    for s_, fs, yy in (("CEMİL", 74, -390), ("YILMAZ", 74, -300), ("1999 – 2026", 46, -200)):
        c.set_font_size(fs); e = c.text_extents(s_)
        c.move_to(-e.x_advance / 2 + 2, yy + 2); c.set_source_rgba(1, 1, 1, 0.22); c.show_text(s_)
        c.move_to(-e.x_advance / 2, yy); c.set_source_rgba(0.06, 0.06, 0.1, 0.95); c.show_text(s_)
    c.move_to(-120, -150); c.line_to(120, -150); c.set_source_rgba(0.06, 0.06, 0.1, 0.8); c.set_line_width(4); c.stroke()
    if son:
        # yeni kazınmış ölüm saati, taze kırmızı
        a = ramp(u, 0.25, 0.6)
        c.set_font_size(96); s_ = "03:33"; e = c.text_extents(s_)
        c.move_to(-e.x_advance / 2, -40); c.set_source_rgba(0.85, 0.04, 0.03, a); c.show_text(s_)
        for k, dx in enumerate((-70, 10, 85)):
            ln = 30 + 70 * ramp(u, 0.5 + k * 0.1, 1.6)
            c.move_to(dx, -45); c.line_to(dx + 2, -45 + ln); c.set_source_rgba(0.5, 0.02, 0.02, a * 0.9); c.set_line_width(6); c.stroke()
    c.restore()
    O.toprak_yigini(c, 540, 1680, 900, 230)
    # solmuş karanfil
    for k, dx in enumerate((-160, -120, 150)):
        c.move_to(540 + dx, 1580); c.line_to(540 + dx + 30, 1500); c.set_source_rgb(0.2, 0.25, 0.15); c.set_line_width(5); c.stroke()
        elips(c, 540 + dx + 32, 1494, 16, 12); dol(c, "#5a1820", 3)
    c.restore()
    # fener ışığı: soldan isme kayar
    p = 1.0 if son else ease(u / 0.55)
    lx, ly = 180 + (540 - 180) * p, 1250 + (1090 - 1250) * p + (60 if son else 0)
    lx += 10 * math.sin(t * 7)
    O.karanlik(c, isiklar=[(lx, ly, 470, 0.97)], taban=0.9)
    O.isik_parla(c, lx, ly, 380, (1, 0.9, 0.62), 0.22)


def cemil_on(c, t, x, y, s, st, fener_aci=None, isik=True):
    kisi(c, x, y, s, "cemil", st, t)
    if fener_aci is not None:
        hx_, hy_ = st["_el"]["sag"]
        O.fener(c, x + hx_ * s, y + hy_ * s, fener_aci, 1.25 * s / 1.45)
    if isik:
        O.yuz_isik(c, x, y - 120 * s, 260 * s, 0.32)


def set_yuz(c, t, u):
    arka_mezarlik(c, t, 1300, (250, 380))
    x, y, s = 540, 1260, 2.05
    st = st_cemil(t, "panik", bak=(0, 0.5), eller={"sol": (-120, 380), "sag": (60, 300)})
    kisi(c, x, y, s, "cemil", st, t)
    M.ter(c, x - 170, y - 560, 1.6, ramp(u, 0, 1))
    O.karanlik(c, isiklar=[(x, y - 260, 620, 0.95), (250, 380, 300, 0.5)], taban=0.9)
    O.yuz_isik(c, x, y - 120, 560, 0.3)
    O.nefes(c, x, y - 86 * s, t, s, 0.7)


def kulube_ic(c, t, lamba=1.0):
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#2b1d14")[:3]); c.fill()
    for j in range(14):
        x = j * 80
        c.move_to(x, 0); c.line_to(x, H); c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(4); c.stroke()
        for k in range(3):
            elips(c, x + 40, 300 + ((j * 377 + k * 521) % 1300), 9, 5); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
    # pencere
    yuv(c, 640, 330, 300, 360, 10); dol(c, "#0f1736", 8)
    O.ay(c, 800, 450, 50)
    c.move_to(790, 330); c.line_to(790, 690); c.move_to(640, 510); c.line_to(940, 510); kont(c, 12, (0.17, 0.11, 0.07))
    yuv(c, 640, 330, 300, 360, 10); kont(c, 14, (0.17, 0.11, 0.07))


def lamba(c, x, y, a=1.0, t=0.0):
    yuv(c, x - 40, y + 70, 80, 30, 8); dol(c, "#5a4632", 3)
    elips(c, x, y + 30, 46, 56); c.set_source_rgba(1, 0.85, 0.5, 0.35 + 0.4 * a); c.fill_preserve(); kont(c, 4)
    elips(c, x, y + 40, 8, 16 * (0.8 + 0.2 * math.sin(t * 13))); c.set_source_rgba(1, 0.7, 0.3, a); c.fill()
    yuv(c, x - 30, y - 40, 60, 22, 6); dol(c, "#3a2f25", 3)


def defter_sayfa(c, cx, cy, s, satirlar, aci=-0.04):
    c.save(); c.translate(cx, cy); c.rotate(aci); c.scale(s, s)
    for sx in (-1, 1):
        c.rectangle(-410 if sx < 0 else 0, -300, 410, 600)
        c.set_source_rgb(*hx("#e6d6b5")[:3]); c.fill_preserve(); kont(c, 4)
        for j in range(11):
            yy = -230 + j * 50
            c.move_to((-390 if sx < 0 else 20), yy); c.line_to((-20 if sx < 0 else 390), yy)
            c.set_source_rgba(0.35, 0.5, 0.7, 0.35); c.set_line_width(2); c.stroke()
    c.rectangle(-6, -300, 12, 600); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
    for (metin, x, y, fs, renk, kalin) in satirlar:
        c.select_font_face("DejaVu Serif", 1, 1 if kalin else 0); c.set_font_size(fs)
        c.move_to(x, y); c.set_source_rgba(*renk); c.show_text(metin)
    c.restore()


def set_defter(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#3a2718")[:3]); c.fill()
    for j in range(9):
        c.move_to(0, j * 230 + 40); c.line_to(W, j * 230 + 40); c.set_source_rgba(0, 0, 0, 0.4); c.set_line_width(5); c.stroke()
    z = 1.0 + 0.12 * ease(u / 4)
    c.save(); c.translate(540, 1050); c.scale(z, z); c.translate(-540, -1050)
    sat = [("KURALLAR", -330, -200, 52, (0.15, 0.08, 0.05, 1), True),
           ("Bekçi olan", -330, -110, 34, (0.2, 0.12, 0.08, 0.9), False),
           ("okusun.", -330, -60, 34, (0.2, 0.12, 0.08, 0.9), False),
           ("— Hayri", -200, 180, 38, (0.2, 0.12, 0.08, 0.9), False)]
    n = sum(1 for b0, b1 in bosluklar().get("H01", []) if t >= C["H01"][0] + (b0 + b1) / 2)
    if t >= C["H01"][0]:
        sat.append(("1.", 40, -200, 52, (0.55, 0.06, 0.06, 1), True))
    if t >= C["H01"][0]:
        for j, s_ in enumerate(("Saat 3'te mezardan", "zil sesi gelirse,")):
            sat.append((s_, 40, -110 + j * 50, 34, (0.15, 0.08, 0.05, 1), False))
    if n >= 1:
        sat.append(("GİTME.", 40, 20, 60, (0.55, 0.06, 0.06, 1), True))
    defter_sayfa(c, 540, 1050, 1.15, sat)
    c.restore()
    lamba(c, 900, 520, 1.0, t)
    O.karanlik(c, isiklar=[(820, 700, 1000, 0.97)], taban=0.85, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 900, 560, 620, (1, 0.75, 0.4), 0.3)


def set_okuyan(c, t, u):
    kulube_ic(c, t)
    x, y, s = 540, 1250, 1.8
    st = st_cemil(t, "endise", bak=(0, 0.8), eller={"sol": (-60, 330), "sag": (60, 330)})
    kisi(c, x, y, s, "cemil", st, t)
    yuv(c, 60, 1700, 960, 260, 10); dol(c, "#4a3322", 6)
    defter_sayfa(c, 540, 1760, 0.45, [], 0.0)
    lamba(c, 870, 1560, 1.0, t)
    O.karanlik(c, isiklar=[(870, 1500, 1100, 0.96), (790, 510, 300, 0.4)], taban=0.88, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 870, 1560, 700, (1, 0.72, 0.38), 0.3)


def set_saat(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.02, 0, 0); c.fill()
    m = "02:59" if u < 0.25 else "03:00"
    z = 1.0 + (0.25 * (1 - ease((u - 0.25) / 0.3)) if u >= 0.25 else 0)
    c.save(); c.translate(540, 960); c.scale(z, z)
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(250)
    e = c.text_extents(m)
    for gx, col in ((-8, (0, 0.6, 1, 0.5)), (8, (1, 0, 0, 0.6)), (0, (1, 0.12, 0.1, 1))):
        dx = gx * (1 if 0.25 <= u < 0.45 else 0)
        c.move_to(-e.x_advance / 2 + dx, e.height / 2); c.set_source_rgba(*col); c.show_text(m)
    c.restore()
    if 0.25 <= u < 0.33:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.2, 0.1, 0.35); c.fill()


def zil_direk(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(0, 0); c.line_to(0, -300); c.line_to(80, -300); kont(c, 10, (0.12, 0.1, 0.1))
    c.move_to(0, 0); c.line_to(0, -300); c.line_to(80, -300); kont(c, 5, (0.35, 0.3, 0.28))
    c.save(); c.translate(80, -300); c.rotate(aci)
    c.move_to(0, 0); c.line_to(0, 30); kont(c, 4, (0.3, 0.25, 0.2))
    c.move_to(-34, 95); c.curve_to(-30, 30, -18, 28, 0, 26); c.curve_to(18, 28, 30, 30, 34, 95); c.close_path()
    dol(c, "#b08d3a", 4)
    elips(c, 0, 102, 9, 9); dol(c, "#6d5524", 3)
    c.restore()
    # yere inen ip
    c.move_to(80 + 0 * aci, -200); c.curve_to(100, -120, 60, -60, 90 + 20 * aci, 10)
    c.set_source_rgb(0.55, 0.5, 0.42); c.set_line_width(3); c.stroke()
    c.restore()


def set_zil(c, t, u):
    arka_mezarlik(c, t, 1150, (230, 380))
    z = 1.0 + 0.25 * ease(u / 1.3)
    c.save(); c.translate(560, 1300); c.scale(z, z); c.translate(-560, -1300)
    O.toprak_yigini(c, 600, 1480, 520, 120, "#1f1a15")
    O.mezar_tasi(c, 420, 1460, 1.1, 1, "#566077")
    aci = 0.45 * math.sin(u * 26) * (1 if u > 0.15 else 0)
    zil_direk(c, 560, 1520, 2.1, aci)
    c.restore()
    O.karanlik(c, isiklar=[(720, 980, 620, 0.95), (230, 380, 300, 0.5)], taban=0.88)
    O.isik_parla(c, 720, 1000, 380, (0.75, 0.8, 1), 0.12)


def set_kapi(c, t, u):
    arka = cairo.LinearGradient(0, 0, 0, H)
    arka.add_color_stop_rgb(0, 0.05, 0.06, 0.12); arka.add_color_stop_rgb(1, 0.02, 0.02, 0.05)
    c.rectangle(0, 0, W, H); c.set_source(arka); c.fill()
    for j in range(16):
        c.rectangle(j * 70, 0, 66, H); c.set_source_rgba(0.13, 0.09, 0.07, 1); c.fill()
    # kapı aralığı (içerisi sıcak)
    c.rectangle(250, 300, 580, 1620); c.set_source_rgb(*hx("#d99a4e")[:3]); c.fill()
    g = cairo.RadialGradient(540, 900, 50, 540, 900, 800)
    g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.6); g.add_color_stop_rgba(1, 0.5, 0.25, 0.1, 0)
    c.rectangle(250, 300, 580, 1620); c.set_source(g); c.fill()
    c.rectangle(250, 300, 580, 1620); kont(c, 26, (0.1, 0.06, 0.04))
    x, y, s = 540, 1230, 1.95
    st = st_cemil(t, "panik", bak=(0, 0), eller={"sol": (-200, 240), "sag": (200, 240)})
    kisi(c, x, y, s, "cemil", st, t)
    M.ter(c, x + 190, y - 520, 1.5, ramp(u, 0, 1.2))
    O.karanlik(c, isiklar=[(540, 900, 900, 0.75)], taban=0.7, renk=(0.02, 0.02, 0.05))
    # arkadan vuran sıcak ışık kenarı
    O.isik_parla(c, 540, 820, 520, (1, 0.7, 0.35), 0.18)


def set_yol(c, t, u, durdu=False):
    arka_mezarlik(c, t, 1000, (540, 330), 1.0)
    # perspektif yol
    c.move_to(440, 1000); c.line_to(640, 1000); c.line_to(1180, H); c.line_to(-100, H); c.close_path()
    c.set_source_rgb(*hx("#1b1a22")[:3]); c.fill()
    hiz = 0.0 if durdu else 0.35
    for j in range(6):
        d = ((j / 6 + u * hiz * 0.4) % 1.0)
        sc = 0.3 + 1.4 * d * d
        yy = 1000 + 900 * d * d
        for sx in (-1, 1):
            O.mezar_tasi(c, 540 + sx * (150 + 520 * d * d), yy, sc, (j + (sx > 0)) % 4, "#4e566c")
    x, y, s = 540, 1180, 1.25
    bob = 0 if durdu else 9 * abs(math.sin(u * 7))
    ifade = "panik" if durdu else "endise"
    st = st_cemil(t, ifade, eller={"sol": (-120, 360), "sag": (40, 230)}, bob=-bob)
    kisi(c, x, y - bob, s, "cemil", st, t)
    hx_, hy_ = st["_el"]["sag"]
    fx, fy = x + hx_ * s, y - bob + hy_ * s
    O.fener(c, fx, fy, math.pi / 2.3, 0.9)
    return fx, fy


def set_yol_isikli(c, t, u, durdu=False, hay=None):
    fx, fy = set_yol(c, t, u, durdu)
    if hay:
        hx_, hy_, hs, ha, hag = hay
        O.hayalet(c, hx_, hy_, hs, ha * 0.35, t, hag)
    O.karanlik(c, isiklar=[(540, 980, 420, 0.8), (540, 330, 280, 0.55)], koniler=[(fx, fy, math.pi / 2.3, 0.32, 900, 0.95)], taban=0.88)
    O.koni_parla(c, fx, fy, math.pi / 2.3, 0.32, 900, 0.18)
    O.yuz_isik(c, 540, 1000, 260, 0.25)
    O.nefes(c, 540, 1180 - 86 * 1.25, t, 1.25, 0.6, 1.2 if durdu else 1.6)
    if hay:
        O.hayalet(c, hx_, hy_, hs, ha * 0.7, t, hag)


def hayalet_konum(t):
    """A01 parçalarına göre her parçada biraz daha yakın."""
    n = sum(1 for b0, b1 in bosluklar().get("A01", []) if t >= C["A01"][0] + (b0 + b1) / 2)
    return [(250, 930, 0.32), (820, 960, 0.45), (330, 960, 0.62)][min(n, 2)], n


def set_anne(c, t, u):
    (hxp, hyp, hs), n = hayalet_konum(t)
    a = ramp(t, C["A01"][0] - 0.1, C["A01"][0] + 0.3)
    # parça geçişlerinde titreşim (glitch)
    sek = [C["A01"][0] + (b0 + b1) / 2 for b0, b1 in bosluklar().get("A01", [])]
    if any(abs(t - q) < 0.06 for q in sek):
        a *= 0.2
    set_yol_isikli(c, t, u, True, (hxp, hyp, hs, a, agiz(t, "A01") * 0.8))


def set_goz(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.02, 0.025, 0.06); c.fill()
    O.sis(c, 1300, t, 0.3, 300)
    x, y, s = 520, 1330, 2.6
    st = st_cemil(t, "uzgun", kirp=True, eller={"sol": (-120, 380), "sag": (120, 380)})
    kisi(c, x, y, s, "cemil", st, t)
    M.ter(c, x + 230, y - 650, 1.8, 0.4 + 0.4 * math.sin(t * 2))
    O.karanlik(c, isiklar=[(x, y - 380, 650, 0.9)], taban=0.86)
    O.yuz_isik(c, x, y - 300, 500, 0.22)
    O.nefes(c, x, y - 86 * s, t, s, 0.5, 1.1)
    # omzunun arkasından eğilen soluk yüz
    son = C["C03"][0] + C["C03"][1]
    a = ramp(t, C["C03"][0] + 0.2, C["C03"][0] + 1.2) * (0 if t > son - 0.15 else 1)
    if any(abs(t - (son - 0.45 + j * 0.1)) < 0.03 for j in range(3)):
        a *= 0.1
    yak = ramp(t, C["C03"][0], son)
    O.hayalet(c, 930 - 60 * yak, 740 - 20 * yak, 1.25 + 0.3 * yak, a * 0.8, t, 0.3)


def set_fener(c, t, u):
    x, y, s = 540, 1250, 1.7
    arka_mezarlik(c, t, 1200, (850, 360))
    st = st_cemil(t, "saskin", bak=(0.6, 0.6), eller={"sol": (-60, 240), "sag": (80, 200)})
    kisi(c, x, y, s, "cemil", st, t)
    hx_, hy_ = st["_el"]["sag"]
    fx, fy = x + hx_ * s, y + hy_ * s
    O.fener(c, fx, fy, 0.35, 1.2)
    t_son = C["H03"][0] + 0.2     # "Fenerin sönerse"
    t_bit = t_son + 0.85
    if t < t_son:
        g = 1.0
    elif t < t_bit:
        g = 1.0 if (math.sin(t * 61) + math.sin(t * 23)) > 0.2 else 0.08
    else:
        g = 0.0
    koni = [(fx + 40, fy + 15, 0.35, 0.3, 1000, 0.95 * g)] if g > 0 else []
    O.karanlik(c, isiklar=[(x, y - 300, 520, 0.85 * g), (850, 360, 300, 0.5)], koniler=koni, taban=0.93 if g < 0.5 else 0.88)
    if g > 0:
        O.koni_parla(c, fx + 40, fy + 15, 0.35, 0.3, 1000, 0.2 * g)
        O.yuz_isik(c, x, y - 120 * s, 420, 0.28 * g)
    else:
        # karanlıkta sadece gözlerin beyazı
        for sx in (-1, 1):
            elips(c, x + sx * 42 * s, y - 165 * s, 22 * s, 18 * s); c.set_source_rgba(0.75, 0.78, 0.9, 0.55); c.fill()
            elips(c, x + sx * 42 * s + 8 * s, y - 165 * s + 5 * s, 8 * s, 8 * s); c.set_source_rgb(0, 0, 0); c.fill()


def sayi_metni(t):
    beyaz = None
    for j, k in enumerate(SAYI):
        if t >= C[k][0]:
            beyaz = 36 + j
    kirmizi = None
    if t >= C["F01"][0]:
        kirmizi = 39
    k40 = C["F01"][0] + bosluklar().get("F01", [[1.1, 1.7]])[-1][1] - 0.05
    if t >= k40:
        kirmizi = 40; beyaz = None
    return beyaz, kirmizi, k40


def set_sayim(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.012, 0.03); c.fill()
    O.ay(c, 850, 330, 70)
    for x, h in ((80, 700), (980, 760)):
        O.servi(c, x, 1300, h, renk="#03040a")
    x, y, s = 540, 1300, 1.5
    bob = 7 * abs(math.sin(u * 5.5))
    st = st_cemil(t, "panik", bak=(0, 0), eller={"sol": (-120, 380), "sag": (120, 380)})
    kisi(c, x, y - bob, s, "cemil", st, t)
    O.karanlik(c, isiklar=[(x, y - 260, 380, 0.45), (850, 330, 200, 0.5)], taban=0.95)
    O.nefes(c, x, y - bob - 86 * s, t, s, 0.6)
    beyaz, kirmizi, k40 = sayi_metni(t)
    # arkasında beliren gözler
    ga = ramp(t, C["C04c"][0], C["C04c"][0] + 0.4)
    yak = ramp(t, C["F01"][0], k40)
    O.parlayan_goz(c, 200 + 90 * yak, 980 + 30 * yak, 0.8 + 0.5 * yak, ga, (1, 0.2, 0.15))
    c.select_font_face("DejaVu Sans", 0, 1)
    if beyaz is not None:
        ts = C[SAYI[beyaz - 36]][0]
        sc = 1 + 0.4 * (1 - ease((t - ts) / 0.25))
        _buyuk(c, str(beyaz), 540, 560, 260 * sc, (1, 1, 1, 0.92))
    if kirmizi is not None:
        ts = C["F01"][0] if kirmizi == 39 else k40
        sc = 1 + 0.5 * (1 - ease((t - ts) / 0.25))
        dx = 34 if kirmizi == 39 else 0
        _buyuk(c, str(kirmizi), 540 + dx + 6 * math.sin(t * 50), 560 + 25, (260 if kirmizi == 39 else 380) * sc, (0.9, 0.05, 0.05, 0.85))


def _buyuk(c, s_, x, y, fs, renk):
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(fs)
    e = c.text_extents(s_)
    c.move_to(x - e.x_advance / 2, y + e.height / 2); c.text_path(s_)
    c.set_source_rgba(0, 0, 0, renk[3]); c.set_line_width(12); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*renk); c.fill(); c.restore()


def set_kulube(c, t, u):
    kulube_ic(c, t)
    # kapı (arkasında)
    c.rectangle(260, 420, 560, 1500); dol(c, "#3e2a1a", 10)
    for j in range(4):
        c.move_to(300 + j * 130, 440); c.line_to(300 + j * 130, 1900); kont(c, 4, (0.12, 0.07, 0.04))
    elips(c, 760, 1150, 18, 18); dol(c, "#b08d3a", 3)
    x, y, s = 540, 1290, 1.9
    rahat = t > C["C05"][0] + 0.35
    st = st_cemil(t, "endise" if not rahat else "uzgun", bak=(0, -0.3), kirp=rahat and t < seg_bas("C05", 1) - 0.3,
                  eller={"sol": (-170, 230), "sag": (170, 230)})
    kisi(c, x, y, s, "cemil", st, t)
    M.ter(c, x - 200, y - 560, 1.5, ramp(u, 0, 1.2))
    lamba(c, 920, 1500, 1.0, t)
    O.karanlik(c, isiklar=[(880, 1400, 1150, 0.95)], taban=0.86, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 920, 1540, 650, (1, 0.72, 0.38), 0.3)


def set_not(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#3a2718")[:3]); c.fill()
    z = 1.05 + 0.25 * ease(u / 2.5)
    c.save(); c.translate(560, 1000); c.scale(z, z); c.translate(-560, -1000)
    kirmizi = (0.5, 0.03, 0.03, 1)
    sat = [("3. Sayarak yürü.", -390, -200, 34, (0.15, 0.08, 0.05, 0.85), False),
           ("— Hayri", -200, 200, 38, (0.2, 0.12, 0.08, 0.6), False),
           ("4.", 30, -200, 70, kirmizi, True),
           ("Kulübede", 30, -100, 58, kirmizi, True),
           ("YALNIZ", 30, 0, 64, kirmizi, True),
           ("DEĞİLSİN.", 30, 90, 60, kirmizi, True),
           ("— Cemil", 140, 220, 40, kirmizi, False)]
    defter_sayfa(c, 520, 1000, 1.05, sat, 0.03)
    c.restore()
    O.karanlik(c, isiklar=[(760, 1000, 800, 0.95)], taban=0.88, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 800, 900, 520, (1, 0.72, 0.38), 0.22)


def set_son(c, t, u):
    kulube_ic(c, t)
    sondu = C["sondu"][0]
    g = 1.0 if t < sondu - 0.5 else (1.0 if (math.sin(t * 57) + math.sin(t * 19)) > 0 else 0.15) if t < sondu else 0.0
    # köşedeki sandalye ve oturan figür
    c.save(); c.translate(150, 1180)
    c.rectangle(-90, 0, 180, 30); dol(c, "#2a1b10", 4)
    c.rectangle(-90, -260, 24, 520); dol(c, "#2a1b10", 4)
    c.restore()
    hay = dict(ifade="bos", agiz=0.0, bak=(1, 0), eller={"sol": (-60, 300), "sag": (60, 300)})
    kisi(c, 150, 960, 0.9, "hayri", hay, t)
    c.rectangle(0, 600, 330, 1000); c.set_source_rgba(0.02, 0.01, 0.0, 0.82); c.fill()
    x, y, s = 610, 1300, 1.85
    st = st_cemil(t, "bos", bak=(0, 0), eller={"sol": (-120, 380), "sag": (120, 380)})
    kisi(c, x, y, s, "cemil", st, t)
    yuv(c, 640, 1700, 600, 240, 10); dol(c, "#4a3322", 6)
    lamba(c, 900, 1500, g, t)
    O.karanlik(c, isiklar=[(880, 1400, 1150 * max(g, 0.05), 0.95 * g), (790, 510, 260, 0.35)], taban=0.93, renk=(0.02, 0.01, 0.0))
    if g > 0:
        O.isik_parla(c, 900, 1540, 650, (1, 0.72, 0.38), 0.3 * g)
    # köşedeki gözler: C06'nın "YALNIZ" kısmında açılır
    ga = ramp(t, seg_bas("C06", 2), seg_bas("C06", 2) + 0.3)
    O.parlayan_goz(c, 150, 960 - 165 * 0.9, 0.95, ga, (1, 0.95, 0.75))


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    O.ay(c, 540, 520, 120)
    for x, h in ((140, 900), (940, 980), (300, 600), (780, 640)):
        O.servi(c, x, 1150, h, renk="#020309")
    sc = 0.7 + 0.3 * ease(u / 0.35)
    c.save(); c.translate(540, 1000); c.scale(sc, sc)
    _buyuk(c, "2. GECE", 0, 0, 170, (0.9, 0.08, 0.06, 1))
    _buyuk(c, "YARIN 02:00", 0, 170, 96, (1, 1, 1, 1))
    c.restore()
    a = ramp(u, 0.9, 1.3)
    if a > 0:
        M.altyazi(c, "Sen kaçıncı kuralda ölürdün?", 1400, "#ffd23f", a=a, boyut=56)
        M.altyazi(c, "Yorumlara yaz.", 1510, "#ffffff", a=a, boyut=44)


# ================================================================ HUD
def hud_saat(c, t):
    m = saat_metni(t)
    kirm = m in ("03:00", "03:33")
    c.save()
    yuv(c, 380, 150, 320, 110, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232)
    c.set_source_rgba(1, 0.15, 0.1, 1) if kirm else c.set_source_rgba(0.95, 0.95, 1, 0.95)
    c.show_text(goster)
    c.restore()


def kural_karti(c, t, k):
    no, s1, s2 = KURAL[k]
    s, d = C[k]
    a = ramp(t, s - 0.05, s + 0.2) * (1 - ramp(t, s + d + 0.3, s + d + 0.6))
    if a <= 0:
        return
    n = sum(1 for b0, b1 in bosluklar().get(k, []) if t >= s + (b0 + b1) / 2)
    c.save(); c.translate(540, 450); c.rotate(-0.025); c.scale(0.9 + 0.1 * a, 0.9 + 0.1 * a)
    yuv(c, -450, -120, 900, 260, 8); c.set_source_rgba(*hx("#e6d6b5", a)); c.fill_preserve()
    c.set_source_rgba(0.2, 0.12, 0.08, a); c.set_line_width(5); c.stroke()
    c.select_font_face("DejaVu Serif", 1, 1); c.set_font_size(50)
    m = f"KURAL {no}"; e = c.text_extents(m)
    c.move_to(-e.x_advance / 2, -50); c.set_source_rgba(0.55, 0.05, 0.05, a); c.show_text(m)
    if True:
        c.select_font_face("DejaVu Serif", 1, 0); c.set_font_size(40)
        e = c.text_extents(s1); f = min(1, 840 / e.x_advance)
        c.save(); c.scale(f, f); c.move_to(-e.x_advance / 2, 20 / f); c.set_source_rgba(0.12, 0.07, 0.04, a); c.show_text(s1); c.restore()
    if n >= max(1, len(bosluklar().get(k, []))):
        c.select_font_face("DejaVu Serif", 1, 1); c.set_font_size(58)
        e = c.text_extents(s2)
        c.move_to(-e.x_advance / 2, 100); c.set_source_rgba(0.55, 0.05, 0.05, a); c.show_text(s2)
    c.restore()


def altyazilar(c, t, cek):
    for k in ("C01", "C02", "A01", "C03", "C05", "C06", "F01"):
        if aktif(t, k, 0.1):
            if k == "F01":
                continue          # rakamlar ekranda
            renk = {"A01": "#cfe0ff"}.get(k, "#ffffff")
            if k == "C06":
                renk = "#ff4a3a"
            M.altyazi(c, parca(min(t, C[k][0] + C[k][1] - 0.01), k), 1480, renk, italik=(k == "A01"), boyut=56)


def set_pov(c, t, u):
    """Mezar taşlarının arkasından izleyen göz: Cemil uzakta, önde bulanık taş kenarı."""
    arka_mezarlik(c, t, 1100, (700, 380))
    x, y, s = 640 + 30 * math.sin(u * 0.8), 1180, 0.75
    bob = 6 * abs(math.sin(u * 7))
    st = st_cemil(t, "endise", eller={"sol": (-120, 360), "sag": (40, 230)})
    kisi(c, x, y - bob, s, "cemil", st, t)
    hx_, hy_ = st["_el"]["sag"]
    fx, fy = x + hx_ * s, y - bob + hy_ * s
    O.fener(c, fx, fy, math.pi / 2.6, 0.6)
    O.karanlik(c, isiklar=[(x, y - 120, 260, 0.75), (700, 380, 260, 0.5)], koniler=[(fx, fy, math.pi / 2.6, 0.3, 600, 0.9)], taban=0.9)
    O.koni_parla(c, fx, fy, math.pi / 2.6, 0.3, 600, 0.15)
    # ön plan: iki taşın arası (çok yakın, koyu)
    for sx, ww in ((-1, 470), (1, 330)):
        x0 = 0 if sx < 0 else W - ww
        c.move_to(x0, H); c.line_to(x0, 500); c.curve_to(x0, 330, x0 + ww, 330, x0 + ww, 500); c.line_to(x0 + ww, H); c.close_path()
        c.set_source_rgb(0.03, 0.035, 0.06); c.fill()


def set_korku1(c, t, u):
    """40: hayalet yüzü ekrana atlar."""
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgb(0, 0, 0); c.fill()
    p = ease(u / 0.18)
    sc = 1.4 + 2.2 * p
    j = np.random.default_rng(int(t * 60)).uniform(-18, 18, 2)
    O.hayalet(c, 540 + j[0], 1150 + 330 * p + j[1], sc, 1.0, t, 1.0)
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgba(0.6, 0, 0, 0.25 * (1 - u / 0.85)); c.fill()


def set_korku2(c, t, u):
    """Final: köşedeki Hayri karanlıktan kameraya atılır."""
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgb(0, 0, 0); c.fill()
    p = ease(u / 0.16)
    sc = 1.2 + 2.6 * p
    j = np.random.default_rng(int(t * 60) + 7).uniform(-16, 16, 2)
    x, y = 540 + j[0], 1150 + 420 * p + j[1]
    def agiz_kara(c):
        elips(c, 0, -80, 60, 46); c.set_source_rgb(0.42, 0.46, 0.42); c.fill()
        elips(c, 0, -60, 36, 62); c.set_source_rgb(0.02, 0.0, 0.02); c.fill()
    if "hayri_olu" not in M.KARAKTER:
        M.KARAKTER["hayri_olu"] = dict(M.KARAKTER["hayri"], ten="#8f9a8e", biyik=False)
    hay = dict(ifade="kizgin", agiz=0.0, bak=(0, 0), eller={"sol": (-140, 380), "sag": (140, 380)}, on_ciz=agiz_kara)
    kisi(c, x, y, sc, "hayri_olu", hay, t)
    for sx in (-1, 1):
        elips(c, x + sx * 42 * sc, y - 165 * sc, 30 * sc, 26 * sc); c.set_source_rgb(0, 0, 0); c.fill()
        elips(c, x + sx * 42 * sc, y - 165 * sc, 7 * sc, 7 * sc); c.set_source_rgb(1, 0.95, 0.8); c.fill()
        c.move_to(x + sx * 42 * sc - 5 * sc, y - 140 * sc); c.curve_to(x + sx * 40 * sc, y - 100 * sc, x + sx * 46 * sc, y - 70 * sc, x + sx * 41 * sc, y - 20 * sc)
        c.set_source_rgba(0, 0, 0, 0.9); c.set_line_width(7 * sc); c.stroke()
    g = cairo.RadialGradient(x, y - 160 * sc, 50, x, y - 160 * sc, 700)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.9)
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source(g); c.fill()
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgba(0.4, 0.3, 0.1, 0.18); c.fill()


def set_arkana(c, t, u):
    c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgb(0, 0, 0); c.fill()
    a = ramp(u, 0.0, 0.15) * (0.25 if (math.sin(t * 41) > 0.93) else 1.0)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1)
    for s_, fs, y, col in (("ARKANA", 150, 900, (1, 1, 1)), ("BAKMA.", 150, 1070, (0.85, 0.05, 0.05))):
        c.set_font_size(fs); e = c.text_extents(s_)
        c.move_to(540 - e.x_advance / 2, y); c.set_source_rgba(*col, a); c.show_text(s_)
    c.restore()


SET = {"arkana": set_arkana, "tas2": lambda c, t, u: set_tas(c, t, u, True), "pov": set_pov, "korku1": set_korku1, "korku2": set_korku2, "tas": set_tas, "yuz": set_yuz, "defter": set_defter, "okuyan": set_okuyan, "saat": set_saat, "zil": set_zil,
       "kapi": set_kapi, "yol": lambda c, t, u: set_yol_isikli(c, t, u), "anne": set_anne, "goz": set_goz,
       "fener": set_fener, "sayim": set_sayim, "kulube": set_kulube, "not": set_not, "son": set_son, "kart": set_kart}


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 0.0, 0.0
    for t_, g in ((0.0, 16), (C["saat"][0] + 0.25, 22), (C["slam"][0], 30), (sayi_metni(C["F01"][0] + 5)[2], 18), (C["korku1"][0], 40), (C["korku2"][0], 40)):
        a, b = sars(t, t_, g, 0.4); dx += a; dy += b
    # el kamerası nefesi
    dx += 4 * math.sin(t * 1.3); dy += 3 * math.sin(t * 1.7 + 1)
    if cek in ("yuz", "anne", "goz", "sayim", "kapi", "fener"):
        r = np.random.default_rng(int(t * 30)).uniform(-3.5, 3.5, 2); dx += r[0]; dy += r[1]
    egim = {"anne": -0.07, "goz": 0.06, "sayim": -0.05, "pov": 0.04, "son": 0.04}.get(cek, 0.0)
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(1.03 + abs(egim) * 0.9, 1.03 + abs(egim) * 0.9); c.translate(-540, -960)
    if cek == "siyah" or (cek == "son" and t >= C["sondu"][0]):
        c.rectangle(-50, -50, W + 100, H + 100); c.set_source_rgb(0, 0, 0); c.fill()
        if cek == "son":
            O.parlayan_goz(c, 150, 960 - 165 * 0.9, 0.95, 1.0, (1, 0.95, 0.75))
            O.parlayan_goz(c, 610, 1300 - 165 * 1.85, 1.6, ramp(t, C["sondu"][0] + 0.3, C["sondu"][0] + 0.5), (1, 0.2, 0.15))
    else:
        SET[cek](c, t, u)
    c.restore()
    if cek not in ("kart", "arkana", "korku1", "korku2", "siyah", "saat"):
        renk_ayar(s, 0.28 if cek in ("defter", "okuyan", "kulube", "not", "son") else 0.5)
    if cek != "kart":
        O.vinyet(c, 0.75)
        O.gren(c, t, 0.05)
        hud_saat(c, t)
        for k in KURAL:
            if cek not in ("defter", "sayim"):
                kural_karti(c, t, k)
        altyazilar(c, t, cek)
        if t < 3.2:
            a = 1 - ramp(t, 2.9, 3.2)
            M.altyazi(c, "BU VİDEOYU GECE İZLİYORSAN, KURALLAR SENİN İÇİN DE GEÇERLİ.", 1650, "#ffd23f", a=a, boyut=50)
    else:
        if aktif(t, "H04"):
            pass
    M.filigran(c, O.FILIGRAN) if cek != "kart" else _filigran_alt(c)
    # ilk karelerde sert beyaz-kırmızı flaş (kanca)
    if t < 0.12:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.55 * (1 - t / 0.12)); c.fill()
    gl = 0.0
    for t_, d, g in ((0.0, 0.3, 0.8), (C["saat"][0] + 0.25, 0.25, 1.0), (C["korku1"][0], 0.85, 1.0), (C["korku2"][0], 0.8, 1.0),
                     (C["A01"][0], 0.15, 0.5), (C["sondu"][0] - 0.4, 0.4, 0.4)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if cek == "anne":
        sek = [C["A01"][0] + (b0 + b1) / 2 for b0, b1 in bosluklar().get("A01", [])]
        if any(abs(t - q) < 0.08 for q in sek):
            gl = max(gl, 0.6)
    if gl > 0:
        glitch(s, t, gl)
    return s


def renk_ayar(s, k):
    """Soğuk, soluk korku renk derecelendirmesi: doygunluğu düşür, mavi-yeşil gölge."""
    s.flush()
    a = M.surf_np(s)
    f = a[:, :, :3].astype(np.float32)
    lum = f[:, :, 0] * 0.114 + f[:, :, 1] * 0.587 + f[:, :, 2] * 0.299
    f = f * (1 - k) + lum[:, :, None] * k
    f[:, :, 0] *= 1.04; f[:, :, 1] *= 1.0; f[:, :, 2] *= 0.94
    a[:, :, :3] = np.clip(f, 0, 255).astype(np.uint8)
    s.mark_dirty()


def glitch(s, t, guc):
    s.flush()
    a = M.surf_np(s)
    rng = np.random.default_rng(int(t * 30) + 3)
    kop = a.copy()
    # kırmızı kanal kayması
    k = int(14 * guc)
    a[:, k:, 2] = kop[:, :-k, 2] if k > 0 else a[:, :, 2]
    for _ in range(int(7 * guc)):
        y0 = int(rng.uniform(0, H - 80)); h = int(rng.uniform(10, 90)); dx = int(rng.uniform(-80, 80) * guc)
        a[y0:y0 + h] = np.roll(kop[y0:y0 + h], dx, axis=1)
    s.mark_dirty()


def _filigran_alt(c):
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1700)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


# ================================================================ ses (gerilim)
rng = np.random.default_rng(21)
SR = S.SR


def drone(d, f=55.0, g=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * m * (1 + 0.003 * j) * t + j) / (1 + j) for j, m in enumerate((1, 1.5, 2.02, 2.97, 4.1)))
    s *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * t)
    s += S.lp(rng.standard_normal(n), 300) * 0.4
    return S.lp(s, 900) * np.minimum(t / 1.0, 1) * np.clip((d - t) / 0.5, 0, 1) * 0.25 * g


def ruzgar(d, g=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    a = 0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t) * np.sin(2 * np.pi * 0.07 * t + 1)
    return (S.bp(x, 250, 900) * a + S.bp(x, 900, 2200) * 0.3 * a) * 0.35 * g


def vurgu(d=2.2, g=1.0):
    """Korku stingeri: alçak boom + uyumsuz yaylı salkım + metalik çığlık."""
    n = int(d * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(60 * np.exp(-t / 0.4) + 30) / SR) * np.exp(-t / 0.7)
    sal = sum(np.sign(np.sin(2 * np.pi * f * t)) * 0.2 for f in (311, 329.6, 349.2, 466.2, 493.9))
    sal = S.lp(sal, 3000) * np.exp(-t / 0.9) * np.minimum(t / 0.01, 1)
    cig = S.bp(rng.standard_normal(n), 2500, 6000) * np.exp(-t / 0.25)
    return (boom * 0.9 + sal * 0.35 + cig * 0.4) * g


def kalp(bpm, d, g=1.0):
    out = np.zeros(int(d * SR)); per = 60 / bpm; t = 0.0
    while t < d - 0.4:
        for off, a in ((0, 1.0), (0.16, 0.7)):
            k = S.lp(S.kick(0.22), 160) * a; i = int((t + off) * SR); out[i:i + len(k)] += k[:len(out) - i]
        t += per
    return out * 0.7 * g


def zil_ses(d=1.3):
    out = np.zeros(int(d * SR))
    for j in range(int(d / 0.16)):
        s = S.ding(2350 + rng.uniform(-30, 30), 0.6) * (0.9 - 0.04 * j); i = int(j * 0.16 * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    e = np.zeros_like(out); dl = int(0.11 * SR); e[dl:] = out[:-dl] * 0.4
    return out + e


def adim(g=1.0):
    n = int(0.18 * SR); t = np.arange(n) / SR
    return (S.bp(rng.standard_normal(n), 300, 2500) * np.exp(-t / 0.04) + S.lp(S.kick(0.18), 200) * 0.5) * 0.6 * g


def baykus():
    out = []
    for f, d in ((420, 0.35), (0, 0.15), (400, 0.55)):
        n = int(d * SR); t = np.arange(n) / SR
        out.append(np.sin(2 * np.pi * f * t * (1 + 0.01 * np.sin(2 * np.pi * 6 * t))) * np.sin(np.pi * t / d) * 0.3 if f else np.zeros(n))
    return S.lp(np.concatenate(out), 1500)


def kapi_carp():
    n = int(0.8 * SR); t = np.arange(n) / SR
    return (S.lp(S.kick(0.8), 250) * 1.2 + S.bp(rng.standard_normal(n), 200, 3000) * np.exp(-t / 0.06) * 0.8)[:n]


def tik_tak(d):
    out = np.zeros(int(d * SR))
    for j in range(int(d)):
        k = S.tik(0.03) * (1.0 if j % 2 else 0.7); i = int(j * SR); out[i:i + len(k)] += k
    return out


def vizilti(d):
    n = int(d * SR); t = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * 100 * t)) * 0.2 * (rng.random(n // 300 + 1).repeat(300)[:n] > 0.5)
    return S.lp(s, 3000) * 0.5


def miks(yol):
    m = S.Miks(TOPLAM)
    # alt katman: rüzgâr + drone (kulübe içinde kısık)
    m.put(m.muz, drone(TOPLAM - 0.2, 55, 1.0), 0.0, 1.0)
    m.put(m.muz, drone(C["C04a"][0] - C["H03"][0] + 6, 41.2, 1.1), C["H03"][0], 0.9)
    m.put(m.sfx, ruzgar(TOPLAM), 0.0, 0.8)
    # kanca
    m.put(m.sfx, vurgu(2.4), 0.0, 1.0)
    m.put(m.sfx, kalp(78, C["H01"][0] - 0.8), 0.9, 0.8)
    m.put(m.sfx, tik_tak(C["saat"][0] - C["H01"][0]), C["H01"][0], 0.5)
    # saat 03:00
    m.put(m.sfx, vurgu(1.6, 0.8), C["saat"][0] + 0.25, 0.9)
    m.put(m.sfx, S.cizirti(0.25), C["saat"][0] + 0.22, 0.5)
    m.put(m.sfx, zil_ses(C["H02"][0] - C["zil"][0] + 0.2), C["zil"][0] + 0.1, 0.55, 0.3)
    m.put(m.sfx, kalp(100, C["C02"][1] + 0.6), C["C02"][0] - 0.3, 0.8)
    # yol: adımlar + baykuş
    t = C["H02"][0]
    while t < C["A01"][0] - 0.3:
        m.put(m.sfx, adim(0.6), t, 0.5, -0.2 if int(t * 3) % 2 else 0.2); t += 0.45
    m.put(m.sfx, baykus(), C["H02"][0] + 1.2, 0.35, 0.6)
    # anne: ani sessizlik hissi + kalp
    m.put(m.sfx, vurgu(1.5, 0.6), C["A01"][0] - 0.05, 0.6)
    m.put(m.sfx, kalp(120, C["C03"][0] + C["C03"][1] - C["A01"][0]), C["A01"][0], 0.9)
    m.put(m.sfx, S.whoosh(0.4), C["C03"][0] + C["C03"][1] - 0.4, 0.4)
    # fener sönmesi
    t_son = C["H03"][0] + 0.2
    m.put(m.sfx, vizilti(0.85), t_son, 0.4)
    m.put(m.sfx, S.tik(0.05), t_son + 0.85, 1.5)
    m.put(m.sfx, vurgu(1.4, 0.5), t_son + 0.85, 0.6)
    # sayım: her sayıda adım, 38'den sonra ikinci adımlar (yankı gibi gecikmeli)
    for j, k in enumerate(SAYI):
        ta = C[k][0] - 0.12
        m.put(m.sfx, adim(1.0), ta, 0.8, -0.1)
        if j >= 2:
            m.put(m.sfx, adim(1.0), ta + 0.22, 0.75, 0.5)
    m.put(m.sfx, kalp(135, C["F01"][0] + C["F01"][1] - C["C04a"][0]), C["C04a"][0], 1.0)
    k40 = sayi_metni(C["F01"][0] + 5)[2]
    m.put(m.sfx, vurgu(1.2, 0.6), k40, 0.7)
    sc = S.load(os.path.join(HERE, "voices", "SFX01.mp3"))
    sc = sc / (np.abs(sc).max() + 1e-9)
    m.put(m.sfx, sc[:int(1.6 * SR)], C["korku1"][0], 1.4)
    m.put(m.sfx, vurgu(1.6, 1.2), C["korku1"][0], 1.0)
    br = S.load(os.path.join(HERE, "voices", "SFX02.mp3"))
    br = br / (np.abs(br).max() + 1e-9)
    pv = [e for e in CEK if e[1] == "pov"][0][0]
    seg = br[int(0.86 * SR):int(0.86 * SR + 2.6 * SR)]
    seg = seg * np.minimum(np.arange(len(seg)) / (0.15 * SR), 1) * np.clip((len(seg) - np.arange(len(seg))) / (0.4 * SR), 0, 1)
    m.put(m.sfx, seg, pv, 1.1)
    # kapı çarpması
    m.put(m.sfx, kapi_carp(), C["slam"][0], 1.0)
    m.put(m.sfx, vurgu(1.4, 0.5), seg_bas("C05", 1) - 0.1, 0.7)
    m.put(m.sfx, kalp(90, C["C06"][0] + C["C06"][1] - seg_bas("C05", 1)), seg_bas("C05", 1), 0.8)
    # lamba sönmesi + final
    m.put(m.sfx, vizilti(0.5), C["sondu"][0] - 0.5, 0.35)
    m.put(m.sfx, S.tik(0.05), C["sondu"][0], 1.2)
    ds = S.lp(np.interp(np.arange(0, len(sc), 0.8), np.arange(len(sc)), sc), 5000)
    m.put(m.sfx, ds[:int(1.6 * SR)], C["korku2"][0], 1.4)
    m.put(m.sfx, vurgu(2.0, 1.3), C["korku2"][0], 1.0)
    m.put(m.sfx, vurgu(2.2, 0.6), KART, 0.6)
    # korkudan önce tam sessizlik (müzik + efekt)
    for a_, b_ in ((k40 + 0.75, C["korku1"][0]), (C["sondu"][0] + 0.15, C["korku2"][0])):
        i, j = int(a_ * SR), int(b_ * SR)
        f = np.ones(j - i); n = min(int(0.12 * SR), len(f))
        f[:n] = np.linspace(1, 0, n); f[n:] = 0.0
        m.muz[i:j] *= f[:, None] * 0.15; m.sfx[i:j] *= f[:, None]
    yakin = br[int(3.5 * SR):int(3.5 * SR + 1.3 * SR)]
    yakin = yakin * np.minimum(np.arange(len(yakin)) / (0.1 * SR), 1)
    m.put(m.sfx, yakin, C["arkana"][0], 1.4)
    m.put(m.sfx, S.ding(2350, 2.0) * 0.9, C["tas2"][0] + 0.3, 0.8, 0.3)
    m.put(m.muz, drone(2.6, 55, 1.0), C["tas2"][0], 1.0)
    for k in LINES:
        m.ses(vox(k), C[k][0], 1.0 if k != "A01" else 0.85)
    m.yaz(yol)


if os.path.exists(os.path.join(VP, "bosluk.json")):
    C, CEK, KART, TOPLAM = zaman()
    C["kart"] = (KART, TOPLAM - KART)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ses":
        ses_hazirla()
        for f in (vox, bosluklar, zarf):
            f.cache_clear()
        C, CEK, KART, TOPLAM = zaman()
        C["kart"] = (KART, TOPLAM - KART)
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
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B1.mp4"), os.path.join(HERE, "render", "audio.wav"))
        print("hazır")
