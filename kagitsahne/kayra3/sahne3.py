"""Bölüm 3, yeni grafik (v3): iskeletli Kayra ve kurtlar, hacimli ışık, hareketli sis ve ay huzmeleri.

ep3.py'nin arayüz, panel, altyazı, eski grafik ve render altyapısını kullanır; karakterli sahneleri yeniler.
python3 sahne3.py still <t> ...   |   python3 sahne3.py render   |   python3 sahne3.py son
"""
import functools
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import ep3
from ep3 import (W, H, FPS, M, C, cl, ramp, ease, lerp, fade_in_out, sw, wt0, paste, ekle, isik_spr, gozler_spr,
                 kul, on_cimen, post, kamera, sarsinti, flas, glitch, panel_lay, yaz, tk, aktif, goz_kirp,
                 comp, hasar_lay, su_spr, kok_spr, bg_dere, bg_dere_bulanik, iz_spr, govde_spr, HOOK_GOZ, SURU_GOZ,
                 KIRMIZI, MAVI)
import b3
import kagit as K
from kagit import egri, boru, cizgi, elips
import hacim
import atmos
import kayra3 as K3
import kurt3 as W3
import dizi
from dizi import (kan_sicrat, yapraklar, kurt_silueti, boya3, isik3, yay, yer_golgesi, kayra_ciz, kurt_ciz, kurt_goz, ortam, on_ortam, zemin_dokusu,
                  orman_pus, odak, ay_yansimasi, konus, ui)

# ortak motor (../motor/dizi.py): sinematik kamera yeni dünyada, saat ormana girişten geri sayar
dizi.AYAR.update(bolum=3, seviye=2, can=(50, 50), saat=(23, 11, 20), saat_basi=M["forest"],
                 sinema=[(0.0, M["recap"]), (M["forest"], M["end"])],
                 tanitim=dict(kapak_t=M["look"] + 0.6, alt_baslik="KIZIL DİŞ",
                              kanca=("Oyunda böyle bir kurt yoktu.", "Şimdi ona bakıyor."),
                              # kısa teaser (15-16 sn): yükseltme seçimi vurgulanır, kurt/kılıç/dere gösterilmez
                              fragman=[(2.95, M["hook_lunge"] + 0.66),         # aydınlık aksiyon: kurt atılır
                                       (17.05, C["S03"][0] + C["S03"][1]),     # "Gerçeklik seviyesi yükseltilsin mi?"
                                       (C["S04"][0], C["S04"][0] + C["S04"][1]),  # "Uyarı. Yükseltme geri alınamaz."
                                       (C["K02"][0], C["K02"][0] + C["K02"][1]),  # "...Evet." + ONAYLANDI
                                       (32.38, 35.6, "serbest")],              # "Dünya yeniden yükleniyor." 2D -> gerçekçi
                              fragman_yazi=("Gerçeklik yükseltilsin mi?", "Geri dönüşü yok."),
                              yazi_sure=2.0, sure_aralik=(15, 17)))
ep3.ui = ui

AY = b3.AY
AY_DERE = (800, 640)


# ---------------------------------------------------------------- 1) kanca
def s_kanca(t, n):
    F = orman_pus().copy()
    ortam(F, t)
    ekle(F, gozler_spr(HOOK_GOZ), 0, 0, ramp(t, 0.0, 0.6) * (0.85 + 0.15 * math.sin(t * 9)))
    # arkada sinsi yürüyen kurt
    kurt_ciz(F, 900 - t * 40, 1330, 0.72, W3.yuru(t / 1.4, sinsi=True), karanlik=0.35, tt=t)
    # atılan kurt: soldan, sinsi -> atılış
    p = ease(ramp(t, 1.5, M["hook_lunge"]))
    p2 = ramp(t, M["hook_lunge"], M["recap"])
    x = lerp(-620, 420, p) + 160 * p2
    y = lerp(1300, 1120, p) - 90 * math.sin(math.pi * p) - 40 * p2
    s = lerp(1.0, 1.5, p)
    P = W3.karis(W3.dortnala(t / 0.42), W3.poz("atil"), ease(ramp(t, 2.4, 2.9)))
    if p > 0:
        kurt_ciz(F, x, y, s, P, ters=True, golge=(20, 14, 16, 0.5), tt=t)
        kurt_goz(F, x, y, s, P, True, 0.9, 20 * s)
    paste(F, on_cimen(), 0, 0)
    yapraklar(F, t, 12, 1.0, 5)
    on_ortam(F, t)
    kul(F, t + 4)
    im = post(F, n)
    dx, dy = sarsinti(t, M["hook_lunge"] + 0.25, 0.5, 30)
    im = kamera(im, 1.0 + 0.04 * t / 3 + 0.5 * ease(p2), 900, 950, dx + math.sin(t * 1.3) * 4, dy)
    im = flas(im, 0.55 * fade_in_out(t, M["hook_lunge"] + 0.3, M["hook_lunge"] + 0.36, 0.08), (255, 40, 40))
    if t > M["recap"] - 0.2:
        im = glitch(im, n, 1.5)
    pa = fade_in_out(t, C["S01"][0], C["S01"][0] + C["S01"][1] + 0.4, 0.15)
    satir = yaz("S01", t, [("Düşman", 1, 1), ("sayısı:", 2, 2), ("12", 3, 4)])
    lay = panel_lay(650, "⚠  UYARI  ⚠", ((satir, 52, (255, 236, 236)),), KIRMIZI, 180)
    return ui(im, t, True, 45.4, (lay, pa))


# ---------------------------------------------------------------- yakın çekim (yükseltme sonrası + düşünme)
@functools.lru_cache(None)
def bg_yakin3():
    t = odak(6.0).copy()
    ekle(t, gozler_spr(((150, 1260, 0.7, 1), (930, 1280, 0.8, 0)), guc=0.7), 0, 0)
    return t


def yakin_F(t, n):
    F = bg_yakin3().copy()
    ortam(F, t)
    kul(F, t, 4)
    i = aktif(t, ["K03", "K05", "K06"])
    nef = math.sin(t * 2.2)
    if t < M["scent"]:
        ifade = "sok" if t < 37.6 else "sakin"
        bak = sw(t, [(0, (0.1, -0.3)), (35.6, (-0.7, -0.3)), (36.6, (0.6, -0.3)), (37.6, (0.0, -0.4)),
                     (39.2, (-0.3, -0.5))])
        bas = sw(t, [(0, -6), (35.6, 4), (36.6, -10), (37.6, -8), (39.2, -4)])
        agiz = konus(i, t, "o", "o" if t < 37.6 else "duz") if i else ("o" if t < 37.6 else "duz")
        P = K3.poz("dinlen", bas=bas, boyun=-2, govde=1 + nef, f_omuz=10 + nef * 2, f_dirsek=20)
        if 38.4 < t < 40.6:   # "daha gerçek": elini kaldırıp bakar
            f = ease(ramp(t, 38.4, 39.0)) * (1 - ease(ramp(t, 40.0, 40.6)))
            P = K3.karis(P, K3.poz("sok", bas=10, boyun=4), f)
            bak = (-0.6, 0.5)
    else:
        su = wt0("K06", 0)
        ifade = "sok" if su - 0.1 <= t < su + 0.6 else "kararli"
        bak = (0.7, -0.2) if t >= su - 0.1 else sw(t, [(0, (-0.6, 0.2)), (50.3, (-0.3, 0.4))])
        agiz = konus(i, t, "o", "duz") if i else "duz"
        bas = -12 if t >= su - 0.1 else sw(t, [(0, 2), (50.3, 8)])
        P = K3.poz("dinlen", bas=bas, govde=2 + nef, f_omuz=12, f_dirsek=40, el_f="yumruk")
    kap = goz_kirp(t, 1) and agiz == "duz"
    kayra_ciz(F, 560, 1740 + nef * 3, 2.1, P, ifade, agiz, bak, kap, ter=True, tt=t, golge=(20, 12, 16, 0.5), nefes=3.2,
              zemin=False)
    yapraklar(F, t, 7, 0.7, 1, yakin=True)
    on_ortam(F, t)
    return F


def s_yukle(t, n):
    return ep3.s_yukle(t, n)


def s_yakin(t, n):
    im = post(yakin_F(t, n), n)
    hx, hy = math.sin(t * 0.9) * 5, math.sin(t * 1.3) * 4
    if t < M["scent"]:
        im = kamera(im, 1.02 + 0.05 * ramp(t, M["forest"], M["scent"]), 560, 760, hx, hy)
    else:
        im = kamera(im, 1.0 + 0.06 * ramp(t, M["think"], M["run"]), 560, 800, hx, hy)
    return ui(im, t)


# ---------------------------------------------------------------- koku + sürü
def s_suru(t, n):
    F = odak(2.5).copy()
    ortam(F, t)
    for k, (x0, v, y0) in enumerate(((-200, 70, 1235), (1250, -55, 1250), (300, 40, 1225))):   # sisteki siluetler
        kurt_silueti(F, x0 + v * (t - M["scent"]), y0, 0.3, W3.yuru(t / 1.1 + k * 0.3), ters=v > 0, a=0.5)
    p0 = M["pack"]
    for k, g in enumerate(SURU_GOZ):
        a = ramp(t, p0 + 0.1 + 0.22 * k, p0 + 0.25 + 0.22 * k)
        if a > 0:
            ekle(F, gozler_spr((g,)), 0, 0, a * (0.85 + 0.15 * math.sin(t * 7 + k)))
    for (x0, x1, y, s, ters, d0) in [(-420, 170, 1560, 0.62, True, 0.4), (1500, 920, 1570, 0.66, False, 0.6)]:
        e = ramp(t, p0 + d0, p0 + d0 + 2.0)
        if e > 0:
            x = lerp(x0, x1, ease(e))
            P = W3.yuru((t - p0) / 1.1, sinsi=True) if e < 1 else W3.karis(W3.poz("sinsi"), W3.poz("hirla"),
                                                                            0.5 + 0.5 * math.sin(t * 1.5))
            kurt_ciz(F, x, y, s, P, ters=ters, karanlik=0.25, tt=t)
            kurt_goz(F, x, y, s, P, ters, 0.7, 16)
    i = aktif(t, ["K04"])
    nef = math.sin(t * 2.4)
    if t < p0:
        e = ease(ramp(t, M["scent"] + 0.2, M["scent"] + 0.9))
        P = K3.karis(K3.poz("dinlen", govde=nef), K3.poz("sok", bas=12, boyun=6, f_omuz=58, f_dirsek=112), e)
        ifade = "korku"
        bak = sw(t, [(0, (-0.4, 0.6)), (42.4, (-0.3, 0.7)), (43.4, (0.5, 0.1))])
        agiz = konus(i, t, "o", "titrek") if i else "titrek"
        x = 560
    else:
        e = ease(ramp(t, p0 + 0.3, p0 + 1.0))
        P = K3.karis(K3.poz("sok", bas=12, boyun=6, f_omuz=58, f_dirsek=112), K3.poz("korku", govde=8 + nef), e)
        ifade = "korku"
        bak = sw(t, [(0, (0.5, 0.1)), (p0 + 0.9, (-0.7, 0.2)), (p0 + 1.9, (0.6, 0.2)), (47.2, (0.0, 0.1))])
        agiz = "titrek"
        x = 560 + 40 * ease(ramp(t, p0 + 1.2, p0 + 2.2)) + math.sin(t * 38) * 1.5
    kap = goz_kirp(t, 2) and agiz in ("titrek", "duz")
    kayra_ciz(F, x, 1560, 1.28, P, ifade, agiz, bak, kap, ter=True, tt=t, nefes=1.5)
    paste(F, on_cimen(), 0, 0)
    yapraklar(F, t, 10, 0.8, 2)
    on_ortam(F, t)
    kul(F, t, 5)
    im = post(F, n)
    dx, dy = sarsinti(t, p0, 0.4, 10)
    im = kamera(im, 1.0 + 0.05 * ramp(t, M["scent"], M["think"]), 560, 1000, dx + math.sin(t) * 4, dy)
    s, d = C["S01b"]
    pa = fade_in_out(t, s, s + d + 0.4, 0.15)
    pl = None
    if pa > 0:
        pl = (panel_lay(600, "⚠  UYARI  ⚠", ((yaz("S01b", t, [("Düşman", 1, 1), ("sayısı:", 2, 2), ("12", 3, 4)]), 52,
                                              (255, 236, 236)),), KIRMIZI, 180), pa)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- kaçış
ON_KURT = 1.15      # koşu başlangıcından kaç sn sonra yakın kurt geçer


def s_kosu(t, n):
    F = ep3.bg_kosu().copy()
    ortam(F, t)
    for k in range(3):   # orta katman ağaçlar: ön gövdeden yavaş, arka plandan hızlı (paralaks)
        xm = ((t - M["run"]) * 520 + k * 1150 + 300) % 3450 - 600
        paste(F, govde_spr(46, 20 + k), xm, 0, 0.55)
    for k in range(3):   # uzakta sürüyle koşan siluetler
        kurt_silueti(F, 700 + k * 150 + math.sin(t * 0.7 + k) * 60, 1190 + k * 12, 0.26 + 0.02 * k,
                     W3.dortnala(t / 0.44 + k * 0.3), a=0.45)
    for k, (x0, y0, s) in enumerate([(900, 1420, 0.55), (1060, 1470, 0.6)]):
        P = W3.dortnala(t / 0.46 + k * 0.37)
        xx = x0 + math.sin(t * 1.3 + k) * 40
        kurt_ciz(F, xx, y0, s, P, karanlik=0.35, tt=t, hiz_yok=True)
        kurt_goz(F, xx, y0, s, P, False, 0.8, 14)
    i = aktif(t, ["K07"])
    agiz = konus(i, t, "o", "dis") if i else "dis"
    faz = (t - M["run"]) / 0.62
    on_kurt = None
    t0 = M["run"] + ON_KURT
    if t0 <= t < t0 + 1.3:          # bir kurt kameraya çok yakından, Kayra'nın önünden geçer
        e = ramp(t, t0, t0 + 1.3)
        on_kurt = (lerp(1600, -900, e ** 1.15), 1860, W3.dortnala((t - t0) / 0.4))
    P = K3.kosu(faz)
    kayra_ciz(F, 500, 1270, 1.02, P, "kararli", agiz, (-0.7, 0.1), False, ter=True, tt=t, hiz=-1300, nefes=0.93)
    x = ((t - M["run"]) * 1300 + 900) % 3200 - 400
    paste(F, govde_spr(90, 1), x, 0)
    paste(F, on_cimen(), (t * 900) % 120 - 60, 0)
    if on_kurt:
        kx, ky, KP = on_kurt
        kurt_ciz(F, kx, ky, 1.5, KP, karanlik=0.3, tt=t, hiz_yok=True, zemin=False)
        kurt_goz(F, kx, ky, 1.5, KP, False, 1.0, 26)
    yapraklar(F, t, 16, 5.0, 3)        # koşu rüzgârı: yapraklar hızla geriye akar
    on_ortam(F, t * 3)
    kul(F, t, 6, 40, (255, 120, 80), 60)
    im = post(F, n)
    adim = abs(math.sin(math.pi * faz * 2))
    im = kamera(im, 1.05, 520, 1050, math.sin(t * 2.1) * 8, -adim * 8)
    return ui(im, t)


# ---------------------------------------------------------------- kılıç
KX, KY, KS = 850, 1330, 1.1       # Kayra'nın kılıç sahnesindeki yeri
KURT_DX = 90                      # kurdun atılırken son kaydığı mesafe (bıçakla buluşsun)


def kayra_kilic(te):
    """Kılıç koreografisi (sahne zamanı te): hazırla -> başın üstüne kaldır -> iki elle aşağı-ileri kes ->
    takip -> kılıca bak."""
    sl, lg = M["slash"], M["lunge"]
    nef = math.sin(te * 2.6)
    if te < sl - 0.42:
        P = K3.karis(K3.poz("korku"), K3.poz("kilic_hazir"), ease(ramp(te, lg, lg + 0.45)))
    elif te < sl - 0.14:
        P = K3.karis(K3.poz("kilic_hazir"), K3.poz("kilic_kaldir"), ease(ramp(te, sl - 0.42, sl - 0.16)))
    elif te < sl + 0.03:
        P = K3.karis(K3.poz("kilic_kaldir"), K3.poz("kilic"), ramp(te, sl - 0.14, sl + 0.03) ** 1.5)
    elif te < C["K09"][0] - 0.4:
        P = K3.poz("kilic", govde=20 - 3 * ease(ramp(te, sl + 0.03, sl + 0.6)) + nef * 0.6)
    else:
        P = K3.karis(K3.poz("kilic"), K3.poz("kilic_bak", govde=2 + nef), ease(ramp(te, C["K09"][0] - 0.4, C["K09"][0] + 0.3)))
    P["kilic_kan"] = ramp(te, sl - 0.02, sl + 0.05)
    return P


def kesik_izi(F, te):
    """Bıçağın son ~0.1 sn'de taradığı alan: sıcak beyaz, sönen yelpaze (gerçek hareket izi)."""
    sl = M["slash"]
    if not sl - 0.14 <= te < sl + 0.14:
        return
    fade = 1 - ramp(te, sl + 0.02, sl + 0.14)
    orn = []
    for k in range(7):
        tk = max(sl - 0.14, te - k * 0.01)
        P = kayra_kilic(tk)
        hx, hy = K3.nokta(KX, KY, KS, P, "kilic_kabza")
        ux, uy = K3.nokta(KX, KY, KS, P, "kilic_uc")
        orn.append(((hx + (ux - hx) * 0.55, hy + (uy - hy) * 0.55), (ux, uy)))

    def ciz(c):
        for k in range(len(orn) - 1):
            (m0, u0), (m1, u1) = orn[k], orn[k + 1]
            c.move_to(*m0); c.line_to(*u0); c.line_to(*u1); c.line_to(*m1); c.close_path()
            c.set_source_rgba(1, 0.9, 0.82, 0.22 * (1 - k / 6) ** 1.5 * fade)
            c.fill()
    paste(F, (K.ciz(ciz), 0, 0), 0, 0)


def _vurus_noktasi():
    P = kayra_kilic(M["slash"])
    hx, hy = K3.nokta(KX, KY, KS, P, "kilic_kabza")
    ux, uy = K3.nokta(KX, KY, KS, P, "kilic_uc")
    return hx + (ux - hx) * 0.5, hy + (uy - hy) * 0.5


def kurt_yarasi(F, te, x, y, a):
    """Kurdun omzunda kılıcın açtığı kesik: kurtla birlikte savrulur, kan sızar."""
    sl = M["slash"]
    vx, vy = _vurus_noktasi()
    ox, oy = vx - (40 + KURT_DX), vy - (1420 - 190)      # vuruş anında kurda göre konum
    cx, cy = x + ox, y + oy
    g = a * ramp(te, sl, sl + 0.04)

    def ciz(c):
        c.set_line_cap(K.cairo.LINE_CAP_ROUND)
        c.move_to(cx - 46, cy - 22); c.curve_to(cx - 15, cy - 8, cx + 10, cy + 4, cx + 44, cy + 26)
        c.set_source_rgba(0.42, 0.02, 0.05, 0.95 * g); c.set_line_width(13); c.stroke()
        c.move_to(cx - 40, cy - 20); c.curve_to(cx - 12, cy - 8, cx + 10, cy + 3, cx + 38, cy + 20)
        c.set_source_rgba(0.85, 0.18, 0.2, 0.8 * g); c.set_line_width(3.5); c.stroke()
        for k, (dx, L) in enumerate(((-24, 34), (-2, 50), (20, 30))):   # sızan kan
            u = min(1.0, (te - sl) / 0.5)
            c.move_to(cx + dx, cy - 10 + dx * 0.5); c.line_to(cx + dx + 2, cy - 10 + dx * 0.5 + L * u)
            c.set_source_rgba(0.45, 0.03, 0.06, 0.9 * g); c.set_line_width(6 - k); c.stroke()
    paste(F, (K.ciz(ciz), 0, 0), 0, 0)


def s_kilic(t, n):
    F = odak(2.0).copy()
    ortam(F, t)
    ekle(F, gozler_spr(((120, 1230, 0.7, 1), (960, 1250, 0.8, 0))), 0, 0)
    sl, lg = M["slash"], M["lunge"]
    # vuruş anı: kısa duraklama (hit-stop) sonra yetişir; ses/altyazı gerçek zamanda kalır
    te = sl + 0.24 * ((t - sl) / 0.24) ** 2 if sl <= t < sl + 0.24 else t
    # kurt: soldan dörtnala gelir, atılır, kılıç onu havada keser ve geri savurur
    if te < sl + 0.02:
        e1 = ramp(te, lg, sl - 0.55)
        e1 = 1 - (1 - e1) ** 2
        x = lerp(-640, 40, e1) + lerp(0, KURT_DX, ramp(te, sl - 0.55, sl))
        y = 1420 - 190 * math.sin(math.pi * 0.5 * ramp(te, sl - 0.55, sl)) * (te > sl - 0.55)
        P = W3.dortnala(te / 0.42) if te < sl - 0.55 else W3.poz("atil")
        a = 1.0
    else:
        e = ease(ramp(te, sl + 0.02, sl + 0.8))
        x, y = lerp(40 + KURT_DX, -560, e), 1230 - 120 * math.sin(math.pi * e * 0.6) + 260 * e * e
        P = W3.poz("atil", govde=lerp(-10, 50, e), cene=1.0)
        a = 1 - ramp(te, sl + 0.45, sl + 0.8)
    kurt_ciz(F, x, y, 1.0, P, ters=True, a=a, golge=(14, 10, 12, 0.5), tt=te,
             zemin=None if te < sl - 0.55 else False)
    if a > 0.3:
        kurt_goz(F, x, y, 1.0, P, True, 0.8 * a, 20)
    if te >= sl and a > 0:
        kurt_yarasi(F, te, x, y, a)
    # Kayra
    i = aktif(t, ["K08", "K09"])
    P = kayra_kilic(te)
    if te < sl - 0.14:
        ifade, agiz = "kararli", (konus(i, t, "bagir", "dis") if i else "dis")
    elif te < C["K09"][0] - 0.4:
        ifade, agiz = "kararli", "dis"
    else:
        ifade, agiz = "sakin", (konus(i, t, "o", "duz") if i else "duz")
    kap = goz_kirp(t, 3) and agiz == "duz"
    bak = (-0.8, 0.1) if te < C["K09"][0] - 0.4 else (-0.4, -0.6)     # sonra kılıca bakar
    kayra_ciz(F, KX, KY, KS, P, ifade, agiz, bak, kap, tt=te, nefes=1.3)
    kesik_izi(F, te)
    vx, vy = _vurus_noktasi()                                      # bıçağın kurda değdiği yer
    kan_sicrat(F, te, sl, vx, vy, (-0.45, -1.0), 90, 1.0, 5, yer=1840)
    kan_sicrat(F, te, sl + 0.03, vx + 10, vy + 10, (0.5, -0.7), 40, 0.8, 9, yer=1840)
    if sl <= te < sl + 0.6:
        ekle(F, isik_spr(240, (255, 230, 180), 0.7, 2.5), vx, vy, 0.8 * (1 - ramp(te, sl, sl + 0.6)))
    paste(F, on_cimen(), 0, 0)
    yapraklar(F, t, 10, 1.2, 4)
    on_ortam(F, t)
    kul(F, t, 7, 60, (255, 160, 90))
    im = post(F, n)
    dx, dy = sarsinti(t, sl, 0.5, 28)
    z = 1.0 + 0.08 * (1 - ramp(t, sl, sl + 0.4)) * (t >= sl) + 0.03 * ramp(t, lg, sl) * (t < sl)
    im = kamera(im, z, 450, 1050, dx + math.sin(t) * 4, dy)
    im = flas(im, 0.14 * fade_in_out(t, sl, sl + 0.02, 0.04))
    im = im.convert("RGBA")
    if sl + 0.05 <= t < sl + 1.9:
        aa = ramp(t, sl + 0.05, sl + 0.15) * (1 - ramp(t, sl + 1.5, sl + 1.9))
        pop = 1 + 0.25 * (1 - ramp(t, sl + 0.05, sl + 0.25))
        comp(im, hasar_lay(round(pop, 2)), aa, (0, int(-60 * ramp(t, sl, sl + 1.9))))
    s, d = C["S06"]
    pa = fade_in_out(t, s, s + d + 0.3, 0.15)
    pl = None
    if pa > 0:
        pl = (panel_lay(560, "◆  SİSTEM  ◆", ((yaz("S06", t, [("Kritik", 0, 0), ("vuruş.", 1, 1), ("11", 2, 3),
                                                                ("hasar.", 4, 4)]), 44, (235, 245, 255)),), MAVI, 180), pa)
    return ui(im.convert("RGB"), t, panel=pl)


# ---------------------------------------------------------------- dere
SU_Y = 1090


SU_YUKARI = 110   # yüz altyazı bandının (y~1150) üstünde kalsın
SU_X = 440      # Kayra'nın sudaki yeri (kenardan uzak, yüzü ay ışığında)


@functools.lru_cache(None)
def kok2_spr():
    """Kıyıdan suya kavis yapan, budaklı, kabuklu kökler (düz boru gibi değil); yüzü örtmez."""
    import random
    r = random.Random(13)
    def f(c):
        kokler = [  # noktalar: kıyıdan çıkar, kemerlenir, suya dalar
            ([(-60, 1010), (60, 990), (170, 1010), (250, 1070), (300, 1150)], 52),
            ([(-60, 1120), (40, 1110), (130, 1140), (190, 1200)], 40),
            ([(-60, 1210), (60, 1220), (150, 1270)], 34),
            ([(1140, 1130), (1010, 1110), (900, 1130), (840, 1180)], 30),
        ]
        for pts, w in kokler:
            n = len(pts)
            egri(c, boru(pts, [w * (1 - 0.55 * i / (n - 1)) for i in range(n)]))
            c.set_source_rgba(*K.rgb((30, 16, 18)))
            c.fill()
            for k in range(4):     # kabuk çizgileri: kök boyunca
                off = (k - 1.5) * w * 0.18
                q = [(x, y + off * (1 - 0.5 * i / (n - 1))) for i, (x, y) in enumerate(pts[:-1])]
                cizgi(c, q, (14, 6, 8), 2.2, 0.7)
            for i in range(1, n - 1):   # budak ve sarkan kılcal kökler
                x, y = pts[i]
                elips(c, x + r.uniform(-8, 8), y - w * 0.15, w * 0.16, w * 0.1)
                c.set_source_rgba(*K.rgb((16, 8, 10), 0.9)); c.fill()
                for _ in range(2):
                    x0 = x + r.uniform(-20, 20)
                    L = r.uniform(30, 80)
                    cizgi(c, [(x0, y + w * 0.3), (x0 + r.uniform(-8, 8), y + w * 0.3 + L * 0.5),
                              (x0 + r.uniform(-12, 12), y + w * 0.3 + L)], (24, 12, 14), 2.4, 0.9)
    k = K.ciz(f)
    K.kenar_isigi(k, K.norm((0.6, -1)), 3, (255, 110, 90), 0.8)
    k = K.doku(k, 71)
    k = K.ustune(K.dusen_golge(k, 10, 6, 10, 0.5), k)
    return ep3._kirp(k, 0, 0)


def su_ust(F, t):
    paste(F, su_spr(), math.sin(t * 0.9) * 8, math.sin(t * 1.3) * 2)
    ay_yansimasi(F, t, AY_DERE[0])
    paste(F, kok2_spr(), 0, 0)


def kayra_suda(F, t, y, ifade, agiz, kap, bak=(0.7, -0.2)):
    nef = math.sin(t * 2.0)
    P = K3.poz(None, govde=6 + nef, bas=-4, f_omuz=70 + nef * 4, f_dirsek=50, b_omuz=50, b_dirsek=60,
               el_f="gevsek", f_kalca=20, f_diz=40, b_kalca=-10, b_diz=30)
    kayra_ciz(F, SU_X, y - SU_YUKARI + math.sin(t * 1.6) * 4, 1.0, P, ifade, agiz, bak, kap, ter=True, tt=t, ay=AY_DERE, zemin=False,
              karanlik=0.14,     # suda, gölgede: orman sahnelerinden biraz karanlık (yüz patlamasın)
              nefes=None if M["hide"] <= t < M["pendant"] else 2.4,  # "nefes bile alma": buhar durur
              isik=(206, 120, 110))


def s_dere(t, n):
    F = bg_dere().copy()
    atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.18)
    atmos.sis(F, t, 980, 1200, (130, 32, 40), 0.28, 12, 4, 120)
    j, spl = M["jump"], M["jump"] + 1.85
    onde = False
    if t < spl:
        i = aktif(t, ["K10"])
        agiz = konus(i, t, "bagir", "dis") if i else "dis"
        if t < j + 1.27:
            e = ramp(t, j, j + 1.27)
            x, y = lerp(-260, 380, e), 1420
            P = K3.kosu((t - j) / 0.6)
        else:
            e = ramp(t, j + 1.27, spl)
            x, y = lerp(380, 560, e), lerp(1400, 1560, e) - 260 * math.sin(math.pi * e)
            P = K3.poz(None, govde=24 + 40 * e, f_kalca=70, f_diz=100, b_kalca=40, b_diz=110, f_omuz=150, f_dirsek=10,
                       b_omuz=130, b_dirsek=20, el_f="gevsek", bas=10)
        onde = t < j + 1.27 + (spl - j - 1.27) * 0.5
        kay = lambda: kayra_ciz(F, x, y, 0.95, P, "kararli", agiz, (0.8, 0.0), False, ters=True, tt=t, ay=AY_DERE,
                                zemin=None if t < j + 1.27 else False)
        if not onde:
            kay()
    elif t >= M["water"]:
        yy = lerp(1480, 1370, ease(ramp(t, M["water"], M["water"] + 0.6)))
        kayra_suda(F, t, yy, "korku", "titrek", goz_kirp(t, 4))
    su_ust(F, t)
    if t < spl and onde:
        kay()
    ep3.kul(F, t, 11, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, spl, 0.4, 18)
    im = kamera(im, 1.0, dx=dx, dy=dy)
    if spl <= t < spl + 1.0:
        im = im.convert("RGBA")
        d = ImageDraw.Draw(im)
        import random
        r = random.Random(5)
        tt = t - spl
        for _ in range(80):
            a = r.uniform(-2.7, -0.4)
            v = r.uniform(300, 1200)
            x = 560 + math.cos(a) * v * tt
            y = SU_Y + math.sin(a) * v * tt + 1400 * tt * tt
            rr = r.uniform(3, 12) * (1 - tt * 0.6)
            if y < SU_Y + 20:
                d.ellipse([x - rr, y - rr * 1.3, x + rr, y + rr * 1.3], fill=(255, 220, 220, int(230 * (1 - tt))))
        rw = 60 + 520 * tt
        d.ellipse([560 - rw, SU_Y - rw * 0.12, 560 + rw, SU_Y + rw * 0.12], outline=(255, 230, 230, int(200 * (1 - tt))),
                  width=6)
        im = im.convert("RGB")
    if spl + 0.12 <= t < M["water"] + 0.15:
        import random
        u = fade_in_out(t, spl + 0.25, M["water"] - 0.05, 0.15)
        alt = im.filter(ImageFilter.GaussianBlur(8))
        alt = Image.blend(alt, Image.new("RGB", (W, H), (50, 10, 26)), 0.55).convert("RGBA")
        d = ImageDraw.Draw(alt)
        r = random.Random(9)
        tt = t - spl
        for _ in range(40):
            x = r.uniform(80, 1000) + math.sin(tt * 6 + r.uniform(0, 6)) * 10
            y = r.uniform(900, 1900) - tt * r.uniform(300, 700)
            rr = r.uniform(5, 18)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(255, 210, 220, 160), width=3)
        im = Image.blend(im, alt.convert("RGB"), u)
    s, d = C["S07"]
    pa = fade_in_out(t, s, s + d + 0.4, 0.15)
    pl = None
    if pa > 0:
        pl = (panel_lay(576, "◆  SİSTEM  ◆", ((yaz("S07", t, tk("Koku izi silindi.", 0)), 46, (235, 245, 255)),), MAVI, 180), pa)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- Kızıl Diş
KD_S, KD_Y = 0.72, 712


def kd_poz(t):
    al, hd = M["alpha"], M["hide"]
    if t < al + 2.4:
        return W3.yuru((t - al) / 1.2)
    if t < C["S08"][0] + C["S08"][1]:
        P = W3.karis(W3.yuru(0.0), W3.poz("dur"), ease(ramp(t, al + 2.4, al + 2.9)))
        P["bas"] += 6 * math.sin(t * 0.8)
        return P
    if t < hd + 0.8:
        P = W3.karis(W3.poz("dur"), W3.poz("hirla"), ease(ramp(t, C["K11"][0] + 0.8, C["K11"][0] + 1.6)))
        return P
    P = W3.karis(W3.poz("hirla"), W3.poz("koklama"), ease(ramp(t, hd + 0.8, hd + 1.6)))
    P["bas"] += 5 * math.sin(t * 6) * ramp(t, hd + 1.4, hd + 1.8)   # koklarken burun oynar
    return P


def s_kizildis(t, n):
    F = bg_dere().copy()
    atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.18)
    al, hd = M["alpha"], M["hide"]
    x = lerp(1280, 760, ease(ramp(t, al, al + 2.5)))
    P = kd_poz(t)
    ekle(F, isik_spr(320, (200, 30, 24), 0.8, 1.6), x + 60, 760, 0.6)
    kurt_ciz(F, x, KD_Y, KD_S, P, yara=True, ay=AY_DERE, tt=t)
    kurt_goz(F, x, KD_Y, KD_S, P, False, 0.8 + 0.2 * math.sin(t * 6), 22)
    ekle(F, gozler_spr(((610, 1010, 0.6, 1), (700, 1035, 0.6, -1)), guc=0.6), 0, 0, ramp(t, al + 0.8, al + 1.4))
    atmos.sis(F, t, 980, 1200, (130, 32, 40), 0.28, 12, 4, 120)
    i = aktif(t, ["K11", "K12"])
    if t < hd:
        yy = 1370
        agiz = konus(i, t, "o", "titrek") if i else "titrek"
    else:
        yy = lerp(1370, 1520, ease(ramp(t, hd + 0.05, hd + 0.9)))   # ağzı suyun altına dek dalar
        agiz = konus(i, t, "fisilti", "duz", "fisilti") if i else "duz"
    kap = goz_kirp(t, 5) and agiz in ("duz", "titrek")
    kayra_suda(F, t, yy, "korku", agiz, kap)
    su_ust(F, t)
    ep3.kul(F, t, 11, 30)
    im = post(F, n)
    # S08 sırasında kamera Kızıl Diş'e yaklaşır (panel üstte, kurdun yüzü altında kalır)
    s8 = C["S08"][0]
    yak = ease(ramp(t, s8 - 0.7, s8)) * (1 - ease(ramp(t, C["K11"][0] - 0.7, C["K11"][0])))
    z = 1.0 + 0.1 * ease(ramp(t, al, al + 1.4)) * (1 - yak) + 0.35 * yak
    nab = 0.008 * abs(math.sin(math.pi * (t - hd) / 0.85)) if t > hd else 0
    dx, dy = sarsinti(t, al + 0.2, 0.5, 18)
    im = kamera(im, z + nab, lerp(800, x - 160, yak), lerp(900, 0, yak), dx, dy)
    s, d = C["S08"]
    pa = fade_in_out(t, s, s + d + 0.4, 0.15)
    pl = None
    if pa > 0:
        pl = (panel_lay(576, "⚠  SÜRÜ LİDERİ  ⚠", (
            (yaz("S08", t, [("Kızıl", 2, 2), ("Diş", 3, 3)]), 56, (255, 210, 200)),
            (yaz("S08", t, [("Seviye", 4, 4), ("9", 5, 5)]), 40, (255, 150, 140))), KIRMIZI, 240), pa)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- final
DERE_GOZ = [((380, 1000, 0.6, 1),), ((480, 1030, 0.6, -1),)]


def s_final(t, n):
    lv, lk = M["leave"], M["look"]
    if t < lk:
        F = bg_dere().copy()
        atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.18)
        for k, g in enumerate(DERE_GOZ):
            ekle(F, gozler_spr(g, guc=0.6), 0, 0, 1 - ramp(t, lv + 0.4 + 0.6 * k, lv + 0.8 + 0.6 * k))
        e = ramp(t, lv + 0.6, lv + 3.6)
        x = lerp(760, 1420, e)
        if t < lv + 0.6:
            P = W3.karis(W3.poz("koklama"), W3.poz("dur"), ease(ramp(t, lv, lv + 0.6)))
            ters = False
        else:
            P, ters = W3.yuru((t - lv) / 1.1), True
        kurt_ciz(F, x, KD_Y, KD_S, P, ters=ters, yara=True, ay=AY_DERE, tt=t)
        if not ters:
            kurt_goz(F, x, KD_Y, KD_S, P, False, 0.7, 22)
        atmos.sis(F, t, 980, 1200, (130, 32, 40), 0.28, 12, 4, 120)
        i = aktif(t, ["K14"])
        yy = lerp(1520, 1390, ease(ramp(t, lv + 1.2, lv + 2.0)))
        agiz = konus(i, t, "fisilti", "duz", "fisilti") if i else "duz"
        ifade = "korku" if t < lv + 1.4 else "sakin"
        kayra_suda(F, t, yy, ifade, agiz, goz_kirp(t, 6) and agiz == "duz")
        su_ust(F, t)
        ep3.kul(F, t, 11, 30)
        return ui(post(F, n), t)
    # büyük yakın çekim: Kızıl Diş başını çevirip bakar
    F = bg_dere_bulanik().copy()
    atmos.huzme(F, t, AY_DERE[0], AY_DERE[1], guc=0.25)
    s = 2.3
    P = W3.karis(W3.poz("dur", bas=-6), W3.poz("hirla", bas=12), ease(ramp(t, lk + 2.2, lk + 3.2)))
    P["dy"] += math.sin(t * 1.6) * 4
    g0x, g0y = W3.goz_konumu(0, 0, s, P)
    ox, oy = 520 - g0x, 900 - g0y
    kurt_ciz(F, ox, oy, s, P, yara=True, ay=(300, 300), golge=(24, 16, 20, 0.5), zemin=False, tt=t)
    ekle(F, isik_spr(70, (255, 60, 40), 1.0, 1.6), 520, 900, 0.8 + 0.3 * math.sin(t * 4) + 0.6 * fade_in_out(t, lk + 0.3, lk + 0.6, 0.2))
    atmos.sis(F, t, 1200, 1900, (120, 28, 36), 0.35, 20, 5, 90)
    ep3.kul(F, t, 13, 30)
    im = post(F, n)
    dx, dy = sarsinti(t, lk, 0.5, 26)
    im = kamera(im, 1.0 + 0.12 * ease(ramp(t, lk, M["end"])), 520, 900, dx, dy)
    im = flas(im, 0.6 * (1 - ramp(t, lk, lk + 0.25)), (255, 60, 50))
    im = flas(im, ramp(t, M["end"] - 0.6, M["end"]), (0, 0, 0))
    s0, d = C["S11"]
    pa = fade_in_out(t, s0, M["end"] - 0.6, 0.15) * (1 - ramp(t, M["end"] - 0.6, M["end"] - 0.1))
    pl = None
    if pa > 0:
        pl = (panel_lay(560, "⚠  GECE ETKİNLİĞİ  ⚠", (
            (yaz("S11", t, tk("Kızıl Ay'ın bitmesine:", 0)), 44, (255, 226, 220)),
            (yaz("S11", t, [("3", 3, 3), ("saat", 4, 4)]), 60, (255, 120, 110))), KIRMIZI, 250), pa)
    return ui(im, t, 1 - ramp(t, M["end"] - 0.6, M["end"]), panel=pl)


# ---------------------------------------------------------------- bağla
ep3.yakin_F = yakin_F
ep3.SAHNE[:] = [
    (0.0, M["recap"], s_kanca),
    (M["recap"], M["choice"], ep3.s_onceki),
    (M["choice"], M["forest"], ep3.s_secim),
    (M["forest"], M["scent"], s_yakin),
    (M["scent"], M["think"], s_suru),
    (M["think"], M["run"], s_yakin),
    (M["run"], M["lunge"], s_kosu),
    (M["lunge"], M["jump"], s_kilic),
    (M["jump"], M["alpha"], s_dere),
    (M["alpha"], M["pendant"], s_kizildis),
    (M["pendant"], M["leave"], ep3.s_kolye),
    (M["leave"], M["end"], s_final),
    (M["end"], ep3.TOTAL + 1, ep3.s_bitis),
]

if __name__ == "__main__":
    if sys.argv[1] == "still":
        os.makedirs(os.path.join(ep3.HERE, "kontrol"), exist_ok=True)
        for s in sys.argv[2:]:
            n = int(round(float(s) * FPS))
            ep3.kare(n).save(os.path.join(ep3.HERE, "kontrol", f"v3_{float(s):06.2f}.png"))
            print("ok", s, flush=True)
    elif sys.argv[1] == "render":
        ep3.render()
    elif sys.argv[1] == "son":
        ep3.son()
    elif sys.argv[1] in ("kapak", "fragman", "tanitim"):
        dizi.SAHNE[:] = ep3.SAHNE
        dizi.cli()
