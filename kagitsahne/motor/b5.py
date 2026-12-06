"""Bölüm 5 motor parçaları (dizi.py'yi bozmadan ek):

- kayra_arka(...)   : Kayra'yı ARKADAN çizer (kamera arkasında akar): koşu / yürüyüş / eğilme.
- koridor(...)      : sahte 3B orman koridoru (ağaçlar kameraya doğru akar, yol kıvrılır), yağmur için zemin.
- yan_akis(...)     : yandan takip çekimi için kayan orman şeritleri + dere boşluğu.
- gece_tonu(F, k)   : Kızıl Ay ışığından normal (soğuk, beyaz) ay ışığına renk geçişi.
- beyaz_ay(F, ...)  : beyaz ay diski + halesi.
- iksir_spr(...)    : Umay'ın iksiri (cam şişe, parlayan sıvı).
- silinme(F, ...)   : bir bölgeyi beyaz piksellere ayrıştırır (oyuncu siliniyor).
- sehir_ufku(...)   : uzakta ışıkları yanan şehir surları.
"""
import functools
import math
import random

import numpy as np

import kagit as K
import b3
from kagit import egri, daire, elips

W, H = K.W, K.H
VY = 930              # ufuk (koridor kaçış noktası)
FOK = 720             # odak uzaklığı (piksel)
KAM_H = 1.0           # kamera yüksekliği (birim)

# Kayra renkleri (kayra3 ile aynı)
SKIN = (226, 178, 142)
HAIR = (30, 22, 22)
TUNIC = (176, 158, 124)
TUNIC_D = (138, 118, 88)
PANTS = (84, 64, 52)
BOOT = (70, 50, 36)
BELT = (82, 54, 36)
BRASS = (190, 150, 70)


def _c(rgb, m=1.0, a=1.0):
    return (min(1, rgb[0] / 255 * m[0]), min(1, rgb[1] / 255 * m[1]), min(1, rgb[2] / 255 * m[2]), a)


# ================================================================ Kayra arkadan
def kayra_arka(F, t, x, y, s, faz, mod="kos", egil=0.0, isik=(0.62, 0.5, 0.52), kenar=(1.0, 0.45, 0.4),
               kilic=True, a=1.0, kol_sag=None):
    """Arkadan Kayra. (x, y) ayakların ortası (zemin), s: ölçek (1 -> ~1000 px boy).
    faz: adım döngüsü (0..1 bir adım çifti). mod: "kos" | "yuru" | "dur". egil: 0..1 (eğilip kaçma).
    isik: genel renk çarpanı (gece), kenar: ay karşı ışığı rengi çarpanı (omuz/saç kenarı)."""
    w = 2 * math.pi * faz
    gen = {"kos": 1.0, "yuru": 0.45, "dur": 0.0}[mod]
    # yürüyüş mekaniği: her bacak için duruş (yerde) / salınım (havada) evresi
    duty, L, HL = {"kos": (0.38, 95.0, 250.0), "yuru": (0.62, 62.0, 70.0), "dur": (1.0, 0.0, 0.0)}[mod]
    bacak = []
    for i, off in ((-1, 0.0), (1, 0.5)):
        p_ = (faz + off) % 1.0
        if mod == "dur":
            d, h, top, bk = 0.0, 0.0, 0.0, 0.05
        elif p_ < duty:                                 # duruş: ayak yerde, gövde ilerledikçe geriye kayar
            q = p_ / duty
            d, h = L * (1 - 2 * q), 0.0
            top = max(0.0, (q - 0.65) / 0.35) * 0.8      # itiş: topuk kalkar
            bk = (0.32 if mod == "kos" else 0.12) * math.sin(math.pi * q) + 0.05   # yük alırken diz esner
        else:                                           # salınım: ayak kalkar, öne taşınır
            q = (p_ - duty) / (1 - duty)
            e_ = 0.5 - 0.5 * math.cos(math.pi * q)
            d, h = -L + 2 * L * e_, HL * math.sin(math.pi * q) ** 1.2
            top = max(0.0, 1 - q * 1.6)
            bk = 0.25 + 0.75 * math.sin(math.pi * min(1.0, q * 1.25))
        bacak.append((i, d, h, top, bk))
    # ağırlık aktarımı: gövde duruştaki bacağın üstüne kayar; dikey sekme her adımda iki kez
    fz = 2 * math.pi * (faz - duty / 2)
    yan = -(5 if mod == "kos" else 11) * math.cos(fz) * (gen > 0)
    if mod == "kos":
        bob = 22 * math.cos(2 * fz) - 14                 # duruşta çöker, uçuşta yükselir
    elif mod == "yuru":
        bob = -9 * math.cos(2 * fz)                      # duruş ortasında en yüksek
    else:
        bob = 3 * math.sin(t * 2.2)                      # nefes
    yalpa = (2.2 if mod == "kos" else 3.0) * math.cos(fz) * (gen > 0)   # kalça eğimi
    eg = egil
    m = isik

    def ciz(c):
        c.translate(x, y)
        c.scale(s, s)
        # yer gölgesi (gövde havadayken küçülür)
        gk = 1 - 0.12 * max(0.0, -bob) / 30
        c.save(); c.translate(yan * 0.5, 0); c.scale(gk, 0.18 * gk); daire(c, 0, 0, 170); c.restore()
        c.set_source_rgba(0, 0, 0, 0.45); c.fill()
        c.translate(yan, bob + 230 * eg)
        c.rotate(math.radians(yalpa))
        sy = 1 - 0.28 * eg                        # eğilince gövde kısalır (öne eğik)

        # ---- bacaklar (önce öndeki = uzaktaki bacak; kameraya yakın olan üstte)
        for i, d, h, top, bk in sorted(bacak, key=lambda b_: -b_[1]):
            hx, hy = i * 46, -500 * sy
            sf = 1 - d * 0.0016                         # uzak ayak küçülür
            ax = i * 58 - yan - i * 6 * bk
            ay = -d * 0.85 - h - yan * 0                # ileri = ekranda yukarı
            # diz: bükülünce öne gider (yukarı) ve hafif dışa açılır
            kx = (hx + ax) / 2 + i * (10 + 16 * bk)
            ky = (hy + ay) / 2 - 70 * bk - 10
            for (p0, p1, g0, g1, renk) in (((hx, hy), (kx, ky), 66, 56, PANTS), ((kx, ky), (ax, ay), 56 * sf, 44 * sf, PANTS)):
                egri(c, K.boru([p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1], [g0, (g0 + g1) / 2, g1]))
                gr = K.cairo.LinearGradient(p0[0] - 40, 0, p0[0] + 40, 0)
                gr.add_color_stop_rgba(0, *_c(renk, (m[0] * 0.75, m[1] * 0.75, m[2] * 0.75), a))
                gr.add_color_stop_rgba(0.5, *_c(renk, m, a))
                gr.add_color_stop_rgba(1, *_c(renk, (m[0] * 0.6, m[1] * 0.6, m[2] * 0.6), a))
                c.set_source(gr); c.fill()
            # diz arkası kırışığı
            if bk > 0.3:
                c.move_to(kx - 26, ky + 8); c.curve_to(kx - 8, ky + 18, kx + 8, ky + 18, kx + 26, ky + 8)
                c.set_line_width(4); c.set_source_rgba(*_c((40, 30, 24), m, 0.6 * a)); c.stroke()
            # çizme: topuk kalkınca taban görünür, yerdeyken konç + ökçe
            c.save(); c.translate(ax, ay + 10); c.scale(sf, sf)
            c.rectangle(-30, -62, 60, 64)
            c.set_source_rgba(*_c(BOOT, m, a)); c.fill()
            if top > 0.1:
                elips(c, 0, 4 - 8 * top, 34 + 4 * top, 14 + 26 * top)
                c.set_source_rgba(*_c((40, 28, 22), m, a)); c.fill()
                elips(c, 0, 2 - 8 * top, 26, 8 + 16 * top)
                c.set_source_rgba(*_c((62, 44, 32), m, a)); c.fill()
                if h > 20:                              # ıslak tabandan damlayan su
                    c.arc(0, 14 + 6 * math.sin(t * 13 + i), 3, 0, 2 * math.pi)
                    c.set_source_rgba(0.8, 0.75, 0.8, 0.5 * a); c.fill()
            else:
                elips(c, 0, 4, 36, 14)
                c.set_source_rgba(*_c((40, 28, 22), m, a)); c.fill()
            c.restore()

        sh_y = -830 * sy
        bel_y = -555 * sy
        # ---- kollar: öndeki (kameradan uzak) gövdenin arkasında kalır
        kollar = []
        for i, off in ((-1, math.pi), (1, 0.0)):
            dd = [b_[1] for b_ in bacak if b_[0] == i][0]
            sal = (dd / L if L else 0.0) * (1.0 if mod == "kos" else 0.8)   # aynı taraf bacak öndeyse kol geride
            o = (i * 118, sh_y + 20)
            if mod == "dur" or gen == 0:
                d_ = (i * 140, sh_y + 230); e_ = (i * 140, sh_y + 430)
            else:
                d_ = (i * (150 + 30 * max(sal, 0)), sh_y + 190 - 40 * max(-sal, 0) + 30 * max(sal, 0))
                e_ = (i * (120 + 70 * max(sal, 0) - 40 * max(-sal, 0)),
                      sh_y + 330 - 140 * max(-sal, 0) + 80 * max(sal, 0))
            if eg > 0:
                d_ = (d_[0] + i * 40 * eg, d_[1] - 30 * eg); e_ = (e_[0] + i * 70 * eg, e_[1] - 60 * eg)
            if kol_sag is not None and i == 1:    # savurma: (dirsek, el, kılıç açısı rad, gövdenin arkasında mı)
                d_, e_ = kol_sag[0], kol_sag[1]
                sal = -1.0 if kol_sag[3] else 1.0
            kollar.append((sal, i, o, d_, e_))

        def kol(sal, i, o, d_, e_):
            gs = 1 + 0.12 * max(sal, 0)
            for p0, p1, g0, g1, renk in ((o, d_, 54 * gs, 44 * gs, TUNIC), (d_, e_, 40 * gs, 34 * gs, SKIN)):
                egri(c, K.boru([p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1], [g0, (g0 + g1) / 2, g1]))
                c.set_source_rgba(*_c(renk, (m[0] * 0.9, m[1] * 0.9, m[2] * 0.9), a)); c.fill()
            daire(c, e_[0], e_[1] + 8, 26 * gs)
            c.set_source_rgba(*_c(SKIN, (m[0] * 0.85, m[1] * 0.85, m[2] * 0.85), a)); c.fill()
            if kilic and i == 1 and kol_sag is not None:     # savrulan kılıç: açı boyunca bıçak
                bx, by = e_[0], e_[1] + 8
                c.save(); c.translate(bx, by); c.rotate(kol_sag[2])
                # bıçak: kabzada geniş, uca doğru incelir; ortada oluk, üst kenarda keskin parıltı
                c.move_to(40, -17); c.line_to(400, -11); c.line_to(470, 0); c.line_to(400, 11); c.line_to(40, 17); c.close_path()
                gr = K.cairo.LinearGradient(0, -17, 0, 17)
                gr.add_color_stop_rgba(0, min(1, 1.1 * m[0] + 0.2), min(1, 1.1 * m[1] + 0.2), min(1, 1.1 * m[2] + 0.25), a)
                gr.add_color_stop_rgba(0.45, 0.78 * m[0] + 0.1, 0.8 * m[1] + 0.1, 0.85 * m[2] + 0.12, a)
                gr.add_color_stop_rgba(0.55, 0.45 * m[0], 0.46 * m[1], 0.5 * m[2], a)
                gr.add_color_stop_rgba(1, 0.6 * m[0], 0.62 * m[1], 0.68 * m[2], a)
                c.set_source(gr); c.fill_preserve()
                c.set_source_rgba(0.1, 0.1, 0.12, 0.8 * a); c.set_line_width(2.5); c.stroke()
                c.move_to(50, 0); c.line_to(360, 0); c.set_source_rgba(0.25, 0.25, 0.3, 0.6 * a); c.set_line_width(4); c.stroke()
                c.move_to(60, -15); c.line_to(420, -8); c.set_source_rgba(1, 1, 1, 0.75 * a); c.set_line_width(2.5); c.stroke()
                kan = kol_sag[4] if len(kol_sag) > 4 else 0.0
                if kan > 0:                                   # bıçakta kan
                    c.move_to(180, -12); c.line_to(440, -4); c.line_to(440, 4); c.line_to(200, 12); c.close_path()
                    c.set_source_rgba(0.5, 0.02, 0.04, 0.75 * kan * a); c.fill()
                    for q in range(3):
                        KG_ = 260 + q * 55
                        c.arc(KG_, 9 + q * 2, 5, 0, 2 * math.pi); c.set_source_rgba(0.45, 0.02, 0.03, 0.8 * kan * a); c.fill()
                c.rectangle(24, -48, 16, 96); c.set_source_rgba(*_c(BRASS, m, a)); c.fill_preserve()     # balçak
                c.set_source_rgba(0.15, 0.1, 0.05, a); c.set_line_width(2); c.stroke()
                c.rectangle(-64, -10, 88, 20); c.set_source_rgba(*_c((70, 44, 28), m, a)); c.fill()        # sap
                for q in range(5):
                    c.move_to(-58 + q * 16, -10); c.line_to(-50 + q * 16, 10)
                    c.set_source_rgba(0.15, 0.08, 0.04, a); c.set_line_width(2); c.stroke()
                c.arc(-70, 0, 14, 0, 2 * math.pi); c.set_source_rgba(*_c(BRASS, m, a)); c.fill()        # topuz
                c.restore()
            elif kilic and i == 1:     # sağ elde kılıç: ucu aşağı-dışa
                bx, by = e_[0], e_[1] + 8
                ux, uy = bx + 150, by + 330
                c.move_to(bx - 6, by - 30); c.line_to(bx + 6, by - 30); c.line_to(ux + 4, uy); c.line_to(ux - 8, uy - 6)
                c.close_path()
                gr = K.cairo.LinearGradient(bx, by, ux, uy)
                gr.add_color_stop_rgba(0, 0.75 * m[0] + 0.2, 0.75 * m[1] + 0.2, 0.8 * m[2] + 0.25, a)
                gr.add_color_stop_rgba(1, 0.45 * m[0], 0.45 * m[1], 0.5 * m[2], a)
                c.set_source(gr); c.fill()
                c.rectangle(bx - 22, by - 40, 44, 10)
                c.set_source_rgba(*_c(BRASS, m, a)); c.fill()

        c.rotate(math.radians(-yalpa * 1.6))          # omuz hattı kalçaya ters döner
        for k_ in kollar:
            if k_[0] < 0:
                kol(*k_)

        # ---- gövde (tunik)
        etek = 10 * math.sin(w * 2) * gen
        pts = [(-118, sh_y), (-60, sh_y - 18), (60, sh_y - 18), (118, sh_y), (104, sh_y + 160), (92, bel_y),
               (122 + etek, bel_y + 150), (-122 + etek, bel_y + 150), (-92, bel_y), (-104, sh_y + 160)]
        egri(c, pts)
        gr = K.cairo.LinearGradient(-130, 0, 130, 0)
        gr.add_color_stop_rgba(0, *_c(TUNIC_D, (m[0] * 0.8, m[1] * 0.8, m[2] * 0.8), a))
        gr.add_color_stop_rgba(0.45, *_c(TUNIC, m, a))
        gr.add_color_stop_rgba(1, *_c(TUNIC_D, (m[0] * 0.7, m[1] * 0.7, m[2] * 0.7), a))
        c.set_source(gr); c.fill()
        # sırt kıvrımları + omuz bıçağı gölgeleri
        for xx, y0, y1 in ((-40, sh_y + 40, bel_y - 20), (36, sh_y + 60, bel_y - 30), (0, sh_y + 20, sh_y + 140)):
            c.move_to(xx, y0); c.curve_to(xx + 12, (y0 + y1) / 2, xx - 10, (y0 + y1) / 2, xx + 4, y1)
            c.set_line_width(5); c.set_source_rgba(*_c(TUNIC_D, (m[0] * 0.6, m[1] * 0.6, m[2] * 0.6), 0.6 * a)); c.stroke()
        # ıslak kumaş: üstte ay kenar ışığı
        c.move_to(-112, sh_y + 4); c.curve_to(-60, sh_y - 22, 60, sh_y - 22, 112, sh_y + 4)
        c.set_line_width(7); c.set_source_rgba(min(1, 0.9 * kenar[0]), min(1, 0.8 * kenar[1]), min(1, 0.8 * kenar[2]), 0.5 * a)
        c.stroke()
        # kemer
        c.rectangle(-96, bel_y - 16, 192, 34)
        c.set_source_rgba(*_c(BELT, m, a)); c.fill()
        c.rectangle(-14, bel_y - 14, 28, 30)
        c.set_source_rgba(*_c(BRASS, m, a)); c.fill()

        for k_ in kollar:
            if k_[0] >= 0:
                kol(*k_)

        # ---- boyun + baş (arkadan: saç)
        by_ = sh_y - 110 + 40 * eg + (14 if mod == "yuru" else 0) - 0.4 * bob
        c.rectangle(-30, sh_y - 60, 60, 70)
        c.set_source_rgba(*_c(SKIN, (m[0] * 0.75, m[1] * 0.75, m[2] * 0.75), a)); c.fill()
        for i in (-1, 1):       # kulaklar
            elips(c, i * 80, by_ + 6, 16, 26)
            c.set_source_rgba(*_c(SKIN, (m[0] * 0.8, m[1] * 0.8, m[2] * 0.8), a)); c.fill()
        elips(c, 0, by_, 80, 96)
        c.set_source_rgba(*_c(SKIN, m, a)); c.fill()
        # saç kütlesi: başın arkasını örter, uçları ense ve yanlarda sivri
        r = random.Random(4)
        sac = [(-86, by_ + 20), (-92, by_ - 40), (-70, by_ - 92), (-20, by_ - 112), (30, by_ - 110), (78, by_ - 86),
               (94, by_ - 30), (86, by_ + 30)]
        uc = [(70, by_ + 62), (40, by_ + 50), (18, by_ + 86), (-6, by_ + 54), (-30, by_ + 82), (-50, by_ + 46),
              (-74, by_ + 60)]
        dal = 6 * math.sin(t * 9) * gen
        egri(c, sac + [(px + dal * (1 if j % 2 else -1), py + 4 * gen * math.sin(t * 12 + j)) for j, (px, py) in enumerate(uc)])
        gr = K.cairo.RadialGradient(-10, by_ - 60, 10, 0, by_, 120)
        gr.add_color_stop_rgba(0, min(1, 0.32 * kenar[0]), min(1, 0.24 * kenar[1]), min(1, 0.24 * kenar[2]), a)
        gr.add_color_stop_rgba(1, *_c(HAIR, m, a))
        c.set_source(gr); c.fill()
        for j in range(9):        # saç telleri
            a0 = -2.6 + j * 0.28
            c.move_to(math.cos(a0) * 40, by_ - 40 + math.sin(a0) * 40)
            c.line_to(math.cos(a0) * 84, by_ - 20 + math.sin(a0) * 80 + r.uniform(-6, 6))
            c.set_line_width(3); c.set_source_rgba(0.35 * kenar[0], 0.28 * kenar[1], 0.28 * kenar[2], 0.35 * a); c.stroke()

    k = K.ciz(ciz)
    K.ustune(F, k)


# ================================================================ sahte 3B orman koridoru
@functools.lru_cache(None)
def _gok(beyaz):
    """Gökyüzü + ay (statik). beyaz=False: Kızıl Ay, True: normal ay."""
    t = K.bos()
    t[..., 3] = 1
    ust, alt = ((10, 3, 8), (70, 18, 26)) if not beyaz else ((6, 8, 16), (34, 44, 62))

    def gok(c):
        g = K.cairo.LinearGradient(0, 0, 0, VY + 60)
        g.add_color_stop_rgb(0, *K.rgb(ust)[:3])
        g.add_color_stop_rgb(1, *K.rgb(alt)[:3])
        c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    K.ustune(t, K.doku(K.ciz(gok), 5, 0.5))
    ax, ay_ = 700, 560
    if beyaz:
        K.ekle(t, K.isilti(ax, ay_, 520, (90, 110, 150), 0.7, us=1.6))
        K.ekle(t, K.isilti(ax, ay_, 200, (220, 230, 255), 0.5, us=2.0))
    else:
        K.ekle(t, K.isilti(ax, ay_, 560, (150, 26, 20), 0.85, us=1.4))
        K.ekle(t, K.isilti(ax, ay_, 220, (255, 90, 60), 0.45, us=2.0))

    def ayf(c):
        daire(c, ax, ay_, 92)
        c.set_source_rgba(*K.rgb((236, 238, 246) if beyaz else (222, 58, 46))); c.fill()
        r = random.Random(9)
        for _ in range(7):
            a_, d = r.uniform(0, 6.28), r.uniform(0, 60)
            rr = r.uniform(8, 20)
            elips(c, ax + math.cos(a_) * d, ay_ + math.sin(a_) * d, rr, rr * 0.85)
            c.set_source_rgba(*K.rgb((196, 200, 214) if beyaz else (178, 36, 32), 0.8)); c.fill()
    ak = K.ciz(ayf)
    K.cel(ak, (-0.6, -0.8), 34, (0.7, 0.7, 0.75) if beyaz else (0.7, 0.6, 0.6))
    K.ustune(t, K.doku(ak, 6, 0.8))
    return t


def gok(beyaz_k=0.0):
    """Gök katmanı; beyaz_k 0..1 arasında Kızıl Ay -> normal ay geçişi."""
    if beyaz_k <= 0:
        return _gok(False).copy()
    if beyaz_k >= 1:
        return _gok(True).copy()
    return _gok(False) * (1 - beyaz_k) + _gok(True) * beyaz_k


def _proj(X, Z, kiv):
    """Dünya (X, Z) -> ekran x, zemin y. kiv: yolun kıvrımı (+ sağa)."""
    X = X - kiv * Z * Z * 0.02
    return W / 2 + X * FOK / Z, VY + KAM_H * FOK / Z


def _cam_ciz(c, x, yb, h, w, renk, tohum):
    """Çam (taban x, yb; yükseklik h, genişlik w)."""
    r = random.Random(tohum)
    c.rectangle(x - w * 0.05, yb - h * 0.25, w * 0.1, h * 0.25)
    c.set_source_rgba(*renk); c.fill()
    kat = 7
    pts = [(x, yb - h)]
    for k in range(kat):
        f = (k + 1) / kat
        yy = yb - h + h * 0.82 * f
        ww = w * (0.15 + 0.85 * f) / 2
        pts.append((x + ww * r.uniform(0.9, 1.1), yy))
        if k < kat - 1:
            pts.append((x + ww * 0.45, yy - h * 0.03))
    sol = [(2 * x - px, py + r.uniform(-5, 5)) for px, py in reversed(pts[1:])]
    K.kavisli(c, pts + [(x, yb - h * 0.12)] + sol, 0.04)
    c.set_source_rgba(*renk); c.fill()


def koridor(t, yol, kiv=0.0, beyaz_k=0.0, sis=(110, 26, 30), ayr=None, acik=0.0, catal=None):
    """Kameraya doğru akan orman. yol: alınan yol (birim; hız * zaman). kiv: yol kıvrımı.
    acik: 0..1 ormandan çıkış (ağaçlar seyrekleşir, ufuk açılır). -> float RGBA kare."""
    F = gok(beyaz_k)
    sis_r = np.array(sis) * (1 - beyaz_k) + np.array((40, 54, 76)) * beyaz_k
    zemin_r = np.array((30, 12, 16)) * (1 - beyaz_k) + np.array((16, 20, 28)) * beyaz_k
    kenar_r = np.array((255, 90, 70)) * (1 - beyaz_k) + np.array((190, 210, 255)) * beyaz_k
    BOY = 34.0          # ağaç dizisi tekrar boyu (birim)

    def ciz(c):
        # zemin
        c.rectangle(0, VY - 4, W, H)
        g = K.cairo.LinearGradient(0, VY, 0, H)
        g.add_color_stop_rgb(0, *(sis_r / 255 * 0.55))
        g.add_color_stop_rgb(0.25, *(zemin_r / 255 * 1.2))
        g.add_color_stop_rgb(1, *(zemin_r / 255 * 0.7))
        c.set_source(g); c.fill()
        # yol (açık renk şerit), uzaktan yakına dilimler
        zson = (catal + 2.2) if (catal is not None and catal > 0.4) else 99.0
        for zi in range(60, 0, -1):
            z0, z1 = 0.55 + zi * 0.45, 0.55 + (zi - 1) * 0.45
            if z1 > zson:
                continue
            z0 = min(z0, zson)
            xa0, ya0 = _proj(-0.95, z0, kiv); xb0, _ = _proj(0.95, z0, kiv)
            xa1, ya1 = _proj(-0.95, z1, kiv); xb1, _ = _proj(0.95, z1, kiv)
            c.move_to(xa0, ya0); c.line_to(xb0, ya0); c.line_to(xb1, ya1); c.line_to(xa1, ya1); c.close_path()
            f = min(1, z0 / 26)
            col = (zemin_r * 1.9) * (1 - f) + sis_r * 0.6 * f
            c.set_source_rgb(*(np.clip(col, 0, 255) / 255)); c.fill()
            for rx in (-0.42, 0.42):                       # tekerlek/ayak izi çamur oluğu
                pa = [_proj(rx - 0.07, z0, kiv), _proj(rx + 0.07, z0, kiv), _proj(rx + 0.07, z1, kiv), _proj(rx - 0.07, z1, kiv)]
                c.move_to(*pa[0])
                for q in pa[1:]:
                    c.line_to(*q)
                c.close_path()
                c.set_source_rgba(*(np.clip(col * 0.62, 0, 255) / 255), 0.8); c.fill()
        # yaprak / çakıl dokusu (yolla birlikte akar)
        r = random.Random(9)
        for k in range(160):
            z = BOY - ((r.uniform(0, BOY) + yol) % BOY) + 0.5
            if z > zson:
                continue
            X = r.uniform(-1.0, 1.0)
            sx, sy = _proj(X, z, kiv)
            if sy > H + 20:
                continue
            rr = r.uniform(0.02, 0.05) * FOK / z
            elips(c, sx, sy, rr, rr * 0.4, r.uniform(-0.6, 0.6))
            tonr = r.choice(((70, 30, 24), (24, 10, 12), (110, 50, 40)))
            col = np.array(tonr) * (1 - beyaz_k) + np.array((40, 46, 60)) * beyaz_k
            c.set_source_rgba(*(np.clip(col, 0, 255) / 255), 0.7 * min(1, 9 / z)); c.fill()
        # yolda akan su birikintileri / taşlar (hız hissi)
        r = random.Random(5)
        for k in range(26):
            z = BOY - ((r.uniform(0, BOY) + yol) % BOY) + 0.6
            X = r.uniform(-0.8, 0.8)
            sx, sy = _proj(X, z, kiv)
            if sy > H + 40:
                continue
            ww = r.uniform(0.15, 0.4) * FOK / z
            elips(c, sx, sy, ww, ww * 0.18)
            parlak = r.random() < 0.5
            col = (kenar_r * 0.35 + 20) if parlak else zemin_r * 0.6
            c.set_source_rgba(*(np.clip(col, 0, 255) / 255), 0.55 if parlak else 0.8); c.fill()
        # sağa çatal: ana yol ilerde devrik ağaçla kapanır, sağa açılan patika (catal = çatalın uzaklığı)
        if catal is not None and catal > 0.4:
            zc = catal
            for zi in range(14, 0, -1):
                za, zb = zc + zi * 0.14, zc + (zi - 1) * 0.14
                pa = [_proj(0.9, za, kiv), _proj(9.0, za, kiv), _proj(9.0, zb, kiv), _proj(0.9, zb, kiv)]
                c.move_to(*pa[0])
                for q in pa[1:]:
                    c.line_to(*q)
                c.close_path()
                f = min(1, zb / 26)
                col = (zemin_r * 1.9) * (1 - f) + sis_r * 0.6 * f
                c.set_source_rgb(*(np.clip(col, 0, 255) / 255)); c.fill()
        # orman nesneleri: uzak ağaç katmanı, ağaçlar, çalılar, kayalar, otlar, devrik kütük -> derinliğe göre
        nes = []
        r = random.Random(11)
        for k in range(44):
            tar = r.uniform(0, BOY)
            yan = -1 if k % 2 else 1
            X = yan * r.uniform(1.6, 4.2)
            if acik > 0 and r.random() < acik:
                continue
            z = BOY - ((tar + yol) % BOY) + 0.35
            nes.append((z, "agac", X, r.uniform(5.5, 8.5), r.uniform(1.6, 2.6), k))
        r = random.Random(23)
        for k in range(46):                               # ikinci sıra: daha geride, sık orman duvarı
            tar = r.uniform(0, BOY)
            yan = -1 if k % 2 else 1
            X = yan * r.uniform(4.4, 9.5)
            if acik > 0 and r.random() < acik * 1.1:
                continue
            z = BOY - ((tar + yol * 0.97) % BOY) + 1.0
            nes.append((z, "agac", X, r.uniform(6.5, 10.0), r.uniform(1.8, 3.0), 100 + k))
        r = random.Random(31)
        for k in range(72):                               # yol kenarı çalıları
            tar = r.uniform(0, BOY)
            yan = -1 if k % 2 else 1
            z = BOY - ((tar + yol) % BOY) + 0.3
            nes.append((z, "cali", yan * r.uniform(1.05, 1.7), r.uniform(0.28, 0.55), r.uniform(0.35, 0.7), 200 + k))
        r = random.Random(37)
        for k in range(70):                               # ot öbekleri
            tar = r.uniform(0, BOY)
            yan = -1 if k % 2 else 1
            z = BOY - ((tar + yol) % BOY) + 0.3
            nes.append((z, "ot", yan * r.uniform(0.85, 1.15), r.uniform(0.12, 0.22), 0, 300 + k))
        r = random.Random(41)
        for k in range(12):                               # kayalar
            tar = r.uniform(0, BOY)
            yan = -1 if k % 2 else 1
            z = BOY - ((tar + yol) % BOY) + 0.3
            nes.append((z, "kaya", yan * r.uniform(1.0, 1.5), r.uniform(0.12, 0.25), 0, 400 + k))
        if catal is not None and catal > 0.4:
            zc = catal
            nes = [o for o in nes if not (o[2] > 0.5 and zc - 0.6 < o[0] < zc + 2.6)]   # sağ taraf açılır
            nes = [o for o in nes if not (o[1] != "agac" and o[0] > zc + 1.9 and abs(o[2]) < 1.8)]
            nes.append((zc + 2.1, "kutuk", 0.0, 0.0, 0.0, 500))
            r = random.Random(47)
            for k in range(9):                            # kapanan yolun ardında sık ağaç
                nes.append((zc + 2.8 + k * 0.5, "agac", r.uniform(-1.3, 1.3), r.uniform(6, 8.5), r.uniform(1.8, 2.6), 510 + k))
        for z, tur, X, hb, wb, k in sorted(nes, key=lambda o: -o[0]):
            if z < 0.3:
                continue
            sx, sy = _proj(X, z, kiv)
            if sy > H + 400:
                continue
            sc = FOK / z
            f = min(1.0, (z / 24) ** 1.2)
            col = np.array((14, 6, 10)) * (1 - f) + sis_r * 0.55 * f
            if beyaz_k:
                col = col * (1 - beyaz_k) + (np.array((8, 10, 16)) * (1 - f) + sis_r * 0.55 * f) * beyaz_k
            renk = tuple(np.clip(col, 0, 255) / 255) + (1.0,)
            kn = (kenar_r / 255)
            ka = 0.3 * max(0.0, 1 - z / 12)
            if tur == "agac":
                _cam_ciz(c, sx, sy, hb * sc, wb * sc, renk, k)
                if z < 10:                                # ay kenar ışığı + kabuk çizgileri
                    c.move_to(sx - wb * sc * 0.48, sy - hb * sc * 0.15)
                    c.line_to(sx - wb * sc * 0.08, sy - hb * sc * 0.95)
                    c.set_line_width(max(1.5, sc * 0.02))
                    c.set_source_rgba(*kn, 0.25 * (1 - z / 10)); c.stroke()
                    rk = random.Random(k)
                    for j in range(3):                    # kökler
                        dx = rk.uniform(-1, 1) * wb * sc * 0.12
                        c.move_to(sx + dx * 0.3, sy - hb * sc * 0.04)
                        c.curve_to(sx + dx, sy, sx + dx * 2.2, sy + 0.02 * sc, sx + dx * 3, sy + 0.03 * sc)
                        c.set_line_width(max(1.0, sc * 0.03))
                        c.set_source_rgba(*renk); c.stroke()
            elif tur == "cali":
                rk = random.Random(k)
                for j in range(5):
                    ox = rk.uniform(-0.5, 0.5) * wb * sc
                    rr = rk.uniform(0.5, 0.9) * hb * sc * 0.6
                    elips(c, sx + ox, sy - rr * 0.8, rr, rr * 0.85)
                    c.set_source_rgba(*renk); c.fill()
                    if ka > 0.02:                          # üst kenar ışığı
                        c.arc(sx + ox, sy - rr * 0.8, rr * 0.92, math.pi * 1.1, math.pi * 1.55)
                        c.set_line_width(max(1.0, sc * 0.012))
                        c.set_source_rgba(*kn, ka); c.stroke()
            elif tur == "ot":
                rk = random.Random(k)
                for j in range(7):
                    bx = sx + rk.uniform(-0.12, 0.12) * sc
                    hh = rk.uniform(0.6, 1.0) * hb * sc
                    eg = rk.uniform(-0.5, 0.5) * hh + math.sin(t * 3 + k) * hh * 0.06
                    c.move_to(bx - 0.006 * sc, sy)
                    c.curve_to(bx, sy - hh * 0.5, bx + eg * 0.6, sy - hh * 0.8, bx + eg, sy - hh)
                    c.curve_to(bx + eg * 0.5, sy - hh * 0.7, bx + 0.006 * sc, sy - hh * 0.4, bx + 0.008 * sc, sy)
                    c.close_path()
                    c.set_source_rgba(*renk); c.fill()
            elif tur == "kaya":
                rk = random.Random(k)
                rx, ry = hb * sc, hb * sc * rk.uniform(0.5, 0.75)
                pts = [(sx + math.cos(a_) * rx * rk.uniform(0.8, 1.1), sy - ry * 0.4 + math.sin(a_) * ry * rk.uniform(0.8, 1.1))
                       for a_ in np.linspace(math.pi, 2 * math.pi, 7)] + [(sx + rx, sy), (sx - rx, sy)]
                K.kavisli(c, pts, 0.1)
                c.set_source_rgba(*(np.clip(col * 1.6 + 8, 0, 255) / 255)); c.fill()
                c.arc(sx, sy - ry * 0.3, rx * 0.85, math.pi * 1.15, math.pi * 1.5)
                c.set_line_width(max(1.0, sc * 0.012))
                c.set_source_rgba(*kn, ka * 1.5); c.stroke()
            elif tur == "kutuk":                          # yolu kapatan devrik ağaç + dallar
                xa_, ya_ = _proj(-2.6, z, kiv); xb_, yb_ = _proj(1.1, z, kiv)
                kal = 0.62 * sc
                c.move_to(xa_, ya_ - kal * 0.3); c.line_to(xb_, yb_ - kal * 1.2)
                c.line_to(xb_, yb_ - kal * 0.1); c.line_to(xa_, ya_ + kal * 0.5); c.close_path()
                c.set_source_rgba(*(np.clip(col * 1.3 + 6, 0, 255) / 255)); c.fill()
                elips(c, xb_, yb_ - kal * 0.65, kal * 0.22, kal * 0.55)     # kesik uç
                c.set_source_rgba(*(np.clip(kenar_r * 0.35 + 30, 0, 255) / 255)); c.fill()
                rk = random.Random(k)
                for j in range(6):
                    u_ = rk.uniform(0.05, 0.85)
                    bx, by = xa_ + (xb_ - xa_) * u_, ya_ + (yb_ - ya_) * u_ - kal * 0.5
                    c.move_to(bx, by)
                    c.line_to(bx + rk.uniform(-0.3, 0.3) * sc, by - rk.uniform(0.3, 0.7) * sc)
                    c.set_line_width(max(2.0, sc * 0.04))
                    c.set_source_rgba(*renk); c.stroke()
                c.move_to(xa_, ya_ - kal * 0.3); c.line_to(xb_, yb_ - kal * 1.2)
                c.set_line_width(max(1.5, sc * 0.015))
                c.set_source_rgba(*kn, 0.35); c.stroke()
    k = K.ciz(ciz)
    K.ustune(F, k)
    # ufukta sis bandı
    yy = np.arange(H, dtype=np.float32)[:, None]
    m = np.exp(-((yy - VY) / 120.0) ** 2) * 0.55
    F[..., :3] = F[..., :3] * (1 - m[..., None]) + (sis_r / 255)[None, None, :] * m[..., None]
    return F


# ================================================================ yandan takip (dere atlama)
@functools.lru_cache(None)
def _serit(katman, beyaz):
    """Yatay döşenebilir orman şeridi (2*W genişlik)."""
    ww = 2 * W
    renkler = [((70, 22, 30), (30, 36, 52)), ((40, 12, 20), (18, 22, 34)), ((18, 6, 12), (10, 12, 18))]
    taban = [1160, 1240, 1330][katman]
    renk = renkler[katman][1 if beyaz else 0]
    hr = [(260, 420), (420, 700), (700, 1100)][katman]
    wr = [(90, 140), (140, 220), (200, 320)][katman]
    n = [22, 14, 8][katman]

    def f(c):
        r = random.Random(40 + katman)
        for j in range(n):
            x = (j + r.uniform(-0.3, 0.3)) * ww / n
            for dx in (0, ww):          # döşeme: kenardan taşan ağaç öbür uçta da
                _cam_ciz(c, x + dx - ww if x + dx > ww else x + dx, taban + r.uniform(-20, 20),
                         r.uniform(*hr), r.uniform(*wr), K.rgb(renk), j * 7 + katman)
        c.rectangle(0, taban, ww, H)
        c.set_source_rgba(*K.rgb(renk)); c.fill()
    k = K.ciz(f, ww, H)
    K.kenar_isigi(k, K.norm((0.2, -1)), 3, (190, 210, 255) if beyaz else (255, 90, 70), 0.8 - katman * 0.2, 2.0)
    return K.doku(k, 20 + katman)


def yan_akis(t, kay, beyaz_k=0.0, dere=None):
    """Sola akan orman (kamera sağa koşan Kayra'yı izler). kay: alınan yol (piksel).
    dere: (x0, x1) ekran x aralığında yerde dere boşluğu (None: yok). -> float RGBA."""
    F = gok(beyaz_k)
    for i, hz in enumerate((0.15, 0.4, 0.8)):
        s = _serit(i, beyaz_k >= 0.5)
        off = int(kay * hz) % (2 * W)
        parca = np.concatenate([s[:, off:], s[:, :off]], axis=1)[:, :W]
        K.ustune(F, parca.copy())
    zemin = (36, 14, 18) if beyaz_k < 0.5 else (18, 22, 30)
    YZ, YA = 1340, 1480         # kıyı üstü (yakın ağaç tabanı), ön plan başlangıcı

    def z(c):
        # kıyı şeridi (yan kesit): derede kesilir
        if dere:
            x0, x1 = dere
            c.rectangle(0, YZ, max(0, x0), YA - YZ); c.rectangle(x1, YZ, W - x1, YA - YZ)
        else:
            c.rectangle(0, YZ, W, YA - YZ)
        c.set_source_rgba(*K.rgb(tuple(int(v * 1.5) for v in zemin))); c.fill()
        c.rectangle(0, YZ, W, 6)
        c.set_source_rgba(*K.rgb((120, 50, 50) if beyaz_k < 0.5 else (70, 80, 110), 0.6)); c.fill()
        if dere:      # su: kıyıdan aşağıda, akıntı halkaları
            x0, x1 = dere
            c.rectangle(x0, YZ + 50, x1 - x0, YA - YZ - 50)
            g = K.cairo.LinearGradient(0, YZ + 50, 0, YA)
            g.add_color_stop_rgba(0, 0.45, 0.14, 0.18, 1)
            g.add_color_stop_rgba(1, 0.12, 0.04, 0.07, 1)
            c.set_source(g); c.fill()
            rr = random.Random(int(t * 12))
            for _ in range(14):
                xx = rr.uniform(x0 + 10, x1 - 10); yy = rr.uniform(YZ + 56, YA - 10)
                elips(c, xx, yy, rr.uniform(8, 26), rr.uniform(2, 4))
                c.set_source_rgba(1, 0.6, 0.55, 0.4); c.fill()
            for xe in (x0, x1):          # kıyı kenarı
                c.rectangle(xe - 6, YZ, 12, 70)
                c.set_source_rgba(0.08, 0.03, 0.05, 1); c.fill()
        # ön plan: koyu otlar / zemin
        c.rectangle(0, YA, W, H - YA)
        g = K.cairo.LinearGradient(0, YA, 0, H)
        g.add_color_stop_rgb(0, *(np.array(K.rgb(zemin)[:3]) * 0.8))
        g.add_color_stop_rgb(1, *(np.array(K.rgb(zemin)[:3]) * 0.3))
        c.set_source(g); c.fill()
        r = random.Random(2)
        for k in range(50):          # ön plan otları: hızlı akar
            x = (r.uniform(0, 2 * W) - kay * 1.3) % (2 * W) - W * 0.5
            y = r.uniform(YA, YA + 60)
            c.move_to(x, y); c.line_to(x + r.uniform(-10, 10), y - r.uniform(20, 60))
            c.set_line_width(4); c.set_source_rgba(*K.rgb((14, 6, 10) if beyaz_k < 0.5 else (8, 10, 16))); c.stroke()
    K.ustune(F, K.ciz(z))
    return F


# ================================================================ renk / ay
def gece_tonu(F, k):
    """Kızıl ay ışığını normal (soğuk mavi-beyaz) gece ışığına çevirir. k: 0..1."""
    if k <= 0:
        return F
    rgb = F[..., :3]
    lum = rgb[..., 0] * 0.42 + rgb[..., 1] * 0.38 + rgb[..., 2] * 0.2
    soguk = lum[..., None] * np.array((0.66, 0.78, 1.0), np.float32) * 1.25
    F[..., :3] = rgb * (1 - k) + soguk * k
    return F


@functools.lru_cache(None)
def _ay_spr(r):
    def f(c):
        daire(c, r * 3, r * 3, r)
        c.set_source_rgba(0.93, 0.94, 0.97, 1); c.fill()
        q = random.Random(3)
        for _ in range(7):
            a_, d = q.uniform(0, 6.28), q.uniform(0, r * 0.65)
            rr = q.uniform(r * 0.1, r * 0.22)
            elips(c, r * 3 + math.cos(a_) * d, r * 3 + math.sin(a_) * d, rr, rr * 0.85)
            c.set_source_rgba(0.78, 0.8, 0.86, 0.8); c.fill()
    k = K.ciz(f, r * 6, r * 6)
    K.cel(k, (-0.6, -0.8), r * 0.3, (0.72, 0.74, 0.8))
    return k


def beyaz_ay(F, x, y, r, a):
    """Beyaz ay diski + hale (a: görünürlük)."""
    if a <= 0:
        return
    K.ekle(F, K.isilti(x, y, r * 5, (110, 130, 170), 0.6 * a, us=1.6))
    k = _ay_spr(int(r))
    x0, y0 = int(x - 3 * r), int(y - 3 * r)
    h_, w_ = k.shape[:2]
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(W, x0 + w_), min(H, y0 + h_)
    if xb <= xa or yb <= ya:
        return
    p = k[ya - y0:yb - y0, xa - x0:xb - x0] * a
    F[ya:yb, xa:xb] = F[ya:yb, xa:xb] * (1 - p[..., 3:4]) + p


# ================================================================ iksir
@functools.lru_cache(None)
def iksir_spr(olcek=1.0, dolu=1.0):
    """Umay'ın iksiri: yuvarlak cam şişe, turkuaz parlayan sıvı, mantar tıpa. Merkez (0,0) şişe gövdesi."""
    w, h = int(240 * olcek), int(360 * olcek)

    def f(c):
        c.translate(w / 2, h * 0.62); c.scale(olcek, olcek)
        # sıvı
        if dolu > 0:
            c.save(); daire(c, 0, 0, 84); c.clip()
            c.rectangle(-90, 84 - 168 * dolu, 180, 168 * dolu)
            g = K.cairo.RadialGradient(-20, -10, 8, 0, 0, 90)
            g.add_color_stop_rgba(0, 0.7, 1.0, 0.95, 1)
            g.add_color_stop_rgba(1, 0.05, 0.6, 0.6, 1)
            c.set_source(g); c.fill(); c.restore()
        # cam
        daire(c, 0, 0, 86)
        c.set_source_rgba(0.75, 0.95, 1, 0.22); c.fill_preserve()
        c.set_line_width(6); c.set_source_rgba(0.85, 1, 1, 0.8); c.stroke()
        c.rectangle(-24, -150, 48, 76)
        c.set_source_rgba(0.75, 0.95, 1, 0.3); c.fill_preserve(); c.stroke()
        c.rectangle(-30, -186, 60, 44)
        c.set_source_rgba(0.5, 0.34, 0.2, 1); c.fill()
        # parıltı
        elips(c, -38, -36, 14, 26, -0.5)
        c.set_source_rgba(1, 1, 1, 0.75); c.fill()
        # ip + muska
        c.move_to(-24, -120); c.curve_to(-70, -100, -80, -60, -70, -40)
        c.set_line_width(4); c.set_source_rgba(0.7, 0.55, 0.3, 1); c.stroke()
    return K.ciz(f, w, h), w // 2, int(h * 0.62)


def iksir_ciz(F, x, y, olcek=1.0, dolu=1.0, parilti=1.0, t=0.0):
    k, ox, oy = iksir_spr(round(olcek, 2), round(dolu, 2))
    if parilti > 0:
        K.ekle(F, K.isilti(x, y, 220 * olcek, (60, 220, 210), 0.55 * parilti * (0.85 + 0.15 * math.sin(t * 6)), us=1.6))
    x0, y0 = int(x - ox), int(y - oy)
    h_, w_ = k.shape[:2]
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w_), min(H, y0 + h_)
    if xb > xa and yb > ya:
        p = k[ya - y0:yb - y0, xa - x0:xb - x0]
        F[ya:yb, xa:xb] = F[ya:yb, xa:xb] * (1 - p[..., 3:4]) + p


def sifa_parcaciklari(F, t, t0, x, y, sure=2.0, adet=60):
    """İksir sonrası yukarı süzülen yeşil-turkuaz ışık zerreleri."""
    tt = t - t0
    if not 0 <= tt < sure:
        return

    def f(c):
        r = random.Random(17)
        for _ in range(adet):
            dx = r.uniform(-180, 180)
            gec = r.uniform(0, sure * 0.6)
            u = tt - gec
            if u < 0:
                continue
            py = y + r.uniform(-40, 260) - u * r.uniform(160, 380)
            px = x + dx + 20 * math.sin(u * 4 + dx)
            al = max(0, 1 - u / (sure - gec)) * 0.9
            daire(c, px, py, r.uniform(3, 8))
            c.set_source_rgba(0.5, 1, 0.85, al); c.fill()
    K.ekle(F, K.ciz(f))


# ================================================================ silinme
def silinme(F, x0, y0, x1, y1, oran, t, tohum=0):
    """Bölgedeki dolu pikselleri beyaz karelere böler, bazıları kopup yukarı uçar. oran 0..1."""
    if oran <= 0:
        return
    r = random.Random(tohum * 1000 + int(t * 15))
    x0, y0, x1, y1 = (int(v) for v in (max(0, x0), max(0, y0), min(W, x1), min(H, y1)))
    q = 14
    n = int((x1 - x0) * (y1 - y0) / (q * q) * 0.22 * oran)
    for _ in range(n):
        px, py = r.randrange(x0, x1 - q), r.randrange(y0, y1 - q)
        blok = F[py:py + q, px:px + q]
        if blok[..., :3].mean() < 0.03:
            continue
        if r.random() < 0.4:      # kopar: yukarı kayar
            dy = int(r.uniform(10, 80) * oran)
            hy = max(0, py - dy)
            F[hy:hy + q, px:px + q, :3] = F[hy:hy + q, px:px + q, :3] * 0.2 + 0.85
        F[py:py + q, px:px + q, :3] = F[py:py + q, px:px + q, :3] * (1 - 0.8 * oran) + 0.95 * 0.8 * oran


# ================================================================ şehir ufku
@functools.lru_cache(None)
def sehir_spr():
    """Ufukta surlar, kuleler ve sıcak pencere ışıkları (W x H katman, taban y=VY+10)."""
    def f(c):
        r = random.Random(23)
        yb = VY + 12
        pts = [(80, yb)]
        x = 80
        while x < 1000:
            ww = r.uniform(30, 70)
            hh = r.uniform(30, 70) if r.random() < 0.7 else r.uniform(110, 190)
            pts += [(x, yb - hh), (x + ww, yb - hh)]
            if hh > 100:        # kule: sivri çatı
                pts += [(x + ww, yb - hh), (x + ww / 2, yb - hh - 50), (x, yb - hh)]
                pts = pts[:-3] + [(x, yb - hh), (x + ww / 2, yb - hh - 50), (x + ww, yb - hh)]
            x += ww
        pts.append((1000, yb))
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.close_path()
        c.set_source_rgba(0.05, 0.06, 0.1, 1); c.fill()
        for _ in range(70):       # pencereler
            px, py = r.uniform(100, 980), r.uniform(VY - 150, VY + 4)
            c.rectangle(px, py, 4, 5)
            c.set_source_rgba(1, 0.78, 0.4, r.uniform(0.5, 1)); c.fill()
    k = K.ciz(f)
    K.ekle(k, K.isilti(540, VY - 30, 520, (255, 160, 80), 0.35, us=1.4))
    return k
