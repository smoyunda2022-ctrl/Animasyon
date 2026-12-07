"""Bölüm 12 "Sağ El" görüntü. Ortak motor: ../motor/dizi.py + ../motor/han.py; haydut: haydut.py

python3 sahne.py still <t> ...   -> kontrol/b12_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B12.mp4 (+ _1x)
python3 sahne.py kapak|fragman

Akış: soğuk açılış (kendi eli kılıcı boğazına dayar) -> giriş (öldü / mezardan başka biri çıktı / asıl sahibi)
-> el kılıcı kapar, haydudu keser, ipi keser -> %89 -> bıçak boğazda, eski Kayra -> toprağa 3 GÜN -> el kolyeyi koparır
-> gizlenme kapandı -> Hata Avcısı: HEDEF BULUNDU.
"""
import functools
import math
import os
import random
import sys

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "motor"))
sys.path.insert(0, HERE)
import dizi
from dizi import (W, H, FPS, M, C, cl, ramp, ease, lerp, fade_in_out, sw, aktif, goz_kirp, konus, paste, ekle,
                  isik_spr, post, kamera, sarsinti, flas, glitch, panel_lay, yaz, ui, kayra_ciz, bitis_karti,
                  KIRMIZI, MAVI, ALTIN, K3)
import han
import kagit as KG
from b3 import FB, FM, FI, fnt
from timeline import BOLUM, TOTAL
from words import WORDS

YESIL = (90, 220, 140)
MOR = (190, 120, 255)
GUN_ISIK = (206, 172, 150)
HOOK = M["hook"]


def wt(i, k):
    """i repliğinin k. kelimesinin başlangıcı (WORDS mutlak)."""
    return WORDS[i][k][1]

# ---------------------------------------------------------------- genel yardımcılar
def vflas(im, t, t0, guc, sure, renk=(255, 255, 255)):
    return flas(im, guc * (1 - ramp(t, t0, t0 + sure)), renk) if t >= t0 else im


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


@functools.lru_cache(None)
def eslestir(i, metin):
    """Panel kelimelerini söylenen kelimelere bağlar (yazı söylendiği anda belirir)."""
    soz = [_norm(w[0]) for w in WORDS.get(i, [])]
    if not soz:
        return tuple((d, 0, 0) for d in metin.split())
    out, k = [], 0
    for d in metin.split():
        n = _norm(d)
        j = next((j for j in range(k, len(soz)) if soz[j] == n), None)
        if j is None:
            j = min(k, len(soz) - 1)
        out.append((d, j, j))
        k = j + 1
    return tuple(out)


def panel(i, t, y, baslik, satirlar, renk, h=None, son=None, bas=None):
    s, d = C[i]
    pa = fade_in_out(t, bas if bas is not None else s, (son or s + d + 0.4), 0.15)
    if pa <= 0:
        return None
    sat = tuple((yaz(i, t, eslestir(i, m) if isinstance(m, str) else tuple(m)), b, r) for m, b, r in satirlar)
    return panel_lay(y, baslik, sat, renk, h), pa


def ilerleme_panel(t, i, baslik, ust, deger, vmax, metin, renk, son=None, y=620, ust_bas=42, bas=None, bar_a=1.0):
    s, d = C[i]
    pa = fade_in_out(t, bas if bas is not None else s, son or s + d + 0.4, 0.15)
    if pa <= 0:
        return None
    lay = panel_lay(y, baslik, ((yaz(i, t, eslestir(i, ust) if isinstance(ust, str) else tuple(ust)), ust_bas,
                                 (240, 240, 250)),), renk, 250).copy()
    if bar_a > 0:
        bar = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(bar)
        x0, x1, yy = 160, 920, y + 52
        d.rounded_rectangle([x0, yy - 6, x1, yy + 36], 10, fill=(12, 8, 18, 235), outline=renk + (255,), width=2)
        f = max(0.0, min(1.0, deger / vmax))
        if f > 0:
            d.rounded_rectangle([x0 + 4, yy - 2, x0 + 4 + (x1 - x0 - 8) * f, yy + 32], 8, fill=renk + (255,))
        d.text(((x0 + x1) / 2, yy + 15), metin, font=fnt(FB, 30), fill=(255, 255, 255, 255), anchor="mm",
               stroke_width=2, stroke_fill=(0, 0, 0, 255))
        if bar_a < 1:
            bar.putalpha(bar.getchannel("A").point(lambda v: int(v * bar_a)))
        lay.alpha_composite(bar)
    return lay, pa


def yuzen_yazi(im, t, t0, x, y, metin, renk=(255, 255, 255), boyut=64, alt=None, sure=1.6):
    tt = t - t0
    if not 0 <= tt < sure:
        return im
    a = 1 - ramp(tt, sure - 0.5, sure)
    sc = 1.0 + 0.5 * (1 - ease(ramp(tt, 0, 0.18)))
    im = im.convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    yy = y - 70 * ease(ramp(tt, 0, sure))
    d.text((x, yy), metin, font=fnt(FB, int(boyut * sc)), fill=renk + (int(255 * a),), anchor="mm",
           stroke_width=5, stroke_fill=(20, 12, 4, int(255 * a)))
    if alt:
        d.text((x, yy + boyut * 0.9), alt, font=fnt(FB, int(boyut * 0.55)), fill=(255, 245, 225, int(255 * a)),
               anchor="mm", stroke_width=3, stroke_fill=(20, 12, 4, int(255 * a)))
    im.alpha_composite(lay)
    return im.convert("RGB")


def bulanik(F, sigma):
    """Hızlı alan derinliği: çeyrek çözünürlükte bulanıklaştır, geri büyüt."""
    k = F.reshape(H // 4, 4, W // 4, 4, 4).mean((1, 3))
    k = ndimage.gaussian_filter(k, (sigma / 4, sigma / 4, 0))
    up = np.repeat(np.repeat(k, 4, 0), 4, 1)
    return ndimage.uniform_filter(up, (4, 4, 1)).astype(np.float32)


def yakin_bg(F0, x0, y0, w, sigma=8, kar=1.0):
    """Bir arka planın (x0, y0, w genişlik) bölgesini büyütüp bulanıklaştırır (yakın plan arka planı)."""
    h = w * H / W
    k = F0[int(y0):int(y0 + h), int(x0):int(x0 + w)]
    im = Image.fromarray(KG.bitir(k.copy())).resize((W, H), Image.BICUBIC)
    a = np.ones((H, W, 4), np.float32)
    a[..., :3] = np.asarray(im).astype(np.float32) / 255 * kar
    return bulanik(a, sigma)


def seviye(i, t):
    return dizi.lips.level(i, t) if i in C else 0.0


def cairo(F, fn):
    KG.ustune(F, KG.ciz(fn))


def yansit(F, ciz_fn, maske, al=0.5, ton=(0.78, 0.88, 1.0)):
    """Cam/ayna yansıması: ciz_fn(L) boş katmana çizer; maske (H, W, 1) içinde ton + saydamlıkla bindirilir."""
    L = KG.bos()
    ciz_fn(L)
    L[..., :3] *= np.array(ton, np.float32)
    a = L[..., 3:4] * maske * al
    F[..., :3] = F[..., :3] * (1 - a) + L[..., :3] * a


def dikdortgen_maske(x0, y0, x1, y1):
    m = np.zeros((H, W, 1), np.float32)
    m[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)] = 1
    return m


# ---------------------------------------------------------------- Kayra kol IK (hedefe el)
@functools.lru_cache(maxsize=4096)
def _ik_ara(P_items, hx, hy, kol):
    P = dict(P_items)
    en, eb = None, 1e18
    for om in range(-60, 200, 6):
        for dr in range(0, 166, 6):
            P["f_omuz" if kol == "f" else "b_omuz"] = om
            P["f_dirsek" if kol == "f" else "b_dirsek"] = dr
            x, y = K3.nokta(0, 0, 1, P, "el_" + kol, True)
            e = (x - hx) ** 2 + (y - hy) ** 2
            if e < eb:
                eb, en = e, (om, dr)
    om0, dr0 = en
    for om in range(om0 - 6, om0 + 7):
        for dr in range(max(0, dr0 - 6), dr0 + 7):
            P["f_omuz" if kol == "f" else "b_omuz"] = om
            P["f_dirsek" if kol == "f" else "b_dirsek"] = dr
            x, y = K3.nokta(0, 0, 1, P, "el_" + kol, True)
            e = (x - hx) ** 2 + (y - hy) ** 2
            if e < eb:
                eb, en = e, (om, dr)
    return en


def kol_ik(P, x, y, s, hedef, kol="f", ters=True):
    hx, hy = (hedef[0] - x) / s, (hedef[1] - y) / s
    if not ters:
        hx = -hx
    hed = ("f_omuz", "f_dirsek") if kol == "f" else ("b_omuz", "b_dirsek")
    anah = tuple(sorted((k, 0 if k in hed else (round(v, 1) if isinstance(v, float) else v)) for k, v in P.items()
                        if not isinstance(v, (list, dict, tuple))))
    om, dr = _ik_ara(anah, round(hx / 4) * 4, round(hy / 4) * 4, kol)
    P = dict(P)
    P["f_omuz" if kol == "f" else "b_omuz"] = om
    P["f_dirsek" if kol == "f" else "b_dirsek"] = dr
    return P


def el(x, y, s, P, kol="f", ters=True):
    return K3.nokta(x, y, s, P, "el_" + kol, ters)


def gogus(x, y, s, P, ters=True):
    """Kolyenin asıldığı nokta (boyun dibi, göğüs önü) dünya koordinatında."""
    j = K3.iskelet(P)
    bx, by = j["boyun0"]
    gx, gy = j["gogus"]
    lx, ly = bx * 0.2 + gx * 0.8, by * 0.2 + gy * 0.8 + 10
    return (x - lx * s if ters else x + lx * s), y + ly * s


def kayra_yakin(F, t, i, ifade, bak, x=470, y=1440, s=1.75, acik="o", P=None, isik=GUN_ISIK, ni=None, kolye=False,
                karanlik=0.06, kapali=None):
    P = P or K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-3, bas=0)
    agiz = konus(i, t, acik, "duz") if i else ("titrek" if ifade == "sok" else "duz")
    kp = (goz_kirp(t, 6) and agiz == "duz") if kapali is None else kapali
    kayra_ciz(F, x, y, s, P, ifade, agiz, bak, kp, ter=False, ters=True, tt=t, zemin=False, karanlik=karanlik,
              isik=isik, nokta_isik=ni)
    if kolye:
        gx, gy = gogus(x, y, s, P)
        cairo(F, lambda c: kolye_ciz(c, gx, gy, 0.55 * s, 1.0, t))


# ---------------------------------------------------------------- nesneler: kolye, sandık, harita
def kolye_ciz(c, x, y, s, catlak=1.0, t=0.0, zincir=True):
    """Umay'ın kolyesi: gümüş damla, mavi taş; catlak 0..1 (kızıl sızan çatlak)."""
    if zincir:
        for sx in (-1, 1):
            c.move_to(x, y - 70 * s)
            c.curve_to(x + sx * 40 * s, y - 90 * s, x + sx * 56 * s, y - 115 * s, x + sx * 62 * s, y - 140 * s)
            c.set_source_rgba(0.75, 0.76, 0.8, 0.95); c.set_line_width(max(1.2, 4 * s)); c.stroke()
    c.move_to(x, y - 70 * s)
    c.curve_to(x + 46 * s, y - 40 * s, x + 46 * s, y + 30 * s, x, y + 60 * s)
    c.curve_to(x - 46 * s, y + 30 * s, x - 46 * s, y - 40 * s, x, y - 70 * s)
    han.fill(c, (196, 198, 206), lw=max(1.2, 3 * s))
    KG.elips(c, x, y, 26 * s, 34 * s)
    c.set_source_rgba(0.3, 0.55, 0.85, 1); c.fill_preserve()
    c.set_source_rgba(0.1, 0.15, 0.25, 1); c.set_line_width(max(1, 2 * s)); c.stroke()
    KG.elips(c, x - 9 * s, y - 12 * s, 8 * s, 6 * s)
    c.set_source_rgba(0.85, 0.95, 1, 0.9); c.fill()
    if catlak > 0:
        nab = 0.6 + 0.4 * math.sin(t * 5)
        pts = [(x - 4 * s, y - 34 * s), (x + 6 * s, y - 12 * s), (x - 6 * s, y + 4 * s), (x + 8 * s, y + 20 * s),
               (x + 2 * s, y + 34 * s)]
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.set_source_rgba(1, 0.25, 0.2, 0.35 * catlak * nab); c.set_line_width(max(2, 9 * s)); c.stroke()
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.move_to(x + 6 * s, y - 12 * s); c.line_to(x + 18 * s, y - 16 * s)
        c.set_source_rgba(0.12, 0.05, 0.05, catlak); c.set_line_width(max(1, 2.6 * s)); c.stroke()


def sandik_ciz(c, x, y, s, kapak=0.0, kod=None, isik=0.0, t=0.0):
    """Eski sandık: (x, y) taban ortası; kapak 0..1 açılma; kod=(rakam1, rakam2) kilit tekerleri (float: dönüş)."""
    w, h = 300 * s, 170 * s
    # gövde
    c.rectangle(x - w / 2, y - h, w, h); han.fill(c, (104, 66, 38), lw=3 * s)
    for k in range(1, 4):
        c.move_to(x - w / 2, y - h + k * h / 4); c.line_to(x + w / 2, y - h + k * h / 4)
        c.set_source_rgba(0, 0, 0, 0.2); c.set_line_width(2 * s); c.stroke()
    for bx in (x - w / 2 + 34 * s, x + w / 2 - 34 * s):            # demir kuşaklar
        c.rectangle(bx - 12 * s, y - h, 24 * s, h); han.fill(c, (70, 70, 78), lw=2 * s)
        for ry in (y - h + 20 * s, y - 24 * s):
            KG.daire(c, bx, ry, 4 * s); c.set_source_rgba(0.75, 0.75, 0.8, 1); c.fill()
    # içerik (kapak açıkken): ışık + defter
    if kapak > 0:
        c.save()
        c.rectangle(x - w / 2 + 8 * s, y - h - 40 * s, w - 16 * s, 46 * s)
        c.set_source_rgba(0.12, 0.07, 0.04, 1); c.fill()
        c.rectangle(x - 80 * s, y - h - 20 * s, 150 * s, 22 * s); han.fill(c, (120, 40, 36), lw=2 * s)
        c.restore()
        if isik > 0:
            g = KG.cairo.RadialGradient(x, y - h - 10 * s, 10 * s, x, y - h - 10 * s, 260 * s)
            g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.75 * isik)
            g.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
            c.arc(x, y - h - 10 * s, 260 * s, 0, 2 * math.pi); c.set_source(g); c.fill()
    # kapak: arka kenardan menteşeli, açıldıkça yukarı-geri kalkar (perspektif kısalma)
    kh = 70 * s
    ky = y - h
    yuk = kh * (1 - 1.9 * kapak) if kapak < 0.5 else -kh * (0.9 * (kapak - 0.5) / 0.5 + 0.0)
    if kapak < 0.5:
        c.move_to(x - w / 2 - 6 * s, ky); c.line_to(x + w / 2 + 6 * s, ky)
        c.curve_to(x + w / 2, ky - yuk * 1.2, x - w / 2, ky - yuk * 1.2, x - w / 2 - 6 * s, ky)
        c.close_path(); han.fill(c, (120, 78, 44), lw=3 * s)
        c.move_to(x - w / 2 - 6 * s, ky); c.line_to(x + w / 2 + 6 * s, ky)
        c.set_source_rgba(0.27, 0.27, 0.3, 1); c.set_line_width(10 * s); c.stroke()
    else:
        u = (kapak - 0.5) / 0.5
        top = ky - 36 * s - 110 * s * u
        c.move_to(x - w / 2 - 6 * s, ky - 36 * s); c.line_to(x + w / 2 + 6 * s, ky - 36 * s)
        c.line_to(x + w / 2 + 16 * s, top); c.curve_to(x + w / 4, top - 24 * s * u, x - w / 4, top - 24 * s * u,
                                                       x - w / 2 - 16 * s, top)
        c.close_path()
        han.fill(c, (150, 100, 58), lw=3 * s)
        for k in range(1, 4):
            yy = ky - 36 * s - (110 * s * u) * k / 4
            c.move_to(x - w / 2 - 6 * s - 10 * s * k / 4, yy); c.line_to(x + w / 2 + 6 * s + 10 * s * k / 4, yy)
            c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(2 * s); c.stroke()
        if isik > 0:
            c.move_to(x - w / 2 - 6 * s, ky - 36 * s); c.line_to(x + w / 2 + 6 * s, ky - 36 * s)
            c.line_to(x + w / 2 + 16 * s, top); c.line_to(x - w / 2 - 16 * s, top); c.close_path()
            c.set_source_rgba(1, 0.85, 0.5, 0.35 * isik); c.fill()
    # kilit
    lx, ly = x, y - h + 40 * s
    if kapak < 0.5:
        sh = 0.0 if kod is None or not isinstance(kod, tuple) else 0.0
        c.rectangle(lx - 44 * s, ly - 30 * s, 88 * s, 70 * s); han.fill(c, (176, 140, 60), lw=2.4 * s)
        # kanca (açılınca yukarı fırlar)
        ac = 1.0 if kapak > 0 else 0.0
        c.arc(lx, ly - 30 * s - 10 * s * ac, 26 * s, math.pi, 2 * math.pi)
        c.set_source_rgba(0.6, 0.6, 0.64, 1); c.set_line_width(8 * s); c.stroke()
        if kod is not None:
            for j, v in enumerate(kod):
                tx = lx + (j - 0.5) * 38 * s
                c.rectangle(tx - 15 * s, ly - 18 * s, 30 * s, 44 * s); han.fill(c, (40, 34, 30), lw=1.6 * s)
                c.save(); c.rectangle(tx - 15 * s, ly - 18 * s, 30 * s, 44 * s); c.clip()
                taban = math.floor(v)
                kay = v - taban
                for dd in (0, 1):
                    rk = int(taban + dd) % 10
                    yy = ly + 4 * s - (kay - dd) * 40 * s
                    c.set_font_size(30 * s)
                    c.select_font_face("DejaVu Sans Mono", 0, 1)
                    ext = c.text_extents(str(rk))
                    c.move_to(tx - ext.width / 2 - ext.x_bearing, yy + ext.height / 2)
                    c.set_source_rgba(1, 0.92, 0.7, 1); c.show_text(str(rk))
                c.restore()
                c.rectangle(tx - 15 * s, ly - 18 * s, 30 * s, 44 * s)
                g = KG.cairo.LinearGradient(0, ly - 18 * s, 0, ly + 26 * s)
                g.add_color_stop_rgba(0, 0, 0, 0, 0.6); g.add_color_stop_rgba(0.35, 0, 0, 0, 0)
                g.add_color_stop_rgba(0.65, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.6)
                c.set_source(g); c.fill()


def harita_ciz(c, x, y, s, t=0.0, x_nab=1.0, a=1.0):
    """Yarım harita (sağ kenarı yırtık): han, yol, orman, mezarlık + kırmızı X. (x, y) merkez."""
    w, h = 380 * s, 300 * s
    x0, y0 = x - w / 2, y - h / 2
    r = random.Random(4)
    c.move_to(x0, y0)
    c.line_to(x0 + w * 0.9, y0)
    for k in range(1, 12):
        c.line_to(x0 + w * (0.88 + 0.12 * r.random()), y0 + h * k / 12)
    c.line_to(x0 + w * 0.9, y0 + h)
    c.line_to(x0, y0 + h)
    c.close_path()
    c.set_source_rgba(0.88, 0.8, 0.62, a); c.fill_preserve()
    c.set_source_rgba(0.35, 0.24, 0.12, a); c.set_line_width(2.5 * s); c.stroke()
    ink = (0.3, 0.2, 0.12, 0.9 * a)
    # yol (kesik çizgi)
    c.set_dash([10 * s, 8 * s])
    c.move_to(x0 + 40 * s, y0 + h - 40 * s)
    c.curve_to(x0 + 120 * s, y0 + h - 120 * s, x0 + 160 * s, y0 + 140 * s, x0 + 260 * s, y0 + 110 * s)
    c.set_source_rgba(*ink); c.set_line_width(3 * s); c.stroke()
    c.set_dash([])
    # han (ev simgesi)
    hx, hy = x0 + 50 * s, y0 + h - 50 * s
    c.rectangle(hx - 18 * s, hy - 14 * s, 36 * s, 26 * s); c.set_source_rgba(*ink); c.set_line_width(2.4 * s); c.stroke()
    c.move_to(hx - 24 * s, hy - 12 * s); c.line_to(hx, hy - 34 * s); c.line_to(hx + 24 * s, hy - 12 * s); c.stroke()
    # orman
    for k in range(7):
        tx = x0 + 70 * s + (k % 4) * 34 * s + r.random() * 10 * s
        ty = y0 + 70 * s + (k // 4) * 40 * s
        c.move_to(tx, ty - 22 * s); c.line_to(tx + 14 * s, ty + 8 * s); c.line_to(tx - 14 * s, ty + 8 * s)
        c.close_path(); c.set_source_rgba(*ink); c.set_line_width(2 * s); c.stroke()
    # mezarlık: haçlar
    mx, my = x0 + 270 * s, y0 + 120 * s
    for k in range(4):
        cx_, cy_ = mx - 40 * s + k * 26 * s, my + 34 * s + (k % 2) * 12 * s
        c.move_to(cx_, cy_ - 16 * s); c.line_to(cx_, cy_ + 12 * s)
        c.move_to(cx_ - 8 * s, cy_ - 8 * s); c.line_to(cx_ + 8 * s, cy_ - 8 * s)
        c.set_source_rgba(*ink); c.set_line_width(2.6 * s); c.stroke()
    # kırmızı X
    nab = (0.75 + 0.25 * math.sin(t * 7)) * x_nab
    for ww, al in ((14, 0.25 * nab), (6, 0.95)):
        c.move_to(mx - 22 * s, my - 22 * s); c.line_to(mx + 22 * s, my + 22 * s)
        c.move_to(mx + 22 * s, my - 22 * s); c.line_to(mx - 22 * s, my + 22 * s)
        c.set_source_rgba(0.85, 0.1, 0.08, al * a); c.set_line_width(ww * s); c.stroke()


# ---------------------------------------------------------------- arka planlar
@functools.lru_cache(None)
def oda_sabah_spr():
    """Han odası, sabah: solda pencere (güneş huzmesi), sağda duvar aynası + lavabo (leğen, ibrik)."""
    def f(c):
        r = random.Random(9)
        han._ahsap_doku(c, 0, 0, 1080, 1920, (110, 76, 48), 70, r, dik=True)
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgba(0, 0, 0, 0.1); c.fill()
        c.rectangle(0, 250, 1080, 40); han.fill(c, (60, 40, 26), lw=2)
        # pencere (sol): sabah göğü
        c.rectangle(-20, 360, 260, 520); han.fill(c, (60, 40, 26), lw=3)
        g = KG.cairo.LinearGradient(0, 380, 0, 860)
        g.add_color_stop_rgb(0, 0.62, 0.78, 0.95); g.add_color_stop_rgb(1, 0.98, 0.86, 0.66)
        c.rectangle(-8, 376, 232, 488); c.set_source(g); c.fill()
        for bx, bh in ((-8, 120), (60, 170), (130, 110)):
            c.move_to(bx, 864); c.line_to(bx, 864 - bh); c.line_to(bx + 35, 864 - bh - 30); c.line_to(bx + 70, 864 - bh)
            c.line_to(bx + 70, 864); c.close_path(); c.set_source_rgba(0.55, 0.5, 0.55, 1); c.fill()
        c.move_to(110, 360); c.line_to(110, 880); c.move_to(-20, 620); c.line_to(240, 620)
        c.set_source_rgba(0.24, 0.16, 0.1, 1); c.set_line_width(12); c.stroke()
        c.rectangle(-30, 870, 290, 26); han.fill(c, (110, 74, 44), lw=2)
        # duvar aynası (sağ): çerçeve + cam
        c.rectangle(560, 330, 420, 620); han.fill(c, (98, 62, 30), lw=3)
        c.rectangle(574, 344, 392, 592); han.fill(c, (150, 108, 52), lw=2)
        g = KG.cairo.LinearGradient(590, 360, 950, 920)
        g.add_color_stop_rgb(0, 0.46, 0.5, 0.52); g.add_color_stop_rgb(1, 0.28, 0.3, 0.33)
        c.rectangle(590, 360, 360, 560); c.set_source(g); c.fill()
        # aynada odanın karşı duvarı (koyu ahşap + pencere ışığı)
        c.rectangle(590, 360, 360, 560); c.set_source_rgba(0.4, 0.28, 0.18, 0.45); c.fill()
        c.rectangle(860, 420, 90, 260); c.set_source_rgba(0.95, 0.88, 0.7, 0.35); c.fill()
        # lavabo: ahşap sehpa + leğen + ibrik
        c.rectangle(540, 1000, 460, 28); han.fill(c, (126, 84, 48), lw=2.4)
        for lx in (570, 960):
            c.rectangle(lx - 12, 1028, 24, 300); han.fill(c, (100, 64, 36), lw=2)
        c.rectangle(560, 1180, 420, 18); han.fill(c, (100, 64, 36), lw=2)
        KG.elips(c, 720, 996, 120, 26); han.fill(c, (200, 200, 196), lw=2.4)
        KG.elips(c, 720, 992, 98, 16); c.set_source_rgba(0.55, 0.7, 0.8, 1); c.fill()
        c.move_to(890, 1000); c.curve_to(870, 940, 880, 900, 900, 880); c.line_to(930, 880)
        c.curve_to(950, 900, 960, 940, 940, 1000); c.close_path(); han.fill(c, (190, 120, 70), lw=2.2)
        c.move_to(900, 890); c.line_to(870, 870); c.set_source_rgba(0.45, 0.28, 0.16, 1); c.set_line_width(6); c.stroke()
        # havlu
        c.move_to(990, 1028); c.line_to(1010, 1028); c.line_to(1012, 1160); c.line_to(986, 1150); c.close_path()
        han.fill(c, (226, 220, 200), lw=1.8)
        # zemin
        c.rectangle(0, 1330, 1080, 590); c.set_source_rgb(0.32, 0.22, 0.14); c.fill()
        for yy in range(1340, 1920, 60):
            c.move_to(0, yy); c.line_to(1080, yy); c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(2); c.stroke()
    F = KG.ciz(f)
    # güneş huzmesi (pencereden çapraz)
    def h(c):
        c.move_to(0, 380); c.line_to(230, 380); c.line_to(760, 1700); c.line_to(200, 1920); c.line_to(0, 1920)
        c.close_path()
        g = KG.cairo.LinearGradient(100, 400, 600, 1700)
        g.add_color_stop_rgba(0, 1, 0.92, 0.7, 0.28); g.add_color_stop_rgba(1, 1, 0.9, 0.7, 0.0)
        c.set_source(g); c.fill()
    cairo(F, h)
    return F


AYNA_CAM = (590, 360, 950, 920)


@functools.lru_cache(None)
def sokak_spr():
    """Kasaba sokağı, sabah: sıra evler (ahşap iskelet), han tabelası, arnavut kaldırımı, uzak kule."""
    def f(c):
        r = random.Random(21)
        g = KG.cairo.LinearGradient(0, 0, 0, 900)
        g.add_color_stop_rgb(0, 0.56, 0.72, 0.9); g.add_color_stop_rgb(1, 0.98, 0.88, 0.72)
        c.rectangle(0, 0, 1080, 1920); c.set_source(g); c.fill()
        KG.daire(c, 860, 300, 70); c.set_source_rgba(1, 0.97, 0.85, 0.9); c.fill()
        for k in range(5):                                      # bulut
            KG.elips(c, 160 + k * 60, 330 + (k % 2) * 16, 80, 26); c.set_source_rgba(1, 1, 1, 0.55); c.fill()
        # uzak çatılar + kule
        for bx in range(-40, 1100, 140):
            bh = 120 + r.random() * 120
            c.move_to(bx, 820); c.line_to(bx, 820 - bh); c.line_to(bx + 70, 820 - bh - 60); c.line_to(bx + 140, 820 - bh)
            c.line_to(bx + 140, 820); c.close_path(); c.set_source_rgba(0.62, 0.6, 0.66, 1); c.fill()
        c.rectangle(700, 380, 70, 440); c.set_source_rgba(0.58, 0.56, 0.62, 1); c.fill()
        c.move_to(690, 380); c.line_to(735, 300); c.line_to(780, 380); c.close_path(); c.fill()
        # sıra evler
        renkler = [(214, 196, 166), (196, 170, 140), (220, 206, 180), (190, 160, 130)]
        for k, (x0, x1) in enumerate(((-30, 300), (300, 640), (640, 900), (900, 1120))):
            top = 560 + (k % 2) * 50
            c.move_to(x0 - 10, top); c.line_to((x0 + x1) / 2, top - 170); c.line_to(x1 + 10, top); c.close_path()
            han.fill(c, (110, 60, 44), lw=3)
            c.rectangle(x0, top, x1 - x0, 1250 - top); han.fill(c, renkler[k], lw=3)
            for xx in np.linspace(x0 + 12, x1 - 12, 3):
                c.rectangle(xx - 10, top, 20, 1250 - top); han.fill(c, (84, 54, 34), lw=1.6)
            c.rectangle(x0, top + 240, x1 - x0, 20); han.fill(c, (84, 54, 34), lw=1.6)
            for wx in np.linspace(x0 + 70, x1 - 70, 2):         # pencereler (gündüz: koyu cam + gök yansıması)
                c.rectangle(wx - 42, top + 70, 84, 110); han.fill(c, (60, 70, 90), (70, 46, 30), 5)
                c.move_to(wx - 38, top + 170); c.line_to(wx + 20, top + 74)
                c.set_source_rgba(1, 1, 1, 0.25); c.set_line_width(10); c.stroke()
                c.rectangle(wx - 50, top + 180, 100, 14); han.fill(c, (110, 74, 44), lw=1.4)
                for j in range(4):                              # saksı çiçekleri
                    KG.daire(c, wx - 36 + j * 24, top + 176, 9)
                    c.set_source_rgba(*[(0.9, 0.3, 0.3), (0.95, 0.8, 0.3), (0.85, 0.4, 0.7), (0.95, 0.95, 0.9)][j], 1)
                    c.fill()
            dx = (x0 + x1) / 2
            c.move_to(dx - 55, 1250); c.line_to(dx - 55, 1070); c.curve_to(dx - 55, 1010, dx + 55, 1010, dx + 55, 1070)
            c.line_to(dx + 55, 1250); c.close_path(); han.fill(c, (92, 58, 34), lw=3)
        # zemin: kaldırım
        c.rectangle(0, 1250, 1080, 670); c.set_source_rgb(0.5, 0.46, 0.42); c.fill()
        for j, yy in enumerate(range(1262, 1920, 34)):
            hh = 30 + (yy - 1250) * 0.05
            off = (j % 2) * 30
            for xx in range(-60 + off, 1100, 60 + int((yy - 1250) * 0.06)):
                KG.elips(c, xx, yy, 26 + (yy - 1250) * 0.02, hh * 0.4)
                v = 0.52 + 0.08 * r.random()
                c.set_source_rgba(v, v * 0.95, v * 0.9, 1); c.fill_preserve()
                c.set_source_rgba(0.3, 0.28, 0.26, 0.5); c.set_line_width(1.5); c.stroke()
    return KG.ciz(f)


@functools.lru_cache(None)
def vitrin_spr():
    """Dükkân vitrini (cepheden): büyük cam, raflarda şişeler/kitaplar; cam koyu, gök yansıyor."""
    def f(c):
        r = random.Random(5)
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgb(0.62, 0.54, 0.44); c.fill()
        han._ahsap_doku(c, 0, 0, 1080, 1300, (150, 110, 70), 80, r, dik=True)
        c.rectangle(40, 330, 1000, 70); han.fill(c, (70, 40, 26), lw=3)           # tabela kirişi
        for k in range(6):
            KG.daire(c, 120 + k * 170, 365, 10); c.set_source_rgba(0.85, 0.7, 0.3, 1); c.fill()
        c.rectangle(60, 430, 960, 820); han.fill(c, (64, 40, 24), lw=4)           # çerçeve
        g = KG.cairo.LinearGradient(0, 450, 0, 1230)
        g.add_color_stop_rgb(0, 0.2, 0.24, 0.3); g.add_color_stop_rgb(1, 0.1, 0.11, 0.14)
        c.rectangle(84, 452, 912, 776); c.set_source(g); c.fill()
        for ry in (690, 960):                                                     # raflar + mallar
            c.rectangle(84, ry, 912, 16); han.fill(c, (90, 60, 36), lw=1.6)
            x = 110
            while x < 960:
                tip = r.random()
                if tip < 0.45:
                    hh = 70 + r.random() * 70
                    col = [(0.3, 0.55, 0.4), (0.5, 0.3, 0.5), (0.7, 0.5, 0.2), (0.3, 0.4, 0.7)][r.randrange(4)]
                    c.rectangle(x, ry - hh, 34, hh); c.set_source_rgba(*col, 0.85); c.fill()
                    c.rectangle(x + 10, ry - hh - 22, 14, 22); c.set_source_rgba(*col, 0.85); c.fill()
                    x += 52
                elif tip < 0.8:
                    for j in range(3):
                        hh = 90 + r.random() * 30
                        c.rectangle(x + j * 22, ry - hh, 20, hh)
                        c.set_source_rgba(*[(0.55, 0.2, 0.15), (0.2, 0.3, 0.45), (0.45, 0.35, 0.15)][j], 0.9); c.fill()
                    x += 80
                else:
                    KG.elips(c, x + 40, ry - 40, 40, 40); c.set_source_rgba(0.75, 0.6, 0.35, 0.8); c.fill()
                    x += 96
        c.rectangle(540, 430, 14, 820); han.fill(c, (64, 40, 24), lw=1.6)        # orta kayıt
        c.rectangle(40, 1250, 1000, 50); han.fill(c, (80, 52, 32), lw=3)          # denizlik
        c.rectangle(0, 1300, 1080, 620); c.set_source_rgb(0.5, 0.46, 0.42); c.fill()
        for yy in range(1310, 1920, 40):
            c.move_to(0, yy); c.line_to(1080, yy); c.set_source_rgba(0, 0, 0, 0.18); c.set_line_width(2); c.stroke()
    return KG.ciz(f)


VITRIN_CAM = (84, 452, 996, 1228)


def vitrin_maske():
    m = dikdortgen_maske(*VITRIN_CAM)
    m[:, 540:554] = 0
    for ry in (690, 960):
        m[ry:ry + 16] *= 0.3
    return m


@functools.lru_cache(None)
def bar_bg():
    F = han.han_ic_spr().copy()
    han.ates(F, 0.0, 190, 1080, 170, 150)
    k = F[200:1440, 380:1080]
    im = Image.fromarray(KG.bitir(k.copy())).resize((W, H), Image.BICUBIC)
    a = ndimage.gaussian_filter(np.asarray(im).astype(np.float32) / 255, (7, 7, 0))
    out = np.ones((H, W, 4), np.float32)
    out[..., :3] = a[..., :3] * np.array((0.95, 0.92, 0.9), np.float32)     # sabah: daha az kızıl
    return out


@functools.lru_cache(None)
def bar_yakin_bg():
    return bulanik(bar_bg().copy(), 10)


@functools.lru_cache(None)
def sokak_yakin_bg(x0, y0, w):
    return yakin_bg(sokak_spr(), x0, y0, w, 8, 0.8)



def sikke_ciz(c, x, y, r, a=1.0, don=0.0):
    """Altın sikke: don = dönme (0 düz, 1 yan)."""
    rx = r * max(0.18, abs(math.cos(don * math.pi)))
    KG.elips(c, x, y, rx, r)
    c.set_source_rgba(0.93, 0.73, 0.24, a); c.fill_preserve()
    c.set_source_rgba(0.45, 0.3, 0.08, a); c.set_line_width(max(1.2, r * 0.14)); c.stroke()
    KG.elips(c, x, y, rx * 0.62, r * 0.62)
    c.set_source_rgba(0.6, 0.42, 0.1, 0.6 * a); c.set_line_width(max(1, r * 0.08)); c.stroke()
    KG.elips(c, x - rx * 0.3, y - r * 0.35, rx * 0.25, r * 0.16)
    c.set_source_rgba(1, 1, 0.85, 0.85 * a); c.fill()


def sikke_yigin(c, x, y, r, n=3, a=1.0):
    for k in range(n):
        sikke_ciz(c, x + (k - 1) * r * 0.55, y - k * r * 0.35, r, a, 0.62)


# ---------------------------------------------------------------- B8 çarşı / demirci (kopya)
@functools.lru_cache(None)
def carsi_spr():
    F = sokak_spr().copy()

    def f(c):
        r = random.Random(12)
        for k, (x0, x1, r1, r2) in enumerate(((30, 330, (0.75, 0.2, 0.2), (0.95, 0.92, 0.85)),
                                               (390, 690, (0.2, 0.35, 0.65), (0.95, 0.85, 0.4)),
                                               (750, 1050, (0.25, 0.5, 0.3), (0.95, 0.92, 0.85)))):
            for px in (x0 + 10, x1 - 10):                                     # direkler
                c.rectangle(px - 7, 1000, 14, 300); han.fill(c, (96, 64, 38), lw=1.6)
            n = 6                                                             # çizgili tente + fisto
            w = (x1 - x0) / n
            for j in range(n):
                c.rectangle(x0 + j * w, 970, w, 60)
                c.set_source_rgb(*(r1 if j % 2 == 0 else r2)); c.fill()
                c.arc(x0 + j * w + w / 2, 1030, w / 2, 0, math.pi)
                c.set_source_rgb(*(r1 if j % 2 == 0 else r2)); c.fill()
            c.rectangle(x0, 970, x1 - x0, 60); c.set_source_rgba(0.2, 0.12, 0.08, 1); c.set_line_width(2.4); c.stroke()
            c.rectangle(x0 + 10, 1180, x1 - x0 - 20, 30); han.fill(c, (140, 96, 56), lw=2)   # tezgâh
            c.rectangle(x0 + 20, 1210, x1 - x0 - 40, 100); han.fill(c, (110, 74, 44), lw=2)
            for j in range(9):                                                # mallar
                gx = x0 + 34 + j * (x1 - x0 - 68) / 8
                if k == 0:
                    KG.daire(c, gx, 1168, 13)
                    c.set_source_rgb(*[(0.85, 0.2, 0.15), (0.95, 0.6, 0.15), (0.5, 0.7, 0.2)][j % 3]); c.fill_preserve()
                    c.set_source_rgba(0.2, 0.1, 0.05, 0.8); c.set_line_width(1.4); c.stroke()
                    KG.daire(c, gx + 12, 1150, 11)
                    c.set_source_rgb(*[(0.95, 0.6, 0.15), (0.5, 0.7, 0.2), (0.85, 0.2, 0.15)][j % 3]); c.fill()
                elif k == 1:
                    c.rectangle(gx - 12, 1130, 24, 50)
                    c.set_source_rgb(*[(0.6, 0.2, 0.45), (0.2, 0.45, 0.6), (0.8, 0.7, 0.3)][j % 3]); c.fill_preserve()
                    c.set_source_rgba(0.15, 0.1, 0.05, 0.8); c.set_line_width(1.4); c.stroke()
                else:
                    c.move_to(gx - 14, 1180); c.curve_to(gx - 22, 1140, gx - 8, 1126, gx, 1126)
                    c.curve_to(gx + 8, 1126, gx + 22, 1140, gx + 14, 1180); c.close_path()
                    han.fill(c, (180 + r.randint(-20, 20), 110, 70), lw=1.6)
    cairo(F, f)
    return F


YOLCULAR = [  # kişi, ayak y, ölçek, hız (px/sn, işaret yön), başlangıç x, sis
    ("kadin1", 1360, 0.5, 70, 100, 0.25), ("tuccar", 1370, 0.52, -60, 700, 0.25), ("ciftci", 1365, 0.5, 55, 520, 0.25),
    ("genc", 1372, 0.5, -80, 260, 0.25), ("yasli", 1368, 0.5, 40, 900, 0.25),
    ("asker", 1880, 0.95, -95, 900, 0.0), ("kadin2", 1900, 0.95, 80, -150, 0.0),
]


def yolcu_ciz(c, t, kisi, ayak, s, v, x0, sis, bas_=0.0):
    yol = W + 500
    x = (x0 + v * t + 250) % yol - 250
    yon = 1 if v > 0 else -1
    faz = abs(v) * t / (250 * s)
    w = 2 * math.pi * faz
    P = han._poz(ayakta=True, kalca_y=0, egim=3, bas=bas_ + 2 * math.sin(t * 1.3 + x0),
                 goz=0.0 if ((t + x0 * 0.01) * 0.37 % 1.0) < 0.04 else 1.0)
    P["adim"] = faz
    P["yakin"] = (20 + 45 * math.sin(w), -50 - 10 * abs(math.cos(w)))
    P["uzak"] = (20 - 45 * math.sin(w), -50 - 10 * abs(math.cos(w)))
    P["dy"] = -5 * abs(math.sin(w))
    y = ayak + 140 * s
    han.kisi_arka(c, x, y, s, yon, kisi, P, sis, 0.0, t)
    han.kisi_on(c, x, y, s, yon, kisi, P, sis, 0.0, t)


def kalabalik(F, t, uzak=True, yakin=True):
    if uzak:
        cairo(F, lambda c: [yolcu_ciz(c, t, *y) for y in YOLCULAR if y[1] < 1500])


def kalabalik_on(F, t):
    cairo(F, lambda c: [yolcu_ciz(c, t, *y) for y in YOLCULAR if y[1] >= 1500])


@functools.lru_cache(None)
def demirci_spr():
    def f(c):
        r = random.Random(8)
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgb(0.3, 0.27, 0.25); c.fill()
        for j, yy in enumerate(range(240, 1110, 70)):                        # taş duvar
            off = (j % 2) * 60
            for xx in range(-60 + off, 1100, 120):
                v = 0.36 + 0.07 * r.random()
                c.rectangle(xx + 3, yy + 3, 114, 64); c.set_source_rgb(v, v * 0.93, v * 0.86); c.fill()
        c.rectangle(0, 250, 1080, 40); han.fill(c, (60, 40, 26), lw=2)
        # silah rafı (sol)
        c.rectangle(40, 500, 200, 520); han.fill(c, (100, 66, 38), lw=2.4)
        for k in range(3):
            x = 80 + k * 60
            c.move_to(x, 560); c.line_to(x, 900); c.set_source_rgba(0.72, 0.74, 0.78, 1); c.set_line_width(12); c.stroke()
            c.move_to(x - 22, 560); c.line_to(x + 22, 560); c.set_source_rgba(0.45, 0.32, 0.18, 1); c.set_line_width(9); c.stroke()
            c.move_to(x, 520); c.line_to(x, 556); c.set_source_rgba(0.35, 0.22, 0.12, 1); c.set_line_width(9); c.stroke()
        KG.daire(c, 140, 960, 50); han.fill(c, (130, 40, 36), lw=2.4)
        KG.daire(c, 140, 960, 14); c.set_source_rgb(0.75, 0.7, 0.55); c.fill()
        # ocak (sağ): tuğla kemer + davlumbaz
        c.move_to(700, 260); c.line_to(1080, 260); c.line_to(1080, 560); c.line_to(760, 560); c.close_path()
        han.fill(c, (70, 60, 56), lw=2.4)
        c.rectangle(720, 560, 360, 450); han.fill(c, (140, 70, 50), lw=2.4)
        for j, yy in enumerate(range(570, 1010, 34)):
            for xx in range(720 + (j % 2) * 30, 1080, 60):
                c.rectangle(xx, yy, 58, 32); c.set_source_rgba(0.25, 0.1, 0.06, 0.6); c.set_line_width(1.6); c.stroke()
        c.move_to(790, 1010); c.line_to(790, 880); c.curve_to(790, 780, 1010, 780, 1010, 880); c.line_to(1010, 1010)
        c.close_path(); c.set_source_rgb(0.08, 0.04, 0.03); c.fill()
        # zemin
        c.rectangle(0, 1100, 1080, 820); c.set_source_rgb(0.24, 0.18, 0.13); c.fill()
    return KG.ciz(f)


def ocak(F, t, guc=1.0):
    han.ates(F, t, 900, 990, 190, 160, guc)
    han.isik_parla(F, 900, 900, 420, han.ATES, 0.4 * guc * (1 + 0.08 * math.sin(t * 9)))


def tezgah_ciz(c, x0=560):
    c.rectangle(x0, TEZ_Y + 20, W - x0 + 10, H - TEZ_Y); han.fill(c, (90, 62, 40), lw=3)
    for xx in range(x0 + 40, W, 120):
        c.rectangle(xx, TEZ_Y + 70, 90, 600); c.set_source_rgba(0, 0, 0, 0.14); c.set_line_width(3); c.stroke()
    c.rectangle(x0 - 30, TEZ_Y - 6, W - x0 + 40, 34); han.fill(c, (120, 84, 50), lw=2.4)


@functools.lru_cache(None)
def demirci_yakin_bg():
    F = demirci_spr().copy()
    ocak(F, 0.0)
    return yakin_bg(F, 260, 320, 760, 9)


def demirci_yakin(F, t, i, karanlik=0.0):
    s = 2.3
    P = han._poz(ayakta=True, kalca_y=0, egim=4 + 1.5 * math.sin(t * 1.3), bas=6,
                 goz=0.0 if (t * 0.31 % 1.0) < 0.05 else 1.0, agiz=0.55 * seviye(i, t) if i else 0.0)
    P["yakin"] = (30, -40)
    P["uzak"] = (10, -46)
    if karanlik:
        P["kas_endise"] = -1.0
    y = 700 + 685 * s
    cairo(F, lambda c: (han.kisi_arka(c, 640, y, s, -1, "demirci", P, 0.0, 0.8, t),
                        han.kisi_on(c, 640, y, s, -1, "demirci", P, 0.0, 0.8, t)))





# ================================================================ ortak (B10/B11'den)
import b5
import atmos
import haydut
import kayra as K2
from dizi import kul, kan_sicrat, hata_avcisi

def celik_kilic(c, a, b, kabza=40):
    """B8'de demirciden alınan demir kılıç (paslı değil): incelen bıçak, oluk, keskin kenar parıltısı, balçak.
    Haydudun kılıcı daha koyu ve çentikli."""
    hay = haydut._DURUM.get("aktif", False)
    d = KG.norm((b[0] - a[0], b[1] - a[1]))
    n = (-d[1], d[0])
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    P = lambda t, w: (a[0] + d[0] * t + n[0] * w, a[1] + d[1] * t + n[1] * w)
    c.move_to(*P(40, -15)); c.line_to(*P(L - 70, -10)); c.line_to(*P(L, 0)); c.line_to(*P(L - 70, 10))
    c.line_to(*P(40, 15)); c.close_path()
    g = KG.cairo.LinearGradient(*P(0, -15), *P(0, 15))
    ust, orta, alt = ((0.62, 0.62, 0.66), (0.4, 0.4, 0.44), (0.22, 0.22, 0.25)) if hay else \
        ((0.9, 0.92, 0.96), (0.62, 0.65, 0.7), (0.34, 0.35, 0.4))
    g.add_color_stop_rgb(0, *ust); g.add_color_stop_rgb(0.48, *orta); g.add_color_stop_rgb(0.52, *alt)
    g.add_color_stop_rgb(1, *[v * 1.25 for v in alt])
    c.set_source(g); c.fill_preserve()
    c.set_source_rgba(0.08, 0.08, 0.1, 0.9); c.set_line_width(2.2); c.stroke()
    KG.cizgi(c, [P(52, 0), P(L - 110, 0)], (40, 42, 48), 4, 0.7, False)            # oluk
    KG.cizgi(c, [P(56, -12), P(L - 60, -8)], (255, 255, 255), 2.2, 0.8, False)     # keskin kenar
    if hay:
        for t0 in (160, 250, 330):                                                  # çentikler
            KG.cizgi(c, [P(t0, 10), P(t0 + 6, 5), P(t0 + 12, 10)], (20, 20, 22), 2, 0.9, False)
    c.move_to(*P(26, -50)); c.line_to(*P(42, -46)); c.line_to(*P(42, 46)); c.line_to(*P(26, 50)); c.close_path()
    KG.doldur(c, (90, 86, 82) if hay else (150, 120, 60), (30, 26, 26), 2.0)        # balçak
    KG.egri(c, KG.boru([P(-kabza, 0), P(28, 0)], [19, 19]))
    KG.doldur(c, (40, 30, 26) if hay else (70, 46, 30), (30, 26, 26), 2.0)
    for t0 in range(-kabza + 12, 24, 14):
        KG.cizgi(c, [P(t0, -9), P(t0 + 8, 9)], (24, 16, 12), 2.0, 0.7, False)
    KG.daire(c, *P(-kabza - 7, 0), 13)
    KG.doldur(c, (90, 86, 82) if hay else (150, 120, 60), (30, 26, 26), 2.0)


def kilic_w(c, p0, p1, s, kabza=110):
    """Dünya koordinatında kılıç (ölçekli: kalınlık s ile)."""
    c.save(); c.translate(*p0); c.scale(s, s)
    celik_kilic(c, (0, 0), ((p1[0] - p0[0]) / s, (p1[1] - p0[1]) / s), kabza)
    c.restore()


def toz_bulut(F, t, t0, x, y, gen=160, sure=0.9, renk=(120, 115, 120), tohum=1):
    d = t - t0
    if not 0 <= d < sure:
        return
    q = d / sure

    def f(c):
        r = random.Random(tohum)
        for k in range(14):
            yon = r.choice((-1, 1))
            px = x + yon * (r.uniform(10, gen) * ease(min(1, q * 1.6)))
            py = y - r.uniform(0, 40) * q - 6
            rr = r.uniform(18, 46) * (0.5 + q)
            KG.daire(c, px, py, rr)
            c.set_source_rgba(renk[0] / 255, renk[1] / 255, renk[2] / 255, 0.28 * (1 - q))
            c.fill()
    cairo(F, f)


def kivilcim(F, t, t0, x, y, adet=22, sure=0.55, tohum=None, hiz=900):
    d = t - t0
    if not 0 <= d < sure:
        return

    def f(c):
        r = random.Random(int(t0 * 1000) if tohum is None else tohum)
        for k in range(adet):
            a = r.uniform(0, 2 * math.pi); v = r.uniform(0.3, 1.0) * hiz
            px = x + math.cos(a) * v * d; py = y + math.sin(a) * v * d + 1400 * d * d
            vx, vy = math.cos(a) * v, math.sin(a) * v + 2800 * d
            L = 0.022
            c.move_to(px, py); c.line_to(px - vx * L, py - vy * L)
            al = (1 - d / sure) ** 1.5
            c.set_source_rgba(1, 0.86, 0.5, al); c.set_line_width(3.2); c.stroke()
            c.move_to(px, py); c.line_to(px - vx * L * 0.4, py - vy * L * 0.4)
            c.set_source_rgba(1, 1, 0.9, al); c.set_line_width(1.6); c.stroke()
    cairo(F, f)
    if d < 0.12:
        g = 1 - d / 0.12
        han.isik_parla(F, x, y, 40, (255, 240, 200), 1.2 * g)
        han.isik_parla(F, x, y, 150, (255, 190, 120), 0.3 * g)


K2.kilic_ciz = celik_kilic


def fener_ciz(c, x, y, s=1.0, t=0.0):
    """Asılı demir fener: sallanır, içinde mum."""
    a = 0.06 * math.sin(t * 1.7)
    c.save(); c.translate(x, y); c.rotate(a); c.scale(s, s)
    c.move_to(0, -70); c.line_to(0, -40); c.set_source_rgba(0.1, 0.09, 0.08, 1); c.set_line_width(4); c.stroke()
    KG.elips(c, 0, -76, 12, 8); c.set_source_rgba(0.1, 0.09, 0.08, 1); c.set_line_width(3); c.stroke()
    c.move_to(-26, -40); c.line_to(26, -40); c.line_to(20, 40); c.line_to(-20, 40); c.close_path()
    c.set_source_rgba(1, 0.78, 0.45, 0.85); c.fill()
    KG.elips(c, 0, 6, 6, 14); c.set_source_rgba(1, 0.97, 0.8, 1); c.fill()
    for xx in (-24, 0, 24):
        c.move_to(xx, -42); c.line_to(xx * 0.8, 42); c.set_source_rgba(0.08, 0.07, 0.06, 1); c.set_line_width(4); c.stroke()
    c.rectangle(-30, -48, 60, 10); han.fill(c, (40, 36, 32), lw=1.5)
    c.rectangle(-24, 40, 48, 8); han.fill(c, (40, 36, 32), lw=1.5)
    c.restore()


def karga(c, x, y, s, kanat=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    KG.elips(c, 0, 0, 16, 9); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
    KG.daire(c, -14, -6, 6); c.fill()
    c.move_to(-20, -6); c.line_to(-30, -3); c.line_to(-20, -2); c.fill()
    c.move_to(14, 0); c.line_to(30, 6); c.line_to(14, 5); c.fill()
    c.move_to(-4, -2); c.curve_to(4, -20 - 18 * kanat, 16, -16 - 22 * kanat, 22, -10 - 26 * kanat); c.line_to(8, 2)
    c.close_path(); c.fill()
    c.restore()


MZ_Y = 1300            # mezarlığın zemin çizgisi (uzak)


KX_M = 540             # KAYRA mezarı


def tas(c, x, y, w, h, tip, egim=0.0, yazi=None, a=1.0):
    c.save(); c.translate(x, y); c.rotate(egim)
    if tip == "kemer":
        c.move_to(-w / 2, 0); c.line_to(-w / 2, -h + w / 2); c.arc(0, -h + w / 2, w / 2, math.pi, 0); c.line_to(w / 2, 0)
        c.close_path()
    elif tip == "hac":
        c.rectangle(-w * 0.14, -h, w * 0.28, h); c.rectangle(-w / 2, -h * 0.72, w, w * 0.28)
    else:
        c.move_to(-w / 2, 0); c.line_to(-w / 2, -h * 0.8); c.line_to(-w * 0.1, -h); c.line_to(w * 0.3, -h * 0.86)
        c.line_to(w / 2, -h * 0.9); c.line_to(w / 2, 0); c.close_path()
    v = 0.36
    g = KG.cairo.LinearGradient(-w / 2, 0, w / 2, 0)
    g.add_color_stop_rgba(0, v * 0.7, v * 0.72, v * 0.8, a); g.add_color_stop_rgba(0.6, v, v * 1.02, v * 1.1, a)
    g.add_color_stop_rgba(1, v * 0.55, v * 0.56, v * 0.62, a)
    c.set_source(g); c.fill_preserve()
    c.set_source_rgba(0.06, 0.06, 0.08, a); c.set_line_width(2.4); c.stroke()
    r = random.Random(int(x * 7 + y))
    for _ in range(int(w * h / 900)):                                   # yosun + çatlak lekesi
        KG.elips(c, r.uniform(-w * 0.4, w * 0.4), r.uniform(-h * 0.8, -4), r.uniform(2, 7), r.uniform(1.5, 5))
        c.set_source_rgba(0.16, 0.22, 0.14, 0.5 * a); c.fill()
    if yazi:
        c.select_font_face("DejaVu Serif", 0, 1); c.set_font_size(w * 0.2)
        e = c.text_extents(yazi)
        c.move_to(-e.width / 2 - e.x_bearing + 1.5, -h * 0.55 + 1.5); c.set_source_rgba(0.85, 0.88, 0.95, 0.25 * a)
        c.show_text(yazi)
        c.move_to(-e.width / 2 - e.x_bearing, -h * 0.55); c.set_source_rgba(0.06, 0.06, 0.08, 0.95 * a); c.show_text(yazi)
        c.set_font_size(w * 0.1)
        for k, s_ in enumerate(("— ✝ —",)):
            pass
    c.restore()


@functools.lru_cache(None)
def mezarlik_spr(durum="tumsek"):
    """Gece mezarlığı: ay, kurumuş ağaç, demir parmaklık, yamuk taşlar, sis yatağı; ortada KAYRA mezarı.
    durum: tumsek (taze toprak), cukur (kazılmış, kenarda toprak yığını)."""
    F = b5.yan_akis(0.0, 900, 1.0)

    def f(c):
        r = random.Random(11)
        c.rectangle(0, MZ_Y - 40, W, H - MZ_Y + 40)
        g = KG.cairo.LinearGradient(0, MZ_Y - 40, 0, H)
        g.add_color_stop_rgb(0, 0.09, 0.1, 0.13); g.add_color_stop_rgb(0.35, 0.08, 0.09, 0.1)
        g.add_color_stop_rgb(1, 0.03, 0.03, 0.04)
        c.set_source(g); c.fill()
        for _ in range(500):                                             # ot
            x = r.uniform(-10, W + 10); y = r.uniform(MZ_Y - 30, H)
            h = r.uniform(6, 18) * (0.5 + (y - MZ_Y) / 600)
            c.move_to(x, y); c.line_to(x + r.uniform(-5, 5), y - h)
            v = r.uniform(0.05, 0.14); c.set_source_rgba(v, v * 1.2, v, 0.9); c.set_line_width(2); c.stroke()
        # uzak parmaklık
        for x in range(0, W + 20, 26):
            c.move_to(x, MZ_Y - 20); c.line_to(x, MZ_Y - 110); c.set_source_rgba(0.03, 0.03, 0.05, 1); c.set_line_width(4); c.stroke()
            c.move_to(x - 5, MZ_Y - 104); c.line_to(x, MZ_Y - 120); c.line_to(x + 5, MZ_Y - 104); c.fill()
        for yy in (MZ_Y - 96, MZ_Y - 40):
            c.move_to(0, yy); c.line_to(W, yy); c.set_line_width(4); c.stroke()
        # kurumuş ağaç (sol)
        def dal(x, y, a, L, w, d):
            if d == 0 or L < 12:
                return
            x2, y2 = x + math.cos(a) * L, y + math.sin(a) * L
            c.move_to(x, y); c.line_to(x2, y2); c.set_source_rgb(0.02, 0.02, 0.03); c.set_line_width(w); c.stroke()
            dal(x2, y2, a - r.uniform(0.25, 0.6), L * r.uniform(0.6, 0.78), w * 0.68, d - 1)
            dal(x2, y2, a + r.uniform(0.2, 0.5), L * r.uniform(0.55, 0.75), w * 0.66, d - 1)
        c.move_to(110, MZ_Y + 60); c.curve_to(130, MZ_Y - 200, 100, MZ_Y - 400, 140, MZ_Y - 560)
        c.line_to(180, MZ_Y - 560); c.curve_to(150, MZ_Y - 400, 190, MZ_Y - 200, 200, MZ_Y + 60); c.close_path()
        c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
        dal(160, MZ_Y - 540, -1.3, 150, 22, 6)
        dal(160, MZ_Y - 500, -0.5, 170, 18, 6)
        dal(150, MZ_Y - 420, -2.4, 120, 14, 5)
        # uzak taşlar (küçük, sise gömülü)
        for k in range(16):
            x = r.uniform(30, W - 30); y = MZ_Y + r.uniform(-20, 30)
            if abs(x - KX_M) < 130:
                continue
            tas(c, x, y, r.uniform(24, 40), r.uniform(40, 70), r.choice(("kemer", "hac", "kirik")), r.uniform(-0.15, 0.15),
                a=0.75)
        # orta taşlar
        for x, y, w, h, tip, e in ((250, 1460, 80, 130, "kemer", -0.08), (860, 1470, 90, 150, "hac", 0.06),
                                   (980, 1400, 60, 100, "kirik", 0.12), (90, 1520, 90, 120, "kirik", -0.1)):
            tas(c, x, y, w, h, tip, e)
        # KAYRA mezarı
        tas(c, KX_M, 1405, 150, 230, "kemer", 0.03, "KAYRA")
        if durum == "tumsek":
            c.move_to(KX_M - 130, 1520); c.curve_to(KX_M - 120, 1440, KX_M + 120, 1440, KX_M + 130, 1520); c.close_path()
            han.fill(c, (58, 44, 34), lw=2)
            for _ in range(60):
                KG.daire(c, KX_M + r.uniform(-110, 110), r.uniform(1450, 1515), r.uniform(1.5, 4))
                c.set_source_rgba(0.12, 0.08, 0.06, 0.9); c.fill()
            for k in range(3):                                           # solmuş çiçekler (Umay)
                x = KX_M - 70 + k * 16
                c.move_to(x, 1452); c.line_to(x + 6, 1420); c.set_source_rgb(0.2, 0.25, 0.15); c.set_line_width(2.5); c.stroke()
                KG.daire(c, x + 6, 1418, 7); c.set_source_rgb(0.45, 0.22, 0.28); c.fill()
        else:
            c.move_to(KX_M - 150, 1500); c.line_to(KX_M + 150, 1500); c.line_to(KX_M + 180, 1580); c.line_to(KX_M - 180, 1580)
            c.close_path(); c.set_source_rgb(0.015, 0.01, 0.01); c.fill()
            c.move_to(KX_M + 170, 1540); c.curve_to(KX_M + 200, 1440, KX_M + 330, 1440, KX_M + 380, 1550); c.close_path()
            han.fill(c, (58, 44, 34), lw=2)
    cairo(F, f)
    return F


def karga_suru(F, t, kac=None):
    """Ağaçtaki kargalar; kac (zaman) verilirse biri havalanır."""
    def f(c):
        for k, (x, y) in enumerate(((230, MZ_Y - 640), (270, MZ_Y - 700), (90, MZ_Y - 600))):
            if kac is not None and k == 0 and t >= kac:
                d = t - kac
                karga(c, x + 320 * d, y - 260 * d, 1.0 + 0.4 * d, abs(math.sin(d * 18)))
            else:
                karga(c, x, y, 1.0, 0.1 * math.sin(t * 3 + k))
    cairo(F, f)


def mezar_ortam(F, t, sis_g=0.32):
    atmos.huzme(F, t, 700, 520, (150, 170, 220), 0.09)
    atmos.sis(F, t, 1180, 1560, (100, 110, 140), sis_g, 9, 5, 120)


@functools.lru_cache(None)
def _sis_on():
    G = np.zeros((H, W, 4), np.float32)
    atmos.sis(G, 0.0, 1500, 1920, (120, 130, 160), 0.4, 0, 21, 140)
    return G




# ================================================================ BÖLÜM 12 "Sağ El"
from words import phrase_chunks

ONCE = M["once"]
INTRO = M["intro"]
I2, I3 = INTRO + 1.1, INTRO + 2.2
KAP = M["kap"]
SAVUR = M["savur"]
VURUS = SAVUR + 0.55                 # bıçak haydudun boynunda durur (sol el bileği yakalar)
K02_CU = C["K02"][0] - 0.12
H_NECK = wt("K02", 1) - 0.1          # "onu!": haydut yakın, bıçak boynunda
IP = M["ip"]
KESIS = IP + 0.25                    # bıçak ipi keser, taşa çarpar (kıvılcım)
H01_T = C["H01"][0] - 0.1
KAC = M["kac"]
SENK = M["senk"]
DOKUZ = wt("S02", 3)                 # %90 -> %89
BOGAZ = M["bogaz"]
Y01_T = C["Y01"][0] - 0.1
GUN = wt("Y01", 1)                   # "gün": bıçak yakın
SONRA = wt("Y01", 2) - 0.05
YAZI = M["yazi"]
YAZ0, YAZ1 = YAZI + 0.05, YAZI + 1.45   # toprağa "3 GÜN"
K03_T = C["K03"][0] - 0.1
S03_T = C["S03"][0] - 0.1
KOLYE = M["kolye"]
K04_T = C["K04"][0] - 0.08
KOPAR = M["kopar"]
DUSER = KOPAR + 0.45                 # kolye çukura düşer
S04_T = C["S04"][0] - 0.1
Y02_T = M["y02"]
DONUS = C["Y02"][0] + C["Y02"][1] + 0.1   # göz normale döner
AVCI = M["avci"]
K05_T = C["K05"][0] - 0.1
S05_T = C["S05"][0] - 0.1
ATAK = M["atak"]
END = M["end"]

ATES = han.ATES
FENER_R = (255, 176, 96)
GECE_ISIK = (140, 150, 190)
KIZIL = (255, 40, 30)


# ---------------------------------------------------------------- HUD
S_SAAT = 1 * 3600 + 4 * 60


def saat_t(t):
    return S_SAAT + max(0.0, t - HOOK)


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=3, can=(34, 60), sayac_ad="SAAT", can_t=lambda t: 34, eld_t=lambda t: 5,
                 durum_t=lambda t: ("SENK %90",) if t < DOKUZ else ("SENK %89",), saat_t=saat_t,
                 enerji_t=lambda t: 50, enerji_max=50, seviye_t=lambda t: 3, canmax_t=lambda t: 60,
                 kayra_yaralar=("yanak",), sinema=[(HOOK, END)], rozet=(HOOK, HOOK + 3.0),
                 tanitim=dict(kapak_t=wt("Y01", 5), alt_baslik="SAĞ EL",
                              kanca=("Kendi eli", "onu öldürmek istiyor."),
                              fragman=[(0.0, ONCE, "serbest"),
                                       (SAVUR - 0.1, C["K02"][0] + C["K02"][1] + 0.1, "serbest"),
                                       (BOGAZ, C["Y01"][0] + C["Y01"][1] + 0.1, "serbest"),
                                       (KOLYE + 0.6, C["S04"][0] + C["S04"][1] + 0.1, "serbest")],
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- ortak
def kisi(F, t, x, y, s, P, ifade="sakin", agiz="duz", bak=(0.9, 0.0), kapali=False, ters=True, hay=None,
         karanlik=0.12, ni=None, zemin=None, isik=GECE_ISIK, nefes=None, parilti=True):
    if hay is None:
        kayra_ciz(F, x, y, s, P, ifade, agiz, bak, kapali, ter=False, ters=ters, tt=t, karanlik=karanlik,
                  isik=isik, nokta_isik=ni, zemin=zemin, nefes=nefes, parilti=parilti)
    else:
        with haydut.giy(hay):
            kayra_ciz(F, x, y, s + 0.001, P, ifade, agiz, bak, kapali, ter=False, ters=ters, tt=t + 7.3,
                      karanlik=karanlik + 0.06, isik=isik, nokta_isik=ni, zemin=zemin, nefes=nefes, parilti=False)


def bas_ile(P, hedef, s, ters=True):
    bx, by = K3.nokta(0, 0, s, P, "bas", ters)
    return hedef[0] - bx, hedef[1] - by


def vinyet(F, guc=0.55, cx=540, cy=900):
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt(((xx - cx) / 640.0) ** 2 + ((yy - cy) / 1000.0) ** 2)
    F[..., :3] *= (1 - guc * np.clip(d - 0.3, 0, 1.0))[..., None]


def gece_grade(F, k=0.12):
    rgb = F[..., :3]
    lum = rgb.mean(2, keepdims=True)
    F[..., :3] = rgb + k * (1 - np.clip(lum * 2.2, 0, 1)) * np.array([-0.04, 0.0, 0.07], np.float32)


def bitir(F, n, vin=0.55, cx=540, cy=900, grade=True):
    if grade:
        gece_grade(F)
    vinyet(F, vin, cx, cy)
    return post(F, n)


def fener_isik(F, t, x, y, guc=1.0, r=520):
    flk = 1 + 0.08 * math.sin(t * 13) + 0.05 * math.sin(t * 29 + 1)
    han.isik_parla(F, x, y, 70, (255, 230, 170), 0.9 * guc * flk)
    han.isik_parla(F, x, y + 40, r, FENER_R, 0.33 * guc * flk)


def yatay_bulanik(im, guc):
    """Hızlı kamera savrulması (whip pan) için yatay hareket bulanıklığı."""
    if guc <= 0.02:
        return im
    import cv2
    k = max(3, int(guc * 140) | 1)
    a = cv2.blur(np.asarray(im), (k, 1))
    return Image.fromarray(a)


def kirmizi_goz(F, x, y, s, P, a, ters=True):
    if a <= 0:
        return
    gx, gy = K3.nokta(x, y, s, P, "goz", ters)
    han.isik_parla(F, gx, gy, 8 * s, (255, 60, 40), 1.2 * a)
    han.isik_parla(F, gx, gy, 26 * s, KIZIL, 0.3 * a)


def kolye_temiz(F, t, x, y, s, P, a=1.0):
    """Onarılmış kolye boyunda: çatlaksız, mavi nabız."""
    gx, gy = gogus(x, y, s, P)
    cairo(F, lambda c: kolye_ciz(c, gx, gy, 0.55 * s, 0.0, t))
    if a > 0:
        p = 0.85 + 0.15 * math.sin(t * 4)
        han.isik_parla(F, gx, gy + 30 * s, 22 * s, (120, 180, 255), 0.18 * p * a)
    return gx, gy


@functools.lru_cache(None)
def sahne_bg(x0=120, y0=900, w=840, sig=3, kar=1.0):
    F = yakin_bg(mezarlik_spr("cukur"), x0, y0, w, sig)
    F[..., :3] *= kar
    return F


def zemin_on(c, y0=1420, renk=(0.13, 0.1, 0.08)):
    """Ekran koordinatında ön toprak bandı (karakterlerin bastığı yer)."""
    c.move_to(0, y0); c.curve_to(300, y0 - 14, 760, y0 + 8, W, y0 - 6); c.line_to(W, H); c.line_to(0, H); c.close_path()
    g = KG.cairo.LinearGradient(0, y0, 0, H)
    g.add_color_stop_rgb(0, *renk); g.add_color_stop_rgb(1, 0.02, 0.02, 0.02)
    c.set_source(g); c.fill()
    r = random.Random(4)
    for _ in range(160):
        KG.elips(c, r.uniform(0, W), r.uniform(y0 + 10, H), r.uniform(2, 10), r.uniform(1.5, 6))
        c.set_source_rgba(0.05, 0.04, 0.03, 0.85); c.fill()
    for _ in range(140):
        x = r.uniform(0, W); yy = r.uniform(y0, y0 + 90)
        c.move_to(x, yy); c.line_to(x + r.uniform(-4, 4), yy - r.uniform(8, 20))
        c.set_source_rgba(0.1, 0.13, 0.1, 0.9); c.set_line_width(2); c.stroke()


# yerleşim (ekran): Kayra solda sağa bakar, haydut sağda diz çökmüş sola bakar
KX, KY, KS = 400, 1440, 0.95
HX, HS = 790, 0.95
KILIC_YER = ((300, 1452), (560, 1470))      # yerde duran kılıç (kabza -> uç)


def kayra_P(t):
    """Geniş planlardaki Kayra pozu: el titrer -> kılıcı kapar -> kaldırır -> savurur -> sol el bileği yakalar
    -> ipi keser -> kolunu bastırır."""
    if t < KAP - 0.6:
        tit = ramp(t, HOOK + 0.4, KAP - 0.6)
        P = K3.poz("dinlen", govde=2, boyun=-6, bas=-12, f_omuz=10 + 8 * math.sin(t * 31) * tit,
                   f_dirsek=14 + 10 * math.sin(t * 23 + 1) * tit, el_f="acik_yukari")
        return P
    if t < KAP:                                                   # aşağı atılır: kabzayı kapar
        u = ease(ramp(t, KAP - 0.6, KAP - 0.2))
        P = K3.karis(K3.poz("dinlen", bas=-12), K3.poz("egil", bas=-4), u)
        P = kol_ik(P, KX, KY - 514 * KS, KS, (lerp(KX + 40, KILIC_YER[0][0] + 30, u), lerp(KY - 260, KILIC_YER[0][1] - 4, u)))
        P["el_f"] = "yumruk" if u > 0.9 else "acik_yukari"
        return P
    if t < SAVUR:                                                 # kalkar, kılıç havada
        u = ease(ramp(t, KAP, SAVUR - 0.1))
        P = K3.karis(K3.poz("egil"), K3.poz("kilic_kaldir"), u)
        P.update(kilic=lerp(90, 30, u), iki_el=0, el_f="yumruk")
        return P
    if t < IP:
        u = ease(ramp(t, SAVUR, VURUS))
        P = K3.karis(K3.poz("kilic_kaldir"), K3.poz("kilic"), u)
        P.update(kilic=lerp(30, 70, u), iki_el=ramp(t, VURUS - 0.15, VURUS), el_f="yumruk", el_b="yumruk")
        if t > VURUS:                                             # boğuşma titremesi
            P["govde"] = P.get("govde", 0) + 3 * math.sin(t * 40)
            P["f_omuz"] = P.get("f_omuz", 0) + 3 * math.sin(t * 37)
        return P
    if t < KAC:                                                   # aşağı keser, sonra kolu bastırır
        u = ease(ramp(t, IP, KESIS))
        P = K3.karis(K3.poz("kilic"), K3.poz("kilic", govde=34, f_omuz=10, f_dirsek=4), u)
        P.update(kilic=lerp(70, 110, u), iki_el=1, el_f="yumruk", el_b="yumruk")
        return P
    P = K3.poz("diz", f_omuz=14, f_dirsek=10, kilic=120, iki_el=1, el_f="yumruk", el_b="yumruk")
    return P


def haydut_P(t):
    serbest = t >= KESIS
    if not serbest:
        P = K3.poz("diz", f_omuz=-34, f_dirsek=46, b_omuz=-30, b_dirsek=50, el_f="yumruk", el_b="yumruk", kilic=None,
                   govde=8, bas=-6)
        if t >= SAVUR:
            P.update(govde=-10, boyun=-8, bas=-14)                # geri kaçar
        return P
    if t < KAC:
        return K3.poz("diz", f_omuz=70, f_dirsek=60, b_omuz=40, b_dirsek=70, govde=-16, bas=-14, kilic=None,
                      el_f="acik_yukari", el_b="acik_yukari")
    return dict(K3.kosu((t - KAC) / 0.42), kilic=None)


def ip_parca(F, t, x, y, s, P, ters):
    """Bağlı bilekler (ip); kesilince iki parça düşer."""
    ex, ey = K3.nokta(x, y, s, P, "el_f", ters)

    def f(c):
        if t < KESIS:
            for k in range(3):
                KG.elips(c, ex, ey - 6 * s + k * 9 * s, 26 * s, 7 * s)
                c.set_source_rgba(0.55, 0.45, 0.3, 1); c.set_line_width(5 * s); c.stroke()
        else:
            d = t - KESIS
            for k, dx in enumerate((-1, 1)):
                px, py = ex + dx * (20 + 120 * d) * s, ey + 300 * d * d * 4 * s + 40 * d * s
                c.move_to(px, py); c.curve_to(px + dx * 20 * s, py + 20 * s, px + dx * 10 * s, py + 50 * s, px + dx * 30 * s, py + 70 * s)
                c.set_source_rgba(0.55, 0.45, 0.3, 1); c.set_line_width(5 * s); c.stroke()
    cairo(F, f)


# ---------------------------------------------------------------- 0) soğuk açılış
_SOGUK = {"t": None}


def s_soguk(t, n):
    """K01 konuşurken: ağız K01'e göre oynar, göz kızarmaz, altyazı görünür."""
    _SOGUK["t"] = t
    try:
        im = _soguk_ham(t, n)
    finally:
        _SOGUK["t"] = None
    if not dizi.TEMIZ:
        im = im.convert("RGBA")
        dizi.altyazi(im, t)
        im = im.convert("RGB")
    return im


def _soguk_ham(t, n):
    return dizi.soguk_acilis(t, n, s_bogaz, GUN + 0.05, GUN + 0.8, ONCE, "KONTROL KAYBI",
                             "Eli onu öldürmek istiyor", renk=(255, 80, 70), cubuk=None,
                             odak=(540, 770, 1.0), yazi_y=430, cubuk_y=1250, gecis="beyaz")


# ---------------------------------------------------------------- 1) giriş: yeni izleyici 3 sn'de anlar
def sepya(F, k=0.85):
    rgb = F[..., :3]
    lum = rgb[..., 0] * 0.3 + rgb[..., 1] * 0.55 + rgb[..., 2] * 0.15
    s = lum[..., None] * np.array([1.08, 0.92, 0.72], np.float32)
    F[..., :3] = rgb * (1 - k) + s * k


def baslik_yazi(im, t, t0, metin, y, boyut=92, renk=(240, 232, 220), sure=None):
    if t < t0 or dizi.TEMIZ:
        return im
    a = ramp(t, t0, t0 + 0.12) * (1 if sure is None else 1 - ramp(t, t0 + sure - 0.12, t0 + sure))
    if a <= 0:
        return im
    sc = 1.0 + 0.15 * (1 - ease(ramp(t, t0, t0 + 0.18)))
    im = im.convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((540, y), metin, font=fnt(FI, int(boyut * sc)), fill=renk + (int(255 * a),), anchor="mm",
           stroke_width=5, stroke_fill=(10, 6, 4, int(230 * a)))
    im.alpha_composite(lay)
    return im.convert("RGB")


def s_intro(t, n):
    if t < I2:                                                     # 1: taze mezar, KAYRA
        F = yakin_bg(mezarlik_spr("tumsek"), KX_M - 230, 1120, 460, 3)
        mezar_ortam(F, t, 0.15)
        dizi.yagmur(F, t, 0.55, (190, 190, 200))
        sepya(F, 0.85)
        im = bitir(F, n, 0.7, 540, 900, grade=False)
        im = kamera(im, 1.12 - 0.08 * ease(ramp(t, INTRO, I2)), 540, 700)
        im = baslik_yazi(im, t, INTRO + 0.05, "Kayra öldü.", 1080, 92)
    elif t < I3:                                                   # 2: mezardan el
        F = yakin_bg(mezarlik_spr("tumsek"), KX_M - 270, 1060, 540, 4)
        u = ease(ramp(t, I2, I2 + 0.4))
        s = 1.5
        P = K3.poz("dur", f_omuz=172, f_dirsek=26 - 22 * u, b_omuz=40 + 120 * u, b_dirsek=40 - 30 * u,
                   el_f="acik_yukari", el_b="acik_yukari", kilic=None)
        bas_y = 1500 - 260 * u
        kisi(F, t, 560, bas_y + 376 * s, s, P, "korku", "duz", (0, 0.4), False, zemin=False, karanlik=0.35,
             isik=(170, 160, 150))
        cairo(F, lambda c: zemin_on(c, 1430, (0.2, 0.15, 0.11)))
        dizi.yagmur(F, t, 0.55, (190, 190, 200))
        sepya(F, 0.85)
        im = bitir(F, n, 0.7, 540, 1100, grade=False)
        im = kamera(im, 1.04, 540, 1000, *sarsinti(t, I2, 0.35, 14))
        im = flas(im, 0.5 * (1 - ramp(t, I2, I2 + 0.15)), (230, 235, 255))
        im = baslik_yazi(im, t, I2 + 0.03, "Ama mezardan", 560, 76)
        im = baslik_yazi(im, t, I2 + 0.03, "başka biri çıktı.", 650, 76, (255, 205, 195))
    else:                                                          # 3: Kayra, kızıl göz
        F = sahne_bg(KX_M - 300, 1050, 560, 11, 0.8).copy()
        P = K3.poz("dinlen", govde=2, boyun=-4, bas=4, kilic=None)
        s = 2.4
        x, y = bas_ile(P, (500, 820), s)
        kisi(F, t, x, y, s, P, "kararli", "duz", (-0.1, 0.0), False, zemin=False, ni=(120, 800, FENER_R, 0.2, 1100))
        kirmizi_goz(F, x, y, s, P, ramp(t, I3 + 0.15, I3 + 0.35))
        im = bitir(F, n, 0.7, 500, 820)
        im = kamera(im, 1.0 + 0.12 * ease(ramp(t, I3, HOOK)), 500, 820)
        im = baslik_yazi(im, t, I3 + 0.03, "Şimdi asıl sahibi", 1300, 72)
        im = baslik_yazi(im, t, I3 + 0.03, "bedeni geri istiyor.", 1390, 72, (255, 110, 100))
    if t >= HOOK - 0.15:
        im = flas(im, ramp(t, HOOK - 0.15, HOOK), (255, 255, 255))
    return ui(im, t, hud=False)


# ---------------------------------------------------------------- 2) geniş plan: el kılıcı kapar, haydudu keser
def genis(t, n, z=1.0, cx=540, cy=1150, dx=0.0, dy=0.0, haydut_var=True, panel_=None, yuz_yakin=False):
    F = sahne_bg().copy()
    mezar_ortam(F, t, 0.25)
    cairo(F, lambda c: zemin_on(c))
    ni = (60, 1000, FENER_R, 0.2, 1100)
    cairo(F, lambda c: (fener_ciz(c, 60, 1040, 0.9, t)))
    fener_isik(F, t, 60, 1040, 0.45, 600)
    # haydut
    if haydut_var:
        PH = haydut_P(t)
        if t < KAC:
            hx = HX - 40 * ramp(t, SAVUR, VURUS)
        else:
            hx = HX - 40 + 900 * (t - KAC)
        hy = KY - 514 * HS
        kisi(F, t, hx, hy, HS, PH, "korku", "titrek", (-0.9, 0.1), False, ters=t >= KAC, hay=0.0, ni=ni, nefes=1.0)
        if t < KAC:
            ip_parca(F, t, hx, hy, HS, PH, False)
    # yerdeki kılıç
    if t < KAP:
        cairo(F, lambda c: kilic_w(c, KILIC_YER[0], KILIC_YER[1], KS * 0.7))
    P = kayra_P(t)
    ky = KY - 514 * KS
    kisi(F, t, KX, ky, KS, P, "korku" if t < SAVUR else "acı", "dis" if SAVUR <= t < KAC else "titrek",
         (0.9, 0.3) if t < KAP else (0.9, -0.1), False, ni=ni, nefes=0.7)
    if SAVUR <= t < VURUS:                                         # savurma izi
        def iz(c):
            for k in range(6):
                tt = t - k * 0.025
                Q = kayra_P(tt)
                ux, uy = K3.nokta(KX, ky, KS, Q, "kilic_uc", True)
                KG.daire(c, ux, uy, 10 - k)
                c.set_source_rgba(1, 1, 1, 0.35 - k * 0.05); c.fill()
        cairo(F, iz)
    if t >= KESIS:                                                 # kıvılcım: taşa çarpar
        ux, uy = K3.nokta(KX, ky, KS, kayra_P(KESIS), "kilic_uc", True)
        kivilcim(F, t, KESIS, ux, uy, 30, 0.6, 5, 1100)
        toz_bulut(F, t, KESIS, ux, uy + 10, 140, 0.9, (110, 100, 95), 2)
    im = bitir(F, n, 0.55, 540, 1100)
    im = kamera(im, z, cx, cy, dx, dy)
    return im


def s_aksiyon(t, n):
    if t < KAP - 0.6:                                               # S01: el titrer, itme
        im = genis(t, n, 1.05 + 0.1 * ease(ramp(t, HOOK, KAP)), 520, 1150)
        im = dizi.geri_sar(im, t, HOOK, "15 SANİYE ÖNCE")
        T1 = (("Uyarı:", 0, 0),)
        T2 = (("Beden", 1, 1), ("kontrolü", 2, 2), ("yabancı.", 3, 3))
        pl = panel("S01", t, 1290, "⚠  SİSTEM  ⚠", ((T1, 44, (255, 120, 110)), (T2, 50, (255, 255, 255))), KIRMIZI, 220,
                   son=KAP)
        return ui(im, t, panel=pl)
    if t < KAP + 0.2:                                               # el kabzaya atılır: yakın, alt açı
        im = genis(t, n, 1.9, 360, 1330, *sarsinti(t, KAP - 0.2, 0.3, 14))
        T1 = (("Uyarı:", 0, 0),)
        T2 = (("Beden", 1, 1), ("kontrolü", 2, 2), ("yabancı.", 3, 3))
        pl = panel("S01", t, 1290, "⚠  SİSTEM  ⚠", ((T1, 44, (255, 120, 110)), (T2, 50, (255, 255, 255))), KIRMIZI, 220,
                   son=KAP)
        return ui(im, t, panel=pl)
    if t < SAVUR:                                                   # kılıç kalkar: alt açı itme
        im = genis(t, n, 1.35 - 0.15 * ease(ramp(t, KAP + 0.2, SAVUR)), 450, 1050)
        return ui(im, t)
    if t < VURUS + 0.35:                                            # SAVURMA: geniş, hit-stop, sarsıntı
        im = genis(t, n, 1.1, 600, 1150, *sarsinti(t, VURUS, 0.45, 26))
        im = yatay_bulanik(im, 0.6 * ramp(t, SAVUR + 0.15, SAVUR + 0.3) * (1 - ramp(t, VURUS - 0.05, VURUS)))
        im = vflas(im, t, VURUS, 0.35, 0.12)
        return ui(im, t)
    if t < H_NECK:                                                  # K02: Kayra'nın zorlanan yüzü
        return s_k02(t, n)
    if t < IP:                                                      # haydut yakın: bıçak boynunda
        return s_boyun(t, n)
    if t < H01_T:                                                   # ipi keser: geniş + kıvılcım
        im = genis(t, n, 1.15, 600, 1180, *sarsinti(t, KESIS, 0.4, 22))
        im = vflas(im, t, KESIS, 0.4, 0.15, (255, 220, 170))
        return ui(im, t)
    if t < KAC:
        return s_h01(t, n)
    if t < SENK:                                                    # haydut kaçar
        im = genis(t, n, 1.05, 540, 1150)
        return ui(im, t)
    return s_senk(t, n)


def s_k02(t, n):
    F = sahne_bg(KX_M - 300, 1050, 560, 11).copy()
    mezar_ortam(F, t, 0.2)
    i = aktif(t, ["K02"])
    s = 2.0
    P = K3.poz("kilic", govde=8 + 3 * math.sin(t * 41), boyun=-4, bas=-6, kilic=70, iki_el=1, el_f="yumruk",
               el_b="yumruk")
    x, y = bas_ile(P, (430, 800), s)
    kisi(F, t, x, y, s, P, "acı", konus(i, t, "dis", "dis") if i else "dis", (0.9, 0.05), False, zemin=False,
         ni=(120, 900, FENER_R, 0.2, 1100), nefes=0.6)
    im = bitir(F, n, 0.6, 430, 800)
    im = kamera(im, 1.05 + 0.08 * ramp(t, K02_CU, H_NECK), 450, 860, 6 * math.sin(t * 47), 5 * math.cos(t * 43))
    im = yatay_bulanik(im, 0.5 * (1 - ramp(t, VURUS + 0.35, VURUS + 0.5)))
    return ui(im, t)


def s_boyun(t, n):
    F = sahne_bg(KX_M - 100, 1000, 560, 11).copy()
    mezar_ortam(F, t, 0.2)
    s = 1.9
    P = K3.poz("dur", f_omuz=-34, f_dirsek=46, b_omuz=-30, b_dirsek=50, el_f="yumruk", el_b="yumruk", kilic=None,
               govde=-8, boyun=-10, bas=-18)
    x, y = bas_ile(P, (660, 760), s, False)
    kisi(F, t, x, y, s, P, "korku", "titrek", (-0.4, 0.6), False, ters=False, hay=0.0, zemin=False,
         ni=(120, 900, FENER_R, 0.2, 1100), nefes=0.5)
    bx, by = K3.nokta(x, y, s, P, "bas", False)
    titre = 4 * math.sin(t * 53)
    uc = (bx - 40 + titre, by + 150 * 1.0)
    cairo(F, lambda c: kilic_w(c, (-260, uc[1] + 240), (uc[0], uc[1] + titre), 1.9))
    han.isik_parla(F, uc[0], uc[1], 40, (220, 230, 255), 0.25)
    im = bitir(F, n, 0.6, 640, 800)
    im = kamera(im, 1.06 + 0.06 * ramp(t, H_NECK, IP), 600, 820)
    return ui(im, t)


def s_h01(t, n):
    F = sahne_bg(KX_M - 100, 1000, 560, 11).copy()
    mezar_ortam(F, t, 0.2)
    i = aktif(t, ["H01"])
    s = 1.75
    geri = ease(ramp(t, H01_T, KAC))
    P = K3.poz("dur", f_omuz=70, f_dirsek=60, b_omuz=40, b_dirsek=70, govde=-14 - 6 * geri, bas=-8, kilic=None,
               el_f="acik_yukari", el_b="acik_yukari")
    x, y = bas_ile(P, (620 + 80 * geri, 780), s, False)
    kisi(F, t, x, y, s, P, "korku", konus(i, t, "o", "duz") if i else "titrek", (-0.9, 0.2), False, ters=False, hay=0.0,
         zemin=False, ni=(120, 900, FENER_R, 0.2, 1100), nefes=0.5)
    ip_parca(F, KESIS + 0.5, x, y, s, P, False)
    im = bitir(F, n, 0.6, 640, 800)
    im = kamera(im, 1.02 + 0.06 * ramp(t, H01_T, KAC), 640, 820, *sarsinti(t, wt("H01", 3), 0.3, 6))
    return ui(im, t)


def kayra_cu(F, t, i, s=1.75, hedef=(470, 760), P=None, ifade="korku", agiz=None, bak=(0.9, 0.0), kolye=True,
             kizil=0.0, ni=(120, 800, FENER_R, 0.2, 1100), acik="o"):
    P = P or K3.poz("dinlen", govde=1 + math.sin(t * 2), boyun=-2, bas=-4, kilic=None)
    x, y = bas_ile(P, hedef, s)
    if agiz is None:
        agiz = konus(i, t, acik, "duz") if i else "titrek"
    kisi(F, t, x, y, s, P, ifade, agiz, bak, goz_kirp(t, 6) and i is None and kizil == 0, zemin=False, ni=ni, nefes=0.8)
    if kolye:
        kolye_temiz(F, t, x, y, s, P)
    kirmizi_goz(F, x, y, s, P, kizil)
    return x, y, P


def s_senk(t, n):
    F = sahne_bg(KX_M - 300, 1050, 560, 11).copy()
    mezar_ortam(F, t, 0.2)
    P = K3.poz("dinlen", govde=2, boyun=-4, bas=-10, kilic=None)
    s = 1.75
    x, y = bas_ile(P, (440, 760), s)
    P = kol_ik(P, x, y, s, (x + 320, y - 300))                     # kılıçlı el yüzünün önünde
    P.update(kilic=-150, el_f="yumruk")
    kisi(F, t, x, y, s, P, "korku", "titrek", (0.8, -0.5), False, zemin=False, ni=(120, 800, FENER_R, 0.2, 1100),
         nefes=0.8)
    kolye_temiz(F, t, x, y, s, P)
    im = bitir(F, n, 0.6, 480, 800)
    im = kamera(im, 1.03 + 0.06 * ramp(t, SENK, BOGAZ), 480, 820)
    if DOKUZ - 0.05 <= t < DOKUZ + 0.4:
        im = glitch(im, int(t * 30), 0.8 * (1 - ramp(t, DOKUZ, DOKUZ + 0.4)))
    T1 = (("Senkronizasyon:", 0, 0),)
    T2 = (("%90", 3, 3) if t < DOKUZ else ("%89", 3, 3),)
    pl = panel("S02", t, 1300, "◆  SENKRONİZASYON  ◆", ((T1, 42, (255, 255, 255)), (T2, 60, MOR)), MOR, 230, son=BOGAZ)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 3) bıçak boğazda + eski Kayra
def s_bogaz(t, n):
    """Yakın: sağ el kılıcı boğazına dayar, sol el bileği iter. Y01'de göz kızarır."""
    F = sahne_bg(KX_M - 300, 1050, 560, 11, 0.85).copy()
    mezar_ortam(F, t, 0.2)
    ts = _SOGUK["t"]
    y01 = t >= Y01_T and ts is None
    i = aktif(t, ["Y01"]) if ts is None else None
    yakin = GUN <= t < SONRA
    s = 2.3 if not yakin else 3.1
    hedef = (430, 760) if not yakin else (380, 700)
    P = K3.poz("dinlen", govde=4 + 2 * math.sin(t * 37), boyun=-12, bas=-14 if not y01 else -6, kilic=None)
    x, y = bas_ile(P, hedef, s)
    bx, by = K3.nokta(x, y, s, P, "bas", True)
    boyun = (bx + 45 * s, by + 106 * s)
    tr = (1 - 0.6 * y01) * 5 * math.sin(t * 51)
    el_h = (boyun[0] + 170 * s + tr, boyun[1] + 40 * s)
    P = kol_ik(P, x, y, s, el_h, "f")
    P = kol_ik(P, x, y, s, (el_h[0] - 10 * s, el_h[1] + 40 * s), "b")
    P.update(el_f="yumruk", el_b="yumruk")
    ifade = "acı" if not y01 else "kararli"
    agiz = (konus(i, t, "dis", "duz") if i else "dis") if not y01 else (konus(i, t, "o", "duz") if i else "duz")
    if ts is not None:                                             # soğuk açılış: K01 konuşur (panik)
        ik = aktif(ts, ["K01"])
        ifade, agiz = "korku", (konus(ik, ts, "o", "dis") if ik else "dis")
    kisi(F, t, x, y, s, P, ifade, agiz, (0.3, 0.7) if not y01 else (-0.1, 0.0), False, zemin=False,
         ni=(120, 800, FENER_R, 0.2, 1100), nefes=None)
    kolye_temiz(F, t, x, y, s, P, 0.6)
    ex, ey = K3.nokta(x, y, s, P, "el_f", True)
    uc = (boyun[0] - 260 * s, boyun[1] - 61 * s + tr)
    cairo(F, lambda c: kilic_w(c, (ex + 6 * s, ey + 4 * s), uc, s * 0.9))
    kirmizi_goz(F, x, y, s, P, ramp(t, Y01_T, Y01_T + 0.3) if ts is None else 0.0)
    if t >= GUN:                                                   # boyunda ince kan
        a = ramp(t, GUN, GUN + 0.5)
        cairo(F, lambda c: (KG.elips(c, boyun[0] - 30 * s, boyun[1] + 6 * s, 14 * s * a, 3 * s),
                            c.set_source_rgba(0.6, 0.02, 0.02, 0.9), c.fill(),
                            c.move_to(boyun[0] - 30 * s, boyun[1] + 8 * s),
                            c.line_to(boyun[0] - 32 * s, boyun[1] + (8 + 40 * a) * s),
                            c.set_source_rgba(0.55, 0.02, 0.02, 0.9), c.set_line_width(3 * s), c.stroke()))
    if y01:
        F[..., 0] += 0.04 * ramp(t, Y01_T, Y01_T + 0.5)
    im = bitir(F, n, 0.7, 450, 800)
    if not yakin:
        z = 1.02 + 0.08 * ramp(t, BOGAZ, GUN) if t < GUN else 1.08 + 0.14 * ease(ramp(t, SONRA, YAZI))
        im = kamera(im, z, 460, 800, *sarsinti(t, BOGAZ, 0.4, 16))
    else:
        im = kamera(im, 1.0, 420, 860)
    if y01 and int(t * 8) % 6 == 0:
        im = glitch(im, int(t * 30), 0.35)
    return ui(im, t)


# ---------------------------------------------------------------- 4) toprağa "3 GÜN"
@functools.lru_cache(None)
def toprak_ust():
    def f(c):
        c.rectangle(0, 0, W, H); c.set_source_rgb(0.16, 0.12, 0.09); c.fill()
        r = random.Random(6)
        for _ in range(900):
            KG.elips(c, r.uniform(0, W), r.uniform(0, H), r.uniform(2, 12), r.uniform(2, 9))
            v = r.uniform(0.05, 0.2); c.set_source_rgba(v, v * 0.75, v * 0.55, 0.8); c.fill()
        for _ in range(60):
            x, y = r.uniform(0, W), r.uniform(0, H)
            c.move_to(x, y); c.line_to(x + r.uniform(-10, 10), y + r.uniform(-24, 24))
            c.set_source_rgba(0.14, 0.18, 0.12, 0.9); c.set_line_width(2.5); c.stroke()
        # çukur ağzı (üstte): karanlık
        c.move_to(0, 0); c.line_to(W, 0); c.line_to(W, 330); c.curve_to(700, 380, 300, 360, 0, 320); c.close_path()
        c.set_source_rgb(0.02, 0.015, 0.01); c.fill()
    return KG.ciz(f)


@functools.lru_cache(None)
def yazi_oyuk():
    """'3 GÜN' oyuğu: koyu iç + açık kenar (toprak sürülmüş)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = fnt(FB, 225)
    d.text((540, 1000), "3 GÜN", font=f, fill=(150, 116, 84, 255), anchor="mm", stroke_width=14, stroke_fill=(150, 116, 84, 255))
    d.text((540, 1000), "3 GÜN", font=f, fill=(18, 10, 6, 255), anchor="mm")
    a = np.asarray(lay).astype(np.float32) / 255.0
    return a


def s_yazi(t, n):
    if K03_T <= t < S03_T:
        return s_k03(t, n)
    F = toprak_ust().copy()
    oy = yazi_oyuk()
    u = ramp(t, YAZ0, YAZ1)
    xs = 90 + 900 * u                                             # açığa çıkan kısım
    m = np.zeros((H, W), np.float32)
    m[:, :int(xs)] = 1.0
    al = oy[..., 3] * m
    F[..., :3] = F[..., :3] * (1 - al[..., None]) + oy[..., :3] * al[..., None]
    yazdi = t < YAZ1 + 0.1
    if yazdi:                                                      # kılıç ucu oyar
        uy = 1000 + 120 * math.sin(t * 26)
        cairo(F, lambda c: kilic_w(c, (xs + 520, uy + 760), (xs, uy), 2.2))
        r = random.Random(int(t * 30))
        cairo(F, lambda c: [(KG.daire(c, xs + r.uniform(-30, 60), uy + r.uniform(-40, 40), r.uniform(3, 9)),
                             c.set_source_rgba(0.3, 0.22, 0.15, 1), c.fill()) for _ in range(10)])
    fener_isik(F, t, 980, 1600, 0.5, 900)
    im = bitir(F, n, 0.6, 540, 1000)
    if t < S03_T:
        im = kamera(im, 1.12 - 0.06 * u, xs * 0.5 + 270, 1000, *sarsinti(t, YAZ0 + 0.3 * int(u * 4), 0.15, 5))
        return ui(im, t)
    # S03: yavaşça geri çekil, ilerleme paneli
    z = 1.0 - 0.04 * ease(ramp(t, S03_T, KOLYE))
    im = kamera(im, z, 540, 960)
    pl = ilerleme_panel(t, "S03", "⚠  SENKRONİZASYON  ⚠", "Senkronizasyon sıfıra inerse... beden devredilir.",
                        89 - 2 * ramp(t, wt("S03", 3), KOLYE), 100, "%89", MOR, son=KOLYE - 0.05, y=1270, ust_bas=36)
    return ui(im, t, panel=pl)


def s_k03(t, n):
    F = sahne_bg(KX_M - 300, 1050, 560, 11).copy()
    mezar_ortam(F, t, 0.2)
    i = aktif(t, ["K03"])
    P = K3.poz("diz", govde=20, boyun=10, bas=16, kilic=None)
    kayra_cu(F, t, i, 1.9, (480, 760), P, "korku", bak=(0.5, 0.9))
    im = bitir(F, n, 0.6, 480, 800)
    im = kamera(im, 1.04 + 0.08 * ramp(t, K03_T, S03_T), 480, 820)
    return ui(im, t)


# ---------------------------------------------------------------- 5) kolye: el koparır
def s_kolye(t, n):
    F = sahne_bg(KX_M - 300, 1050, 560, 11).copy()
    mezar_ortam(F, t, 0.2)
    if t < K04_T:                                                  # göğüs yakın: el kolyeye uzanır
        s = 2.8
        P = K3.poz("diz", govde=6, boyun=-4, bas=-10, kilic=None)
        x, y = bas_ile(P, (420, 330), s)
        gx, gy = gogus(x, y, s, P)
        u = ease(ramp(t, KOLYE + 0.1, K04_T))
        P = kol_ik(P, x, y, s, (lerp(gx + 400, gx + 10, u), lerp(gy + 600, gy + 20, u)))
        P["el_f"] = "acik_yukari" if u < 0.9 else "yumruk"
        kisi(F, t, x, y, s, P, "korku", "titrek", (0.3, 0.8), False, zemin=False, ni=(120, 800, FENER_R, 0.2, 1100))
        kolye_temiz(F, t, x, y, s, P)
        im = bitir(F, n, 0.6, gx, gy)
        im = kamera(im, 1.0 + 0.1 * u, gx, gy, *sarsinti(t, K04_T - 0.2, 0.2, 6))
        return ui(im, t)
    if t < KOPAR:                                                  # "Hayır!": yüz, sol el uzanır
        i = aktif(t, ["K04"])
        P = K3.poz("diz", govde=6, boyun=-4, bas=-4, kilic=None, b_omuz=70, b_dirsek=50, el_b="acik_yukari")
        x, y, P = kayra_cu(F, t, i, 1.9, (450, 760), P, "korku", konus(i, t, "o", "o") if i else "o", (0.9, 0.2),
                           kolye=False)
        gx, gy = gogus(x, y, s := 1.9, P)
        cairo(F, lambda c: kolye_ciz(c, gx, gy, 0.55 * s, 0.0, t))
        im = bitir(F, n, 0.6, 470, 800)
        im = kamera(im, 1.06 + 0.1 * ease(ramp(t, K04_T, KOPAR)), 470, 800, *sarsinti(t, K04_T, 0.5, 18))
        return ui(im, t)
    if t < DUSER:                                                  # koparış: ağır çekim, zincir halkaları
        s = 2.8
        P = K3.poz("diz", govde=6, boyun=-4, bas=-10, kilic=None)
        x, y = bas_ile(P, (420, 330), s)
        gx, gy = gogus(x, y, s, P)
        u = ease(ramp(t, KOPAR, DUSER))
        hx, hy = gx + 520 * u, gy + 80 - 200 * u
        P = kol_ik(P, x, y, s, (hx, hy)); P["el_f"] = "yumruk"
        kisi(F, t, x, y, s, P, "acı", "dis", (0.3, 0.8), False, zemin=False, ni=(120, 800, FENER_R, 0.2, 1100))
        ex, ey = K3.nokta(x, y, s, P, "el_f", True)
        cairo(F, lambda c: kolye_ciz(c, ex + 20, ey + 40, 0.55 * s, 0.0, t, zincir=False))
        r = random.Random(3)

        def halka(c):
            for k in range(14):
                a = r.uniform(0, 2 * math.pi); v = r.uniform(200, 700) * (t - KOPAR)
                px, py = gx + math.cos(a) * v, gy - 40 + math.sin(a) * v + 900 * (t - KOPAR) ** 2
                KG.elips(c, px, py, 9, 6); c.set_source_rgba(0.8, 0.82, 0.88, 1); c.set_line_width(3); c.stroke()
        cairo(F, halka)
        han.isik_parla(F, ex + 20, ey + 40, 90, (120, 180, 255), 0.6 * (1 - u * 0.5))
        im = bitir(F, n, 0.6, gx, gy)
        im = kamera(im, 1.1, gx + 120, gy, *sarsinti(t, KOPAR, 0.3, 20))
        im = vflas(im, t, KOPAR, 0.4, 0.12, (170, 210, 255))
        return ui(im, t)
    if t < S04_T + 0.4:                                            # yukarıdan: kolye karanlık çukura düşer
        F = toprak_ust().copy()
        F[..., :3] *= 0.6
        u = ramp(t, DUSER, S04_T + 0.4)
        sc = 2.2 * (1 - 0.8 * ease(u))
        kx, ky = 560 + 40 * math.sin(t * 9), 900 - 700 * ease(u)
        cairo(F, lambda c: kolye_ciz(c, kx, ky, sc, 0.0, t))
        han.isik_parla(F, kx, ky + 30 * sc, 120 * sc, (120, 180, 255), 0.7 * (1 - u))
        im = bitir(F, n, 0.6, 540, 700)
        im = kamera(im, 1.05, 540, 800)
        pl = s04_panel(t)
        return ui(im, t, panel=pl)
    i = None                                                       # Kayra: mavi ışık söndü
    P = K3.poz("diz", govde=6, boyun=-2, bas=-2, kilic=None)
    kayra_cu(F, t, None, 1.9, (450, 760), P, "sok", "titrek", (0.9, 0.5), kolye=False)
    im = bitir(F, n, 0.65, 470, 800)
    im = kamera(im, 1.04, 470, 820)
    return ui(im, t, panel=s04_panel(t))


def s04_panel(t):
    T1 = (("Gizlenme", 0, 0), ("kapandı.", 1, 1))
    return panel("S04", t, 1300, "⚠  KOLYE  ⚠", ((T1, 54, (255, 120, 110)),), KIRMIZI, 170, son=Y02_T + 0.2)


def s_y02(t, n):
    F = sahne_bg(KX_M - 300, 1050, 560, 11, 0.8).copy()
    mezar_ortam(F, t, 0.2)
    i = aktif(t, ["Y02"])
    don = t >= DONUS
    P = K3.poz("diz", govde=4, boyun=-2, bas=6 if not don else -6, kilic=None)
    kayra_cu(F, t, i, 2.5, (500, 800), P, "kararli" if not don else "sok",
             (konus(i, t, "o", "duz") if i else "dis") if not don else "o", (-0.1, 0.0) if not don else (0.6, 0.4),
             kolye=False, kizil=(1 - ramp(t, DONUS, DONUS + 0.2)) * ramp(t, Y02_T, Y02_T + 0.3))
    im = bitir(F, n, 0.7, 500, 800)
    im = kamera(im, 1.0 + 0.12 * ease(ramp(t, Y02_T, DONUS)), 500, 820)
    if int(t * 8) % 7 == 0 and not don:
        im = glitch(im, int(t * 30), 0.3)
    return ui(im, t, panel=s04_panel(t))


# ---------------------------------------------------------------- 6) Hata Avcısı
def s_avci(t, n):
    if t < K05_T:                                                  # geniş: arka parmaklıkta belirir
        F = sahne_bg().copy()
        mezar_ortam(F, t, 0.3)
        a = ramp(t, AVCI + 0.2, AVCI + 0.6) * (0.75 + 0.25 * (math.sin(t * 29) > -0.4))
        hata_avcisi(F, t, 820, 560, 0.4, a, 12)
        cairo(F, lambda c: zemin_on(c))
        P = K3.poz("diz", govde=14, boyun=8, bas=10, kilic=None)
        kisi(F, t, 300, KY - 514 * 1.05, 1.05, P, "sok", "titrek", (0.5, 0.8), False, ni=(60, 1000, FENER_R, 0.2, 1100))
        im = bitir(F, n, 0.6, 600, 900)
        im = kamera(im, 1.0 + 0.15 * ease(ramp(t, AVCI, K05_T)), 700, 800)
        if AVCI + 0.2 <= t < AVCI + 0.5:
            im = glitch(im, int(t * 30), 0.7)
        return ui(im, t)
    if t < S05_T:                                                  # K05: Kayra yakın, arkada Avcı (bulanık, yaklaşır)
        G = sahne_bg(KX_M - 300, 1050, 560, 11).copy()
        u = ramp(t, K05_T, S05_T)
        hata_avcisi(G, t, 820 - 60 * u, 1500, 0.75 + 0.25 * u, 0.9, 12)
        G = bulanik(G, 6)
        mezar_ortam(G, t, 0.2)
        i = aktif(t, ["K05"])
        P = K3.poz("diz", govde=4, boyun=-2, bas=-4, kilic=None)
        kayra_cu(G, t, i, 1.75, (380, 820), P, "korku", None, (0.95, -0.1), kolye=False, acik="fisilti")
        im = bitir(G, n, 0.65, 420, 820)
        im = kamera(im, 1.04 + 0.06 * u, 480, 820)
        return ui(im, t)
    # S05 + saldırı: yüzsüz yüz yakın, sonra kameraya atılır
    F = np.zeros((H, W, 4), np.float32); F[..., 3] = 1
    F[..., :3] = 0.03
    atak = ramp(t, ATAK, END - 0.1)
    s = 2.6 + 4.0 * ease(atak) ** 2
    hata_avcisi(F, t, 540, 960 + 1040 * s, s, 1.0, 12)
    im = bitir(F, n, 0.55, 540, 900, grade=False)
    im = kamera(im, 1.0, 540, 960, *sarsinti(t, ATAK, 1.2, 30 * atak + 4))
    im = glitch(im, int(t * 30), 0.35 + 0.65 * atak if (int(t * 12) % 3 == 0 or atak > 0.3) else 0.15)
    im = yuzen_yazi(im, t, wt("S05", 1), 540, 1320, "HEDEF BULUNDU", (255, 70, 60), 70, None, 1.6)
    if t >= END - 0.25:
        im = flas(im, ramp(t, END - 0.25, END - 0.1), (255, 255, 255))
    return ui(im, t, 1 - ramp(t, ATAK, ATAK + 0.3))


def s_bitis(t, n):
    return bitis_karti(t, n, END, "3 gün. Kim kazanacak?", None)


dizi.SAHNE[:] = [
    (0.0, ONCE, s_soguk),
    (INTRO, HOOK, s_intro),
    (HOOK, BOGAZ, s_aksiyon),
    (BOGAZ, YAZI, s_bogaz),
    (YAZI, KOLYE, s_yazi),
    (KOLYE, Y02_T, s_kolye),
    (Y02_T, AVCI, s_y02),
    (AVCI, END, s_avci),
    (END, TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
