"""Kurt v3: gerçek oranlı, iskeletli dört ayaklı kukla (profilden, sola bakar).

Kök = göğüs (0,0); ölçek 1.0'da burundan kuyruk köküne ~640 px, omuz yüksekliği ~330 px.
Poz = açılar (derece; bacaklarda 0 = aşağı, + = öne/sola). Yürüyüş döngüleri: yuru, sinsi_yuru, dortnala.
kurt3_parcalar(...) -> [(ad, katman, gölge, hacim_R)] arkadan öne.
"""
import math

import kagit as K
from kagit import egri, kavisli, boru, doldur, cizgi, daire, elips

KURK = (92, 94, 108)
KURK_D = (58, 58, 70)
KURK_L = (150, 148, 156)
KURK_AC = (178, 172, 170)
OUT = (16, 12, 16)
DIS = (232, 226, 210)
DAMAK = (110, 28, 36)
BURUN = (16, 12, 14)

TEMEL = dict(dx=0, dy=0, govde=0, boyun=-30, bas=8, cene=0.15, kulak=0,
             ofu=6, ofa=-2, ofp=-14,      # ön yakın: üst, alt, bilek (ayak tarağı)
             ofu2=-2, ofa2=-4, ofp2=-14,  # ön uzak
             aku=22, aka=-34, akp=6,      # arka yakın: uyluk, incik, tarak
             aku2=14, aka2=-30, akp2=4,
             kuyruk=-20, kuyruk2=-10, egil=0)

POZ = {
    "dur": dict(cene=0.35, boyun=-24, bas=8),
    "hirla": dict(cene=0.55, boyun=-6, bas=16, govde=4, dy=14, ofu=16, ofa=6, aku=30, aka=-46, kuyruk=-6),
    "sinsi": dict(cene=0.5, boyun=10, bas=20, govde=6, dy=62, ofu=34, ofa=18, ofp=-30, ofu2=26, ofa2=12,
                  aku=46, aka=-70, akp=20, aku2=40, aka2=-64, akp2=16, kuyruk=10, kuyruk2=10),
    "koklama": dict(cene=0.0, boyun=40, bas=58, govde=6, dy=20, ofu=10, ofa=2, kuyruk=-4),
    "uluma": dict(cene=0.75, boyun=-62, bas=-58, govde=-8, dy=-6, aku=30, aka=-44, kuyruk=10, kuyruk2=20),
    "atil": dict(cene=1.0, boyun=-6, bas=2, govde=-10, dy=-40, ofu=60, ofa=40, ofp=10, ofu2=50, ofa2=36, ofp2=8,
                 aku=-40, aka=-30, akp=-20, aku2=-34, aka2=-28, akp2=-18, kuyruk=-62, kuyruk2=-30),
    # boss hareketleri (B4): pençe = arka ayaklara basıp yakın ön ayağı yukarıdan savurur; ısır = alçak hamle
    "pence_hazir": dict(cene=0.7, boyun=-10, bas=14, govde=-32, dy=-50, ofu=175, ofa=-70, ofp=-60,
                        ofu2=90, ofa2=-50, ofp2=-30, aku=40, aka=-60, akp=14, aku2=34, aka2=-56, kuyruk=-10),
    "pence": dict(cene=0.9, boyun=0, bas=14, govde=8, dy=20, ofu=58, ofa=4, ofp=-20, ofu2=30, ofa2=10,
                  aku=34, aka=-56, akp=12, aku2=28, aka2=-50, kuyruk=-20),
    "isir": dict(cene=1.0, boyun=18, bas=-4, govde=6, dy=40, ofu=70, ofa=24, ofp=-10, ofu2=48, ofa2=20,
                 aku=-26, aka=-24, akp=-14, aku2=-20, aka2=-24, akp2=-12, kuyruk=-50, kuyruk2=-24),
    "geri_cekil": dict(cene=0.3, boyun=-10, bas=20, govde=10, dy=46, ofu=-6, ofa=10, aku=60, aka=-80, akp=24,
                       aku2=54, aka2=-74, kuyruk=40, kuyruk2=30),   # sinmiş, kuyruk bacak arası (korku)
}


def poz(ad=None, **ek):
    p = dict(TEMEL)
    if ad:
        p.update(POZ[ad])
    p.update(ek)
    return p


def karis(a, b, f):
    return {k: (a[k] + (b[k] - a[k]) * f) if isinstance(a.get(k), (int, float)) else b[k] for k in b}


def yuru(faz, sinsi=False):
    """Dört vuruşlu yürüyüş: AY, ÖY, AU, ÖU sırası."""
    w = 2 * math.pi * faz
    def bac(f, gen):
        s = math.sin(w + f)
        kalk = max(0, math.sin(w + f + 1.4))
        return gen * s, kalk
    p = poz("sinsi" if sinsi else None)
    g = 18 if sinsi else 24
    for ad, f in (("of", 0.0), ("of2", math.pi), ("ak", math.pi * 0.5), ("ak2", math.pi * 1.5)):
        s, kalk = bac(f, g)
        if ad.startswith("o"):
            k = ad[1:]
            p["ofu" + ("2" if k.endswith("2") else "")] += s
            p["ofa" + ("2" if k.endswith("2") else "")] += s * 0.6 + kalk * 40
            p["ofp" + ("2" if k.endswith("2") else "")] += -kalk * 30
        else:
            e = "2" if ad.endswith("2") else ""
            p["aku" + e] += s
            p["aka" + e] += -kalk * 30
            p["akp" + e] += kalk * 20
    p["dy"] += -4 * abs(math.sin(2 * w))
    p["bas"] += 3 * math.sin(2 * w)
    p["kuyruk2"] += 8 * math.sin(w)
    return p


def dortnala(faz):
    """Dörtnala (döner galop): gövde uzar-kısalır, ön ve arka çiftler ayrık vurur."""
    w = 2 * math.pi * faz
    s, c = math.sin(w), math.cos(w)
    p = poz(None, cene=0.6, boyun=-14, bas=8, kuyruk=-50, kuyruk2=-20)
    p["govde"] = -6 * s
    p["dy"] = -30 * max(0, -s) + 10
    for e, d in (("", 0.0), ("2", 0.35)):
        sf = math.sin(w + d)
        p["ofu" + e] = 10 + 62 * sf
        p["ofa" + e] = 4 + 50 * max(0, sf) + 60 * max(0, -math.sin(w + d + 1.2))
        p["ofp" + e] = -10 + 50 * max(0, -math.sin(w + d + 1.2))
        sa = math.sin(w + d + math.pi * 0.9)
        p["aku" + e] = 20 + 58 * sa
        p["aka" + e] = -40 + 34 * sa - 30 * max(0, math.sin(w + d + math.pi * 0.9 + 1.4))
        p["akp" + e] = 6 + 24 * sa
    p["kuyruk2"] += 10 * c
    return p


# ------------------------------------------------------------- kinematik
def _yon(a):
    r = math.radians(a)
    return (-math.sin(r), math.cos(r))


def _ek(p, v, L):
    return (p[0] + v[0] * L, p[1] + v[1] * L)


def iskelet(P):
    j = {}
    g = math.radians(P["govde"])
    ileri = (-math.cos(g), math.sin(g))      # burun yönü (sol), gövde açısıyla
    asagi = (math.sin(g), math.cos(g))

    def T(x, y):  # gövde yerel (x arkaya +, y aşağı +)
        return (P["dx"] - ileri[0] * x + asagi[0] * y, P["dy"] - ileri[1] * x + asagi[1] * y)
    j["T"] = T
    j["omuz"] = T(20, 40)
    j["omuz2"] = T(36, 36)
    j["kalca"] = T(300, 20)
    j["kalca2"] = T(316, 16)
    for e in ("", "2"):
        o = j["omuz" + e]
        a1 = P["ofu" + e] + P["govde"] * 0.5
        dir_ = _ek(o, _yon(a1), 120)
        a2 = a1 + P["ofa" + e] - P["ofu" + e] * 0.3
        bil = _ek(dir_, _yon(a2), 136)
        a3 = a2 + P["ofp" + e]
        pati = _ek(bil, _yon(a3), 44)
        j["on" + e] = (o, dir_, bil, pati, a3)
        k = j["kalca" + e]
        b1 = P["aku" + e] + P["govde"] * 0.5
        diz = _ek(k, _yon(b1), 140)
        b2 = b1 + P["aka" + e]
        ink = _ek(diz, _yon(b2), 128)
        b3 = b2 - P["aka" + e] * 0.9 + P["akp" + e]
        pati2 = _ek(ink, _yon(b3), 92)
        j["arka" + e] = (k, diz, ink, pati2, b3)
    # boyun -> baş
    bn = math.radians(P["boyun"] + P["govde"])
    j["boyun0"] = T(-10, -30)
    j["bas0"] = (j["boyun0"][0] - math.cos(bn) * 130, j["boyun0"][1] + math.sin(bn) * 130)
    j["bas_aci"] = P["govde"] + P["bas"]
    return j


# ------------------------------------------------------------- tüy yardımcıları
def _tuy(c, pts, renk, n=40, boy=14, egim=0.6, kalin=3.0, a=1.0, ic=False):
    """Kontur boyunca kısa tüy uçları (dışa, geriye eğik)."""
    L = []
    for i in range(len(pts) - 1):
        L.append(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    top = sum(L) or 1
    for k in range(n):
        d = (k + 0.5) / n * top
        i = 0
        while i < len(L) - 1 and d > L[i]:
            d -= L[i]
            i += 1
        f = d / (L[i] or 1)
        p = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)
        t = K.norm((pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
        nrm = (t[1], -t[0]) if not ic else (-t[1], t[0])
        b = boy * (0.7 + 0.6 * ((k * 37) % 10) / 10)
        q = (p[0] + (nrm[0] + t[0] * egim) * b, p[1] + (nrm[1] + t[1] * egim) * b)
        kavisli(c, [(p[0] - t[0] * kalin * 1.6, p[1] - t[1] * kalin * 1.6), q, (p[0] + t[0] * kalin * 1.6, p[1] + t[1] * kalin * 1.6)], 0.05)
        c.set_source_rgba(*K.rgb(renk, a))
        c.fill()


def _cizgiler(c, merkez, yon, n, boy, renk, a=0.5, seed=1):
    import random
    r = random.Random(seed)
    for _ in range(n):
        x = merkez[0] + r.uniform(-1, 1) * yon[0]
        y = merkez[1] + r.uniform(-1, 1) * yon[1]
        L = boy * r.uniform(0.6, 1.2)
        cizgi(c, [(x, y), (x + L * 0.9, y + L * 0.3)], renk, r.uniform(1.4, 2.6), a, False)


# ------------------------------------------------------------- parçalar
def _on_bacak(c, j, e, renk):
    o, d, b, p, a3 = j["on" + e]
    egri(c, boru([o, ((o[0] + d[0]) / 2, (o[1] + d[1]) / 2), d], [86, 64, 44]))
    doldur(c, renk, OUT, 2.0)
    egri(c, boru([d, ((d[0] + b[0]) / 2, (d[1] + b[1]) / 2), b], [42, 34, 28]))
    doldur(c, renk, OUT, 2.0)
    egri(c, boru([b, p], [28, 26]))
    doldur(c, renk, OUT, 1.8)
    c.save()
    c.translate(*p)
    c.rotate(math.radians(-a3 * 0.3))
    egri(c, [(14, -10), (12, 10), (-10, 16), (-38, 14), (-42, 2), (-26, -10)])
    doldur(c, renk, OUT, 1.8)
    for x in (-38, -28, -18):
        cizgi(c, [(x, 12), (x - 6, 18)], (220, 214, 200), 2.4, 0.8, False)
    c.restore()
    _tuy(c, [(o[0] + 30, o[1] + 10), d], renk, 6, 12, 0.8)


def _arka_bacak(c, j, e, renk):
    k, d, i, p, b3 = j["arka" + e]
    # güçlü uyluk kası
    egri(c, boru([(k[0] + 10, k[1] - 40), ((k[0] + d[0]) / 2 + 8, (k[1] + d[1]) / 2), d], [130, 104, 52]))
    doldur(c, renk, OUT, 2.0)
    egri(c, boru([d, ((d[0] + i[0]) / 2, (d[1] + i[1]) / 2), i], [54, 40, 30]))
    doldur(c, renk, OUT, 2.0)
    egri(c, boru([i, ((i[0] + p[0]) / 2, (i[1] + p[1]) / 2), p], [30, 26, 24]))
    doldur(c, renk, OUT, 1.8)
    c.save()
    c.translate(*p)
    egri(c, [(14, -10), (12, 10), (-10, 16), (-38, 14), (-42, 2), (-26, -10)])
    doldur(c, renk, OUT, 1.8)
    c.restore()
    _tuy(c, [(k[0] + 60, k[1] + 20), (d[0] + 30, d[1]), (i[0] + 10, i[1] - 10)], renk, 10, 14, 1.0)


def _govde(c, j, P):
    T = j["T"]
    hull = [T(-36, -60), T(40, -80), T(140, -82), T(240, -78), T(320, -70), T(370, -36), T(380, 20), T(350, 70),
            T(300, 92), T(220, 74), T(150, 70), T(80, 104), T(20, 122), T(-34, 104), T(-62, 50), T(-60, -10)]
    egri(c, hull)
    doldur(c, KURK, OUT, 2.4)
    # açık karın ve göğüs
    kavisli(c, [T(-56, 40), T(-30, 100), T(30, 118), T(90, 98), T(160, 72), T(220, 76), T(150, 56), T(60, 70), T(-10, 60)], 0.06)
    c.set_source_rgba(*K.rgb(KURK_L, 0.8))
    c.fill()
    # sırtta koyu eyer
    kavisli(c, [T(20, -78), T(140, -84), T(260, -78), T(330, -60), T(270, -40), T(150, -40), T(60, -48)], 0.08)
    c.set_source_rgba(*K.rgb(KURK_D, 0.95))
    c.fill()
    _tuy(c, [T(-36, -60), T(40, -80), T(140, -82), T(240, -78), T(320, -70), T(370, -36)], KURK_D, 26, 16, 0.9)
    _tuy(c, [T(300, 92), T(220, 74), T(150, 70), T(80, 104), T(20, 122), T(-34, 104)], KURK_L, 22, 18, 0.7)
    for (x, y) in [(60, -20), (160, -10), (250, 0), (120, 30)]:
        _cizgiler(c, T(x, y), (40, 20), 7, 26, KURK_D, 0.45, x)


def _kuyruk(c, j, P):
    T = j["T"]
    a = T(360, -40)
    k1 = math.radians(P["kuyruk"] + P["govde"])
    k2 = math.radians(P["kuyruk"] + P["kuyruk2"] + P["govde"])
    b = (a[0] + math.cos(k1) * 110, a[1] + math.sin(k1) * 110 + 60)
    e = (b[0] + math.cos(k2) * 110, b[1] + math.sin(k2) * 110 + 60)
    pts = K.boru([a, b, e], [44, 58, 30])
    egri(c, pts)
    doldur(c, KURK, OUT, 2.2)
    egri(c, K.boru([((b[0] + e[0]) / 2, (b[1] + e[1]) / 2), e], [30, 14]))
    c.set_source_rgba(*K.rgb(KURK_D))
    c.fill()
    n = len(pts) // 2
    _tuy(c, pts[:n], KURK, 12, 14, 1.0)


def _boyun(c, j, P):
    T = j["T"]
    h = j["bas0"]
    b = T(20, -10)
    m = ((b[0] + h[0]) / 2, (b[1] + h[1]) / 2 + 6)
    pts = K.boru([b, m, h], [176, 140, 112])
    egri(c, pts)
    doldur(c, KURK, OUT, 2.4)
    for p, r in ((b, 86), (h, 56)):
        daire(c, p[0], p[1], r)
        c.set_source_rgba(*K.rgb(KURK))
        c.fill()
    n = len(pts) // 2
    _tuy(c, pts[1:n - 1], KURK, 14, 22, 0.9, 4)
    _tuy(c, pts[n + 1:-1], KURK_L, 14, 22, 0.9, 4)


def _bas(c, P, goz="sari", yara=False):
    acik = P["cene"]
    # alt çene
    c.save()
    c.translate(-40, 20)
    c.rotate(0.5 * acik)
    egri(c, [(4, -6), (-60, -2), (-150, 2), (-158, 14), (-120, 26), (-40, 28), (14, 18)])
    doldur(c, KURK, OUT, 2.0)
    if acik > 0.2:
        for x in range(-146, -60, 14):
            kavisli(c, [(x, -2), (x + 5, -10 * acik - 4), (x + 10, -2)], 0)
            doldur(c, DIS, OUT, 1.0)
    c.restore()
    if acik > 0.2:
        egri(c, [(-196, 14), (-150, 18 + 30 * acik), (-80, 30 + 34 * acik), (-30, 24), (-80, 14)])
        doldur(c, DAMAK, OUT, 1.6)
    # kafatası + uzun burun
    kafa = [(40, -40), (0, -74), (-50, -82), (-96, -62), (-150, -40), (-196, -26), (-210, -12), (-204, 6),
            (-170, 16), (-100, 22), (-40, 30), (20, 30), (50, 0)]
    egri(c, kafa)
    doldur(c, KURK, OUT, 2.2)
    # yanak tüyü (beyazımsı)
    kavisli(c, [(10, -6), (-20, 26), (-70, 24), (-40, 8), (-60, 0), (-20, -10)], 0.06)
    c.set_source_rgba(*K.rgb(KURK_AC, 0.85))
    c.fill()
    _tuy(c, [(40, -10), (30, 20), (0, 34), (-40, 30)], KURK_AC, 8, 16, 0.6)
    # alın-burun çizgisi + koyu maske
    kavisli(c, [(-30, -70), (-96, -58), (-170, -34), (-140, -26), (-80, -40), (-30, -48)], 0.05)
    c.set_source_rgba(*K.rgb(KURK_D, 0.9))
    c.fill()
    # burun
    elips(c, -204, -14, 13, 10, -0.2)
    doldur(c, BURUN, OUT, 1.4)
    daire(c, -208, -18, 3)
    c.set_source_rgba(1, 1, 1, 0.35)
    c.fill()
    # üst dudak + dişler
    if acik > 0.2:
        for x in range(-186, -90, 14):
            kavisli(c, [(x, 16), (x + 5, 26 + 6 * acik), (x + 10, 16)], 0)
            doldur(c, DIS, OUT, 1.0)
        kavisli(c, [(-182, 14), (-174, 44 + 8 * acik), (-166, 14)], 0)
        doldur(c, DIS, OUT, 1.2)
        for dx in (0, 12, 24):  # hırlama kırışıkları
            cizgi(c, [(-170 + dx, -36), (-162 + dx, -24)], OUT, 1.8, 0.7, False)
    cizgi(c, [(-196, 10), (-150, 18), (-90, 22)], OUT, 2.0, 0.9)
    # kulaklar
    kulak = P.get("kulak", 0)
    for (bx, by, ux, uy, renk) in [(-20, -72, -6, -150, KURK_D), (10, -66, 34, -142, KURK)]:
        kavisli(c, [(bx - 20, by + 6), (ux + kulak, uy), (bx + 26, by + 10)], [0.12, -0.08, 0])
        doldur(c, renk, OUT, 1.8)
    kavisli(c, [(0, -66), (32 + kulak, -124), (24, -64)], 0.05)
    c.set_source_rgba(*K.rgb((120, 86, 90)))
    c.fill()
    # göz (badem, derin)
    kavisli(c, [(-92, -48), (-74, -58), (-58, -50), (-74, -42)], [0.2, 0.1, 0.2, 0.1])
    renk = {"sari": (240, 196, 70), "kirmizi": (255, 54, 44)}[goz]
    doldur(c, renk, OUT, 2.0)
    elips(c, -74, -50, 2.6, 5.4)
    c.set_source_rgba(0.04, 0.02, 0.02, 1)
    c.fill()
    cizgi(c, [(-102, -56), (-76, -68), (-52, -58)], OUT, 3.4)   # kaş çıkıntısı
    if yara:
        cizgi(c, [(-104, -90), (-76, -50), (-54, -14)], (196, 120, 120), 5, 1.0, False)
        cizgi(c, [(-104, -90), (-76, -50), (-54, -14)], OUT, 1.4, 0.8, False)


def goz_yerel():
    return (-74, -50)


def kurt3_parcalar(ox, oy, s=1.0, P=None, goz="sari", ters=False, yara=False, w=K.W, h=K.H):
    P = P or poz("dur")
    j = iskelet(P)

    def L(fn):
        def f(c):
            c.translate(ox, oy)
            c.scale(-s if ters else s, s)
            fn(c)
        return K.ciz(f, w, h)

    def bas(c):
        c.translate(*j["bas0"])
        c.rotate(-math.radians(j["bas_aci"]))
        _bas(c, P, goz, yara)

    R = lambda r: max(4, r * s)
    return [
        ("uzak_bacak", L(lambda c: (_on_bacak(c, j, "2", KURK_D), _arka_bacak(c, j, "2", KURK_D))), 0, R(18)),
        ("kuyruk", L(lambda c: _kuyruk(c, j, P)), 1, R(20)),
        ("govde", L(lambda c: _govde(c, j, P)), 1, R(60)),
        ("yakin_bacak", L(lambda c: (_on_bacak(c, j, "", KURK), _arka_bacak(c, j, "", KURK))), 1, R(22)),
        ("boyun", L(lambda c: _boyun(c, j, P)), 1, R(44)),
        ("bas", L(bas), 1, R(34)),
    ]


def goz_konumu(ox, oy, s=1.0, P=None, ters=False):
    P = P or poz("dur")
    j = iskelet(P)
    a = -math.radians(j["bas_aci"])
    gx, gy = goz_yerel()
    x = j["bas0"][0] + gx * math.cos(a) - gy * math.sin(a)
    y = j["bas0"][1] + gx * math.sin(a) + gy * math.cos(a)
    return ox + (-x if ters else x) * s, oy + y * s
