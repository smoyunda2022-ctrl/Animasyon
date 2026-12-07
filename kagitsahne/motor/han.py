"""Han (Bölüm 6+): kalabalık için yan profil insan kuklası, eylem döngüleri, masa/eşya, mekânlar.

Kukla yerel koordinatı: kalça (oturan) ya da ayak ortası (ayakta) = (0, 0), yüz +x yönüne bakar, yukarı -y.
s = ölçek (1 -> oturan kişide kalça-baş tepesi ~ 430 px). yon = +1 sağa, -1 sola bakar.

Kullanım (cairo bağlamı c içinde, K.ciz(fn) ile):
    P = eylem("yemek", t, faz, kisi)          # eylem pozunu hesapla
    kisi_arka(c, x, y, s, yon, kisi, P, sis)  # uzak kol + bacaklar + gövde + baş
    masa_ciz(...)                              # (oturuyorsa) masa üstte
    kisi_on(c, x, y, s, yon, kisi, P, sis)    # yakın kol + eldeki eşya
"""
import functools
import math
import random

import numpy as np

import kagit as K
from kagit import egri, kavisli, boru, daire, elips

OUT = (46, 32, 28)
SIS = (58, 36, 30)            # han içi pus rengi (uzak masalar buna karışır)
ATES = (255, 150, 70)


def mix(c1, c2, f):
    return tuple(int(a * (1 - f) + b * f) for a, b in zip(c1, c2))


def kar(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def rgba(c, a=1.0):
    return (c[0] / 255, c[1] / 255, c[2] / 255, a)


def fill(c, col, out=OUT, lw=2.0, a=1.0, golge=None):
    """golge=(x0, x1): x0 tarafı koyu, x1 tarafı aydınlık hacim gölgesi (yerel koordinat)."""
    c.set_source_rgba(*rgba(col, a))
    if golge is not None:
        c.fill_preserve()
        g = K.cairo.LinearGradient(golge[0], 0, golge[1], 0)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.32 * a); g.add_color_stop_rgba(0.55, 0, 0, 0, 0.0)
        g.add_color_stop_rgba(1, 1, 0.8, 0.55, 0.10 * a)
        c.set_source(g)
    if out is None:
        c.fill()
        return
    c.fill_preserve()
    c.set_source_rgba(*rgba(out, 0.9 * a))
    c.set_line_width(lw)
    c.stroke()


def rot(p, a, o=(0, 0)):
    ca, sa = math.cos(a), math.sin(a)
    return (o[0] + p[0] * ca - p[1] * sa, o[1] + p[0] * sa + p[1] * ca)


def lerp(a, b, f):
    return a + (b - a) * f


def lerp2(p, q, f):
    return (lerp(p[0], q[0], f), lerp(p[1], q[1], f))


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a))) if b > a else float(t >= a)


def ik(o, h, l1, l2, dirsek=1):
    """İki kemik: omuz o, el hedefi h -> dirsek noktası, (kısaltılmış) el. dirsek=+1 aşağı bükülür."""
    dx, dy = h[0] - o[0], h[1] - o[1]
    d = max(1e-3, math.hypot(dx, dy))
    if d > l1 + l2 - 1:
        f = (l1 + l2 - 1) / d
        h = (o[0] + dx * f, o[1] + dy * f)
        dx, dy, d = dx * f, dy * f, l1 + l2 - 1
    a = (l1 * l1 + d * d - l2 * l2) / (2 * d)
    hh = math.sqrt(max(0.0, l1 * l1 - a * a))
    mx, my = o[0] + dx * a / d, o[1] + dy * a / d
    # dik yön: dirsek aşağı/geri
    px, py = -dy / d, dx / d
    if py * dirsek < 0:
        px, py = -px, -py
    return (mx + px * hh, my + py * hh), h


# ================================================================ kişiler (12 + hancı + kemancı)
KISILER = {
    # ad: ten, saç rengi, saç, sakal, giysi, giysi2 (yaka/kemer), göbek, yaş izi
    "demirci":  dict(ten=(206, 150, 112), sac=(40, 30, 26), stil="kisa", sakal="sakal", giysi=(96, 70, 56),
                     giysi2=(60, 44, 36), gobek=0.6, omuz=1.18, onluk=(70, 60, 52)),
    "haydut":   dict(ten=(196, 146, 112), sac=(34, 28, 26), stil="kukuleta", sakal="sakal", giysi=(46, 44, 50),
                     giysi2=(112, 34, 34), gobek=0.05, omuz=1.12, kukuleta=(30, 28, 34), maske=(40, 38, 44),
                     yara_iz=True),
    "avci":     dict(ten=(222, 176, 140), sac=(110, 66, 36), stil="kukuleta", sakal="keci", giysi=(70, 92, 62),
                     giysi2=(48, 64, 44), gobek=0.1, omuz=1.0, kukuleta=(64, 84, 56)),
    "kadin1":   dict(ten=(236, 192, 160), sac=(150, 70, 40), stil="topuz", sakal="yok", giysi=(150, 64, 60),
                     giysi2=(220, 200, 170), gobek=0.05, omuz=0.88, kadin=True),
    "yasli":    dict(ten=(214, 168, 136), sac=(200, 200, 196), stil="kel", sakal="uzun", giysi=(92, 82, 110),
                     giysi2=(62, 56, 76), gobek=0.3, omuz=0.95),
    "asker":    dict(ten=(198, 146, 110), sac=(30, 24, 22), stil="kisa", sakal="biyik", giysi=(120, 120, 128),
                     giysi2=(150, 40, 36), gobek=0.2, omuz=1.12, zirh=True),
    "tuccar":   dict(ten=(228, 184, 150), sac=(80, 50, 30), stil="sapka", sakal="biyik", giysi=(40, 70, 110),
                     giysi2=(200, 160, 70), gobek=0.8, omuz=1.05, sapka=(70, 40, 30)),
    "kadin2":   dict(ten=(196, 140, 104), sac=(30, 22, 20), stil="uzun", sakal="yok", giysi=(70, 110, 120),
                     giysi2=(220, 210, 190), gobek=0.0, omuz=0.86, kadin=True),
    "genc":     dict(ten=(232, 190, 156), sac=(190, 150, 80), stil="kisa", sakal="yok", giysi=(160, 120, 70),
                     giysi2=(100, 70, 40), gobek=0.0, omuz=0.95),
    "ciftci":   dict(ten=(204, 156, 118), sac=(120, 90, 60), stil="sapka", sakal="sakal", giysi=(130, 110, 80),
                     giysi2=(90, 70, 50), gobek=0.5, omuz=1.08, sapka=(150, 120, 70)),
    "buyucu":   dict(ten=(226, 186, 156), sac=(90, 90, 96), stil="kukuleta", sakal="uzun", giysi=(80, 50, 100),
                     giysi2=(190, 160, 80), gobek=0.1, omuz=0.95, kukuleta=(70, 44, 90)),
    "denizci":  dict(ten=(190, 136, 100), sac=(60, 40, 30), stil="bandana", sakal="sakal", giysi=(200, 196, 180),
                     giysi2=(50, 70, 120), gobek=0.3, omuz=1.1, bandana=(170, 40, 40)),
    "ogrenci":  dict(ten=(236, 200, 170), sac=(60, 40, 30), stil="kisa", sakal="yok", giysi=(110, 60, 50),
                     giysi2=(220, 210, 180), gobek=0.0, omuz=0.9),
    "kemanci":  dict(ten=(220, 170, 130), sac=(140, 60, 30), stil="uzun", sakal="keci", giysi=(150, 40, 50),
                     giysi2=(230, 190, 90), gobek=0.0, omuz=0.95),
    "hanci":    dict(ten=(222, 160, 124), sac=(70, 50, 40), stil="kel", sakal="biyik_kalin", giysi=(196, 176, 140),
                     giysi2=(110, 76, 50), gobek=1.0, omuz=1.2, onluk=(226, 218, 196)),
    # Umay (B2 paleti): sarı örgülü saç, çil, mavi göz, yeşil elbise + beyaz önlük
    "umay":     dict(ten=(236, 196, 164), sac=(226, 186, 110), stil="orgu", sakal="yok", giysi=(92, 128, 104),
                     giysi2=(236, 228, 206), gobek=0.0, omuz=0.8, kadin=True, etek=(92, 128, 104),
                     onluk=(236, 228, 206), cil=True, goz_renk=(80, 120, 150), kurdele=(180, 60, 70)),
}


# ================================================================ eylemler
def _poz(**k):
    P = dict(egim=0.0, bas=0.0, dy=0.0, agiz=0.0, goz=1.0, yakin=(150, -150), uzak=(130, -150),
             yakin_es=None, uzak_es=None, kupa_aci=0.0, uzak_kupa_aci=0.0, cigne=0.0, ayakta=False,
             adim=None, kas=0.0)
    P.update(k)
    return P


def bas_merkez(P, s_kisi=None):
    """Kalçaya göre baş merkezi ve ağız noktası (yerel, sağa bakan)."""
    e = math.radians(P["egim"])
    boy = 300 if not P.get("ayakta") else 300
    taban = (0, -P.get("kalca_y", 0)) if P.get("ayakta") else (0, 0)
    N = rot((6, -boy), e, (taban[0], taban[1] + P["dy"]))
    b = e + math.radians(P["bas"])
    Hc = rot((12, -78), b, N)
    agiz = rot((44, 30), b, Hc)
    return N, Hc, agiz, b


def eylem(ad, t, faz=0.0, masa_y=-130, uzaklik=150):
    """ad: yemek | icmek | tokus | ekmek | gul | konus | keman | sil | dinle | ayakta_icmek
    masa_y: masa üstü (kalçaya göre), uzaklik: tabağın kalçadan ileri uzaklığı."""
    u = t + faz
    tabak = (uzaklik, masa_y - 12)
    kupa_yer = (uzaklik - 40, masa_y - 30)
    blink = 0.0 if (u * 0.37 % 1.0) < 0.04 else 1.0
    if ad == "yemek":
        T = 3.0
        q = (u % T) / T
        kalk = ease(ramp(q, 0.08, 0.3)) * (1 - ease(ramp(q, 0.55, 0.78)))
        P = _poz(egim=6 + 8 * kalk, bas=6 - 4 * kalk, goz=blink)
        N, Hc, ag, b = bas_merkez(P)
        P["yakin"] = lerp2(tabak, (ag[0] + 14, ag[1] + 6), kalk)
        P["yakin_es"] = "kasik"
        P["kasik_aci"] = -0.3 + 0.9 * kalk
        P["agiz"] = 0.6 * ramp(q, 0.22, 0.3) * (1 - ramp(q, 0.34, 0.42))
        P["cigne"] = ramp(q, 0.42, 0.45) * (1 - ramp(q, 0.9, 1.0))
        P["uzak"] = (tabak[0] - 20, masa_y - 6)
        P["uzak_es"] = "ekmek"
        return P
    if ad in ("icmek", "tokus"):
        T = 4.2 if ad == "icmek" else 5.0
        q = (u % T) / T
        if ad == "tokus":
            ileri = ease(ramp(q, 0.05, 0.2)) * (1 - ease(ramp(q, 0.3, 0.42)))
            kalk = ease(ramp(q, 0.38, 0.5)) * (1 - ease(ramp(q, 0.72, 0.86)))
        else:
            ileri = 0.0
            kalk = ease(ramp(q, 0.1, 0.28)) * (1 - ease(ramp(q, 0.6, 0.8)))
        P = _poz(egim=4 - 10 * kalk + 8 * ileri, bas=-16 * kalk, goz=blink * (1 - 0.6 * kalk))
        N, Hc, ag, b = bas_merkez(P)
        orta = (uzaklik + 40, masa_y - 150)          # masanın ortası (tokuşturma noktası)
        h = lerp2(kupa_yer, (ag[0] + 30, ag[1] + 18), kalk)
        h = lerp2(h, orta, ileri)
        P["yakin"] = h
        P["yakin_es"] = "kupa"
        P["kupa_aci"] = 1.2 * kalk - 0.15 * ileri
        P["agiz"] = 0.35 * kalk
        P["uzak"] = (uzaklik - 10, masa_y - 4)
        P["tokus_an"] = (ad == "tokus") and 0.17 < q < 0.24
        P["dy"] = -4 * ileri
        return P
    if ad == "ekmek":
        T = 4.6
        q = (u % T) / T
        kopar = ease(ramp(q, 0.05, 0.25))
        bat = ease(ramp(q, 0.3, 0.45)) * (1 - ease(ramp(q, 0.5, 0.6)))
        ye = ease(ramp(q, 0.58, 0.72)) * (1 - ease(ramp(q, 0.85, 0.98)))
        P = _poz(egim=6 + 6 * bat, bas=4, goz=blink)
        N, Hc, ag, b = bas_merkez(P)
        g = (uzaklik - 40, masa_y - 70)
        y_ = lerp2((g[0] + 20, g[1]), tabak, bat)
        y_ = lerp2(y_, (ag[0] + 12, ag[1] + 8), ye)
        P["yakin"] = (y_[0] + 22 * kopar * (1 - bat - ye), y_[1])
        P["uzak"] = (g[0] - 26 * kopar, g[1] + 6)
        P["yakin_es"] = "ekmek_par"
        P["uzak_es"] = "ekmek"
        P["agiz"] = 0.5 * ramp(q, 0.66, 0.7) * (1 - ramp(q, 0.72, 0.76))
        P["cigne"] = ramp(q, 0.74, 0.76) * (1 - ramp(q, 0.97, 1.0))
        return P
    if ad == "gul":
        T = 3.6
        q = (u % T) / T
        g = math.sin(math.pi * ramp(q, 0.0, 0.55))
        sars = math.sin(u * 26) * g
        P = _poz(egim=-8 * g + 2, bas=-14 * g, agiz=0.25 + 0.55 * g * (0.6 + 0.4 * abs(sars)), dy=-5 * sars,
                 goz=0.25 if g > 0.3 else blink)
        vur = abs(math.sin(u * 7)) * g
        P["yakin"] = (uzaklik - 10, masa_y - 8 - 60 * vur)
        P["uzak"] = (60, -120)
        P["yakin_es"] = None
        P["kupa_aci"] = 0
        P["uzak_es"] = None
        return P
    if ad == "konus":
        T = 2.4
        q = (u % T) / T
        P = _poz(egim=4 + 3 * math.sin(u * 1.7), bas=3 * math.sin(u * 2.3), goz=blink,
                 agiz=0.15 + 0.35 * abs(math.sin(u * 11)) * (0.5 + 0.5 * math.sin(u * 1.3)))
        P["yakin"] = (uzaklik - 20 + 30 * math.sin(u * 2.1), masa_y - 110 - 50 * abs(math.sin(u * 1.6)))
        P["uzak"] = (uzaklik - 40, masa_y - 30)
        P["uzak_es"] = "kupa"
        return P
    if ad == "dinle":
        P = _poz(egim=8, bas=6 + 4 * math.sin(u * 0.9), goz=blink, agiz=0.0)
        N, Hc, ag, b = bas_merkez(P)
        P["yakin"] = (ag[0] + 10, ag[1] + 40)        # çene elde
        P["uzak"] = (uzaklik - 30, masa_y - 30)
        P["uzak_es"] = "kupa"
        return P
    if ad == "keman":
        P = _poz(ayakta=True, kalca_y=0, egim=-4 + 3 * math.sin(u * 1.4), bas=14 + 4 * math.sin(u * 1.4),
                 goz=0.4, agiz=0.05)
        N, Hc, ag, b = bas_merkez(P)
        cene = rot((0, 70), b, Hc)
        P["uzak"] = (cene[0] + 150, cene[1] + 26)       # sap tutan el
        yay = math.sin(u * 5.0)
        P["yakin"] = (cene[0] + 40 + 90 * yay, cene[1] + 70 + 20 * yay)
        P["yakin_es"] = "yay"
        P["uzak_es"] = "keman"
        P["keman_o"] = (cene[0] + 22, cene[1] + 18)
        P["adim"] = None
        return P
    if ad == "sil":                                   # hancı: kupayı bezle siler
        P = _poz(ayakta=True, kalca_y=0, egim=6, bas=10 + 3 * math.sin(u * 0.8), goz=blink)
        d = u * 6
        k_ = (150, -420)
        P["uzak"] = k_
        P["uzak_es"] = "kupa_bos"
        P["yakin"] = (k_[0] + 14 * math.cos(d), k_[1] - 30 + 10 * math.sin(d))
        P["yakin_es"] = "bez"
        P["uzak_kupa_aci"] = 0.3
        return P
    return _poz(goz=blink)


# ================================================================ çizim
def _kafa(c, k, P, sis, isik):
    """Baş, yerel: baş merkezi (0, 0), yüz +x."""
    ten = mix(k["ten"], SIS, sis)
    sac = mix(k["sac"], SIS, sis)
    ten_d = kar(ten, 0.82)
    stil = k["stil"]
    # arka saç (uzun / topuz)
    if stil == "uzun":
        c.move_to(-40, -50)
        c.curve_to(-80, 0, -70, 80, -40, 120)
        c.line_to(-10, 118); c.curve_to(-20, 60, -10, 10, 10, -40); c.close_path()
        fill(c, sac)
    if stil == "topuz":
        elips(c, -48, -46, 26, 24); fill(c, sac)
    if stil == "orgu":
        sal = P.get("orgu_dx", 0.0)
        for j in range(7):              # omuzdan sarkan örgü (boğum boğum)
            q = j / 6
            bx = -44 - 10 * q + sal * q * q
            by = -6 + 26 * j
            elips(c, bx, by, 17 - 4 * q, 16); fill(c, sac, lw=1.6)
            c.move_to(bx - 12, by - 6); c.curve_to(bx - 2, by + 2, bx + 6, by + 2, bx + 12, by - 8)
            c.set_source_rgba(*rgba(kar(sac, 0.7))); c.set_line_width(1.6); c.stroke()
        bx = -54 + sal
        c.rectangle(bx - 12, 168, 24, 12); fill(c, mix(k.get("kurdele", (180, 60, 70)), SIS, sis), lw=1.4)
        elips(c, bx, 196, 9, 16); fill(c, sac, lw=1.4)
    # boyun
    c.rectangle(-18, 40, 34, 46); fill(c, ten_d, None)
    # kafa
    c.move_to(-50, -10)
    c.curve_to(-52, -70, 30, -82, 50, -30)
    c.curve_to(54, -14, 56, 0, 58, 6)       # alın -> burun kökü
    c.line_to(74, 22); c.line_to(56, 28)    # burun
    c.curve_to(58, 34, 56, 40, 52, 44)      # dudaklar
    ac = P.get("agiz_now", 0.0)
    c.curve_to(50, 50 + 10 * ac, 52, 56 + 12 * ac, 44, 64 + 12 * ac)   # çene (ağız açıklığına göre iner)
    c.curve_to(20, 78 + 10 * ac, -30, 60, -50, -10)
    c.close_path()
    fill(c, ten, lw=2.2, golge=(-55, 60))
    # ateş kenar ışığı (yüz önü)
    if isik > 0:
        c.move_to(52, -30); c.curve_to(56, -10, 58, 4, 70, 22)
        c.set_source_rgba(*rgba(ATES, 0.55 * isik)); c.set_line_width(3); c.stroke()
    # ağız
    if ac > 0.05:
        elips(c, 50, 46 + 4 * ac, 6, 3 + 9 * ac); fill(c, (70, 30, 30), None)
    else:
        c.move_to(44, 46); c.line_to(54, 45)
        c.set_source_rgba(*rgba(kar(ten, 0.55))); c.set_line_width(2.2); c.stroke()
    # göz
    g = P.get("goz", 1.0)
    if g > 0.3 and k.get("goz_renk"):
        elips(c, 30, -6, 8, 7 * g); fill(c, (250, 246, 240), None)
        daire(c, 33, -6, 4.6); c.set_source_rgba(*rgba(k["goz_renk"])); c.fill()
        daire(c, 33.5, -6, 2.2); c.set_source_rgba(*rgba((20, 16, 14))); c.fill()
        daire(c, 31.5, -8, 1.3); c.set_source_rgba(1, 1, 1, 0.95); c.fill()
        c.move_to(22, -12); c.curve_to(28, -15, 36, -14, 40, -10)          # kirpik
        c.set_source_rgba(*rgba((40, 28, 22))); c.set_line_width(2.2); c.stroke()
    elif g > 0.3:
        elips(c, 30, -6, 7, 6 * g); fill(c, (250, 246, 240), None)
        daire(c, 33, -6, 3.6); c.set_source_rgba(*rgba((40, 28, 22))); c.fill()
    else:
        c.move_to(24, -5); c.line_to(37, -4)
        c.set_source_rgba(*rgba((40, 28, 22))); c.set_line_width(2.4); c.stroke()
    ke = P.get("kas_endise", 0.0)
    c.move_to(20, -20 + 2 * ke); c.curve_to(28, -26 - 2 * ke, 36, -25 - 4 * ke, 42, -20 - 6 * ke)       # kaş
    c.set_source_rgba(*rgba(kar(sac, 0.8) if stil != "kel" else kar(ten, 0.5))); c.set_line_width(4); c.stroke()
    if k.get("cil"):
        for cx_, cy_ in ((20, 10), (28, 14), (36, 11), (24, 18), (32, 19), (14, 15)):
            daire(c, cx_, cy_, 1.6); c.set_source_rgba(*rgba((200, 140, 110), 0.9)); c.fill()
        elips(c, 26, 22, 12, 6); c.set_source_rgba(*rgba((240, 160, 150), 0.45)); c.fill()
    gy = P.get("gozyasi", 0.0)
    if gy > 0:
        c.move_to(36, -1); c.curve_to(40, 14, 38, 20 + 30 * gy, 34, 26 + 40 * gy)
        c.set_source_rgba(0.7, 0.88, 1.0, 0.85); c.set_line_width(3.2); c.stroke()
        elips(c, 31, -1, 8, 3); c.set_source_rgba(0.75, 0.9, 1.0, 0.6 * min(1, gy * 2)); c.fill()
    # kulak
    elips(c, -8, 4, 11, 16); fill(c, ten_d, lw=1.6)
    # sakal / bıyık
    sk = k["sakal"]
    sk_c = mix(k["sac"] if stil != "kel" or sk != "uzun" else k["sac"], SIS, sis)
    if sk in ("sakal", "uzun"):
        boy = 40 if sk == "sakal" else 95
        c.move_to(-14, 20)
        c.curve_to(0, 40, 30, 52, 44, 52)
        c.curve_to(50, 60, 48, 60 + boy * 0.5, 36, 60 + boy)
        c.curve_to(10, 66 + boy * 0.6, -18, 50, -14, 20); c.close_path()
        fill(c, sk_c, lw=1.6)
    if sk in ("biyik", "biyik_kalin", "sakal", "uzun", "keci"):
        kal = 9 if sk == "biyik_kalin" else 5
        c.move_to(40, 40); c.curve_to(52, 34 - kal, 66, 36, 64, 46 + kal * 0.6)
        c.curve_to(56, 42, 48, 44, 40, 44); c.close_path()
        fill(c, sk_c, None)
    if sk == "keci":
        c.move_to(40, 58); c.curve_to(46, 70, 44, 84, 34, 92); c.curve_to(32, 80, 32, 68, 40, 58)
        fill(c, sk_c, None)
    # yüz izi (eski kesik) + bez maske (P["maske"] 1: takılı, 0: çenenin altına çekilmiş)
    if k.get("yara_iz"):
        c.move_to(18, -30); c.line_to(34, 8)
        c.set_source_rgba(*rgba(kar(ten, 0.6))); c.set_line_width(3.5); c.stroke()
        for q in range(3):
            c.move_to(20 + q * 6, -22 + q * 11); c.line_to(30 + q * 6, -24 + q * 11)
            c.set_line_width(2); c.stroke()
    if k.get("maske") is not None:
        m = P.get("maske", 1.0)
        mc = mix(k["maske"], SIS, sis)
        dy = (1 - m) * 72
        c.save(); c.translate(0, dy)
        sk_ = 1 - 0.25 * (1 - m)
        c.move_to(-22, 6); c.curve_to(10, 2, 50, 0, 62, 6)
        c.curve_to(72, 12, 82, 22, 76, 30 * sk_)
        c.curve_to(70, 52 * sk_, 60, 70 * sk_, 46, 82 * sk_)
        c.curve_to(10, 92 * sk_, -24, 70 * sk_, -22, 6); c.close_path()
        fill(c, mc, lw=2)
        for q in range(3):                         # kumaş kıvrımları
            c.move_to(-6 + q * 18, 18 + q * 6); c.curve_to(20 + q * 14, 30 + q * 10, 44, 40 + q * 10, 64 - q * 6, 34 + q * 12)
            c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(2.2); c.stroke()
        c.restore()
    # saç / başlık
    if stil == "kisa":
        c.move_to(-52, 4); c.curve_to(-60, -60, 10, -96, 48, -40)
        c.curve_to(30, -50, 0, -46, -16, -34); c.curve_to(-26, -20, -36, -4, -52, 4); c.close_path()
        fill(c, sac)
    elif stil == "uzun" or stil == "topuz" or stil == "orgu":
        c.move_to(-52, 10); c.curve_to(-60, -64, 14, -98, 50, -36)
        c.curve_to(26, -48, -4, -40, -20, -30); c.curve_to(-30, -10, -38, 10, -52, 10); c.close_path()
        fill(c, sac)
    elif stil == "kel":
        c.move_to(-50, 0); c.curve_to(-48, -20, -30, -30, -20, -24); c.line_to(-26, 10); c.close_path()
        fill(c, sac, None)
        c.move_to(-30, -50); c.curve_to(-10, -66, 20, -66, 36, -52)
        c.set_source_rgba(1, 0.95, 0.85, 0.25); c.set_line_width(5); c.stroke()      # kel parıltısı
    elif stil == "kukuleta":
        kc = mix(k["kukuleta"], SIS, sis)
        c.move_to(-62, 70); c.curve_to(-80, -40, -20, -110, 40, -72)
        c.curve_to(62, -50, 66, -20, 58, -6); c.curve_to(40, -40, 0, -50, -24, -20)
        c.curve_to(-40, 10, -30, 50, -10, 80); c.close_path()
        fill(c, kc)
    elif stil == "sapka":
        sc_ = mix(k["sapka"], SIS, sis)
        c.move_to(-52, 4); c.curve_to(-60, -40, 0, -70, 44, -36); c.line_to(-52, 4); fill(c, sac)
        c.move_to(-80, -36); c.curve_to(-20, -50, 40, -52, 86, -34); c.curve_to(40, -26, -30, -24, -80, -36)
        fill(c, sc_)
        c.move_to(-44, -42); c.curve_to(-44, -96, 30, -100, 38, -44); c.close_path(); fill(c, sc_)
        c.rectangle(-44, -54, 82, 10); fill(c, kar(sc_, 0.6), None)
    elif stil == "bandana":
        bc = mix(k["bandana"], SIS, sis)
        c.move_to(-52, 0); c.curve_to(-58, -64, 14, -96, 50, -34); c.curve_to(20, -40, -20, -30, -52, 0)
        fill(c, bc)
        c.move_to(-50, -6); c.line_to(-80, 10); c.line_to(-70, 26); c.close_path(); fill(c, bc)


def _govde(c, k, P, sis, isik, ayakta):
    """Gövde yerel: kalça (0,0) -> boyun (6,-300). Önden göbek çıkıntısı."""
    gi = mix(k["giysi"], SIS, sis)
    g2 = mix(k["giysi2"], SIS, sis)
    gb = 70 * k["gobek"]
    om = 58 * k["omuz"]
    alt = 300 if ayakta else 0
    c.move_to(-50, 10)
    c.curve_to(-62, -100, -66, -220, -om, -270)
    c.curve_to(-30, -306, 30, -306, om, -270)
    c.curve_to(58 + gb * 0.4, -220, 56 + gb, -140, 54 + gb * 0.7, -70)
    c.curve_to(52, -20, 50, 0, 46, 14)
    c.close_path()
    fill(c, gi, lw=2.4, golge=(-60, 60 + gb))
    # gövde gölgesi (arka kenar)
    c.move_to(-50, 10); c.curve_to(-62, -100, -66, -220, -om, -270); c.line_to(-om + 26, -262)
    c.curve_to(-40, -200, -36, -100, -26, 10); c.close_path()
    c.set_source_rgba(0, 0, 0, 0.18); c.fill()
    if isik > 0:
        c.move_to(om, -270); c.curve_to(58 + gb * 0.4, -220, 56 + gb, -140, 54 + gb * 0.7, -70)
        c.set_source_rgba(*rgba(ATES, 0.45 * isik)); c.set_line_width(4); c.stroke()
    # yaka
    c.move_to(-20, -294); c.curve_to(0, -270, 20, -270, 34, -292)
    c.set_source_rgba(*rgba(g2)); c.set_line_width(8); c.stroke()
    # kemer
    c.move_to(-56, -60); c.curve_to(0, -50, 40, -50, 56 + gb * 0.7, -64)
    c.set_source_rgba(*rgba(g2)); c.set_line_width(14); c.stroke()
    if k.get("etek"):
        ec = mix(k["etek"], SIS, sis)
        dal = P.get("etek_dx", 0.0)
        hem = 130 if ayakta else 30
        c.move_to(-58, -70); c.curve_to(-70, -10, -86 + dal, hem - 30, -96 + dal, hem)
        c.curve_to(-30, hem + 14, 50, hem + 14, 110 + dal, hem)
        c.curve_to(96 + dal, hem - 40, 70, -20, 58, -70); c.close_path()
        fill(c, ec, lw=2.2, golge=(-90, 110))
        for xx in (-50, -10, 30, 70):
            c.move_to(xx * 0.6, -50); c.curve_to(xx * 0.8, 0, xx + dal * 0.5, hem - 40, xx * 1.1 + dal, hem + 6)
            c.set_source_rgba(0, 0, 0, 0.12); c.set_line_width(2.4); c.stroke()
    if k.get("onluk"):
        oc = mix(k["onluk"], SIS, sis)
        c.move_to(20, -190); c.curve_to(56 + gb, -170, 70 + gb, -60, 64 + gb * 0.6, 90 if ayakta else 20)
        c.line_to(10, 100 if ayakta else 24); c.close_path(); fill(c, oc, lw=1.8)
    if k.get("zirh"):
        c.move_to(-40, -250); c.curve_to(0, -290, 40, -280, 56, -240); c.curve_to(50, -180, 30, -150, -30, -160)
        c.close_path(); fill(c, mix((150, 154, 164), SIS, sis), lw=1.8)
        c.move_to(-30, -240); c.curve_to(0, -260, 30, -250, 44, -230)
        c.set_source_rgba(1, 1, 1, 0.3); c.set_line_width(4); c.stroke()


def _bacaklar(c, k, P, sis, ayakta, t):
    pc = mix(kar(k["giysi2"], 0.7) if not k.get("kadin") else kar(k["giysi"], 0.8), SIS, sis)
    bot = mix((54, 38, 30), SIS, sis)
    if not ayakta:
        for dx, dk in ((14, 0.85), (0, 1.0)):
            col = kar(pc, dk)
            egri(c, boru([(dx, -6), (dx + 80, -4), (dx + 150, 0)], [52, 48, 44])); fill(c, col)
            egri(c, boru([(dx + 150, 0), (dx + 154, 80), (dx + 150, 150)], [42, 38, 34])); fill(c, col)
            c.move_to(dx + 130, 140); c.line_to(dx + 196, 144); c.line_to(dx + 196, 162); c.line_to(dx + 128, 162)
            c.close_path(); fill(c, bot)
        return
    adim = P.get("adim")
    for i, ofs in ((0, math.pi), (1, 0.0)):
        dk = 0.82 if i == 0 else 1.0
        if adim is None:
            a1, a2 = (6 if i else -4), 0
        else:
            w = 2 * math.pi * adim + ofs
            a1 = 24 * math.sin(w)
            a2 = 30 * max(0.0, math.sin(w + 1.2))
        hip = (0, -300 + 300)
        kn = rot((0, 150), math.radians(-a1), (0, -150 + 0))
        an = rot((0, 150), math.radians(-a1 + a2), kn)
        col = kar(pc, dk)
        egri(c, boru([(0, -150), kn], [50, 44])); fill(c, col)
        egri(c, boru([kn, an], [42, 36])); fill(c, col)
        c.move_to(an[0] - 16, an[1] - 10); c.line_to(an[0] + 40, an[1] - 4); c.line_to(an[0] + 40, an[1] + 10)
        c.line_to(an[0] - 18, an[1] + 10); c.close_path(); fill(c, kar(bot, dk))


def _es(c, ad, x, y, a, sis, t, P=None):
    """Eldeki eşya: (x, y) el; a: açı."""
    c.save(); c.translate(x, y); c.rotate(a)
    if ad == "kupa" or ad == "kupa_bos":
        tah = mix((126, 84, 48), SIS, sis)
        c.rectangle(-6, -60, 48, 64); fill(c, tah, lw=2.2)
        for xx in (6, 20, 32):
            c.move_to(xx - 6, -58); c.line_to(xx - 6, 2)
            c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(2); c.stroke()
        c.rectangle(-8, -50, 52, 6); fill(c, mix((90, 90, 96), SIS, sis), None)
        c.rectangle(-8, -12, 52, 6); fill(c, mix((90, 90, 96), SIS, sis), None)
        c.move_to(-6, -48); c.curve_to(-30, -48, -30, -14, -6, -14)
        c.set_source_rgba(*rgba(tah)); c.set_line_width(8); c.stroke()
        if ad == "kupa":
            c.move_to(-8, -60); c.curve_to(0, -74, 14, -70, 20, -72); c.curve_to(30, -76, 44, -70, 44, -60)
            c.close_path(); fill(c, mix((250, 244, 226), SIS, sis), lw=1.4)
    elif ad == "kasik":
        c.move_to(0, 0); c.line_to(44, -10)
        c.set_source_rgba(*rgba(mix((180, 170, 160), SIS, sis))); c.set_line_width(5); c.stroke()
        elips(c, 52, -12, 12, 7); fill(c, mix((190, 180, 170), SIS, sis), lw=1.4)
    elif ad == "ekmek":
        elips(c, 6, -8, 30, 18); fill(c, mix((196, 140, 70), SIS, sis), lw=1.8)
        for xx in (-8, 6, 20):
            c.move_to(xx, -20); c.line_to(xx + 6, -12)
            c.set_source_rgba(*rgba(mix((150, 96, 40), SIS, sis))); c.set_line_width(2); c.stroke()
    elif ad == "ekmek_par":
        elips(c, 6, -4, 14, 11); fill(c, mix((214, 170, 100), SIS, sis), lw=1.4)
    elif ad == "bez":
        c.move_to(-14, -10); c.curve_to(4, -24, 24, -10, 18, 10); c.curve_to(4, 30, -20, 16, -14, -10)
        fill(c, mix((232, 228, 214), SIS, sis), lw=1.4)
    elif ad == "yay":
        c.move_to(-60, 30); c.line_to(170, -60)
        c.set_source_rgba(*rgba(mix((80, 50, 30), SIS, sis))); c.set_line_width(4); c.stroke()
        c.move_to(-56, 34); c.line_to(170, -54)
        c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(1.2); c.stroke()
    elif ad == "sikke":
        daire(c, 0, -6, 10); fill(c, (236, 186, 60), lw=1.4)
        c.move_to(-5, -10); c.line_to(4, -2); c.set_source_rgba(1, 1, 0.8, 0.8); c.set_line_width(2); c.stroke()
    c.restore()


def _keman(c, P, sis):
    if "keman_o" not in P:
        return
    ox, oy = P["keman_o"]
    ux, uy = P["uzak"]
    a = math.atan2(uy - oy, ux - ox)
    c.save(); c.translate(ox, oy); c.rotate(a)
    gv = mix((150, 70, 30), SIS, sis)
    c.move_to(0, -26); c.curve_to(30, -34, 40, -14, 50, -18); c.curve_to(70, -30, 90, -20, 96, 0)
    c.curve_to(90, 20, 70, 30, 50, 18); c.curve_to(40, 14, 30, 34, 0, 26); c.curve_to(-14, 10, -14, -10, 0, -26)
    fill(c, gv, lw=2)
    c.rectangle(96, -6, 90, 12); fill(c, mix((40, 26, 20), SIS, sis), lw=1.4)
    elips(c, 196, 0, 12, 9); fill(c, mix((40, 26, 20), SIS, sis), lw=1.4)
    for yy in (-4, 0, 4):
        c.move_to(10, yy); c.line_to(190, yy * 0.4)
        c.set_source_rgba(1, 1, 0.9, 0.4); c.set_line_width(1); c.stroke()
    c.restore()


def _kol(c, k, P, sis, yakin, ayakta):
    N, Hc, ag, b = bas_merkez(P)
    e = math.radians(P["egim"])
    om = rot((8 if yakin else -4, -262), e, (0, P["dy"]))
    hedef = P["yakin"] if yakin else P["uzak"]
    l1, l2 = 128 * k["omuz"] ** 0.3, 118
    dz, el = ik(om, hedef, l1, l2, dirsek=1)
    gi = mix(k["giysi"], SIS, sis)
    ten = mix(k["ten"], SIS, sis)
    if not yakin:
        gi, ten = kar(gi, 0.78), kar(ten, 0.8)
    egri(c, boru([om, dz], [54 * k["omuz"], 44])); fill(c, gi, lw=2, golge=(om[0] - 30, om[0] + 30))
    egri(c, boru([dz, el], [42, 34])); fill(c, gi, lw=2, golge=(dz[0] - 25, dz[0] + 25))
    elips(c, el[0], el[1], 18, 16); fill(c, ten, lw=1.8)
    es = P["yakin_es"] if yakin else P["uzak_es"]
    if es:
        if es in ("kupa", "kupa_bos"):
            aci = P["kupa_aci"] if yakin else P.get("uzak_kupa_aci", 0.0)
            _es(c, es, el[0] - 4, el[1] + 26, -aci, sis, 0, P)
        elif es == "kasik":
            _es(c, es, el[0], el[1], P.get("kasik_aci", 0.0) - 0.2, sis, 0, P)
        elif es == "keman":
            pass
        else:
            _es(c, es, el[0], el[1], 0.0, sis, 0, P)
        if yakin:      # parmaklar eşyanın önünde
            elips(c, el[0] + 6, el[1] + 4, 12, 10); fill(c, ten, lw=1.4)
    return el


def kisi_arka(c, x, y, s, yon, kisi, P, sis=0.0, isik=0.6, t=0.0):
    k = KISILER[kisi] if isinstance(kisi, str) else kisi
    ayakta = P.get("ayakta", False)
    c.save(); c.translate(x, y); c.scale(s * yon, s)
    if ayakta:
        c.translate(0, -300)        # ayaklar (0,0) -> kalça (0,-300)
    # gölge
    if not ayakta:
        pass
    _kol(c, k, P, sis, False, ayakta)
    _bacaklar(c, k, P, sis, ayakta, t)
    _govde(c, k, P, sis, isik, ayakta)
    if P.get("uzak_es") == "keman":
        _keman(c, P, sis)
    N, Hc, ag, b = bas_merkez(P)
    c.save(); c.translate(*Hc); c.rotate(b)
    q = dict(P)
    q["agiz_now"] = max(P["agiz"], 0.22 * P["cigne"] * abs(math.sin(t * 9)))
    _kafa(c, k, q, sis, isik)
    c.restore()
    c.restore()


def kisi_on(c, x, y, s, yon, kisi, P, sis=0.0, isik=0.6, t=0.0):
    k = KISILER[kisi] if isinstance(kisi, str) else kisi
    ayakta = P.get("ayakta", False)
    c.save(); c.translate(x, y); c.scale(s * yon, s)
    if ayakta:
        c.translate(0, -300)
    el = _kol(c, k, P, sis, True, ayakta)
    c.restore()
    return (x + el[0] * s * yon, y + (el[1] - (300 if ayakta else 0)) * s)


# ================================================================ masa ve eşyalar
def tabak_ciz(c, x, y, s, sis, t, buhar=1.0, dolu=1.0):
    """Çorba kâsesi (yan): (x, y) masa üstü orta."""
    ah = mix((150, 104, 66), SIS, sis)
    c.move_to(x - 46 * s, y - 34 * s); c.curve_to(x - 40 * s, y + 4 * s, x + 40 * s, y + 4 * s, x + 46 * s, y - 34 * s)
    c.close_path(); fill(c, ah, lw=2 * s)
    elips(c, x, y - 34 * s, 46 * s, 10 * s); fill(c, kar(ah, 0.8), lw=1.6 * s)
    if dolu > 0.05:
        elips(c, x, y - 33 * s, 40 * s * (0.6 + 0.4 * dolu), 7 * s); fill(c, mix((190, 110, 50), SIS, sis), None)
    if buhar > 0:
        for j in range(3):
            ph = t * 0.9 + j * 0.33
            q = ph % 1.0
            bx = x + (j - 1) * 16 * s
            c.move_to(bx, y - 40 * s)
            c.curve_to(bx + 14 * s * math.sin(ph * 6), y - 70 * s, bx - 12 * s * math.sin(ph * 5 + 1), y - 100 * s,
                       bx + 8 * s * math.sin(ph * 4), y - (120 + 40 * q) * s)
            c.set_source_rgba(1, 0.97, 0.92, 0.22 * buhar * (1 - q) * (1 - sis))
            c.set_line_width(7 * s); c.stroke()


def kupa_masada(c, x, y, s, sis, kopuk=True):
    _es_s(c, "kupa" if kopuk else "kupa_bos", x, y, s, sis)


def _es_s(c, ad, x, y, s, sis):
    c.save(); c.translate(x, y); c.scale(s, s); _es(c, ad, 0, 0, 0, sis, 0); c.restore()


def mum_ciz(c, x, y, s, sis, t, acik=1.0):
    c.rectangle(x - 9 * s, y - 50 * s, 18 * s, 50 * s); fill(c, mix((236, 226, 200), SIS, sis), lw=1.4 * s)
    elips(c, x, y, 20 * s, 6 * s); fill(c, mix((120, 90, 60), SIS, sis), lw=1.2 * s)
    if acik > 0:
        f = 1 + 0.12 * math.sin(t * 23) + 0.08 * math.sin(t * 37)
        c.move_to(x, y - 50 * s)
        c.curve_to(x - 9 * s, y - 60 * s, x - 4 * s, y - 80 * s * f, x + 1 * s, y - 88 * s * f)
        c.curve_to(x + 7 * s, y - 72 * s * f, x + 9 * s, y - 60 * s, x, y - 50 * s)
        c.set_source_rgba(1, 0.82, 0.45, acik); c.fill()
        elips(c, x, y - 60 * s, 3.5 * s, 7 * s); c.set_source_rgba(1, 1, 0.9, acik); c.fill()


def masa_ciz(c, x0, x1, y, s, sis, ustu=(), t=0.0):
    """Yandan masa: üst yüzey y; ustu: [(tür, x_kayık)] tür: tabak | kupa | ekmek | mum | kupa_bos."""
    ag = mix((122, 78, 46), SIS, sis)
    agk = kar(ag, 0.7)
    for lx in (x0 + 24 * s, x1 - 40 * s):
        c.rectangle(lx, y + 20 * s, 16 * s, 210 * s); fill(c, agk, lw=1.8 * s)
    c.rectangle(x0 + 40 * s, y + 150 * s, x1 - x0 - 80 * s, 12 * s); fill(c, agk, lw=1.4 * s)
    for tur, dx in ustu:
        xx = x0 + dx * s
        if tur == "tabak":
            tabak_ciz(c, xx, y, s, sis, t + dx * 0.01)
        elif tur == "tabak_bos":
            tabak_ciz(c, xx, y, s, sis, t, 0.0, 0.0)
        elif tur in ("kupa", "kupa_bos"):
            _es_s(c, tur, xx, y - 2 * s, s, sis)
        elif tur == "ekmek":
            _es_s(c, "ekmek", xx, y, s, sis)
        elif tur == "mum":
            mum_ciz(c, xx, y, s, sis, t)
    c.rectangle(x0, y - 4 * s, x1 - x0, 26 * s); fill(c, ag, lw=2 * s)
    c.move_to(x0 + 4 * s, y - 2 * s); c.line_to(x1 - 4 * s, y - 2 * s)
    c.set_source_rgba(1, 0.85, 0.6, 0.35 * (1 - sis)); c.set_line_width(3 * s); c.stroke()
    for gx in range(int(x0 + 40 * s), int(x1 - 20 * s), int(max(20, 90 * s))):
        c.move_to(gx, y + 4 * s); c.curve_to(gx + 20 * s, y + 8 * s, gx + 40 * s, y + 2 * s, gx + 70 * s, y + 10 * s)
        c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(1.6 * s); c.stroke()


def tabure(c, x, y, s, sis):
    ag = mix((100, 64, 38), SIS, sis)
    for dx in (-40, 30):
        c.rectangle(x + dx * s, y, 12 * s, 160 * s); fill(c, kar(ag, 0.75), lw=1.4 * s)
    c.rectangle(x - 56 * s, y - 6 * s, 112 * s, 20 * s); fill(c, ag, lw=1.8 * s)


def bank(c, x0, x1, y, s, sis):
    ag = mix((104, 66, 40), SIS, sis)
    for lx in (x0 + 10 * s, x1 - 26 * s):
        c.rectangle(lx, y, 14 * s, 160 * s); fill(c, kar(ag, 0.7), lw=1.4 * s)
    c.rectangle(x0, y - 8 * s, x1 - x0, 22 * s); fill(c, ag, lw=1.8 * s)


def masa_grubu(c, cx, zemin, s, sis, t, sol, sag, ustu=None, isik=0.6, eylem_sol=("yemek", 0.0),
               eylem_sag=("icmek", 0.0), tokus=None):
    """İki kişilik masa (yan): sol kişi sağa, sağ kişi sola bakar. zemin: ayak y. Döndürür: tokuşma anı mı."""
    oturak_y = zemin - 165 * s                 # kalça yüksekliği (bank üstü)
    masa_y = zemin - 300 * s
    ara = 300 * s
    xs, xg = cx - ara, cx + ara
    rel_masa = (masa_y - oturak_y) / s
    uz = ara / s - 100
    P1 = eylem(eylem_sol[0], t, eylem_sol[1], masa_y=rel_masa, uzaklik=uz)
    P2 = eylem(eylem_sag[0], t, eylem_sag[1], masa_y=rel_masa, uzaklik=uz)
    bank(c, xs - 90 * s, xs + 70 * s, oturak_y + 10 * s, s, sis)
    bank(c, xg - 70 * s, xg + 90 * s, oturak_y + 10 * s, s, sis)
    kisi_arka(c, xs, oturak_y, s, 1, sol, P1, sis, isik, t)
    kisi_arka(c, xg, oturak_y, s, -1, sag, P2, sis, isik, t)
    if ustu is None:
        ustu = []
        if P1["yakin_es"] != "kupa" and P1["uzak_es"] != "kupa":
            ustu.append(("kupa", 150))
        ustu += [("tabak", 210), ("mum", 300), ("tabak", 390)]
        if P2["yakin_es"] != "kupa" and P2["uzak_es"] != "kupa":
            ustu.append(("kupa", 440))
    masa_ciz(c, cx - 250 * s, cx + 250 * s, masa_y, s, sis, ustu, t)
    kisi_on(c, xs, oturak_y, s, 1, sol, P1, sis, isik, t)
    kisi_on(c, xg, oturak_y, s, -1, sag, P2, sis, isik, t)
    return bool(P1.get("tokus_an") or P2.get("tokus_an"))


# ================================================================ mekânlar (önbellekli arka planlar)
def _ahsap_doku(c, x0, y0, x1, y1, renk, aralik=60, r=None, dik=False):
    r = r or random.Random(3)
    c.rectangle(x0, y0, x1 - x0, y1 - y0); c.set_source_rgba(*rgba(renk)); c.fill()
    if dik:
        x = x0
        while x < x1:
            c.move_to(x, y0); c.line_to(x, y1)
            c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(2.5); c.stroke()
            for _ in range(3):
                yy = r.uniform(y0, y1)
                c.move_to(x + 8, yy); c.curve_to(x + 20, yy + 30, x + 14, yy + 60, x + aralik * 0.5, yy + 90)
                c.set_source_rgba(0, 0, 0, 0.1); c.set_line_width(1.5); c.stroke()
            x += aralik * r.uniform(0.8, 1.2)
    else:
        y = y0
        while y < y1:
            c.move_to(x0, y); c.line_to(x1, y)
            c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(2.5); c.stroke()
            y += aralik * r.uniform(0.8, 1.2)


@functools.lru_cache(None)
def han_ic_spr():
    """Han içi (geniş plan) arka plan: arka duvar, kirişler, şömine, tezgâh, raflar, merdiven, pencereler, döşeme."""
    def f(c):
        r = random.Random(7)
        # tavan + kirişler
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgb(0.12, 0.07, 0.05); c.fill()
        # arka duvar (sıva + ahşap iskelet)
        c.rectangle(0, 330, 1080, 760); c.set_source_rgb(0.42, 0.30, 0.22); c.fill()
        for _ in range(260):
            x, y = r.uniform(0, 1080), r.uniform(330, 1090)
            elips(c, x, y, r.uniform(10, 40), r.uniform(4, 14))
            c.set_source_rgba(0, 0, 0, r.uniform(0.02, 0.06)); c.fill()
        for x in (0, 260, 560, 860, 1060):
            c.rectangle(x - 16, 300, 32, 800); fill(c, (64, 40, 26), lw=2)
        c.rectangle(0, 610, 1080, 26); fill(c, (64, 40, 26), lw=2)
        c.rectangle(0, 300, 1080, 40); fill(c, (54, 34, 22), lw=2)
        for x0 in (0, 280, 580, 880):          # çapraz payandalar
            c.move_to(x0 + 20, 340); c.line_to(x0 + 110, 610); c.set_source_rgba(0.25, 0.16, 0.1, 1)
            c.set_line_width(18); c.stroke()
        # pencereler (gece mavisi + yağmur izi)
        for wx in (400, 700):
            c.rectangle(wx - 70, 420, 140, 170); fill(c, (30, 44, 74), (50, 32, 22), 6)
            g = K.cairo.LinearGradient(wx, 420, wx, 590)
            g.add_color_stop_rgba(0, 0.25, 0.35, 0.6, 0.6); g.add_color_stop_rgba(1, 0.06, 0.08, 0.16, 0.6)
            c.rectangle(wx - 64, 426, 128, 158); c.set_source(g); c.fill()
            daire(c, wx + 30, 460, 16); c.set_source_rgba(0.95, 0.95, 1, 0.6); c.fill()   # beyaz ay
            c.move_to(wx, 420); c.line_to(wx, 590); c.move_to(wx - 70, 505); c.line_to(wx + 70, 505)
            c.set_source_rgba(0.2, 0.13, 0.08, 1); c.set_line_width(6); c.stroke()
        # şömine (sol)
        c.rectangle(40, 640, 300, 450); fill(c, (92, 84, 80), lw=3)
        for yy in range(650, 1090, 44):
            for xx in range(40 + (yy // 44 % 2) * 30, 340, 60):
                c.rectangle(xx, yy, 58, 42); c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(2); c.stroke()
        c.rectangle(20, 620, 340, 40); fill(c, (70, 50, 36), lw=2)
        c.move_to(90, 1090); c.line_to(90, 860); c.curve_to(120, 780, 260, 780, 290, 860); c.line_to(290, 1090)
        c.close_path(); fill(c, (18, 10, 8), lw=2)
        # raf: şöminenin üstünde kupalar/testiler
        for i, xx in enumerate((80, 140, 210, 280)):
            c.rectangle(xx, 590, 30 + (i % 2) * 8, 30); fill(c, (140, 100, 60) if i % 2 else (90, 110, 120), lw=1.4)
        # tezgâh (sağ arkada) + raf
        c.rectangle(600, 700, 460, 30); fill(c, (64, 40, 26), lw=2)
        c.rectangle(600, 800, 460, 30); fill(c, (64, 40, 26), lw=2)
        for i in range(16):
            xx = 616 + i * 28
            col = [(70, 110, 60), (120, 50, 40), (60, 70, 110), (140, 110, 60)][i % 4]
            c.rectangle(xx, 650 + (i % 3) * 6, 18, 50 - (i % 3) * 6); fill(c, col, lw=1.2)
            c.rectangle(xx + 5, 638 + (i % 3) * 6, 8, 14); fill(c, col, lw=1)
            elips(c, xx + 12, 778, 14, 22); fill(c, (150, 104, 60) if i % 2 else (110, 80, 50), lw=1.2)
        # fıçılar
        for bx, by in ((940, 990), (1020, 990), (980, 900)):
            elips(c, bx, by, 46, 56); fill(c, (110, 70, 40), lw=2)
            for dy in (-30, 0, 30):
                c.move_to(bx - 44, by + dy); c.curve_to(bx - 20, by + dy + 6, bx + 20, by + dy + 6, bx + 44, by + dy)
                c.set_source_rgba(0.25, 0.25, 0.27, 1); c.set_line_width(5); c.stroke()
            daire(c, bx, by, 10); fill(c, (60, 40, 26), lw=1)
        c.rectangle(560, 900, 520, 190); fill(c, (98, 62, 36), lw=3)          # tezgâh gövdesi
        for xx in range(580, 1080, 90):
            c.rectangle(xx, 920, 70, 150); c.set_source_rgba(0, 0, 0, 0.16); c.fill()
        c.rectangle(540, 880, 540, 30); fill(c, (136, 90, 52), lw=2)          # tezgâh üstü
        # merdiven (sağ, üst kata)
        for i in range(8):
            c.rectangle(860 + i * 26, 880 - i * 70, 220, 20); fill(c, (90, 58, 34), lw=1.6)
        # tavan kirişleri
        for y0 in (40, 160, 260):
            c.rectangle(0, y0, 1080, 44); fill(c, (50, 30, 20), lw=2)
        # döşeme (perspektif tahtalar)
        c.rectangle(0, 1090, 1080, 830); c.set_source_rgb(0.30, 0.19, 0.12); c.fill()
        for i in range(-12, 13):
            c.move_to(540 + i * 30, 1090); c.line_to(540 + i * 190, 1920)
            c.set_source_rgba(0, 0, 0, 0.28); c.set_line_width(2.5); c.stroke()
        for yy in (1130, 1190, 1270, 1380, 1520, 1700):
            c.move_to(0, yy); c.line_to(1080, yy); c.set_source_rgba(0, 0, 0, 0.12); c.set_line_width(2); c.stroke()
        # kilim
        c.move_to(300, 1300); c.line_to(780, 1300); c.line_to(900, 1600); c.line_to(180, 1600); c.close_path()
        fill(c, (120, 40, 36), lw=2)
        c.move_to(330, 1330); c.line_to(750, 1330); c.line_to(850, 1570); c.line_to(230, 1570); c.close_path()
        c.set_source_rgba(0.85, 0.65, 0.3, 0.6); c.set_line_width(5); c.stroke()
    return K.ciz(f)


def ates(F, t, x, y, w, h, guc=1.0):
    """Animasyonlu ocak ateşi + ışıması (F üzerine)."""
    def f(c):
        for j in range(9):
            ph = t * (2.3 + j * 0.31) + j * 1.7
            fx = x + (j - 4) * w / 9 + 6 * math.sin(ph * 1.3)
            fh = h * (0.55 + 0.35 * abs(math.sin(ph)) + 0.1 * math.sin(ph * 3.1))
            c.move_to(fx - w / 9, y)
            c.curve_to(fx - w / 14, y - fh * 0.5, fx + 8 * math.sin(ph * 2), y - fh * 0.8, fx, y - fh)
            c.curve_to(fx + w / 16, y - fh * 0.6, fx + w / 10, y - fh * 0.3, fx + w / 9, y)
            col = [(1, 0.55, 0.15), (1, 0.75, 0.25), (1, 0.9, 0.55)][j % 3]
            c.set_source_rgba(*col, 0.85 * guc); c.fill()
        # kütükler
        for dx in (-50, 20):
            c.save(); c.translate(x + dx, y + 6); c.rotate(0.12 if dx < 0 else -0.1)
            c.rectangle(-60, -12, 120, 24); fill(c, (60, 36, 22), lw=1.6); c.restore()
        # kıvılcımlar
        r = random.Random(int(t * 10))
        for k in range(8):
            q = (t * 0.8 + k * 0.13) % 1.0
            sx = x + math.sin(k * 7.1 + t) * w * 0.4
            daire(c, sx, y - h * 0.5 - q * h * 1.4, 2.5 * (1 - q))
            c.set_source_rgba(1, 0.8, 0.4, 1 - q); c.fill()
    K.ustune(F, K.ciz(f))


def isik_parla(F, x, y, r, renk=ATES, guc=0.35):
    """Toplamalı yumuşak ışık halesi."""
    yy, xx = np.ogrid[0:F.shape[0], 0:F.shape[1]]
    y0, y1 = int(max(0, y - r * 2)), int(min(F.shape[0], y + r * 2))
    x0, x1 = int(max(0, x - r * 2)), int(min(F.shape[1], x + r * 2))
    if y1 <= y0 or x1 <= x0:
        return
    d2 = ((np.arange(y0, y1)[:, None] - y) ** 2 + (np.arange(x0, x1)[None, :] - x) ** 2) / (r * r)
    g = np.exp(-d2) * guc
    F[y0:y1, x0:x1, :3] += g[..., None] * (np.array(renk, np.float32) / 255)[None, None, :]


def avize(F, t, x, y, s=1.0, guc=1.0):
    """Tavandan zincirle sarkan demir halka + mumlar."""
    def f(c):
        c.move_to(x, 0); c.line_to(x, y - 40 * s)
        c.set_source_rgba(0.15, 0.12, 0.1, 1); c.set_line_width(5 * s); c.stroke()
        elips(c, x, y, 160 * s, 26 * s); c.set_source_rgba(0.12, 0.1, 0.09, 1); c.set_line_width(10 * s); c.stroke()
        for j in range(6):
            a = j / 6 * 2 * math.pi
            mx, my = x + 150 * s * math.cos(a), y + 24 * s * math.sin(a)
            mum_ciz(c, mx, my, 0.7 * s, 0.0, t + j, 1.0)
    K.ustune(F, K.ciz(f))
    isik_parla(F, x, y - 40 * s, 260 * s, (255, 190, 110), 0.22 * guc)


def toz(F, t, adet=50, renk=(255, 210, 150), alan=(0, 300, 1080, 1500)):
    """Işıkta süzülen toz zerreleri."""
    def f(c):
        for k in range(adet):
            r = random.Random(k * 31)
            x = alan[0] + (r.uniform(0, alan[2] - alan[0]) + t * r.uniform(-8, 8)) % (alan[2] - alan[0])
            y = alan[1] + (r.uniform(0, alan[3] - alan[1]) - t * r.uniform(4, 14)) % (alan[3] - alan[1])
            daire(c, x, y, r.uniform(1.2, 2.8))
            c.set_source_rgba(renk[0] / 255, renk[1] / 255, renk[2] / 255, 0.25 + 0.2 * math.sin(t * 2 + k))
            c.fill()
    K.ustune(F, K.ciz(f))


# ---------------------------------------------------------------- şehir kapısı (gece, yağmur diner)
@functools.lru_cache(None)
def kapi_spr():
    def f(c):
        r = random.Random(5)
        g = K.cairo.LinearGradient(0, 0, 0, 1100)
        g.add_color_stop_rgb(0, 0.04, 0.06, 0.12); g.add_color_stop_rgb(1, 0.14, 0.17, 0.26)
        c.rectangle(0, 0, 1080, 1920); c.set_source(g); c.fill()
        for _ in range(90):
            daire(c, r.uniform(0, 1080), r.uniform(0, 700), r.uniform(0.8, 2.0))
            c.set_source_rgba(1, 1, 1, r.uniform(0.2, 0.7)); c.fill()
        # surlar
        c.rectangle(0, 640, 1080, 520); fill(c, (58, 60, 70), lw=3)
        for yy in range(650, 1160, 52):
            for xx in range((yy // 52 % 2) * 46, 1080, 92):
                c.rectangle(xx, yy, 90, 50); c.set_source_rgba(0, 0, 0, 0.22); c.set_line_width(2); c.stroke()
                if r.random() < 0.2:
                    c.rectangle(xx + 4, yy + 4, 82, 42); c.set_source_rgba(1, 1, 1, 0.03); c.fill()
        for xx in range(0, 1080, 90):                     # mazgal dişleri
            c.rectangle(xx, 590, 54, 60); fill(c, (58, 60, 70), lw=2)
        # kuleler
        for tx in (150, 930):
            c.rectangle(tx - 110, 470, 220, 700); fill(c, (66, 68, 80), lw=3)
            for xx in range(tx - 110, tx + 110, 55):
                c.rectangle(xx, 430, 36, 50); fill(c, (66, 68, 80), lw=2)
            c.move_to(tx - 16, 640); c.line_to(tx + 16, 640); c.line_to(tx + 16, 700); c.line_to(tx - 16, 700)
            c.close_path(); fill(c, (255, 190, 100), lw=2)          # kule penceresi
            c.move_to(tx, 300); c.line_to(tx, 430); c.set_source_rgba(0.2, 0.15, 0.1, 1); c.set_line_width(5); c.stroke()
            c.move_to(tx, 300); c.curve_to(tx + 50, 310, tx + 70, 330, tx + 110, 320); c.line_to(tx + 104, 370)
            c.curve_to(tx + 60, 380, tx + 40, 350, tx, 370); c.close_path(); fill(c, (150, 40, 36), lw=2)  # sancak
        # kemerli kapı (içi sıcak şehir ışığı)
        c.move_to(360, 1160); c.line_to(360, 860); c.curve_to(360, 700, 720, 700, 720, 860); c.line_to(720, 1160)
        c.close_path()
        g = K.cairo.LinearGradient(0, 760, 0, 1160)
        g.add_color_stop_rgb(0, 0.55, 0.34, 0.18); g.add_color_stop_rgb(1, 0.95, 0.66, 0.36)
        c.set_source(g); c.fill_preserve(); c.set_source_rgba(0.1, 0.08, 0.08, 1); c.set_line_width(8); c.stroke()
        for i in range(7):                       # kemer taşları
            a = math.pi + i / 6 * math.pi
            c.move_to(540 + 180 * math.cos(a), 860 + 160 * math.sin(a))
            c.line_to(540 + 230 * math.cos(a), 860 + 210 * math.sin(a))
            c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(3); c.stroke()
        # içerideki şehir siluetleri
        for bx, bh in ((390, 120), (450, 170), (520, 110), (590, 150), (660, 130)):
            c.rectangle(bx, 1160 - bh, 60, bh); c.set_source_rgba(0.3, 0.17, 0.1, 0.85); c.fill()
            c.rectangle(bx + 20, 1160 - bh + 30, 14, 20); c.set_source_rgba(1, 0.85, 0.5, 0.9); c.fill()
        # kaldırılmış parmaklıklı kapı (üstte)
        for xx in range(370, 720, 36):
            c.move_to(xx, 720); c.line_to(xx, 790); c.set_source_rgba(0.1, 0.1, 0.12, 1); c.set_line_width(8); c.stroke()
        # yol: arnavut kaldırımı perspektif
        c.move_to(360, 1160); c.line_to(720, 1160); c.line_to(1080, 1920); c.line_to(0, 1920); c.close_path()
        c.set_source_rgb(0.16, 0.16, 0.19); c.fill()
        c.rectangle(0, 1160, 360, 760); c.set_source_rgb(0.1, 0.11, 0.12); c.fill()
        c.rectangle(720, 1160, 360, 760); c.set_source_rgb(0.1, 0.11, 0.12); c.fill()
        c.move_to(360, 1160); c.line_to(720, 1160); c.line_to(1080, 1920); c.line_to(0, 1920); c.close_path()
        c.set_source_rgb(0.17, 0.17, 0.2); c.fill()
        for k in range(1, 26):                   # taş sıraları
            f_ = (k / 26) ** 1.8
            yy = 1160 + 760 * f_
            xl, xr = 360 - 360 * f_, 720 + 360 * f_
            c.move_to(xl, yy); c.line_to(xr, yy); c.set_source_rgba(0, 0, 0, 0.35); c.set_line_width(1 + 3 * f_); c.stroke()
            n = 8 + k
            for j in range(n):
                xx = xl + (xr - xl) * (j + (k % 2) * 0.5) / n
                c.move_to(xx, yy); c.line_to(xx, yy - 10 - 30 * f_)
                c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(1 + 2 * f_); c.stroke()
        # su birikintileri (kapı ışığını yansıtır)
        for px, py, pw in ((470, 1300, 90), (640, 1450, 140), (330, 1620, 200), (760, 1760, 230)):
            elips(c, px, py, pw, pw * 0.14)
            c.set_source_rgba(0.75, 0.5, 0.3, 0.35); c.fill()
    return K.ciz(f)


def mesale(F, t, x, y, s=1.0):
    def f(c):
        c.move_to(x, y); c.line_to(x - 10 * s, y + 90 * s)
        c.set_source_rgba(0.3, 0.2, 0.12, 1); c.set_line_width(12 * s); c.stroke()
        for j in range(4):
            ph = t * (6 + j) + j
            hh = (60 + 20 * math.sin(ph)) * s
            c.move_to(x - 18 * s, y)
            c.curve_to(x - 14 * s, y - hh * 0.6, x + 6 * s * math.sin(ph * 1.3), y - hh * 0.9, x + 2 * s, y - hh)
            c.curve_to(x + 12 * s, y - hh * 0.5, x + 18 * s, y - hh * 0.2, x + 18 * s, y)
            c.set_source_rgba(1, [0.5, 0.7, 0.85, 0.6][j], 0.2 + 0.1 * j, 0.7); c.fill()
    K.ustune(F, K.ciz(f))
    isik_parla(F, x, y - 30 * s, 170 * s, (255, 160, 80), 0.32 * (1 + 0.1 * math.sin(t * 13)))


def muhafiz(c, x, y, s, yon, t):
    """Kapı muhafızı siluet: mızrak + miğfer (yan)."""
    k = dict(KISILER["asker"]); k["stil"] = "kisa"
    P = _poz(ayakta=True, kalca_y=0, egim=2, bas=2 * math.sin(t * 0.7), goz=1.0)
    P["yakin"] = (40, -380); P["uzak"] = (30, -330)
    kisi_arka(c, x, y, s, yon, k, P, 0.55, 0.9, t)
    c.save(); c.translate(x + 40 * s * yon, y); c.move_to(0, -920 * s); c.line_to(0, 0)
    c.set_source_rgba(0.2, 0.15, 0.1, 1); c.set_line_width(8 * s); c.stroke()
    c.move_to(-12 * s, -900 * s); c.line_to(0, -960 * s); c.line_to(12 * s, -900 * s); c.close_path()
    c.set_source_rgba(0.6, 0.6, 0.65, 1); c.fill(); c.restore()
    kisi_on(c, x, y, s, yon, k, P, 0.55, 0.9, t)


# ---------------------------------------------------------------- han dışı (cephe, tabela)
@functools.lru_cache(None)
def han_dis_spr():
    def f(c):
        g = K.cairo.LinearGradient(0, 0, 0, 900)
        g.add_color_stop_rgb(0, 0.05, 0.07, 0.13); g.add_color_stop_rgb(1, 0.13, 0.15, 0.24)
        c.rectangle(0, 0, 1080, 1920); c.set_source(g); c.fill()
        daire(c, 860, 360, 60); c.set_source_rgba(0.95, 0.96, 1, 0.95); c.fill()
        # bina: sıva + ahşap iskelet, iki kat
        c.move_to(60, 560); c.line_to(540, 300); c.line_to(1020, 560); c.close_path(); fill(c, (60, 40, 34), lw=3)
        for k in range(10):
            c.move_to(60 + k * 48, 560 - k * 26); c.line_to(1020 - k * 48, 560 - k * 26)
            c.set_source_rgba(0, 0, 0, 0.3); c.set_line_width(3); c.stroke()
        c.rectangle(100, 560, 880, 700); fill(c, (196, 178, 150), lw=3)
        for x in (100, 320, 540, 760, 980):
            c.rectangle(x - 14, 560, 28, 700); fill(c, (74, 48, 32), lw=2)
        c.rectangle(100, 860, 880, 26); fill(c, (74, 48, 32), lw=2)
        for x0 in (100, 320, 760):
            c.move_to(x0 + 14, 580); c.line_to(x0 + 200, 850); c.set_source_rgba(0.29, 0.19, 0.12, 1)
            c.set_line_width(16); c.stroke()
        # pencereler (sıcak ışık)
        for wx, wy in ((210, 660), (430, 660), (650, 660), (870, 660), (210, 980), (870, 980)):
            c.rectangle(wx - 60, wy - 70, 120, 140); fill(c, (255, 186, 96), (60, 40, 26), 6)
            c.move_to(wx, wy - 70); c.line_to(wx, wy + 70); c.move_to(wx - 60, wy); c.line_to(wx + 60, wy)
            c.set_source_rgba(0.24, 0.16, 0.1, 1); c.set_line_width(6); c.stroke()
        # kapı
        c.move_to(470, 1260); c.line_to(470, 1010); c.curve_to(470, 950, 610, 950, 610, 1010); c.line_to(610, 1260)
        c.close_path(); fill(c, (92, 58, 34), lw=3)
        # zemin
        c.rectangle(0, 1260, 1080, 660); c.set_source_rgb(0.12, 0.12, 0.14); c.fill()
        for yy in range(1270, 1920, 46):
            c.move_to(0, yy); c.line_to(1080, yy); c.set_source_rgba(0, 0, 0, 0.3); c.set_line_width(2); c.stroke()
        for px, py, pw in ((300, 1400, 160), (760, 1520, 200), (520, 1700, 260)):
            elips(c, px, py, pw, pw * 0.12); c.set_source_rgba(0.9, 0.6, 0.3, 0.3); c.fill()
    return K.ciz(f)


def tabela(F, t, x, y, s=1.0):
    """Sallanan han tabelası: kupa resmi + 'HAN'."""
    a = 0.12 * math.sin(t * 1.6)

    def f(c):
        c.move_to(x - 160 * s, y - 40 * s); c.line_to(x + 40 * s, y - 40 * s)
        c.set_source_rgba(0.12, 0.1, 0.1, 1); c.set_line_width(10 * s); c.stroke()
        c.save(); c.translate(x, y - 40 * s); c.rotate(a)
        for dx in (-70, 70):
            c.move_to(dx * s, 0); c.line_to(dx * s, 40 * s); c.set_source_rgba(0.12, 0.1, 0.1, 1)
            c.set_line_width(4 * s); c.stroke()
        c.rectangle(-110 * s, 40 * s, 220 * s, 140 * s); fill(c, (120, 76, 44), lw=4 * s)
        c.rectangle(-98 * s, 52 * s, 196 * s, 116 * s); c.set_source_rgba(0, 0, 0, 0.2); c.set_line_width(3 * s); c.stroke()
        c.save(); c.translate(-40 * s, 150 * s); c.scale(1.2 * s, 1.2 * s); _es(c, "kupa", 0, 0, 0, 0.0, t); c.restore()
        c.select_font_face("DejaVu Serif", 0, 1); c.set_font_size(46 * s)
        c.move_to(10 * s, 128 * s); c.set_source_rgba(0.98, 0.86, 0.55, 1); c.show_text("HAN")
        c.restore()
    K.ustune(F, K.ciz(f))


# ---------------------------------------------------------------- oda (üst kat)
@functools.lru_cache(None)
def oda_spr():
    def f(c):
        r = random.Random(9)
        _ahsap_doku(c, 0, 0, 1080, 1920, (70, 46, 30), 70, r, dik=True)
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
        c.rectangle(0, 250, 1080, 40); fill(c, (44, 28, 18), lw=2)
        # pencere (sağ): gece şehri + beyaz ay
        c.rectangle(600, 470, 380, 520); fill(c, (24, 32, 54), (40, 26, 16), 14)
        g = K.cairo.LinearGradient(0, 480, 0, 980)
        g.add_color_stop_rgb(0, 0.12, 0.17, 0.32); g.add_color_stop_rgb(1, 0.05, 0.06, 0.12)
        c.rectangle(612, 482, 356, 496); c.set_source(g); c.fill()
        daire(c, 880, 570, 46); c.set_source_rgba(0.95, 0.96, 1, 1); c.fill()
        for bx, bh in ((612, 160), (680, 220), (750, 140), (820, 260), (900, 180)):
            c.move_to(bx, 978); c.line_to(bx, 978 - bh); c.line_to(bx + 35, 978 - bh - 40); c.line_to(bx + 70, 978 - bh)
            c.line_to(bx + 70, 978); c.close_path(); c.set_source_rgba(0.03, 0.04, 0.07, 1); c.fill()
            if r.random() < 0.8:
                c.rectangle(bx + 26, 978 - bh + 40, 14, 18); c.set_source_rgba(1, 0.8, 0.45, 0.9); c.fill()
        c.move_to(790, 470); c.line_to(790, 990); c.move_to(600, 730); c.line_to(980, 730)
        c.set_source_rgba(0.16, 0.1, 0.06, 1); c.set_line_width(12); c.stroke()
        c.rectangle(580, 990, 420, 30); fill(c, (90, 58, 34), lw=2)          # pervaz
        # yatak (sol)
        c.rectangle(40, 1180, 520, 150); fill(c, (100, 64, 38), lw=3)
        c.rectangle(40, 1100, 520, 90); fill(c, (176, 150, 120), lw=2)       # şilte/battaniye
        c.move_to(40, 1100); c.curve_to(200, 1080, 400, 1090, 560, 1100); c.line_to(560, 1180); c.line_to(40, 1180)
        c.close_path(); fill(c, (130, 50, 46), lw=2)
        elips(c, 110, 1090, 70, 30); fill(c, (226, 218, 200), lw=2)          # yastık
        c.rectangle(20, 980, 40, 360); fill(c, (90, 58, 34), lw=2)            # başlık
        # komodin + mum (ortada)
        c.rectangle(560, 1150, 120, 180); fill(c, (92, 60, 36), lw=2)
        c.rectangle(550, 1140, 140, 18); fill(c, (120, 80, 48), lw=2)
        # zemin
        c.rectangle(0, 1330, 1080, 590); c.set_source_rgb(0.22, 0.14, 0.09); c.fill()
        for yy in range(1340, 1920, 60):
            c.move_to(0, yy); c.line_to(1080, yy); c.set_source_rgba(0, 0, 0, 0.3); c.set_line_width(2); c.stroke()
    return K.ciz(f)


def isik_karart(F, x, y, r, karanlik=0.6, renk=(255, 170, 90), sicak=0.25):
    """Mum ışığı: merkezden uzaklaştıkça karanlık, yakın çevre sıcak."""
    h, w = F.shape[:2]
    yy, xx = np.ogrid[0:h, 0:w]
    d = np.sqrt((yy - y) ** 2 + (xx - x) ** 2) / r
    k = 1 - karanlik * np.clip(d, 0, 1.4) / 1.4
    F[..., :3] *= k[..., None]
    g = np.exp(-d * d * 2.0) * sicak
    F[..., :3] += g[..., None] * (np.array(renk, np.float32) / 255)[None, None, :]
