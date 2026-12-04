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
                 kul, on_cimen, post, kamera, sarsinti, flas, glitch, panel_lay, yaz, tk, ui, konus, aktif, goz_kirp,
                 comp, hasar_lay, su_spr, kok_spr, bg_dere, bg_dere_bulanik, iz_spr, govde_spr, HOOK_GOZ, SURU_GOZ,
                 KIRMIZI, MAVI)
import b3
import kagit as K
import hacim
import atmos
import kayra3 as K3
import kurt3 as W3
import sinema

_ep3_ui = ep3.ui


def ui(im, t, *a, **kw):
    """Sinematik kamera (hareket bulanıklığı, el kamerası, lens) arayüzden önce; yalnız v3 dünyasında."""
    if t < M["recap"] or M["forest"] <= t < M["end"]:
        im = sinema.isle(im, int(round(t * FPS)), t)
    return _ep3_ui(im, t, *a, **kw)


ep3.ui = ui

import dudak
import lips
from words import WORDS


def konus(i, t, acik="o", kapali="duz", orta="fisilti"):
    """Harf tabanlı dudak senkronu; acik='bagir' bağırış, 'fisilti' fısıltı üslubu verir."""
    v = lips.level(i, t)
    if v < 0.08:
        return kapali
    stil = "bagir" if acik == "bagir" else ("fisilti" if acik == "fisilti" else "normal")
    kel = WORDS.get(i)
    if not kel:
        return ep3.konus(i, t, acik, kapali, orta)
    return dudak.vizem(kel, t, v, stil)   # WORDS zamanları mutlak

AY = b3.AY
AY_DERE = (800, 640)


# ------------------------------------------------------------ hacimli boyama
def boya3(parcalar, L3, isik=(196, 128, 116), ortam=(74, 56, 78), karsi=(0.7, -0.7), karsi_renk=(255, 110, 90),
          karsi_guc=0.55):
    out = np.zeros_like(parcalar[0][1])
    for ad, k, g, R in parcalar:
        hacim.isikla(k, L3, R, isik, ortam, 0.3 if ad == "sac" else 0.12, 40 if ad == "sac" else 20,
                     karsi, karsi_renk, karsi_guc)
        K.doku(k, abs(hash(ad)) % 997, 0.35 if ad in ("bas", "boyun") else 0.8)
        if g > 0:
            hacim.ao(k, out, 0.45, 8)
        K.yapistir(out, k, (6, 5, 6, 0.4) if g > 0 else None)
    return out


def isik3(x, y, ay=AY):
    v = K.norm((ay[0] - x, ay[1] - y))
    L = (v[0] * 0.6, v[1] * 0.6, 0.75)
    n = math.sqrt(sum(c * c for c in L))
    return tuple(c / n for c in L), (v[0], v[1])


def _kutu(x, y, s, lx0, lx1, ly0, ly1, ters):
    if ters:
        lx0, lx1 = -lx1, -lx0
    X0, X1 = max(0, int(x + lx0 * s)), min(W, int(x + lx1 * s))
    Y0, Y1 = max(0, int(y + ly0 * s)), min(H, int(y + ly1 * s))
    return X0, X1, Y0, Y1


# ------------------------------------------------------------ ikincil hareket (yay fiziği)
_YAY = {}


def yay(anahtar, t, x, y, hiz=None, k=90.0, c=9.0, surukle=0.011, sinir=24.0):
    """Kök hızına göre gecikmeli savrulma ofseti (yerel px). Kareler sırayla üretildiği için durum
    süreç içinde tutulur; ardışık olmayan karede (parça başı, kesme) dinlenmeden başlar."""
    dt = 1.0 / FPS
    st = _YAY.get(anahtar)
    if st is None or abs(t - st["t"] - dt) > 1e-3:
        st = dict(t=t, x=x, y=y, ox=0.0, oy=0.0, vx=0.0, vy=0.0)
        vx = vy = 0.0
    else:
        vx, vy = (x - st["x"]) / dt, (y - st["y"]) / dt
    if hiz is not None:
        vx += hiz
    hx, hy = -vx * surukle, -vy * surukle * 0.6
    ox, oy, ux, uy = st["ox"], st["oy"], st["vx"], st["vy"]
    h = dt / 4
    for _ in range(4):
        ax = k * (hx - ox) - c * ux
        ay = k * (hy - oy) - c * uy
        ux += ax * h; uy += ay * h
        ox += ux * h; oy += uy * h
    ox, oy = max(-sinir, min(sinir, ox)), max(-sinir, min(sinir, oy))
    _YAY[anahtar] = dict(t=t, x=x, y=y, ox=ox, oy=oy, vx=ux, vy=uy)
    return ox, oy


def yer_golgesi(F, k, X0, Y0, s, zemin=None, guc=0.55):
    """Karakterin ayak hizasında zemine düşen yumuşak temas gölgesi (ayın tersine hafif uzar)."""
    al = k[..., 3]
    satir = np.where(al.max(1) > 0.5)[0]
    if len(satir) == 0:
        return
    yb = satir[-1]
    alt = al[max(0, yb - int(40 * s)):yb + 1]
    sut = np.where(alt.max(0) > 0.5)[0]
    if len(sut) == 0:
        return
    cx = X0 + (sut[0] + sut[-1]) / 2
    gw = (sut[-1] - sut[0]) / 2 + 40 * s
    gy = Y0 + yb if zemin is None else zemin
    yuk = max(0.0, gy - (Y0 + yb))
    g = guc * math.exp(-yuk / (300 * s))
    gh = 16 * s + yuk * 0.05
    x0, x1 = int(max(0, cx - gw * 1.6)), int(min(W, cx + gw * 1.6))
    y0, y1 = int(max(0, gy - gh * 3)), int(min(H, gy + gh * 3))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    m = np.exp(-(((xx - cx) / gw) ** 2 + ((yy - gy) / gh) ** 2) * 1.6) * g
    F[y0:y1, x0:x1, :3] *= (1 - m)[..., None]


def kayra_ciz(F, x, y, s, P, ifade="sakin", agiz="duz", bak=(-0.5, 0.1), kapali=False, ter=False, ters=False,
              tt=0.0, ay=AY, a=1.0, golge=(16, 10, 14, 0.5), karanlik=0.0, isik=(196, 128, 116), hiz=None,
              zemin=None):
    # saç ve tunik: kök hızına bağlı yaylı savrulma + hafif esinti
    ox, oy = yay(("kayra", round(s, 2), ters), tt, x, y, hiz)
    yon = -1 if ters else 1
    P = dict(P)
    P["sac_dx"] = P.get("sac_dx", 0.0) + ox * yon / max(s, 0.3) * 1.2 + 2.0 * math.sin(tt * 1.7)
    P["sac_dy"] = P.get("sac_dy", 0.0) + oy / max(s, 0.3)
    P["etek_dx"] = P.get("etek_dx", 0.0) + ox * yon / max(s, 0.3) * 0.9 + 1.5 * math.sin(tt * 1.3 + 1)
    lx0 = -860 if P.get("kilic") is not None else -500
    X0, X1, Y0, Y1 = _kutu(x, y, s, lx0, 460, -700, 720, ters)
    if X1 - X0 < 8 or Y1 - Y0 < 8:
        return
    p = K3.kayra3_parcalar(x - X0, y - Y0, s, P, ifade=ifade, agiz=agiz, bak=bak, kapali=kapali, ter=ter,
                           ters=ters, w=X1 - X0, h=Y1 - Y0, tt=tt)
    L3, karsi = isik3(x, y - 400 * s, ay)
    k = boya3(p, L3, isik, karsi=(-karsi[0], karsi[1]))
    if karanlik:
        k[..., :3] *= 1 - karanlik
    if zemin is not False:
        yer_golgesi(F, k, X0, Y0, s, zemin, 0.55 * a)
    if golge:
        k = K.ustune(K.dusen_golge(k, *golge), k)
    paste(F, (k, 0, 0), X0, Y0, a)


def kurt_ciz(F, x, y, s, P, goz="kirmizi", ters=False, yara=False, ay=AY, a=1.0, karanlik=0.0,
             golge=(10, 8, 10, 0.45), zemin=None, tt=None, hiz_yok=False):
    # kuyruk: hızla geriye savrulur, dururken ağır ağır sallanır
    if tt is not None:
        ox, _ = yay(("kurt", round(s, 2), ters), tt, x, y, None, 60.0, 7.0, 0.02, 30.0)
        P = dict(P)
        if hiz_yok:
            ox = 18.0
        P["kuyruk"] = P.get("kuyruk", -20) - abs(ox) * 0.8
        P["kuyruk2"] = P.get("kuyruk2", -10) + 7 * math.sin(tt * 2.2 + s * 5) + ox * 0.3
    X0, X1, Y0, Y1 = _kutu(x, y, s, -620, 700, -460, 460, ters)
    if X1 - X0 < 8 or Y1 - Y0 < 8:
        return
    p = W3.kurt3_parcalar(x - X0, y - Y0, s, P, goz, ters, yara, w=X1 - X0, h=Y1 - Y0)
    L3, karsi = isik3(x, y - 100 * s, ay)
    k = boya3(p, L3, (176, 120, 122), (64, 52, 70), karsi=(-karsi[0], karsi[1]), karsi_guc=0.7)
    if karanlik:
        k[..., :3] *= 1 - karanlik
    if zemin is not False:
        yer_golgesi(F, k, X0, Y0, s, zemin, 0.5 * a)
    if golge:
        k = K.ustune(K.dusen_golge(k, *golge), k)
    paste(F, (k, 0, 0), X0, Y0, a)


def kurt_goz(F, x, y, s, P, ters=False, guc=0.8, r=22):
    gx, gy = W3.goz_konumu(x, y, s, P, ters)
    ekle(F, isik_spr(int(r), (255, 60, 40), 1.0, 1.5), gx, gy, guc)


def ortam(F, t, ay=AY, sis_alt=True):
    atmos.huzme(F, t, ay[0], ay[1], guc=0.2)
    atmos.sis(F, t, 980, 1500, (120, 30, 40), 0.3, 14, 1, 110)


def on_ortam(F, t):
    atmos.sis(F, t + 40, 1450, 2100, (90, 22, 30), 0.45, 30, 2, 70)


@functools.lru_cache(None)
def zemin_dokusu(tohum=11):
    """Orman zemini: perspektifle küçülen kuru yapraklar, ot öbekleri, dal parçaları."""
    import random as _r
    rnd = _r.Random(tohum)

    def f(c):
        for _ in range(1400):
            y = 1270 + (rnd.random() ** 0.7) * 650
            d = (y - 1240) / 680            # 0 uzak .. 1 yakın
            x = rnd.uniform(-20, W + 20)
            r = 2.5 + 11 * d * rnd.uniform(0.6, 1.2)
            renk = rnd.choice([(70, 24, 24), (96, 36, 30), (54, 18, 22), (120, 50, 36), (40, 14, 18)])
            c.save(); c.translate(x, y); c.rotate(rnd.uniform(0, 3.14)); c.scale(1, rnd.uniform(0.35, 0.55))
            c.arc(0, 0, r, 0, 6.2832); c.restore()
            c.set_source_rgba(*K.rgb(renk, rnd.uniform(0.45, 0.85))); c.fill()
        for _ in range(260):                # ot öbekleri
            y = 1280 + (rnd.random() ** 0.8) * 640
            d = (y - 1240) / 680
            x = rnd.uniform(0, W)
            for _k in range(rnd.randint(3, 7)):
                h = (10 + 38 * d) * rnd.uniform(0.6, 1.3)
                eg = rnd.uniform(-0.5, 0.5) * h
                c.move_to(x, y); c.curve_to(x, y - h * 0.5, x + eg * 0.5, y - h * 0.8, x + eg, y - h)
                c.set_line_width(1 + 1.6 * d)
                c.set_source_rgba(*K.rgb((18, 8, 10), 0.75)); c.stroke()
                x += rnd.uniform(-4, 4) * (0.5 + d)
        for _ in range(40):                 # dal parçaları
            y = 1300 + rnd.random() * 600
            d = (y - 1240) / 680
            x = rnd.uniform(0, W); L = (20 + 60 * d) * rnd.uniform(0.5, 1.2); a = rnd.uniform(-0.4, 0.4)
            c.move_to(x, y); c.line_to(x + L, y + L * a)
            c.set_line_width(1.5 + 3 * d); c.set_source_rgba(*K.rgb((30, 12, 12), 0.8)); c.stroke()
    return K.ciz(f, W, H)


@functools.lru_cache(None)
def orman_pus():
    t = b3.orman_kizil().copy()
    K.ustune(t, zemin_dokusu())
    return atmos.pus(t, 1150, (110, 26, 32), 0.22)


_AY_YAN = None


def ay_yansimasi(F, t, x=800, y0=1100, y1=1900, guc=0.55):
    """Suda ayın kırık kırık parlayan yansıma yolu (dalgayla titrer)."""
    global _AY_YAN
    if _AY_YAN is None:
        r = np.random.default_rng(5)
        _AY_YAN = r.uniform(0, 1, (220, 4))
    for k, (u, v, w, ph) in enumerate(_AY_YAN):
        y = y0 + (u ** 1.3) * (y1 - y0)
        d = (y - y0) / (y1 - y0)
        yay = 40 + 160 * d
        xx = x + (v - 0.5) * 2 * yay + math.sin(t * 1.7 + ph * 6) * 10 * (0.3 + d)
        par = max(0.0, math.sin(t * (2 + 3 * w) + ph * 20)) ** 2
        if par < 0.05:
            continue
        L = (8 + 40 * d) * (0.5 + w)
        hh = 1.5 + 2.5 * d
        X0, X1 = int(max(0, xx - L)), int(min(W, xx + L))
        Y0, Y1 = int(max(0, y - hh * 2)), int(min(H, y + hh * 2))
        if X1 <= X0 or Y1 <= Y0:
            continue
        yy, xs = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        m = np.exp(-((xs - xx) / L) ** 2 * 2 - ((yy - y) / hh) ** 2) * par * guc * (1 - 0.5 * d)
        F[Y0:Y1, X0:X1, :3] += m[..., None] * np.array((1.0, 0.45, 0.36), np.float32)


@functools.lru_cache(None)
def odak(sigma):
    """Alan derinliği: karakter önde netken arka plan lens bulanıklığı (yakın plan = daha çok)."""
    from scipy import ndimage
    t = orman_pus().copy()
    return ndimage.gaussian_filter(t, (sigma, sigma, 0)).astype(np.float32)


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
    kayra_ciz(F, 560, 1740 + nef * 3, 2.1, P, ifade, agiz, bak, kap, ter=True, tt=t, golge=(20, 12, 16, 0.5),
              zemin=False)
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
    kayra_ciz(F, x, 1560, 1.28, P, ifade, agiz, bak, kap, ter=True, tt=t)
    paste(F, on_cimen(), 0, 0)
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
def s_kosu(t, n):
    F = ep3.bg_kosu().copy()
    ortam(F, t)
    for k in range(3):   # orta katman ağaçlar: ön gövdeden yavaş, arka plandan hızlı (paralaks)
        xm = ((t - M["run"]) * 520 + k * 1150 + 300) % 3450 - 600
        paste(F, govde_spr(46, 20 + k), xm, 0, 0.55)
    for k, (x0, y0, s) in enumerate([(900, 1420, 0.55), (1060, 1470, 0.6)]):
        P = W3.dortnala(t / 0.46 + k * 0.37)
        xx = x0 + math.sin(t * 1.3 + k) * 40
        kurt_ciz(F, xx, y0, s, P, karanlik=0.35, tt=t, hiz_yok=True)
        kurt_goz(F, xx, y0, s, P, False, 0.8, 14)
    i = aktif(t, ["K07"])
    agiz = konus(i, t, "o", "dis") if i else "dis"
    faz = (t - M["run"]) / 0.62
    P = K3.kosu(faz)
    kayra_ciz(F, 500, 1270, 1.02, P, "kararli", agiz, (-0.7, 0.1), False, ter=True, tt=t, hiz=-1300)
    x = ((t - M["run"]) * 1300 + 900) % 3200 - 400
    paste(F, govde_spr(90, 1), x, 0)
    paste(F, on_cimen(), (t * 900) % 120 - 60, 0)
    on_ortam(F, t * 3)
    kul(F, t, 6, 40, (255, 120, 80), 60)
    im = post(F, n)
    adim = abs(math.sin(math.pi * faz * 2))
    im = kamera(im, 1.05, 520, 1050, math.sin(t * 2.1) * 8, -adim * 8)
    return ui(im, t)


# ---------------------------------------------------------------- kılıç
def s_kilic(t, n):
    F = odak(2.0).copy()
    ortam(F, t)
    ekle(F, gozler_spr(((120, 1230, 0.7, 1), (960, 1250, 0.8, 0))), 0, 0)
    sl, lg = M["slash"], M["lunge"]
    # kurt: soldan dörtnala gelir, atılır, kılıçla savrulur
    if t < sl + 0.1:
        e1 = ramp(t, lg, sl - 0.55)
        e1 = 1 - (1 - e1) ** 2          # hızla görünür olur, sonra atılmaya hazırlanır
        x = lerp(-640, 40, e1) + lerp(0, 90, ramp(t, sl - 0.55, sl))
        y = 1420 - 160 * math.sin(math.pi * ramp(t, sl - 0.55, sl + 0.25)) * (t > sl - 0.55)
        P = W3.dortnala(t / 0.42) if t < sl - 0.55 else W3.poz("atil")
        a = 1.0
    else:
        e = ease(ramp(t, sl + 0.1, sl + 0.8))
        x, y = lerp(110, -520, e), 1260 - 140 * math.sin(math.pi * e * 0.6)
        P = W3.poz("atil", govde=lerp(-10, 40, e), cene=1.0)
        a = 1 - ramp(t, sl + 0.5, sl + 0.85)
    kurt_ciz(F, x, y, 1.0, P, ters=True, a=a, golge=(14, 10, 12, 0.5), tt=t,
             zemin=None if t < sl - 0.55 else False)
    if a > 0.3:
        kurt_goz(F, x, y, 1.0, P, True, 0.8 * a, 20)
    # Kayra
    i = aktif(t, ["K08", "K09"])
    nef = math.sin(t * 2.6)
    if t < sl - 0.12:
        P = K3.karis(K3.poz("korku"), K3.poz("kilic_hazir"), ease(ramp(t, lg, lg + 0.5)))
        ifade, agiz = "kararli", (konus(i, t, "bagir", "dis") if i else "dis")
    elif t < C["K09"][0] - 0.4:
        P = K3.karis(K3.poz("kilic_hazir"), K3.poz("kilic"), ease(ramp(t, sl - 0.12, sl + 0.02)))
        ifade, agiz = "kararli", "dis"
    else:
        P = K3.karis(K3.poz("kilic"), K3.poz("kilic_hazir", kilic=170, govde=2 + nef), ease(ramp(t, C["K09"][0] - 0.4, C["K09"][0] + 0.3)))
        ifade, agiz = "sakin", (konus(i, t, "o", "duz") if i else "duz")
    kap = goz_kirp(t, 3) and agiz == "duz"
    kayra_ciz(F, 720, 1330, 1.1, P, ifade, agiz, (-0.8, 0.1), kap, tt=t)
    if sl <= t < sl + 0.35:
        paste(F, iz_spr(), 40, 60, 1 - ramp(t, sl + 0.1, sl + 0.35))
    if sl <= t < sl + 0.8:
        ekle(F, isik_spr(240, (255, 230, 180), 0.7, 2.5), 300, 1200, 1 - ramp(t, sl, sl + 0.8))
    paste(F, on_cimen(), 0, 0)
    on_ortam(F, t)
    kul(F, t, 7, 60, (255, 160, 90))
    im = post(F, n)
    dx, dy = sarsinti(t, sl, 0.5, 28)
    z = 1.0 + 0.08 * (1 - ramp(t, sl, sl + 0.4)) * (t >= sl) + 0.03 * ramp(t, lg, sl) * (t < sl)
    im = kamera(im, z, 450, 1050, dx + math.sin(t) * 4, dy)
    im = flas(im, 0.65 * fade_in_out(t, sl, sl + 0.04, 0.06))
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


def su_ust(F, t):
    paste(F, su_spr(), math.sin(t * 0.9) * 8, math.sin(t * 1.3) * 2)
    ay_yansimasi(F, t, AY_DERE[0])
    paste(F, kok_spr(), 0, 0)


def kayra_suda(F, t, y, ifade, agiz, kap, bak=(0.7, -0.2)):
    nef = math.sin(t * 2.0)
    P = K3.poz(None, govde=6 + nef, bas=-4, f_omuz=70 + nef * 4, f_dirsek=50, b_omuz=50, b_dirsek=60,
               el_f="gevsek", f_kalca=20, f_diz=40, b_kalca=-10, b_diz=30)
    kayra_ciz(F, 330, y + math.sin(t * 1.6) * 4, 1.0, P, ifade, agiz, bak, kap, ter=True, tt=t, ay=AY_DERE, zemin=False,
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
    ekle(F, gozler_spr(((380, 1000, 0.6, 1), (480, 1030, 0.6, -1)), guc=0.6), 0, 0, ramp(t, al + 0.8, al + 1.4))
    atmos.sis(F, t, 980, 1200, (130, 32, 40), 0.28, 12, 4, 120)
    i = aktif(t, ["K11", "K12"])
    if t < hd:
        yy = 1370
        agiz = konus(i, t, "o", "titrek") if i else "titrek"
    else:
        yy = lerp(1370, 1460, ease(ramp(t, hd + 0.05, hd + 0.9)))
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
        yy = lerp(1460, 1390, ease(ramp(t, lv + 1.2, lv + 2.0)))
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
