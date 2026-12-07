"""Gölge Haydut: Kayra'nın iskeletli kuklası (kayra3) üzerine renk takası + kukuleta, bez maske, sakal, yara izi.
Aynı iskelet olduğu için kılıç pozları, iki elle kavrayış, ışık ve gölge Kayra ile birebir aynı kalitede çalışır.

    with haydut.giy(maske=1.0): dizi.kayra_ciz(F, x, y, s, P, ...)
maske: 1 yüzde, 0 çeneye inmiş (yara izi + sakal görünür).
"""
import contextlib
import math

import kayra3 as K3
import kagit as K

RENK = dict(SKIN=(186, 138, 106), SKIN_D=(146, 100, 76), SKIN_L=(204, 160, 128), LIP=(146, 88, 78),
            HAIR=(24, 20, 20), HAIR_L=(58, 50, 48), TUNIC=(54, 52, 60), TUNIC_D=(36, 35, 42),
            PANTS=(44, 38, 40), PANTS_D=(32, 28, 30), BOOT=(38, 30, 26), BOOT_D=(26, 20, 18),
            BELT=(118, 28, 28), BRASS=(112, 106, 98), BANDAGE=(82, 62, 48), IRIS=(64, 44, 30))
KUKULETA = (34, 32, 40)
KUKULETA_D = (20, 19, 25)
MASKE = (46, 44, 52)
_DURUM = {"maske": 1.0}


def _kukuleta(c, tt, P):
    """Saç katmanının yerine: kukuleta + sakal + yara + maske (baş koordinatı, yüz -x yönünde)."""
    m = _DURUM["maske"]
    sall = math.sin(tt * 2.1) * 2
    # sakal (maske inince görünür): çenede kirli sakal + keçi sakalı + bıyık
    K3.egri(c, [(-50, 30), (-30, 34), (0, 30), (40, 20), (60, 34), (50, 62), (24, 86), (-10, 98), (-36, 92),
                (-50, 74), (-56, 52)])
    c.set_source_rgba(*K.rgb((52, 38, 34), 0.5)); c.fill()
    K3.egri(c, [(-52, 58), (-38, 62), (-24, 60), (-18, 78), (-28, 100), (-42, 104), (-54, 88)])
    K3.doldur(c, (36, 26, 24), (18, 12, 10), 1.2, 0.95)
    K3.egri(c, [(-62, 36), (-48, 32), (-30, 36), (-22, 44), (-34, 40), (-48, 40), (-60, 44)])
    K3.doldur(c, (36, 26, 24), (18, 12, 10), 1.0, 0.95)
    # yara izi: kaşın üstünden yanağa, gözün üstünden geçer
    K3.cizgi(c, [(-36, -46), (-24, -20), (-12, 10), (-4, 26)], (120, 50, 48), 3.6, 0.95, False)
    K3.cizgi(c, [(-34, -44), (-22, -18), (-10, 12)], (220, 150, 130), 1.4, 0.6, False)
    for (x, y) in ((-31, -36), (-21, -12), (-11, 12)):
        K3.cizgi(c, [(x - 5, y + 2), (x + 5, y - 2)], (120, 50, 48), 1.6, 0.8, False)
    # kukuleta: başı saran kumaş, yüz açıklığı önde; arkada boyuna dökülür
    K3.egri(c, [(-58, -60), (-46, -104), (-14, -132), (26, -136), (66, -118), (96, -84), (108, -30),
                (110 + sall, 40), (104 + sall, 120), (70, 140), (40, 118), (60, 70), (70, 20), (64, -30),
                (40, -78), (0, -92), (-36, -86), (-62, -50)])
    K3.doldur(c, KUKULETA, (12, 10, 14), 2.2)
    K3.cizgi(c, [(-56, -58), (-40, -94), (-10, -110), (26, -112)], KUKULETA_D, 7, 0.9, False)   # kenar kalınlığı
    K3.cizgi(c, [(20, -122), (60, -100), (84, -60), (92, 0)], (70, 66, 80), 3, 0.5, False)       # tepe parlaklığı
    for p in ([(70, -40), (82, 20), (88, 90)], [(50, 30), (60, 90), (66, 128)]):                  # kıvrımlar
        K3.cizgi(c, p, KUKULETA_D, 3, 0.8, False)
    # maske: burun üstünden çeneye; m=0 iken boyna kayar
    dy = (1 - m) * 74
    c.save()
    c.translate(0, dy)
    K3.egri(c, [(-74, 6), (-58, -2), (-30, 0), (10, 4), (66, 14), (74, 44), (60, 80), (30, 108), (-6, 116),
                (-34, 106), (-56, 84), (-70, 54), (-78, 26)])
    K3.doldur(c, MASKE, (14, 12, 16), 2.0)
    for p in ([(-60, 30), (-20, 34), (30, 44)], [(-56, 62), (-10, 70), (40, 72)], [(-34, 92), (0, 98), (30, 92)]):
        K3.cizgi(c, p, (28, 26, 32), 2.6, 0.9, False)
    K3.cizgi(c, [(-70, 8), (-30, 4), (20, 10), (62, 18)], (90, 88, 100), 2.0, 0.6, False)   # üst kenar ışığı
    c.restore()


def _govde_ek(orj):
    def f(c, j, P, tt):
        orj(c, j, P, tt)
        T = j["T"]
        K3.kavisli(c, [T(24, -178), T(78, -180), T(80, -122), T(26, -120)], 0.05)    # Kayra'nın yamasını ört
        K3.doldur(c, RENK["TUNIC"], None)
        K3.cizgi(c, [T(30, -250), T(40, -190)], RENK["TUNIC_D"], 3.0, 0.8)
        # çapraz kılıç kayışı (yamanın üstünü örter) + deri yelek kenarı
        K3.kavisli(c, [T(66, -GOV + 16), T(90, -GOV + 40), T(-60, -20), T(-84, -40)], 0.02)
        K3.doldur(c, (66, 46, 34), (24, 16, 12), 1.8)
        for f_ in (0.25, 0.5, 0.75):
            x = 78 + (-72 - 78) * f_
            y = (-GOV + 28) + (-30 - (-GOV + 28)) * f_
            K3.daire(c, *T(x, y), 4.5)
            c.set_source_rgba(*K.rgb((150, 140, 120)))
            c.fill()
        K3.cizgi(c, [T(-40, -GOV + 30), T(-30, -120), T(-24, -40)], (30, 28, 34), 4, 0.8, False)
    return f


GOV = 0
KOL = (52, 50, 58)
KOL_D = (36, 35, 42)


def _kol_ek(orj):
    def f(c, j, P, t, uzak, bandaj=False):     # uzun kollu: kol ten değil kumaş, eller çıplak
        s0, s1 = K3.SKIN, K3.SKIN_D
        K3.SKIN, K3.SKIN_D = KOL, KOL_D
        try:
            orj(c, j, P, t, uzak, bandaj)
        finally:
            K3.SKIN, K3.SKIN_D = s0, s1
    return f


@contextlib.contextmanager
def giy(maske=1.0):
    global GOV
    GOV = K3.GOVDE
    eski = {k: getattr(K3, k) for k in RENK}
    eski_sac, eski_gov, eski_kol = K3._sac3_p, K3._govde, K3._kol
    _DURUM["maske"] = max(0.0, min(1.0, maske))
    _DURUM["aktif"] = True
    try:
        for k, v in RENK.items():
            setattr(K3, k, v)
        K3._sac3_p = _kukuleta
        K3._govde = _govde_ek(eski_gov)
        K3._kol = _kol_ek(eski_kol)
        yield
    finally:
        for k, v in eski.items():
            setattr(K3, k, v)
        K3._sac3_p, K3._govde, K3._kol = eski_sac, eski_gov, eski_kol
        _DURUM["aktif"] = False
