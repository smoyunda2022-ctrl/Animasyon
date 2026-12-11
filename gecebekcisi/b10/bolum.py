"""Gece Bekçisi – Bölüm 10 "Tuz".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B10.mp4
B9'un devamı: annenin kapısını Cemil'in sesiyle biri çalıyor; gerçek Cemil telefonda, mezarlıkta.
Karakorşak nefes almayı öğrenmiş (buhar ipucu bozuldu). İpucu: eşiğe dökülen tuz; kapı altındaki
ışıkta ayak gölgeleri toynağa döner. Final: kapıdaki gider; ama ıslak toynak izleri Cemil'in açık
penceresinden annenin arkasına kadar uzanıyor. "Kapıdan... girmedim ki."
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


B = _yukle("b1bolum_b10", os.path.join(HERE, "..", "b1", "bolum.py"))
B3 = _yukle("b3bolum_b10", os.path.join(HERE, "..", "b3", "bolum.py"))
B6 = _yukle("b6bolum_b10", os.path.join(HERE, "..", "b6", "bolum.py"))
B8 = _yukle("b8bolum_b10", os.path.join(HERE, "..", "b8", "bolum.py"))
B9 = _yukle("b9bolum_b10", os.path.join(HERE, "..", "b9", "bolum.py"))

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B9.AF)
# kapının ardından: boğuk ama anlaşılır, Cemil'in sesi hafif kalın
AF["kapi_arkasi10"] = (f"asetrate={int(SR * 0.97)},aresample={SR},atempo=1.031,highpass=f=100,lowpass=f=2600,"
                       "acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.5:25|60:0.25|0.12,volume=1.7")
# tuza basınca: çığlık kalınlaşır, bozulur
AF["kapi_ciglik"] = (f"asetrate={int(SR * 0.84)},aresample={SR},atempo=1.19,highpass=f=60,lowpass=f=3200,"
                     "vibrato=f=7:d=0.35,aecho=0.8:0.6:40|110:0.35|0.2,volume=1.8")

LINES = {
    "T09": ("kapi_arkasi10", 1.05, ["Anne! Aç! Benim!"], None),
    "A09": ("anne_ev", 1.1, ["Cemil!", "Cemil! Hat koptu...", "Kapıda sen varsın!", "Nefesin buhar yapıyor!"], None),
    "C36": ("cemil", 1.05, ["Nefes...", "Nefes... nefes almayı öğrenmiş."], None),
    "T10": ("kapi_arkasi10", 1.0, ["Anne...", "Anne... donuyorum...", "aç kapıyı."], None),
    "H17": ("hayri_lamba", 1.05, ["Eşiğe tuz dök, evlat.", "Tuzu insan geçer...", "o geçemez."], None),
    "C37": ("cemil", 1.08, ["Anne! Tuz!", "Kapının dibine tuz dök!"], None),
    "A10": ("anne_ev", 1.05, ["Döktüm...", "Döktüm... döktüm oğlum."], None),
    "T11": ("kapi_ciglik", 1.0, ["Anneee!"], None),
    "A11": ("anne_ev", 1.0, ["Gitti...", "Gitti... gitti oğlum."], None),
    "F08": ("fisilti", 1.0, ["Kapıdan...", "Kapıdan... girmedim ki."], None),
}
CEMIL_L = ("C36", "C37")
SAHTE_L = ("T09", "T10", "T11")
ANNE_L = ("A09", "A10", "A11")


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
    at("T09", 0.05); e = son("T09") + 0.3
    C["kanca_son"] = e
    cek(e, "ev_tel")
    at("A09", e + 0.1); e = son("A09") + 0.15
    cek(e, "cemil_yakin")
    at("C36", e + 0.2); e = son("C36") + 0.1
    cek(e, "kapi_goz")
    at("T10", e + 0.3); e = son("T10") + 0.1
    cek(e, "kilit")
    e += 1.0
    cek(e, "lamba")
    at("H17", e + 0.3); e = son("H17") + 0.1
    cek(e, "cemil_bagir")
    at("C37", e + 0.05); e = son("C37")
    cek(e, "tuz")
    at("A10", e + 0.7); e = max(son("A10"), e + 2.2)
    cek(e, "kapi_alti")
    C["temas"] = e + 0.9           # tuz ile ayak buluşur, cızırtı
    C["toynak"] = e + 1.5          # gölgeler toynağa döner
    e += 3.4
    cek(e, "kapi_sars")
    at("T11", e + 0.1)
    C["sus"] = e + 1.9             # yumruklar birden kesilir
    e += 2.9
    cek(e, "anne_rahat")
    at("A11", e + 0.3); e = son("A11") + 0.2
    cek(e, "koridor")
    C["son_iz"] = e + 2.3          # son toynak izi annenin arkasında belirir
    e += 2.9
    cek(e, "arkasi")
    at("F08", e + 0.7); e = C["F08"][0] + C["F08"][1]
    C["kesik"] = e + 0.2
    cek(C["kesik"], "siyah")
    kart = C["kesik"] + 0.7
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


# B9 çizim yardımcıları bu bölümün zamanlamasıyla çalışsın
B9.agiz_l = agiz_l
B9.agiz = agiz
B9.CEMIL_L = CEMIL_L


def korku_agzi(st, a, ad, morluk=False):
    """Konuşurken gülen 'D' ağız yerine korkulu, oval açılan ağız (B5/B9 Cemil ağzı)."""
    ten = M.KARAKTER[ad]["ten"]
    eski = st.get("on_ciz")

    def on(c):
        if morluk:
            for sx in (-1, 1):
                c.move_to(sx * 42 - 26, -146); c.curve_to(sx * 42 - 12, -128, sx * 42 + 12, -128, sx * 42 + 26, -146)
                c.set_source_rgba(0.3, 0.2, 0.35, 0.55); c.set_line_width(7); c.stroke()
        B9.B5._agiz_ciz(c, a, ten)
        if eski:
            eski(c)
    st["agiz"] = 0.0
    st["on_ciz"] = on
    return st


def st_anne(t, ifade="endise", **kw):
    st = dict(ifade=ifade, bak=(0, 0), kirp=((t * 0.27) % 1.0) < 0.04, bob=2 * math.sin(t * 3))
    st.update(kw)
    return korku_agzi(st, agiz_l(t, ANNE_L), "anne")


# ================================================================ dünya
def sahanlik(c, t, cx, cy, z, mod="vur", vurus=0.0):
    """Apartman sahanlığı (kapı gözünden): titrek ampul, soğuk duvar, merdivenden savrulan kar,
    kapıya yapışmış 'Cemil'. Nefesi BUHAR YAPIYOR (öğrenmiş)."""
    c.save(); c.translate(cx, cy); c.scale(z, z); c.translate(-540, -960)
    tit = 0.75 + 0.25 * (1 if math.sin(t * 17) * math.sin(t * 5.3) > -0.6 else 0.2)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.34 * tit, 0.36 * tit, 0.27 * tit); g.add_color_stop_rgb(1, 0.12, 0.13, 0.1)
    c.rectangle(-200, -200, W + 400, H + 400); c.set_source(g); c.fill()
    # yağlı boya duvar şeridi + kirli lekeler
    c.rectangle(-200, 1080, W + 400, 1200); c.set_source_rgba(0.2, 0.28, 0.24, 0.8); c.fill()
    rng = np.random.default_rng(7)
    for _ in range(9):
        elips(c, rng.uniform(0, W), rng.uniform(200, 1500), rng.uniform(30, 90), rng.uniform(20, 60))
        c.set_source_rgba(0.05, 0.05, 0.03, 0.18); c.fill()
    # merdiven korkuluğu (sağ)
    for k in range(6):
        c.move_to(820 + k * 60, 1300 - k * 70); c.line_to(820 + k * 60, 1700 - k * 70)
        c.set_source_rgba(0.1, 0.1, 0.1, 0.9); c.set_line_width(10); c.stroke()
    c.move_to(780, 1290); c.line_to(1180, 820); c.set_source_rgb(0.25, 0.16, 0.1); c.set_line_width(22); c.stroke()
    # ampul
    c.move_to(300, -200); c.line_to(300, 360); c.set_source_rgb(0.05, 0.05, 0.05); c.set_line_width(4); c.stroke()
    elips(c, 300, 390, 26, 34); c.set_source_rgba(1, 0.95, 0.7, tit); c.fill()
    O.isik_parla(c, 300, 390, 380, (1, 0.9, 0.6), 0.35 * tit)
    # savrulan kar (merdiven penceresinden)
    B9.kar(c, t, 0, W, 30, 17, 180, 6, 0.7, -260)
    # 'Cemil'
    x, y, s = 540, 1390, 2.55
    a = agiz_l(t, SAHTE_L)
    if mod == "vur":
        st = dict(ifade="panik", bak=(0, 0.05), kirp=False, agiz=a, bob=-14 * vurus,
                  eller={"sol": (-215, -250 + 45 * vurus), "sag": (215, -235 + 45 * vurus)}, bas_aci=2 * math.sin(t * 9))
    else:  # titreyerek yalvarır, elleri göğsünde
        tr = 3 * math.sin(t * 40)
        st = dict(ifade="uzgun", bak=(0, 0), kirp=((t * 0.3) % 1) < 0.03, agiz=a, bob=tr,
                  eller={"sol": (-60 + tr, 120), "sag": (60 - tr, 120)}, bas_aci=-6)
    korku_agzi(st, a, "cemil", morluk=True)
    kisi(c, x + (3 * math.sin(t * 40) if mod != "vur" else 0), y, s, "cemil", st, t)
    # omuz ve berede kar
    for dx in (-150, -90, 95, 160):
        elips(c, x + dx, y - 20 + abs(dx) * 0.05, 34, 10); c.set_source_rgba(0.95, 0.97, 1, 0.85); c.fill()
    # NEFES: buhar (bu gece var!)
    for of in (0.0, 0.35, 0.7):
        O.nefes(c, x - 10 * s, y - 90 * s, t + of, 3.0, 1.8, 1.05)
    c.restore()


def gozetleme(c, t, ciz, cx=540, cy=980, r=520, bugu=0.0):
    """Kapı gözü (balık gözü mercek): çevresi koyu ahşap kapı, pirinç halka, kenarda kararma."""
    g = cairo.LinearGradient(0, 0, W, 0)
    g.add_color_stop_rgb(0, 0.16, 0.1, 0.06); g.add_color_stop_rgb(0.5, 0.22, 0.14, 0.08); g.add_color_stop_rgb(1, 0.14, 0.09, 0.05)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(14):
        c.move_to(0, k * 140 + 30 * math.sin(k)); c.curve_to(300, k * 140 + 40, 700, k * 140 - 30, W, k * 140 + 10)
        c.set_source_rgba(0, 0, 0, 0.15); c.set_line_width(5); c.stroke()
    c.save(); c.arc(cx, cy, r, 0, 2 * math.pi); c.clip()
    ciz(c)
    # mercek kenar kararması ve hafif soğuk ton
    gg = cairo.RadialGradient(cx, cy, r * 0.55, cx, cy, r)
    gg.add_color_stop_rgba(0, 0, 0, 0, 0); gg.add_color_stop_rgba(0.8, 0, 0.01, 0.03, 0.55); gg.add_color_stop_rgba(1, 0, 0, 0.02, 0.97)
    c.arc(cx, cy, r, 0, 2 * math.pi); c.set_source(gg); c.fill()
    if bugu > 0:  # dışarıdan nefesin buğusu camı kaplar
        gb = cairo.RadialGradient(cx, cy + 120, 10, cx, cy + 120, r * 0.9)
        gb.add_color_stop_rgba(0, 0.85, 0.88, 0.92, 0.45 * bugu); gb.add_color_stop_rgba(1, 0.85, 0.88, 0.92, 0)
        c.arc(cx, cy, r, 0, 2 * math.pi); c.set_source(gb); c.fill()
    # cam yansıması
    c.arc(cx - r * 0.3, cy - r * 0.3, r * 0.75, math.pi * 1.05, math.pi * 1.45)
    c.set_source_rgba(1, 1, 1, 0.12); c.set_line_width(26); c.stroke()
    c.restore()
    c.arc(cx, cy, r + 14, 0, 2 * math.pi); c.set_source_rgb(0.55, 0.42, 0.16); c.set_line_width(34); c.stroke()
    c.arc(cx, cy, r + 30, 0, 2 * math.pi); c.set_source_rgb(0.08, 0.05, 0.03); c.set_line_width(6); c.stroke()
    c.arc(cx, cy, r - 2, 0, 2 * math.pi); c.set_source_rgb(0.1, 0.08, 0.04); c.set_line_width(6); c.stroke()


def vurus_egrisi(t, per=0.42):
    """Yumruk ritmi: 0 → 1 (kapıya çarpma anı)."""
    u = (t % per) / per
    return math.exp(-u / 0.12)


def telefon_ekran(c, x, y, s, t, ad="CEMİL", alt=None):
    alt = alt or "00:%02d" % (12 + int(t))
    B8.telefon(c, x, y, s, ad, alt)
    O.isik_parla(c, x, y - 120 * s, 260 * s, (0.55, 0.95, 0.6), 0.25 + 0.08 * math.sin(t * 6))


def ev_kapisi(c, x, y, w, h, t, sars=0.0, isik=1.0, golge=None):
    """Annenin dış kapısı (içeriden): panelli ahşap, kapı gözü, zincir; altından soğuk ışık."""
    dx = sars
    c.rectangle(x - 26, y - 26, w + 52, h + 26); dol(c, "#2e2016", 6)
    c.rectangle(x + dx, y, w, h); dol(c, "#4a3020", 6)
    for yy in (0.08, 0.42, 0.72):
        c.rectangle(x + dx + w * 0.12, y + h * yy, w * 0.76, h * 0.22); kont(c, 4, (0.25, 0.15, 0.1))
    elips(c, x + dx + w / 2, y + h * 0.27, 14, 14); dol(c, "#b08d3a", 3)  # kapı gözü
    elips(c, x + dx + w * 0.85, y + h * 0.52, 20, 20); dol(c, "#b08d3a", 3)  # kol
    # zincir
    c.rectangle(x + dx + w * 0.78, y + h * 0.42, 40, 16); dol(c, "#8a8a8a", 2)
    for k in range(6):
        elips(c, x + dx + w * 0.78 - 14 - k * 16, y + h * 0.43 + 14 * math.sin(k * 0.5 + sars * 0.3), 9, 6)
        c.set_source_rgb(0.6, 0.6, 0.62); c.set_line_width(3); c.stroke()
    c.rectangle(x, y + h - 6, w, 8); c.set_source_rgba(0.85, 0.88, 0.7, 0.75 * isik); c.fill()


def ev_kapi_ici(c, t, u, sars=0.0, anne=True, ifade="panik", kulak=True):
    """Annenin girişi: solda kapı, sağda telefonla anne kapıya kulak veriyor."""
    B8.ev_ic(c, t)
    ev_kapisi(c, 70, 380, 400, 1100, t, sars)
    B8.cerceve_foto(c, 830, 560, 0.75)
    if anne:
        z = 1 + 0.06 * ease(u / 3)
        c.save(); c.translate(700, 1000); c.scale(z, z); c.translate(-700, -1000)
        x, y, s = 720, 1380, 2.05
        st = st_anne(t, ifade, bak=(-0.85, -0.05), bas_aci=-7 if kulak else 0,
                     eller={"sol": (-200, 60), "sag": (100, -110)})
        kisi(c, x, y, s, "anne", st, t)
        hx_, hy_ = st["_el"]["sag"]
        telefon_ekran(c, x + hx_ * s + 10, y + hy_ * s - 40, 0.42, t)
        if ifade in ("panik", "saskin"):
            M.ter(c, x + 160, y - 520, 1.3, 1.0)
        c.restore()
    B8.gece_isik(c, 520, 1000, 950, 0.86, ((270, 1480, 320, 0.7), (980, 700, 300, 0.4)))


def esik_zemin(c, t, z=1.0, tuz=0.0, isik=1.0):
    """Yer seviyesi: kapının alt kısmı, eşik, altındaki ışık şeridi ve odaya düşen ışık yelpazesi."""
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    c.rectangle(-300, -300, W + 600, H + 600); c.set_source_rgb(0.03, 0.025, 0.03); c.fill()
    # kapı alt yarısı
    c.rectangle(-300, -300, W + 600, 1140); dol(c, "#3a2618", 0)
    c.rectangle(80, 200, 920, 420); kont(c, 6, (0.2, 0.12, 0.08))
    # tahta zemin (perspektif)
    for k in range(-6, 16):
        c.move_to(540 + k * 40, 880); c.line_to(540 + k * 260 - 1200 * 0, H + 200)
        c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(3); c.stroke()
    c.restore()


def isik_yelpaze(c, t, golgeler, gap_y, isik=1.0, z=1.0):
    """Kapı altı aralığından süzülen ışık; golgeler: [(x, gen, toynak 0..1)] aralıktaki ayaklar."""
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    c.push_group()
    c.move_to(-200, gap_y); c.line_to(W + 200, gap_y); c.line_to(W + 900, H + 400); c.line_to(-900, H + 400); c.close_path()
    g = cairo.LinearGradient(0, gap_y, 0, H)
    g.add_color_stop_rgba(0, 0.95, 0.92, 0.7, 0.75 * isik); g.add_color_stop_rgba(0.6, 0.9, 0.85, 0.6, 0.18 * isik)
    g.add_color_stop_rgba(1, 0.9, 0.85, 0.6, 0)
    c.set_source(g); c.fill()
    # gölgeler ışığı keser (DEST_OUT)
    c.set_operator(cairo.OPERATOR_DEST_OUT)
    for x, gen, toy in golgeler:
        if toy < 0.5:
            parca = [(x, gen)]
        else:
            k = (toy - 0.5) * 2
            parca = [(x - gen * 0.28 * k - 6, gen * (0.5 - 0.15 * k)), (x + gen * 0.28 * k + 6, gen * (0.5 - 0.15 * k))]
        for px, pw in parca:
            yay = (px - 540) * 1.9
            c.move_to(px - pw / 2, gap_y); c.line_to(px + pw / 2, gap_y)
            c.line_to(px + pw / 2 + yay + pw * 2.2, H + 300); c.line_to(px - pw / 2 + yay - pw * 2.2, H + 300); c.close_path()
            c.set_source_rgba(0, 0, 0, 0.92); c.fill()
    c.set_operator(cairo.OPERATOR_OVER)
    c.pop_group_to_source(); c.paint()
    # aralığın kendisi: parlak şerit + içinde ayak uçları
    c.rectangle(-200, gap_y - 14, W + 400, 16); c.set_source_rgba(1, 0.96, 0.78, isik); c.fill()
    for x, gen, toy in golgeler:
        if toy < 0.5:  # ayakkabı burnu
            yuv(c, x - gen / 2, gap_y - 14, gen, 16, 6); c.set_source_rgb(0.02, 0.02, 0.02); c.fill()
        else:  # yarık toynak: iki sivri tırnak
            k = (toy - 0.5) * 2
            for sx in (-1, 1):
                bx = x + sx * (gen * 0.22 * k + 8)
                c.move_to(bx - gen * 0.2, gap_y + 2); c.line_to(bx + sx * gen * 0.05, gap_y - 14); c.line_to(bx + gen * 0.2, gap_y + 2)
                c.close_path(); c.set_source_rgb(0.02, 0.02, 0.02); c.fill()
    c.restore()


def tuz_cizgi(c, x0, x1, y, t, yan=0.0, z=1.0):
    """Eşik boyunca tuz şeridi; yan>0: cızırdar, turuncu kor ve duman."""
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    if x1 > x0:
        rng = np.random.default_rng(13)
        n = int((x1 - x0) / 3)
        xs = rng.uniform(x0, x1, n); ys = rng.normal(y, 9, n); rs = rng.uniform(2, 5, n)
        for xx, yy, rr in zip(xs, ys, rs):
            elips(c, xx, yy, rr, rr * 0.7); c.set_source_rgba(0.96, 0.96, 0.98, 0.95); c.fill()
        if yan > 0:
            for xx, yy in zip(xs[::7], ys[::7]):
                if abs(xx - 380) < 140 or abs(xx - 700) < 140:
                    a = yan * (0.5 + 0.5 * math.sin(t * 30 + xx))
                    elips(c, xx, yy, 5, 4); c.set_source_rgba(1, 0.45, 0.1, a); c.fill()
            for cx_ in (380, 700):
                O.isik_parla(c, cx_, y, 200, (1, 0.45, 0.1), 0.35 * yan)
                for k in range(5):  # duman
                    v = ((t * 0.9 + k * 0.2) % 1.0)
                    yy = y - 30 - 380 * v
                    r = 30 + 70 * v
                    gs = cairo.RadialGradient(cx_ + 40 * math.sin(t * 2 + k), yy, 0, cx_ + 40 * math.sin(t * 2 + k), yy, r)
                    gs.add_color_stop_rgba(0, 0.75, 0.75, 0.8, 0.4 * yan * (1 - v)); gs.add_color_stop_rgba(1, 0.75, 0.75, 0.8, 0)
                    c.arc(cx_ + 40 * math.sin(t * 2 + k), yy, r, 0, 6.3); c.set_source(gs); c.fill()
    c.restore()


def tuzluk(c, x, y, s, aci):
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    yuv(c, -55, -110, 110, 200, 22); c.set_source_rgba(0.85, 0.9, 0.95, 0.55); c.fill_preserve(); kont(c, 5, (0.3, 0.3, 0.35))
    yuv(c, -45, -40, 90, 120, 16); c.set_source_rgba(0.98, 0.98, 1, 0.95); c.fill()  # içindeki tuz
    yuv(c, -60, -150, 120, 50, 14); dol(c, "#b8bcc4", 4)  # metal kapak
    for k in range(5):
        elips(c, -36 + k * 18, -150, 4, 3); c.set_source_rgb(0.15, 0.15, 0.18); c.fill()
    c.restore()


def toynak_izi(c, x, y, s, a=1.0, aci=0.0, islak=1.0):
    """Islak, çamurlu yarık toynak izi (halıda)."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s * 0.55)
    for sx in (-1, 1):
        c.move_to(sx * 4, -24); c.curve_to(sx * 28, -24, sx * 30, 20, sx * 6, 24); c.close_path()
        c.set_source_rgba(0.14, 0.1, 0.06, 0.88 * a); c.fill_preserve()
        c.set_source_rgba(0.5, 0.6, 0.8, 0.35 * a * islak); c.set_line_width(3); c.stroke()
    c.restore()


# ================================================================ setler
def set_kanca(c, t, u):
    """KANCA: kapı gözünden 'Cemil' kapıyı yumrukluyor, nefesi buhar. Annenin elinde telefonda da CEMİL."""
    v = vurus_egrisi(t)
    z = 1.0 + 0.05 * v + 0.04 * ease(u / 2.5)
    gozetleme(c, t, lambda cc: sahanlik(cc, t, 540, 980, 0.62 * z, "vur", v), bugu=0.4 + 0.25 * math.sin(t * 2))
    # telefon: alt köşede annenin eli, ekranda CEMİL arıyor
    c.save(); c.translate(865, 1700); c.rotate(-0.12)
    elips(c, 0, 120, 120, 150); dol(c, "#e2c0a2", 5)
    telefon_ekran(c, 0, 0, 0.62, t, "CEMİL", "arıyor...")
    c.restore()


def set_ev_tel(c, t, u):
    v = vurus_egrisi(t, 0.6) * (1 if u < 1.6 else 0.25)
    ev_kapi_ici(c, t, u, sars=5 * v, ifade="panik")


def set_cemil_yakin(c, t, u, ifade="saskin", buhar=1.0):
    B9.set_cemil_yakin(c, t, u, ifade, buhar)


def set_kapi_goz(c, t, u):
    """Tekrar kapı gözü: 'Cemil' titriyor, ellerini hohluyor. Buhar bol, cama buğu yapıyor."""
    z = 1.0 + 0.1 * ease(u / 3.5)
    gozetleme(c, t, lambda cc: sahanlik(cc, t, 540, 980, 0.72 * z, "yalvar"), bugu=0.55 + 0.2 * ease(u / 3))


def set_kilit(c, t, u):
    """Yakın plan: annenin eli zinciri çözüyor, anahtar dönmeye başlıyor."""
    c.rectangle(0, 0, W, H); dol(c, "#4a3020", 0)
    c.save(); c.translate(540, 960); c.scale(2.6, 2.6); c.translate(-400, -870)
    ev_kapisi(c, 70, 380, 400, 1100, t, 0.0)
    p = ease(ramp(u, 0.1, 0.8))
    # zincir sürgüden çıkıyor
    c.rectangle(372, 842, 40, 16); dol(c, "#8a8a8a", 2)
    # el
    hx_, hy_ = 405 - 40 * p, 830 + 10 * p
    c.move_to(hx_ + 10, hy_ - 22); c.line_to(700, hy_ + 60); c.line_to(700, hy_ + 150); c.line_to(hx_ + 10, hy_ + 24); c.close_path()
    dol(c, "#7a6a78", 3)
    elips(c, hx_, hy_, 34, 26); dol(c, "#e2c0a2", 3)
    for k in range(3):
        elips(c, hx_ - 28 + k * 16, hy_ - 22, 8, 14); dol(c, "#e2c0a2", 2)
    c.restore()
    B8.gece_isik(c, 540, 960, 900, 0.8, ())


def set_lamba(c, t, u):
    """Fener yakın: alev titrer, camda Hayri'nin silik yüzü belirir."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.02, 0.02, 0.04); c.fill()
    B9.kar_arka(c, t)
    tit = 0.55 + 0.45 * abs(math.sin(t * 23) * math.sin(t * 7.3))
    B6.lamba_buyuk(c, 540, 1050, 2.4, t, tit, 0.05 * math.sin(t * 3), catlak=1.0)
    a = 0.5 * ramp(u, 0.2, 0.8)
    if a > 0:
        st = korku_agzi(dict(ifade="uzgun", bak=(0, 0), kirp=False, bob=0), agiz(t, "H17"), "hayri")
        c.push_group()
        kisi(c, 540, 1150, 0.7, "hayri", st, t)
        c.pop_group_to_source(); c.paint_with_alpha(a)
    O.isik_parla(c, 540, 1000, 600 * tit, (1, 0.72, 0.38), 0.35 * tit)
    B9.kar_on(c, t)


def set_cemil_bagir(c, t, u):
    B9.set_cemil_yakin(c, t, u + 3, "panik", 1.3)


def set_tuz(c, t, u):
    """Yer seviyesi: tuzluk eğilir, eşik boyunca beyaz şerit uzar. Kapı altında ışık."""
    z = 1.0 + 0.05 * ease(u / 3)
    esik_zemin(c, t, z)
    p = ease(ramp(u, 0.25, 2.2))
    gol = [(380, 110, 0.0), (700, 110, 0.0)]
    isik_yelpaze(c, t, gol, 880, 1.0, z)
    x1 = 60 + 960 * p
    tuz_cizgi(c, 60, x1, 905, t, 0.0, z)
    # tuzluk + akan taneler
    tx, ty = x1 + 40, 520
    tuzluk(c, tx, ty, 1.5, 2.4)
    rng = np.random.default_rng(int(t * 30))
    if 0.02 < p < 0.99:
        for _ in range(26):
            yy = rng.uniform(ty + 120, 900); xx = tx - 60 + rng.normal(0, 10) - (yy - ty) * 0.05
            elips(c, xx, yy, 3, 4); c.set_source_rgba(0.97, 0.97, 1, 0.9); c.fill()
    # el
    elips(c, tx + 110, ty - 100, 80, 60); dol(c, "#e2c0a2", 5)
    O.karanlik(c, isiklar=[(540, 900, 900, 0.95)], taban=0.85, renk=(0.01, 0.01, 0.03))


def set_kapi_alti(c, t, u):
    """Kapı altı aralığı: iki ayak gölgesi. Tuza değince cızırdar, gölgeler toynağa döner."""
    z = 1.15 + 0.15 * ease(u / 3.4)
    esik_zemin(c, t, z)
    ilerle = ease(ramp(t, C["temas"] - 0.6, C["temas"]))
    toy = ease(ramp(t, C["temas"] + 0.15, C["toynak"]))
    sal = 6 * math.sin(t * 5)
    gol = [(380 + sal + 10 * ilerle, 110, toy), (700 - sal - 10 * ilerle, 110, toy)]
    isik_yelpaze(c, t, gol, 880, 0.9 + 0.1 * math.sin(t * 20), z)
    yan = ramp(t, C["temas"], C["temas"] + 0.15)
    tuz_cizgi(c, 60, 1020, 905, t, yan, z)
    O.karanlik(c, isiklar=[(540, 920, 900, 0.95)], taban=0.85, renk=(0.01, 0.01, 0.03))
    a = ramp(t, C["toynak"] + 0.2, C["toynak"] + 0.5)
    if a > 0:
        for x_ in (380, 700):
            xs = 540 + (x_ - 540) * z
            c.arc(xs, 900 + (880 - 900) * z, 120 + 6 * math.sin(t * 8), 0, 6.3)
            c.set_source_rgba(1, 0.15, 0.1, a); c.set_line_width(9); c.stroke()
        c.save(); c.select_font_face("DejaVu Sans", 0, 1)
        for s_, fs, yy, col in (("AYAK DEĞİL.", 70, 560, (1, 1, 1)), ("TOYNAK.", 110, 690, (1, 0.15, 0.1))):
            B._buyuk(c, s_, 540, yy, fs, (*col, a))
        c.restore()


def set_kapi_sars(c, t, u):
    """Kapı çıldırmış gibi yumruklanır; zincir sallanır, toz dökülür. Sonra birden sessizlik."""
    sus = t >= C["sus"]
    v = 0.0 if sus else vurus_egrisi(t, 0.22)
    r = np.random.default_rng(int(t * 30)).uniform(-1, 1, 2)
    z = 1.25 + 0.04 * v
    c.save(); c.translate(540, 960); c.scale(z, z); c.translate(-540, -960)
    B8.ev_ic(c, t)
    ev_kapisi(c, 290, 300, 500, 1200, t, 0 if sus else 10 * v * r[0], isik=1.0 if not sus else 0.0)
    if not sus:
        rng = np.random.default_rng(int(t * 30) + 5)
        for _ in range(int(30 * v)):
            elips(c, rng.uniform(260, 820), rng.uniform(260, 1400), 3, 3); c.set_source_rgba(0.8, 0.75, 0.65, 0.7); c.fill()
    c.restore()
    if sus:  # kapı altındaki ışık geri gelir, gölge yok
        k = ramp(t, C["sus"] + 0.4, C["sus"] + 0.7)
        c.rectangle(290 * 1.25 - 135, 1500 * 1.25 - 470, 500 * 1.25, 10); c.set_source_rgba(0.85, 0.88, 0.7, 0.8 * k); c.fill()
    B8.gece_isik(c, 540, 960, 900, 0.82, ((540, 1400, 400, 0.6),))


def set_anne_rahat(c, t, u):
    """Anne sırtını kapıya verip yere çöker; telefon kucağında, eşikte tuz."""
    B8.ev_ic(c, t)
    ev_kapisi(c, 290, 260, 500, 1240, t, 0)
    tuz_cizgi(c, 260, 820, 1515, t, 0.0)
    z = 1 + 0.05 * ease(u / 3)
    c.save(); c.translate(540, 1200); c.scale(z, z); c.translate(-540, -1200)
    x, y, s = 540, 1560, 2.0
    acik = aktif(t, "A11")
    st = st_anne(t, "uzgun", bak=(0, 0.3), kirp=not acik or ((t * 0.4) % 1) < 0.3, bas_aci=4,
                 eller={"sol": (-90, 330), "sag": (90, 330)})
    kisi(c, x, y, s, "anne", st, t)
    telefon_ekran(c, x, y + 330 * s - 30, 0.36, t)
    O.nefes(c, x, y - 90 * s, t, 1.0, 0.35, 2.4)  # evde de soğuk: insan nefesi
    c.restore()
    B8.gece_isik(c, 540, 1100, 900, 0.85, ((540, 1500, 400, 0.5),))


def set_koridor(c, t, u):
    """Geniş plan, yavaş geri çekiliş: solda kapıda çökmüş anne; sağda Cemil'in odası aralık,
    perde savruluyor. Halıda ıslak toynak izleri odadan annenin arkasına kadar."""
    p = ease(ramp(u, 0, 2.4))
    z = 1.55 - 0.55 * p
    c.save(); c.translate(260, 1150); c.scale(z, z); c.translate(-260 - 0 * p, -1150)
    B8.ev_ic(c, t)
    # koridor halısı
    c.move_to(-100, 1640); c.line_to(1180, 1560); c.line_to(1180, 1760); c.line_to(-100, 1860); c.close_path()
    c.set_source_rgb(0.42, 0.14, 0.14); c.fill()
    for k in range(10):
        c.move_to(-100 + k * 130, 1640 - k * 8); c.line_to(-100 + k * 130, 1860 - k * 10)
        c.set_source_rgba(0.6, 0.45, 0.2, 0.35); c.set_line_width(5); c.stroke()
    # sol: dış kapı + çökmüş anne
    ev_kapisi(c, -60, 640, 330, 980, t, 0)
    st = dict(ifade="uzgun", bak=(0.6, 0.2), kirp=True, agiz=0, bob=0, eller={"sol": (-90, 330), "sag": (90, 330)})
    kisi(c, 150, 1600, 1.05, "anne", st, t)
    # sağ: Cemil'in odası, kapı aralık; içeride mavi pencere ışığı ve savrulan perde
    c.rectangle(830, 600, 300, 1000); c.set_source_rgb(0.08, 0.1, 0.18); c.fill()
    c.save(); c.rectangle(830, 600, 300, 1000); c.clip()
    B9.oda_pencere(c, t, 900, 760, 200, 360)
    c.restore()
    c.move_to(830, 600); c.line_to(760, 560); c.line_to(760, 1650); c.line_to(830, 1600); c.close_path(); dol(c, "#3a2a1c", 4)
    O.isik_parla(c, 980, 1000, 420, (0.55, 0.7, 1), 0.25)
    # izler: kapıdan annenin arkasına
    n = 9
    for i in range(n):
        q = i / (n - 1)
        x = 850 - 590 * q + (16 if i % 2 else -16)
        y = 1650 + 70 * q
        a = 1.0 if i < n - 1 else ramp(t, C["son_iz"], C["son_iz"] + 0.08)
        toynak_izi(c, x, y, 1.3, a, -1.4, islak=1.0)
    c.restore()
    B8.gece_isik(c, 540, 1300, 1100, 0.84, ((870, 1100, 500, 0.7),))
    if t >= C["son_iz"]:
        k = math.exp(-(t - C["son_iz"]) / 0.25)
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.06 * k); c.fill()


def set_arkasi(c, t, u):
    """Yakın: annenin yüzü (rahatlamış), omzunun üstünde karanlıkta iki göz ve sırıtış belirir."""
    B8.ev_ic(c, t)
    c.rectangle(0, 0, W, H); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
    z = 1.0 + 0.1 * ease(u / 3)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    g = ease(ramp(u, 0.2, 2.2))
    c.push_group()
    B9.kapi_yuz(c, 330, 700, 0.62, t, 0.35 + 0.65 * g, egik=-0.35)
    c.pop_group_to_source(); c.paint_with_alpha(0.15 + 0.6 * g)
    O.parlayan_goz(c, 330 - 0, 680, 1.4, 0.4 + 0.6 * g, (1, 0.25, 0.15))
    fark = t >= C["F08"][0] + 0.9
    st = st_anne(t, "saskin" if fark else "uzgun", kirp=not fark, bak=(-0.8, -0.1) if fark else (0, 0),
                 eller={"sol": (-90, 330), "sag": (90, 330)}, bas_aci=-3 if fark else 4)
    kisi(c, 680, 1500, 2.6, "anne", st, t)
    if fark:
        M.ter(c, 920, 800, 1.6, 1.0)
    c.restore()
    O.karanlik(c, isiklar=[(700, 1150, 750, 0.95), (330, 700, 350, 0.5 * g)], taban=0.9, renk=(0.0, 0.0, 0.02))


def set_siyah(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    B9.kar(c, t, 0, W, 40, 21, 120, 5, 0.35, 80)
    # tuz şeridi + iki toynak izi
    tuz_cizgi(c, 140, 940, 420, t, 0.4)
    toynak_izi(c, 460, 330, 1.6, 1, 0.0); toynak_izi(c, 620, 300, 1.6, 1, 0.0)
    a = ramp(u, 0.0, 0.3)
    M.altyazi(c, "KURAL 8: Eşiğe tuz dök.", 620, "#ff4a3a", a=a, boyut=50)
    sc = 0.7 + 0.3 * ease(ramp(u, 0.3, 0.65))
    c.save(); c.translate(540, 830); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN", 0, -70, 100, (1, 1, 1, ramp(u, 0.3, 0.5)))
    B._buyuk(c, "30 GECESİ KALDI.", 0, 60, 92, (0.9, 0.08, 0.06, ramp(u, 0.3, 0.5)))
    c.restore()
    a = ramp(u, 0.9, 1.3)
    if a > 0:
        M.altyazi(c, "Sen tuzu nereye dökerdin?", 1100, "#ffffff", a=a, boyut=50)
        M.altyazi(c, "KAPI ya da PENCERE yaz.", 1175, "#ffd23f", a=a, boyut=46)
    a = ramp(u, 1.5, 1.9)
    if a > 0:
        M.altyazi(c, "11. GECE YAKINDA", 1390, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1500, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1730)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kanca": set_kanca, "ev_tel": set_ev_tel, "cemil_yakin": set_cemil_yakin, "kapi_goz": set_kapi_goz,
       "kilit": set_kilit, "lamba": set_lamba, "cemil_bagir": set_cemil_bagir, "tuz": set_tuz,
       "kapi_alti": set_kapi_alti, "kapi_sars": set_kapi_sars, "anne_rahat": set_anne_rahat,
       "koridor": set_koridor, "arkasi": set_arkasi, "siyah": set_siyah, "kart": set_kart}


# ================================================================ HUD / yazılar
def saat(t):
    return "03:12" if t < C["lamba"] else "03:13"


def hud(c, t):
    m = saat(t)
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 10")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 10")
    c.restore()


VURGU = {"C": (1.0, 0.55, 0.1), "A": (1.0, 0.82, 0.25), "T": (1.0, 0.22, 0.15), "H": (0.55, 0.85, 1.0),
         "F": (1.0, 0.22, 0.15)}


@functools.lru_cache(None)
def hiz():
    return json.load(open(os.path.join(VP, "hizalama.json")))


def altyazilar(c, t, cek):
    y = 1640 if cek == "kanca" else A2.Y
    ak = [k for k in LINES if aktif(t, k, 0.4)]
    for k in sorted(ak, key=lambda q: -C[q][0]):
        if A2.ciz(c, t, C[k][0], hiz()[k]["kelimeler"], VURGU[k[0]], y=y):
            return


def hatirlatma(c, t, u):
    """Yeni izleyici için: B9'da nefesi yoktu, bu gece var."""
    a = ramp(u, 0.2, 0.45)
    if a <= 0:
        return
    c.save(); c.select_font_face("DejaVu Sans", 0, 1)
    for i, (s_, col) in enumerate((("DÜN GECE: NEFESİ ÇIKMIYORDU", (0.75, 0.8, 0.9)), ("BU GECE: ÇIKIYOR", (1, 0.22, 0.15)))):
        b = a * ramp(u, 0.2 + 0.5 * i, 0.45 + 0.5 * i)
        c.set_font_size(44 if i == 0 else 60); e = c.text_extents(s_)
        yy = 430 + i * 95
        yuv(c, 540 - e.x_advance / 2 - 20, yy - 52, e.x_advance + 40, 72 if i == 0 else 88, 14); c.set_source_rgba(0, 0, 0, 0.7 * b); c.fill()
        c.move_to(540 - e.x_advance / 2, yy); c.set_source_rgba(*col, b); c.show_text(s_)
    c.restore()


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("kanca", "ev_tel", "cemil_bagir", "kapi_sars", "kapi_alti") and not (cek == "kapi_sars" and t >= C["sus"]):
        r = np.random.default_rng(int(t * 30)).uniform(-4, 4, 2); dx += r[0]; dy += r[1]
    for t_, g in ((0.0, 26), (C["toynak"], 16), (C["sus"], 10), (C["son_iz"], 12), (C["kesik"], 20)):
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    if cek == "kanca":  # her yumrukta sarsıntı
        v = vurus_egrisi(t); dx += 8 * v * math.sin(t * 90); dy += 6 * v
    egim = {"cemil_bagir": -0.03, "kapi_sars": 0.02, "arkasi": -0.025}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek not in ("kart", "siyah")) else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz + (0.06 * math.exp(-t / 0.1) if cek == "kanca" else 0)
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    SET[cek](c, t, u)
    c.restore()
    if cek not in ("kart", "siyah", "kanca", "kapi_alti"):
        B.renk_ayar(s, 0.25)
    if cek not in ("kart", "siyah"):
        O.vinyet(c, 0.7)
        O.gren(c, t, 0.05)
        hud(c, t)
        altyazilar(c, t, cek)
        M.filigran(c, O.FILIGRAN)
    if cek == "cemil_yakin":
        hatirlatma(c, t, u)
    if cek == "kanca":
        pul = 1 + 0.1 * math.exp(-t / 0.1)
        a = 1 - ramp(t, C["kanca_son"] - 0.25, C["kanca_son"])
        c.save(); c.translate(540, 470); c.scale(pul, pul)
        B._buyuk(c, "KAPIDA OĞLUM VAR.", 0, -55, 82, (1, 1, 1, a))
        B._buyuk(c, "OĞLUM TELEFONDA.", 0, 60, 86, (0.92, 0.06, 0.05, a))
        c.restore()
    gl = 0.0
    for t_, d, g in ((0.0, 0.12, 0.7), (C["temas"], 0.15, 0.5), (C["toynak"], 0.2, 0.7), (C["T11"][0], 0.3, 0.8),
                     (C["son_iz"], 0.12, 0.4), (C["kesik"], 0.3, 0.9)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
SFX = os.path.join(HERE, "..", "sfx")
SFX10 = os.path.join(HERE, "sfx")


@functools.lru_cache(None)
def fx(ad):
    yol = os.path.join(SFX10, ad + ".mp3")
    if not os.path.exists(yol):
        yol = os.path.join(SFX, ad + ".mp3")
    x = S.load(yol)
    return x / (np.abs(x).max() + 1e-9)


def dongu(x, d):
    n = int(d * SR); out = np.zeros(n); i = 0; f = int(0.5 * SR)
    while i < n:
        k = min(len(x), n - i); out[i:i + k] += x[:k]
        i += len(x) - f
    return out


def ortam_maske(adlar, n):
    m_ = np.zeros(n)
    for t0, cek in CEK:
        if cek in adlar:
            nxt = [e for e, _ in CEK if e > t0]
            j = int(nxt[0] * SR) if nxt else n
            m_[int(t0 * SR):j] = 1
    k = int(0.15 * SR)
    return np.convolve(m_, np.ones(k) / k, "same")


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 41, 1.0), 0.0, 0.45)
    n = int(C["kesik"] * SR)
    # ortam: mezarlıkta rüzgâr, evde sessiz ev uğultusu
    dis = ortam_maske(("cemil_yakin", "lamba", "cemil_bagir", "kanca", "kapi_goz"), n)
    r = dongu(fx("ruzgar"), C["kesik"])
    m.put(m.sfx, r * (0.12 + 0.43 * dis), 0.0, 1.0)
    ev = dongu(fx("sessiz_ev"), C["kesik"])
    m.put(m.sfx, ev * (1 - dis) * 0.5, 0.0, 1.0)
    # KANCA: darbe + yumruklar ilk karede
    m.put(m.sfx, fx("kanca_vurus"), 0.0, 1.0)
    m.put(m.sfx, fx("vurus"), 0.0, 0.8)
    ky = fx("kapi_yumruk")
    m.put(m.sfx, ky, 0.0, 0.95, -0.2)
    m.put(m.sfx, ky[:int(1.6 * SR)] * np.linspace(1, 0.2, int(1.6 * SR))[:len(ky[:int(1.6 * SR)])], C["kanca_son"], 0.6, -0.4)
    m.put(m.sfx, fx("kapi_gozu"), C["kapi_goz"], 0.8)
    for t0, cek in CEK[1:]:
        if cek not in ("kart", "siyah", "kapi_alti", "koridor"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.3)
    # kalp: giderek hızlanan gerilim (sessizlikte kesilir)
    kt = dongu(fx("kalp"), C["kesik"] - 0.5)
    kt *= np.linspace(0.25, 0.8, len(kt))
    m.put(m.sfx, kt, 0.5, 0.9)
    # kapı gözünde yalvarırken hafif tıklatma
    for d in (0.0, 0.5, 1.0):
        m.put(m.sfx, B9.kapi_tak(), C["kapi_goz"] + 0.1 + d, 0.35, -0.3)
    m.put(m.sfx, fx("kilit"), C["kilit"] + 0.05, 1.0)
    m.put(m.sfx, fx("alev"), C["lamba"] + 0.05, 0.9)
    m.put(m.sfx, fx("vurus"), C["lamba"], 0.6)
    m.put(m.sfx, fx("nefes_korku"), C["C37"][0] - 0.5, 0.35, 0.2)
    m.put(m.sfx, fx("tuz_dok"), C["tuz"] + 0.2, 1.0)
    m.put(m.sfx, fx("kar_adim"), C["kapi_alti"], 0.4)
    m.put(m.sfx, fx("tuz_cizirti"), C["temas"], 1.0)
    m.put(m.sfx, fx("vurus"), C["toynak"], 1.0)
    m.put(m.sfx, fx("toynak"), C["toynak"] + 0.1, 0.6)
    # kapı sarsılır → birden sus
    sars = fx("kapi_yumruk")
    d = C["sus"] - C["kapi_sars"]
    sg = dongu(sars, d)
    m.put(m.sfx, sg, C["kapi_sars"], 1.1)
    m.put(m.sfx, fx("demir_kapi"), C["kapi_sars"] + 0.1, 0.4)
    B3.sessiz(m, C["sus"], C["sus"] + 0.9, 0.15, 0.1)
    m.put(m.sfx, fx("toynak_uzak"), C["sus"] + 0.35, 0.9, 0.3)
    m.put(m.sfx, fx("toynak_ic"), C["son_iz"] - 0.05, 1.1, -0.3)
    B3.sessiz(m, C["koridor"], C["son_iz"] - 0.05, 0.4, 0.5)
    m.put(m.sfx, fx("nefes_arka"), C["arkasi"] + 0.05, 0.9, -0.4)
    m.put(m.sfx, fx("yukselen"), C["kesik"] - 2.6, 0.55)
    m.put(m.sfx, fx("vurus"), C["kesik"], 1.0)
    m.put(m.sfx, fx("hat_kesik"), C["kesik"] + 0.05, 0.6)
    m.put(m.sfx, fx("vurus"), KART, 0.5)
    for k in LINES:
        m.ses(vox(k), C[k][0], 1.0)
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
        for f in (vox, bosluklar, zarf, hiz):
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
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B10.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
