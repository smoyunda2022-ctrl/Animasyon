"""Bölüm 10 "Ödül Avı" görüntü. Ortak motor: ../motor/dizi.py + ../motor/han.py; haydut: haydut.py, zaman: koreo.py

python3 sahne.py still <t> ...   -> kontrol/b10_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B10.mp4 (+ _1x)
python3 sahne.py kapak|fragman

Akış: soğuk açılış (PARİ, KARŞI SALDIRI) -> demirci: Kral Sıçan dişi 60 Eld -> pano: ARANIYOR Gölge Haydut 300 Eld ->
gece yolu, devrik kervan, dalda haydut -> yandan gerçekçi düello (3 çarpışma, kilit, yara, parry, 2 kesik, silahsız,
kritik) -> maske düşer: mezarı kazan adam -> görev tamam (505/500) -> ağaçların arasında Hata Avcısı (Senk %91).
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


# ================================================================ BÖLÜM 10
from koreo import (KLAS, BIND0, BIND1, YARA, K04_CU, K04_SON, KARSI, V1, V2, DISARM, KRIT, CARPISMA, KESIK, an)
import koreo
import b5
import atmos
import haydut
import kayra as K2
from dizi import kul, kan_sicrat, hata_avcisi

ATES = han.ATES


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


K2.kilic_ciz = celik_kilic


def kilic_w(c, p0, p1, s, kabza=110):
    """Dünya koordinatında kılıç (ölçekli: kalınlık s ile)."""
    c.save(); c.translate(*p0); c.scale(s, s)
    celik_kilic(c, (0, 0), ((p1[0] - p0[0]) / s, (p1[1] - p0[1]) / s), kabza)
    c.restore()
GECE_ISIK = (150, 162, 205)          # ay: soğuk ana ışık
S_DUELLO = 0.72                      # düello ölçeği
ZEMIN = 1500                         # yol: ayak çizgisi
ARABA = (930, 1335)                  # devrik kervan arabası (ateş)
NI_ATES = (ARABA[0], ARABA[1] - 80, ATES, 0.55, 1000)
DAL = (1080, 690)                    # haydudun dalı (sağ üst meşe)

S01_ALT = wt("S01", 4)               # "Altmış": 145 -> 205
PANO_T = M["pano"]
POSTER_CU = wt("S02", 2) - 0.2       # "Gölge": ilan yakın plan
PANO_GENIS = wt("S02", 4) + 0.75     # "Ödül" sonrası: geniş
K01_T = M["k01"]
YOL = M["yol"]
DAL_CU = C["H01"][0] - 0.3           # dalda haydut (alt açı, dev ay)
K03_CU = C["K03"][0] - 0.15
KILIC_CEK = wt("K03", 2)             # "Ödülüm": kılıcı çeker
INIS = C["K03"][0] + C["K03"][1] + 0.05
H02_CU = wt("H02", 1) - 0.25
DUELLO = M["duello"]
DUSUS = M["dusus"]
MASKE = M["maske"]
MASKE_IN = MASKE + 0.12              # maskeyi indirir
K06_CU = C["K06"][0] - 0.15
H04_CU = C["H04"][0] - 0.15
H04_SON = C["H04"][0] + C["H04"][1]
ODUL = M["odul"]
TAMAM = wt("S04", 1)                 # "tamamlandı": 205 -> 505
AVCI = M["avci"]
AVCI_GENIS = C["K07"][0] + C["K07"][1] + 0.2
SENK91 = wt("S05", 3)                # "bir"
END = M["end"]


# ---------------------------------------------------------------- HUD
def can_t(t):
    if t < YARA:
        return 60
    return int(round(lerp(60, 34, ease(ramp(t, YARA, YARA + 0.35)))))


def eld_t(t):
    if t < S01_ALT:
        return 145
    if t < TAMAM:
        return 205
    return 505


def durum_t(t):
    return ("SENK %92",) if t < SENK91 else ("SENK %91",)


S_GUN = 8 * 3600 + 6 * 60            # 08:06 demirci
S_GECE = 23 * 3600 + 14 * 60         # 23:14 kuzey yolu


def saat_t(t):
    return S_GUN + max(0.0, t - HOOK) if t < YOL else S_GECE + (t - YOL)


HAYDUT_VUR = [(V1, 12), (V2, 12), (KRIT, 16)]


def haydut_can(t):
    can, son, kayip = 40, None, 0
    for v, h in HAYDUT_VUR:
        if t >= v:
            can, son, kayip = can - h, v, h
    return can, son, kayip


def boss_t(t):
    if not DUELLO - 0.4 <= t < DUSUS + 0.8:
        return None
    can, son, kayip = haydut_can(t)
    a = ramp(t, DUELLO - 0.4, DUELLO) * (1 - ramp(t, DUSUS + 0.2, DUSUS + 0.8))
    return ("GÖLGE HAYDUT", 5, can, 40, son, kayip, a)


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=3, can=(60, 60), sayac_ad="SAAT", can_t=can_t, eld_t=eld_t,
                 durum_t=durum_t, saat_t=saat_t, enerji_t=lambda t: 50, enerji_max=50,
                 seviye_t=lambda t: 3, canmax_t=lambda t: 60, boss_t=boss_t,
                 sinema=[(HOOK, END)], rozet=(0.0, HOOK + 3.0),
                 tanitim=dict(kapak_t=KLAS[0] + 0.02, alt_baslik="ÖDÜL AVI",
                              kanca=("Ödül: 300 Eld.", "Av kim?"),
                              fragman=[(0.0, M["once"], "serbest"),
                                       (wt("S02", 2) - 0.15, C["S02"][0] + C["S02"][1] + 0.05, "serbest"),
                                       (DUELLO - 0.1, YARA + 0.3, "serbest"),
                                       (M["karsi"] - 0.05, C["S03"][0] + C["S03"][1] + 0.05, "serbest"),
                                       (C["H03"][0] - 0.1, C["H03"][0] + C["H03"][1] + 0.1, "serbest")],
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- ortak çizim yardımcıları
def kisi(F, t, x, y, s, P, ifade="sakin", agiz="duz", bak=(0.9, 0.0), kapali=False, ters=True, hay=None,
         karanlik=0.12, ni=NI_ATES, zemin=None, isik=GECE_ISIK, parilti=True, nefes=None):
    """Kayra (hay=None) ya da haydut (hay=maske 0..1). Haydut sola bakar (ters=False)."""
    if hay is None:
        kayra_ciz(F, x, y, s, P, ifade, agiz, bak, kapali, ter=False, ters=ters, tt=t, karanlik=karanlik,
                  isik=isik, nokta_isik=ni, zemin=zemin, parilti=parilti, nefes=nefes)
    else:
        with haydut.giy(hay):
            kayra_ciz(F, x, y, s + 0.001, P, ifade, agiz, bak, kapali, ter=False, ters=ters, tt=t + 7.3,
                      karanlik=karanlik + 0.06, isik=isik, nokta_isik=ni, zemin=zemin, parilti=parilti, nefes=nefes)


def bas_ile(P, hedef, s, ters=True):
    """Başı hedef noktaya getiren köken (x, y)."""
    bx, by = K3.nokta(0, 0, s, P, "bas", ters)
    return hedef[0] - bx, hedef[1] - by


def vinyet(F, guc=0.55, cx=540, cy=900):
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt(((xx - cx) / 640.0) ** 2 + ((yy - cy) / 1000.0) ** 2)
    F[..., :3] *= (1 - guc * np.clip(d - 0.35, 0, 1.0))[..., None]


def gece_grade(F, k=0.12):
    """Gölgeleri maviye, ışıkları sıcağa (sinematik gece)."""
    rgb = F[..., :3]
    lum = rgb.mean(2, keepdims=True)
    F[..., :3] = rgb + k * (1 - np.clip(lum * 2.2, 0, 1)) * (np.array([-0.04, 0.0, 0.07], np.float32))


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


def _kes(p1, p2, q1, q2):
    """İki doğru parçasının kesişimi; yoksa en yakın noktaların ortası."""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p1, p2, q1, q2
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) > 1e-6:
        ua = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        ub = ((x1 - x3) * (y1 - y2) - (y1 - y3) * (x1 - x2)) / den
        if 0 <= ua <= 1 and 0 <= -ub <= 1 or (0 <= ua <= 1 and 0 <= ub <= 1):
            pass
    best = None
    for k in range(41):
        f = k / 40
        a = (x1 + (x2 - x1) * f, y1 + (y2 - y1) * f)
        for m in range(41):
            g = m / 40
            b = (x3 + (x4 - x3) * g, y3 + (y4 - y3) * g)
            dd = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
            if best is None or dd < best[0]:
                best = (dd, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    return best[1], math.sqrt(best[0])


# ---------------------------------------------------------------- düello koreografisi (animasyon zamanı)
P_HZ = K3.poz("kilic_hazir")
P_UST = K3.poz("kilic_hazir", f_omuz=120, f_dirsek=90, kilic=-110, b_omuz=90, b_dirsek=100, govde=-2, dy=34)
P_YAN = K3.poz("kilic_hazir", f_omuz=50, f_dirsek=110, kilic=10)
P_KAL = K3.poz("kilic_kaldir")
P_VUR = K3.poz("kilic")
P_ITME = K3.poz("kilic", f_omuz=70, f_dirsek=10, kilic=0)
P_CEK = K3.poz("kilic_hazir", govde=-8, f_omuz=-30, f_dirsek=70, kilic=70, b_omuz=-10, b_dirsek=80)
P_YANKES = K3.poz("kilic", govde=10, f_omuz=80, f_dirsek=10, kilic=-8, dy=36)
P_GERI = K3.poz("kilic_hazir", f_omuz=10, f_dirsek=96, kilic=86, govde=-4)
P_SAV_K = K3.poz("savrul", kilic=70, el_f="yumruk", iki_el=0)
P_DIZ = K3.poz("diz_kilic", iki_el=0)
P_BAK = K3.poz("kilic_bak")
P_SOK = K3.poz("sok")
P_SAV = K3.poz("savrul")
P_OTUR = dict(K3.poz("dur"), govde=-26, boyun=12, bas=10, f_omuz=-44, f_dirsek=16, b_omuz=-56, b_dirsek=8,
              f_kalca=84, f_diz=12, b_kalca=70, b_diz=46, b_ayak=10, dy=430, el_f="acik_yukari", el_b="acik_yukari")


def _orta(a, b, f):
    return K3.karis(a, b, f)


A = an


def _uc(x, P, ters, f):
    """Bıçak üzerinde kabzadan f oranındaki nokta (dünya)."""
    Y = ZEMIN - 514 * S_DUELLO
    h = K3.nokta(x, Y, S_DUELLO, P, "kilic_kabza", ters)
    u = K3.nokta(x, Y, S_DUELLO, P, "kilic_uc", ters)
    return h[0] + (u[0] - h[0]) * f, h[1] + (u[1] - h[1]) * f


def _govde_n(x, P, ters):
    Y = ZEMIN - 514 * S_DUELLO
    bx, by = K3.nokta(x, Y, S_DUELLO, P, "bas", ters)
    return bx + (25 if ters else -25) * 0, by + 190 * S_DUELLO


def coz(Pa, Pb, ters, x0, hedef, fa=0.68, f_aralik=(0.15, 1.0), dx=90, xdef=None):
    """Saldıranın pozu karis(Pa, Pb, f) (+ omuz düzeltmesi) ve konumu x: bıçağın (fa ± 0.2) noktası hedefe değsin.
    Gövdeler iç içe girmez (|x - xdef| >= 250), kadrajda kalır (170..920). -> (P, x, mesafe)."""
    best = None
    for k in range(int(f_aralik[0] * 25), int(f_aralik[1] * 25) + 1):
        f = k / 25
        for do in (-30, -15, 0, 15, 30):
            P = K3.karis(Pa, Pb, f)
            P["f_omuz"] += do
            P["b_omuz"] += do
            for x in range(int(x0 - dx), int(x0 + dx) + 1, 6):
                if (xdef is not None and abs(x - xdef) < 250) or not 170 <= x <= 920:
                    continue
                for fb in (fa - 0.15, fa, fa + 0.15):
                    px, py = _uc(x, P, ters, min(0.95, fb))
                    d = math.hypot(px - hedef[0], py - hedef[1]) + abs(x - x0) * 0.08 + abs(fb - fa) * 30 + abs(do) * 0.3
                    if best is None or d < best[0]:
                        best = (d, P, x)
    return best[1], best[2], best[0]


KB, HB = 330, 770          # düello duruş yerleri


@functools.lru_cache(None)
def _cozumler():
    r = {}
    r[0] = coz(P_KAL, P_VUR, False, HB - 40, _uc(KB, P_UST, True, 0.45), xdef=KB)           # üst blok
    r[1] = coz(P_KAL, P_VUR, False, HB - 50, _uc(KB + 10, P_YAN, True, 0.55), xdef=KB + 10)  # dik blok
    r[2] = coz(P_KAL, P_VUR, True, KB + 50, _uc(HB - 20, P_UST, False, 0.45), xdef=HB - 20)  # Kayra saldırır
    r["yara"] = coz(P_KAL, P_VUR, False, HB - 70, _govde_n(KB, P_HZ, True), fa=0.85, xdef=KB)
    r["karsi"] = coz(P_KAL, P_VUR, False, HB - 80, _uc(KB, P_UST, True, 0.45), xdef=KB)
    HV1 = K3.karis(P_HZ, P_SAV, 0.4)
    r["v1"] = coz(P_KAL, P_VUR, True, KB + 60, _govde_n(HB - 60, HV1, False), fa=0.8, xdef=HB - 60)
    HV2 = dict(P_SAV, kilic=50, el_f="yumruk")
    r["v2"] = coz(P_VUR, P_KAL, True, KB + 80, _govde_n(HB - 30, HV2, False), fa=0.8, f_aralik=(0.1, 0.9),
                  xdef=HB - 30)
    HD = K3.karis(P_KAL, P_VUR, 0.32)
    r["dis"] = coz(P_KAL, P_VUR, True, KB + 90, _uc(HB - 30, HD, False, 0.55), xdef=HB - 30)
    r["krit"] = coz(P_GERI, P_ITME, True, KB + 110, _govde_n(HB - 20, dict(P_SOK, kilic=None), False), fa=0.8,
                    f_aralik=(0.8, 1.0), xdef=HB - 20)
    return r


def _kayra_keys():
    R = _cozumler()
    P2, x2, _ = R[2]; Pv1, xv1, _ = R["v1"]; Pv2, xv2, _ = R["v2"]; Pd, xd, _ = R["dis"]; Pk, xk, _ = R["krit"]
    k = [(A(DUELLO), KB, P_HZ), (A(KLAS[0]) - 0.26, KB, P_HZ), (A(KLAS[0]) - 0.04, KB, P_UST),
         (A(KLAS[0]) + 0.2, KB - 10, P_UST),
         (A(KLAS[1]) - 0.22, KB - 4, P_HZ), (A(KLAS[1]) - 0.03, KB + 10, P_YAN), (A(KLAS[1]) + 0.18, KB + 4, P_YAN),
         (A(KLAS[2]) - 0.3, x2 - 40, P_KAL), (A(KLAS[2]), x2, P2), (A(KLAS[2]) + 0.18, x2 - 4, K3.karis(P_KAL, P2, 0.8)),
         (A(BIND0), x2, P_HZ), (A(BIND1), x2, P_HZ), (A(BIND1) + 0.18, KB + 10, _orta(P_HZ, P_SAV_K, 0.3)),
         (A(YARA) - 0.06, KB, P_HZ), (A(YARA) + 0.06, KB - 12, P_SAV_K), (A(YARA) + 0.4, KB - 34, P_DIZ),
         (A(K04_SON), KB - 34, P_DIZ), (A(K04_SON) + 0.32, KB - 6, P_HZ),
         (A(KARSI) - 0.16, KB, P_HZ), (A(KARSI) - 0.02, KB, P_UST), (A(KARSI) + 0.1, KB - 4, P_UST),
         (A(V1) - 0.26, xv1 - 50, P_KAL), (A(V1), xv1, Pv1), (A(V1) + 0.14, xv1 + 6, P_VUR),
         (A(V2) - 0.14, xv2 - 12, P_VUR), (A(V2), xv2, Pv2), (A(V2) + 0.14, xv2 + 4, P_KAL),
         (A(DISARM), xd, Pd), (A(DISARM) + 0.2, xd + 4, P_HZ),
         (A(KRIT) - 0.18, xk - 50, P_GERI), (A(KRIT), xk, Pk), (A(KRIT) + 0.35, xk - 4, P_ITME),
         (A(KRIT) + 0.9, xk - 20, P_HZ), (A(DUSUS), xk - 24, P_BAK), (A(DUSUS) + 9, xk - 24, P_BAK)]
    return k


def _haydut_keys():
    R = _cozumler()
    P0, x0, _ = R[0]; P1, x1, _ = R[1]; Py, xy, _ = R["yara"]; Pk, xk, _ = R["karsi"]
    k = [(A(DUELLO), HB + 40, P_HZ), (A(KLAS[0]) - 0.32, x0 + 50, P_KAL), (A(KLAS[0]), x0, P0),
         (A(KLAS[0]) + 0.16, x0 + 8, K3.karis(P_KAL, P0, 0.8)),
         (A(KLAS[1]) - 0.26, x1 + 30, P_KAL), (A(KLAS[1]), x1, P1), (A(KLAS[1]) + 0.14, x1 + 8, K3.karis(P_KAL, P1, 0.85)),
         (A(KLAS[2]) - 0.16, HB - 20, P_HZ), (A(KLAS[2]) - 0.02, HB - 20, P_UST), (A(KLAS[2]) + 0.18, HB - 26, P_UST),
         (A(BIND0), HB - 40, P_HZ), (A(BIND1), HB - 40, P_HZ), (A(BIND1) + 0.16, HB - 80, dict(P_HZ, govde=22)),
         (A(YARA) - 0.24, xy + 40, P_KAL), (A(YARA), xy, Py), (A(YARA) + 0.3, xy + 10, P_VUR),
         (A(K04_SON), HB - 20, P_HZ), (A(K04_SON) + 0.2, HB - 20, P_HZ), (A(KARSI) - 0.32, xk + 60, P_KAL),
         (A(KARSI), xk, Pk), (A(KARSI) + 0.22, xk + 36, dict(P_SAV, kilic=60, el_f="yumruk")),
         (A(V1) - 0.05, HB - 60, K3.karis(P_HZ, P_SAV, 0.4)), (A(V1) + 0.18, HB - 40, dict(P_SAV, kilic=50, el_f="yumruk")),
         (A(V2), HB - 30, dict(P_SAV, kilic=50, el_f="yumruk")), (A(V2) + 0.2, HB - 24, _orta(P_HZ, P_SAV, 0.3)),
         (A(DISARM) - 0.24, HB - 26, P_KAL), (A(DISARM), HB - 30, K3.karis(P_KAL, P_VUR, 0.32)),
         (A(DISARM) + 0.22, HB - 20, dict(P_SOK, kilic=None)), (A(KRIT) - 0.02, HB - 20, dict(P_SOK, kilic=None)),
         (A(KRIT) + 0.16, HB + 10, dict(P_SAV, kilic=None)), (A(KRIT) + 0.75, HB + 50, P_OTUR),
         (A(DUSUS) + 9, HB + 50, P_OTUR)]
    return k


KAYRA_K = _kayra_keys()
HAYDUT_K = _haydut_keys()


def _ara(keys, a):
    if a <= keys[0][0]:
        return keys[0][1], dict(keys[0][2])
    for (t0, x0, p0), (t1, x1, p1) in zip(keys, keys[1:]):
        if t0 <= a < t1:
            f = ease((a - t0) / max(1e-6, t1 - t0))
            P = K3.karis(p0, p1, f)
            if p0.get("kilic") is None or p1.get("kilic") is None:
                P["kilic"] = p1.get("kilic") if f >= 0.5 else p0.get("kilic")
                if P["kilic"] is None:
                    P["iki_el"] = 0
            return lerp(x0, x1, f), P
    return keys[-1][1], dict(keys[-1][2])


def duello_durum(t):
    """-> (kx, KP, hx, HP) gerçek zamanda."""
    a = A(t)
    kx, KP = _ara(KAYRA_K, a)
    hx, HP = _ara(HAYDUT_K, a)
    KP["kilic_kan"] = 0.0 if t < V1 else min(1.0, 0.5 + 0.25 * sum(t >= v for v in (V1, V2, KRIT)))
    HP["kilic_kan"] = 0.0 if t < YARA else 0.7
    if t >= YARA:
        KP["yaralar"] = ("yanak",)
    return kx, KP, hx, HP


def oy(P, s=S_DUELLO):
    return ZEMIN - 514 * s


def bicaklar(t):
    kx, KP, hx, HP = duello_durum(t)
    Y = oy(KP)
    kb = (K3.nokta(kx, Y, S_DUELLO, KP, "kilic_kabza", True), K3.nokta(kx, Y, S_DUELLO, KP, "kilic_uc", True))
    hb = None
    if HP.get("kilic") is not None:
        hb = (K3.nokta(hx, Y, S_DUELLO, HP, "kilic_kabza", False), K3.nokta(hx, Y, S_DUELLO, HP, "kilic_uc", False))
    return kb, hb


@functools.lru_cache(None)
def temas(tc):
    """Çarpışma anında bıçakların değdiği nokta."""
    kb, hb = bicaklar(tc + 0.01)
    if hb is None:
        return kb[1], 0.0
    return _kes(kb[0], kb[1], hb[0], hb[1])


def iz(F, t, ters, sec, renk=(220, 232, 255)):
    """Kılıç izi: son 0.1 sn'deki bıçak konumları arasında solan yay (hız yüksekse)."""
    pts = []
    for k in range(7):
        tt = t - k * 0.018
        kb, hb = bicaklar(tt)
        b = kb if sec == "k" else hb
        if b is None:
            return
        pts.append(b)
    hiz = math.hypot(pts[0][1][0] - pts[-1][1][0], pts[0][1][1] - pts[-1][1][1])
    if hiz < 90:
        return
    g = min(1.0, (hiz - 90) / 260)

    def f(c):
        for k in range(len(pts) - 1):
            (a0, a1), (b0, b1) = pts[k], pts[k + 1]
            m0 = (a0[0] + (a1[0] - a0[0]) * 0.35, a0[1] + (a1[1] - a0[1]) * 0.35)
            m1 = (b0[0] + (b1[0] - b0[0]) * 0.35, b0[1] + (b1[1] - b0[1]) * 0.35)
            c.move_to(*m0); c.line_to(*a1); c.line_to(*b1); c.line_to(*m1); c.close_path()
            c.set_source_rgba(renk[0] / 255, renk[1] / 255, renk[2] / 255, 0.34 * g * (1 - k / 6))
            c.fill()
    cairo(F, f)


# ---------------------------------------------------------------- orman yolu (gece)
def araba_ciz(c, t):
    x, y = ARABA
    # devrik kasa: yan yatmış, kırık tahtalar
    c.save(); c.translate(x, y); c.rotate(-0.32)
    c.rectangle(-210, -150, 300, 150); han.fill(c, (78, 54, 36), lw=3)
    for k in range(5):
        c.move_to(-210, -150 + k * 30); c.line_to(90, -150 + k * 30)
        c.set_source_rgba(0.12, 0.07, 0.04, 0.9); c.set_line_width(2.4); c.stroke()
    c.move_to(-60, -150); c.line_to(-40, -196); c.line_to(-14, -150)      # kırık tahta ucu
    han.fill(c, (90, 62, 40), lw=2)
    c.restore()
    # havadaki tekerlek: yavaşça döner (gıcırtı)
    wx, wy, r = x - 150, y - 210, 74
    KG.daire(c, wx, wy, r); c.set_source_rgba(0.2, 0.13, 0.08, 1); c.set_line_width(14); c.stroke()
    KG.daire(c, wx, wy, r); c.set_source_rgba(0.05, 0.03, 0.02, 1); c.set_line_width(2); c.stroke()
    # yerdeki kırık tekerlek + sandıklar + çuval
    c.save(); c.translate(x - 330, y + 20); c.scale(1, 0.32)
    KG.daire(c, 0, 0, 70); c.set_source_rgba(0.18, 0.12, 0.07, 1); c.set_line_width(13); c.stroke()
    c.restore()
    for (bx, by, bw, bh, rot) in ((x - 470, y + 40, 90, 70, 0.1), (x - 400, y + 50, 70, 56, -0.2), (x + 40, y + 30, 80, 64, 0.05)):
        c.save(); c.translate(bx, by); c.rotate(rot)
        c.rectangle(-bw / 2, -bh, bw, bh); han.fill(c, (104, 74, 46), lw=2.2)
        c.move_to(-bw / 2, -bh); c.line_to(bw / 2, 0); c.set_source_rgba(0.2, 0.12, 0.06, 0.8); c.set_line_width(3); c.stroke()
        c.restore()
    c.move_to(x - 560, y + 50); c.curve_to(x - 580, y - 10, x - 500, y - 20, x - 490, y + 50); c.close_path()
    han.fill(c, (126, 112, 86), lw=2)
    for k in range(6):                                              # dökülmüş elmalar
        KG.daire(c, x - 540 + k * 22, y + 56 + (k % 2) * 6, 8); c.set_source_rgb(0.45, 0.1, 0.08); c.fill()


@functools.lru_cache(None)
def yol_spr():
    F = b5.yan_akis(0.0, 400, 1.0)

    def f(c):
        r = random.Random(10)
        # yol yüzeyi: toprak, iki tekerlek izi, taşlar, su birikintisi
        c.rectangle(0, 1320, W, H - 1320)
        g = KG.cairo.LinearGradient(0, 1320, 0, H)
        g.add_color_stop_rgb(0, 0.13, 0.13, 0.16)
        g.add_color_stop_rgb(0.3, 0.17, 0.16, 0.18)
        g.add_color_stop_rgb(1, 0.06, 0.06, 0.08)
        c.set_source(g); c.fill()
        for yy, a in ((1420, 0.35), (1560, 0.4)):
            c.move_to(0, yy)
            for xx in range(0, W + 60, 60):
                c.line_to(xx, yy + 6 * math.sin(xx * 0.013 + yy))
            c.line_to(W, yy + 34); c.line_to(0, yy + 34); c.close_path()
            c.set_source_rgba(0.04, 0.04, 0.06, a); c.fill()
            c.move_to(0, yy - 2); c.line_to(W, yy - 2)
            c.set_source_rgba(0.45, 0.5, 0.62, 0.12); c.set_line_width(2); c.stroke()
        for _ in range(260):                                        # çakıl + toprak dokusu
            x, y = r.uniform(0, W), r.uniform(1330, H)
            rr = r.uniform(1.5, 5) * (0.6 + (y - 1320) / 800)
            KG.elips(c, x, y, rr * 1.4, rr)
            v = r.uniform(0.05, 0.3)
            c.set_source_rgba(v, v, v * 1.1, 0.8); c.fill()
            KG.elips(c, x - rr * 0.3, y - rr * 0.4, rr * 0.6, rr * 0.3)
            c.set_source_rgba(0.6, 0.65, 0.8, 0.25); c.fill()
        KG.elips(c, 220, 1640, 170, 26)                              # su birikintisi: ayı yansıtır
        c.set_source_rgba(0.16, 0.2, 0.3, 1); c.fill()
        KG.elips(c, 240, 1636, 60, 7); c.set_source_rgba(0.75, 0.8, 0.95, 0.5); c.fill()
        # yol kenarı: otlar
        for _ in range(140):
            x = r.uniform(-20, W + 20); y = r.uniform(1316, 1340)
            c.move_to(x, y); c.line_to(x + r.uniform(-8, 8), y - r.uniform(12, 40))
            c.set_source_rgba(0.05, 0.06, 0.08, 1); c.set_line_width(3); c.stroke()
        # sol ön plan gövde (kadraj)
        c.move_to(-40, 0); c.line_to(70, 0); c.curve_to(60, 600, 90, 1200, 120, 1700); c.line_to(-40, 1700)
        c.close_path(); c.set_source_rgb(0.03, 0.03, 0.04); c.fill()
        c.move_to(60, 200); c.curve_to(50, 700, 74, 1200, 100, 1650)
        c.set_source_rgba(0.5, 0.58, 0.75, 0.25); c.set_line_width(4); c.stroke()
        # sağ meşe + dal (haydudun pususu)
        c.move_to(1000, 0); c.curve_to(980, 500, 990, 1000, 960, 1340); c.line_to(1090, 1340); c.line_to(1090, 0)
        c.close_path(); c.set_source_rgb(0.04, 0.04, 0.05); c.fill()
        c.move_to(1000, 640); c.curve_to(860, 660, 760, 640, 640, 700); c.curve_to(760, 676, 880, 700, 1000, 700)
        c.close_path(); c.set_source_rgb(0.04, 0.04, 0.05); c.fill()
        for k in range(10):                                         # yapraklar (dal ucu)
            x = 640 + k * 34 + r.uniform(-10, 10); y = 690 + r.uniform(-50, 30)
            KG.elips(c, x, y, r.uniform(14, 30), r.uniform(8, 16)); c.set_source_rgb(0.03, 0.04, 0.05); c.fill()
        c.move_to(996, 300); c.curve_to(985, 600, 990, 900, 966, 1300)
        c.set_source_rgba(0.55, 0.62, 0.8, 0.3); c.set_line_width(5); c.stroke()
        araba_ciz(c, 0.0)
    cairo(F, f)
    return F


def yol_ortam(F, t, ates=1.0, sis=True):
    """Canlı katman: ateş, ışığı, duman, sis, kor, ay huzmesi."""
    x, y = ARABA
    cairo(F, lambda c: araba_tekerlek(c, t))
    han.ates(F, t, x - 60, y - 70, 170, 190 * ates, ates)
    han.ates(F, t + 1.3, x + 50, y - 20, 110, 120 * ates, 0.8 * ates)
    flk = 1 + 0.12 * math.sin(t * 11) + 0.07 * math.sin(t * 23 + 1)
    han.isik_parla(F, x - 40, y - 120, 460, ATES, 0.42 * ates * flk)
    han.isik_parla(F, x - 40, y + 140, 640, (255, 120, 60), 0.10 * ates * flk)
    atmos.huzme(F, t, 640, 300, (150, 170, 220), 0.10)
    if sis:
        atmos.sis(F, t, 1240, 1560, (90, 100, 130), 0.16, 14, 4, 110)
    kul(F, t, 5, 30, (255, 150, 80), 40)


def araba_tekerlek(c, t):
    x, y = ARABA
    wx, wy, r = x - 150, y - 210, 74
    for k in range(8):
        a = t * 0.35 + k * math.pi / 4
        c.move_to(wx, wy); c.line_to(wx + math.cos(a) * r, wy + math.sin(a) * r)
        c.set_source_rgba(0.24, 0.16, 0.1, 1); c.set_line_width(7); c.stroke()
    KG.daire(c, wx, wy, 14); han.fill(c, (60, 60, 64), lw=2)


@functools.lru_cache(None)
def _on_plan_spr():
    def f(c):
        r = random.Random(4)
        for k in range(26):
            x = r.uniform(-40, W + 40); y = H + 20
            h = r.uniform(120, 300); sw_ = r.uniform(-8, 8)
            c.move_to(x - 16, y); c.curve_to(x - 10, y - h * 0.5, x + sw_, y - h * 0.8, x + sw_ * 1.5 + r.uniform(-30, 30), y - h)
            c.curve_to(x + 6, y - h * 0.6, x + 14, y - h * 0.3, x + 16, y); c.close_path()
            c.set_source_rgba(0.01, 0.015, 0.02, 1); c.fill()
    G = np.zeros((H, W, 4), np.float32)
    cairo(G, f)
    return ndimage.gaussian_filter(G[1500:], (5, 5, 0))


def on_plan(F, t):
    """Ön plan: koyu eğrelti/ot (alan derinliği için bulanık), hafif rüzgârda sallanır."""
    G = np.roll(_on_plan_spr(), int(round(6 * math.sin(t * 1.3))), axis=1)
    F[1500:, :, :3] = F[1500:, :, :3] * (1 - G[..., 3:4]) + G[..., :3]


def bitir_gece(F, n, t, vin=0.5, cx=540, cy=980):
    gece_grade(F)
    vinyet(F, vin, cx, cy)
    return post(F, n)


def yol_yakin_bg(t, x0=420, y0=760, w=560, sigma=9):
    F = yol_spr().copy()
    yol_ortam(F, t, sis=False)
    return yakin_bg(F, x0, y0, w, sigma)


# ---------------------------------------------------------------- 1) demirci: diş satılır (gün)
TEZ_Y = 1105
HX, HFEET, HS = 820, 1475, 1.0
KX_T, KY_T, KS_T = 330, 1210, 0.9


def dis_ciz(c, x, y, s, a=0.0):
    """Kral Sıçan'ın dişi: kavisli fildişi kesici diş."""
    c.save(); c.translate(x, y); c.rotate(a); c.scale(s, s)
    c.move_to(-10, -40); c.curve_to(14, -40, 26, -10, 22, 30); c.curve_to(18, 44, 4, 52, -2, 40)
    c.curve_to(6, 10, 0, -10, -14, -22); c.close_path()
    han.fill(c, (236, 224, 190), lw=2)
    c.move_to(-6, -34); c.curve_to(10, -30, 16, -6, 14, 28)
    c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(2); c.stroke()
    c.move_to(-12, -38); c.line_to(-4, -40); c.set_source_rgba(0.5, 0.1, 0.08, 0.8); c.set_line_width(4); c.stroke()
    c.restore()


ATIS0, ATIS1 = HOOK + 0.35, HOOK + 0.85     # diş Kayra'nın elinden tezgâha
DIS_YER = (640, TEZ_Y - 8)


def dis_konum(t):
    if t < ATIS0:
        return None
    f = ramp(t, ATIS0, ATIS1)
    x0, y0 = 470, 1010
    x = lerp(x0, DIS_YER[0], f)
    y = lerp(y0, DIS_YER[1], f) - 160 * math.sin(math.pi * f)
    a = 6 * f if f < 1 else 6 + 0.15 * math.sin((t - ATIS1) * 30) * math.exp(-(t - ATIS1) * 8)
    return x, y, a


def demirci_P2(t):
    ag = 0.0
    P = han._poz(ayakta=True, kalca_y=0, egim=6 + 2 * math.sin(t * 1.1), bas=6 + 3 * math.sin(t * 1.7),
                 goz=0.0 if (t * 0.31 % 1.0) < 0.05 else 1.0, agiz=ag)
    al = ease(ramp(t, ATIS1 + 0.25, ATIS1 + 0.7))          # dişi alır, bakar
    ver = ease(ramp(t, S01_ALT - 0.45, S01_ALT - 0.05))    # sikkeleri iter
    h0 = _loc(DIS_YER[0] + 120, TEZ_Y - 130)
    h1 = _loc(DIS_YER[0] + 10, TEZ_Y - 20)
    h2 = _loc(DIS_YER[0] + 60, TEZ_Y - 220)
    h3 = _loc(560, TEZ_Y - 30)
    if t < S01_ALT - 0.45:
        h = (lerp(h0[0], h1[0], al), lerp(h0[1], h1[1], al))
        k = ease(ramp(t, ATIS1 + 0.7, ATIS1 + 1.1))
        h = (lerp(h[0], h2[0], k), lerp(h[1], h2[1], k))
    else:
        h = (lerp(h2[0], h3[0], ver), lerp(h2[1], h3[1], ver))
    P["yakin"] = h
    P["uzak"] = _loc(DIS_YER[0] + 150, TEZ_Y - 70)
    return P


def _loc(wx, wy, x=HX, y=HFEET, s=HS, yon=-1):
    return ((wx - x) / (s * yon), (wy - y) / s + 300)


def s_tezgah(t, n):
    F = demirci_spr().copy()
    ocak(F, t)
    # demirci: tezgâhın arkasında
    P = demirci_P2(t)
    el_d = [None]

    def dem(c):
        han.kisi_arka(c, HX, HFEET, HS, -1, "demirci", P, 0.0, 0.8, t)
        el_d[0] = han.kisi_on(c, HX, HFEET, HS, -1, "demirci", P, 0.0, 0.8, t)
    cairo(F, dem)
    cairo(F, lambda c: tezgah_ciz(c, 520))
    # diş: uçuş -> tezgâh -> demircinin elinde
    dk = dis_konum(t)
    if dk:
        x, y, a = dk
        if t >= ATIS1 + 0.55 and t < S01_ALT - 0.45:
            x, y = el_d[0][0] - 10, el_d[0][1] - 30
            a = -0.4
        elif t >= S01_ALT - 0.45:
            x, y, a = None, None, None
        if x is not None:
            cairo(F, lambda c: dis_ciz(c, x, y, 1.1, a))
    # sikkeler tezgâhta Kayra'ya kayar
    if t >= S01_ALT - 0.2:
        f = ease(ramp(t, S01_ALT - 0.2, S01_ALT + 0.4))
        cairo(F, lambda c: sikke_yigin(c, lerp(600, 540, f), TEZ_Y - 4, 16, 4))
    # Kayra: dişi fırlatır
    Pk = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-2)
    at = ease(ramp(t, ATIS0 - 0.3, ATIS0)) * (1 - ease(ramp(t, ATIS1, ATIS1 + 0.5)))
    if at > 0:
        h0 = el(KX_T, KY_T, KS_T, Pk)
        Pk = kol_ik(Pk, KX_T, KY_T, KS_T, (lerp(h0[0], 480, at), lerp(h0[1], 1000, at)))
    i = aktif(t, ["S01"])
    kayra_ciz(F, KX_T, KY_T, KS_T, Pk, "kararli", "duz", (0.9, -0.05), goz_kirp(t, 3), ter=False, ters=True, tt=t,
              karanlik=0.04, isik=(210, 160, 130), nokta_isik=(1080, 1100, ATES, 0.4, 1100))
    im = post(F, n)
    im = kamera(im, 1.06 + 0.05 * ramp(t, HOOK, PANO_T), 560, 1000, *sarsinti(t, ATIS1, 0.2, 6))
    im = dizi.geri_sar(im, t, HOOK, "15 SAAT ÖNCE")
    pl = None
    if t >= C["S01"][0] - 0.05:
        T1 = (("Kral", 0, 0), ("Sıçan", 1, 1), ("dişi", 2, 2), ("satıldı.", 3, 3))
        T2 = (("+60", 4, 4), ("Eld", 5, 5), ("·", 5, 5), ("145", 5, 5), ("→", 5, 5), ("205", 5, 5))
        pl = panel("S01", t, 1290, "◆  SATIŞ  ◆", ((T1, 44, (255, 255, 255)), (T2, 50, (255, 215, 110))), ALTIN,
                   230, son=PANO_T)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 2) görev panosu: ARANIYOR
PANO = (560, 760, 980, 1180)


def poster_ciz(c, x, y, s, t=0.0, damga=1.0):
    """ARANIYOR ilanı: maskeli yüz karakalem, ödül, kırmızı mühür."""
    c.save(); c.translate(x, y); c.scale(s, s); c.rotate(-0.03)
    c.rectangle(-110, -150, 220, 300); han.fill(c, (232, 220, 184), lw=2)
    r = random.Random(3)
    for _ in range(40):                                     # kâğıt lekeleri
        KG.daire(c, r.uniform(-100, 100), r.uniform(-140, 140), r.uniform(2, 9))
        c.set_source_rgba(0.55, 0.42, 0.25, 0.08); c.fill()
    c.select_font_face("DejaVu Serif", 0, 1)
    for txt, yy, sz, col in (("ARANIYOR", -112, 34, (0.45, 0.08, 0.05)), ("GÖLGE HAYDUT", 74, 20, (0.18, 0.12, 0.08)),
                             ("Ödül", 102, 16, (0.2, 0.15, 0.1)), ("300 Eld", 132, 30, (0.55, 0.08, 0.04))):
        c.set_font_size(sz); e = c.text_extents(txt)
        c.move_to(-e.width / 2 - e.x_bearing, yy); c.set_source_rgb(*col); c.show_text(txt)
    # karakalem yüz: kukuleta + maske + gözler
    c.move_to(-58, 52); c.curve_to(-70, -40, -40, -86, 0, -88); c.curve_to(40, -86, 70, -40, 58, 52); c.close_path()
    c.set_source_rgba(0.16, 0.13, 0.12, 0.9); c.fill()
    KG.elips(c, 0, -20, 36, 46); c.set_source_rgb(0.8, 0.72, 0.58); c.fill()
    c.move_to(-38, -14); c.curve_to(-20, -6, 20, -6, 38, -14); c.line_to(34, 30); c.curve_to(10, 42, -10, 42, -34, 30)
    c.close_path(); c.set_source_rgba(0.2, 0.18, 0.2, 1); c.fill()
    for ex in (-14, 14):
        KG.elips(c, ex, -30, 8, 3.5); c.set_source_rgb(0.1, 0.08, 0.07); c.fill()
    c.move_to(-24, -42); c.line_to(-6, -36); c.move_to(24, -42); c.line_to(6, -36)
    c.set_source_rgb(0.1, 0.08, 0.07); c.set_line_width(3); c.stroke()
    c.move_to(-20, -50); c.line_to(-8, -18); c.set_source_rgba(0.5, 0.1, 0.08, 0.8); c.set_line_width(2); c.stroke()
    if damga > 0:                                            # kırmızı mühür
        c.save(); c.translate(64, 104); c.rotate(-0.4); c.scale(1 + 0.6 * (1 - damga), 1 + 0.6 * (1 - damga))
        KG.daire(c, 0, 0, 26); c.set_source_rgba(0.7, 0.08, 0.06, 0.85 * damga); c.set_line_width(4); c.stroke()
        KG.daire(c, 0, 0, 19); c.set_source_rgba(0.7, 0.08, 0.06, 0.55 * damga); c.fill()
        c.restore()
    KG.daire(c, 0, -142, 6); c.set_source_rgb(0.4, 0.4, 0.42); c.fill()
    c.restore()


@functools.lru_cache(None)
def pano_spr():
    F = carsi_spr().copy()

    def f(c):
        x0, y0, x1, y1 = PANO
        c.rectangle(x0 - 16, y0 - 16, x1 - x0 + 32, y1 - y0 + 32); han.fill(c, (90, 58, 34), lw=3)
        c.rectangle(x0, y0, x1 - x0, y1 - y0); han.fill(c, (150, 110, 70), lw=2)
        r = random.Random(6)
        for (px, py, pw, ph) in ((x0 + 20, y0 + 24, 110, 150), (x0 + 300, y0 + 30, 100, 130),
                                 (x0 + 30, y0 + 230, 100, 160), (x0 + 300, y0 + 210, 100, 170)):
            c.save(); c.translate(px + pw / 2, py + ph / 2); c.rotate((r.random() - 0.5) * 0.12)
            c.rectangle(-pw / 2, -ph / 2, pw, ph); han.fill(c, (226, 214, 180), lw=1.6)
            for j in range(4):
                c.move_to(-pw / 2 + 12, -ph / 2 + 30 + j * 26); c.line_to(pw / 2 - 12 - r.random() * 30, -ph / 2 + 30 + j * 26)
                c.set_source_rgba(0.3, 0.2, 0.1, 0.6); c.set_line_width(3); c.stroke()
            KG.daire(c, 0, -ph / 2 + 8, 5); c.set_source_rgb(0.6, 0.15, 0.1); c.fill()
            c.restore()
        # eski "DEĞİRMEN MAHZENİ" ilanı: üstü çizili (görev bitti)
        c.save(); c.translate(x0 + 160, y0 + 330); c.rotate(0.05)
        c.rectangle(-55, -60, 110, 120); han.fill(c, (226, 214, 180), lw=1.6)
        c.move_to(-50, -54); c.line_to(50, 54); c.move_to(50, -54); c.line_to(-50, 54)
        c.set_source_rgba(0.6, 0.1, 0.06, 0.9); c.set_line_width(5); c.stroke()
        c.restore()
    cairo(F, f)
    return F


POSTER = (PANO[0] + 215, PANO[1] + 150)


def s_pano(t, n):
    damga = ease(ramp(t, wt("S02", 6) - 0.05, wt("S02", 6) + 0.15))     # "üç yüz" -> mühür
    if POSTER_CU <= t < PANO_GENIS:                       # ilan yakın plan
        F = yakin_bg(pano_spr(), PANO[0] - 140, PANO[1] - 260, 700, 10)
        z = 1 + 0.06 * ramp(t, POSTER_CU, PANO_GENIS)
        cairo(F, lambda c: poster_ciz(c, 540, 860, 2.3 * z, t, damga))
        han.isik_parla(F, 540, 860, 400, (255, 230, 170), 0.12)
        im = post(F, n)
        im = kamera(im, 1.0, 540, 900, *sarsinti(t, wt("S02", 6), 0.25, 10))
        im = vflas(im, t, POSTER_CU, 0.35, 0.15)
        pl = None
        if t >= wt("S02", 4) - 0.1:
            T2 = (("Ödül:", 4, 4), ("300", 5, 6), ("Eld", 7, 7))
            pl = panel("S02", t, 1290, "◆  YENİ GÖREV  ◆", ((T2, 50, (255, 215, 110)),), ALTIN, 160, son=PANO_GENIS)
        return ui(im, t, panel=pl)
    F = pano_spr().copy()
    kalabalik(F, t + 3.0)
    cairo(F, lambda c: poster_ciz(c, POSTER[0], POSTER[1], 0.62, t, damga if t >= PANO_GENIS else 0.0))
    vurgu = ramp(t, PANO_T + 0.2, PANO_T + 0.6)
    han.isik_parla(F, POSTER[0], POSTER[1], 140, (255, 230, 150), 0.25 * vurgu * (0.8 + 0.2 * math.sin(t * 6)))
    tk = t - PANO_T
    kx = lerp(170, 390, ease(ramp(t, PANO_T, PANO_T + 1.2)))
    P = K3.yuru(tk / 1.05) if t < PANO_T + 1.2 else K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-4, bas=-6)
    kayra_ciz(F, kx, 1330, 0.8, P, "kararli", "duz", (0.9, -0.25), goz_kirp(t, 3), ter=False, ters=True, tt=t,
              karanlik=0.04, isik=GUN_ISIK, nokta_isik=(900, 300, (255, 240, 210), 0.3, 1400))
    kalabalik_on(F, t + 3.0)
    im = post(F, n)
    im = kamera(im, 1.05 + 0.08 * ease(ramp(t, PANO_T, POSTER_CU)) if t < POSTER_CU else 1.1, 620, 1000)
    im = vflas(im, t, PANO_T, 0.4, 0.2)
    T1 = (("Yeni", 0, 0), ("görev:", 1, 1), ("Gölge", 2, 2), ("Haydut", 3, 3))
    T2 = (("Ödül:", 4, 4), ("300", 5, 6), ("Eld", 7, 7))
    pl = panel("S02", t, 600, "◆  YENİ GÖREV  ◆", ((T1, 46, (255, 255, 255)), (T2, 50, (255, 215, 110))), ALTIN,
               230, son=K01_T)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 3) Kayra yakın: "Bu iş... kolyeyi bitirir."
def s_k01(t, n):
    F = yakin_bg(pano_spr(), 300, 560, 640, 7)
    i = aktif(t, ["K01"])
    P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-2)
    kayra_yakin(F, t, i, "kararli", (0.85, -0.1), P=P, ni=(900, 300, (255, 240, 210), 0.3, 1400), kolye=True)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.05 * ramp(t, K01_T, YOL), 480, 780)
    im = vflas(im, t, K01_T, 0.3, 0.15)
    pl = ilerleme_panel(t, "K01", "◆  KOLYEYİ ONAR  ◆", "Kolye:", 205, 500, "205/500 Eld", ALTIN, y=560,
                        ust_bas=40, bas=K01_T + 0.1, son=YOL)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 4) gece yolu: devrik kervan, dalda haydut
def s_yol(t, n):
    if DAL_CU <= t < K03_CU:
        return s_dal(t, n)
    if K03_CU <= t < INIS:
        return s_k03(t, n)
    if H02_CU <= t:
        return s_h02(t, n)
    F = yol_spr().copy()
    yol_ortam(F, t)
    if t < INIS:          # K02: Kayra yürür, durur, fısıldar
        tk = t - YOL
        dur = YOL + 2.2
        kx = lerp(120, 380, ease(ramp(t, YOL, dur)))
        P = K3.yuru(tk / 1.1) if t < dur else K3.karis(K3.poz("dinlen", boyun=-4, bas=-4), K3.poz("dinlen", boyun=4, bas=6),
                                                         0.5 + 0.5 * math.sin((t - dur) * 1.6))
        P = dict(P, kilic=None)
        i = aktif(t, ["K02"])
        kisi(F, t, kx, ZEMIN - 514 * S_DUELLO, S_DUELLO, P, "kararli", konus(i, t, "fisilti", "duz") if i else "duz",
             (0.9, -0.05) if t < wt("K02", 2) else (0.6, -0.5), goz_kirp(t, 4), nefes=2.6)
        on_plan(F, t)
        im = bitir_gece(F, n, t)
        im = kamera(im, 1.05 + 0.04 * ramp(t, YOL, DAL_CU), lerp(420, 560, ramp(t, YOL, DAL_CU)), 1080)
        im = vflas(im, t, YOL, 0.5, 0.3, (170, 190, 255))
        return ui(im, t)
    # iniş: haydut daldan düşer, çömelerek yere iner (geniş)
    f = ramp(t, INIS, INIS + 0.42)
    hx = lerp(800, 760, f)
    hy_ayak = lerp(DAL[1] + 20, ZEMIN, f * f)
    if f < 1:
        HP = dict(K3.poz("diz"), kilic=None, dy=120 - 120 * f, govde=24, f_omuz=60, b_omuz=40)
    else:
        u = ease(ramp(t, INIS + 0.42, H02_CU))
        HP = K3.karis(dict(K3.poz("diz"), kilic=None), dict(K3.poz("dinlen"), kilic=None), u)
    kx = 380
    KP = K3.poz("kilic_hazir")
    kisi(F, t, kx, ZEMIN - 514 * S_DUELLO, S_DUELLO, KP, "kararli", "duz", (0.95, -0.1), False, nefes=2.2)
    kisi(F, t, hx, hy_ayak - 514 * S_DUELLO, S_DUELLO, HP, "kararli", "duz", (-0.9, 0.0), False, ters=False, hay=1.0)
    toz_bulut(F, t, INIS + 0.42, hx, ZEMIN, 200, 0.9, (110, 110, 120), 3)
    on_plan(F, t)
    im = bitir_gece(F, n, t)
    im = kamera(im, 1.12, 580, 1080, *sarsinti(t, INIS + 0.42, 0.35, 16))
    return ui(im, t)


@functools.lru_cache(None)
def dal_spr():
    """Alt açı: dev ay, meşe dalı silüeti."""
    F = b5.gok(1.0).copy()
    b5.beyaz_ay(F, 560, 760, 260, 1.0)

    def f(c):
        c.move_to(1100, 700); c.curve_to(900, 880, 600, 980, 140, 1080); c.curve_to(560, 1040, 900, 980, 1100, 900)
        c.close_path(); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
        r = random.Random(7)
        for k in range(14):                     # dal ucunda yaprak kümesi
            x = r.uniform(120, 420); y = 1070 + r.uniform(-60, 40)
            KG.elips(c, x, y, r.uniform(30, 60), r.uniform(16, 30)); c.set_source_rgb(0.02, 0.025, 0.035); c.fill()
        c.move_to(0, 1920); c.line_to(0, 1700); c.curve_to(300, 1620, 700, 1650, 1080, 1720); c.line_to(1080, 1920)
        c.close_path(); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
    cairo(F, f)
    return F


def s_dal(t, n):
    F = dal_spr().copy()
    i = aktif(t, ["H01"])
    P = K3.karis(dict(K3.poz("diz"), kilic=None, govde=30, boyun=-10, bas=-14),
                 dict(K3.poz("diz"), kilic=None, govde=26, boyun=-6, bas=-8), 0.5 + 0.5 * math.sin(t * 0.9))
    s = 0.85
    x, y = 620, 1010 - 514 * s + 250 * s
    kisi(F, t, x, y, s, P, "kararli", konus(i, t, "o", "duz") if i else "duz", (-0.9, 0.35), goz_kirp(t, 5),
         ters=False, hay=1.0, karanlik=0.55, ni=None, isik=(120, 140, 200), zemin=False, parilti=False)
    # pelerin ucu rüzgârda + ay önünden geçen bulut tülü
    atmos.sis(F, t, 400, 1100, (160, 170, 200), 0.18, 30, 9, 140)
    im = bitir_gece(F, n, t, 0.6, 560, 900)
    im = kamera(im, 1.04 + 0.06 * ramp(t, DAL_CU, K03_CU), 600, 900)
    im = vflas(im, t, DAL_CU, 0.4, 0.2, (200, 210, 255))
    return ui(im, t)


def s_k03(t, n):
    F = yol_yakin_bg(t, 360, 700, 620, 9)
    i = aktif(t, ["K03"])
    cek = ease(ramp(t, KILIC_CEK - 0.25, KILIC_CEK + 0.15))
    P0 = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-6, bas=-10)
    P = K3.karis(dict(P0, kilic=None), K3.poz("kilic_bak", bas=-10, boyun=-6), cek) if cek > 0 else P0
    s = 1.75
    x, y = bas_ile(P, (470, 700), s)
    kisi(F, t, x, y, s, P, "kararli", konus(i, t, "o", "duz") if i else "duz", (0.6, -0.55), goz_kirp(t, 5),
         zemin=False, karanlik=0.1, nefes=2.4)
    if cek > 0:
        kivilcim(F, t, KILIC_CEK + 0.1, *K3.nokta(x, y, s, P, "kilic_uc", True), adet=6, sure=0.35, hiz=300)
    im = bitir_gece(F, n, t, 0.45, 480, 760)
    im = kamera(im, 1.0 + 0.05 * ramp(t, K03_CU, INIS), 480, 780)
    im = vflas(im, t, KILIC_CEK + 0.1, 0.2, 0.12, (220, 230, 255))
    return ui(im, t)


def s_h02(t, n):
    F = yol_yakin_bg(t, 420, 700, 620, 9)
    i = aktif(t, ["H02"])
    cek = ease(ramp(t, wt("H02", 1) - 0.2, wt("H02", 1) + 0.2))
    P0 = dict(K3.poz("dinlen", govde=2 + math.sin(t * 2.0), boyun=-4, bas=-4), kilic=None)
    P = K3.karis(P0, K3.poz("kilic_bak"), cek) if cek > 0 else P0
    s = 1.75
    x, y = bas_ile(P, (600, 720), s, False)
    kisi(F, t, x, y, s, P, "kararli", konus(i, t, "o", "duz") if i else "duz", (-0.8, 0.05), goz_kirp(t, 5),
         ters=False, hay=1.0, zemin=False, karanlik=0.12)
    im = bitir_gece(F, n, t, 0.5, 600, 780)
    im = kamera(im, 1.0 + 0.06 * ramp(t, H02_CU, DUELLO), 600, 780)
    im = vflas(im, t, H02_CU, 0.25, 0.15)
    return ui(im, t)


# ---------------------------------------------------------------- 5) düello (yan, gerçekçi)
def duello_kare(F, t, kamera_on=True):
    """Geniş düello karesini F'ye çizer; (kx, hx, KP, HP) döndürür."""
    yol_ortam(F, t)
    kx, KP, hx, HP = duello_durum(t)
    Y = ZEMIN - 514 * S_DUELLO
    kisi(F, t, hx, Y, S_DUELLO, HP, "kararli" if t < KARSI else ("sok" if t < KRIT + 0.2 else "korku"), "duz",
         (-0.9, 0.0), False, ters=False, hay=1.0)
    iz(F, t, False, "h", (255, 210, 200))
    ifade = "kararli" if not (YARA <= t < K04_SON + 0.3) else "korku"
    kisi(F, t, kx, Y, S_DUELLO, KP, ifade, "dis" if any(0 <= t - v < 0.35 for v in (V1, V2, KRIT, KARSI)) else "duz",
         (0.95, -0.05), False, nefes=1.4)
    iz(F, t, True, "k")
    # çarpışma kıvılcımları
    for tc in CARPISMA:
        if 0 <= t - tc < 0.6:
            (px, py), _ = temas(tc)
            kivilcim(F, t, tc, px, py, 30 if tc != KARSI else 46, 0.6, hiz=1000 if tc != KARSI else 1300)
    # kan
    for tv, kim in KESIK:
        if 0 <= t - tv < 1.6:
            if kim == "haydut":
                x0, y0 = K3.nokta(hx, Y, S_DUELLO, HP, "bas", False)
                kan_sicrat(F, t, tv, x0 + 10, y0 + 170, (1.0, -0.25), 80 if tv != KRIT else 140, 1.2,
                           tohum=int(tv * 10), yer=ZEMIN)
            else:
                x0, y0 = K3.nokta(kx, Y, S_DUELLO, KP, "bas", True)
                kan_sicrat(F, t, tv, x0 + 10, y0 + 120, (-1.0, -0.35), 90, 1.1, tohum=7, yer=ZEMIN)
    # uçan kılıç (silahsızlandırma): dönerek uçar, yola saplanır
    if t >= DISARM:
        d = t - DISARM
        u = min(d, 0.75)
        sx = 700 + 520 * u
        sy = 760 - 1300 * u + 1700 * u * u
        a = -2.4 + 16 * u if d < 0.75 else 0.0
        if d >= 0.75:
            sx, sy, a = 1090, 1430, 0
        if d < 0.75:
            L = 430 * S_DUELLO
            p0 = (sx - math.cos(a) * L / 2, sy - math.sin(a) * L / 2)
            p1 = (sx + math.cos(a) * L / 2, sy + math.sin(a) * L / 2)
            haydut._DURUM["aktif"] = True
            cairo(F, lambda c: kilic_w(c, p0, p1, S_DUELLO, 60))
            haydut._DURUM["aktif"] = False
    yer_kan(F, t)
    on_plan(F, t)
    return kx, hx, KP, HP


def yer_kan(F, t):
    def f(c):
        for tv, kim in KESIK:
            if t >= tv + 0.4:
                g = ramp(t, tv + 0.4, tv + 1.2)
                x = 470 if kim == "kayra" else 640 + (tv - V1) * 60
                r = random.Random(int(tv * 7))
                for k in range(6):
                    KG.elips(c, x + r.uniform(-60, 90), ZEMIN + r.uniform(-6, 14), r.uniform(8, 26) * g, r.uniform(3, 7) * g)
                    c.set_source_rgba(0.35, 0.02, 0.04, 0.85); c.fill()
    cairo(F, f)


def s_bind(t, n):
    """Kilitlenen kılıçlar: yakın ara plan, kıvılcım akar, bıçaklar titrer."""
    F = yol_yakin_bg(t, 380, 640, 560, 12)
    F[..., :3] *= 0.7
    f = ease(ramp(t, BIND0, BIND1))
    tr = 4 * math.sin(t * 60)
    kb = ((90, 1460 + tr), (1010, 560 - 60 * f + tr))
    hb = ((1000, 1420 - tr), (60, 620 + 40 * f - tr))
    (px, py), _ = _kes(kb[0], kb[1], hb[0], hb[1])

    def c_(c):
        haydut._DURUM["aktif"] = True
        kilic_w(c, hb[0], hb[1], 2.2, 110)
        haydut._DURUM["aktif"] = False
        kilic_w(c, kb[0], kb[1], 2.2, 110)
    cairo(F, c_)
    r = random.Random(int(t * 30))
    for k in range(3):
        kivilcim(F, t, t - r.uniform(0, 0.25), px, py, 10, 0.45, tohum=int(t * 30) + k, hiz=700)
    han.isik_parla(F, px, py, 90, (255, 230, 180), 0.9 + 0.3 * math.sin(t * 40))
    han.isik_parla(F, px, py, 300, ATES, 0.25)
    im = bitir_gece(F, n, t, 0.6, px, py)
    im = kamera(im, 1.04 + 0.08 * f, 540, 960, *sarsinti(t, BIND0, 0.9, 7))
    im = vflas(im, t, BIND0, 0.5, 0.12, (255, 220, 180))
    return ui(im, t)


def s_k04(t, n):
    """Kayra dizüstü, yaralı: 'Ben... daha ölmedim!' ve kalkar."""
    F = yol_yakin_bg(t, 300, 760, 600, 10)
    i = aktif(t, ["K04"])
    kalk = ease(ramp(t, wt("K04", 2) - 0.1, K04_SON))
    P = K3.karis(dict(K3.poz("diz_kilic", iki_el=0), govde=24 + 3 * math.sin(t * 3), boyun=-8, bas=-12),
                 K3.poz("kilic_hazir", bas=-6), kalk)
    s = 1.6
    x, y = bas_ile(P, (460, lerp(800, 720, kalk)), s)
    kisi(F, t, x, y, s, P, "acı" if t < wt("K04", 1) else "kararli",
         konus(i, t, "bagir" if t >= wt("K04", 2) else "o", "duz") if i else "duz",
         (0.85, -0.25), goz_kirp(t, 4), zemin=False, karanlik=0.1, nefes=1.1)
    # yara: yanaktan kan sızar, göğüste kesik
    gx, gy = gogus(x, y, s, P)
    cairo(F, lambda c: (KG.elips(c, gx - 10, gy + 20, 40, 10), c.set_source_rgba(0.45, 0.03, 0.05, 0.85), c.fill()))
    im = bitir_gece(F, n, t, 0.5, 470, 800)
    im = vflas(im, t, K04_CU, 0.45, 0.25, (255, 40, 40))
    im = kamera(im, 1.02 + 0.05 * ramp(t, K04_CU, K04_SON), 480, 800, *sarsinti(t, wt("K04", 2), 0.3, 8))
    return ui(im, t)


def s_duello(t, n):
    if BIND0 <= t < BIND1:
        return s_bind(t, n)
    if K04_CU <= t < K04_SON:
        return s_k04(t, n)
    F = yol_spr().copy()
    kx, hx, KP, HP = duello_kare(F, t)
    im = bitir_gece(F, n, t, 0.5, (kx + hx) / 2, 1100)
    # kamera: ikisinin ortası; parry ağır çekimde temas noktasına iner
    cx, cy, z = (kx + hx) / 2 + 10, 1120, 1.06
    if KARSI - 0.1 <= t < KARSI + 0.7:
        (px, py), _ = temas(KARSI)
        u = ease(ramp(t, KARSI - 0.1, KARSI + 0.1)) * (1 - ease(ramp(t, KARSI + 0.45, KARSI + 0.7)))
        cx, cy, z = lerp(cx, px, u), lerp(cy, py + 160, u), lerp(z, 1.35, u)
    if t >= KRIT:
        u = ease(ramp(t, KRIT, KRIT + 0.25))
        z = lerp(z, 1.16, u)
    sx, sy = 0.0, 0.0
    for tc in CARPISMA:
        a, b = sarsinti(t, tc, 0.3, 12 if tc != KARSI else 22)
        sx, sy = sx + a, sy + b
    for tv, _k in KESIK:
        a, b = sarsinti(t, tv, 0.35, 16 if tv != KRIT else 30)
        sx, sy = sx + a, sy + b
    im = kamera(im, z, cx, cy, sx, sy)
    for tc in CARPISMA:
        im = vflas(im, t, tc, 0.1 if tc != KARSI else 0.16, 0.08, (255, 236, 200))
    im = vflas(im, t, YARA, 0.28, 0.16, (255, 30, 30))
    im = vflas(im, t, KRIT, 0.3, 0.12, (255, 240, 230))
    # yazılar: hasar, karşı saldırı (temiz karede yok: soğuk açılış / kapak)
    if dizi.TEMIZ:
        return ui(im, t)
    hx_y = 1000
    for v, h in HAYDUT_VUR:
        im = yuzen_yazi(im, t, v + 0.02, 820, hx_y, f"-{h}", (255, 90, 80), 70 if v != KRIT else 92,
                        "KRİTİK" if v == KRIT else None, 1.2)
    im = yuzen_yazi(im, t, YARA + 0.02, 300, 760, "-26", (255, 60, 60), 80, None, 1.1)
    im = yuzen_yazi(im, t, KARSI + 0.05, 540, 1290, "PARİ!", (255, 230, 150), 84, None, 0.9)
    im = yuzen_yazi(im, t, wt("S03", 0), 540, 640, "KARŞI SALDIRI", (255, 210, 90), 84, None, 1.5)
    return ui(im, t)


# ---------------------------------------------------------------- 6) maske
K05_T = C["K05"][0]


def s_dusus(t, n):
    """Haydut yerde, Kayra kılıcı boğazına uzatır: 'Maskeni çıkar.'"""
    F = yol_spr().copy()
    yol_ortam(F, t)
    hx = 800
    Y = ZEMIN - 514 * S_DUELLO
    HP = dict(P_OTUR, bas=10 + 2 * math.sin(t * 2.5))
    kisi(F, t, hx, Y, S_DUELLO, HP, "korku", "duz", (-0.9, -0.4), goz_kirp(t, 4), ters=False, hay=1.0)
    ilerle = ease(ramp(t, DUSUS, K05_T + 0.2))
    kx = lerp(456, 560, ilerle)
    KP = K3.karis(P_BAK, K3.poz("kilic", f_omuz=58, f_dirsek=8, kilic=14, govde=8, dy=20, iki_el=0), ilerle)
    KP["kilic_kan"] = 1.0
    KP["yaralar"] = ("yanak",)
    i = aktif(t, ["K05"])
    kisi(F, t, kx, Y, S_DUELLO, KP, "kararli", konus(i, t, "o", "duz") if i else "duz", (0.9, 0.35),
         goz_kirp(t, 4), nefes=1.6)
    yer_kan(F, t)
    haydut._DURUM["aktif"] = True
    cairo(F, lambda c: kilic_w(c, (1050, 1250), (1080, 1520), S_DUELLO, 60))      # haydudun saplanmış kılıcı
    haydut._DURUM["aktif"] = False
    on_plan(F, t)
    im = bitir_gece(F, n, t, 0.5, 680, 1100)
    im = kamera(im, 1.22 + 0.08 * ease(ramp(t, DUSUS, MASKE)), 680, 1120)
    return ui(im, t)


def haydut_yakin(F, t, i, ifade, bak, maske, el_maske=0.0):
    P = dict(P_OTUR, govde=-14 + 2 * math.sin(t * 2.2), boyun=4, bas=0, kilic=None)
    s = 1.7
    x, y = bas_ile(P, (600, 760), s, False)
    if el_maske > 0:
        ag = K3.nokta(x, y, s, P, "agiz", False)
        h0 = el(x, y, s, P, ters=False)
        hed = (ag[0] + 10, ag[1] + 30 + 90 * (1 - maske))
        P = kol_ik(P, x, y, s, (lerp(h0[0], hed[0], el_maske), lerp(h0[1], hed[1], el_maske)), ters=False)
        P["el_f"] = "yumruk"
    agiz = konus(i, t, "o", "duz") if i else ("titrek" if ifade == "korku" else "duz")
    kisi(F, t, x, y, s, P, ifade, agiz, bak, goz_kirp(t, 4), ters=False, hay=maske, zemin=False, karanlik=0.1)
    return x, y, s, P


def s_maske(t, n):
    if K06_CU <= t < H04_CU:
        F = yol_yakin_bg(t, 300, 760, 600, 10)
        i = aktif(t, ["K06"])
        P = K3.poz("kilic_bak", govde=2 + math.sin(t * 2), bas=-12, boyun=-6)
        P["kilic_kan"] = 1.0
        P["yaralar"] = ("yanak",)
        s = 1.75
        x, y = bas_ile(P, (470, 720), s)
        kisi(F, t, x, y, s, P, "sok" if t < wt("K06", 1) else "kararli", konus(i, t, "o", "duz") if i else "duz",
             (0.7, 0.5), goz_kirp(t, 5), zemin=False, karanlik=0.1, nefes=2.0)
        im = bitir_gece(F, n, t, 0.5, 470, 760)
        im = kamera(im, 1.0 + 0.07 * ramp(t, K06_CU, H04_CU), 480, 780)
        return ui(im, t)
    F = yol_yakin_bg(t, 520, 820, 560, 11)
    F[..., :3] *= 0.85
    if t < H04_CU:
        i = aktif(t, ["H03"])
        el_m = ease(ramp(t, MASKE_IN - 0.25, MASKE_IN)) * (1 - ease(ramp(t, MASKE_IN + 0.6, MASKE_IN + 1.0)))
        m = 1 - ease(ramp(t, MASKE_IN, MASKE_IN + 0.5))
        ifade = "korku" if t < MASKE_IN + 0.5 else "sok"
        haydut_yakin(F, t, i, ifade, (-0.9, -0.35), m, el_m)
        # Kayra'nın kılıcının ucu boğazında (soldan girer)
        cairo(F, lambda c: kilic_w(c, (-160, 1180), (470, 1050), 1.7, 110))
        im = bitir_gece(F, n, t, 0.5, 600, 800)
        im = kamera(im, 1.0 + 0.05 * ramp(t, MASKE, MASKE_IN + 0.6) + 0.06 * ramp(t, wt("H03", 2), K06_CU), 600, 820,
                    *sarsinti(t, MASKE_IN + 0.45, 0.4, 10))
        im = vflas(im, t, MASKE_IN + 0.45, 0.3, 0.2, (255, 240, 230))
        return ui(im, t)
    # H04: korkuyla fısıltı, gözler kaçar; ateş titrer
    i = aktif(t, ["H04"])
    haydut_yakin(F, t, i, "korku", (-0.6, -0.8) if t < wt("H04", 2) else (-0.95, 0.2), 0.0)
    if t >= H04_SON:
        F[..., :3] *= 1 - 0.25 * ramp(t, H04_SON, ODUL)
    im = bitir_gece(F, n, t, 0.55, 600, 800)
    im = kamera(im, 1.04 + 0.1 * ramp(t, H04_CU, ODUL), 600, 800)
    return ui(im, t)


# ---------------------------------------------------------------- 7) ödül
def s_odul(t, n):
    F = yol_yakin_bg(t, 300, 760, 600, 10)
    P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-8, bas=-14)
    P["yaralar"] = ("yanak",)
    s = 1.75
    x, y = bas_ile(P, (470, 900), s)
    kayra_yakin(F, t, None, "sakin", (0.4, 0.7), x=x, y=y, s=s, P=P, isik=GECE_ISIK, ni=NI_ATES, kolye=True,
                karanlik=0.1)
    gx, gy = gogus(x, y, s, P)
    p = ramp(t, TAMAM, TAMAM + 0.6)
    han.isik_parla(F, gx, gy, 60, (255, 210, 120), (0.08 + 0.22 * p) * (0.85 + 0.15 * math.sin(t * 5)))
    im = bitir_gece(F, n, t, 0.5, 470, 900)
    im = kamera(im, 1.0 + 0.04 * ramp(t, ODUL, AVCI), 480, 860)
    im = vflas(im, t, TAMAM, 0.35, 0.25, (255, 220, 140))
    im = yuzen_yazi(im, t, TAMAM, 760, 1320, "+300 Eld", (255, 215, 110), 66, None, 1.6)
    pl = ilerleme_panel(t, "S04", "◆  GÖREV TAMAMLANDI  ◆", "Kolye onarılabilir.", 505 if t >= TAMAM else 205, 500,
                        "505/500 Eld" if t >= TAMAM else "205/500 Eld", ALTIN, y=560, ust_bas=40, son=AVCI - 0.05)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 8) Hata Avcısı izliyor
@functools.lru_cache(None)
def orman_derin_spr():
    F = b5.yan_akis(0.0, 1500, 1.0)
    F[..., :3] *= 0.75
    return F


def s_avci(t, n):
    if t < AVCI_GENIS:
        F = yol_yakin_bg(t, 300, 760, 600, 10)
        F[..., :3] *= 0.8
        i = aktif(t, ["K07"])
        don = ease(ramp(t, AVCI + 0.2, C["K07"][0] + 0.4))
        P = K3.poz("kilic_bak", govde=2, boyun=-6 + 10 * don, bas=-6 + 16 * don)
        P["yaralar"] = ("yanak",)
        s = 1.75
        x, y = bas_ile(P, (500, 740), s)
        kisi(F, t, x, y, s, P, "korku" if t > C["K07"][0] + 0.8 else "kararli",
             konus(i, t, "fisilti", "duz") if i else "duz", (lerp(0.8, -0.95, don), -0.1), goz_kirp(t, 6),
             zemin=False, karanlik=0.14, nefes=1.8)
        im = bitir_gece(F, n, t, 0.6, 500, 760)
        im = kamera(im, 1.0 + 0.08 * ramp(t, AVCI, AVCI_GENIS), 500, 780)
        return ui(im, t)
    F = orman_derin_spr().copy()
    atmos.sis(F, t, 1000, 1500, (120, 132, 160), 0.38, 10, 12, 120)
    a = ramp(t, AVCI_GENIS + 0.3, AVCI_GENIS + 1.4) * (0.75 + 0.25 * (math.sin(t * 37) > -0.6))
    hata_avcisi(F, t, 330, 1340, 0.42, a, 4)
    atmos.sis(F, t + 3, 1250, 1600, (110, 120, 150), 0.25, 18, 13, 100)
    # Kayra arkadan (sağ ön), karanlıkta silüet
    P = K3.poz("kilic_bak")
    kisi(F, t, 870, 1900 - 514 * 1.15, 1.15, P, "korku", "duz", (-0.9, 0.0), False, ters=False,
         karanlik=0.55, ni=None, zemin=False, parilti=False)
    on_plan(F, t)
    im = bitir_gece(F, n, t, 0.7, 400, 1100)
    im = kamera(im, 1.06 + 0.12 * ease(ramp(t, AVCI_GENIS, END)), 420, 1150)
    if t >= SENK91 - 0.05:
        im = glitch(im, int(t * 30), 0.8 * (1 - ramp(t, SENK91, SENK91 + 0.4)))
        im = vflas(im, t, SENK91, 0.4, 0.25, (190, 120, 255))
    pl = None
    if t >= C["S05"][0] - 0.05:
        T1 = (("Senkronizasyon:", 0, 0),)
        T2 = (("%92", 2, 2) if t < SENK91 else ("%91", 3, 3),)
        pl = panel("S05", t, 600, "◆  SENKRONİZASYON  ◆", ((T1, 42, (255, 255, 255)), (T2, 60, MOR)), MOR, 230,
                   son=END - 0.05)
    im = ui(im, t, 1 - ramp(t, END - 0.4, END), panel=pl)
    return im


# ---------------------------------------------------------------- soğuk açılış + bitiş
def s_soguk(t, n):
    (px, py), _ = temas(KARSI)
    return dizi.soguk_acilis(t, n, s_duello, KARSI - 0.1, KARSI + 0.3, M["once"], "KARŞI SALDIRI",
                             "GÖLGE HAYDUT", renk=(255, 200, 90), cubuk=(40, 0, 40, "HAYDUT {}", KIRMIZI),
                             odak=(px, py + 100, 1.06), yazi_y=520, cubuk_y=1250, gecis="beyaz")


def s_bitis(t, n):
    return bitis_karti(t, n, END, "Mezarı kazan adam ne gördü?", None)


dizi.SAHNE[:] = [
    (0.0, M["once"], s_soguk),
    (HOOK, PANO_T, s_tezgah),
    (PANO_T, K01_T, s_pano),
    (K01_T, YOL, s_k01),
    (YOL, DUELLO, s_yol),
    (DUELLO, DUSUS, s_duello),
    (DUSUS, MASKE, s_dusus),
    (MASKE, ODUL, s_maske),
    (ODUL, AVCI, s_odul),
    (AVCI, END, s_avci),
    (END, TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
