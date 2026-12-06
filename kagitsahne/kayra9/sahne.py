"""Bölüm 9 "Mahzen" görüntü. Ortak motor: ../motor/dizi.py + ../motor/han.py

python3 sahne.py still <t> ...   -> kontrol/b8_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B8.mp4 (+ _1x)
python3 sahne.py kapak|fragman

Akış: soğuk açılış (kızıl gözler, DÜŞMAN: 12) -> mahzen, arkadan-üstten savaş (12 sıçan, Kral Sıçan) ->
POV kritik vuruş -> Seviye 3 + 60 Eld -> duvarda K ve çentikler -> su birikintisinde yansıma (Senk %92).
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



import b5

# ---------------------------------------------------------------- olay anları
SAVAS, KRAL, YAPIS, KRITIK = M["savas"], M["kral"], M["yapis"], M["kritik"] - 0.15
SEVIYE, DUVAR, SU, END = M["seviye"], M["duvar"], M["su"], M["end"]
CU1 = wt("K01", 1) - 0.12           # "Bir değil": Kayra yakın
GENIS2 = wt("K01", 3) - 0.15        # "Onlarca": gözler sürüsü
CU2 = C["K02"][0] - 0.12            # K02 yakın
ARKA0 = wt("K02", 4) - 0.1          # "paslı değil": arkadan, kılıç hazır
SV_UC = wt("S03", 3)                # "üç"
CAN60 = wt("S03", 5)                # "altmış"
K04_CU = C["K04"][0] - 0.12
K04_SON = C["K04"][0] + C["K04"][1] + 0.1
ELD_UP = wt("S04", 3)               # "altmış"
CENTIK = wt("K05", 4)               # "çentik"
K06_CU = C["K06"][0] - 0.15
Y02_SU = C["Y02"][0] - 0.15
SENK92 = wt("S05", 3)               # "iki"
FENER = (250, 905)                  # kirişte asılı fener

# kesişler: sıçan i (0..10) TH anında ölür; çift i sağdan sola, tek i soldan sağa savurma
TH = [SAVAS + 0.55 + 0.6 * k for k in range(11)]
ISIR = {2: 6, 5: 8, 7: 8, 9: 6}     # bu sıçanlar vurulmadan önce ısırır (hasar)
BOSS_VUR = [KRAL + 0.6, KRAL + 1.2]  # Kral Sıçan'a iki vuruş (8 + 8), sonra sıçrar
TUM_VUR = TH + BOSS_VUR


def _can_olay():
    ev = [(TH[k] - 0.22, h) for k, h in ISIR.items()]
    ev += [(YAPIS + 0.15, 7), (wt("K03", 1), 6)]
    return sorted(ev)


CAN_OLAY = _can_olay()


def can_t(t):
    if t >= CAN60:
        return int(round(lerp(9, 60, ease(ramp(t, CAN60 - 0.6, CAN60 + 0.3)))))
    if t >= wt("S03", 4):
        return int(round(lerp(9, 60, ease(ramp(t, CAN60 - 0.6, CAN60 + 0.3)))))
    c = 50
    for a, h in CAN_OLAY:
        if t >= a:
            c -= h
    return c


def dusman_t(t):
    n = 12 - sum(1 for x in TH if t >= x)
    return n - (1 if t >= KRITIK else 0)


def eld_t(t):
    return 85 if t < ELD_UP else 145


def durum_t(t):
    return ("SENK %93",) if t < SENK92 else ("SENK %92",)


def boss_t(t):
    if not KRAL <= t < SEVIYE - 0.5:
        return None
    can, son, kayip = 32, None, 0
    for v in BOSS_VUR:
        if t >= v:
            can, son, kayip = can - 8, v, 8
    if t >= KRITIK:
        can, son, kayip = 0, KRITIK, 16
    a = ramp(t, KRAL, KRAL + 0.3) * (1 - ramp(t, SEVIYE - 1.2, SEVIYE - 0.5))
    return ("KRAL SIÇAN", 4, can, 32, son, kayip, a)


S_SAAT = 7 * 3600 + 58 * 60 + 5


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=2, can=(50, 50), sayac_ad=lambda t: "DÜŞMAN" if HOOK <= t < SEVIYE else "SAAT",
                 can_t=can_t, eld_t=eld_t, durum_t=durum_t, enerji_t=lambda t: 50, enerji_max=50,
                 saat_t=lambda t: (f"{dusman_t(t)}/12" if HOOK <= t < SEVIYE else S_SAAT + max(0.0, t - HOOK)),
                 seviye_t=lambda t: 3 if t >= SV_UC else 2, canmax_t=lambda t: 60 if t >= SV_UC else 50,
                 boss_t=boss_t, sinema=[(HOOK, END)], rozet=(0.0, HOOK + 3.0),
                 tanitim=dict(kapak_t=wt("K02", 4), alt_baslik="MAHZEN",
                              kanca=("12 düşman.", "1 kılıç."),
                              fragman=[(0.0, M["once"], "serbest"),
                                       (SAVAS + 0.3, YAPIS - 0.05, "serbest"),
                                       (C["Y02"][0] - 0.3, C["Y02"][0] + C["Y02"][1] + 0.2, "serbest")],
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- mahzen koridoru (sahte 3B)
VX, VY = 540, 700


def proj(k, l=0.0):
    """Derinlik k (0 uzak .. 1 yakın), yanal l (-1..1) -> zemin noktası, ölçek."""
    return VX + l * 700 * k, VY + 1220 * k, k


@functools.lru_cache(None)
def mahzen_spr():
    def f(c):
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgb(0.08, 0.065, 0.055); c.fill()
        r = random.Random(9)
        ks = [0.06 * 1.17 ** j for j in range(22)]
        ks = [k for k in ks if k < 1.6]
        for j in range(len(ks) - 1):
            k0, k1 = ks[j], ks[j + 1]
            for side in (-1, 1):                                            # duvar şeridi (taş sıraları)
                x0, x1 = VX + side * 700 * k0, VX + side * 700 * k1
                yt0, yt1 = VY - 600 * k0, VY - 600 * k1
                yb0, yb1 = VY + 1220 * k0, VY + 1220 * k1
                c.move_to(x0, yt0); c.line_to(x1, yt1); c.line_to(x1, yb1); c.line_to(x0, yb0); c.close_path()
                v = 0.26 + 0.05 * r.random()
                c.set_source_rgb(v, v * 0.9, v * 0.8); c.fill()
                for q in range(1, 9):                                       # taş derzleri
                    u = q / 9
                    c.move_to(x0, lerp(yt0, yb0, u)); c.line_to(x1, lerp(yt1, yb1, u))
                    c.set_source_rgba(0.08, 0.06, 0.05, 0.7); c.set_line_width(max(1, 3 * k1)); c.stroke()
                for q in range(9):
                    u = (q + 0.5 * (j % 2)) / 9
                    xm = (x0 + x1) / 2
                    c.move_to(xm, lerp((yt0 + yt1) / 2, (yb0 + yb1) / 2, u))
                    c.line_to(xm, lerp((yt0 + yt1) / 2, (yb0 + yb1) / 2, u + 1 / 9))
                    c.set_line_width(max(1, 2.5 * k1)); c.stroke()
            # zemin + tavan şeridi
            c.move_to(VX - 700 * k0, VY + 1220 * k0); c.line_to(VX + 700 * k0, VY + 1220 * k0)
            c.line_to(VX + 700 * k1, VY + 1220 * k1); c.line_to(VX - 700 * k1, VY + 1220 * k1); c.close_path()
            v = 0.2 + 0.04 * (j % 2)
            c.set_source_rgb(v, v * 0.88, v * 0.76); c.fill()
            c.move_to(VX - 700 * k0, VY - 600 * k0); c.line_to(VX + 700 * k0, VY - 600 * k0)
            c.line_to(VX + 700 * k1, VY - 600 * k1); c.line_to(VX - 700 * k1, VY - 600 * k1); c.close_path()
            c.set_source_rgb(0.12, 0.09, 0.07); c.fill()
        for q in range(-6, 7):                                              # zemin taşları (derinliğe çizgiler)
            c.move_to(VX + q * 20, VY + 30); c.line_to(VX + q * 270, 1920 + 400)
            c.set_source_rgba(0.06, 0.05, 0.04, 0.6); c.set_line_width(2.5); c.stroke()
        for kb in (0.22, 0.42, 0.75, 1.25):                                 # ahşap kemer kirişleri
            w = 700 * kb; th_ = 46 * kb
            for side in (-1, 1):
                c.rectangle(VX + side * w - (th_ if side > 0 else 0), VY - 600 * kb, th_, 1820 * kb)
                han.fill(c, (82, 56, 34), lw=max(1, 2 * kb))
            c.rectangle(VX - w, VY - 600 * kb, 2 * w, th_ * 1.2); han.fill(c, (92, 62, 38), lw=max(1, 2 * kb))
        for k in range(14):                                                 # su birikintileri, saman
            px, py = r.uniform(200, 880), r.uniform(1300, 1850)
            KG.elips(c, px, py, r.uniform(30, 90), r.uniform(8, 20)); c.set_source_rgba(0.12, 0.13, 0.16, 0.5); c.fill()
        # fener (kirişte)
        x, y = FENER
        c.move_to(x, 760); c.line_to(x, y - 40); c.set_source_rgba(0.1, 0.08, 0.06, 1); c.set_line_width(4); c.stroke()
        c.rectangle(x - 26, y - 40, 52, 70); han.fill(c, (255, 196, 110), (40, 28, 18), 4)
        c.rectangle(x - 32, y - 48, 64, 12); han.fill(c, (50, 36, 24), lw=2)
    F = KG.ciz(f)
    # ışık: fener + derinlik karanlığı
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt((xx - FENER[0]) ** 2 + (yy - FENER[1]) ** 2)
    L = 0.25 + 1.25 * np.exp(-(d / 520) ** 2) + 0.35 * np.exp(-((xx - 540) ** 2 + (yy - 1650) ** 2) / 500 ** 2)
    dv = np.sqrt((xx - VX) ** 2 + ((yy - VY) * 1.3) ** 2)
    L *= np.clip(dv / 520, 0.06, 1.0) ** 1.3
    F[..., :3] *= L[..., None] * np.array([1.0, 0.86, 0.66], np.float32)
    han.isik_parla(F, FENER[0], FENER[1], 120, (255, 190, 100), 0.5)
    return F


def gozler_ciz(c, t, adet, k_lo=0.08, k_hi=0.28, tohum=1, a=1.0):
    """Karanlık derinlikte kızıl göz çiftleri (yanıp söner)."""
    r = random.Random(tohum)
    for j in range(adet):
        k = r.uniform(k_lo, k_hi); l = r.uniform(-0.85, 0.85)
        x, y, s = proj(k, l)
        y -= r.uniform(10, 60) * k
        on = 0.6 + 0.4 * math.sin(t * r.uniform(1.5, 3) + j)
        if (t * 0.5 + j * 0.37) % 3.1 < 0.08:
            on = 0.0
        for dx in (-1, 1):
            KG.elips(c, x + dx * 26 * s, y, 7 * s + 1.5, 4 * s + 1.2)
            c.set_source_rgba(1, 0.2, 0.12, a * on); c.fill()
            KG.daire(c, x + dx * 26 * s, y, 18 * s + 4)
            c.set_source_rgba(1, 0.15, 0.1, 0.18 * a * on); c.fill()


def sican_ciz(c, x, y, s, faz=0.0, a=1.0, don=0.0, boy=1.0, hp=None, yara=False):
    """Kameraya doğru gelen sıçan (önden 3/4). (x, y) zemin, s ölçek (1 ~ 230 px boy). don: ölüm dönüşü (rad)."""
    c.save(); c.translate(x, y); c.rotate(don); c.scale(s * boy, s * boy)
    KG.elips(c, 0, 0, 120, 26); c.set_source_rgba(0, 0, 0, 0.4 * a); c.fill()
    w = 2 * math.pi * faz
    c.move_to(30, -60); c.curve_to(140, -100 + 30 * math.sin(w), 150, -190, 90 + 30 * math.sin(w * 0.5), -230)   # kuyruk
    c.set_source_rgba(0.62, 0.42, 0.4, a); c.set_line_width(10); c.stroke()
    for sx, ph in ((-1, 0), (1, math.pi)):                                   # bacaklar
        dy = 10 * math.sin(w + ph)
        KG.elips(c, sx * 62, -14 + dy, 22, 14); c.set_source_rgba(0.55, 0.38, 0.36, a); c.fill()
    KG.elips(c, 0, -90, 105, 82)                                             # gövde
    g = KG.cairo.RadialGradient(-30, -130, 10, 0, -90, 120)
    g.add_color_stop_rgba(0, 0.42, 0.36, 0.32, a); g.add_color_stop_rgba(1, 0.16, 0.13, 0.12, a)
    c.set_source(g); c.fill()
    for j in range(10):                                                      # kıl tutamları
        aa = -2.8 + j * 0.3
        c.move_to(math.cos(aa) * 90, -90 + math.sin(aa) * 70)
        c.line_to(math.cos(aa) * 112, -96 + math.sin(aa) * 84)
        c.set_source_rgba(0.1, 0.08, 0.07, 0.8 * a); c.set_line_width(4); c.stroke()
    for sx in (-1, 1):                                                       # kulaklar
        KG.elips(c, sx * 58, -132, 30, 34); c.set_source_rgba(0.3, 0.24, 0.22, a); c.fill()
        KG.elips(c, sx * 58, -130, 18, 22); c.set_source_rgba(0.75, 0.5, 0.5, a); c.fill()
    KG.elips(c, 0, -62, 62, 52); c.set_source_rgba(0.34, 0.28, 0.25, a); c.fill()   # kafa
    c.move_to(-40, -50); c.curve_to(-30, -8, 30, -8, 40, -50); c.close_path()       # burun (kameraya)
    c.set_source_rgba(0.38, 0.31, 0.28, a); c.fill()
    KG.daire(c, 0, -14, 11); c.set_source_rgba(0.85, 0.5, 0.52, a); c.fill()
    for sx in (-1, 1):
        KG.elips(c, sx * 26, -76, 11, 9); c.set_source_rgba(1, 0.18, 0.1, a); c.fill()           # kızıl göz
        KG.daire(c, sx * 26, -76, 22); c.set_source_rgba(1, 0.2, 0.1, 0.2 * a); c.fill()
        for q in (-1, 0, 1):                                                 # bıyık
            c.move_to(sx * 16, -22); c.line_to(sx * 80, -30 + q * 14)
            c.set_source_rgba(0.85, 0.8, 0.75, 0.6 * a); c.set_line_width(2); c.stroke()
    c.rectangle(-8, -4, 7, 14); c.rectangle(1, -4, 7, 14); c.set_source_rgba(0.95, 0.9, 0.7, a); c.fill()   # dişler
    if yara:                                                                 # kılıç yarası
        c.move_to(-95, -150); c.curve_to(-30, -110, 30, -80, 95, -40); c.line_to(90, -26); c.curve_to(30, -66, -30, -96, -98, -136)
        c.close_path(); c.set_source_rgba(0.6, 0.02, 0.05, a); c.fill()
        for q in range(5):
            KG.elips(c, -60 + q * 34, -112 + q * 20 + 26, 6, 14); c.set_source_rgba(0.5, 0.0, 0.03, a); c.fill()
    c.restore()
    if hp is not None and a > 0.5:                                           # can çubuğu + hedef halkası
        bw = 110 * s
        c.rectangle(x - bw / 2, y - 270 * s * boy, bw, 11 * s + 4); c.set_source_rgba(0.1, 0, 0, 0.8); c.fill()
        c.rectangle(x - bw / 2, y - 270 * s * boy, bw * hp, 11 * s + 4); c.set_source_rgba(0.9, 0.15, 0.15, 0.95); c.fill()
        KG.elips(c, x, y, 120 * s * boy, 30 * s * boy); c.set_source_rgba(1, 0.25, 0.2, 0.7); c.set_line_width(3); c.stroke()


def sican_durum(t, k):
    """k. sıçanın (x, y, s, faz, a, don, hp) durumu ya da None."""
    th = TH[k]
    l = -0.55 if k % 2 == 0 else 0.55
    ts = th - 2.2
    if t < ts:
        return None
    if t < th:
        u = ramp(t, ts, th - 0.1)
        kk = lerp(0.12, 0.72, u ** 1.6)
        x, y, s = proj(kk, l * u + l * 0.3 * (1 - u))
        if k in ISIR and th - 0.3 <= t < th:                                 # sıçrayıp ısırır
            q = math.sin(math.pi * ramp(t, th - 0.3, th - 0.05))
            x, y = lerp(x, 540 + 60 * (1 if l > 0 else -1), q), y + 60 * q
        return x, y, s * 1.2, (t - ts) * 4.5, 1.0, 0.0, 1.0
    d = t - th
    if d > 0.55:
        return None
    x0, y0, s0 = proj(0.72, l)
    yon = -1 if k % 2 == 0 else 1
    return (x0 + yon * 380 * d, y0 - 520 * d + 900 * d * d, s0 * 1.2, 0.0, 1 - ramp(d, 0.3, 0.55), yon * 9 * d, 0.0)


def savur(t):
    """O anki savurma: (dirsek, el, açı, arkada) yerel koordinat (kayra_arka) veya hazır duruş."""
    hazir = -1.05
    a = hazir
    for j, v in enumerate(TUM_VUR):
        if v - 0.32 <= t < v + 0.25:
            sag_sol = j % 2 == 0
            a0, a1 = (-0.75, -3.45) if sag_sol else (-2.45, 0.3)
            if t < v - 0.12:                                                 # kurulma
                a = lerp(hazir, a0, ease(ramp(t, v - 0.32, v - 0.12)))
            elif t < v + 0.04:                                               # kesiş
                a = lerp(a0, a1, ramp(t, v - 0.12, v + 0.04) ** 0.8)
            else:                                                            # toparlanma
                a = lerp(a1, hazir, ease(ramp(t, v + 0.04, v + 0.25)))
            break
    el = (118 + 210 * math.cos(a), -700 + 170 * math.sin(a))
    dir_ = (lerp(118, el[0], 0.5) + 60, lerp(-810, el[1], 0.5) + 30)
    kan = min(1.0, 0.35 * sum(1 for v in TUM_VUR if t >= v))
    return dir_, el, a, math.cos(a) < -0.35, kan


def iz_ciz(c, t, x, y, s):
    """Kesişte bıçağın taradığı hilal (anime 'slash' izi): iç kenar kabzaya yakın, dış kenar uç; geriye doğru söner."""
    for j, v in enumerate(TUM_VUR):
        if v - 0.12 <= t < v + 0.16:
            t0 = v - 0.12
            t1 = min(t, v + 0.04)
            if t1 <= t0 + 0.01:
                continue
            son = 1 - ramp(t, v + 0.04, v + 0.16)
            qs = np.linspace(max(t0, t1 - 0.13), t1, 12)
            dis, ic = [], []
            for q in qs:
                d_, el, a, _, _ = savur(q)
                bx, by = el[0], el[1] + 8
                dis.append((x + s * (bx + 470 * math.cos(a)), y + s * (by + 470 * math.sin(a))))
                ic.append((x + s * (bx + 150 * math.cos(a)), y + s * (by + 150 * math.sin(a))))
            for k in range(len(qs) - 1):
                f_ = (k + 1) / (len(qs) - 1)
                c.move_to(*ic[k]); c.line_to(*dis[k]); c.line_to(*dis[k + 1]); c.line_to(*ic[k + 1]); c.close_path()
                c.set_source_rgba(1, 0.97, 0.9, 0.38 * f_ ** 1.5 * son); c.fill()
            c.move_to(*dis[0])
            for p_ in dis[1:]:
                c.line_to(*p_)
            c.set_source_rgba(1, 1, 1, 0.9 * son); c.set_line_width(5 * s + 2); c.stroke()


KX, KY, KS = 540, 1880, 0.82


def kayra_arkadan(F, t, mod="dur", faz=0.0, kilic_savur=True):
    kol = savur(t) if kilic_savur else None
    b5.kayra_arka(F, t, KX, KY, KS, faz, mod, isik=(0.62, 0.52, 0.46), kenar=(1.0, 0.72, 0.45), kol_sag=kol)


def kral_ciz(c, t, a=1.0):
    u = ease(ramp(t, KRAL, KRAL + 1.0))
    k = lerp(0.2, 0.62, u)
    x, y, s = proj(k, 0.5)
    geri = sum(math.sin(math.pi * ramp(t, v, v + 0.25)) for v in BOSS_VUR) * 30
    sican_ciz(c, x, y - geri * s, s * 2.9, t * 3.0, a, 0.0, 1.0, None)


def s_savas(t, n):
    F = mahzen_spr().copy()
    kalan = 11 - sum(1 for x in TH if t >= x)
    cairo(F, lambda c: gozler_ciz(c, t, 3 + 2 * kalan, 0.08, 0.26, 3))
    hits = []

    def sicanlar(c):
        if t >= KRAL:
            kral_ciz(c, t)
        for k in range(11):
            d = sican_durum(t, k)
            if d:
                sican_ciz(c, d[0], d[1], d[2], d[3], d[4], d[5], 1.0, d[6] if t < TH[k] else None, t >= TH[k])
    def kan_yer(c):                                                          # yerde kalan kan izleri
        for k in range(11):
            if t >= TH[k] + 0.15:
                x0, y0, s0 = proj(0.72, -0.55 if k % 2 == 0 else 0.55)
                yon = -1 if k % 2 == 0 else 1
                r_ = random.Random(k)
                for q in range(4):
                    KG.elips(c, x0 + yon * (40 + q * 60) * s0 + r_.uniform(-20, 20), y0 + r_.uniform(-10, 10),
                             (60 - q * 10) * s0, (16 - q * 2) * s0)
                    c.set_source_rgba(0.32, 0.01, 0.03, 0.85); c.fill()
        if t >= KRAL:
            for v in BOSS_VUR:
                if t >= v + 0.15:
                    x0, y0, s0 = proj(0.62, 0.5)
                    KG.elips(c, x0 - 30 + 60 * (v == BOSS_VUR[1]), y0 + 5, 70 * s0, 18 * s0)
                    c.set_source_rgba(0.32, 0.01, 0.03, 0.85); c.fill()
    cairo(F, kan_yer)
    cairo(F, sicanlar)
    for k in range(11):                                                      # kesişte kan sıçrar
        x0, y0, s0 = proj(0.72, -0.55 if k % 2 == 0 else 0.55)
        yon = (-1.0, -0.5) if k % 2 == 0 else (1.0, -0.5)
        dizi.kan_sicrat(F, t, TH[k], x0, y0 - 130 * s0, yon, 55, 0.75, 10 + k, yer=y0 + 15)
    for j, v in enumerate(BOSS_VUR):
        x0, y0, s0 = proj(0.62, 0.5)
        dizi.kan_sicrat(F, t, v, x0 - 40, y0 - 260 * s0, (-1.0 if j == 0 else 1.0, -0.6), 70, 0.9, 40 + j, yer=y0 + 15)
    kayra_arkadan(F, t)
    cairo(F, lambda c: iz_ciz(c, t, KX, KY, KS))
    for k in range(11):                                                      # vuruş kıvılcımı
        if 0 <= t - TH[k] < 0.18:
            x0, y0, s0 = proj(0.72, -0.55 if k % 2 == 0 else 0.55)
            han.isik_parla(F, x0, y0 - 140 * s0, 110, (255, 230, 190), 0.6 * (1 - (t - TH[k]) / 0.18))
            hits.append((TH[k], x0, y0 - 300 * s0, "8", (255, 255, 255)))
    for v in BOSS_VUR:
        if 0 <= t - v < 0.18:
            x0, y0, s0 = proj(0.62, 0.5)
            han.isik_parla(F, x0, y0 - 240 * s0, 120, (255, 230, 190), 0.5)
    im = post(F, n)
    sx, sy = 0, 0
    for v in TUM_VUR:
        dx, dy = sarsinti(t, v, 0.12, 6)
        sx, sy = sx + dx, sy + dy
    for a_, h in CAN_OLAY:
        dx, dy = sarsinti(t, a_, 0.2, 12)
        sx, sy = sx + dx, sy + dy
    im = kamera(im, 1.0 + 0.04 * ramp(t, KRAL, YAPIS), 540, 1300, sx, sy)
    for a_, h in CAN_OLAY:                                                   # ısırık: kızıl kenar
        if 0 <= t - a_ < 0.4:
            im = vflas(im, t, a_, 0.45, 0.35, (200, 20, 20))
    if t >= KRAL - 0.1:
        im = vflas(im, t, KRAL, 0.35, 0.3, (120, 0, 0))
    im = ui(im, t)
    for k in range(11):
        if 0 <= t - TH[k] < 0.9:
            x0, y0, s0 = proj(0.72, -0.55 if k % 2 == 0 else 0.55)
            im = yuzen_yazi(im, t, TH[k], x0, y0 - 380 * s0, "8", (255, 255, 255), 54, None, 0.9)
    for v in BOSS_VUR:
        if 0 <= t - v < 0.9:
            im = yuzen_yazi(im, t, v, 760, 1060, "8", (255, 255, 255), 60, None, 0.9)
    for a_, h in CAN_OLAY:
        if 0 <= t - a_ < 0.9 and a_ < YAPIS:
            im = yuzen_yazi(im, t, a_, 330, 1080, f"-{h}", (255, 70, 60), 50, None, 0.9)
    if KRAL <= t < KRAL + 1.4:
        im = yuzen_yazi(im, t, KRAL + 0.1, 540, 760, "KRAL SIÇAN", (255, 80, 70), 64, "BOSS", 1.3)
    return im


# ---------------------------------------------------------------- iniş (kanca) + yakın planlar
@functools.lru_cache(None)
def mahzen_yakin_bg():
    return yakin_bg(mahzen_spr(), 240, 560, 600, 9, 1.0)


IS_MAH = (190, 150, 120)
NI_MAH = (FENER[0] - 200, FENER[1] - 300, (255, 190, 110), 0.45, 1300)


def mahzen_cu(t, i, ifade, bak, P=None, kar=0.18, z=1.0):
    F = mahzen_yakin_bg().copy()
    kayra_yakin(F, t, i, ifade, bak, P=P, isik=IS_MAH, ni=NI_MAH, karanlik=kar)
    return F


def s_inis(t, n):
    if CU1 <= t < GENIS2:
        F = mahzen_cu(t, aktif(t, ["K01"]), "korku", (0.85, -0.1))
        im = post(F, n)
        im = kamera(im, 1.02 + 0.04 * ramp(t, CU1, GENIS2), 480, 760)
        return ui(im, t)
    if CU2 <= t < ARKA0:
        P0 = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-3, bas=0)
        P1 = K3.poz("kilic_bak")
        u = ease(ramp(t, wt("K02", 2) - 0.2, wt("K02", 2) + 0.3))
        P = K3.karis(P0, P1, u)
        P["kilic"] = P1.get("kilic", 0) if u > 0.05 else None
        F = mahzen_cu(t, aktif(t, ["K02"]), "kararli", (0.8, -0.05), P=P)
        if u > 0.5:
            dizi.kilic_parilti(F, t, 470, 1440, 1.75, P, True, u, (255, 230, 190))
        im = post(F, n)
        im = kamera(im, 1.0 + 0.04 * ramp(t, CU2, ARKA0), 480, 760)
        return ui(im, t)
    F = mahzen_spr().copy()
    goz = 0
    if t >= wt("K01", 0):
        goz = int(2 + 6 * ramp(t, wt("K01", 0), CU1))
    if t >= GENIS2:
        goz = int(8 + 22 * ramp(t, GENIS2, GENIS2 + 0.6))
    cairo(F, lambda c: gozler_ciz(c, t, goz, 0.08, 0.3, 3))
    if t < ARKA0:
        faz = (t - HOOK) / 1.4
        mod = "yuru" if t < CU1 - 0.2 else "dur"
        b5.kayra_arka(F, t, KX, KY, KS, faz, mod, isik=(0.62, 0.52, 0.46), kenar=(1.0, 0.72, 0.45), kilic=False)
    else:
        kayra_arkadan(F, t)
    im = post(F, n)
    if t < CU1:
        im = kamera(im, 1.12 - 0.08 * ease(ramp(t, HOOK, CU1)), 540, 1150)
    else:
        im = kamera(im, 1.0 + 0.05 * ramp(t, GENIS2, CU2), 540, 1100)
    im = dizi.geri_sar(im, t, HOOK, "1 DAKİKA ÖNCE")
    pl = None
    if C["S01"][0] - 0.05 <= t < CU2:
        T1 = (("Düşman", 1, 1), ("sayısı:", 2, 2), ("12", 3, 3))
        pl = panel("S01", t, 640, "⚠  UYARI  ⚠", ((T1, 50, (255, 120, 110)),), KIRMIZI, 180, son=CU2)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- POV: Kral Sıçan üstünde
@functools.lru_cache(None)
def tavan_spr():
    def f(c):
        g = KG.cairo.RadialGradient(540, 700, 50, 540, 900, 1100)
        g.add_color_stop_rgb(0, 0.3, 0.24, 0.18); g.add_color_stop_rgb(1, 0.04, 0.03, 0.03)
        c.rectangle(0, 0, 1080, 1920); c.set_source(g); c.fill()
        for j in range(-3, 4):                                               # kirişler (alttan perspektif)
            c.move_to(540 + j * 60, 700); c.line_to(540 + j * 520, -200)
            c.set_source_rgba(0.12, 0.08, 0.05, 1); c.set_line_width(40); c.stroke()
        for j in range(5):
            y = 700 - j * 170
            c.move_to(0, y); c.line_to(1080, y); c.set_source_rgba(0.14, 0.1, 0.07, 1); c.set_line_width(26); c.stroke()
    return KG.ciz(f)


def kral_kafa(c, x, y, s, agiz, t, a=1.0):
    """Kameraya eğilmiş dev sıçan kafası (alttan bakış)."""
    c.save(); c.translate(x, y); c.scale(s, s)
    for sx in (-1, 1):
        KG.elips(c, sx * 250, -230, 110, 130); c.set_source_rgba(0.25, 0.2, 0.18, a); c.fill()
        KG.elips(c, sx * 250, -226, 70, 90); c.set_source_rgba(0.7, 0.42, 0.42, a); c.fill()
    KG.elips(c, 0, -60, 330, 260)
    g = KG.cairo.RadialGradient(-60, -160, 20, 0, -60, 340)
    g.add_color_stop_rgba(0, 0.42, 0.35, 0.3, a); g.add_color_stop_rgba(1, 0.12, 0.1, 0.09, a)
    c.set_source(g); c.fill()
    r = random.Random(5)
    for j in range(40):
        aa = r.uniform(0, 2 * math.pi); rr = r.uniform(200, 320)
        c.move_to(math.cos(aa) * rr, -60 + math.sin(aa) * rr * 0.78)
        c.line_to(math.cos(aa) * (rr + 40), -60 + math.sin(aa) * (rr + 40) * 0.78)
        c.set_source_rgba(0.08, 0.06, 0.05, 0.7 * a); c.set_line_width(7); c.stroke()
    for sx in (-1, 1):
        KG.elips(c, sx * 120, -130, 46, 34); c.set_source_rgba(1, 0.16, 0.08, a); c.fill()
        KG.elips(c, sx * 120, -130, 16, 26); c.set_source_rgba(0.2, 0, 0, a); c.fill()
        KG.daire(c, sx * 120, -130, 90); c.set_source_rgba(1, 0.2, 0.1, 0.12 * a); c.fill()
    KG.elips(c, 0, 90, 170, 130); c.set_source_rgba(0.36, 0.29, 0.26, a); c.fill()   # burun-ağız
    KG.elips(c, 0, 40, 46, 30); c.set_source_rgba(0.6, 0.32, 0.34, a); c.fill()
    ag = 40 + 90 * agiz
    KG.elips(c, 0, 150, 110, ag); c.set_source_rgba(0.25, 0.04, 0.05, a); c.fill()
    for sx in (-1, 1):
        c.rectangle(sx * 34 - 28 * (sx < 0), 150 - ag, 28, 70); c.set_source_rgba(0.95, 0.88, 0.6, a); c.fill()
        c.rectangle(sx * 30 - 24 * (sx < 0), 150 + ag - 56, 24, 56); c.fill()
        for q in (-1, 0, 1):
            c.move_to(sx * 90, 70); c.line_to(sx * 330, 40 + q * 50)
            c.set_source_rgba(0.85, 0.8, 0.75, 0.6 * a); c.set_line_width(4); c.stroke()
    c.restore()


def s_pov(t, n):
    F = tavan_spr().copy()
    dus = ease(ramp(t, KRITIK + 0.15, KRITIK + 0.9))
    sic = ease(ramp(t, YAPIS, YAPIS + 0.25))
    titre = 14 * math.sin(t * 40) * (t < KRITIK)
    x = 540 + titre - 700 * dus
    y = lerp(-300, 760, sic) - 500 * dus
    s = lerp(0.7, 1.35, sic) * (1 + 0.04 * math.sin(t * 7))
    agiz = 0.6 + 0.4 * math.sin(t * 9) if t < KRITIK else 1.0
    cairo(F, lambda c: kral_kafa(c, x, y, s, agiz, t, 1 - ramp(t, KRITIK + 0.6, KRITIK + 1.0)))
    # Kayra'nın kılıcı: önce yatay (kalkan gibi), kritikte yukarı saplanır
    st = ease(ramp(t, KRITIK - 0.12, KRITIK + 0.02))

    def kilic(c):
        if t >= KRITIK + 1.6:
            return
        cx, cy = lerp(540, 560, st), lerp(1380, 1250, st)
        a = lerp(-0.12, -1.45, st)
        c.save(); c.translate(cx, cy); c.rotate(a)
        c.move_to(-460, -16); c.line_to(360, -14); c.line_to(430, 0); c.line_to(360, 14); c.line_to(-460, 16); c.close_path()
        g = KG.cairo.LinearGradient(0, -16, 0, 16)
        g.add_color_stop_rgb(0, 0.85, 0.82, 0.78); g.add_color_stop_rgb(1, 0.4, 0.38, 0.38)
        c.set_source(g); c.fill()
        if t >= KRITIK:
            c.move_to(-60, -12); c.line_to(420, -2); c.line_to(420, 4); c.line_to(-40, 14); c.close_path()
            c.set_source_rgba(0.55, 0.02, 0.05, 0.85); c.fill()
        c.restore()
        for ex in ((-1, 300), (1, 300)):                                      # yumruklar (bıçağı iki elle iter)
            hx = cx + ex[0] * ex[1] * math.cos(a) if st < 0.5 else cx - 120 - 80 * (ex[0] > 0)
            hy = cy + ex[0] * ex[1] * math.sin(a) if st < 0.5 else cy + 300 + 120 * (ex[0] > 0)
            c.move_to(hx, hy + 70); c.line_to(hx + ex[0] * 120, 1980)
            c.set_source_rgba(0.3, 0.22, 0.16, 1); c.set_line_width(120); c.stroke()      # kol (tunik)
            KG.elips(c, hx, hy + 20, 58, 62); han.fill(c, (150, 108, 84), lw=3)            # yumruk
            for q in range(3):
                c.move_to(hx - 36, hy - 4 + q * 18); c.line_to(hx + 30, hy - 8 + q * 18)
                c.set_source_rgba(0.3, 0.18, 0.12, 0.8); c.set_line_width(3); c.stroke()
    cairo(F, kilic)
    dizi.kan_sicrat(F, t, KRITIK, 560, 900, (0.0, 1.0), 140, 1.3, 77)
    dizi.kan_sicrat(F, t, KRITIK + 0.05, 600, 860, (0.8, 0.6), 80, 1.1, 78)
    if KRITIK <= t < KRITIK + 0.6:
        han.isik_parla(F, 560, 820, 300, (255, 240, 220), 0.6 * (1 - (t - KRITIK) / 0.6))
    if t >= KRITIK + 0.05:                                                   # ekrana (kameraya) sıçrayan damlalar
        r_ = random.Random(31)
        a_ = 1 - ramp(t, KRITIK + 2.0, SEVIYE)

        def damla(c):
            for q in range(14):
                x_, y_, rr = r_.uniform(80, 1000), r_.uniform(500, 1700), r_.uniform(10, 34)
                KG.elips(c, x_, y_ + 40 * ramp(t, KRITIK, KRITIK + 2.5) * (q % 3), rr, rr * 1.15)
                c.set_source_rgba(0.45, 0.0, 0.03, 0.75 * a_); c.fill()
        cairo(F, damla)
    im = post(F, n)
    im = kamera(im, 1.0, 540, 960, *sarsinti(t, YAPIS + 0.15, 0.35, 22))
    im = kamera(im, 1.0, 540, 960, *sarsinti(t, KRITIK, 0.3, 26))
    im = vflas(im, t, YAPIS + 0.15, 0.5, 0.4, (200, 20, 20))
    im = vflas(im, t, KRITIK, 0.7, 0.35, (255, 250, 235))
    pl = None
    if C["S02"][0] - 0.05 <= t:
        T1 = (("Kritik", 0, 0), ("vuruş.", 1, 1))
        T2 = (("Hasar:", 2, 2), ("16", 3, 3))
        pl = panel("S02", t, 720, "◆  KRİTİK  ◆", ((T1, 46, (255, 255, 255)), (T2, 50, (255, 210, 110))), ALTIN, 220,
                   son=SEVIYE - 0.05)
    im = ui(im, t, panel=pl)
    if t >= KRITIK:
        im = yuzen_yazi(im, t, KRITIK + 0.02, 560, 1000, "KRİTİK! 16", (255, 220, 90), 76, None, 1.2)
    if t >= wt("K03", 1) - 0.05 and t < KRITIK:
        im = yuzen_yazi(im, t, wt("K03", 1), 300, 1300, "-6", (255, 70, 60), 54, None, 0.9)
    return im


# ---------------------------------------------------------------- seviye 3 + ödül
def oluler(c):
    r = random.Random(4)
    for k in range(9):
        x, y, s = proj(r.uniform(0.35, 0.8), r.uniform(-0.8, 0.8))
        c.save(); c.translate(x, y); c.scale(s * 0.85, s * 0.55)
        KG.elips(c, 20, 0, 170, 60); c.set_source_rgba(0.3, 0.01, 0.03, 0.85); c.fill()
        KG.elips(c, 0, -30, 100, 50); c.set_source_rgba(0.18, 0.15, 0.14, 1); c.fill()
        c.move_to(80, -30); c.curve_to(150, -20, 170, 10, 220, 0); c.set_source_rgba(0.5, 0.35, 0.33, 1); c.set_line_width(9); c.stroke()
        c.restore()
    x, y, s = proj(0.5, 0.3)                                                 # Kral Sıçan cesedi
    c.save(); c.translate(x, y); c.scale(s * 1.8, s * 1.0)
    KG.elips(c, 30, 0, 220, 70); c.set_source_rgba(0.3, 0.01, 0.03, 0.85); c.fill()
    KG.elips(c, 0, -40, 120, 60); c.set_source_rgba(0.16, 0.13, 0.12, 1); c.fill(); c.restore()


def s_seviye(t, n):
    if K04_CU <= t < K04_SON:
        F = mahzen_cu(t, aktif(t, ["K04"]), "sok", (0.8, 0.1), kar=0.12)
        im = post(F, n)
        im = kamera(im, 1.03 + 0.03 * ramp(t, K04_CU, K04_SON), 480, 760)
        return ui(im, t)
    F = mahzen_spr().copy()
    cairo(F, oluler)
    kayra_arkadan(F, t, kilic_savur=False)
    if t < K04_CU:
        u = ramp(t, SEVIYE, SEVIYE + 0.4) * (1 - ramp(t, K04_CU - 0.4, K04_CU))
        han.isik_parla(F, KX, KY - 1100, 380, (255, 215, 120), 0.22 * u)
        b5.sifa_parcaciklari(F, t, SEVIYE, KX, KY - 300, 3.5, 70)
    im = post(F, n)
    im = kamera(im, 1.04 - 0.04 * ramp(t, SEVIYE, K04_CU), 540, 1250)
    im = vflas(im, t, SEVIYE + 0.05, 0.45, 0.35, (255, 225, 150))
    pl = None
    if t < K04_CU:
        T1 = (("Seviye", 2, 2), ("3", 3, 3))
        T2 = (("Can:", 4, 4), ("60", 5, 5))
        pl = panel("S03", t, 640, "◆  SEVİYE ATLADIN  ◆", ((T1, 54, (255, 225, 120)), (T2, 44, (140, 255, 160))),
                   ALTIN, 230, son=K04_CU)
    else:
        T1 = (("Görev", 0, 0), ("tamamlandı.", 1, 1))
        T2 = (("Ödül:", 2, 2), ("60", 3, 3), ("Eld", 4, 4))
        pl = panel("S04", t, 640, "✓  DEĞİRMEN MAHZENİ  ✓", ((T1, 44, (255, 255, 255)), (T2, 46, (255, 215, 110))),
                   YESIL, 230, son=DUVAR - 0.05)
    im = ui(im, t, panel=pl)
    if SV_UC <= t < SV_UC + 1.6:
        im = yuzen_yazi(im, t, SV_UC, 540, 1000, "SEVİYE 3", (255, 220, 110), 80, "+10 CAN", 1.6)
    if ELD_UP <= t < ELD_UP + 1.8:
        im = yuzen_yazi(im, t, ELD_UP, 540, 1000, "+60 Eld", (255, 210, 90), 66, "Kolye: 145/500 Eld", 1.8)
    return im


# ---------------------------------------------------------------- duvar: K ve çentikler
@functools.lru_cache(None)
def duvar_spr():
    def f(c):
        c.rectangle(0, 0, 1600, 1920); c.set_source_rgb(0.3, 0.27, 0.24); c.fill()
        r = random.Random(11)
        for j, yy in enumerate(range(-40, 1960, 150)):
            off = (j % 2) * 140
            for xx in range(-140 + off, 1700, 280):
                v = 0.32 + 0.08 * r.random()
                c.rectangle(xx + 6, yy + 6, 268, 138); c.set_source_rgb(v, v * 0.92, v * 0.84); c.fill()
                for q in range(6):
                    KG.elips(c, xx + r.uniform(20, 250), yy + r.uniform(20, 120), r.uniform(4, 14), r.uniform(3, 8))
                    c.set_source_rgba(0.18, 0.16, 0.14, 0.4); c.fill()

        def oyuk(x0, y0, x1, y1, w=9):
            c.move_to(x0, y0); c.line_to(x1, y1)
            c.set_source_rgba(0.08, 0.06, 0.05, 1); c.set_line_width(w); c.set_line_cap(1); c.stroke()
            c.move_to(x0 + 3, y0 + 2); c.line_to(x1 + 3, y1 + 2)
            c.set_source_rgba(0.75, 0.68, 0.58, 0.45); c.set_line_width(2.5); c.stroke()
        # büyük K
        oyuk(300, 620, 300, 1000, 16); oyuk(300, 820, 470, 620, 16); oyuk(330, 800, 480, 1000, 16)
        # çentikler: 5'li gruplar
        for g_ in range(18):
            gx = 600 + (g_ % 6) * 160; gy = 560 + (g_ // 6) * 230
            for q in range(4):
                oyuk(gx + q * 24, gy, gx + q * 24 + r.uniform(-4, 4), gy + 130)
            oyuk(gx - 12, gy + 100, gx + 96, gy + 30)
    return KG.ciz(f, 1600, 1920)


def s_duvar(t, n):
    D = duvar_spr()
    u = ease(ramp(t, DUVAR, SU))
    x0 = int(lerp(0, 520, u))
    F = D[:, x0:x0 + W].copy()
    lx = lerp(250, 900, ease(ramp(t, DUVAR + 0.3, SU - 0.4)))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    L = 0.22 + 1.1 * np.exp(-((xx - lx) ** 2 + (yy - 880) ** 2) / 430 ** 2)
    F[..., :3] *= L[..., None] * np.array([1.0, 0.85, 0.62], np.float32)
    if t >= CENTIK:
        han.isik_parla(F, lx, 880, 380, (255, 200, 120), 0.25 * ramp(t, CENTIK, CENTIK + 0.4))
    im = post(F, n)
    im = kamera(im, 1.06 + 0.06 * u, 540, 900)
    im = vflas(im, t, DUVAR, 0.35, 0.25, (255, 220, 170))
    return ui(im, t)


# ---------------------------------------------------------------- su birikintisi: yansıma
PX, PY, PRX, PRY = 540, 900, 470, 600


@functools.lru_cache(None)
def zemin_ust_spr():
    def f(c):
        c.rectangle(0, 0, 1080, 1920); c.set_source_rgb(0.18, 0.15, 0.13); c.fill()
        r = random.Random(14)
        for j, yy in enumerate(range(-60, 1980, 170)):
            for xx in range(-100 + (j % 2) * 120, 1180, 240):
                v = 0.2 + 0.06 * r.random()
                c.rectangle(xx + 5, yy + 5, 230, 160); c.set_source_rgb(v, v * 0.92, v * 0.84); c.fill()
    return KG.ciz(f)


def yansima_buf(t, i, ifade, kizil):
    R = np.zeros((H, W, 4), np.float32)
    R[..., 3] = 1.0
    kayra_yakin(R, t, i, ifade, (0.0, 0.0), x=600, y=2050, s=2.5, isik=(120, 130, 160), karanlik=0.35)
    return R


def yansima_goz():
    P = K3.poz("dinlen", govde=1, boyun=-3, bas=0)
    return K3.nokta(600, 2050, 2.5, P, "goz", ters=True)


def s_su(t, n):
    F = zemin_ust_spr().copy()
    i = aktif(t, ["Y01", "Y02"])
    if K06_CU <= t < Y02_SU:
        F = mahzen_cu(t, aktif(t, ["K06"]), "korku", (0.6, 0.55), kar=0.2)
        im = post(F, n)
        im = kamera(im, 1.03 + 0.05 * ramp(t, K06_CU, Y02_SU), 480, 760)
        return ui(im, t)
    gulum = t >= wt("Y02", 2)
    R = yansima_buf(t, i, "kararli" if gulum else "sakin", gulum)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dalga = 7 * np.sin(yy / 23 + t * 3.0) + 4 * np.sin(yy / 9 - t * 5)
    sx = np.clip(xx + dalga, 0, W - 1).astype(np.int32)
    R = R[np.arange(H)[:, None], sx]
    mask = (((xx - PX) / PRX) ** 2 + ((yy - PY) / PRY) ** 2) < 1.0
    mk = ndimage.gaussian_filter(mask.astype(np.float32), 6)[..., None]
    su = np.array([0.05, 0.07, 0.1], np.float32) + R[..., :3] * np.array([0.75, 0.85, 1.0], np.float32)
    F[..., :3] = F[..., :3] * (1 - mk) + su * mk
    if t >= wt("Y02", 3) - 0.1:                                              # kızıl gözler
        a = ramp(t, wt("Y02", 3) - 0.1, wt("Y02", 3) + 0.4)
        gx, gy = yansima_goz()
        for ex, r_ in ((gx, 46), (gx - 95, 34)):
            han.isik_parla(F, ex, gy, r_, (255, 40, 30), 0.85 * a)
    halka = (t - SU) % 1.6
    cairo(F, lambda c: (KG.elips(c, 760, 1180, 40 + 160 * halka, 12 + 50 * halka),
                        c.set_source_rgba(0.7, 0.8, 0.9, 0.35 * (1 - halka / 1.6)), c.set_line_width(3), c.stroke()))
    yy2 = (yy - 960) / 960
    F[..., :3] *= (1 - 0.45 * (np.sqrt(((xx - 540) / 540) ** 2 + yy2 ** 2)).clip(0, 1.4) / 1.4)[..., None]
    im = post(F, n)
    im = kamera(im, 1.02 + 0.08 * ramp(t, SU, K06_CU) if t < K06_CU else 1.06 + 0.1 * ramp(t, Y02_SU, END), 540, 940)
    im = vflas(im, t, SU, 0.35, 0.25, (180, 200, 255))
    if t >= SENK92:
        im = vflas(im, t, SENK92, 0.6, 0.25, (190, 120, 255))
    pl = None
    if t >= C["S05"][0] - 0.05:
        T1 = (("Senkronizasyon:", 0, 0),)
        T2 = (("%93", 2, 2) if t < SENK92 else ("%92", 3, 3),)
        pl = panel("S05", t, 640, "◆  SENKRONİZASYON  ◆", ((T1, 42, (255, 255, 255)), (T2, 60, MOR)), MOR, 230,
                   son=END - 0.05)
    im = ui(im, t, 1 - ramp(t, END - 0.4, END), panel=pl)
    return im


# ---------------------------------------------------------------- soğuk açılış + bitiş
def s_soguk(t, n):
    return dizi.soguk_acilis(t, n, s_inis, GENIS2 + 0.5, GENIS2 + 1.0, M["once"], "DÜŞMAN: 12", "DEĞİRMEN MAHZENİ",
                             renk=(255, 70, 60), cubuk=(12, 12, 12, "DÜŞMAN {}", KIRMIZI),
                             odak=(540, 900, 1.08), yazi_y=520, cubuk_y=1250, gecis="beyaz")


def s_bitis(t, n):
    return bitis_karti(t, n, END, "Eski Kayra kimden saklanıyordu?", None)


dizi.SAHNE[:] = [
    (0.0, M["once"], s_soguk),
    (HOOK, SAVAS, s_inis),
    (SAVAS, YAPIS, s_savas),
    (YAPIS, SEVIYE, s_pov),
    (SEVIYE, DUVAR, s_seviye),
    (DUVAR, SU, s_duvar),
    (SU, END, s_su),
    (END, TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
