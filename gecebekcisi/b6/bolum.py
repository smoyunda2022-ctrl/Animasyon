"""Gece Bekçisi – Bölüm 6 "Gölge".

python3 bolum.py ses | still t.. | render  -> render/GECE_BEKCISI_B6.mp4
Kulübede Hayri'nin sandalyesinde ikinci bir Cemil oturuyor. İpucu: lamba gölgeyi yalan söyletmez.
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


B = _yukle("b1bolum_b6", os.path.join(HERE, "..", "b1", "bolum.py"))
B2 = _yukle("b2bolum_b6", os.path.join(HERE, "..", "b2", "bolum.py"))
B3 = _yukle("b3bolum_b6", os.path.join(HERE, "..", "b3", "bolum.py"))
B5 = _yukle("b5bolum_b6", os.path.join(HERE, "..", "b5", "bolum.py"))

FPS = M.FPS
SR = S.SR
VP = os.path.join(HERE, "voices_p")
AF = dict(B5.AF)
# kulübede, yakından: yankı az, sıcak ama hafif kalın; "fazla sakin"
AF["taklit_ic"] = (f"asetrate={int(SR * 0.95)},aresample={SR},atempo=1.053,highpass=f=70,lowpass=f=7000,"
                   "acompressor=threshold=-24dB:ratio=3,aecho=0.8:0.35:30|70:0.18|0.08,volume=1.15")
AF["hayri_lamba"] = ("highpass=f=180,lowpass=f=3800,acompressor=threshold=-24dB:ratio=3,"
                     "aecho=0.8:0.7:120|260|420:0.35|0.22|0.12,tremolo=f=7:d=0.25,volume=1.3")

M.KARAKTER["anne"] = dict(ten="#e2c0a2", sac="#2a1d16", sacstil="zeynep", ust="#6b4a52", ust_tip="bluz",
                          goz="#3a2a20", kadin=True, yanak=0.06)

LINES = {
    "C21": ("cemil", 1.1, ["Sen...", "Sen... sen kimsin?"], None),
    "T04": ("taklit_ic", 1.1, ["Geç kaldın.", "Geç kaldın. Kapıyı kilitle...", "Çukurdaki oydu...",
                               "Çukurdaki oydu... Gerçek Cemil benim."], None),
    "C22": ("cemil", 1.0, ["Kanıtla."], None),
    "T05": ("taklit_ic", 1.05, ["Annem son gece...", "Annem son gece... \"O mezarlığa gitme\"",
                                "Annem son gece... \"O mezarlığa gitme\" demişti.", "Hatırlıyor musun?"], None),
    "C23": ("cemil", 1.05, ["Gölgen...", "Gölgen... sallanmıyor."], None),
    "T06": ("taklit_kotu", 1.0, ["Lambayı söndür...", "Lambayı söndür... Cemil."], None),
    "H15": ("hayri_lamba", 1.0, ["Cemil...", "Cemil... yağım bitiyor..."], None),
}
CEMIL_L = ("C21", "C22", "C23")
TAKLIT_L = ("T04", "T05", "T06")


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

    CEK.append((0.0, "kanca"))
    C["goz"] = 0.95
    e = 1.45
    CEK.append((e, "kapi"))
    at("C21", e + 0.1)
    e = son("C21")
    CEK.append((e, "oturan"))
    at("T04", e + 0.2)
    C["yakin4"] = pbas(C, "T04", 2) - 0.1
    CEK.append((C["yakin4"], "oturan_yakin"))
    e = son("T04")
    CEK.append((e, "cemil_yakin"))
    at("C22", e + 0.08)
    e = son("C22")
    CEK.append((e, "ani"))
    at("T05", e + 0.25)
    C["hatirla"] = pbas(C, "T05", 3) - 0.08
    CEK.append((C["hatirla"], "oturan_yakin2"))
    e = C["T05"][0] + C["T05"][1] + 0.1
    C["defter"] = (e, 2.3); CEK.append((e, "defter"))
    e += 2.3
    CEK.append((e, "golge"))
    at("C23", e + 0.5)
    C["don"] = C["C23"][0] + C["C23"][1] + 0.1
    e = C["don"] + 0.9
    CEK.append((e, "son_yakin"))
    at("T06", e + 0.15)
    e = C["T06"][0] + C["T06"][1] + 0.1
    C["kaldir"] = e; CEK.append((e, "lamba"))
    C["catla"] = e + 1.3
    at("H15", C["catla"] + 0.35)
    e = C["H15"][0] + C["H15"][1] + 0.15
    C["karanlik"] = e; CEK.append((e, "siyah"))
    kart = e + 0.9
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


# ================================================================ karakterler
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


def st_taklit(t, p=0.0, kara=0.0, aci=0.0, ifade="sakin", **kw):
    a = max(agiz(t, k) for k in TAKLIT_L)
    st = dict(ifade=ifade, bak=(0, 0), kirp=False, agiz=0.0, bas_aci=aci, bob=0.0,
              on_ciz=B5.taklit_yuz(p, kara, a, aci))
    st.update(kw)
    return st


def sallanma(t):
    """Sandalye: C23'te gövde sallanır; asıl korku gölgede."""
    return 0.08 * math.sin(t * 2.3)


def oturan_taklit(c, t, x, y, s, st):
    sal = sallanma(t)
    B5.sandalye(c, x, y, s * 1.04, sal)
    B5.oturan(c, t, x, y, s, sal, st)


def lamba_buyuk(c, x, y, s, t, can=1.0, egim=0.0, catlak=0.0):
    """Hayri'nin gaz lambası, yakın: cam fanus, fitil, alev."""
    c.save(); c.translate(x, y); c.scale(s, s)
    yuv(c, -70, 120, 140, 46, 12); dol(c, "#5a4632", 4)
    elips(c, 0, 108, 92, 30); dol(c, "#6b5238", 4)
    c.move_to(-40, 100); c.curve_to(-110, 40, -110, -90, -40, -150); c.line_to(40, -150)
    c.curve_to(110, -90, 110, 40, 40, 100); c.close_path()
    c.set_source_rgba(1, 0.85, 0.55, 0.12 + 0.25 * can); c.fill_preserve(); kont(c, 4)
    fh = 46 * can * (0.9 + 0.1 * math.sin(t * 23))
    if fh > 1:
        c.move_to(egim * 30, 40 - fh * 2); c.curve_to(16, 30 - fh, 16, 38, 0, 46); c.curve_to(-16, 38, -16, 30 - fh, egim * 30, 40 - fh * 2)
        g = cairo.LinearGradient(0, 40 - fh * 2, 0, 46)
        g.add_color_stop_rgba(0, 1, 0.95, 0.7, 0.95); g.add_color_stop_rgba(0.7, 1, 0.6, 0.2, 0.95); g.add_color_stop_rgba(1, 0.3, 0.4, 1, 0.9)
        c.set_source(g); c.fill()
    c.rectangle(-6, 44, 12, 30); c.set_source_rgb(0.25, 0.2, 0.15); c.fill()
    yuv(c, -50, -178, 100, 32, 8); dol(c, "#3a2f25", 4)
    c.move_to(-30, -178); c.curve_to(-30, -240, 30, -240, 30, -178); kont(c, 6, (0.25, 0.2, 0.15))
    if catlak > 0:
        r = np.random.default_rng(77)
        for k in range(6):
            x0, y0 = 30, -40
            pts = [(x0, y0)]
            a_ = r.uniform(0, 2 * math.pi)
            for j in range(4):
                L = r.uniform(18, 34) * catlak
                a_ += r.uniform(-0.6, 0.6)
                pts.append((pts[-1][0] + L * math.cos(a_), pts[-1][1] + L * math.sin(a_)))
            c.move_to(*pts[0])
            for p_ in pts[1:]:
                c.line_to(*p_)
            c.set_source_rgba(1, 1, 1, 0.85); c.set_line_width(2.5); c.stroke()
    c.restore()


def golge(c, ciz, a=0.85, renk=(0.02, 0.01, 0.01)):
    """ciz() ile çizilen her şeyin tek renk gölgesi."""
    c.push_group(); ciz(); pat = c.pop_group()
    c.set_source_rgba(*renk, a); c.mask(pat)


# ================================================================ setler
def kulube_isik(c, lx, ly, a=1.0, r=900, taban=0.86):
    O.karanlik(c, isiklar=[(lx, ly, r * max(a, 0.15), 0.95 * max(a, 0.2))], taban=taban, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, lx, ly, 600, (1, 0.72, 0.38), 0.28 * a)


def set_kanca(c, t, u):
    """KANCA: Hayri'nin sandalyesinde oturan Cemil başını kaldırır; gözler ışığı yakalar, gülümser."""
    B.kulube_ic(c, t)
    z = 1.0 + 0.05 * ease(u / 1.5)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    kalk = ease(ramp(t, 0.15, 0.95))
    p = 0.3 * ease(ramp(t, C["goz"], C["goz"] + 0.3))
    st = st_taklit(t, p, 0.0, -4 * kalk, "bos", bak=(0, 0.9 - 0.9 * kalk), bas_dy=45 * (1 - kalk),
                   eller={"sol": (-150, 300), "sag": (150, 300)})
    oturan_taklit(c, t, 540, 2230, 1.75, st)
    c.restore()
    B.lamba(c, 930, 1500, 1.0, t)
    kulube_isik(c, 760, 1150, 1.0, 900, 0.88)
    ga = ramp(t, C["goz"], C["goz"] + 0.08) * (1 - ramp(t, C["goz"] + 0.3, C["goz"] + 0.5))
    if ga > 0:
        ey = 2230 - (250 + 240 + 165) * 1.75 * z + (1000 - 1000 * z)
        O.parlayan_goz(c, 540, ey, 1.6, ga)


def set_kapi(c, t, u):
    """Kapıda gerçek Cemil: nefes nefese, arkasında mezarlık; nefesi buhar yapıyor."""
    B.kulube_ic(c, t)
    x0, y0, w, h = 190, 330, 700, 1500
    B3.gece_disari(c, x0, y0, w, h, t, (720, 520))
    x, y, s = 540, 1150, 1.95
    st = st_cemil(t, "panik", bak=(0.3, 0.1), eller={"sol": (-200, 60), "sag": (200, 60)}, el_sol="acik", el_sag="acik",
                  bob=6 * math.sin(t * 9))
    c.save(); c.rectangle(x0, y0, w, h); c.clip()
    kisi(c, x, y, s, "cemil", st, t)
    O.nefes(c, x, y - 86 * s, t, s, 0.95, 0.5)
    c.restore()
    B3.kapi_cerceve(c, x0, y0, w, h)
    kulube_isik(c, 540, 900, 1.0, 1000, 0.8)


def set_oturan(c, t, u, yakin=False, yakin2=False):
    """Sandalyedeki taklit konuşur: sıcak, fazla sakin. Yakın çekimde hafif sırıtır."""
    B.kulube_ic(c, t)
    if yakin2:
        s, y = 2.5, 2900
    elif yakin:
        s, y = 2.1, 2560
    else:
        s, y = 1.25, 1870
    z = 1 + 0.06 * ease(u / 3)
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    p = 0.0
    aci = 0.0
    if yakin2:
        p = 0.35 * ease(ramp(t, C["hatirla"] + 0.2, C["hatirla"] + 0.8))
        aci = -12 * ease(ramp(t, C["hatirla"], C["hatirla"] + 0.8))
    elif yakin:
        p = 0.12
    st = st_taklit(t, p, 0.0, aci, "sakin", bak=(0, 0), eller={"sol": (-150, 300), "sag": (150, 300)})
    oturan_taklit(c, t, 540, y, s, st)
    c.restore()
    if not (yakin or yakin2):
        B.lamba(c, 900, 1500, 1.0, t)
    kulube_isik(c, 820, 1150, 1.0, 950, 0.86)


def set_cemil_yakin(c, t, u):
    B.kulube_ic(c, t)
    x, y, s = 540, 1650, 2.7
    st = st_cemil(t, "kizgin", bak=(0.4, 0))
    kisi(c, x, y + 30 * math.exp(-u / 0.12), s, "cemil", st, t)
    O.nefes(c, x, y - 86 * s, t, s, 0.85, 0.8)
    kulube_isik(c, 760, 1100, 1.0, 900, 0.84)


def set_ani(c, t, u):
    """Sepya anı: evin kapısında anne, endişeli. (kare() bunu sepya + film çiziği yapar)"""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.35, 0.3, 0.25); c.fill()
    for j in range(12):  # ev duvarı
        c.move_to(j * 95, 0); c.line_to(j * 95, H); c.set_source_rgba(0, 0, 0, 0.2); c.set_line_width(5); c.stroke()
    c.rectangle(250, 400, 580, 1400); c.set_source_rgb(0.85, 0.75, 0.55); c.fill()  # açık kapı, içerisi aydınlık
    c.rectangle(250, 400, 580, 1400); kont(c, 22, (0.25, 0.17, 0.1))
    z = 1 + 0.08 * ease(u / 4)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    st = dict(ifade="uzgun", bak=(0, 0.1), kirp=(t % 2.2) < 0.08, agiz=agiz(t, "T05") * 0.7,
              eller={"sol": (-90, 250), "sag": (90, 250)})
    kisi(c, 540, 1220, 1.6, "anne", st, t)
    c.restore()
    O.karanlik(c, isiklar=[(540, 900, 800, 0.9)], taban=0.6, renk=(0.05, 0.03, 0.01))


def defter_sayfa_sol():
    r = (0.15, 0.08, 0.05, 0.9)
    return [("KURALLAR", -360, -210, 44, (0.15, 0.08, 0.05, 1), True),
            ("1. Zil çalarsa gitme.", -380, -130, 30, r, False),
            ("2. Adın seslenirse", -380, -80, 30, r, False),
            ("    arkana dönme.", -380, -40, 30, r, False),
            ("3. Fener sönerse 40 adım.", -380, 10, 30, r, False),
            ("4. Kulübede yalnız", -380, 60, 30, r, False),
            ("    değilsin.", -380, 100, 30, r, False),
            ("— Hayri", -230, 220, 34, r, False)]


def set_defter(c, t, u):
    """Hayri'nin defteri: son sayfada kendiliğinden yazılan KURAL 5."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(*hx("#3a2718")[:3]); c.fill()
    for j in range(9):
        c.move_to(0, j * 230 + 40); c.line_to(W, j * 230 + 40); c.set_source_rgba(0, 0, 0, 0.4); c.set_line_width(5); c.stroke()
    z = 1.0 + 0.1 * ease(u / 2.3)
    c.save(); c.translate(540, 1050); c.scale(z, z); c.translate(-540, -1050)
    sat = defter_sayfa_sol()
    B.defter_sayfa(c, 540, 1050, 1.15, sat)
    # sağ sayfa: kırmızı mürekkep kendiliğinden akıyor
    satir = [("KURAL 5:", 64), ("Lamba gölgeyi", 44), ("yalan", 44), ("söyletmez.", 44)]
    c.save(); c.translate(540, 1050); c.rotate(-0.04); c.scale(1.15, 1.15)
    d0 = C["defter"][0]
    for i, (s_, fs) in enumerate(satir):
        p = ramp(t, d0 + 0.15 + i * 0.42, d0 + 0.55 + i * 0.42)
        if p <= 0:
            continue
        c.select_font_face("DejaVu Serif", 1, 1); c.set_font_size(fs)
        e = c.text_extents(s_)
        yy = -170 + i * 95 + (20 if i else 0)
        c.save(); c.rectangle(30, yy - 70, (e.x_advance + 20) * p, 100); c.clip()
        c.move_to(40, yy); c.text_path(s_); c.set_source_rgba(0.6, 0.04, 0.03, 0.95); c.fill()
        c.restore()
        if p < 1:
            kx = 40 + e.x_advance * p
            elips(c, kx, yy - 10, 6, 6); c.set_source_rgba(0.6, 0.04, 0.03, 0.9); c.fill()
        else:
            ln = 40 * ramp(t, d0 + 0.6 + i * 0.42, d0 + 2.0 + i * 0.42)
            c.move_to(48, yy + 6); c.line_to(48, yy + 6 + ln); c.set_source_rgba(0.5, 0.03, 0.02, 0.8); c.set_line_width(4); c.stroke()
    c.restore()
    c.restore()
    B.lamba(c, 900, 420, 1.0, t)
    O.karanlik(c, isiklar=[(760, 760, 1050, 0.97)], taban=0.85, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 900, 460, 620, (1, 0.75, 0.4), 0.3)


def set_golge(c, t, u):
    """Duvar: lamba iki gölge düşürür. Sandalyenin gölgesi sallanır, oturanınki kıpırdamaz; boynuzlu.
    Sonra gölge, gövdeden önce başını Cemil'e çevirir."""
    B.kulube_ic(c, t)
    sal = sallanma(t)
    don = ease(ramp(t, C["don"], C["don"] + 0.55))

    def cemil_golge():
        c.save(); c.translate(250, 1980); c.scale(1.0, 1.0)
        st = st_cemil(t, "endise", eller={"sol": (-128, 380), "sag": (128, 380)})
        kisi(c, 0, -900, 1.35, "cemil", st, t)
        c.restore()

    GX, GY, GS = 740, 1840, 1.2
    piv = (GX, GY - (250 + 240) * GS)
    bas = (GX, piv[1] - 165 * GS)

    def taklit_golge():
        B5.sandalye(c, GX, GY, GS * 1.04, sal)  # sandalyenin gölgesi sallanır
        st = st_taklit(t, 0, 0, 0, "bos", bas_aci=-38 * don, eller={"sol": (-150, 300), "sag": (150, 300)})
        B5.oturan(c, t, GX, GY, GS, 0.0, st)  # oturanın gölgesi SABİT
        c.save(); c.translate(*piv); c.rotate(math.radians(-38 * don)); c.translate(-piv[0], -piv[1])
        for sx in (-1, 1):  # boynuzlar
            bx, by = bas[0] + sx * 70 * GS, bas[1] - 120 * GS
            c.move_to(bx - sx * 30, by + 30)
            c.curve_to(bx + sx * 40, by - 70, bx + sx * 110, by - 110, bx + sx * 140, by - 250)
            c.curve_to(bx + sx * 60, by - 140, bx + sx * 30, by - 60, bx + sx * 24, by + 30); c.close_path()
            c.set_source_rgb(0, 0, 0); c.fill()
        c.restore()
        for sx in (-1, 1):  # dizlere sarkan uzun parmaklar
            for k in range(4):
                x0 = GX + sx * (150 + k * 16) * GS; y0 = GY - 330 * GS
                c.move_to(x0, y0); c.curve_to(x0 + sx * 10, y0 + 80, x0 + sx * 30, y0 + 140, x0 + sx * 24, y0 + 200 + k * 12)
                c.set_source_rgb(0, 0, 0); c.set_line_width(11); c.set_line_cap(1); c.stroke()

    z = 1 + 0.05 * ease(u / 3)
    c.save(); c.translate(540, 1000); c.scale(z, z); c.translate(-540, -1000)
    # gölgeler duvara: lamba alttan vurduğu için büyük ve yukarı uzamış
    c.save(); c.translate(540, 1900); c.scale(0.8, 0.86); c.translate(-540, -1900)
    golge(c, cemil_golge, 0.82)
    golge(c, taklit_golge, 0.9)
    c.restore()
    c.restore()
    # ön planda lamba
    B.lamba(c, 540, 1760, 1.0, t)
    O.karanlik(c, isiklar=[(540, 1300, 1500, 0.97)], taban=0.8, renk=(0.03, 0.015, 0.0))
    O.isik_parla(c, 540, 1760, 900, (1, 0.72, 0.38), 0.36)
    # gölgenin gözleri dönünce yanar
    if don > 0.6:
        z_ = (1 + 0.05 * ease(u / 3)) * 0.8
        gx = 540 + (bas[0] - 540) * z_ - 40; gy = 1900 + (bas[1] - 1900) * 0.86 * (1 + 0.05 * ease(u / 3))
        O.parlayan_goz(c, gx, gy, 1.2, (don - 0.6) / 0.4, (1, 0.3, 0.2))


def set_son_yakin(c, t, u):
    """'Lambayı söndür': kararmış gözler, sırıtış; alev ona doğru eğilip küçülür."""
    B.kulube_ic(c, t)
    t0 = C["T06"][0]
    kara = ramp(t, t0 - 0.2, t0 + 0.4)
    p = 0.3 + 0.6 * ease(ramp(t, t0 + 0.6, t0 + 1.8))
    z = 1 + 0.1 * ease(u / 2.5)
    c.save(); c.translate(540, 900); c.scale(z, z); c.translate(-540, -900)
    st = st_taklit(t, p, kara, -18 * ease(ramp(t, t0, t0 + 1.5)), "bos", bak=(0.6, 0),
                   eller={"sol": (-150, 300), "sag": (150, 300)})
    oturan_taklit(c, t, 500, 2700, 2.4, st)
    c.restore()
    can = 1 - 0.65 * ramp(t, t0, t0 + C["T06"][1])
    lamba_buyuk(c, 900, 1500, 1.3, t, can, egim=-1.2 * (1 - can))
    kulube_isik(c, 900, 1500, can, 1000, 0.88)


def set_lamba(c, t, u):
    """Cemil lambayı kaldırır: ışık patlar, taklit bozulur; sonra cam çatlar, alev ölür."""
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.05, 0.03, 0.02); c.fill()
    for j in range(14):
        c.move_to(j * 80, 0); c.line_to(j * 80, H); c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(4); c.stroke()
    kalk = ease(ramp(u, 0, 0.35))
    cat = ramp(t, C["catla"], C["catla"] + 0.12)
    son = C["karanlik"]
    can = 1.0 if t < C["catla"] else max(0.0, 0.7 - 0.7 * ramp(t, C["catla"] + 0.2, son - 0.1))
    can *= 1 if t < C["catla"] else (0.7 + 0.3 * math.sin(t * 37))
    # arkada taklitin bozulan silueti
    if t < C["catla"]:
        a = 1 - ramp(u, 0.2, 1.1)
        r = np.random.default_rng(int(t * 30))
        for k in range(10):
            yy = 500 + k * 90
            c.rectangle(380 + r.uniform(-80, 80) * (1 - a), yy, 320, 80)
            c.set_source_rgba(0, 0, 0, 0.7 * a); c.fill()
    x, y = 540, 1300 - 350 * kalk
    # kol ve el
    c.move_to(540, 2000); c.curve_to(560, 1700, 540, y + 400, x, y + 150)
    c.set_source_rgb(*hx("#4a5a3c")[:3]); c.set_line_width(110); c.set_line_cap(1); c.stroke()
    lamba_buyuk(c, x, y, 2.6, t, can * (1 + 0.4 * (1 - ramp(u, 0, 0.6))), catlak=cat)
    elips(c, x, y - 560, 60, 40); dol(c, hx(M.KARAKTER["cemil"]["ten"]), 4)  # sapı tutan el
    flash = 1 - ramp(u, 0.05, 0.6)
    O.karanlik(c, isiklar=[(x, y, 500 + 1400 * can, 0.98 * max(can, 0.1))], taban=0.93, renk=(0.02, 0.01, 0.0))
    O.isik_parla(c, x, y, 800, (1, 0.8, 0.45), 0.25 * can + 0.6 * flash)
    if flash > 0:
        c.rectangle(0, 0, W, H); c.set_source_rgba(1, 0.92, 0.75, 0.55 * flash); c.fill()


def set_siyah(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0, 0, 0); c.fill()
    # karanlıkta tek bir gıcırtı: sandalye durur
    a = ramp(u, 0.3, 0.5) * (1 - ramp(u, 0.7, 0.9))
    if a > 0:
        O.parlayan_goz(c, 540, 900, 1.2, a, (1, 0.3, 0.2))


def set_kart(c, t, u):
    c.rectangle(0, 0, W, H); c.set_source_rgb(0.01, 0.01, 0.02); c.fill()
    lamba_buyuk(c, 540, 380, 0.9, t, 0.0, catlak=1.0)
    a = ramp(u, 0.0, 0.3)
    M.altyazi(c, "KURAL 5: Lamba gölgeyi yalan söyletmez.", 640, "#ffd23f", a=a, boyut=40)
    sc = 0.7 + 0.3 * ease(ramp(u, 0.3, 0.65))
    c.save(); c.translate(540, 850); c.scale(sc, sc)
    B._buyuk(c, "HAYRİ'NİN LAMBASINDA", 0, -70, 64, (1, 1, 1, ramp(u, 0.3, 0.5)))
    B._buyuk(c, "1 GECELİK YAĞ KALDI.", 0, 50, 74, (0.9, 0.08, 0.06, ramp(u, 0.3, 0.5)))
    c.restore()
    a = ramp(u, 0.9, 1.3)
    if a > 0:
        M.altyazi(c, "Kural 6 ne olmalı?", 1110, "#ffffff", a=a, boyut=58)
        M.altyazi(c, "Yorumlara yaz. En iyisi diziye girer.", 1190, "#ffd23f", a=a, boyut=40)
    a = ramp(u, 1.5, 1.9)
    if a > 0:
        M.altyazi(c, "7. GECE YAKINDA", 1390, "#ff4a3a", a=a, boyut=56)
        M.altyazi(c, "Mezarlık bekçisi. Kurallara uymazsa sabahı göremez.", 1500, "#bbbbbb", a=a * 0.9, boyut=36)
    c.save(); c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(40)
    e = c.text_extents(O.FILIGRAN); c.move_to(540 - e.x_advance / 2, 1730)
    c.set_source_rgba(1, 1, 1, 0.85); c.show_text(O.FILIGRAN); c.restore()


SET = {"kanca": set_kanca, "kapi": set_kapi, "oturan": set_oturan,
       "oturan_yakin": lambda c, t, u: set_oturan(c, t, u, yakin=True),
       "oturan_yakin2": lambda c, t, u: set_oturan(c, t, u, yakin2=True),
       "cemil_yakin": set_cemil_yakin, "ani": set_ani, "defter": set_defter, "golge": set_golge,
       "son_yakin": set_son_yakin, "lamba": set_lamba, "siyah": set_siyah, "kart": set_kart}


# ================================================================ HUD / yazılar
def saat(t):
    if t < C["defter"][0]:
        return "03:34"
    if t < C["kaldir"]:
        return "03:35"
    return "03:36"


def hud(c, t):
    m = saat(t)
    c.save()
    yuv(c, 380, 150, 320, 150, 22); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.select_font_face("DejaVu Sans Mono", 0, 1); c.set_font_size(76)
    goster = m if (int(t * 2) % 2 == 0) else m.replace(":", " ")
    e = c.text_extents(m)
    c.move_to(540 - e.x_advance / 2, 232); c.set_source_rgba(0.95, 0.95, 1, 0.95); c.show_text(goster)
    c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(34)
    e = c.text_extents("GECE 6")
    c.move_to(540 - e.x_advance / 2, 285); c.set_source_rgba(1, 0.2, 0.15, 0.95); c.show_text("GECE 6")
    c.restore()


RENK = {"T04": "#ffb0a0", "T05": "#ffb0a0", "T06": "#ff4a3a", "H15": "#ffd23f"}


def altyazilar(c, t):
    ak = [k for k in LINES if aktif(t, k, 0.1)]
    if ak:
        k = max(ak, key=lambda q: C[q][0])
        M.altyazi(c, parca(min(t, C[k][0] + C[k][1] - 0.01), k), 1500, RENK.get(k, "#ffffff"),
                  italik=k[0] in "TH", boyut=56)


def sepya(s, t):
    s.flush()
    a = M.surf_np(s)
    f = a[:, :, :3].astype(np.float32)
    lum = f[:, :, 0] * 0.114 + f[:, :, 1] * 0.587 + f[:, :, 2] * 0.299
    out = np.stack([lum * 0.62, lum * 0.86, lum * 1.05], axis=2)  # BGR: sıcak sepya
    r = np.random.default_rng(int(t * 24))
    out *= r.uniform(0.9, 1.05)
    a[:, :, :3] = np.clip(out, 0, 255).astype(np.uint8)
    s.mark_dirty()
    c = cairo.Context(s)
    for _ in range(3):  # film çizikleri
        x = r.uniform(0, W)
        c.move_to(x, 0); c.line_to(x + r.uniform(-8, 8), H); c.set_source_rgba(1, 1, 0.9, r.uniform(0.1, 0.3))
        c.set_line_width(r.uniform(1, 3)); c.stroke()
    for _ in range(25):
        elips(c, r.uniform(0, W), r.uniform(0, H), r.uniform(1, 4), r.uniform(1, 4))
        c.set_source_rgba(0.1, 0.08, 0.05, 0.6); c.fill()


def kare(t):
    s = M.yuzey(); c = cairo.Context(s)
    t0, cek = aktif_cekim(t)
    u = t - t0
    dx, dy = 4 * math.sin(t * 1.3), 3 * math.sin(t * 1.7 + 1)
    if cek in ("kapi", "son_yakin", "lamba", "golge"):
        r = np.random.default_rng(int(t * 30)).uniform(-3, 3, 2); dx += r[0]; dy += r[1]
    for t_, g in ((0.0, 16), (C["goz"], 14), (C["kaldir"], 34), (C["catla"], 22), (C["don"], 18)):
        a, b = B.sars(t, t_, g, 0.3); dx += a; dy += b
    egim = {"son_yakin": -0.03, "golge": 0.02, "kapi": 0.02}.get(cek, 0.0)
    pz = 0.045 * math.exp(-u / 0.12) if (t0 > 0 and cek not in ("siyah", "kart")) else 0.0
    zz = 1.03 + abs(egim) * 0.9 + pz
    c.save(); c.translate(dx, dy)
    c.translate(540, 960); c.rotate(egim); c.scale(zz, zz); c.translate(-540, -960)
    SET[cek](c, t, u)
    c.restore()
    if cek == "ani":
        sepya(s, t)
    elif cek not in ("kart", "siyah", "lamba"):
        B.renk_ayar(s, 0.25)
    if cek != "kart":
        O.vinyet(c, 0.7)
        O.gren(c, t, 0.05)
        if cek != "siyah":
            hud(c, t)
            altyazilar(c, t)
        M.filigran(c, O.FILIGRAN)
    # kanca yazısı
    if t < 3.0:
        pul = 1 + 0.06 * math.exp(-t / 0.12) + 0.05 * math.exp(-max(0, t - C["goz"]) / 0.1) * (t >= C["goz"])
        a = 1 - ramp(t, 2.7, 3.0)
        c.save(); c.translate(540, 470); c.scale(pul, pul)
        B._buyuk(c, "KULÜBEMDE BENİ", 0, -60, 78, (1, 1, 1, a))
        B._buyuk(c, "BEN BEKLİYORDUM.", 0, 50, 84, (0.92, 0.06, 0.05, a))
        c.restore()
    gl = 0.0
    for t_, d, g in ((0.0, 0.1, 0.5), (C["goz"], 0.12, 0.5), (C["hatirla"], 0.15, 0.6), (C["don"] + 0.4, 0.2, 0.5),
                     (C["kaldir"] + 0.1, 0.5, 0.8), (C["catla"], 0.12, 0.6)):
        if t_ <= t < t_ + d:
            gl = max(gl, g * (1 - (t - t_) / d * 0.6))
    if gl > 0:
        B.glitch(s, t, gl)
    return s


# ================================================================ ses
def gerilim_muzik(d):
    """Nabız gibi bas ostinato + yarım ton aralıklı yaylı küme + yükselen tiz; sona doğru hızlanır."""
    n = int(d * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    tepe = C["kaldir"]
    # bas nabız
    tt = 0.0
    while tt < min(d, C["karanlik"]) - 0.2:
        hiz = 0.62 - 0.32 * min(1, tt / tepe)
        k = S.lp(S.kick(0.35), 140)
        i = int(tt * SR); j = min(n, i + len(k))
        out[i:j] += k[:j - i] * (0.7 + 0.5 * min(1, tt / tepe))
        tt += hiz
    # yaylı küme (A2, Bb2, E3) tremolo
    yay = np.zeros(n)
    for f in (110, 116.5, 164.8, 174.6):
        ph = np.cumsum(f * (1 + 0.002 * np.sin(2 * np.pi * 0.3 * t))) / SR
        yay += 2 * (ph % 1) - 1
    yay = S.lp(yay, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 7.5 * t))
    zarf_ = np.clip(t / 2.0, 0, 1) * (0.35 + 0.65 * np.clip(t / tepe, 0, 1))
    zarf_ *= np.where(t > C["karanlik"], np.exp(-(t - C["karanlik"]) / 0.15), 1.0)
    out += yay * zarf_ * 0.12
    # yükselen tiz (gölgeden lambaya)
    a, b = CEKD["golge"], tepe
    m_ = (t >= a) & (t < b)
    f = 900 + 1400 * np.clip((t - a) / (b - a), 0, 1)
    tiz = np.sin(2 * np.pi * np.cumsum(f) / SR) * m_ * np.clip((t - a) / (b - a), 0, 1) ** 2 * 0.05
    return out + tiz


def kalem_cizik(d):
    n = int(d * SR); t = np.arange(n) / SR
    r = np.random.default_rng(31)
    am = (np.sin(2 * np.pi * 4.2 * t) > -0.3) * 1.0
    return S.bp(r.standard_normal(n), 2000, 7000) * am * 0.35 * np.clip((d - t) / 0.1, 0, 1)


def cam_catlak():
    n = int(0.8 * SR); t = np.arange(n) / SR
    r = np.random.default_rng(5)
    cit = S.bp(r.standard_normal(n), 2500, 9000) * np.exp(-t / 0.05)
    tin = sum(np.sin(2 * np.pi * f * t) for f in (2300, 3410, 4870)) * np.exp(-t / 0.3) * 0.12
    kirik = (r.random(n) > 0.995) * r.uniform(0.3, 1, n) * np.exp(-t / 0.2)
    return cit * 1.2 + tin + S.bp(kirik, 3000, 9000) * 2


def alev_kukre(d):
    n = int(d * SR); t = np.arange(n) / SR
    r = np.random.default_rng(8)
    return S.lp(r.standard_normal(n), 300) * np.sin(np.pi * t / d) * 1.2 + S.bp(r.standard_normal(n), 800, 2500) * np.exp(-t / 0.1) * 0.6


def miks(yol):
    m = S.Miks(TOPLAM)
    m.put(m.muz, B.drone(TOPLAM - 0.2, 46, 1.0), 0.0, 0.9)
    m.put(m.muz, gerilim_muzik(TOPLAM), 0.0, 1.0)
    m.put(m.sfx, S.lp(B.ruzgar(TOPLAM), 900), 0.0, 0.4)
    # kanca: sert vuruş + gıcırtı + göz anı
    m.put(m.sfx, B.vurgu(2.2, 1.2), 0.0, 1.1)
    m.put(m.sfx, B5.gicirti(1.2), 0.05, 0.9, 0.1)
    m.put(m.sfx, B.vurgu(1.6, 0.9), C["goz"], 0.9)
    m.put(m.sfx, B3.hirilti(1.0), C["goz"], 0.35)
    # sandalye sürekli gıcırdar (golge'de gıcırtı devam eder ama gövde kıpırdamaz)
    tt = 3.0
    while tt < C["karanlik"]:
        if not (CEKD["ani"] - 0.2 < tt < C["hatirla"]) and not (C["defter"][0] - 0.2 < tt < CEKD["golge"]):
            m.put(m.sfx, B5.gicirti(1.0), tt, 0.35, -0.2)
        tt += 2.73
    for t0, cek in CEK[1:]:
        if cek not in ("kart", "siyah", "oturan_yakin", "oturan_yakin2"):
            m.put(m.sfx, S.whoosh(0.28), max(0, t0 - 0.12), 0.4)
    m.put(m.sfx, B3.nefes_ses(C["C21"][1] + 1.0), CEKD["kapi"], 0.8)
    m.put(m.sfx, B3.kalp_hiz(90, 150, C["kaldir"] - C["C22"][0]), C["C22"][0], 0.75)
    # anı: film projektörü tıkırtısı
    a0, a1 = CEKD["ani"], C["hatirla"]
    m.put(m.sfx, S.bp(np.random.default_rng(1).standard_normal(int((a1 - a0) * SR)), 1500, 6000) * 0.05
          * (np.sin(2 * np.pi * 24 * np.arange(int((a1 - a0) * SR)) / SR) > 0.7), a0, 1.0)
    m.put(m.sfx, B.vurgu(1.4, 0.7), C["hatirla"], 0.8)
    m.put(m.sfx, kalem_cizik(1.8), C["defter"][0] + 0.15, 0.9, 0.15)
    m.put(m.sfx, B.vurgu(1.8, 0.8), CEKD["golge"], 0.7)
    m.put(m.sfx, B.vurgu(1.6, 1.0), C["don"] + 0.4, 0.9)
    m.put(m.sfx, B3.hirilti(1.3), C["don"] + 0.3, 0.5)
    m.put(m.sfx, B3.yukselen(C["kaldir"] - C["T06"][0] + 0.2), C["T06"][0] - 0.2, 0.6)
    # lamba kaldırılır: alev gürler, ışık patlaması
    m.put(m.sfx, alev_kukre(1.2), C["kaldir"], 1.3)
    m.put(m.sfx, B.vurgu(2.2, 1.3), C["kaldir"], 1.1)
    sc = B2.bolum_sfx("SFX01")
    m.put(m.sfx, S.lp(sc[:int(1.2 * SR)], 4000), C["kaldir"] + 0.05, 0.6)
    m.put(m.sfx, cam_catlak(), C["catla"], 1.3)
    m.put(m.sfx, B5.alev_puf(), C["karanlik"] - 0.05, 1.3)
    m.put(m.sfx, B5.gicirti(0.6), C["karanlik"] + 0.15, 0.7)
    m.put(m.sfx, B.vurgu(2.2, 0.6), KART, 0.6)
    B3.sessiz(m, C["karanlik"], KART - 0.05, 0.0, 0.3)
    B3.sessiz(m, C["T06"][0] - 0.15, C["T06"][0] + 0.3, 0.3, 0.3)
    for k in LINES:
        m.ses(vox(k), C[k][0], 1.0)
    x = vox("T06")
    kalin = S.lp(np.interp(np.arange(0, len(x), 0.7), np.arange(len(x)), x), 2200)
    m.ses(kalin[:len(x)], C["T06"][0], 0.4)
    m.yaz(yol)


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
        M.render(kare, TOPLAM, os.path.join(HERE, "render", "GECE_BEKCISI_B6.mp4"), os.path.join(HERE, "render", "audio.wav"))
        for f in ("_liste.txt", "_video.mp4"):
            p = os.path.join(HERE, "render", f)
            if os.path.exists(p):
                os.remove(p)
        print("hazır")
