"""Kayra v2: eğrisel, katmanlı kâğıt kukla (3/4 sola bakış).

Yerel koordinat: baş merkezi (0,0), birim ~ piksel (ölçek 1.0'da yüz yüksekliği ~300 px).
kayra_parcalar(...) her parçayı tam kare boyutunda ayrı katman olarak döndürür;
sahne bunları ışıkla boyayıp sırayla yapıştırır.
"""
import math
import cairo
import kagit as K
from kagit import egri, kavisli, boru, doldur, cizgi, daire, elips, OUT

SKIN = (232, 186, 148)
SKIN_D = (200, 150, 116)
HAIR = (40, 30, 30)
HAIR_L = (84, 66, 64)
TUNIC = (198, 178, 140)
TUNIC_D = (164, 142, 106)
PANTS = (98, 74, 58)
BELT = (92, 62, 42)
BRASS = (196, 156, 74)
BANDAGE = (238, 228, 208)
EYE_W = (250, 248, 242)
IRIS = (92, 62, 40)
MOUTH = (110, 40, 44)

# --- poz tanımları (yerel koordinat noktaları) ---
POZ = {
    "sok": dict(  # şaşkınlık: ön el göğüste açık, arka kol sarkık
        on_kol=[(-166, 222), (-236, 372), (-152, 306)],
        arka_kol=[(150, 225), (174, 410), (160, 570)],
        el_on="acik_yukari", el_arka="gevsek",
    ),
    "kilic": dict(  # paslı kılıçla öne savurmuş
        on_kol=[(-166, 222), (-262, 250), (-346, 200)],
        arka_kol=[(150, 225), (206, 380), (236, 506)],
        el_on="yumruk", el_arka="gevsek", kilic=((-346, 200), (-640, 330)),
    ),
    "kos": dict(  # koşu: kollar yumruk, öne-arkaya
        on_kol=[(-166, 222), (-250, 330), (-306, 250)],
        arka_kol=[(150, 225), (236, 350), (306, 316)],
        el_on="yumruk", el_arka="yumruk",
    ),
    "kos2": dict(
        on_kol=[(-166, 222), (-210, 380), (-150, 470)],
        arka_kol=[(150, 225), (120, 380), (40, 420)],
        el_on="yumruk", el_arka="yumruk",
    ),
    "dinlen": dict(
        on_kol=[(-152, 222), (-178, 410), (-170, 580)],
        arka_kol=[(150, 225), (174, 410), (160, 570)],
        el_on="gevsek", el_arka="gevsek",
    ),
}


def _tx(c, ox, oy, s):
    c.translate(ox, oy)
    c.scale(s, s)


# ------------------------------------------------------------------ eller
def _el(c, bilek, yon, tip, sol=True):
    """bilek noktası + kol yönünden el çizer."""
    if tip == "acik_yukari":
        x, y = bilek
        palm = [(x - 30, y - 8), (x + 26, y - 6), (x + 30, y - 52), (x - 34, y - 56)]
        # parmaklar (yukarı, hafif yelpaze)
        parm = [((x - 30, y - 50), (x - 44, y - 92), 15), ((x - 12, y - 56), (x - 16, y - 104), 15),
                ((x + 7, y - 55), (x + 10, y - 102), 14), ((x + 24, y - 50), (x + 34, y - 88), 13)]
        for a, b, g in parm:
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            egri(c, boru([a, m, b], [g, g * 0.95, g * 0.85]))
            doldur(c, SKIN, lw=2.0)
        egri(c, palm)
        doldur(c, SKIN, lw=2.0)
        # başparmak (yana açık)
        egri(c, boru([(x + 22, y - 18), (x + 46, y - 38), (x + 60, y - 62)], [17, 15, 13]))
        doldur(c, SKIN, lw=2.0)
        cizgi(c, [(x - 22, y - 28), (x - 2, y - 36), (x + 16, y - 30)], OUT, 1.6, 0.55)
    elif tip == "yumruk":
        x, y = bilek
        egri(c, [(x - 26, y - 22), (x + 18, y - 26), (x + 30, y + 4), (x + 16, y + 30), (x - 22, y + 28), (x - 34, y + 2)])
        doldur(c, SKIN, lw=2.0)
        for k in range(3):
            cizgi(c, [(x - 22 + k * 14, y - 18), (x - 24 + k * 14, y + 6)], OUT, 1.5, 0.5)
    else:  # gevşek, aşağı
        x, y = bilek
        dx, dy = yon
        pts = [(x - 24, y - 4), (x + 22, y - 2), (x + 28, y + 40), (x + 14, y + 72), (x - 10, y + 76), (x - 28, y + 46)]
        egri(c, pts)
        doldur(c, SKIN, lw=2.0)
        cizgi(c, [(x - 14, y + 44), (x - 12, y + 66)], OUT, 1.5, 0.5)
        cizgi(c, [(x + 2, y + 46), (x + 2, y + 70)], OUT, 1.5, 0.5)
        # başparmak
        egri(c, boru([(x - 20, y + 10), (x - 32, y + 34), (x - 30, y + 52)], [15, 13, 11]))
        doldur(c, SKIN, lw=2.0)


def kilic_ciz(c, a, b, kabza=40):
    """Paslı kılıç: a = kabza (el), b = uç."""
    d = K.norm((b[0] - a[0], b[1] - a[1]))
    n = (-d[1], d[0])
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    P = lambda t, w: (a[0] + d[0] * t + n[0] * w, a[1] + d[1] * t + n[1] * w)
    kavisli(c, [P(40, -15), P(L - 40, -12), P(L, 0), P(L - 40, 12), P(40, 15)], 0.0)
    doldur(c, (168, 166, 162), (30, 26, 26), 2.4)
    cizgi(c, [P(46, -2), P(L - 50, -1)], (210, 210, 206), 3, 0.9, False)
    for t0, w0 in [(110, 6), (180, -6), (240, 4), (300, -3)]:
        if t0 < L - 40:
            elips(c, *P(t0, w0), 14, 6, math.atan2(d[1], d[0]))
            c.set_source_rgba(*K.rgb((140, 82, 46), 0.85))
            c.fill()
    egri(c, [P(30, -46), P(44, -46), P(44, 46), P(30, 46)])
    doldur(c, (96, 76, 56), (30, 26, 26), 2.2)
    egri(c, K.boru([P(-kabza, 0), P(30, 0)], [20, 20]))
    doldur(c, (70, 48, 34), (30, 26, 26), 2.0)
    for t0 in range(-kabza + 14, 26, 16):    # deri sargı
        cizgi(c, [P(t0, -10), P(t0 + 8, 10)], (44, 30, 22), 2.0, 0.7, False)
    daire(c, *P(-kabza - 6, 0), 13)          # topuz
    doldur(c, (96, 76, 56), (30, 26, 26), 2.0)


def _kol(c, pts, el_tip, bandaj=False, kilic=None):
    sh, el, wr = pts
    # üst kol + kısa yırtık kol ağzı (tunik)
    ust = boru([sh, ((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2), el], [64, 58, 52])
    egri(c, ust)
    doldur(c, SKIN, lw=2.2)
    d = K.norm((el[0] - sh[0], el[1] - sh[1]))
    n = (-d[1], d[0])
    e = (sh[0] + (el[0] - sh[0]) * 0.72, sh[1] + (el[1] - sh[1]) * 0.72)
    w = 38
    yen = [(sh[0] + n[0] * 40 - d[0] * 18, sh[1] + n[1] * 40 - d[1] * 18),
           (e[0] + n[0] * w, e[1] + n[1] * w),
           (e[0] + n[0] * w * 0.4 + d[0] * 16, e[1] + n[1] * w * 0.4 + d[1] * 16),
           (e[0] + d[0] * 2, e[1] + d[1] * 2),
           (e[0] - n[0] * w * 0.4 + d[0] * 18, e[1] - n[1] * w * 0.4 + d[1] * 18),
           (e[0] - n[0] * w, e[1] - n[1] * w),
           (sh[0] - n[0] * 40 - d[0] * 18, sh[1] - n[1] * 40 - d[1] * 18)]
    kavisli(c, yen, [0.08, 0.02, 0.02, 0.02, 0.02, 0.08, 0.2])
    doldur(c, TUNIC, lw=2.2)
    cizgi(c, [(sh[0] + n[0] * 10, sh[1] + n[1] * 10 + 30), (e[0] + n[0] * 14 - d[0] * 20, e[1] + n[1] * 14 - d[1] * 20)],
          TUNIC_D, 3.0, 0.8)
    # önkol (ten) + bandaj
    on = boru([el, ((el[0] + wr[0]) / 2, (el[1] + wr[1]) / 2), wr], [50, 46, 40])
    egri(c, on)
    doldur(c, SKIN, lw=2.2)
    if bandaj:
        c.save()
        egri(c, on)
        c.clip()
        d = K.norm((wr[0] - el[0], wr[1] - el[1]))
        n = (-d[1], d[0])
        L = math.hypot(wr[0] - el[0], wr[1] - el[1])
        for i in range(4):
            t = 0.28 + i * 0.17
            p = (el[0] + (wr[0] - el[0]) * t, el[1] + (wr[1] - el[1]) * t)
            q = [(p[0] + n[0] * 40 - d[0] * 6, p[1] + n[1] * 40 - d[1] * 6),
                 (p[0] + n[0] * 40 + d[0] * 9, p[1] + n[1] * 40 + d[1] * 9),
                 (p[0] - n[0] * 40 + d[0] * 15, p[1] - n[1] * 40 + d[1] * 15),
                 (p[0] - n[0] * 40 + d[0] * 0, p[1] - n[1] * 40 + d[1] * 0)]
            c.move_to(*q[0])
            for r in q[1:]:
                c.line_to(*r)
            c.close_path()
            doldur(c, BANDAGE, OUT, 1.4, 1.0, 0.5)
        c.restore()
    if kilic:
        kilic_ciz(c, *kilic)
    _el(c, wr, K.norm((wr[0] - el[0], wr[1] - el[1])), el_tip)


# --------------------------------------------------------------- gövde
def _govde(c):
    c.translate(0, -20)
    hem = []
    xs = [188, 150, 108, 70, 28, -12, -52, -94, -136, -182]
    for i, x in enumerate(xs):
        hem.append((x, 652 if i % 2 == 0 else 700 + (i % 3) * 6))
    tunik = [(-58, 196), (44, 196), (122, 214), (168, 244), (176, 340), (172, 480)] + hem + [(-168, 480), (-160, 340), (-150, 240), (-112, 210)]
    kavisli(c, tunik, 0.03)
    doldur(c, TUNIC, lw=2.4)
    # V yaka
    egri(c, [(-76, 198), (-46, 250), (-28, 300), (-6, 250), (16, 198)], kapali=True)
    doldur(c, SKIN_D, lw=2.2)
    # yama + dikiş
    c.save()
    c.translate(96, 330)
    c.rotate(0.12)
    kavisli(c, [(-30, -30), (34, -28), (32, 34), (-28, 30)], 0.05)
    doldur(c, (178, 156, 116), lw=1.8)
    c.set_dash([7, 6])
    for p in [[(-22, -22), (26, -20)], [(26, -20), (24, 26)], [(24, 26), (-20, 22)], [(-20, 22), (-22, -22)]]:
        cizgi(c, p, OUT, 1.6, 0.6, yumusak=False)
    c.set_dash([])
    c.restore()
    # kumaş kıvrımları
    for p in [[(-120, 300), (-112, 380), (-124, 450)], [(40, 520), (52, 600), (44, 668)],
              [(-100, 520), (-110, 600), (-96, 676)], [(130, 520), (140, 590)]]:
        cizgi(c, p, TUNIC_D, 3.2, 0.9)
    # kemer
    kavisli(c, [(-178, 466), (180, 470), (178, 506), (-176, 502)], [0.0, 0.01, 0.0, -0.01])
    doldur(c, BELT, lw=2.2)
    c.new_path()
    c.rectangle(-72, 458, 46, 54)
    doldur(c, BRASS, lw=2.2)
    c.rectangle(-60, 470, 22, 30)
    doldur(c, BELT, lw=1.4)
    # kemer ucu sarkan
    kavisli(c, [(-30, 500), (-10, 500), (-6, 580), (-26, 590)], 0.05)
    doldur(c, BELT, lw=2.0)


def _bacaklar(c):
    c.translate(0, -20)
    for x, dx in [(-72, -4), (78, 6)]:
        egri(c, boru([(x, 600), (x + dx, 900), (x + dx * 2, 1240)], [116, 104, 96]))
        doldur(c, PANTS, lw=2.4)
        cizgi(c, [(x + 20, 760), (x + 26, 840)], (76, 56, 44), 3, 0.9)


def _boyun(c):
    pts = boru([(-18, 110), (-15, 150), (-12, 202)], [86, 84, 90])
    egri(c, pts)
    doldur(c, SKIN, lw=2.2)
    c.save()
    egri(c, pts)
    c.clip()
    elips(c, -40, 150, 90, 34)
    c.set_source_rgba(*K.rgb(SKIN_D))
    c.fill()
    c.restore()


# ----------------------------------------------------------------- baş
FACE = [(-20, -150), (-88, -128), (-124, -74), (-134, -12), (-136, 20), (-150, 46), (-132, 58),
        (-124, 84), (-100, 112), (-64, 134), (-30, 142), (8, 132), (54, 104), (90, 60), (110, 4),
        (110, -70), (74, -130)]
EAR = [(58, -10), (88, -22), (104, 8), (98, 48), (74, 62), (60, 40)]


def _bas(c):
    egri(c, FACE)
    doldur(c, SKIN, lw=2.4)
    egri(c, EAR)
    doldur(c, SKIN, lw=2.2)
    cizgi(c, [(86, 0), (94, 20), (84, 42), (74, 32)], SKIN_D, 3.2, 1.0)


def _goz(c, x, y, rx, ry, bak, iris_r, ifade):
    # göz akı
    elips(c, x, y, rx, ry)
    c.set_source_rgba(*K.rgb(EYE_W))
    c.fill_preserve()
    c.save()
    c.clip()
    ix, iy = x + bak[0] * rx * 0.45, y + bak[1] * ry * 0.35
    daire(c, ix, iy, iris_r)
    doldur(c, IRIS, (30, 20, 18), 2.0)
    daire(c, ix, iy, iris_r * 0.48)
    c.set_source_rgba(0.06, 0.04, 0.04, 1)
    c.fill()
    daire(c, ix - iris_r * 0.35, iy - iris_r * 0.4, max(2.2, iris_r * 0.3))
    c.set_source_rgba(1, 1, 1, 0.95)
    c.fill()
    daire(c, ix + iris_r * 0.35, iy + iris_r * 0.35, max(1.2, iris_r * 0.14))
    c.fill()
    c.restore()
    # göz çevresi: kalın üst kapak, ince alt
    c.new_path()
    c.save()
    c.translate(x, y)
    c.scale(rx, ry)
    c.arc(0, 0, 1.0, math.radians(195), math.radians(345))
    c.restore()
    c.set_source_rgba(*K.rgb(OUT))
    c.set_line_width(5.0)
    c.stroke()
    c.save()
    c.translate(x, y)
    c.scale(rx, ry)
    c.arc(0, 0, 1.0, math.radians(20), math.radians(160))
    c.restore()
    c.set_source_rgba(*K.rgb(OUT, 0.55))
    c.set_line_width(2.0)
    c.stroke()


KAS = {  # (yakın kaş, uzak kaş)
    "sok": ([(-70, -48), (-40, -66), (-6, -58)], [(-130, -46), (-112, -60), (-96, -56)]),
    "korku": ([(-72, -64), (-40, -56), (-8, -44)], [(-130, -46), (-112, -54), (-96, -64)]),
    "kararli": ([(-72, -38), (-40, -50), (-6, -58)], [(-130, -58), (-112, -52), (-96, -40)]),
    "sakin": ([(-70, -50), (-40, -58), (-6, -54)], [(-130, -50), (-112, -56), (-96, -52)]),
}
GOZ_ACIK = {"sok": (32, 13), "korku": (31, 11), "kararli": (24, 13), "sakin": (28, 13)}


def _yuz(c, ifade="sok", bak=(-0.6, 0.35), agiz="o", ter=True, kapali=False):
    ry, ir = GOZ_ACIK.get(ifade, (32, 13))
    if kapali:  # göz kırpma: kapalı kapak çizgileri
        for x, rx in ((-40, 28), (-112, 14)):
            cizgi(c, [(x - rx, 8), (x, 16), (x + rx, 8)], OUT, 4.5)
    else:
        _goz(c, -40, 10, 28, ry, bak, ir, ifade)
        _goz(c, -112, 10, 14, ry * 0.9, bak, ir * 0.62, ifade)
    if ifade == "kararli" and not kapali:  # kısık üst kapak
        for x, rx in ((-40, 28), (-112, 14)):
            kavisli(c, [(x - rx - 3, 10 - ry - 6), (x + rx + 3, 10 - ry - 6), (x + rx + 3, 10 - ry * 0.45), (x - rx - 3, 10 - ry * 0.2)], 0.0)
            doldur(c, SKIN, None)
            cizgi(c, [(x - rx - 2, 10 - ry * 0.2), (x + rx + 2, 10 - ry * 0.45)], OUT, 4.5)
    yk, uk = KAS.get(ifade, KAS["sok"])
    cizgi(c, yk, HAIR, 7.5)
    cizgi(c, uk, HAIR, 6.5)
    # burun gölgesi
    cizgi(c, [(-128, 36), (-122, 56)], SKIN_D, 3.0, 1.0)
    # ağız
    if agiz == "o":
        elips(c, -84, 94, 11, 15)
        doldur(c, MOUTH, OUT, 2.2)
        elips(c, -84, 103, 7, 5)
        c.set_source_rgba(*K.rgb((196, 96, 96)))
        c.fill()
    elif agiz == "bagir":
        egri(c, [(-110, 84), (-82, 80), (-56, 86), (-66, 112), (-88, 122), (-106, 106)])
        doldur(c, MOUTH, OUT, 2.4)
        kavisli(c, [(-106, 86), (-60, 88), (-64, 94), (-104, 92)], 0)
        doldur(c, (246, 242, 236), None)
        elips(c, -84, 112, 12, 6)
        c.set_source_rgba(*K.rgb((196, 96, 96)))
        c.fill()
    elif agiz == "fisilti":
        egri(c, [(-98, 96), (-82, 92), (-68, 96), (-82, 104)])
        doldur(c, MOUTH, OUT, 2.0)
    elif agiz == "dis":
        kavisli(c, [(-104, 92), (-62, 90), (-64, 104), (-102, 106)], 0.05)
        doldur(c, (246, 242, 236), OUT, 2.2)
        cizgi(c, [(-103, 98), (-63, 97)], OUT, 1.4, 0.7, False)
    elif agiz == "titrek":
        cizgi(c, [(-102, 100), (-94, 96), (-86, 101), (-78, 96), (-68, 100)], OUT, 2.6, 1.0, False)
    else:
        cizgi(c, [(-100, 100), (-82, 104), (-64, 100)], OUT, 2.6)
    # yanak / çene altı ince çizgi
    cizgi(c, [(24, 96), (42, 84)], SKIN_D, 2.5, 0.7)
    if ter:
        egri(c, [(70, -56), (80, -30), (70, -16), (60, -30)])
        doldur(c, (176, 214, 244), (60, 90, 130), 1.8, 0.95)
        cizgi(c, [(67, -32), (66, -24)], (255, 255, 255), 2.0, 0.9)


HAIR_PTS = [(-152, -38), (-140, -112), (-106, -172), (-48, -212), (-14, -218), (6, -262), (18, -216),
            (84, -204), (140, -156), (166, -84), (162, -6), (150, 70), (126, 30), (108, -14),
            (88, -40), (76, -112), (52, -46), (24, -118), (-6, -52), (-32, -122), (-62, -54),
            (-88, -124), (-116, -46), (-124, -98)]


def _sac(c):
    bombe = [0.1, 0.12, 0.1, 0.04, -0.12, -0.12, 0.08, 0.1, 0.1, 0.06, 0.06, -0.12, 0.06, 0.02,
             -0.1, 0.1, -0.1, 0.1, -0.1, 0.1, -0.1, 0.1, -0.08, 0.08]
    kavisli(c, HAIR_PTS, bombe)
    doldur(c, HAIR, (20, 14, 14), 2.4)
    # parlak tutam şeritleri
    for p in [[(-104, -148), (-66, -176), (-24, -186)], [(-122, -110), (-96, -134)], [(30, -190), (78, -182)],
              [(120, -120), (140, -70)]]:
        cizgi(c, p, HAIR_L, 6, 0.85)


# --------------------------------------------------------------- dışa açık
def kayra_parcalar(ox, oy, s=1.0, poz="sok", bak=(-0.6, 0.35), agiz="o", ifade="sok", ter=True, ters=False,
                   kapali=False, w=K.W, h=K.H):
    """Arkadan öne parça katmanları: [(ad, katman, golge_mesafesi)]"""
    P = POZ[poz]

    def L(fn):
        def f(c):
            c.translate(ox, oy)
            c.scale(-s if ters else s, s)
            fn(c)
        return K.ciz(f, w, h)

    return [
        ("arka_kol", L(lambda c: _kol(c, P["arka_kol"], P["el_arka"])), 0),
        ("bacak", L(_bacaklar), 0),
        ("boyun", L(_boyun), 1),
        ("govde", L(_govde), 1),
        ("bas", L(_bas), 1),
        ("yuz", L(lambda c: _yuz(c, ifade, bak, agiz, ter, kapali)), -1),   # -1: gölgelenmez
        ("sac", L(_sac), 1),
        ("on_kol", L(lambda c: _kol(c, P["on_kol"], P["el_on"], bandaj=True, kilic=P.get("kilic"))), 1),
    ]
