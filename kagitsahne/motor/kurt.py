"""Kurt v2: profilden (sola bakan) eğrisel kâğıt kukla.

Yerel koordinat: gövde merkezi (0,0); ölçek 1.0'da burundan kuyruğa ~620 px.
pozlar: "dur" (hırlayarak bekler), "sinsi" (çömelmiş, başı aşağıda), "atil" (sıçrama), "uluma"
kurt_parcalar(...) -> [(ad, katman, gölge)] arkadan öne.
"""
import math
import kagit as K
from kagit import egri, kavisli, boru, doldur, cizgi, daire, elips

KURK = (78, 82, 98)
KURK_D = (52, 54, 68)
KURK_L = (120, 122, 136)
KONTUR = (18, 14, 20)
DIS = (236, 230, 214)
DAMAK = (120, 30, 40)

ON_DUR = [[(-118, 0), (-124, 92), (-128, 170), (-142, 200)], [(-90, 4), (-92, 96), (-94, 172), (-108, 200)]]
ARKA_DUR = [[(146, -6), (120, 86), (172, 140), (164, 200)], [(170, -4), (146, 88), (198, 142), (192, 200)]]
POZ = {
    "dur": dict(govde=0.0, bas=(0, 0, 0.0), agiz=0.35, on=ON_DUR, arka=ARKA_DUR,
                kuyruk=[(190, -50), (250, 0), (262, 80)]),
    "sinsi": dict(govde=0.05, bas=(-8, 34, -0.2), agiz=0.55,
                  on=[[(-118, 0), (-150, 76), (-150, 150), (-166, 176)], [(-90, 4), (-114, 82), (-114, 156), (-130, 180)]],
                  arka=[[(146, -6), (110, 74), (176, 118), (166, 176)], [(170, -4), (136, 76), (202, 120), (194, 180)]],
                  kuyruk=[(190, -50), (260, -10), (300, 40)]),
    "atil": dict(govde=-0.16, bas=(-6, -4, 0.1), agiz=1.0,
                 on=[[(-118, 0), (-190, 36), (-262, 34), (-304, 22)], [(-90, 4), (-170, 56), (-240, 62), (-282, 56)]],
                 arka=[[(146, -6), (204, 56), (274, 76), (334, 92)], [(170, -4), (232, 44), (300, 58), (356, 66)]],
                 kuyruk=[(190, -50), (270, -70), (350, -60)]),
    "uluma": dict(govde=-0.1, bas=(14, -30, 0.72), agiz=0.8, on=ON_DUR, arka=ARKA_DUR,
                  kuyruk=[(190, -50), (240, 30), (236, 110)]),
}


def _bacak(c, pts, renk, arka=False):
    if arka:  # güçlü uyluk
        x, y = pts[0]
        elips(c, x - 6, y + 34, 58, 74, 0.25)
        doldur(c, renk, KONTUR, 2.4)
    egri(c, K.boru(pts, [62, 40, 28, 26] if not arka else [70, 46, 30, 26]))
    doldur(c, renk, KONTUR, 2.4)
    x, y = pts[-1]
    d = K.norm((pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]))
    elips(c, x + d[0] * 4 - 10, y + d[1] * 4 + 2, 24, 12, math.atan2(d[1], d[0]) - math.pi / 2)
    doldur(c, renk, KONTUR, 2.2)


def _kuyruk(c, pts):
    a, b, e = pts
    ust = []
    n = 9
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t * t * e[0]
        y = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t * t * e[1]
        ust.append((x, y))
    L, R = [], []
    for i, p in enumerate(ust):
        q = ust[min(i + 1, n)] if i < n else ust[i - 1]
        d = K.norm((q[0] - p[0], q[1] - p[1])) if i < n else K.norm((p[0] - q[0], p[1] - q[1]))
        nx, ny = -d[1], d[0]
        w = 34 * math.sin(math.pi * (0.15 + 0.8 * i / n)) + 6
        j = 1.25 if i % 2 else 1.0  # tüy uçları
        L.append((p[0] + nx * w * j, p[1] + ny * w * j))
        R.append((p[0] - nx * w * j, p[1] - ny * w * j))
    kavisli(c, L + [ust[-1]] + R[::-1], 0.04)
    doldur(c, KURK, KONTUR, 2.4)
    cizgi(c, ust[2:-1], KURK_D, 5, 0.8)


def _govde(c, poz):
    # kalın boyun
    egri(c, [(-120, -84), (-176, -118), (-222, -96), (-228, -40), (-196, 20), (-150, 40)])
    doldur(c, KURK, KONTUR, 2.6)
    pts = [(-150, -80), (-70, -94), (20, -86), (110, -82), (176, -66), (204, -24), (192, 22), (150, 40),
           (100, 26), (40, 22), (-30, 40), (-96, 66), (-150, 62), (-190, 24), (-196, -34)]
    egri(c, pts)
    doldur(c, KURK, KONTUR, 2.6)
    # açık renk göğüs/karın
    kavisli(c, [(-186, 20), (-150, 58), (-96, 64), (-30, 38), (-90, 40), (-150, 30)], 0.06)
    c.set_source_rgba(*K.rgb(KURK_L, 0.6))
    c.fill()
    # sırtta koyu eyer
    kavisli(c, [(-110, -84), (0, -92), (120, -82), (70, -60), (-30, -58)], 0.08)
    c.set_source_rgba(*K.rgb(KURK_D))
    c.fill()
    # yele: boyun ve göğüste sivri tüyler
    yele = [(-150, 56), (-196, 40), (-186, 22), (-226, 10), (-206, -8), (-240, -30), (-214, -46), (-236, -80),
            (-200, -82), (-206, -120), (-168, -100), (-150, -124), (-128, -90), (-150, -40), (-140, 10)]
    kavisli(c, yele, 0.05)
    doldur(c, KURK, KONTUR, 2.2)
    for p in [[(-196, -60), (-170, -40)], [(-200, -20), (-176, 0)], [(-180, 20), (-160, 34)]]:
        cizgi(c, p, KURK_D, 3, 0.8, False)
    for p in [[(-40, -50), (-10, -30)], [(40, -56), (70, -36)], [(120, -50), (140, -30)]]:
        cizgi(c, p, KURK_D, 3, 0.7, False)


def _bas(c, poz, goz="sari"):
    acik = poz["agiz"]
    # alt çene (açıklığa göre döner)
    c.save()
    c.translate(-250, -50)
    c.rotate(-0.42 * acik * -1)
    egri(c, [(-96, -6), (-40, 0), (40, 6), (58, 22), (-20, 30), (-80, 22)])
    doldur(c, KURK, KONTUR, 2.4)
    if acik > 0.2:
        for x in range(-84, 10, 16):  # alt dişler
            kavisli(c, [(x, 2), (x + 6, -12 * acik - 2), (x + 11, 2)], 0)
            doldur(c, DIS, KONTUR, 1.2)
    c.restore()
    if acik > 0.2:  # ağız içi
        egri(c, [(-345, -60), (-300, -54 + 18 * acik), (-250, -40 + 16 * acik), (-210, -40), (-250, -52)])
        doldur(c, DAMAK, KONTUR, 2.0)
    # kafa
    kafa = [(-168, -122), (-212, -150), (-262, -138), (-300, -110), (-346, -86), (-356, -68), (-342, -56),
            (-290, -50), (-250, -46), (-200, -40), (-160, -60)]
    egri(c, kafa)
    doldur(c, KURK, KONTUR, 2.6)
    # kulaklar
    kavisli(c, [(-236, -144), (-248, -204), (-210, -150)], [0.1, -0.06, 0])
    doldur(c, KURK_D, KONTUR, 2.2)
    kavisli(c, [(-210, -150), (-198, -212), (-174, -134)], [0.1, -0.08, 0])
    doldur(c, KURK, KONTUR, 2.2)
    kavisli(c, [(-204, -152), (-197, -192), (-184, -146)], 0.05)
    c.set_source_rgba(*K.rgb((130, 90, 96)))
    c.fill()
    # yanak tüyü + alın
    kavisli(c, [(-186, -60), (-216, -46), (-200, -70), (-226, -60), (-212, -86), (-176, -96)], 0.04)
    c.set_source_rgba(*K.rgb(KURK_L, 0.8))
    c.fill()
    cizgi(c, [(-300, -96), (-262, -114), (-226, -118)], KURK_D, 4, 0.9)
    # burun
    elips(c, -350, -76, 14, 10, -0.3)
    doldur(c, (14, 10, 14), KONTUR, 1.6)
    # üst dişler (hırlama)
    if acik > 0.2:
        for x in range(-336, -250, 16):
            kavisli(c, [(x, -54), (x + 6, -38 - 6 * acik), (x + 11, -54)], 0)
            doldur(c, DIS, KONTUR, 1.2)
        kavisli(c, [(-334, -56), (-324, -26 - 8 * acik), (-316, -55)], 0)  # köpek dişi
        doldur(c, DIS, KONTUR, 1.4)
    # burun kırışıkları
    for dx in (0, 12, 24):
        cizgi(c, [(-318 + dx, -98 + dx * 0.2), (-310 + dx, -88)], KONTUR, 2.0, 0.6, False)
    # göz (badem, kaşlı)
    kavisli(c, [(-280, -106), (-252, -116), (-238, -100), (-262, -96)], [0.2, 0.1, 0.2, 0.1])
    renk = {"sari": (255, 214, 80), "kirmizi": (255, 50, 50)}[goz]
    doldur(c, renk, KONTUR, 2.2)
    elips(c, -256, -104, 3.4, 7)
    c.set_source_rgba(0.05, 0.02, 0.02, 1)
    c.fill()
    cizgi(c, [(-290, -118), (-260, -126), (-232, -110)], KONTUR, 4.0)


def kurt_parcalar(ox, oy, s=1.0, poz="dur", goz="sari", ters=False, yara=False, w=K.W, h=K.H):
    P = POZ[poz]

    def L(fn):
        def f(c):
            c.translate(ox, oy)
            c.scale(-s if ters else s, s)
            c.rotate(P["govde"])
            fn(c)
        return K.ciz(f, w, h)

    def bas(c):
        bx, by, br = P["bas"]
        c.translate(-170 + bx, -70 + by)
        c.rotate(br)
        c.translate(170, 70)
        _bas(c, P, goz)
        if yara:  # Kızıl Diş: gözünden geçen yara izi
            cizgi(c, [(-290, -140), (-262, -104), (-236, -66)], (200, 120, 120), 5, 1.0, False)
            cizgi(c, [(-290, -140), (-262, -104), (-236, -66)], KONTUR, 1.6, 0.8, False)

    return [
        ("uzak_bacak", L(lambda c: [_bacak(c, P["on"][1], KURK_D), _bacak(c, P["arka"][1], KURK_D, True)]), 0),
        ("kuyruk", L(lambda c: _kuyruk(c, P["kuyruk"])), 1),
        ("govde", L(lambda c: _govde(c, P)), 1),
        ("yakin_bacak", L(lambda c: [_bacak(c, P["on"][0], KURK), _bacak(c, P["arka"][0], KURK, True)]), 1),
        ("bas", L(bas), 1),
    ]


def goz_konumu(ox, oy, s=1.0, poz="dur", ters=False):
    """Gözün ekran konumu (ışıltı katmanı için)."""
    P = POZ[poz]
    bx, by, br = P["bas"]
    x, y = -256 + 170, -104 + 70
    x, y = x * math.cos(br) - y * math.sin(br), x * math.sin(br) + y * math.cos(br)
    x, y = x - 170 + bx, y - 70 + by
    g = P["govde"]
    x, y = x * math.cos(g) - y * math.sin(g), x * math.sin(g) + y * math.cos(g)
    return ox + (-x if ters else x) * s, oy + y * s
