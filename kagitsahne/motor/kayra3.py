"""Kayra v3: gerçekçi orantılı (6,5 baş boy), iskeletli kukla. 3/4 sola bakış.

Kök = leğen (0,0); ölçek 1.0'da boy ~1100 px (baş ~170 px).
Poz = eklem açıları (derece; 0 = aşağı, + = öne/sola).
kayra3_parcalar(...) -> [(ad, katman, gölge, hacim_R)] arkadan öne.
Hazır pozlar POZ3; ara pozlar karis(); hareket döngüleri kosu(faz), yuru(faz).
"""
import math

import kagit as K
from kagit import egri, kavisli, boru, doldur, cizgi, daire, elips
import kayra as K2

SKIN = (226, 178, 142)
SKIN_D = (192, 138, 106)
SKIN_L = (242, 204, 172)
LIP = (178, 104, 96)
HAIR = (30, 22, 22)
HAIR_L = (78, 60, 56)
TUNIC = (176, 158, 124)
TUNIC_D = (138, 118, 88)
PANTS = (84, 64, 52)
PANTS_D = (62, 46, 38)
BOOT = (70, 50, 36)
BOOT_D = (48, 34, 26)
BELT = (82, 54, 36)
BRASS = (190, 150, 70)
BANDAGE = (232, 222, 200)
IRIS = (84, 56, 38)
OUT = (40, 28, 26)

# uzunluklar
GOVDE, BOYUN, BAS_Y = 300, 40, 86
BAS_OLCEK = 1.14
UST_KOL, ON_KOL = 182, 162
UYLUK, BALDIR = 262, 252

TEMEL = dict(dx=0, dy=0, govde=0, boyun=0, bas=0,
             f_omuz=6, f_dirsek=10, b_omuz=-6, b_dirsek=8,
             f_kalca=4, f_diz=3, f_ayak=0, b_kalca=-5, b_diz=2, b_ayak=0,
             el_f="gevsek", el_b="gevsek", kilic=None)

POZ3 = {
    "dur": dict(),
    "dinlen": dict(f_omuz=4, f_dirsek=6, b_omuz=-4, b_dirsek=4, govde=1),
    "sok": dict(govde=-6, boyun=-4, f_omuz=48, f_dirsek=105, b_omuz=-14, b_dirsek=14, f_kalca=-4, b_kalca=-12,
                f_diz=6, b_diz=8, el_f="acik_yukari", dy=6),
    "korku": dict(govde=8, boyun=6, bas=4, f_omuz=34, f_dirsek=118, b_omuz=20, b_dirsek=96, f_kalca=10,
                  f_diz=22, b_kalca=-10, b_diz=20, el_f="yumruk", el_b="yumruk", dy=26),
    # kılıç: iki elle kavranır (iki_el=1 -> arka kol IK ile kabzaya uzanır). kilic = önkola göre bıçak açısı.
    "kilic_hazir": dict(govde=6, boyun=-2, f_omuz=28, f_dirsek=34, b_omuz=10, b_dirsek=40, f_kalca=22, f_diz=26,
                        b_kalca=-24, b_diz=14, el_f="yumruk", el_b="yumruk", kilic=78, iki_el=1, dy=24),
    "kilic_kaldir": dict(govde=-6, boyun=-4, bas=-6, f_omuz=158, f_dirsek=26, b_omuz=120, b_dirsek=40, f_kalca=16,
                         f_diz=20, b_kalca=-22, b_diz=10, el_f="yumruk", el_b="yumruk", kilic=40, iki_el=1, dy=14),
    "kilic": dict(govde=20, boyun=-8, bas=-6, f_omuz=44, f_dirsek=6, b_omuz=30, b_dirsek=20, f_kalca=36, f_diz=44,
                  b_kalca=-36, b_diz=8, el_f="yumruk", el_b="yumruk", kilic=12, iki_el=1, dy=48),
    "kilic_bak": dict(govde=2, boyun=-2, bas=-8, f_omuz=48, f_dirsek=74, b_omuz=-6, b_dirsek=14, f_kalca=14,
                      f_diz=16, b_kalca=-16, b_diz=10, el_f="yumruk", el_b="gevsek", kilic=52, iki_el=0, dy=18),
    # darbe / düşme / kalkma (B4)
    "savrul": dict(govde=-30, boyun=-14, bas=-12, f_omuz=80, f_dirsek=40, b_omuz=-60, b_dirsek=30, f_kalca=46,
                   f_diz=36, b_kalca=14, b_diz=70, el_f="acik_yukari", dy=-10),
    "diz": dict(govde=14, boyun=6, bas=6, f_omuz=36, f_dirsek=40, b_omuz=-10, b_dirsek=60, f_kalca=78,
                f_diz=84, b_kalca=-6, b_diz=88, b_ayak=40, el_f="yumruk", dy=250),
    "diz_kilic": dict(govde=20, boyun=4, bas=0, f_omuz=46, f_dirsek=20, b_omuz=-14, b_dirsek=40, f_kalca=78,
                      f_diz=84, b_kalca=-6, b_diz=88, b_ayak=40, el_f="yumruk", kilic=-58, dy=250),  # kılıca dayanır
    "egil": dict(govde=34, boyun=10, bas=10, f_omuz=30, f_dirsek=20, b_omuz=10, b_dirsek=30, f_kalca=40,
                 f_diz=70, b_kalca=-6, b_diz=60, dy=90),
}


def poz(ad=None, **ek):
    p = dict(TEMEL)
    if ad:
        p.update(POZ3[ad])
    p.update(ek)
    return p


def karis(a, b, f):
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, (int, float)) and isinstance(a.get(k), (int, float)):
            out[k] = a[k] + (v - a[k]) * f
        elif v is not None and a.get(k) is None and isinstance(v, (int, float)):
            out[k] = v * f
        else:
            out[k] = v if f >= 0.5 else a.get(k)
    return out


def kosu(faz, hiz=1.0):
    """faz 0..1 tek adım çifti. Gerçek koşu: öne eğik gövde, dizler yüksek, kollar karşıt."""
    w = 2 * math.pi * faz
    s, c = math.sin(w), math.cos(w)
    p = poz(None, govde=14 * hiz, boyun=-8, bas=-4,
            f_kalca=38 * s * hiz + 8, f_diz=12 + 72 * max(0, -math.sin(w - 0.9)) * hiz + 18 * max(0, s),
            b_kalca=-38 * s * hiz + 8, b_diz=12 + 72 * max(0, math.sin(w - 0.9)) * hiz + 18 * max(0, -s),
            f_ayak=-18 * max(0, -s), b_ayak=-18 * max(0, s),
            f_omuz=-46 * s * hiz + 6, f_dirsek=82, b_omuz=46 * s * hiz + 6, b_dirsek=82,
            el_f="yumruk", el_b="yumruk",
            dy=-26 * abs(math.sin(w)) * hiz + 18)
    return p


def yuru(faz):
    w = 2 * math.pi * faz
    s = math.sin(w)
    return poz(None, govde=3, f_kalca=22 * s + 2, f_diz=6 + 30 * max(0, -math.sin(w - 0.6)),
               b_kalca=-22 * s + 2, b_diz=6 + 30 * max(0, math.sin(w - 0.6)),
               f_omuz=-18 * s + 4, f_dirsek=16, b_omuz=18 * s + 4, b_dirsek=16, dy=-8 * abs(math.sin(w)) + 4)


# ------------------------------------------------------------ kinematik
def _yon(a):
    r = math.radians(a)
    return (-math.sin(r), math.cos(r))


def _ekle(p, v, L):
    return (p[0] + v[0] * L, p[1] + v[1] * L)


def iskelet(P):
    j = {}
    j["kok"] = (P["dx"], P["dy"])
    g = P["govde"]
    yukari = (-math.sin(math.radians(g)), -math.cos(math.radians(g)))
    sag = (math.cos(math.radians(g)), -math.sin(math.radians(g)))   # arkaya (+x) doğru
    j["yukari"], j["sag"] = yukari, sag
    kok = j["kok"]
    j["gogus"] = _ekle(kok, yukari, GOVDE)

    def T(dx, dy):  # gövde yerel -> dünya (dy yukarı negatif)
        return (kok[0] + sag[0] * dx - yukari[0] * dy, kok[1] + sag[1] * dx - yukari[1] * dy)
    j["T"] = T
    j["omuz_f"] = T(-40, -GOVDE + 22)
    j["omuz_b"] = T(48, -GOVDE + 14)
    j["kalca_f"] = T(-30, 6)
    j["kalca_b"] = T(34, 0)
    bn = g + P["boyun"]
    j["boyun0"] = T(-6, -GOVDE + 2)
    j["boyun1"] = _ekle(j["boyun0"], (-math.sin(math.radians(bn)), -math.cos(math.radians(bn))), BOYUN)
    ba = bn + P["bas"]
    j["bas_aci"] = ba
    j["bas"] = _ekle(j["boyun1"], (-math.sin(math.radians(ba)), -math.cos(math.radians(ba))), BAS_Y)
    for t in "fb":
        a1 = P[f"{t}_omuz"] + g * 0.4
        j[f"dirsek_{t}"] = _ekle(j[f"omuz_{t}"], _yon(a1), UST_KOL)
        a2 = a1 + P[f"{t}_dirsek"]
        j[f"bilek_{t}"] = _ekle(j[f"dirsek_{t}"], _yon(a2), ON_KOL)
        j[f"kol_aci_{t}"] = (a1, a2)
        t1 = P[f"{t}_kalca"]
        j[f"diz_{t}"] = _ekle(j[f"kalca_{t}"], _yon(t1), UYLUK)
        t2 = t1 - P[f"{t}_diz"]
        j[f"topuk_{t}"] = _ekle(j[f"diz_{t}"], _yon(t2), BALDIR)
        j[f"bacak_aci_{t}"] = (t1, t2)
    w = float(P.get("iki_el") or 0) if P.get("kilic") is not None else 0.0
    if w > 0:
        a2f = j["kol_aci_f"][1]
        ka = a2f + P["kilic"]
        hedef = _ekle(_ekle(j["bilek_f"], _yon(a2f), 14), _yon(ka), -KABZA_EL)
        A1, A2 = _ik(j["omuz_b"], hedef)
        a1, a2 = j["kol_aci_b"]
        a1, a2 = a1 + _fark(a1, A1) * w, a2 + _fark(a2, A2) * w
        j["dirsek_b"] = _ekle(j["omuz_b"], _yon(a1), UST_KOL)
        j["bilek_b"] = _ekle(j["dirsek_b"], _yon(a2), ON_KOL)
        j["kol_aci_b"] = (a1, a2)
    return j


KABZA_EL = 62   # iki elli kavrayışta arka elin ön elden uzaklığı (kabza boyunca)


def _fark(a, b):
    return (b - a + 180) % 360 - 180


def _ik(o, h):
    """İki kemikli ters kinematik: omuzdan hedefe; dirsek aşağı/dışa kırılır. Açılar _yon sisteminde."""
    dx, dy = h[0] - o[0], h[1] - o[1]
    d = min(math.hypot(dx, dy), UST_KOL + ON_KOL - 1)
    d = max(d, abs(UST_KOL - ON_KOL) + 1)
    taban = math.degrees(math.atan2(-dx, dy))
    ic = math.degrees(math.acos((UST_KOL ** 2 + d ** 2 - ON_KOL ** 2) / (2 * UST_KOL * d)))
    en_iyi = None
    for sg in (1, -1):
        a1 = taban + sg * ic
        e = _ekle(o, _yon(a1), UST_KOL)
        a2 = math.degrees(math.atan2(-(o[0] + dx * 1 - e[0]), (o[1] + dy - e[1])))
        if en_iyi is None or e[1] > en_iyi[2][1] + 1e-6:
            en_iyi = (a1, a2, e)
    return en_iyi[0], en_iyi[1]


# ------------------------------------------------------------ çizim parçaları
def _orta(a, b, f=0.5, kay=(0, 0)):
    return (a[0] + (b[0] - a[0]) * f + kay[0], a[1] + (b[1] - a[1]) * f + kay[1])


def _bacak(c, j, P, t, uzak):
    k, d, tp = j[f"kalca_{t}"], j[f"diz_{t}"], j[f"topuk_{t}"]
    t1, t2 = j[f"bacak_aci_{t}"]
    renk = PANTS_D if uzak else PANTS
    # baldır kası arkada: orta noktayı arkaya (+x) it
    n2 = (math.cos(math.radians(t2)), math.sin(math.radians(t2)))
    egri(c, boru([d, _orta(d, tp, 0.35, (n2[0] * 8, n2[1] * 8)), tp], [60, 62, 42]))
    doldur(c, renk, OUT, 2.0)
    egri(c, boru([k, _orta(k, d, 0.45), d], [84, 78, 60]))
    doldur(c, renk, OUT, 2.0)
    daire(c, *d, 30)
    c.set_source_rgba(*K.rgb(renk))
    c.fill()
    # çizme: baldırın alt yarısı + ayak
    bot = _orta(d, tp, 0.45)
    egri(c, boru([bot, _orta(bot, tp, 0.5), tp], [58, 52, 46]))
    doldur(c, BOOT_D if uzak else BOOT, OUT, 2.0)
    for f in (0.2, 0.45, 0.7):  # sargı bağları
        p = _orta(bot, tp, f)
        v = _yon(t2)
        nx, ny = -v[1], v[0]
        cizgi(c, [(p[0] - nx * 26, p[1] - ny * 26 - 4), (p[0] + nx * 26, p[1] + ny * 26 + 6)], BOOT_D, 3, 0.9, False)
    c.save()
    c.translate(*tp)
    c.rotate(math.radians(-(t2 * 0.6) - P[f"{t}_ayak"]))
    egri(c, [(26, -22), (18, 16), (-30, 26), (-96, 24), (-104, 10), (-80, -6), (-30, -20)])
    doldur(c, BOOT_D if uzak else BOOT, OUT, 2.0)
    cizgi(c, [(-100, 22), (22, 18)], (30, 20, 14), 4, 0.9)
    c.restore()


def _kol(c, j, P, t, uzak, bandaj=False):
    o, d, b = j[f"omuz_{t}"], j[f"dirsek_{t}"], j[f"bilek_{t}"]
    a1, a2 = j[f"kol_aci_{t}"]
    ten = SKIN_D if uzak else SKIN
    egri(c, boru([d, _orta(d, b, 0.4), b], [44, 42, 32]))   # önkol
    doldur(c, ten, OUT, 1.8)
    if bandaj:
        c.save()
        egri(c, boru([d, _orta(d, b, 0.4), b], [44, 42, 32]))
        c.clip()
        v = _yon(a2)
        nx, ny = -v[1], v[0]
        for f in (0.3, 0.46, 0.62, 0.78, 0.92):
            p = _orta(d, b, f)
            q = [(p[0] - nx * 30 - v[0] * 6, p[1] - ny * 30 - v[1] * 6), (p[0] + nx * 30 + v[0] * 4, p[1] + ny * 30 + v[1] * 4),
                 (p[0] + nx * 30 + v[0] * 16, p[1] + ny * 30 + v[1] * 16), (p[0] - nx * 30 + v[0] * 6, p[1] - ny * 30 + v[1] * 6)]
            c.move_to(*q[0])
            for r in q[1:]:
                c.line_to(*r)
            c.close_path()
            doldur(c, BANDAGE, OUT, 1.0, 1.0, 0.45)
        c.restore()
    egri(c, boru([o, _orta(o, d, 0.45), d], [56, 50, 42]))  # üst kol
    doldur(c, ten, OUT, 1.8)
    daire(c, *d, 20)
    c.set_source_rgba(*K.rgb(ten))
    c.fill()
    # kısa yen (tunik)
    v = _yon(a1)
    nx, ny = -v[1], v[0]
    e = _orta(o, d, 0.55)
    yen = [(o[0] - v[0] * 30, o[1] - v[1] * 30), (o[0] + nx * 34 - v[0] * 8, o[1] + ny * 34 - v[1] * 8),
           (e[0] + nx * 33, e[1] + ny * 33),
           (e[0] + nx * 10 + v[0] * 10, e[1] + ny * 10 + v[1] * 10), (e[0] - nx * 8 + v[0] * 4, e[1] - ny * 8 + v[1] * 4),
           (e[0] - nx * 33 + v[0] * 12, e[1] - ny * 33 + v[1] * 12), (o[0] - nx * 34 - v[0] * 8, o[1] - ny * 34 - v[1] * 8)]
    kavisli(c, yen, [0.15, 0.06, 0.02, 0.02, 0.02, 0.06, 0.15])
    doldur(c, TUNIC_D if uzak else TUNIC, OUT, 1.8)
    if P.get("kilic") is not None and t == "f":
        ka = a2 + P["kilic"]
        k0, k1 = _ekle(b, _yon(a2), 14), _ekle(b, _yon(ka), 430)
        K2.kilic_ciz(c, k0, k1, kabza=110 if (P.get("iki_el") or 0) > 0.3 else 40)
        kan = P.get("kilic_kan") or 0
        if kan > 0:
            _kilic_kan(c, k0, k1, kan)
    c.save()
    c.translate(*b)
    c.rotate(math.radians(-a2))
    c.scale(0.74, 0.74)
    tip = P[f"el_{t}"]
    if tip == "acik_yukari":
        c.rotate(math.pi)
    K2._el(c, (0, 8), (0, 1), tip)
    c.restore()


def _kilic_kan(c, a, b, g):
    """Kesişten sonra bıçakta kan: uca doğru kalınlaşan koyu şerit + damla."""
    d = K.norm((b[0] - a[0], b[1] - a[1]))
    n = (-d[1], d[0])
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    P = lambda t, w: (a[0] + d[0] * t + n[0] * w, a[1] + d[1] * t + n[1] * w)
    kavisli(c, [P(L * 0.42, -6), P(L * 0.7, -9), P(L - 30, -8), P(L - 4, 0), P(L - 30, 7), P(L * 0.62, 6),
                P(L * 0.5, 3)], 0.12)
    c.set_source_rgba(*K.rgb((118, 10, 16), 0.88 * g))
    c.fill()
    for t0, w0, r in ((0.55, -9, 5), (0.74, 9, 4), (0.86, -10, 6)):
        elips(c, *P(L * t0, w0), r, r * 1.5)
        c.set_source_rgba(*K.rgb((104, 8, 14), 0.9 * g))
        c.fill()
    cizgi(c, [P(L * 0.5, -2), P(L - 34, -3)], (220, 90, 90), 1.6, 0.5 * g, False)   # ıslak parlama


def _govde(c, j, P, tt):
    T = j["T"]
    fk, bk = P["f_kalca"], P["b_kalca"]
    dal = math.sin(tt * 7.0) * 4 * P.get("ruzgar", 0)
    hem = []
    xs = [104, 70, 36, 2, -32, -66, -100]
    for i, x in enumerate(xs):
        y = 140 + (10 if i % 2 else 0) + (i % 3) * 3
        sk = -0.35 * (fk if x < 0 else bk) * (abs(x) / 100)   # bacakla birlikte savrulma
        hem.append(T(x + sk + dal * (i % 2) + P.get("etek_dx", 0.0) * (0.7 + 0.3 * (i % 2)), y))
    sekil = [T(-44, -GOVDE + 2), T(-72, -GOVDE + 18), T(-86, -GOVDE + 52), T(-88, -200), T(-76, -120),
             T(-66, -40), T(-86, 40), T(-104 + P.get("etek_dx", 0.0) * 0.4, 110)] + hem + [T(104 + P.get("etek_dx", 0.0) * 0.4, 110), T(88, 40), T(76, -40), T(82, -150),
                                                             T(84, -GOVDE + 56), T(66, -GOVDE + 18), T(40, -GOVDE + 2)]
    kavisli(c, sekil, 0.03)
    doldur(c, TUNIC, OUT, 2.2)
    # yaka (V) + köprücük
    egri(c, [T(-58, -GOVDE + 2), T(-36, -GOVDE + 50), T(-22, -GOVDE + 74), T(-8, -GOVDE + 48), T(14, -GOVDE + 4)])
    doldur(c, SKIN_D, OUT, 1.8)
    # kumaş kıvrımları
    for p in [[T(-60, -200), T(-52, -150), T(-60, -110)], [T(30, -250), T(40, -190)], [T(-40, 30), T(-46, 100)],
              [T(40, 40), T(48, 110)], [T(-10, 60), T(-4, 128)]]:
        cizgi(c, p, TUNIC_D, 3.0, 0.8)
    # yama
    kavisli(c, [T(30, -170), T(70, -172), T(72, -132), T(32, -128)], 0.05)
    doldur(c, (160, 140, 106), OUT, 1.4)
    # kemer
    kavisli(c, [T(-76, -46), T(82, -40), T(82, -16), T(-76, -20)], 0.01)
    doldur(c, BELT, OUT, 1.8)
    kavisli(c, [T(-50, -50), T(-24, -50), T(-24, -14), T(-50, -14)], 0.0)
    doldur(c, BRASS, OUT, 1.6)
    kavisli(c, [T(-36, -18), T(-26, -18), T(-22, 40 + dal), T(-34, 44 + dal)], 0.05)
    doldur(c, BELT, OUT, 1.6)


def _boyun(c, j):
    a, b = j["boyun0"], j["boyun1"]
    egri(c, boru([a, _orta(a, b), b], [60, 50, 50]))
    doldur(c, SKIN, OUT, 1.8)


# ---------------------------------------------------------------- baş
YUZ = [(0, -98), (46, -88), (70, -56), (76, -12), (68, 26), (52, 58), (22, 84), (-14, 96), (-36, 90),
       (-50, 72), (-54, 52), (-60, 34), (-64, 22), (-60, 8), (-58, -16), (-62, -40), (-54, -70), (-30, -92)]
KULAK = [(33, -10), (46, -16), (54, -2), (51, 16), (42, 27), (34, 16)]
KAS3 = {  # (yakın kaş, uzak kaş) noktalar
    "sok": ([(-36, -46), (-16, -54), (6, -50)], [(-64, -44), (-56, -50)]),
    "korku": ([(-36, -52), (-16, -48), (4, -40)], [(-64, -42), (-56, -50)]),
    "kararli": ([(-36, -36), (-16, -42), (6, -48)], [(-64, -46), (-56, -40)]),
    "sakin": ([(-36, -42), (-16, -47), (6, -45)], [(-64, -42), (-56, -45)]),
    "acı": ([(-36, -40), (-16, -48), (4, -44)], [(-64, -40), (-56, -46)]),
}
GOZ_Y = {"sok": 1.15, "korku": 1.0, "kararli": 0.62, "sakin": 0.85, "acı": 0.55}


def _goz3(c, x, y, rx, ac, bak, iris, uzak=False, bebek=0.45):
    ry = 7.5 * ac
    ust = [(x - rx, y + 1), (x - rx * 0.4, y - ry), (x + rx * 0.5, y - ry * 0.95), (x + rx, y - 1)]
    alt = [(x + rx, y - 1), (x + rx * 0.3, y + ry * 0.55), (x - rx * 0.5, y + ry * 0.6)]
    c.new_path()
    egri(c, ust + alt)
    c.set_source_rgba(*K.rgb((236, 230, 222)))
    c.fill_preserve()
    c.save()
    c.clip()
    ix, iy = x + bak[0] * rx * 0.5, y + bak[1] * ry * 0.3 - 0.5
    daire(c, ix, iy, iris)
    c.set_source_rgba(*K.rgb(IRIS))
    c.fill()
    daire(c, ix, iy, iris * bebek)
    c.set_source_rgba(0.04, 0.03, 0.03, 1)
    c.fill()
    daire(c, ix - iris * 0.35, iy - iris * 0.4, max(1.3, iris * 0.28))
    c.set_source_rgba(1, 1, 1, 0.95)
    c.fill()
    # üst kapağın gölgesi
    c.rectangle(x - rx - 2, y - ry - 4, 2 * rx + 4, ry * 0.7)
    c.set_source_rgba(0.2, 0.1, 0.08, 0.35)
    c.fill()
    c.restore()
    cizgi(c, ust, OUT, 3.4 if not uzak else 2.6, 1.0)
    cizgi(c, [(x - rx * 0.6, y - ry - 6), (x + rx * 0.6, y - ry - 6.5)], SKIN_D, 2.0, 0.8)   # kapak kıvrımı
    cizgi(c, alt[1:], SKIN_D, 1.6, 0.9)


def _bas3(c):
    egri(c, YUZ)
    doldur(c, SKIN, OUT, 2.2)
    # kulak: küçük, içi kıvrımlı, kenarı ten gölgesi (kulaklık gibi durmasın)
    egri(c, KULAK)
    doldur(c, SKIN, SKIN_D, 2.0)
    egri(c, [(40, -4), (47, -6), (49, 6), (45, 16), (40, 18)], kapali=False)
    c.set_source_rgba(*K.rgb(SKIN_D, 0.9)); c.set_line_width(2.2); c.stroke()
    elips(c, 41, 6, 4, 7)
    c.set_source_rgba(*K.rgb(SKIN_D, 0.45)); c.fill()


YARA3 = {"yanak": [(2, 6, 22, 20), (8, 0, 26, 12), (-2, 14, 14, 26)],
         "kas": [(-44, -46, -30, -30)], "cene": [(-20, 70, 4, 76)]}
BEBEK = {"korku": 0.62, "sok": 0.6, "kararli": 0.38}   # korkuda göz bebeği büyür


def _yuz3(c, ifade="sakin", bak=(-0.5, 0.1), agiz="duz", kapali=False, ter=False, tt=0.0, yaralar=()):
    ac = GOZ_Y.get(ifade, 0.85)
    # göz sıçramaları: bakış ~0.6 sn'de bir minik kayar (canlı göz)
    h = math.floor(tt / 0.6)
    bak = (bak[0] + ((h * 7919) % 17 / 17 - 0.5) * 0.14, bak[1] + ((h * 104729) % 13 / 13 - 0.5) * 0.1)
    bebek = BEBEK.get(ifade, 0.45)
    # yüz düzlemleri: göz çukuru, elmacık, çene altı (yumuşak)
    for (x, y, rx, ry, a) in [(-16, -14, 26, 15, 0.16), (-56, -14, 10, 13, 0.14), (8, 30, 30, 22, 0.08),
                              (-10, 80, 36, 12, 0.12)]:
        elips(c, x, y, rx, ry)
        c.set_source_rgba(*K.rgb(SKIN_D, a))
        c.fill()
    elips(c, 6, 22, 20, 12)  # yanak sıcaklığı
    c.set_source_rgba(*K.rgb((220, 120, 110), 0.16))
    c.fill()
    if kapali:
        cizgi(c, [(-30, -10), (-16, -6), (-2, -10)], OUT, 3.2)
        cizgi(c, [(-64, -10), (-54, -7)], OUT, 2.6)
    else:
        _goz3(c, -16, -12, 17, ac * 1.15, bak, 7.0, bebek=bebek)
        _goz3(c, -58, -12, 8.5, ac * 1.05, bak, 4.8, True, bebek=bebek)
    yk, uk = KAS3.get(ifade, KAS3["sakin"])
    if ifade in ("korku", "sok"):   # kaş titremesi
        tr = math.sin(tt * 23) * 0.9 + math.sin(tt * 37) * 0.5
        yk = [(x, y + tr) for x, y in yk]
        uk = [(x, y + tr) for x, y in uk]
    egri(c, boru(yk, [9, 8, 4.5]))
    c.set_source_rgba(*K.rgb(HAIR))
    c.fill()
    cizgi(c, uk, HAIR, 6.5)
    if ifade == "korku":  # alın kırışıkları
        cizgi(c, [(-30, -66), (-8, -70), (10, -66)], SKIN_D, 1.6, 0.6)
    if ifade == "kararli":
        cizgi(c, [(-40, -38), (-36, -30)], SKIN_D, 1.8, 0.7)
    # burun: köprü, uç, kanat, alt gölge
    cizgi(c, [(-46, -18), (-56, 2), (-66, 16)], SKIN_D, 2.4, 0.9)
    egri(c, [(-66, 12), (-70, 20), (-62, 26), (-50, 24), (-44, 18)], kapali=False)
    c.set_source_rgba(*K.rgb(OUT, 0.8))
    c.set_line_width(2.2)
    c.stroke()
    elips(c, -54, 26, 9, 3.2)
    c.set_source_rgba(*K.rgb(SKIN_D, 0.7))
    c.fill()
    cizgi(c, [(-46, 30), (-44, 38)], SKIN_D, 1.6, 0.6)  # üst dudak oluğu
    # ağız
    mx, my = -38, 48
    if agiz == "o":
        elips(c, mx, my + 2, 7, 9)
        doldur(c, (90, 32, 36), OUT, 1.8)
    elif agiz == "bagir":
        egri(c, [(mx - 16, my - 4), (mx, my - 7), (mx + 16, my - 2), (mx + 10, my + 16), (mx - 2, my + 20), (mx - 14, my + 12)])
        doldur(c, (90, 32, 36), OUT, 2.0)
        kavisli(c, [(mx - 14, my - 4), (mx + 14, my - 2), (mx + 12, my + 2), (mx - 12, my + 1)], 0)
        doldur(c, (240, 236, 228), None)
        elips(c, mx - 1, my + 13, 7, 3)
        c.set_source_rgba(*K.rgb((180, 90, 90)))
        c.fill()
    elif agiz == "fisilti":
        egri(c, [(mx - 10, my), (mx, my - 2), (mx + 10, my), (mx, my + 5)])
        doldur(c, (100, 40, 42), OUT, 1.6)
    elif agiz == "dis":
        kavisli(c, [(mx - 14, my - 3), (mx + 14, my - 2), (mx + 13, my + 6), (mx - 13, my + 5)], 0.04)
        doldur(c, (236, 232, 224), OUT, 1.8)
        cizgi(c, [(mx - 13, my + 1.5), (mx + 13, my + 2)], OUT, 1.0, 0.6, False)
    elif agiz == "a":       # orta açık, yuvarlak-oval
        egri(c, [(mx - 13, my - 2), (mx, my - 5), (mx + 13, my - 1), (mx + 8, my + 12), (mx - 1, my + 15), (mx - 9, my + 10)])
        doldur(c, (90, 32, 36), OUT, 1.9)
        kavisli(c, [(mx - 11, my - 2), (mx + 11, my - 1), (mx + 9, my + 2), (mx - 9, my + 1)], 0)
        doldur(c, (236, 232, 224), None)
        elips(c, mx, my + 10, 5, 2.4)
        c.set_source_rgba(*K.rgb((176, 84, 86)))
        c.fill()
    elif agiz == "e":       # geniş, yarı açık, üst dişler
        egri(c, [(mx - 16, my - 1), (mx, my - 3), (mx + 16, my), (mx + 10, my + 9), (mx, my + 10), (mx - 11, my + 7)])
        doldur(c, (90, 32, 36), OUT, 1.9)
        kavisli(c, [(mx - 13, my - 1), (mx + 13, my), (mx + 11, my + 3), (mx - 11, my + 2)], 0)
        doldur(c, (236, 232, 224), None)
    elif agiz == "i":       # yayvan, dar, dişler görünür
        kavisli(c, [(mx - 16, my), (mx + 16, my + 1), (mx + 13, my + 6), (mx - 13, my + 5)], 0.06)
        doldur(c, (236, 232, 224), OUT, 1.7)
        cizgi(c, [(mx - 14, my + 3), (mx + 14, my + 3.5)], OUT, 0.9, 0.5, False)
    elif agiz == "u":       # öne büzük, küçük yuvarlak
        elips(c, mx + 2, my + 3, 5, 6)
        doldur(c, (90, 32, 36), OUT, 1.8)
        elips(c, mx + 2, my + 3, 8, 9)
        c.set_source_rgba(*K.rgb(LIP, 0.35)); c.set_line_width(3); c.stroke()
    elif agiz == "m":       # dudaklar bastırılmış
        cizgi(c, [(mx - 13, my + 1), (mx, my + 2), (mx + 12, my + 0.5)], OUT, 2.6)
        kavisli(c, [(mx - 10, my + 3), (mx + 10, my + 3), (mx + 6, my + 8), (mx - 6, my + 8)], 0.2)
        c.set_source_rgba(*K.rgb(LIP, 0.7)); c.fill()
    elif agiz == "f":       # alt dudak üst dişlerin altında
        kavisli(c, [(mx - 12, my - 1), (mx + 12, my), (mx + 11, my + 4), (mx - 11, my + 3)], 0.03)
        doldur(c, (236, 232, 224), OUT, 1.6)
        kavisli(c, [(mx - 12, my + 4), (mx + 12, my + 5), (mx + 8, my + 10), (mx - 8, my + 10)], 0.2)
        c.set_source_rgba(*K.rgb(LIP, 0.8)); c.fill()
    elif agiz == "k":       # hafif aralık
        egri(c, [(mx - 11, my), (mx, my - 2), (mx + 11, my + 0.5), (mx, my + 6)])
        doldur(c, (96, 36, 40), OUT, 1.7)
    elif agiz == "titrek":
        cizgi(c, [(mx - 14, my + 1), (mx - 7, my - 1), (mx, my + 2), (mx + 7, my - 1), (mx + 13, my + 1)], OUT, 2.0, 1.0, False)
    else:
        cizgi(c, [(mx - 14, my), (mx, my + 1.5), (mx + 13, my - 0.5)], OUT, 2.2)
    if agiz in ("duz", "titrek", "fisilti", "dis", "e", "i", "k"):
        kavisli(c, [(mx - 10, my + 5), (mx + 10, my + 5), (mx + 6, my + 10), (mx - 6, my + 10)], 0.2)  # alt dudak
        c.set_source_rgba(*K.rgb(LIP, 0.55))
        c.fill()
    cizgi(c, [(mx - 8, my + 18), (mx + 8, my + 18)], SKIN_D, 2.0, 0.5)  # çene çukuru
    for yara in yaralar:   # kalıcı yara izleri (bölümler arası taşınır: AYAR["kayra_yaralar"])
        for (x0, y0, x1, y1) in YARA3.get(yara, ()):
            cizgi(c, [(x0, y0), (x1, y1)], (150, 40, 40), 2.6, 0.85)
            cizgi(c, [(x0 + 1, y0 + 2), (x1 + 1, y1 + 2)], (220, 120, 110), 1.2, 0.5)
    if ter:
        egri(c, [(22, -22), (25, -14), (22, -10), (19, -14)])
        doldur(c, (200, 220, 236), (120, 140, 160), 1.0, 0.55)


# saç: tek parça silüet. Üst kenar yumuşak (Catmull-Rom), alt kenar yüze kıvrılan sivri uçlu perçem.
SAC_UST = [(-60, -38), (-68, -66), (-62, -94), (-44, -112), (-20, -124), (4, -127), (22, -122), (40, -126),
           (60, -114), (76, -98), (90, -86), (86, -70), (94, -44), (92, -14), (84, 12), (78, 26)]
SAC_ALT = [((70, 4), -0.12), ((70, -8), 0.1), ((60, -26), 0.1), ((50, -20), 0.16), ((38, -48), -0.12),
           ((22, -32), 0.16), ((8, -56), -0.12), ((-8, -28), 0.16), ((-20, -54), -0.12), ((-40, -20), 0.17),
           ((-46, -50), -0.12), ((-68, -26), 0.16), ((-60, -38), -0.1)]
SAC_KAY = (0.0, 0.0)


def _bomb(c, p1, p2, b):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    q = ((p1[0] + p2[0]) / 2 - dy * b, (p1[1] + p2[1]) / 2 + dx * b)
    c.curve_to(p1[0] + 2 / 3 * (q[0] - p1[0]), p1[1] + 2 / 3 * (q[1] - p1[1]),
               p2[0] + 2 / 3 * (q[0] - p2[0]), p2[1] + 2 / 3 * (q[1] - p2[1]), p2[0], p2[1])


def _sac_yol(c, kay):
    ust = [kay(*q) for q in SAC_UST]
    egri(c, ust, kapali=False)
    p = ust[-1]
    for q, b in SAC_ALT:
        q = kay(*q)
        _bomb(c, p, q, b)
        p = q
    c.close_path()


def _sac3(c, tt=0.0, ruzgar=0.0):
    sall = math.sin(tt * 5) * 3 * ruzgar
    sx, sy = SAC_KAY

    def kay(x, y):   # ikincil hareket: tepe ve arka uçlar en çok, alın kökü en az kayar
        w = min(1.2, max(0.0, (-y + x * 0.3) / 130.0))
        return x + sx * w + (sall * (1 + y / 120) if y < -60 else 0), y + sy * w * 0.6
    kont = (16, 10, 10)
    _sac_yol(c, kay)
    doldur(c, HAIR, kont, 1.5)
    c.save()
    _sac_yol(c, kay)
    c.clip()
    # alt kısım hafif koyu (alın üstünde gölge), tepe yumuşak parlak hilal
    for lw, a in ((26, 0.12), (14, 0.12)):
        cizgi(c, [kay(-70, -40), kay(-20, -44), kay(30, -40), kay(70, -10)], (8, 5, 5), lw, a)
    for lw, a in ((14, 0.10), (8, 0.15), (3.5, 0.22)):
        cizgi(c, [kay(-52, -92), kay(-22, -112), kay(16, -116), kay(52, -104), kay(74, -84)], HAIR_L, lw, a)
    # tutam ayrımları: girintiden tepeye doğru kıvrılan koyu çizgiler + yanlarında ince parlak tel
    for (x, y), (x2, y2) in (((38, -48), (34, -104)), ((8, -56), (8, -112)), ((-20, -54), (-18, -106)),
                             ((-46, -50), (-40, -98)), ((70, -8), (78, -64))):
        mid = ((x + x2) / 2 + 6, (y + y2) / 2)
        cizgi(c, [kay(x, y), kay(*mid), kay(x2, y2)], kont, 1.6, 0.55)
        cizgi(c, [kay(x - 6, y + 4), kay(mid[0] - 6, mid[1]), kay(x2 - 4, y2 + 8)], HAIR_L, 1.4, 0.25)
    c.restore()


def _sac3_p(c, tt, P):
    global SAC_KAY
    SAC_KAY = (P.get("sac_dx", 0.0), P.get("sac_dy", 0.0))
    try:
        _sac3(c, tt, P.get("ruzgar", 0.0))
    finally:
        SAC_KAY = (0.0, 0.0)


# ------------------------------------------------------------ dışa açık
def nokta(ox, oy, s, P, ad, ters=False):
    """Dünya koordinatında bir nokta: 'agiz', 'goz', 'bas', 'kilic_kabza', 'kilic_uc', 'el_f', 'el_b'."""
    j = iskelet(P)
    if ad in ("agiz", "goz", "bas"):
        yx, yy = {"agiz": (-38, 48), "goz": (-16, -12), "bas": (0, 0)}[ad]
        yx, yy = (yx - 20) * BAS_OLCEK, yy * BAS_OLCEK
        th = math.radians(-j["bas_aci"])
        lx = j["bas"][0] + yx * math.cos(th) - yy * math.sin(th)
        ly = j["bas"][1] + yx * math.sin(th) + yy * math.cos(th)
    elif ad.startswith("kilic"):
        a2 = j["kol_aci_f"][1]
        b = j["bilek_f"]
        lx, ly = _ekle(b, _yon(a2), 14) if ad == "kilic_kabza" else _ekle(b, _yon(a2 + (P.get("kilic") or 0)), 430)
    else:
        lx, ly = j["bilek_" + ad[-1]]
    return (ox - lx * s if ters else ox + lx * s), oy + ly * s



def kayra3_parcalar(ox, oy, s=1.0, P=None, ifade="sakin", agiz="duz", bak=(-0.5, 0.1), kapali=False, ter=False,
                    ters=False, w=K.W, h=K.H, tt=0.0):
    P = P or poz("dur")
    j = iskelet(P)

    def L(fn):
        def f(c):
            c.translate(ox, oy)
            c.scale(-s if ters else s, s)
            fn(c)
        return K.ciz(f, w, h)

    def bas(fn):
        def g(c):
            c.translate(*j["bas"])
            c.rotate(math.radians(-j["bas_aci"]))
            c.scale(BAS_OLCEK, BAS_OLCEK)
            c.translate(-20, 0)
            fn(c)
        return g

    R = lambda r: max(4, r * s)
    iki = (P.get("iki_el") or 0) > 0.5 and P.get("kilic") is not None
    arka_kol = ("arka_kol", L(lambda c: _kol(c, j, P, "b", True)), 0 if not iki else 1, R(16))
    return [
        *([] if iki else [arka_kol]),
        ("arka_bacak", L(lambda c: _bacak(c, j, P, "b", True)), 0, R(22)),
        ("on_bacak", L(lambda c: _bacak(c, j, P, "f", False)), 1, R(22)),
        ("govde", L(lambda c: _govde(c, j, P, tt)), 1, R(40)),
        ("boyun", L(lambda c: _boyun(c, j)), 1, R(18)),
        ("bas", L(bas(lambda c: (_bas3(c), _yuz3(c, ifade, bak, agiz, kapali, ter, tt, P.get("yaralar", ()))))),
         1, R(44)),
        ("sac", L(bas(lambda c: _sac3_p(c, tt, P))), 1, R(20)),
        *([arka_kol] if iki else []),   # iki elle kavrarken uzak kol göğsün önünden kabzaya uzanır
        ("on_kol", L(lambda c: _kol(c, j, P, "f", False, bandaj=True)), 1, R(16)),
    ]
