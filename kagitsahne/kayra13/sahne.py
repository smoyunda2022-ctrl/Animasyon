"""Bölüm 13 "3. Gün" (Sezon 1 finali) görüntü. Ortak motor: ../motor/dizi.py + ../motor/han.py; haydut: haydut.py

python3 sahne.py still <t> ...   -> kontrol/b13_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B13.mp4 (+ _1x)
python3 sahne.py kapak|fragman

Akış: soğuk açılış (%1, suda gülümseyen yansıma) -> giriş -> Avcı saldırır, beden donar (Y01), Kızıl Diş kurtarır (Bağ 2/3)
-> 1. gün: el bağlanır, demirci (5 Eld yetmez) -> 2. gün: uykusuz gece -> 3. gün: çukurdaki su, yansıma onu içeri çeker,
beden devredilir -> şafak: Umay eski Kayra'ya sarılır -> suyun içinde Kayra bağırır -> sezon finali kartı.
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





# ---------------------------------------------------------------- Umay (B7 kuklası)
def umay_P(t, i=None, kos=None, egik=0.0, gozyasi=0.0, endise=1.0, el=None):
    """Umay pozu (ayakta, sola bakar). kos: koşu evresi (None = duruş)."""
    ag = seviye(i, t) if i else 0.0
    blink = 0.0 if (t * 0.41 % 1.0) < 0.04 else 1.0
    P = han._poz(ayakta=True, kalca_y=0, egim=3 + egik + 1.5 * math.sin(t * 1.6), bas=-2 + egik * 0.6,
                 goz=blink, agiz=0.5 * ag, kas_endise=endise, gozyasi=gozyasi)
    P["yakin"] = (24, -40)
    P["uzak"] = (6, -46)
    P["orgu_dx"] = 6 * math.sin(t * 2.2)
    P["etek_dx"] = 4 * math.sin(t * 1.7)
    if kos is not None:
        w = 2 * math.pi * kos
        P["adim"] = kos
        P["yakin"] = (40 + 60 * math.sin(w), -90 - 30 * abs(math.cos(w)))
        P["uzak"] = (40 - 60 * math.sin(w), -90 - 30 * abs(math.cos(w)))
        P["egim"] = 10
        P["orgu_dx"] = 18 + 8 * math.sin(w * 2)
        P["etek_dx"] = 14 + 6 * math.sin(w * 2)
        P["dy"] = -8 * abs(math.sin(w))
    if el:
        P["yakin"] = el
    return P


def umay_ciz(F, x, ayak_y, s, P, t, isik=0.0):
    """ayak_y: ayakların bastığı y (dünya)."""
    y = ayak_y + 140 * s

    def f(c):
        han.kisi_arka(c, x, y, s, -1, "umay", P, 0.0, isik, t)
        han.kisi_on(c, x, y, s, -1, "umay", P, 0.0, isik, t)
    L = KG.ciz(f)
    L[..., :3] *= np.array([0.62, 0.52, 0.5], np.float32)      # şafak öncesi loş: kâğıt yüz parlamasın
    KG.ustune(F, L)


def umay_bas(x, ayak_y, s):
    """Umay baş merkezi (yaklaşık, dünya)."""
    return x - 18 * s, ayak_y + 140 * s - 685 * s


def umay_yakin(F, t, i, gozyasi=0.0, endise=1.0, egik=0.0):
    """Umay yakın plan: baş y ~700, yüz solda (Kayra'ya bakar)."""
    s = 2.35
    P = umay_P(t, i, gozyasi=gozyasi, endise=endise, egik=egik)
    ax = 640
    ay = 700 + 685 * s - 140 * s
    umay_ciz(F, ax, ay, s, P, t, 0.0)


# ================================================================ BÖLÜM 13 "3. Gün" (Sezon 1 finali)
from words import phrase_chunks
import kurt3 as W3
from dizi import kurt_ciz, kurt_goz
import cv2

ONCE = M["once"]
INTRO = M["intro"]
I2, I3 = INTRO + 1.1, INTRO + 2.2
DON = M["don"]
Y01_T = C["Y01"][0] - 0.1
K01_T = C["K01"][0] - 0.08
UZAN = M["uzan"]
ATIL = M["atil"]
ISIR = M["isir"]
K02_T = C["K02"][0] - 0.1
BAG = M["bag"]
IKI = wt("S02", 1)
GUN1 = M["gun1"]
S03_T = C["S03"][0]
ALTMIS = wt("S03", 4)
DEMIRCI = M["demirci"]
D01_T = C["D01"][0] - 0.1
GUN2 = M["gun2"]
S04_T = C["S04"][0]
OTUZ = wt("S04", 3)
GECE = M["gece"]
UYKU = M["uyku"]
GUN3 = M["gun3"]
SU = M["su"]
GULUM = M["gulum"]
Y02_T = C["Y02"][0] - 0.1
K05_T = C["K05"][0] - 0.1
CEK = M["cek"]
DEVIR = M["devir"]
SIFIR = wt("S05", 3)
DEVREDILDI = wt("S05", 4)
KALK = M["kalk"]
UMAY = M["umay"]
U01_T = C["U01"][0] - 0.1
Y03_T = C["Y03"][0] - 0.1
U02_T = C["U02"][0] - 0.1
SARIL = M["saril"]
CAM = M["cam"]
SON = M["son"]
END = M["end"]

ATES = han.ATES
FENER_R = (255, 176, 96)
GECE_ISIK = (140, 150, 190)
SAFAK_ISIK = (180, 140, 130)
KIZIL = (255, 40, 30)
SU_MAVI = (120, 180, 255)


# ---------------------------------------------------------------- HUD: kalan gün + senkronizasyon
def kalan_t(t):
    if t < GUN1:
        return "3 GÜN"
    if t < GUN2:
        return "2 GÜN"
    if t < GUN3:
        return "1 GÜN"
    return "0 GÜN" if t >= SIFIR else "SON GÜN"


def senk_t(t):
    if t < ALTMIS:
        return 89
    if t < OTUZ:
        return 60
    if t < GUN3:
        return 30
    if t < SIFIR:
        return 1
    return 0


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=3, can=(34, 60), sayac_ad="KALAN", can_t=lambda t: 34, eld_t=lambda t: 5,
                 durum_t=lambda t: (f"SENK %{senk_t(t)}",), saat_t=kalan_t,
                 enerji_t=lambda t: 50, enerji_max=50, seviye_t=lambda t: 3, canmax_t=lambda t: 60,
                 kayra_yaralar=("yanak",), sinema=[(M["hook"], END)], rozet=(M["hook"], M["hook"] + 3.0),
                 tanitim=dict(kapak_t=DEVIR + 0.9, alt_baslik="3. GÜN",
                              kanca=("Üç gün doldu.", "Beden artık onun."),
                              fragman=[(0.0, ONCE, "serbest"),
                                       (ATIL - 0.5, ISIR + 1.2, "serbest"),
                                       (Y02_T, C["Y02"][0] + C["Y02"][1] + 0.1, "serbest"),
                                       (CEK - 0.3, CEK + 0.7, "serbest"),
                                       (DEVREDILDI - 0.3, DEVREDILDI + 1.0, "serbest"),
                                       (C["K06"][0] - 0.2, C["K06"][0] + C["K06"][1] + 0.1, "serbest")],
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- ortak (B12'den)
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


def safak_grade(F, k=1.0):
    """Şafak: gölgeler mor, ışıklar pembe-altın."""
    rgb = F[..., :3]
    lum = rgb.mean(2, keepdims=True)
    F[..., :3] = rgb * (1 - 0.25 * k) + k * (0.25 * rgb * np.array([1.35, 1.0, 0.85], np.float32)
                                            + 0.05 * (1 - lum) * np.array([0.5, 0.2, 0.6], np.float32))


def bitir(F, n, vin=0.55, cx=540, cy=900, grade=True):
    if grade:
        gece_grade(F)
    vinyet(F, vin, cx, cy)
    return post(F, n)


def fener_isik(F, t, x, y, guc=1.0, r=520):
    flk = 1 + 0.08 * math.sin(t * 13) + 0.05 * math.sin(t * 29 + 1)
    han.isik_parla(F, x, y, 70, (255, 230, 170), 0.9 * guc * flk)
    han.isik_parla(F, x, y + 40, r, FENER_R, 0.33 * guc * flk)


def kirmizi_goz(F, x, y, s, P, a, ters=True):
    if a <= 0:
        return
    gx, gy = K3.nokta(x, y, s, P, "goz", ters)
    han.isik_parla(F, gx, gy, 8 * s, (255, 60, 40), 1.2 * a)
    han.isik_parla(F, gx, gy, 26 * s, KIZIL, 0.3 * a)


def sirit(F, x, y, s, P, a=1.0, ters=True):
    """Eski Kayra'nın yarım gülüşü: ağzın ucunda yukarı kıvrılan çizgi."""
    if a <= 0:
        return
    ax, ay = K3.nokta(x, y, s, P, "agiz", ters)
    yon = 1 if ters else -1
    cairo(F, lambda c: (c.move_to(ax - yon * 10 * s, ay + 1 * s),
                        c.curve_to(ax, ay + 4 * s, ax + yon * 10 * s, ay + 2 * s, ax + yon * 17 * s, ay - 6 * s),
                        c.set_source_rgba(0.12, 0.05, 0.05, 0.9 * a), c.set_line_width(2.6 * s), c.stroke()))


def kolye_temiz(F, t, x, y, s, P, a=1.0):
    gx, gy = gogus(x, y, s, P)
    cairo(F, lambda c: kolye_ciz(c, gx, gy, 0.55 * s, 0.0, t))
    if a > 0:
        p = 0.85 + 0.15 * math.sin(t * 4)
        han.isik_parla(F, gx, gy + 30 * s, 22 * s, (120, 180, 255), 0.18 * p * a)
    return gx, gy


def ip_bilek(F, x, y, s, P, ters=True, belden=True, a=1.0):
    """Sağ bileğe sarılı ip; belden=True ise ip bele bağlı (el kendi kendine kalkmasın)."""
    ex, ey = K3.nokta(x, y, s, P, "el_f", ters)
    gx, gy = gogus(x, y, s, P, ters)
    bx, by = gx - 10 * s, gy + 150 * s

    def f(c):
        for k in range(3):
            KG.elips(c, ex, ey - 8 * s + k * 7 * s, 15 * s, 5 * s)
            c.set_source_rgba(0.6, 0.48, 0.3, a); c.set_line_width(3.5 * s); c.stroke()
        if belden:
            c.move_to(ex, ey); c.curve_to(ex, ey + 40 * s, bx + 20 * s, by + 30 * s, bx, by)
            c.set_source_rgba(0.6, 0.48, 0.3, a); c.set_line_width(3.5 * s); c.stroke()
    cairo(F, f)


@functools.lru_cache(None)
def sahne_bg(x0=120, y0=900, w=840, sig=3, kar=1.0):
    F = yakin_bg(mezarlik_spr("cukur"), x0, y0, w, sig)
    F[..., :3] *= kar
    return F


def zemin_on(c, y0=1420, renk=(0.13, 0.1, 0.08)):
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


def kayra_cu(F, t, i, s=1.75, hedef=(470, 760), P=None, ifade="korku", agiz=None, bak=(0.9, 0.0), kolye=False,
             kizil=0.0, ni=(120, 800, FENER_R, 0.2, 1100), acik="o", kapali=None, isik=GECE_ISIK, ip=False):
    P = P or K3.poz("dinlen", govde=1 + math.sin(t * 2), boyun=-2, bas=-4, kilic=None)
    x, y = bas_ile(P, hedef, s)
    if agiz is None:
        agiz = konus(i, t, acik, "duz") if i else "titrek"
    if kapali is None:
        kapali = goz_kirp(t, 6) and i is None and kizil == 0
    kisi(F, t, x, y, s, P, ifade, agiz, bak, kapali, zemin=False, ni=ni, nefes=0.8, isik=isik)
    if ip:
        ip_bilek(F, x, y, s, P)
    if kolye:
        kolye_temiz(F, t, x, y, s, P)
    kirmizi_goz(F, x, y, s, P, kizil)
    return x, y, P


def sepya(F, k=0.85):
    rgb = F[..., :3]
    lum = rgb[..., 0] * 0.3 + rgb[..., 1] * 0.55 + rgb[..., 2] * 0.15
    s = lum[..., None] * np.array([1.08, 0.92, 0.72], np.float32)
    F[..., :3] = rgb * (1 - k) + s * k


def baslik_yazi(im, t, t0, metin, y, boyut=92, renk=(240, 232, 220), sure=None, font=None):
    if t < t0 or dizi.TEMIZ:
        return im
    a = ramp(t, t0, t0 + 0.12) * (1 if sure is None else 1 - ramp(t, t0 + sure - 0.12, t0 + sure))
    if a <= 0:
        return im
    sc = 1.0 + 0.15 * (1 - ease(ramp(t, t0, t0 + 0.18)))
    im = im.convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((540, y), metin, font=fnt(font or FI, int(boyut * sc)), fill=renk + (int(255 * a),), anchor="mm",
           stroke_width=5, stroke_fill=(10, 6, 4, int(230 * a)))
    im.alpha_composite(lay)
    return im.convert("RGB")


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
        c.move_to(0, 0); c.line_to(W, 0); c.line_to(W, 330); c.curve_to(700, 380, 300, 360, 0, 320); c.close_path()
        c.set_source_rgb(0.02, 0.015, 0.01); c.fill()
    return KG.ciz(f)


@functools.lru_cache(None)
def _toprak():
    return toprak_ust()


@functools.lru_cache(None)
def yazi_oyuk():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = fnt(FB, 225)
    d.text((540, 1000), "3 GÜN", font=f, fill=(150, 116, 84, 255), anchor="mm", stroke_width=14, stroke_fill=(150, 116, 84, 255))
    d.text((540, 1000), "3 GÜN", font=f, fill=(18, 10, 6, 255), anchor="mm")
    return np.asarray(lay).astype(np.float32) / 255.0


def kurt(F, t, x, y, s, P, ters=False, goz=0.8, karanlik=0.05, a=1.0):
    kurt_ciz(F, x, y, s, P, yara=True, tt=t, karanlik=karanlik, ters=ters, a=a)
    if goz > 0:
        kurt_goz(F, x, y, s, P, ters, goz, 22 * s / 0.72)


def avci_kol(F, ox, oy, s, hx, hy, a=1.0, t=0.0, ters=False):
    if a <= 0:
        return
    yon = -1 if ters else 1
    sx, sy = ox - yon * 150 * s, oy - 930 * s
    r = random.Random(int(t * 12))

    def f(c):
        mx, my = (sx + hx) / 2 + 30, (sy + hy) / 2 - 80
        pts = []
        for k in range(9):
            u = k / 8
            pts.append(((1 - u) ** 2 * sx + 2 * (1 - u) * u * mx + u * u * hx,
                        (1 - u) ** 2 * sy + 2 * (1 - u) * u * my + u * u * hy))
        c.set_line_cap(1)
        for k in range(8):
            (x0, y0), (x1, y1) = pts[k], pts[k + 1]
            c.move_to(x0 + r.uniform(-4, 4), y0 + r.uniform(-4, 4)); c.line_to(x1, y1)
            c.set_line_width(max(16, 90 * s * (1 - k / 14))); c.set_source_rgba(0.04, 0.03, 0.05, 0.97 * a); c.stroke()
        for q in range(4):
            an = math.atan2(hy - my, hx - mx) + (q - 1.5) * 0.35
            c.move_to(hx, hy); c.line_to(hx + math.cos(an) * 90 * s, hy + math.sin(an) * 90 * s)
            c.set_line_width(9 * s + 2); c.set_source_rgba(0.04, 0.03, 0.05, 0.97 * a); c.stroke()
        for _ in range(6):
            u = r.uniform(0.1, 0.9)
            px, py = pts[int(u * 8)]
            c.rectangle(px + r.uniform(-10, 10), py + r.uniform(-10, 10), r.uniform(6, 16), r.uniform(6, 12))
            c.set_source_rgba(1, 1, 1, 0.8 * a); c.fill()
    KG.ustune(F, KG.ciz(f))


def senk_panel(t, i, deger, metin, son=None, y=1290, baslik="⚠  SENKRONİZASYON  ⚠", ust=None, bas=None):
    return ilerleme_panel(t, i, baslik, ust or LINES_TXT[i], deger, 100, metin, MOR, son=son, y=y, ust_bas=36, bas=bas)


from timeline import LINES
LINES_TXT = {k: v[1] for k, v in LINES.items()}


# ---------------------------------------------------------------- su: yansıma dünyası
SU_Y = 1040          # su yüzeyi (yan görünüş)
SX, SS = 430, 0.92   # su kenarında diz çöken Kayra


@functools.lru_cache(None)
def su_bg():
    """Çukurun kenarı (yan görünüş): üstte mezarlık, altta durgun yağmur suyu."""
    F = yakin_bg(mezarlik_spr("cukur"), KX_M - 330, 1020, 660, 6).copy()
    F[..., :3] *= 0.85

    def f(c):                                  # kenar toprağı (dizlerin bastığı)
        c.move_to(0, SU_Y - 30); c.curve_to(300, SU_Y - 44, 700, SU_Y - 20, W, SU_Y - 36); c.line_to(W, SU_Y + 6)
        c.line_to(0, SU_Y + 6); c.close_path()
        c.set_source_rgb(0.12, 0.09, 0.07); c.fill()
        r = random.Random(9)
        for _ in range(120):
            KG.elips(c, r.uniform(0, W), r.uniform(SU_Y - 40, SU_Y), r.uniform(2, 8), r.uniform(1.5, 4))
            c.set_source_rgba(0.05, 0.04, 0.03, 0.9); c.fill()
    cairo(F, f)
    return F


def _dalga_map(t, guc=1.0, y0=SU_Y):
    """Yansıma için satır başına yatay kayma + hafif dikey sallanma (cv2.remap haritası)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = (yy - y0).clip(0, None)
    ax = guc * (3 + d * 0.012) * np.sin(yy * 0.09 + t * 3.2) + guc * 2 * np.sin(yy * 0.023 - t * 1.7)
    src_y = 2 * y0 - yy + guc * 1.5 * np.sin(xx * 0.03 + t * 2.0)
    return (xx + ax).astype(np.float32), src_y.astype(np.float32)


def yansima_bindir(F, ust, t, guc=1.0, koyu=0.3, ton=(0.62, 0.78, 1.0), halka=()):
    """ust: suyun üstündeki dünyanın (yansıyacak) RGBA katmanı. F'in SU_Y altına dalgalı, koyu, mavi bindirir."""
    mx, my = _dalga_map(t, guc)
    for (hx, t0) in halka:                      # yüzeye vuruş: halka dalgası
        u = t - t0
        if 0 <= u < 1.2:
            rr = np.sqrt((mx - hx) ** 2 + ((my - SU_Y) * 3.2) ** 2)
            mx = mx + (14 * (1 - u / 1.2) * np.sin(rr * 0.08 - u * 22) * np.exp(-((rr - 420 * u) / 90) ** 2)).astype(np.float32)
    R = cv2.remap(ust, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    m = np.zeros((H, W, 1), np.float32)
    m[SU_Y:] = 1
    R[..., :3] *= np.array(ton, np.float32) * (1 - koyu)
    a = R[..., 3:4] * m
    su = np.zeros_like(F[..., :3])
    su[...] = np.array([0.02, 0.035, 0.06], np.float32)
    F[..., :3] = F[..., :3] * (1 - m) + m * (su * (1 - a) + R[..., :3] * a)
    # yüzey parıltısı
    yy = np.arange(H)[:, None]
    par = (np.exp(-((yy - SU_Y) / 4.0) ** 2) * 0.25)[..., None]
    F[..., :3] += par * np.array([0.6, 0.7, 0.85], np.float32)


def su_kayra(L, t, P, ifade, agiz, bak, kapali=False, kizil=0.0, smirk=0.0, ip=True, kolye=False, x=SX, s=SS,
             karanlik=0.15, ni=(840, 700, FENER_R, 0.15, 1100)):
    y = SU_Y - 514 * s
    kisi(L, t, x, y, s, P, ifade, agiz, bak, kapali, zemin=False, ni=ni, nefes=0.8, karanlik=karanlik)
    if ip:
        ip_bilek(L, x, y, s, P)
    kirmizi_goz(L, x, y, s, P, kizil)
    sirit(L, x, y, s, P, smirk)
    return x, y


def diz_egik(t, uz=0.0, cek=0.0, tit=0.0):
    """Su kenarında diz çökmüş, suya eğilmiş; uz: sol el suya uzanır (0..1); cek: aşağı çekilir."""
    P = K3.poz("diz", govde=20 + 12 * cek, boyun=18 + 6 * cek, bas=26 + 10 * cek, kilic=None,
               f_omuz=-20, f_dirsek=70, el_f="yumruk")
    P["govde"] += tit * 3 * math.sin(t * 41)
    y = SU_Y - 514 * SS
    if uz > 0:
        hx = SX + lerp(160, 300, uz)
        hy = lerp(SU_Y - 260, SU_Y + 40 * cek, ease(uz))
        P = kol_ik(P, SX, y, SS, (hx, hy), "b")
        P["el_b"] = "acik_yukari"
    return P


def su_kare(t, n, R, Y, halka=(), bg_fn=None, kolye_a=1.0):
    """R: (P, ifade, agiz, bak, kapali, kizil, smirk, ip) üstteki; Y: yansımadaki (aynı biçim, suda ters görünür)."""
    F = su_bg().copy()
    if bg_fn:
        bg_fn(F)
    L = KG.bos()
    L[..., :3] = 0
    Ubg = su_bg().copy()
    Ubg[SU_Y:] = 0
    Ly = KG.bos()
    su_kayra(Ly, t, *Y)
    Ub = Ubg.copy()
    a = Ly[..., 3:4]
    Ub[..., :3] = Ub[..., :3] * (1 - a) + Ly[..., :3] * a
    Ub[..., 3:4] = np.maximum(Ub[..., 3:4], a)
    yansima_bindir(F, Ub, t, 1.0, halka=halka)
    if kolye_a > 0:                                               # suyun dibinde kolye (mavi)
        kx, ky = SX + 330, SU_Y + 330
        cairo(F, lambda c: kolye_ciz(c, kx, ky, 0.8, 0.0, t))
        p = 0.75 + 0.25 * math.sin(t * 3)
        han.isik_parla(F, kx, ky + 20, 120, SU_MAVI, 0.45 * p * kolye_a)
    if R is not None:
        su_kayra(F, t, *R)
    dizi.yagmur(F, t, 0.35, (170, 180, 200))
    return F


# ---------------------------------------------------------------- 0) soğuk açılış
def s_soguk(t, n):
    return dizi.soguk_acilis(t, n, s_su, GULUM + 0.25, GULUM + 0.9, ONCE, "%1", "SENKRONİZASYON",
                             renk=(200, 140, 255), cubuk=(3, 1, 100, "SENK %{}", MOR),
                             odak=(560, 900, 1.0), yazi_y=300, cubuk_y=1720, gecis="beyaz")


# ---------------------------------------------------------------- 1) giriş
def s_intro(t, n):
    if t < I2:                                                     # 1: kolye çukura düşer
        F = _toprak().copy()
        F[..., :3] *= 0.6
        u = ramp(t, INTRO, I2)
        sc = 2.0 * (1 - 0.7 * ease(u))
        kx, ky = 560 + 30 * math.sin(t * 9), 1000 - 650 * ease(u)
        cairo(F, lambda c: kolye_ciz(c, kx, ky, sc, 0.0, t))
        han.isik_parla(F, kx, ky + 30 * sc, 120 * sc, SU_MAVI, 0.7 * (1 - u))
        sepya(F, 0.6)
        im = bitir(F, n, 0.7, 540, 800, grade=False)
        im = kamera(im, 1.05, 540, 800)
        im = baslik_yazi(im, t, INTRO + 0.05, "Kolye koptu.", 1300, 92)
    elif t < I3:                                                   # 2: Avcı
        F = np.zeros((H, W, 4), np.float32); F[..., 3] = 1; F[..., :3] = 0.03
        hata_avcisi(F, t, 540, 960 + 1040 * 2.6, 2.6, 1.0, 12)
        im = bitir(F, n, 0.55, 540, 900, grade=False)
        im = kamera(im, 1.0 + 0.06 * ramp(t, I2, I3), 540, 900, *sarsinti(t, I2, 0.3, 12))
        im = glitch(im, int(t * 30), 0.3)
        im = baslik_yazi(im, t, I2 + 0.03, "Hata Avcısı", 1260, 84, (255, 120, 110))
        im = baslik_yazi(im, t, I2 + 0.03, "onu buldu.", 1360, 84, (255, 120, 110))
    else:                                                          # 3: kızıl göz + 3 GÜN
        F = sahne_bg(KX_M - 300, 1050, 560, 11, 0.8).copy()
        P = K3.poz("dinlen", govde=2, boyun=-4, bas=4, kilic=None)
        s = 2.4
        x, y = bas_ile(P, (500, 820), s)
        kisi(F, t, x, y, s, P, "kararli", "duz", (-0.1, 0.0), False, zemin=False, ni=(120, 800, FENER_R, 0.2, 1100))
        kirmizi_goz(F, x, y, s, P, ramp(t, I3 + 0.1, I3 + 0.3))
        sirit(F, x, y, s, P, ramp(t, I3 + 0.3, I3 + 0.6))
        im = bitir(F, n, 0.7, 500, 820)
        im = kamera(im, 1.0 + 0.12 * ease(ramp(t, I3, M["hook"])), 500, 820)
        im = baslik_yazi(im, t, I3 + 0.03, "Asıl sahibi 3 gün", 1300, 72)
        im = baslik_yazi(im, t, I3 + 0.03, "sonra bedeni alacak.", 1390, 72, (255, 110, 100))
    if t >= M["hook"] - 0.15:
        im = flas(im, ramp(t, M["hook"] - 0.15, M["hook"]), (255, 255, 255))
    return ui(im, t, hud=False)


# ---------------------------------------------------------------- 2) Avcı saldırır, beden donar, Kızıl Diş
KX, KY, KS = 520, 1440, 0.95
AX_ = 900


def avci_x(t):
    if t < DON:
        return lerp(1060, AX_, ease(ramp(t, M["hook"], DON)))
    if t < ISIR:
        return AX_ - 60 * ease(ramp(t, UZAN, ATIL))
    return AX_ - 60 + 700 * ease(ramp(t, ISIR + 0.35, ISIR + 1.3))


def kayra_kac(t):
    """Diz çökmüşken kalkar, sola kaçmaya döner -> DON'da adımın ortasında donar."""
    h0 = M["hook"]
    if t < h0 + 0.45:
        u = ease(ramp(t, h0, h0 + 0.45))
        return K3.karis(K3.poz("diz", bas=8, kilic=None), K3.poz("sok", kilic=None), u), KX, True
    if t < DON:
        f = (t - h0 - 0.45) / 0.38
        return dict(K3.kosu(f), kilic=None), KX - 260 * (t - h0 - 0.45), False
    x = KX - 260 * (DON - h0 - 0.45)
    P = dict(K3.kosu((DON - h0 - 0.45) / 0.38), kilic=None)
    tit = 1 - 0.4 * ramp(t, DON, DON + 1.0)
    P["govde"] = P.get("govde", 0) + 4 * math.sin(t * 47) * tit
    P["bas"] = P.get("bas", 0) + 3 * math.sin(t * 39) * tit
    return P, x, False


def mezar_genis(t, z=1.0, cx=540, cy=1100, dx=0.0, dy=0.0):
    F = sahne_bg().copy()
    mezar_ortam(F, t, 0.3)
    cairo(F, lambda c: zemin_on(c))
    return F


def s_avci(t, n):
    ni = (60, 1000, FENER_R, 0.2, 1100)
    if t < Y01_T:                                                  # geniş: Avcı atılır, Kayra kaçar, donar
        F = mezar_genis(t)
        cairo(F, lambda c: fener_ciz(c, 60, 1040, 0.9, t))
        fener_isik(F, t, 60, 1040, 0.45, 600)
        ax = avci_x(t)
        hata_avcisi(F, t, ax, KY + 10, 0.95, 0.95 if int(t * 20) % 9 else 0.5, 12)
        P, x, ters = kayra_kac(t)
        don = t >= DON
        kisi(F, t, x, KY - 514 * KS, KS, P, "sok" if not don else "korku", "bagir" if not don else "dis",
             (0.9, 0.0) if ters else (-0.9, 0.0), False, ters=ters, ni=ni, nefes=0.7)
        if don:
            kirmizi_goz(F, x, KY - 514 * KS, KS, P, 0.7 * (int(t * 14) % 3 == 0), ters)
        im = bitir(F, n, 0.55, 540, 1100)
        z = 1.0 + 0.05 * ease(ramp(t, M["hook"], DON)) + 0.18 * ease(ramp(t, DON, DON + 0.25))
        im = kamera(im, z, lerp(620, x + 40, ramp(t, DON, DON + 0.25)), 1050, *sarsinti(t, DON, 0.35, 18))
        if DON <= t < DON + 0.3:
            im = glitch(im, int(t * 30), 0.7)
            im = vflas(im, t, DON, 0.35, 0.15, (255, 60, 50))
        return ui(im, t)
    if t < UZAN:                                                   # Y01 / K01: yakın, kızıl göz; arkada Avcı
        G = sahne_bg(KX_M - 300, 1050, 560, 11).copy()
        u = ramp(t, Y01_T, UZAN)
        hata_avcisi(G, t, 860 - 120 * u, 1700, 0.9 + 0.35 * u, 0.9, 12)
        G = bulanik(G, 6)
        mezar_ortam(G, t, 0.2)
        k01 = t >= K01_T
        i = aktif(t, ["Y01", "K01"])
        P = K3.poz("dinlen", govde=-6 + 3 * math.sin(t * 45) * (1 if k01 else 0.3), boyun=-4, bas=-6, kilic=None,
                   f_omuz=-30, f_dirsek=20, b_omuz=-40, b_dirsek=30)
        if not k01:
            ag = konus(i, t, "o", "duz") if i else "duz"
            x, y, P = kayra_cu(G, t, i, 1.9, (560, 780), P, "kararli", ag, (0.95, 0.0),
                               kizil=ramp(t, Y01_T, Y01_T + 0.3))
            ye = C["Y01"][0] + C["Y01"][1]
            sirit(G, x, y, 1.9, P, ramp(t, ye, ye + 0.15))
        else:
            ag = konus(i, t, "bagir", "dis") if i else "dis"
            kayra_cu(G, t, i, 1.9, (560, 780), P, "korku", ag, (0.7, -0.2), kizil=0.0)
        im = bitir(G, n, 0.65, 560, 800)
        if not k01:
            im = kamera(im, 1.02 + 0.12 * ease(ramp(t, Y01_T, K01_T)), 560, 800)
            if int(t * 8) % 7 == 0:
                im = glitch(im, int(t * 30), 0.3)
        else:
            im = kamera(im, 1.2, 560, 800, *sarsinti(t, K01_T, 0.6, 22))
            im = vflas(im, t, K01_T, 0.3, 0.12, (255, 255, 255))
        return ui(im, t)
    if t < K02_T:                                                  # geniş: kol uzanır, kurt fırlar, ısırır
        F = mezar_genis(t)
        cairo(F, lambda c: fener_ciz(c, 60, 1040, 0.9, t))
        fener_isik(F, t, 60, 1040, 0.45, 600)
        P, x, ters = kayra_kac(DON + 0.5)
        x = x
        ky = KY - 514 * KS
        if t >= ISIR:                                              # serbest: dizlerine çöker
            P = K3.karis(P, K3.poz("diz", bas=10, kilic=None), ease(ramp(t, ISIR, ISIR + 0.5)))
        ax = avci_x(t)
        if t < ISIR + 1.3:
            e = ramp(t, ISIR + 0.1, ISIR + 1.3)
            hata_avcisi(F, t, ax, KY + 10, 0.95, (1 - e) * (0.95 if int(t * 20) % 5 else 0.4), 12)
            if t >= ISIR + 0.1:
                b5.silinme(F, ax - 200, KY - 1100, ax + 200, KY + 10, 0.6 * (1 - e), t, 3)
        kisi(F, t, x, ky, KS, P, "korku", "dis", (-0.9, 0.0) if t < ISIR else (0.9, 0.2), False, ters=t >= ISIR + 0.3,
             ni=ni, nefes=0.7)
        if t < ATIL + 0.2:                                         # Avcı'nın kolu yüzüne uzanır
            bx, by = K3.nokta(x, ky, KS, P, "bas", False)
            u = ease(ramp(t, UZAN, ATIL))
            avci_kol(F, ax, KY + 10, 0.95, lerp(ax - 200, bx + 60, u), lerp(KY - 900, by, u), 1.0, t, ters=False)
        # Kızıl Diş
        ws = 0.95
        if t >= ATIL:
            if t < ISIR:
                e = ramp(t, ATIL, ISIR)
                Pw = W3.poz("atil")
                wx, wy = lerp(-300, ax - 190, e), KY - 423 * ws - 260 * math.sin(math.pi * e * 0.9)
            elif t < ISIR + 0.7:
                Pw = W3.poz("isir")
                wx, wy = ax - 190 + 18 * math.sin(t * 50), KY - 423 * ws
            else:
                e = ease(ramp(t, ISIR + 0.7, K02_T))
                Pw = W3.karis(W3.poz("isir"), W3.poz("hirla"), e)
                wx, wy = lerp(ax - 190 if t < ISIR + 0.71 else AX_ - 250, 720, e), KY - 423 * ws
            kurt(F, t, wx, wy, ws, Pw)
        if t >= ISIR:
            kivilcim(F, t, ISIR, AX_ - 120, KY - 700, 26, 0.5, 4, 900)
        im = bitir(F, n, 0.55, 540, 1100)
        if t < ATIL:
            im = kamera(im, 1.08 + 0.1 * ease(ramp(t, UZAN, ATIL)), 520, 900)
        else:
            im = kamera(im, 1.06, 600, 1000, *sarsinti(t, ISIR, 0.7, 30))
        if ATIL <= t < ATIL + 0.12:
            im = flas(im, 0.5, (255, 230, 220))
        if ISIR <= t < ISIR + 0.5:
            im = glitch(im, int(t * 30), 0.8 * (1 - ramp(t, ISIR, ISIR + 0.5)))
            im = vflas(im, t, ISIR, 0.5, 0.1, (255, 80, 60))
        return ui(im, t)
    # K02 + S02: Kayra diz çökmüş, Kızıl Diş önünde; Bağ: 2/3
    F = sahne_bg(KX_M - 280, 1000, 620, 8).copy()
    mezar_ortam(F, t, 0.25)
    cairo(F, lambda c: zemin_on(c, 1500))
    i = aktif(t, ["K02"])
    ws = 1.15
    Pw = W3.karis(W3.poz("hirla"), W3.poz("dur"), ease(ramp(t, BAG - 0.2, BAG + 0.6)))
    Pw["dy"] = Pw.get("dy", 0) + 3 * math.sin(t * 2.4)
    kurt(F, t, 760, 1500 - 423 * ws, ws, Pw, ters=True, goz=0.6)
    s = 1.05
    P = K3.poz("diz", govde=8, boyun=-2, bas=-4, kilic=None, f_omuz=-10, f_dirsek=60, el_f="yumruk")
    if t >= BAG:                                                   # elini kurda uzatır
        u = ease(ramp(t, BAG, BAG + 0.8))
        P = kol_ik(P, 300, 1500 - 514 * s, s, (lerp(420, 560, u), lerp(1260, 1150, u)), "b")
        P["el_b"] = "acik_yukari"
    ag = konus(i, t, "o", "duz") if i else "duz"
    kisi(F, t, 300, 1500 - 514 * s, s, P, "sakin" if t >= BAG else "sok", ag, (0.9, 0.1), False,
         ni=(60, 1000, FENER_R, 0.2, 1100), nefes=0.8)
    im = bitir(F, n, 0.6, 540, 1000)
    im = kamera(im, 1.0 + 0.06 * ramp(t, K02_T, GUN1), 520, 1050)
    pl = None
    if t >= BAG:
        v = 2 if t >= IKI - 0.05 else 1
        pl = ilerleme_panel(t, "S02", "◆  MÜTTEFİK: KIZIL DİŞ  ◆", (("Müttefik geri döndü.", 0, 0),), v, 3, f"Bağ: {v}/3",
                            (255, 120, 100), y=560, ust_bas=38, son=GUN1 - 0.05)
    if t >= GUN1 - 0.15:
        im = flas(im, ramp(t, GUN1 - 0.15, GUN1), (0, 0, 0))
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- gün kartı: toprağa kazınmış 3 GÜN + çentikler
def gun_karti(t, n, t0, gun, renk=(240, 232, 220)):
    F = _toprak().copy()
    oy = yazi_oyuk()
    al = oy[..., 3:4]
    F[..., :3] = F[..., :3] * (1 - al) + oy[..., :3] * al

    def centik(c):                                    # her gün bir çentik (3'ün üstüne çizik)
        for k in range(gun):
            u = 1.0 if k < gun - 1 else ease(ramp(t, t0 + 0.15, t0 + 0.45))
            x = 250 + k * 70
            c.move_to(x, 1220); c.line_to(x + 40 * u, 1220 + 150 * u)
            c.set_source_rgba(0.07, 0.04, 0.02, 1); c.set_line_width(16); c.stroke()
    cairo(F, centik)
    if gun == 3:
        F[..., 0] += 0.05
    dizi.yagmur(F, t, 0.3, (170, 170, 185))
    sepya(F, 0.4)
    im = bitir(F, n, 0.75, 540, 1000)
    im = kamera(im, 1.08 - 0.05 * ramp(t, t0, t0 + 0.9), 540, 1050, *sarsinti(t, t0 + 0.3, 0.2, 6))
    im = baslik_yazi(im, t, t0 + 0.05, f"{gun}. GÜN", 560, 130, renk, font=FB)
    if t < t0 + 0.12:
        im = flas(im, 1 - ramp(t, t0, t0 + 0.12), (0, 0, 0))
    return ui(im, t, hud=False)


# ---------------------------------------------------------------- 3) 1. gün: el bağlanır; demirci
def s_gun1(t, n):
    if t < GUN1 + 0.9:
        return gun_karti(t, n, GUN1, 1)
    if t < DEMIRCI:                                                # S03: şafakta sağ elini bele bağlar
        F = sahne_bg(KX_M - 300, 1050, 560, 11).copy()
        mezar_ortam(F, t, 0.15)
        P = K3.poz("diz", govde=14, boyun=8, bas=18, kilic=None, f_omuz=-10, f_dirsek=80, el_f="yumruk")
        s = 1.9
        x, y = bas_ile(P, (440, 760), s)
        gx, gy = gogus(x, y, s, P)
        u = ramp(t, GUN1 + 0.9, DEMIRCI - 0.6)
        P = kol_ik(P, x, y, s, (gx + 40 * s, gy + 110 * s), "f")
        P["el_f"] = "yumruk"
        P = kol_ik(P, x, y, s, (gx + (60 + 30 * math.sin(t * 9)) * s, gy + (90 + 12 * math.sin(t * 7)) * s), "b")
        P["el_b"] = "yumruk"
        kisi(F, t, x, y, s, P, "kararli", "dis", (0.6, 0.8), False, zemin=False, ni=None, isik=SAFAK_ISIK, karanlik=0.2)
        ip_bilek(F, x, y, s, P, a=1.0)
        if u < 1:                                                  # elde sarkan ip ucu
            ex, ey = K3.nokta(x, y, s, P, "el_b", True)
            cairo(F, lambda c: (c.move_to(ex, ey), c.curve_to(ex + 20, ey + 60, ex - 10, ey + 100, ex + 10, ey + 160),
                                c.set_source_rgba(0.6, 0.48, 0.3, 1), c.set_line_width(6), c.stroke()))
        safak_grade(F, 0.8)
        im = bitir(F, n, 0.6, 480, 900, grade=False)
        im = kamera(im, 1.05 + 0.06 * ramp(t, GUN1, DEMIRCI), 470, 900)
        pl = senk_panel(t, "S03", 60 if t >= ALTMIS - 0.05 else 89, "%60" if t >= ALTMIS - 0.05 else "%89",
                        son=DEMIRCI - 0.05)
        return ui(im, t, panel=pl)
    if t < D01_T:                                                  # K03: demircide, avucunda 5 Eld
        F = demirci_yakin_bg().copy()
        ocak(F, t, 0.8)
        i = aktif(t, ["K03"])
        P = K3.poz("dinlen", govde=6, boyun=2, bas=4, kilic=None, f_omuz=-10, f_dirsek=70, el_f="yumruk")
        s = 1.9
        x, y = bas_ile(P, (430, 760), s)
        P = kol_ik(P, x, y, s, (x + 380, y + 330), "b")
        P["el_b"] = "acik_yukari"
        kisi(F, t, x, y, s, P, "korku", konus(i, t, "o", "duz") if i else "titrek", (0.9, -0.1), False, zemin=False,
             ni=(900, 1100, ATES, 0.12, 1300), isik=(170, 130, 110), karanlik=0.15)
        ip_bilek(F, x, y, s, P)
        ex, ey = K3.nokta(x, y, s, P, "el_b", True)
        cairo(F, lambda c: sikke_yigin(c, ex + 6, ey - 16, 20, 5))
        im = bitir(F, n, 0.6, 480, 800, grade=False)
        im = kamera(im, 1.04 + 0.08 * ramp(t, DEMIRCI, D01_T), 520, 840)
        return ui(im, t)
    F = demirci_yakin_bg().copy()                                  # D01: demirci başını sallar
    ocak(F, t, 0.8)
    i = aktif(t, ["D01"])
    demirci_yakin(F, t, i)
    im = bitir(F, n, 0.6, 600, 800, grade=False)
    im = kamera(im, 1.04 + 0.05 * ramp(t, D01_T, GUN2), 600 + 8 * math.sin(t * 3.0) * (t < C["D01"][0] + 1.0), 820)
    return ui(im, t)


# ---------------------------------------------------------------- 4) 2. gün: uykusuz gece
def s_gun2(t, n):
    if t < GUN2 + 0.9:
        return gun_karti(t, n, GUN2, 2)
    F = sahne_bg(KX_M - 330, 1080, 660, 6, 0.75).copy()
    mezar_ortam(F, t, 0.3)
    cairo(F, lambda c: zemin_on(c, 1480))
    # Kızıl Diş yanında yatar (nöbet)
    ws = 0.85
    Pw = W3.poz("dur", dy=120, boyun=10, bas=24)
    Pw["dy"] += 2 * math.sin(t * 1.4)
    kurt(F, t, 820, 1480 - 423 * ws + 40, ws, Pw, ters=True, goz=0.5, karanlik=0.25)
    s = 1.05
    uyku = ramp(t, GECE + 0.3, UYKU + 0.4)
    P = K3.poz("diz", govde=-4 + 10 * uyku, boyun=4 + 12 * uyku, bas=6 + 22 * uyku, kilic=None,
               f_omuz=-10, f_dirsek=80, el_f="yumruk", b_omuz=-20, b_dirsek=40)
    x, y = 330, 1480 - 514 * s
    i = aktif(t, ["K04"])
    kapali = (t >= UYKU) or (t >= GECE and (int(t * 2.2) % 3 == 0) and uyku > 0.5)
    ag = (konus(i, t, "fisilti", "duz") if i else "duz")
    kisi(F, t, x, y, s, P, "korku", ag, (0.9, 0.5), kapali, ni=(580, 1400, ATES, 0.12, 900), nefes=1.0, karanlik=0.2)
    ip_bilek(F, x, y, s, P)
    # küçük ateş
    han.ates(F, t, 580, 1470, 60, 90, 0.7)
    han.isik_parla(F, 580, 1440, 380, ATES, 0.22)
    dizi.yagmur(F, t, 0.25, (150, 160, 190))
    im = bitir(F, n, 0.65, 480, 1100)
    if t < GECE:
        im = kamera(im, 1.0, 520, 1050)
        pl = senk_panel(t, "S04", 30 if t >= OTUZ - 0.05 else 60, "%30" if t >= OTUZ - 0.05 else "%60",
                        son=GECE + 0.3, y=560)
    else:
        im = kamera(im, 1.1 + 0.3 * ease(ramp(t, GECE, GUN3)), 400, 1000)
        pl = None
    if t >= UYKU:                                                  # göz kapanır: kararır
        im = flas(im, 0.9 * ramp(t, UYKU, GUN3 - 0.05), (0, 0, 0))
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 5) 3. gün: su, yansıma, devir
def s_su(t, n):
    """Su kenarı: üstte Kayra, suda yansıması. GULUM'da yansıma ayrışır; CEK'te çekilir; DEVIR'de yer değiştirir."""
    devir = t >= SIFIR
    halka = []
    if not devir:
        uz = ease(ramp(t, SU + 0.2, GULUM))
        cek = ease(ramp(t, CEK, CEK + 0.8))
        tit = ramp(t, GULUM, GULUM + 0.3)
        P = diz_egik(t, uz, cek, tit)
        iK = aktif(t, ["K05"])
        iY = aktif(t, ["Y02"])
        sok = t >= GULUM + 0.15
        R_ifade = "korku" if sok else "kararli"
        R_ag = (konus(iK, t, "bagir", "dis") if iK else ("titrek" if sok else "duz"))
        R = (P, R_ifade, R_ag, (0.5, 0.9), False, 0.0, 0.0, True)
        ay = ramp(t, GULUM, GULUM + 0.35)
        Y_ag = konus(iY, t, "o", "duz") if iY else "duz"
        Y = (P, "kararli" if ay > 0.5 else R_ifade, Y_ag if ay > 0.5 else R_ag, (0.5, 0.9), False, ay,
             ay * (iY is None), True)
        if t >= CEK:
            halka.append((SX + 300, CEK))
        F = su_kare(t, n, R, Y, halka=halka)
        if t >= CEK:                                               # sıçrama
            toz_bulut(F, t, CEK, SX + 300, SU_Y - 10, 150, 0.7, (170, 190, 220), 3)
    else:                                                          # yer değişti: üstte eski Kayra, suda bizim Kayra
        kalk = 0.55 * ease(ramp(t, KALK, KALK + 1.3))
        Pu = K3.karis(diz_egik(t, 0.0), K3.poz("dur", kilic=None, bas=-6, f_omuz=-10, f_dirsek=60, el_f="yumruk"), kalk)
        R = (Pu, "kararli", "duz", (0.6 - 0.8 * kalk, 0.9 - 0.9 * kalk), False, 1.0 - 0.6 * kalk,
             ramp(t, DEVREDILDI, DEVREDILDI + 0.4), kalk < 0.5)
        vur = [SIFIR + 0.4 + 0.55 * k for k in range(8)]
        son_v = max([v for v in vur if v <= t], default=None)
        Pb = K3.poz("diz", govde=20, boyun=18, bas=20, kilic=None)
        y = SU_Y - 514 * SS
        d = 0.0 if son_v is None else 1 - ramp(t, son_v, son_v + 0.2)
        Pb = kol_ik(Pb, SX, y, SS, (SX + 220, SU_Y - 30 * d), "b")
        Pb = kol_ik(Pb, SX, y, SS, (SX + 330, SU_Y - 40 * (1 - d)), "f")
        Pb.update(el_b="yumruk", el_f="yumruk")
        Y = (Pb, "korku", "bagir", (0.6, 0.9), False, 0.0, 0.0, False)
        for v in vur:
            if v <= t:
                halka.append((SX + 220 if vur.index(v) % 2 == 0 else SX + 330, v))
        F = su_kare(t, n, R, Y, halka=halka[-3:])
    im = bitir(F, n, 0.6, 540, 1100)
    if not devir:
        z = 1.0 + 0.1 * ease(ramp(t, SU, GULUM)) + 0.12 * ease(ramp(t, GULUM, CEK))
        im = kamera(im, z, 560, 900 + 60 * ramp(t, GULUM, CEK), *sarsinti(t, CEK, 0.6, 26))
        if GULUM <= t < GULUM + 0.25:
            im = glitch(im, int(t * 30), 0.5)
        if t >= DEVIR:
            g = ramp(t, DEVIR, SIFIR)
            if int(t * 14) % 3 == 0:
                im = glitch(im, int(t * 30), 0.2 + 0.6 * g)
        if t >= SIFIR - 0.15:
            im = flas(im, ramp(t, SIFIR - 0.15, SIFIR), (255, 255, 255))
    else:
        if t < KALK:
            im = kamera(im, 1.0, 540, 930)
        else:
            u = ease(ramp(t, KALK, UMAY))
            im = kamera(im, 1.0 + 0.2 * u, 470, lerp(930, 640, u))
        im = flas(im, 1 - ramp(t, SIFIR, SIFIR + 0.4), (255, 255, 255))
        if t < DEVREDILDI + 0.3 and int(t * 12) % 4 == 0:
            im = glitch(im, int(t * 30), 0.5)
    if dizi.TEMIZ or t >= KALK:
        return ui(im, t, hud=False) if t >= SIFIR else ui(im, t)
    pl = None
    if t >= DEVIR - 0.1:
        v = 1 if t < SIFIR else 0
        pl = senk_panel(t, "S05", v, f"%{v}", ust=(("Üçüncü", 0, 0), ("gün.", 1, 1)), son=KALK, y=1500 if not devir else 330, baslik="⚠  SENKRONİZASYON  ⚠")
    im = ui(im, t, hud=not devir, panel=pl)
    if devir and t >= DEVREDILDI - 0.05:
        im = yuzen_yazi(im, t, DEVREDILDI - 0.05, 540, 860, "BEDEN DEVREDİLDİ", (255, 70, 60), 74, None, KALK - DEVREDILDI + 0.05)
    return im


# ---------------------------------------------------------------- 6) şafak: Umay
UAY = 1500


def umay_bg(t):
    F = sahne_bg(KX_M - 300, 1050, 620, 7).copy()
    mezar_ortam(F, t, 0.18)
    cairo(F, lambda c: zemin_on(c, UAY, (0.16, 0.11, 0.09)))
    han.isik_parla(F, 1040, 300, 600, (255, 170, 140), 0.18)
    return F


def umay_x(t):
    if t < U01_T:
        return lerp(1300, 820, ease(ramp(t, UMAY, U01_T)))
    if t < SARIL:
        return 820
    return lerp(820, 640, ease(ramp(t, SARIL, SARIL + 0.45)))


def saril_kare(t, n, ham=False):
    """Geniş: eski Kayra solda, Umay sağdan gelip sarılır (şafak, ters ışık)."""
    F = umay_bg(t)
    sk = 0.85
    US = 1.42
    ux = umay_x(t)
    kos = None if ux in (820,) or t >= SARIL + 0.45 else (t * 2.6) % 1.0
    if t < U01_T:
        kos = (t * 2.6) % 1.0
    Pu = umay_P(t, aktif(t, ["U01", "U02"]), kos=kos, gozyasi=ramp(t, U01_T, U02_T), egik=6 * ramp(t, SARIL, SARIL + 0.4))
    P = K3.poz("dur", kilic=None, bas=-4)
    x, y = 420, UAY - 514 * sk
    if t >= SARIL:
        u = ease(ramp(t, SARIL + 0.1, SARIL + 0.5))
        P = kol_ik(P, x, y, sk, (lerp(x + 120, ux + 40 * US, u), lerp(y + 200, UAY - 420 * US, u)), "f")
        P = kol_ik(P, x, y, sk, (lerp(x + 100, ux + 20 * US, u), lerp(y + 240, UAY - 360 * US, u)), "b")
        P.update(el_f="acik_yukari", el_b="acik_yukari", bas=8)
    kisi(F, t, x, y, sk, P, "sakin", "duz", (0.9, 0.0), goz_kirp(t, 5), ni=None,
         isik=SAFAK_ISIK, karanlik=0.25)
    umay_ciz(F, ux, UAY, US, Pu, t, 0.0)
    if ham:
        return F
    safak_grade(F, 1.0)
    return bitir(F, n, 0.6, 540, 1000, grade=False)


def s_umay(t, n):
    if t < U01_T:                                                  # Umay koşarak gelir
        im = saril_kare(t, n)
        im = kamera(im, 1.0, 640, 1050)
        return ui(im, t, hud=False)
    if t < Y03_T:                                                  # U01: Umay yakın
        F = umay_bg(t)
        F = bulanik(F, 6)
        umay_yakin(F, t, aktif(t, ["U01"]), gozyasi=0.5, endise=1.4)
        safak_grade(F, 1.0)
        im = bitir(F, n, 0.6, 600, 800, grade=False)
        im = kamera(im, 1.02 + 0.06 * ramp(t, U01_T, Y03_T), 600, 820)
        return ui(im, t, hud=False)
    if t < U02_T:                                                  # Y03: eski Kayra, sıcak ve sakin
        F = umay_bg(t)
        F = bulanik(F, 6)
        i = aktif(t, ["Y03"])
        P = K3.poz("dinlen", govde=1, boyun=-2, bas=-2, kilic=None)
        x, y, P = kayra_cu(F, t, i, 1.9, (460, 760), P, "sakin", None, (0.9, 0.0), ni=None,
                           isik=SAFAK_ISIK)
        sirit(F, x, y, 1.9, P, 0.5 * ramp(t, C["Y03"][0] + C["Y03"][1], C["Y03"][0] + C["Y03"][1] + 0.2))
        safak_grade(F, 1.0)
        im = bitir(F, n, 0.6, 480, 800, grade=False)
        im = kamera(im, 1.02 + 0.08 * ramp(t, Y03_T, U02_T), 480, 800)
        return ui(im, t, hud=False)
    if t < SARIL:                                                  # U02: Umay ağlar, gülümser
        F = umay_bg(t)
        F = bulanik(F, 6)
        umay_yakin(F, t, aktif(t, ["U02"]), gozyasi=1.0, endise=0.6, egik=4 * ramp(t, U02_T, SARIL))
        safak_grade(F, 1.0)
        im = bitir(F, n, 0.6, 600, 800, grade=False)
        im = kamera(im, 1.04 + 0.06 * ramp(t, U02_T, SARIL), 600, 820)
        return ui(im, t, hud=False)
    im = saril_kare(t, n)                                          # sarılma
    im = kamera(im, 1.05 + 0.12 * ease(ramp(t, SARIL, CAM)), 520, 950)
    return ui(im, t, hud=False)


# ---------------------------------------------------------------- 7) suyun içinde Kayra
@functools.lru_cache(None)
def _ust_dunya(k):
    """Su altından görünen dünya: sarılma karesi, ters, bulanık, mavi (k: zaman kovası)."""
    t = SARIL + 0.9 + k * 0.25
    F = saril_kare(t, 0, ham=True)
    safak_grade(F, 1.0)
    F = F[::-1].copy()
    F = bulanik(F, 9)
    F[..., :3] *= np.array([0.55, 0.75, 1.0], np.float32)
    return F


YUZEY = 470


def s_cam(t, n):
    if t < SON:
        F = np.zeros((H, W, 4), np.float32); F[..., 3] = 1
        yy = np.arange(H, dtype=np.float32)[:, None]
        F[..., 0] = (0.01 + 0.03 * np.exp(-(yy - YUZEY).clip(0) / 600))
        F[..., 1] = (0.03 + 0.08 * np.exp(-(yy - YUZEY).clip(0) / 600))
        F[..., 2] = (0.06 + 0.14 * np.exp(-(yy - YUZEY).clip(0) / 600))
        U = _ust_dunya(int((t - CAM) * 4) % 8)
        ust = U[H - YUZEY - 450:H - 450]                         # sarılanlar yüzeyin hemen üstünde
        mx = (np.arange(W, dtype=np.float32)[None, :] + 8 * np.sin(np.arange(YUZEY, dtype=np.float32)[:, None] * 0.05 + t * 4))
        my = np.repeat(np.arange(YUZEY, dtype=np.float32)[:, None], W, 1)
        ust = cv2.remap(np.ascontiguousarray(ust), mx.astype(np.float32), my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        F[:YUZEY, :, :3] = ust[..., :3] * 0.9
        # yüzey çizgisi + ışık huzmeleri
        F[YUZEY - 3:YUZEY + 3, :, :3] += 0.35
        atmos.huzme(F, t, 700, YUZEY, (150, 200, 255), 0.12)
        i = aktif(t, ["K06"])
        s = 2.0
        P = K3.poz("dur", kilic=None, govde=-6, boyun=-10, bas=-16)
        x, y = bas_ile(P, (430, 760), s)
        vur = [CAM + 0.2 + 0.5 * k for k in range(10)]
        son_v = max([v for v in vur if v <= t], default=CAM)
        d = 1 - ramp(t, son_v, son_v + 0.18)
        P = kol_ik(P, x, y, s, (x + 250 * s, YUZEY + 10 + 60 * (1 - d)), "f")
        P = kol_ik(P, x, y, s, (x + 140 * s, YUZEY + 10 + 60 * d), "b")
        P.update(el_f="yumruk", el_b="yumruk")
        ag = konus(i, t, "bagir", "dis") if i else "dis"
        kisi(F, t, x, y, s, P, "korku", ag, (0.4, -0.9), False, zemin=False, ni=(700, 300, SU_MAVI, 0.3, 1400),
             isik=(130, 170, 230), karanlik=0.2)
        # kolye yanında süzülür
        kx, ky = x + 300 * s + 20 * math.sin(t * 1.3), 1250 + 30 * math.sin(t * 1.7)
        cairo(F, lambda c: kolye_ciz(c, kx, ky, 1.1, 0.0, t))
        han.isik_parla(F, kx, ky + 30, 160, SU_MAVI, 0.5 * (0.8 + 0.2 * math.sin(t * 3)))
        r = random.Random(4)                                       # kabarcıklar

        def kab(c):
            ax_, ay_ = K3.nokta(x, y, s, P, "agiz", True)
            for k in range(26):
                ph = r.uniform(0, 1)
                u = (t * 0.9 + ph) % 1.0
                bx = ax_ + r.uniform(-60, 120) + 14 * math.sin(t * 5 + k)
                by = ay_ - u * (ay_ - YUZEY)
                KG.daire(c, bx, by, r.uniform(3, 9))
                c.set_source_rgba(0.7, 0.85, 1.0, 0.5 * (1 - u)); c.set_line_width(1.5); c.stroke()
        cairo(F, kab)
        G = F.copy()
        im = post(G, n)
        im = kamera(im, 1.04 + 0.08 * ramp(t, CAM, SON), 500, 800, *sarsinti(t, son_v, 0.15, 6))
        im = vflas(im, t, son_v, 0.12, 0.1, (180, 220, 255))
        return ui(im, t, hud=False)
    # SON: eski Kayra'nın yüzü (Umay'ın omzunun üstünden), kızıl göz; sonra ayak suya basar
    BAS = SON + 1.2
    if t < BAS:
        F = umay_bg(t)
        F = bulanik(F, 6)
        P = K3.poz("dinlen", govde=1, boyun=4, bas=10, kilic=None)
        x, y, P = kayra_cu(F, t, None, 2.1, (470, 740), P, "kararli", "duz", (0.3, 0.9), kapali=False,
                           ni=None, isik=SAFAK_ISIK,
                           kizil=ramp(t, SON + 0.35, SON + 0.55))
        sirit(F, x, y, 2.1, P, ramp(t, SON + 0.45, SON + 0.75))
        # Umay'ın saçı (önde, bulanık)
        Gu = KG.bos()
        umay_ciz(Gu, 880, 2300, 2.6, umay_P(t, None, egik=8), t, 0.2)
        Gu = bulanik(Gu, 7)
        KG.ustune(F, Gu)
        safak_grade(F, 1.0)
        im = bitir(F, n, 0.6, 480, 760, grade=False)
        im = kamera(im, 1.04 + 0.1 * ease(ramp(t, SON, BAS)), 470, 760)
        return ui(im, t, hud=False)
    # ayak suya basar: yansımadaki Kayra dağılır
    Fb = su_bg().copy()
    L = KG.bos()
    Pb = K3.poz("diz", govde=20, boyun=18, bas=20, kilic=None)
    Pb = kol_ik(Pb, SX, SU_Y - 514 * SS, SS, (SX + 220, SU_Y), "b")
    Pb = kol_ik(Pb, SX, SU_Y - 514 * SS, SS, (SX + 330, SU_Y), "f")
    Ub = su_bg().copy()
    Ub[SU_Y:] = 0
    su_kayra(L, t, Pb, "korku", "bagir", (0.6, 0.9), False, 0.0, 0.0, False)
    a = L[..., 3:4]
    Ub[..., :3] = Ub[..., :3] * (1 - a) + L[..., :3] * a
    Ub[..., 3:4] = np.maximum(Ub[..., 3:4], a)
    u = ramp(t, BAS + 0.15, END - 0.3)
    yansima_bindir(Fb, Ub, t, 1.0 + 10 * u, halka=[(560, BAS + 0.15), (420, BAS + 0.3), (700, BAS + 0.45)])
    # çizme
    by_ = lerp(-200, SU_Y + 10, ease(ramp(t, BAS, BAS + 0.15)))
    def cizme(c):
        x0, y0 = 470, by_
        c.move_to(x0, y0 - 520); c.line_to(x0 + 150, y0 - 520); c.line_to(x0 + 160, y0 - 90)
        c.curve_to(x0 + 260, y0 - 80, x0 + 330, y0 - 40, x0 + 320, y0 + 10); c.line_to(x0 - 10, y0 + 10)
        c.line_to(x0, y0 - 520); c.close_path()
        g = KG.cairo.LinearGradient(x0, 0, x0 + 160, 0)
        g.add_color_stop_rgb(0, 0.12, 0.08, 0.06); g.add_color_stop_rgb(0.5, 0.24, 0.16, 0.1); g.add_color_stop_rgb(1, 0.1, 0.07, 0.05)
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.03, 0.02, 0.02); c.set_line_width(4); c.stroke()
        c.rectangle(x0 - 10, y0 - 6, 330, 16); c.set_source_rgb(0.05, 0.04, 0.03); c.fill()
    cairo(Fb, cizme)
    if t >= BAS + 0.15:
        toz_bulut(Fb, t, BAS + 0.15, 560, SU_Y - 20, 220, 0.8, (170, 190, 220), 5)
    im = bitir(Fb, n, 0.6, 540, 1100)
    im = kamera(im, 1.1, 560, 1050, *sarsinti(t, BAS + 0.15, 0.4, 20))
    im = flas(im, ramp(t, END - 0.6, END), (0, 0, 0))
    return ui(im, t, hud=False)


# ---------------------------------------------------------------- sezon finali kartı
def s_bitis(t, n):
    t0 = END
    im = post(dizi._bitis_bg().copy(), n).convert("RGBA")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    satirlar = [(f"BÖLÜM {BOLUM}", fnt(FB, 52), (230, 200, 200), 560, 0.1),
                ("SEZON 1 SONU", fnt(FB, 116), (255, 80, 80), 690, 0.4),
                ("Beden onun. Kayra aynada.", fnt(FI, 52), (255, 240, 230), 850, 1.0),
                ("YENİ SEZON YAKINDA", fnt(FB, 70), ALTIN, 1030, 1.8),
                ("Takip et, kaçırma.", fnt(FB, 40), (180, 210, 255), 1140, 2.4)]
    for txt, f, col, y, gec in satirlar:
        a = ramp(t, t0 + gec, t0 + gec + 0.4)
        if a > 0:
            d.text((W / 2, y + 20 * (1 - a)), txt, font=f, fill=col + (int(255 * a),), anchor="mm", stroke_width=3,
                   stroke_fill=(20, 0, 0, int(255 * a)))
    im.alpha_composite(lay)
    im.alpha_composite(dizi._wm(), (65, 282))
    return im.convert("RGB")


dizi.SAHNE[:] = [
    (0.0, ONCE, s_soguk),
    (INTRO, M["hook"], s_intro),
    (M["hook"], GUN1, s_avci),
    (GUN1, GUN2, s_gun1),
    (GUN2, GUN3, s_gun2),
    (GUN3, GUN3 + 0.9, lambda t, n: gun_karti(t, n, GUN3, 3, (255, 120, 110))),
    (GUN3 + 0.9, UMAY, s_su),
    (UMAY, CAM, s_umay),
    (CAM, END, s_cam),
    (END, TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
