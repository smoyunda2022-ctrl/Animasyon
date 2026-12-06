"""Bölüm 8 "Demirci" görüntü. Ortak motor: ../motor/dizi.py + ../motor/han.py

python3 sahne.py still <t> ...   -> kontrol/b8_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B8.mp4 (+ _1x)
python3 sahne.py kapak|fragman

Akış: soğuk açılış (yeni kılıç, SALDIRI 3 -> 8) -> 10 dakika önce: kalabalık çarşı (yürüyen halk, tezgâhlar),
"Kayra'nın bildikleri" -> demirci: örs, kıvılcım, silah listesi (Demir 100 Eld / Çelik 300 Eld) -> 100 Eld öder
(185 -> 85) -> Demir Kılıç kuşanılır (Saldırı 3 -> 8) -> demirci paslı kılıcın kabzasındaki "K" mührünü tanır:
"Geçen kış geldin. Mezarlık için kılıç istedin." -> görev panosu: Değirmen mahzeni, 60 Eld; kolye 85/500 Eld ->
değirmen mahzeni kapısı, Kayra kılıcını çeker -> bitiş kartı.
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



# ---------------------------------------------------------------- olay anları
ODEME = wt("K03", 1) - 0.1           # "Yüz": sikkeler demirciye
ELD_DUS = wt("S03", 0)               # HUD 185 -> 85
KUSAN = M["kusan"]
SALDIRI8 = wt("S04", 5)              # "sekize"
KABZA_YAKIN = wt("D02", 2) - 0.12    # kabza ara planından demirci yakın plana
K02_YAKIN = C["K02"][0] - 0.15
K04_YAKIN = C["K04"][0] - 0.15
D03_YAKIN = C["D03"][0] - 0.15
K05_YAKIN = C["K05"][0] - 0.15
S06_GENIS = C["S06"][0] - 0.1
GOREV_BAR = wt("S06", 2)             # "seksen beş"
CARSI_YAKIN = wt("K01", 2) - 0.12    # "Bu paslı şeyle": Kayra yakın
K06_YAKIN = C["K06"][0] - 0.2
CEK = C["K06"][0] + C["K06"][1] - 0.1   # kılıcı çeker


# ---------------------------------------------------------------- HUD
def eld_t(t):
    return 185 if t < ELD_DUS else 85


S_SAAT = 7 * 3600 + 41 * 60 + 10


def saat_t(t):
    return S_SAAT + max(0.0, t - HOOK)


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=2, can=(50, 50), sayac_ad="SAAT", can_t=lambda t: 50,
                 eld_t=eld_t, durum_t=lambda t: ("SENK %93",), saat_t=saat_t, enerji_t=lambda t: 50, enerji_max=50,
                 sinema=[(HOOK, M["end"])],
                 rozet=(0.0, HOOK + 3.0),
                 tanitim=dict(kapak_t=SALDIRI8 + 0.3, alt_baslik="DEMİRCİ",
                              kanca=("Kabzada", "adın yazıyor."),
                              fragman=[(0.0, M["once"], "serbest"),                                         # soğuk açılış
                                       (C["D02"][0] - 0.8, C["D03"][0] + C["D03"][1] + 0.3, "serbest")],     # kabza
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- çarşı: tezgâhlar + yürüyen halk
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


def bildikleri(t):
    pa = fade_in_out(t, HOOK + 0.15, CARSI_YAKIN - 0.02, 0.15)
    if pa <= 0:
        return None
    lay = panel_lay(770, "◆  KAYRA'NIN BİLDİKLERİ  ◆", (("Eski Kayra öldü, Umay onu gömdü.", 36, (255, 255, 255)),
                                                        ("Kolye: 185/500 Eld  ·  Senk %93", 36, (255, 225, 150))),
                    ALTIN, 210)
    return lay, pa


def s_carsi(t, n):
    i = aktif(t, ["K01"])
    if t >= CARSI_YAKIN:
        F = yakin_bg(carsi_spr(), 120, 560, 600, 7)
        P = K3.yuru((t - HOOK) / 1.05)
        P["bas"] = -4 if t < wt("K01", 3) else 6
        bak = (0.9, -0.05) if t < wt("K01", 3) else (0.6, 0.45)
        kayra_yakin(F, t, i, "sakin" if t < wt("K01", 4) else "kararli", bak, P=P, ni=(900, 300, (255, 240, 210), 0.3, 1400))
        # önden geçen bulanık kalabalık
        L = KG.bos()
        cairo(L, lambda c: yolcu_ciz(c, t, "ciftci", 2500, 2.2, -380, 1300, 0.0))
        L = bulanik(L, 14)
        F[..., :3] = F[..., :3] * (1 - L[..., 3:4]) + L[..., :3]
        im = post(F, n)
        im = kamera(im, 1.0 + 0.03 * ramp(t, CARSI_YAKIN, M["demirci"]), 480, 780)
        return ui(im, t)
    F = carsi_spr().copy()
    kalabalik(F, t)
    kx = lerp(140, 470, ease(ramp(t, HOOK, CARSI_YAKIN)))
    kayra_ciz(F, kx, 1330, 0.8, K3.yuru((t - HOOK) / 1.05), "sakin", konus(i, t, "o", "duz") if i else "duz",
              (0.9, -0.05), goz_kirp(t, 3), ter=False, ters=True, tt=t, karanlik=0.04, isik=GUN_ISIK,
              nokta_isik=(900, 300, (255, 240, 210), 0.3, 1400))
    kalabalik_on(F, t)
    im = post(F, n)
    im = kamera(im, 1.03 + 0.03 * ramp(t, HOOK, CARSI_YAKIN), 540, 1100)
    im = dizi.geri_sar(im, t, HOOK, "10 DAKİKA ÖNCE")
    return ui(im, t, panel=bildikleri(t))


# ---------------------------------------------------------------- demirci dükkânı
TEZ_Y = 1105
HX, HFEET, HS = 820, 1475, 1.0
KX_T, KY_T, KS_T = 340, 1210, 0.9
ORS = (650, TEZ_Y)                    # örs (tezgâh üstü)
VURUSLAR = [M["demirci"] + 0.08 + 0.6 * k for k in range(3)]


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


@functools.lru_cache(None)
def demirci_yakin_bg():
    F = demirci_spr().copy()
    ocak(F, 0.0)
    return yakin_bg(F, 260, 320, 760, 9)


def tezgah_ciz(c, x0=560):
    c.rectangle(x0, TEZ_Y + 20, W - x0 + 10, H - TEZ_Y); han.fill(c, (90, 62, 40), lw=3)
    for xx in range(x0 + 40, W, 120):
        c.rectangle(xx, TEZ_Y + 70, 90, 600); c.set_source_rgba(0, 0, 0, 0.14); c.set_line_width(3); c.stroke()
    c.rectangle(x0 - 30, TEZ_Y - 6, W - x0 + 40, 34); han.fill(c, (120, 84, 50), lw=2.4)


def ors_ciz(c, x, y, s=1.0, kizgin=0.0):
    c.move_to(x - 70 * s, y); c.line_to(x + 70 * s, y); c.line_to(x + 50 * s, y - 40 * s); c.line_to(x + 80 * s, y - 70 * s)
    c.line_to(x - 60 * s, y - 70 * s); c.curve_to(x - 110 * s, y - 70 * s, x - 140 * s, y - 60 * s, x - 150 * s, y - 52 * s)
    c.curve_to(x - 110 * s, y - 46 * s, x - 70 * s, y - 44 * s, x - 50 * s, y - 40 * s); c.close_path()
    han.fill(c, (60, 62, 68), lw=2.4)
    c.move_to(x - 58 * s, y - 68 * s); c.line_to(x + 78 * s, y - 68 * s)
    c.set_source_rgba(1, 1, 1, 0.25); c.set_line_width(3 * s); c.stroke()
    if kizgin > 0:
        c.rectangle(x - 40 * s, y - 84 * s, 90 * s, 14 * s)
        c.set_source_rgba(1, 0.55 + 0.3 * kizgin, 0.15, 1); c.fill()
        KG.elips(c, x + 5 * s, y - 77 * s, 70 * s, 22 * s); c.set_source_rgba(1, 0.6, 0.2, 0.25 * kizgin); c.fill()


def cekic_ciz(c, x, y, a, s=1.0):
    c.save(); c.translate(x, y); c.rotate(a)
    c.rectangle(-6 * s, -10 * s, 12 * s, 120 * s); han.fill(c, (110, 72, 40), lw=1.8)
    c.rectangle(-28 * s, 100 * s, 56 * s, 34 * s); han.fill(c, (70, 72, 78), lw=2)
    c.restore()


def kivilcim(F, t, t0, x, y, adet=14):
    d = t - t0
    if not 0 <= d < 0.5:
        return

    def f(c):
        r = random.Random(int(t0 * 100))
        for k in range(adet):
            a = r.uniform(-math.pi, 0); v = r.uniform(250, 700)
            px = x + math.cos(a) * v * d; py = y + math.sin(a) * v * d + 900 * d * d
            c.move_to(px, py); c.line_to(px - math.cos(a) * 14, py - math.sin(a) * 14 + 6)
            c.set_source_rgba(1, 0.8, 0.3, 1 - d / 0.5); c.set_line_width(3); c.stroke()
    cairo(F, f)


def _loc(wx, wy, x=HX, y=HFEET, s=HS, yon=-1):
    return ((wx - x) / (s * yon), (wy - y) / s + 300)


def demirci_P(t):
    ag = seviye(aktif(t, ["D01", "D02", "D03"]) or "D01", t)
    P = han._poz(ayakta=True, kalca_y=0, egim=6 + 2 * math.sin(t * 1.1), bas=4 + 3 * math.sin(t * 1.7),
                 goz=0.0 if (t * 0.31 % 1.0) < 0.05 else 1.0, agiz=0.55 * ag)
    yukari, vur = _loc(ORS[0] + 70, TEZ_Y - 330), _loc(ORS[0] + 20, TEZ_Y - 150)
    h = vur
    for v in VURUSLAR:
        if v - 0.45 <= t < v + 0.15:
            q = ease(ramp(t, v - 0.45, v - 0.15)) * (1 - ease(ramp(t, v - 0.12, v)))
            h = (lerp(vur[0], yukari[0], q), lerp(vur[1], yukari[1], q))
    if t >= VURUSLAR[-1] + 0.15:                        # çekici bırakır, Kayra'ya bakar
        u = ease(ramp(t, VURUSLAR[-1] + 0.15, VURUSLAR[-1] + 0.6))
        h = (lerp(vur[0], 90, u), lerp(vur[1], -110, u))
    P["yakin"] = h
    P["uzak"] = _loc(ORS[0] - 40, TEZ_Y - 90)
    P["cekic"] = t < VURUSLAR[-1] + 0.4
    # ödeme: avuç açar, sikkeler gelir, cebe
    if t >= C["K03"][0] - 0.2:
        ac = ease(ramp(t, C["K03"][0] - 0.2, C["K03"][0] + 0.3))
        hed = _loc(640, TEZ_Y - 60)
        cep = ease(ramp(t, ELD_DUS + 0.3, ELD_DUS + 0.8))
        P["yakin"] = (lerp(lerp(90, hed[0], ac), 40, cep), lerp(lerp(-110, hed[1], ac), -60, cep))
    if t >= KUSAN - 0.6:                                  # kılıcı uzatır
        u = ease(ramp(t, KUSAN - 0.6, KUSAN - 0.1))
        P["yakin"] = (lerp(40, *_loc(600, TEZ_Y - 140)[:1], u), lerp(-60, _loc(600, TEZ_Y - 140)[1], u))
    return P


def kayra_dukkan_P(t):
    P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-2)
    uz = ease(ramp(t, C["K03"][0] - 0.3, C["K03"][0] + 0.2)) * (1 - ease(ramp(t, ODEME + 0.5, ODEME + 0.9)))
    if uz > 0:
        h0 = el(KX_T, KY_T, KS_T, P)
        h = (lerp(h0[0], 590, uz), lerp(h0[1], TEZ_Y - 70, uz))
        P = kol_ik(P, KX_T, KY_T, KS_T, h)
        P["el_f"] = "acik_yukari"
    return P, uz


def s_demirci(t, n):
    if K02_YAKIN <= t < C["K03"][0] - 0.35:
        F = demirci_yakin_bg().copy()
        i = aktif(t, ["K02"])
        kayra_yakin(F, t, i, "sok" if t < wt("K02", 3) else "kararli", (0.85, -0.05) if t < wt("K02", 3) else (0.7, 0.2),
                    isik=(210, 160, 130), ni=(1080, 1100, han.ATES, 0.4, 1100))
        im = post(F, n)
        im = kamera(im, 1.0 + 0.04 * ramp(t, K02_YAKIN, C["K03"][0]), 480, 760)
        return ui(im, t)
    F = demirci_spr().copy()
    ocak(F, t)
    Ph = demirci_P(t)
    cairo(F, lambda c: han.kisi_arka(c, HX, HFEET, HS, -1, "demirci", Ph, 0.0, 0.7, t))
    kizgin = 1 - ramp(t, VURUSLAR[-1], VURUSLAR[-1] + 3.0)

    def tez(c):
        tezgah_ciz(c)
        ors_ciz(c, *ORS, 1.0, kizgin)
    cairo(F, tez)
    eh = [None]

    def on(c):
        eh[0] = han.kisi_on(c, HX, HFEET, HS, -1, "demirci", Ph, 0.0, 0.7, t)
        if Ph["cekic"]:
            hx, hy = eh[0]
            vur = any(v - 0.12 <= t < v + 0.1 for v in VURUSLAR)
            cekic_ciz(c, hx, hy, 0.5 if vur else 0.9, 1.0)
    cairo(F, on)
    for v in VURUSLAR:
        kivilcim(F, t, v, ORS[0] + 5, TEZ_Y - 80)
    P, uz = kayra_dukkan_P(t)
    i = aktif(t, ["K03"])
    agiz = konus(i, t, "o", "duz") if i else "duz"
    kayra_ciz(F, KX_T, KY_T, KS_T, P, "sakin", agiz, (0.75, -0.1) if uz < 0.5 else (0.4, 0.3),
              goz_kirp(t, 4) and agiz == "duz", ter=False, ters=True, tt=t, zemin=False, karanlik=0.1,
              isik=(200, 150, 120), nokta_isik=(900, 900, han.ATES, 0.4, 1200))
    hx, hy = el(KX_T, KY_T, KS_T, P)

    def altin(c):
        if C["K03"][0] - 0.1 <= t < ELD_DUS + 0.4:
            u = ease(ramp(t, ODEME, ODEME + 0.45))
            ex, ey = eh[0]
            x, y = lerp(hx, ex - 6, u), lerp(hy - 22, ey - 18, u) - 60 * math.sin(math.pi * u)
            sikke_yigin(c, x, y, 18, 4)
    cairo(F, altin)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.04 * math.sin((t - M["demirci"]) * 0.3), 560, 960,
                *sarsinti(t, VURUSLAR[0], 0.12, 4))
    im = vflas(im, t, M["demirci"], 0.5, 0.2, (255, 200, 140))
    pl = None
    if C["S01"][0] - 0.05 <= t < K02_YAKIN:
        T1 = (("Demir", 0, 0), ("Kılıç:", 1, 1), ("100", 2, 2), ("Eld", 3, 3))
        T2 = (("Saldırı:", 4, 4), ("8", 5, 5))
        sat = [(T1, 44, (255, 255, 255)), (T2, 40, (255, 210, 120))]
        if t < C["S02"][0] - 0.05:
            pl = panel("S01", t, 600, "◆  SİLAHLAR  ◆", sat, ALTIN, 230, son=K02_YAKIN)
        else:
            T3 = (("Çelik", 0, 0), ("Kılıç:", 1, 1), ("300", 2, 2), ("Eld", 4, 4))
            lay = panel_lay(600, "◆  SİLAHLAR  ◆", (("Demir Kılıç: 100 Eld · Saldırı 8", 38, (255, 255, 255)),
                                                    (yaz("S02", t, T3), 44, (255, 130, 120))), ALTIN, 230)
            pl = (lay, fade_in_out(t, C["S01"][0], K02_YAKIN, 0.15))
    im = ui(im, t, panel=pl)
    if ELD_DUS <= t < ELD_DUS + 1.8:
        im = yuzen_yazi(im, t, ELD_DUS, 540, 700, "-100 Eld", (255, 210, 90), 66, "185 → 85 Eld", 1.8)
    return im


# ---------------------------------------------------------------- kuşanma: Demir Kılıç
def kusan_P(t):
    P0 = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=0)
    P1 = K3.poz("kilic_bak")
    P = K3.karis(P0, P1, ease(ramp(t, KUSAN + 0.05, KUSAN + 0.6)))
    P["kilic"] = P1.get("kilic", 0)
    return P


def s_kusan(t, n):
    F = demirci_yakin_bg().copy()
    han.isik_parla(F, 1000, 1100, 500, han.ATES, 0.25 * (1 + 0.1 * math.sin(t * 8)))
    P = kusan_P(t)
    kayra_ciz(F, 430, 1520, 1.4, P, "kararli" if t > KUSAN + 0.8 else "sakin", "duz", (0.6, -0.25),
              goz_kirp(t, 5), ter=False, ters=True, tt=t, zemin=False, karanlik=0.08, isik=(210, 160, 130),
              nokta_isik=(1080, 1100, han.ATES, 0.4, 1200))
    if t > SALDIRI8 - 0.1:
        dizi.kilic_parilti(F, t, 430, 1520, 1.4, P, True, 1.0, (255, 240, 205))
    han.toz(F, t, 25, (255, 190, 120), (0, 300, 1080, 1500))
    im = post(F, n)
    im = kamera(im, 1.0 + 0.06 * ease(ramp(t, KUSAN, M["kabza"])), 520, 860)
    im = vflas(im, t, KUSAN, 0.5, 0.25, (255, 230, 180))
    im = vflas(im, t, SALDIRI8, 0.35, 0.3, (255, 220, 150))
    T1 = (("Yeni", 0, 0), ("silah", 1, 1), ("kuşanıldı.", 2, 2))
    T2 = (("Saldırı:", 3, 3), ("3", 4, 4), ("→", 4, 4), ("8", 5, 5))
    pl = panel("S04", t, 600, "◆  DEMİR KILIÇ  ◆", ((T1, 42, (255, 255, 255)), (T2, 50, (255, 210, 110))), ALTIN, 230,
               son=M["kabza"] - 0.05)
    im = ui(im, t, panel=pl)
    if t >= SALDIRI8:
        im = yuzen_yazi(im, t, SALDIRI8 + 0.1, 800, 900, "+5 SALDIRI", (255, 220, 120), 50, None, 1.4)
    return im


# ---------------------------------------------------------------- kabza: "K" mührü
def kabza_ciz(c, x, y, s, t):
    """Paslı kılıcın kabzası (çapraz): deri sargılı tutamak, paslı balçak, topuzda kazınmış 'K'."""
    c.save(); c.translate(x, y); c.rotate(-0.5)
    c.rectangle(110 * s, -26 * s, 700 * s, 52 * s); han.fill(c, (120, 96, 80), lw=2.4 * s)   # paslı namlu
    r = random.Random(2)
    for k in range(30):
        KG.elips(c, (130 + r.random() * 660) * s, (r.random() - 0.5) * 40 * s, (6 + r.random() * 14) * s, (4 + r.random() * 8) * s)
        c.set_source_rgba(0.55, 0.28, 0.12, 0.7); c.fill()
    c.rectangle(80 * s, -110 * s, 36 * s, 220 * s); han.fill(c, (110, 80, 56), lw=2.4 * s)  # balçak
    c.rectangle(-180 * s, -24 * s, 262 * s, 48 * s); han.fill(c, (90, 56, 34), lw=2.2 * s)  # tutamak
    for k in range(9):
        xx = (-170 + k * 28) * s
        c.move_to(xx, -24 * s); c.line_to(xx + 18 * s, 24 * s)
        c.set_source_rgba(0.2, 0.12, 0.06, 0.8); c.set_line_width(3 * s); c.stroke()
    KG.daire(c, -220 * s, 0, 52 * s); han.fill(c, (130, 104, 70), lw=2.6 * s)                  # topuz
    nab = 0.6 + 0.4 * math.sin(t * 4)
    c.save(); c.translate(-220 * s, 0); c.rotate(0.5)
    c.select_font_face("DejaVu Serif", 0, 1); c.set_font_size(62 * s)
    e = c.text_extents("K")
    c.move_to(-e.width / 2 - e.x_bearing, e.height / 2)
    c.text_path("K"); c.set_source_rgba(1, 0.7, 0.3, 0.35 * nab); c.set_line_width(8 * s); c.stroke_preserve()
    c.set_source_rgba(0.22, 0.12, 0.05, 1); c.fill()
    c.restore()
    c.restore()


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


def s_kabza(t, n):
    if t < KABZA_YAKIN:                                 # ara plan: kabza, "K"
        F = demirci_yakin_bg().copy()
        F[..., :3] *= 0.6
        cairo(F, lambda c: kabza_ciz(c, 560, 980, 1.1, t))
        han.isik_parla(F, 560 - 220 * 1.1 * math.cos(0.5), 980 + 220 * 1.1 * math.sin(0.5), 160, (255, 170, 90), 0.25)
        im = post(F, n)
        im = kamera(im, 1.0 + 0.12 * ease(ramp(t, M["kabza"], KABZA_YAKIN)), 400, 1080)
        im = vflas(im, t, M["kabza"], 0.4, 0.2, (255, 200, 150))
        return ui(im, t)
    if K04_YAKIN <= t < D03_YAKIN:                      # Kayra
        F = demirci_yakin_bg().copy()
        i = aktif(t, ["K04"])
        kayra_yakin(F, t, i, "korku" if t < wt("K04", 2) else "sok", (0.85, -0.05), isik=(210, 160, 130),
                    ni=(1080, 1100, han.ATES, 0.35, 1100))
        im = post(F, n)
        im = kamera(im, 1.02 + 0.04 * ramp(t, K04_YAKIN, D03_YAKIN), 480, 760)
        return ui(im, t)
    F = demirci_yakin_bg().copy()
    kar = t >= D03_YAKIN
    if kar:
        F[..., :3] *= 1 - 0.3 * ramp(t, D03_YAKIN, D03_YAKIN + 1.0)
    i = aktif(t, ["D02", "D03"])
    demirci_yakin(F, t, i, kar)
    im = post(F, n)
    z = 1.0 + (0.1 * ease(ramp(t, D03_YAKIN, M["pano"])) if kar else 0.03 * ramp(t, KABZA_YAKIN, K04_YAKIN))
    im = kamera(im, z, 560, 760)
    return ui(im, t)


# ---------------------------------------------------------------- görev panosu
PANO = (560, 760, 980, 1180)


@functools.lru_cache(None)
def pano_spr():
    F = carsi_spr().copy()

    def f(c):
        x0, y0, x1, y1 = PANO
        c.rectangle(x0 - 16, y0 - 16, x1 - x0 + 32, y1 - y0 + 32); han.fill(c, (90, 58, 34), lw=3)
        c.rectangle(x0, y0, x1 - x0, y1 - y0); han.fill(c, (150, 110, 70), lw=2)
        r = random.Random(6)
        for k, (px, py, pw, ph) in enumerate(((x0 + 20, y0 + 24, 120, 150), (x0 + 160, y0 + 200, 110, 170),
                                              (x0 + 300, y0 + 30, 100, 130), (x0 + 30, y0 + 230, 110, 160),
                                              (x0 + 300, y0 + 210, 100, 170))):
            c.save(); c.translate(px + pw / 2, py + ph / 2); c.rotate((r.random() - 0.5) * 0.12)
            c.rectangle(-pw / 2, -ph / 2, pw, ph); han.fill(c, (226, 214, 180), lw=1.6)
            for j in range(4):
                c.move_to(-pw / 2 + 12, -ph / 2 + 30 + j * 26); c.line_to(pw / 2 - 12 - r.random() * 30, -ph / 2 + 30 + j * 26)
                c.set_source_rgba(0.3, 0.2, 0.1, 0.6); c.set_line_width(3); c.stroke()
            KG.daire(c, 0, -ph / 2 + 8, 5); c.set_source_rgb(0.6, 0.15, 0.1); c.fill()
            c.restore()
        # büyük ilan: Değirmen mahzeni (orta)
        c.save(); c.translate(x0 + 215, y0 + 120)
        c.rectangle(-80, -95, 160, 190); han.fill(c, (240, 230, 196), lw=2)
        c.select_font_face("DejaVu Sans", 0, 1)
        for txt, yy, sz, col in (("DEĞİRMEN", -55, 22, (0.35, 0.15, 0.08)), ("MAHZENİ", -28, 22, (0.35, 0.15, 0.08)),
                                 ("Ödül:", 20, 20, (0.2, 0.15, 0.1)), ("60 Eld", 52, 30, (0.6, 0.1, 0.05))):
            c.set_font_size(sz); e = c.text_extents(txt)
            c.move_to(-e.width / 2 - e.x_bearing, yy); c.set_source_rgb(*col); c.show_text(txt)
        KG.daire(c, 0, -86, 6); c.set_source_rgb(0.6, 0.15, 0.1); c.fill()
        c.restore()
    cairo(F, f)
    return F


def s_pano(t, n):
    if K05_YAKIN <= t < S06_GENIS:
        F = yakin_bg(pano_spr(), 300, 560, 640, 7)
        i = aktif(t, ["K05"])
        P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-2)
        kayra_yakin(F, t, i, "kararli", (0.85, -0.1), P=P, ni=(900, 300, (255, 240, 210), 0.3, 1400))
        im = post(F, n)
        im = kamera(im, 1.0 + 0.04 * ramp(t, K05_YAKIN, S06_GENIS), 480, 780)
        return ui(im, t)
    F = pano_spr().copy()
    kalabalik(F, t + 3.0)
    vurgu = ramp(t, wt("S05", 2) - 0.1, wt("S05", 2) + 0.3)
    if vurgu > 0:
        han.isik_parla(F, PANO[0] + 215, PANO[1] + 120, 150, (255, 230, 150), 0.3 * vurgu * (0.8 + 0.2 * math.sin(t * 6)))
    tk = t - M["pano"]
    kx = lerp(160, 390, ease(ramp(t, M["pano"], M["pano"] + 1.2)))
    P = K3.yuru(tk / 1.05) if t < M["pano"] + 1.2 else K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-4, bas=-6)
    kayra_ciz(F, kx, 1330, 0.8, P, "sakin", "duz", (0.9, -0.25), goz_kirp(t, 3), ter=False, ters=True, tt=t,
              karanlik=0.04, isik=GUN_ISIK, nokta_isik=(900, 300, (255, 240, 210), 0.3, 1400))
    im = post(F, n)
    if t < K05_YAKIN:
        im = kamera(im, 1.03 + 0.12 * ease(ramp(t, M["pano"] + 1.2, K05_YAKIN)), 640, 980)
    else:
        im = kamera(im, 1.05, 560, 1050)
    im = vflas(im, t, M["pano"], 0.4, 0.2)
    pl = None
    if t < K05_YAKIN:
        T1 = (("Değirmen", 2, 2), ("mahzeni", 3, 3))
        T2 = (("Ödül:", 4, 4), ("60", 5, 5), ("Eld", 6, 6))
        pl = panel("S05", t, 600, "◆  GÖREV PANOSU  ◆", ((T1, 46, (255, 255, 255)), (T2, 44, (255, 215, 110))),
                   ALTIN, 230, son=K05_YAKIN)
    else:
        pl = ilerleme_panel(t, "S06", "◆  GÖREV: KOLYEYİ ONAR  ◆", "Kolyeyi onar:", 85, 500, "85/500 Eld", ALTIN,
                            y=600, ust_bas=44, bar_a=ramp(t, GOREV_BAR - 0.1, GOREV_BAR + 0.1))
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- değirmen mahzeni
@functools.lru_cache(None)
def degirmen_spr():
    def f(c):
        g = KG.cairo.LinearGradient(0, 0, 0, 900)
        g.add_color_stop_rgb(0, 0.5, 0.62, 0.78); g.add_color_stop_rgb(1, 0.82, 0.78, 0.7)
        c.rectangle(0, 0, 1080, 1920); c.set_source(g); c.fill()
        for bx in range(-60, 1100, 90):                                           # uzak ağaçlar
            KG.elips(c, bx, 860, 70, 120); c.set_source_rgba(0.3, 0.4, 0.32, 1); c.fill()
        c.move_to(120, 500); c.line_to(560, 300); c.line_to(1000, 500); c.close_path(); han.fill(c, (90, 54, 40), lw=3)
        c.rectangle(160, 500, 800, 760); han.fill(c, (150, 140, 128), lw=3)       # taş değirmen
        r = random.Random(3)
        for j, yy in enumerate(range(510, 1260, 56)):
            for xx in range(160 + (j % 2) * 40, 960, 80):
                c.rectangle(xx, yy, 78, 54); c.set_source_rgba(0.2, 0.18, 0.16, 0.35 + 0.1 * r.random())
                c.set_line_width(2); c.stroke()
        c.rectangle(330, 600, 100, 130); han.fill(c, (40, 36, 40), (70, 46, 30), 6)
        # mahzen kemeri (sağ alt): karanlık merdiven
        c.move_to(580, 1260); c.line_to(580, 1020); c.curve_to(580, 900, 860, 900, 860, 1020); c.line_to(860, 1260)
        c.close_path(); han.fill(c, (60, 56, 54), lw=4)
        c.move_to(605, 1260); c.line_to(605, 1030); c.curve_to(605, 935, 835, 935, 835, 1030); c.line_to(835, 1260)
        c.close_path()
        g2 = KG.cairo.LinearGradient(0, 940, 0, 1260)
        g2.add_color_stop_rgb(0, 0.02, 0.02, 0.03); g2.add_color_stop_rgb(1, 0.08, 0.07, 0.07)
        c.set_source(g2); c.fill()
        for k in range(4):                                                         # merdiven basamakları
            yy = 1250 - k * 40
            c.rectangle(615 + k * 10, yy - 6, 210 - k * 20, 8); c.set_source_rgba(0.25, 0.22, 0.2, 0.6 - 0.12 * k); c.fill()
        c.move_to(860, 1260); c.line_to(950, 1150); c.line_to(950, 960); c.line_to(860, 1020); c.close_path()
        han.fill(c, (92, 60, 36), lw=2.4)                                          # aralık kapı
        # zemin + dere
        c.rectangle(0, 1260, 1080, 660); c.set_source_rgb(0.4, 0.36, 0.3); c.fill()
        c.rectangle(0, 1180, 160, 200); c.set_source_rgb(0.3, 0.42, 0.5); c.fill()
    return KG.ciz(f)


def carh_ciz(c, t):
    """Değirmen çarkı (sol, döner)."""
    cx, cy, R = 150, 1120, 230
    a0 = t * 0.6
    c.arc(cx, cy, R, 0, 2 * math.pi); c.set_source_rgba(0.35, 0.22, 0.12, 1); c.set_line_width(18); c.stroke()
    c.arc(cx, cy, R * 0.55, 0, 2 * math.pi); c.set_line_width(10); c.stroke()
    for k in range(10):
        a = a0 + k * math.pi / 5
        c.move_to(cx, cy); c.line_to(cx + math.cos(a) * R, cy + math.sin(a) * R)
        c.set_source_rgba(0.4, 0.26, 0.14, 1); c.set_line_width(10); c.stroke()
        bx, by = cx + math.cos(a) * R, cy + math.sin(a) * R
        c.save(); c.translate(bx, by); c.rotate(a)
        c.rectangle(-10, -40, 50, 80); han.fill(c, (110, 72, 40), lw=2)
        c.restore()
    KG.daire(c, cx, cy, 26); han.fill(c, (60, 60, 64), lw=2)


@functools.lru_cache(None)
def mahzen_yakin_bg():
    F = degirmen_spr().copy()
    return yakin_bg(F, 380, 560, 700, 8, 0.8)


def s_mahzen(t, n):
    if K06_YAKIN <= t < CEK:
        F = mahzen_yakin_bg().copy()
        i = aktif(t, ["K06"])
        kayra_yakin(F, t, i, "korku", (0.85, 0.0), acik="fisilti", karanlik=0.12, isik=(180, 170, 170),
                    ni=(900, 300, (220, 230, 255), 0.25, 1400))
        im = post(F, n)
        im = kamera(im, 1.03 + 0.06 * ramp(t, K06_YAKIN, CEK), 480, 760)
        return ui(im, t)
    F = degirmen_spr().copy()
    cairo(F, lambda c: carh_ciz(c, t))
    kx = lerp(260, 430, ease(ramp(t, M["mahzen"], K06_YAKIN)))
    if t < K06_YAKIN:
        P = K3.yuru((t - M["mahzen"]) / 1.05)
    else:
        P = K3.karis(K3.poz("dinlen"), K3.poz("kilic_hazir"), ease(ramp(t, CEK, CEK + 0.35)))
        P["kilic"] = K3.poz("kilic_hazir").get("kilic", 0) if t >= CEK else None
    kayra_ciz(F, kx, 1340, 0.8, P, "sakin" if t < CEK else "kararli", "duz", (0.9, 0.05), goz_kirp(t, 6), ter=False,
              ters=True, tt=t, karanlik=0.08, isik=(190, 175, 165), nokta_isik=(900, 300, (230, 235, 255), 0.25, 1400))
    if t >= CEK + 0.3:                                    # karanlıkta iki göz
        a = ramp(t, CEK + 0.3, CEK + 0.8)
        ekle(F, dizi.gozler_spr(((700, 1090, 0.6, 1), (740, 1092, 0.6, 1))), 0, 0, 0.8 * a)
    im = post(F, n)
    if t < K06_YAKIN:
        im = kamera(im, 1.02 + 0.03 * ramp(t, M["mahzen"], K06_YAKIN), 560, 1050)
    else:
        u = ease(ramp(t, CEK, M["end"] - 0.2))
        im = kamera(im, lerp(1.05, 1.5, u), lerp(560, 690, u), lerp(1050, 1080, u))
    im = vflas(im, t, M["mahzen"], 0.4, 0.2)
    im = flas(im, ramp(t, M["end"] - 0.25, M["end"]), (0, 0, 0))
    return ui(im, t, 1 - ramp(t, M["end"] - 0.5, M["end"]))


# ---------------------------------------------------------------- soğuk açılış + bitiş
def s_soguk(t, n):
    return dizi.soguk_acilis(t, n, s_kusan, SALDIRI8 - 0.3, SALDIRI8 + 0.5, M["once"], "SALDIRI 3 → 8",
                             "DEMİR KILIÇ", renk=(255, 200, 90), cubuk=(3, 8, 10, "SALDIRI {}", ALTIN),
                             odak=(600, 900, 1.08), yazi_y=520, cubuk_y=1250, gecis="beyaz")


def s_bitis(t, n):
    return bitis_karti(t, n, M["end"], "Mezarlıkta onu ne bekliyor?", None)


dizi.SAHNE[:] = [
    (0.0, M["once"], s_soguk),
    (HOOK, M["demirci"], s_carsi),
    (M["demirci"], KUSAN, s_demirci),
    (KUSAN, M["kabza"], s_kusan),
    (M["kabza"], M["pano"], s_kabza),
    (M["pano"], M["mahzen"], s_pano),
    (M["mahzen"], M["end"], s_mahzen),
    (M["end"], TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
