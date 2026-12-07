"""Bölüm 11 "Boş Mezar" görüntü. Ortak motor: ../motor/dizi.py + ../motor/han.py; haydut: haydut.py

python3 sahne.py still <t> ...   -> kontrol/b11_<t>.png
python3 sahne.py render          -> render/video.mp4
python3 sahne.py son             -> render/KAYRA_B11.mp4 (+ _1x)
python3 sahne.py kapak|fragman

Akış: soğuk açılış (boş tabut, KAYIT BULUNAMADI) -> geri dönüş "İLK GECE" (mezardan el çıkar) -> "1 SAAT ÖNCE"
demirci: 505 -> 5 Eld, kolye onarılır, Avcı hedefi kaybeder -> gece mezarlığı, bağlı haydut -> kazı montajı -> boş tabut,
tırmalanmış kapak, Kayra'nın tırnakları -> "sen çıktın" -> 2 kayıt -> el kendiliğinden kalkar, "Bu beden... benim." (%90).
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




# ================================================================ BÖLÜM 11 "Boş Mezar"
import b5
import atmos
import haydut
from dizi import kul, hata_avcisi
from words import phrase_chunks

dizi.CAPS += [(dizi.rakamla(txt), a, b) for txt, a, b in phrase_chunks("R_H04")]   # geri dönüş sesi altyazısı

ATES = han.ATES
FENER_R = (255, 176, 96)
GECE_ISIK = (140, 150, 190)
TEZ_Y = 1105

FBK = M["fb"]
ELM = wt("R_H04", 2)                 # "mezardan": el topraktan çıkar
CIKTI = wt("R_H04", 5)               # "çıktı": ikinci el + baş
ODE = wt("S02", 3)                   # "ödendi": 505 -> 5
KOLYE_T = wt("S02", 4) - 0.15        # kolye ocakta
ONAR = wt("S02", 5)                  # "onarıldı"
D01_CU = C["D01"][0] - 0.2
OLU = wt("D01", 4)                   # "ama ölüleri"
GIZ = C["S03"][0] - 0.1              # kolye boyunda parlar
AVCI_T = wt("S03", 2) - 0.1          # sokakta Avcı (göremez)
SABIT = wt("S03", 3)                 # "sabitlendi"
K01_T = M["k01"]
MEZAR = M["mezar"]
H01_CU = wt("H01", 1) - 0.15
K02_CU = C["K02"][0] - 0.15
KAZ = wt("K02", 0) + 0.45            # kürek toprağa
KAZI = M["kazi"]
TABUT = M["tabut"]
TOK = TABUT + 0.22                   # kürek tahtaya çarpar
ACIL0, ACIL1 = TABUT + 0.55, TABUT + 1.35   # kapak kayar
KAPAK = M["kapak"]
TIRNAK = M["tirnak"]
EL_CU = wt("K05", 1) - 0.12          # "tırnak": el yakın planı
EL_SON = wt("K05", 3) - 0.1          # "benim": yüze dön
H02_T = M["h02"]
S04_T = C["S04"][0] - 0.1
ELT = M["el"]
Y01_T = C["Y01"][0] - 0.15
KIZIL = wt("Y01", 0)                 # göz kızarır
S05_T = C["S05"][0] - 0.1
SENK90 = wt("S05", 2)                # "doksan"
END = M["end"]


# ---------------------------------------------------------------- HUD
def eld_t(t):
    return 505 if t < ODE else 5


S_GECE = 0 * 3600 + 12 * 60          # 00:12 demirci (gece yarısı)
S_MEZAR = 1 * 3600 + 3 * 60          # 01:03 mezarlık


def saat_t(t):
    return S_GECE + max(0.0, t - HOOK) if t < MEZAR else S_MEZAR + (t - MEZAR)


dizi.AYAR.update(bolum=BOLUM, hiz=1.1, seviye=3, can=(34, 60), sayac_ad="SAAT", can_t=lambda t: 34, eld_t=eld_t,
                 durum_t=lambda t: ("SENK %91",) if t < SENK90 else ("SENK %90",), saat_t=saat_t,
                 enerji_t=lambda t: 50, enerji_max=50, seviye_t=lambda t: 3, canmax_t=lambda t: 60,
                 kayra_yaralar=("yanak",), sinema=[(HOOK, END)], rozet=(HOOK, HOOK + 3.0),
                 tanitim=dict(kapak_t=CIKTI + 0.25, alt_baslik="BOŞ MEZAR",
                              kanca=("Mezar boştu.", "Çıkan kimdi?"),
                              fragman=[(0.0, M["once"], "serbest"),
                                       (FBK, C["R_H04"][0] + C["R_H04"][1] + 0.1, "serbest"),
                                       (TABUT - 0.05, C["K04"][0] + C["K04"][1] + 0.1, "serbest"),
                                       (Y01_T - 0.2, C["Y01"][0] + C["Y01"][1] + 0.15, "serbest")],
                              fragman_yazi=("", "")))


# ---------------------------------------------------------------- ortak
def kisi(F, t, x, y, s, P, ifade="sakin", agiz="duz", bak=(0.9, 0.0), kapali=False, ters=True, hay=None,
         karanlik=0.12, ni=None, zemin=None, isik=GECE_ISIK, nefes=None):
    if hay is None:
        kayra_ciz(F, x, y, s, P, ifade, agiz, bak, kapali, ter=False, ters=ters, tt=t, karanlik=karanlik,
                  isik=isik, nokta_isik=ni, zemin=zemin, nefes=nefes, parilti=False)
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


def fener_isik(F, t, x, y, guc=1.0, r=520):
    flk = 1 + 0.08 * math.sin(t * 13) + 0.05 * math.sin(t * 29 + 1)
    han.isik_parla(F, x, y, 70, (255, 230, 170), 0.9 * guc * flk)
    han.isik_parla(F, x, y + 40, r, FENER_R, 0.33 * guc * flk)


def karga(c, x, y, s, kanat=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    KG.elips(c, 0, 0, 16, 9); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
    KG.daire(c, -14, -6, 6); c.fill()
    c.move_to(-20, -6); c.line_to(-30, -3); c.line_to(-20, -2); c.fill()
    c.move_to(14, 0); c.line_to(30, 6); c.line_to(14, 5); c.fill()
    c.move_to(-4, -2); c.curve_to(4, -20 - 18 * kanat, 16, -16 - 22 * kanat, 22, -10 - 26 * kanat); c.line_to(8, 2)
    c.close_path(); c.fill()
    c.restore()


# ---------------------------------------------------------------- mezarlık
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


# ---------------------------------------------------------------- 0) soğuk açılış + 1) geri dönüş
def s_soguk(t, n):
    return dizi.soguk_acilis(t, n, s_tabut, ACIL1 + 0.2, ACIL1 + 0.8, M["once"], "KAYIT BULUNAMADI",
                             "MEZAR: KAYRA", renk=(220, 230, 255), cubuk=None,
                             odak=(540, 1040, 1.45), yazi_y=520, cubuk_y=1250, gecis="beyaz")


def sepya(F, k=0.85):
    rgb = F[..., :3]
    lum = rgb[..., 0] * 0.3 + rgb[..., 1] * 0.55 + rgb[..., 2] * 0.15
    s = lum[..., None] * np.array([1.08, 0.92, 0.72], np.float32)
    F[..., :3] = rgb * (1 - k) + s * k


def baslik_yazi(im, t, t0, metin, y, boyut=92, renk=(240, 232, 220), sure=None):
    if t < t0 or dizi.TEMIZ:
        return im
    a = ramp(t, t0, t0 + 0.2) * (1 if sure is None else 1 - ramp(t, t0 + sure - 0.2, t0 + sure))
    if a <= 0:
        return im
    im = im.convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.text((540, y), metin, font=fnt(FI, boyut), fill=renk + (int(255 * a),), anchor="mm",
           stroke_width=4, stroke_fill=(10, 6, 4, int(230 * a)))
    im.alpha_composite(lay)
    return im.convert("RGB")


def s_fb(t, n):
    """O gece: yağmur, şimşek; taze mezardan bir el çıkar (bandajlı bilek = Kayra), sonra ikinci el ve baş."""
    F = yakin_bg(mezarlik_spr("tumsek"), KX_M - 270, 1060, 540, 4)
    mezar_ortam(F, t, 0.2)
    yakin = True
    if t >= ELM - 0.1:
        u = ease(ramp(t, ELM - 0.05, ELM + 0.5))
        v = ease(ramp(t, CIKTI - 0.05, CIKTI + 0.6))
        s = 1.5
        P = K3.poz("dur", f_omuz=172, f_dirsek=26 - 22 * u, b_omuz=40 + 130 * v, b_dirsek=40 - 30 * v,
                   el_f="acik_yukari", el_b="acik_yukari", kilic=None, govde=4 * math.sin(t * 9) * (1 - v))
        bas_y = 1700 - 300 * u - 330 * v
        x = 560; y = bas_y + 376 * s
        kisi(F, t, x, y, s, P, "korku", "duz", (0, 0.4), False, zemin=False, karanlik=0.35, isik=(170, 160, 150))
    def top(c):                                                       # önde mezar toprağı (yarık)
        c.move_to(0, 1430); c.curve_to(300, 1380, 780, 1380, W, 1430); c.line_to(W, H); c.line_to(0, H); c.close_path()
        c.set_source_rgb(0.2, 0.15, 0.11); c.fill()
        r = random.Random(3)
        for _ in range(140):
            KG.daire(c, r.uniform(0, W), r.uniform(1400, 1900), r.uniform(4, 16))
            c.set_source_rgba(0.12, 0.08, 0.06, 0.95); c.fill()
        if t >= ELM - 0.1:
            c.move_to(360, 1420); c.curve_to(450, 1395, 660, 1395, 760, 1420)
            c.set_source_rgba(0.03, 0.02, 0.02, 1); c.set_line_width(14); c.stroke()
    cairo(F, top)
    # toprak parçaları sıçrar
    if FBK + 0.3 <= t:
        def p(c):
            r = random.Random(int(t * 24))
            for _ in range(10 if t < ELM else 22):
                x = 560 + r.uniform(-180, 180); y = 1420 - r.uniform(0, 60) - (r.uniform(0, 260) if t >= ELM else 0)
                KG.daire(c, x, y, r.uniform(2, 5)); c.set_source_rgba(0.22, 0.16, 0.12, 1); c.fill()
        cairo(F, p)
    dizi.yagmur(F, t, 0.55, (190, 190, 200))
    sepya(F, 0.82)
    im = bitir(F, n, 0.7, 540, 1300, grade=False)
    sim = 0.0
    for ts in (FBK + 0.05, CIKTI - 0.05, CIKTI + 0.12):                  # şimşek
        if 0 <= t - ts < 0.18:
            sim = max(sim, 0.55 * (1 - (t - ts) / 0.18))
    im = flas(im, sim, (230, 235, 255))
    z = 1.02 + 0.1 * ease(ramp(t, FBK, HOOK))
    im = kamera(im, z, 540, 1150, *sarsinti(t, ELM, 0.4, 10))
    if t >= CIKTI:
        im = kamera(im, 1.0, 540, 960, *sarsinti(t, CIKTI, 0.35, 12))
    im = dizi.geri_sar(im, t, FBK, "İLK GECE")
    im = baslik_yazi(im, t, FBK + 0.25, "Kayra öldü.", 650, 88, sure=1.2)
    im = baslik_yazi(im, t, FBK + 1.25, "Gömüldü.", 650, 88, sure=1.0)
    im = baslik_yazi(im, t, CIKTI + 0.05, "Sonra...", 470, 88, (255, 210, 200))
    if t >= HOOK - 0.3:
        im = flas(im, ramp(t, HOOK - 0.3, HOOK), (255, 255, 255))
    return ui(im, t, hud=False)


# ---------------------------------------------------------------- 2) demirci: 505 Eld, kolye onarılır
HX, HFEET, HS = 820, 1475, 1.0


def _loc(wx, wy, x=HX, y=HFEET, s=HS, yon=-1):
    return ((wx - x) / (s * yon), (wy - y) / s + 300)


def s_demirci(t, n):
    if KOLYE_T <= t < D01_CU:
        return s_kolye_ates(t, n)
    if D01_CU <= t < GIZ:
        F = demirci_yakin_bg().copy()
        kar = ramp(t, OLU - 0.2, OLU + 0.4)
        F[..., :3] *= 1 - 0.45 * kar
        i = aktif(t, ["D01"])
        demirci_yakin(F, t, i, kar > 0.5)
        if kar > 0:                                                    # alttan ateş ışığı
            han.isik_parla(F, 640, 1250, 380, ATES, 0.25 * kar)
        im = post(F, n)
        im = kamera(im, 1.0 + 0.1 * ease(ramp(t, OLU - 0.2, GIZ)), 600, 760)
        return ui(im, t)
    if GIZ <= t < AVCI_T:
        return s_kolye_boyun(t, n)
    if AVCI_T <= t < K01_T:
        return s_sokak_avci(t, n)
    if t >= K01_T:
        return s_k01(t, n)
    # geniş: sikkeler tezgâha
    F = demirci_spr().copy()
    ocak(F, t)
    P = han._poz(ayakta=True, kalca_y=0, egim=6 + 2 * math.sin(t * 1.1), bas=8, goz=1.0, agiz=0.0)
    al = ease(ramp(t, ODE - 0.1, ODE + 0.5))
    P["yakin"] = (lerp(_loc(760, TEZ_Y - 140)[0], _loc(640, TEZ_Y - 20)[0], al),
                  lerp(_loc(760, TEZ_Y - 140)[1], _loc(640, TEZ_Y - 20)[1], al))
    P["uzak"] = _loc(900, TEZ_Y - 70)
    cairo(F, lambda c: (han.kisi_arka(c, HX, HFEET, HS, -1, "demirci", P, 0.0, 0.8, t),
                        han.kisi_on(c, HX, HFEET, HS, -1, "demirci", P, 0.0, 0.8, t)))
    cairo(F, lambda c: tezgah_ciz(c, 520))
    it = ease(ramp(t, HOOK + 0.2, ODE))
    cairo(F, lambda c: [sikke_yigin(c, lerp(470, 600, it) + k * 26, TEZ_Y - 4 - (k % 2) * 6, 17, 5 - k % 2) for k in range(4)])
    Pk = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-4)
    uz = ease(ramp(t, HOOK + 0.1, HOOK + 0.4)) * (1 - ease(ramp(t, ODE + 0.1, ODE + 0.5)))
    if uz > 0:
        h0 = el(330, 1210, 0.9, Pk)
        Pk = kol_ik(Pk, 330, 1210, 0.9, (lerp(h0[0], lerp(470, 600, it) - 30, uz), lerp(h0[1], TEZ_Y - 30, uz)))
    kayra_ciz(F, 330, 1210, 0.9, Pk, "kararli", "duz", (0.9, -0.1), goz_kirp(t, 3), ter=False, ters=True, tt=t,
              karanlik=0.1, isik=(210, 160, 130), nokta_isik=(1080, 1100, ATES, 0.4, 1100))
    F[..., :3] *= 0.85
    im = post(F, n)
    im = kamera(im, 1.06 + 0.04 * ramp(t, HOOK, KOLYE_T), 560, 1000)
    im = dizi.geri_sar(im, t, HOOK, "1 SAAT ÖNCE")
    T1 = (("Ödendi:", 3, 3), ("505", 0, 2), ("→", 3, 3), ("5", 3, 3), ("Eld", 3, 3))
    pl = panel("S02", t, 1290, "◆  KOLYE ONARIMI  ◆", ((T1, 52, (255, 215, 110)),), ALTIN, 170, son=KOLYE_T)
    return ui(im, t, panel=pl)


def masa_ciz(c, x, y, a, s=1.0):
    """Demirci maşası: kolyeyi tutan iki uzun kol."""
    c.save(); c.translate(x, y); c.rotate(a); c.scale(s, s)
    for d in (-1, 1):
        c.move_to(0, d * 6); c.curve_to(200, d * 14, 400, d * 30, 760, d * 40)
        c.set_source_rgba(0.12, 0.12, 0.13, 1); c.set_line_width(14); c.stroke()
        c.move_to(0, d * 6); c.curve_to(200, d * 14, 400, d * 30, 760, d * 40)
        c.set_source_rgba(0.5, 0.5, 0.55, 0.5); c.set_line_width(3); c.stroke()
    c.restore()


def s_kolye_ates(t, n):
    F = demirci_yakin_bg().copy()
    F[..., :3] *= 0.55
    han.ates(F, t, 540, 1800, 460, 260, 1.0)
    u = ramp(t, KOLYE_T, ONAR + 0.1)
    catlak = 1 - ease(ramp(t, KOLYE_T + 0.3, ONAR))
    x, y = 520, 980 + 10 * math.sin(t * 3)
    kizgin = 1 - ramp(t, ONAR, ONAR + 0.6)
    cairo(F, lambda c: (masa_ciz(c, x + 40, y - 60, -0.5, 1.0), kolye_ciz(c, x, y, 2.2, catlak, t, zincir=False)))
    han.isik_parla(F, x, y, 100, (255, 150, 60), 0.3 * kizgin * (1 - ramp(t, ONAR, ONAR + 0.3)))
    if t >= ONAR:                                                        # mavi uyanış
        g = ramp(t, ONAR, ONAR + 0.15) * (1 - 0.5 * ramp(t, ONAR + 0.3, D01_CU))
        han.isik_parla(F, x, y, 70, (120, 180, 255), 0.55 * g)
        han.isik_parla(F, x, y, 320, (90, 140, 255), 0.18 * g)
    kul(F, t, 7, 40, (255, 160, 80), 60)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.12 * ease(u), 520, 980, *sarsinti(t, ONAR, 0.3, 8))
    im = vflas(im, t, ONAR, 0.3, 0.2, (170, 210, 255))
    T1 = (("Kolye", 4, 4), ("onarıldı.", 5, 5))
    pl = panel("S02", t, 1300, "◆  KOLYE ONARIMI  ◆", ((T1, 52, (170, 210, 255)),), MAVI, 170, son=D01_CU,
               bas=KOLYE_T)
    return ui(im, t, panel=pl)


def s_kolye_boyun(t, n):
    F = demirci_yakin_bg().copy()
    F[..., :3] *= 0.7
    P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-6, bas=-12)
    s = 2.3
    x, y = bas_ile(P, (430, 700), s)
    kayra_yakin(F, t, None, "sakin", (0.4, 0.8), x=x, y=y, s=s, P=P, isik=(210, 160, 130),
                ni=(1080, 1100, ATES, 0.2, 1100), kolye=True, karanlik=0.22)
    gx, gy = gogus(x, y, s, P)
    p = 0.85 + 0.15 * math.sin(t * 4)
    han.isik_parla(F, gx, gy, 50, (120, 180, 255), 0.45 * p)
    han.isik_parla(F, gx, gy, 300, (90, 140, 255), 0.12 * p)
    im = post(F, n)
    im = kamera(im, 1.0 + 0.06 * ramp(t, GIZ, AVCI_T), gx, gy - 100)
    im = vflas(im, t, GIZ + 0.1, 0.25, 0.2, (160, 200, 255))
    return ui(im, t, panel=s03_panel(t))


def s03_panel(t):
    if t < C["S03"][0] - 0.05:
        return None
    T1 = (("Gizlenme", 0, 0), ("aktif.", 1, 1))
    T2 = (("Senkronizasyon", 2, 2), ("sabitlendi.", 3, 3))
    return panel("S03", t, 1300, "◆  KOLYE  ◆", ((T1, 50, (170, 210, 255)), (T2, 38, (230, 230, 240))), MAVI, 230,
                 son=K01_T - 0.05)


@functools.lru_cache(None)
def sokak_gece():
    F = sokak_spr().copy()
    F[..., :3] *= 0.35
    b5.gece_tonu(F, 0.85)
    return F


def s_sokak_avci(t, n):
    F = sokak_gece().copy()
    atmos.sis(F, t, 1100, 1500, (90, 100, 130), 0.3, 8, 6, 100)
    kayip = ramp(t, SABIT - 0.05, SABIT + 0.5)
    a = (1 - kayip) * (0.8 + 0.2 * (math.sin(t * 31) > -0.5))
    hata_avcisi(F, t, 600, 1380, 0.5, a, 11)
    im = post(F, n)
    im = kamera(im, 1.04 + 0.08 * ramp(t, AVCI_T, K01_T), 600, 1100)
    if SABIT - 0.05 <= t < SABIT + 0.4:
        im = glitch(im, int(t * 30), 0.9 * (1 - ramp(t, SABIT, SABIT + 0.4)))
    im = yuzen_yazi(im, t, SABIT + 0.05, 540, 900, "HEDEF KAYBEDİLDİ", (170, 210, 255), 54, None, 1.2)
    return ui(im, t, panel=s03_panel(t))


def s_k01(t, n):
    F = demirci_yakin_bg().copy()
    F[..., :3] *= 0.75
    i = aktif(t, ["K01"])
    P = K3.poz("dinlen", govde=1 + math.sin(t * 2.0), boyun=-2, bas=-2)
    kayra_yakin(F, t, i, "sakin", (0.85, -0.05), P=P, isik=(210, 160, 130), ni=(1080, 1100, ATES, 0.35, 1100),
                kolye=True, karanlik=0.08)
    gx, gy = gogus(470, 1440, 1.75, P)
    han.isik_parla(F, gx, gy, 60, (120, 180, 255), 0.4)
    im = post(F, n)
    im = kamera(im, 1.02 + 0.04 * ramp(t, K01_T, MEZAR), 480, 780)
    return ui(im, t)


# ---------------------------------------------------------------- 3) mezarlık: haydut yol gösterir
P_BAGLI = dict(K3.poz("dur", f_omuz=-34, f_dirsek=46, b_omuz=-30, b_dirsek=50, el_f="yumruk", el_b="yumruk"),
               kilic=None)


def bagli(P, faz=None):
    Q = dict(K3.yuru(faz) if faz is not None else P_BAGLI)
    Q.update(f_omuz=-34, f_dirsek=46, b_omuz=-30, b_dirsek=50, el_f="yumruk", el_b="yumruk", kilic=None)
    return Q


def ip_ciz(F, x, y, s, P, ters):
    ex, ey = K3.nokta(x, y, s, P, "el_f", ters)

    def f(c):
        for k in range(3):
            KG.elips(c, ex, ey - 6 * s + k * 9 * s, 26 * s, 7 * s)
            c.set_source_rgba(0.55, 0.45, 0.3, 1); c.set_line_width(5 * s); c.stroke()
        c.move_to(ex, ey + 10 * s); c.curve_to(ex - 40 * s, ey + 120 * s, ex - 160 * s, ey + 60 * s, ex - 300 * s, ey + 90 * s)
        c.set_source_rgba(0.5, 0.4, 0.26, 1); c.set_line_width(5 * s); c.stroke()
    cairo(F, f)


def s_mezar(t, n):
    if H01_CU <= t < K02_CU:
        return s_h01(t, n)
    if t >= K02_CU:
        return s_k02(t, n)
    F = mezarlik_spr("tumsek").copy()
    mezar_ortam(F, t)
    karga_suru(F, t, MEZAR + 1.3)
    # ikisi parmaklık kapısından girer: önde bağlı haydut, arkada fenerli Kayra
    tk = t - MEZAR
    s = 0.6
    hx = lerp(140, 420, ease(ramp(t, MEZAR, H01_CU)))
    kx = hx - 230
    PH = bagli(None, tk / 1.2) if t < H01_CU - 0.4 else bagli(None)
    kisi(F, t, hx, 1560 - 514 * s, s, PH, "korku", "duz", (0.9, 0.1), goz_kirp(t, 5), ters=True, hay=0.0,
         ni=(kx + 80, 1250, FENER_R, 0.5, 700))
    PK = K3.yuru(tk / 1.2) if t < H01_CU - 0.4 else K3.poz("dinlen")
    PK = dict(PK, kilic=None)
    kisi(F, t, kx, 1560 - 514 * s, s, PK, "kararli", "duz", (0.9, -0.1), goz_kirp(t, 4),
         ni=(kx + 80, 1250, FENER_R, 0.5, 700), nefes=2.4)
    fx, fy = K3.nokta(kx, 1560 - 514 * s, s, PK, "el_f", True)
    cairo(F, lambda c: fener_ciz(c, fx, fy + 70 * s, s, t))
    fener_isik(F, t, fx, fy + 70 * s, 0.9, 420)
    G = _sis_on()
    F[..., :3] = F[..., :3] * (1 - G[..., 3:4] * 0.6) + G[..., :3] * 0.6
    im = bitir(F, n, 0.6, 540, 1200)
    im = kamera(im, 1.08 + 0.05 * ramp(t, MEZAR, H01_CU), 420, 1250)
    im = vflas(im, t, MEZAR, 0.25, 0.3, (190, 200, 255))
    return ui(im, t)


def s_h01(t, n):
    F = yakin_bg(mezarlik_spr("tumsek"), KX_M - 300, 1000, 560, 9)
    mezar_ortam(F, t, 0.2)
    i = aktif(t, ["H01"])
    P = dict(P_BAGLI, govde=4 + math.sin(t * 2.5), boyun=-4, bas=-10 if t < wt("H01", 3) else 8)
    s = 1.75
    x, y = bas_ile(P, (600, 760), s, False)
    kisi(F, t, x, y, s, P, "korku", konus(i, t, "o", "duz") if i else "titrek", (-0.6, 0.6) if t < wt("H01", 3) else (-0.9, -0.1),
         goz_kirp(t, 5), ters=False, hay=0.0, zemin=False, ni=(200, 900, FENER_R, 0.32, 900), nefes=1.6)
    im = bitir(F, n, 0.6, 600, 800)
    im = kamera(im, 1.0 + 0.07 * ramp(t, H01_CU, K02_CU), 600, 800)
    return ui(im, t)


def kurek_ciz(c, p0, p1, s=1.0, kan=0.0):
    """Kürek: tahta sap p0 -> p1, ucunda demir ağız."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; nx, ny = -uy, ux
    c.move_to(*p0); c.line_to(*p1); c.set_source_rgba(0.36, 0.24, 0.14, 1); c.set_line_width(14 * s); c.stroke()
    c.move_to(*p0); c.line_to(*p1); c.set_source_rgba(0.6, 0.45, 0.3, 0.5); c.set_line_width(4 * s); c.stroke()
    bx, by = p1
    c.move_to(bx + nx * 34 * s, by + ny * 34 * s)
    c.line_to(bx + nx * 30 * s + ux * 110 * s, by + ny * 30 * s + uy * 110 * s)
    c.line_to(bx + ux * 140 * s, by + uy * 140 * s)
    c.line_to(bx - nx * 30 * s + ux * 110 * s, by - ny * 30 * s + uy * 110 * s)
    c.line_to(bx - nx * 34 * s, by - ny * 34 * s); c.close_path()
    han.fill(c, (82, 80, 80), lw=2 * s)
    c.move_to(bx + nx * 20 * s + ux * 20 * s, by + ny * 20 * s + uy * 20 * s)
    c.line_to(bx + nx * 18 * s + ux * 100 * s, by + ny * 18 * s + uy * 100 * s)
    c.set_source_rgba(0.85, 0.85, 0.9, 0.35); c.set_line_width(3 * s); c.stroke()
    KG.elips(c, bx + ux * 90 * s, by + uy * 90 * s, 26 * s, 16 * s)
    c.set_source_rgba(0.2, 0.14, 0.1, 0.8); c.fill()                       # çamur


def s_k02(t, n):
    F = yakin_bg(mezarlik_spr("tumsek"), KX_M - 340, 1000, 600, 9)
    mezar_ortam(F, t, 0.2)
    i = aktif(t, ["K02"])
    sap = ease(ramp(t, KAZ - 0.35, KAZ))
    P = K3.poz("dinlen", govde=2 + 10 * sap, boyun=-6, bas=-14 + 8 * sap, f_omuz=40 + 30 * sap, f_dirsek=70 - 40 * sap,
               el_f="yumruk", kilic=None)
    s = 1.75
    x, y = bas_ile(P, (440, 720), s)
    kisi(F, t, x, y, s, P, "kararli", konus(i, t, "o", "duz") if i else "duz", (0.5, 0.7), goz_kirp(t, 5),
         zemin=False, ni=(900, 1000, FENER_R, 0.32, 1000), nefes=2.0)
    ex, ey = K3.nokta(x, y, s, P, "el_f", True)
    cairo(F, lambda c: kurek_ciz(c, (ex - 30, ey - 220), (ex + 60, ey + 420 + 60 * sap), 1.6))
    if t >= KAZ:
        cairo(F, lambda c: [(KG.daire(c, ex + 120 + k * 17, 1520 - 300 * (t - KAZ) * (1 + k % 3) + 900 * (t - KAZ) ** 2, 6),
                             c.set_source_rgba(0.22, 0.16, 0.12, 1), c.fill()) for k in range(8)])
    im = bitir(F, n, 0.6, 480, 800)
    im = kamera(im, 1.02 + 0.05 * ramp(t, K02_CU, KAZI), 480, 800, *sarsinti(t, KAZ, 0.2, 8))
    return ui(im, t)


# ---------------------------------------------------------------- 4) kazı: önden + yukarıdan, derinleşir
def derinlik(t):
    return 0.3 + 0.7 * ease(ramp(t, KAZI - 0.6, TABUT))


def kazi_ust(F, t, d, kapak=0.0, darbe=None):
    """Yukarıdan çukur: toprak duvarlar perspektifte, dipte (d=1) tabut kapağı.
    kapak: 0 kapalı .. 1 kenara kaymış (içi boş)."""
    cx, cy = 540, 980
    ust = (cx - 420, cy - 620, cx + 420, cy + 620)                       # çukur ağzı
    ic = 0.82 - 0.36 * d                                                 # dip ölçeği
    bw, bh = 420 * ic, 620 * ic
    alt = (cx - bw, cy - bh + 60 * d, cx + bw, cy + bh + 60 * d)

    def f(c):
        c.rectangle(0, 0, W, H); c.set_source_rgb(0.08, 0.07, 0.07); c.fill()   # çevre zemin (ot)
        r = random.Random(5)
        for _ in range(500):
            x, y = r.uniform(0, W), r.uniform(0, H)
            c.move_to(x, y); c.line_to(x + r.uniform(-6, 6), y + r.uniform(-14, 14))
            v = r.uniform(0.05, 0.14); c.set_source_rgba(v, v * 1.15, v, 1); c.set_line_width(2); c.stroke()
        # 4 duvar
        for (a, b, c2, d2, v) in (((ust[0], ust[1]), (ust[2], ust[1]), (alt[2], alt[1]), (alt[0], alt[1]), 0.2),
                                  ((ust[2], ust[1]), (ust[2], ust[3]), (alt[2], alt[3]), (alt[2], alt[1]), 0.15),
                                  ((ust[2], ust[3]), (ust[0], ust[3]), (alt[0], alt[3]), (alt[2], alt[3]), 0.1),
                                  ((ust[0], ust[3]), (ust[0], ust[1]), (alt[0], alt[1]), (alt[0], alt[3]), 0.17)):
            c.move_to(*a); c.line_to(*b); c.line_to(*c2); c.line_to(*d2); c.close_path()
            g = KG.cairo.LinearGradient(a[0], a[1], (c2[0] + d2[0]) / 2, (c2[1] + d2[1]) / 2)
            g.add_color_stop_rgb(0, v * 1.5, v * 1.1, v * 0.8); g.add_color_stop_rgb(1, v * 0.5, v * 0.36, v * 0.28)
            c.set_source(g); c.fill()
        rr = random.Random(9)
        for _ in range(300):                                            # toprak dokusu: taş, kök
            f_ = rr.random(); x = lerp(ust[0], ust[2], rr.random()); y = lerp(ust[1], ust[3], rr.random())
            x = lerp(x, cx + (x - cx) * ic, f_); y = lerp(y, cy + (y - cy) * ic + 60 * d * f_, f_)
            KG.elips(c, x, y, rr.uniform(2, 7), rr.uniform(2, 5)); c.set_source_rgba(0.06, 0.04, 0.03, 0.8); c.fill()
        for k in range(6):                                              # kökler
            x0 = lerp(ust[0], ust[2], rr.random()); c.move_to(x0, ust[1] + 10)
            c.curve_to(x0 + 30, ust[1] + 80, x0 - 20, ust[1] + 140, x0 + 10, ust[1] + 200 * (0.5 + d))
            c.set_source_rgba(0.22, 0.15, 0.1, 1); c.set_line_width(4); c.stroke()
        # dip
        c.rectangle(alt[0], alt[1], alt[2] - alt[0], alt[3] - alt[1])
        c.set_source_rgb(0.1 - 0.05 * d, 0.07 - 0.035 * d, 0.05 - 0.025 * d); c.fill()
        if d > 0.9:
            # tabut (dipte): gövde + kapak
            x0, y0, x1, y1 = alt[0] + 40, alt[1] + 40, alt[2] - 40, alt[3] - 40
            c.move_to(x0 + 50, y0); c.line_to(x1 - 50, y0); c.line_to(x1, y0 + 160); c.line_to(x1 - 40, y1)
            c.line_to(x0 + 40, y1); c.line_to(x0, y0 + 160); c.close_path()
            han.fill(c, (70, 46, 30), lw=3)
            # iç: boş, yırtık astar, toprak
            ins = 26
            c.move_to(x0 + 50 + ins, y0 + ins); c.line_to(x1 - 50 - ins, y0 + ins); c.line_to(x1 - ins, y0 + 160)
            c.line_to(x1 - 40 - ins, y1 - ins); c.line_to(x0 + 40 + ins, y1 - ins); c.line_to(x0 + ins, y0 + 160); c.close_path()
            c.set_source_rgb(0.14, 0.11, 0.1); c.fill()
            r2 = random.Random(2)
            for k in range(7):                                          # yırtık astar: sarkan kumaş şeritleri
                px = r2.uniform(x0 + 50, x1 - 70); py = r2.uniform(y0 + 40, y1 - 160)
                L = r2.uniform(80, 200); w0 = r2.uniform(18, 34); e = r2.uniform(-25, 25)
                c.move_to(px, py); c.line_to(px + w0, py)
                for j in range(1, 6):
                    c.line_to(px + w0 + e * j / 5 + r2.uniform(-6, 6), py + L * j / 5)
                c.line_to(px + e + w0 * 0.3, py + L + 14)
                for j in range(5, 0, -1):
                    c.line_to(px + e * j / 5 + r2.uniform(-6, 6), py + L * j / 5)
                c.close_path(); c.set_source_rgba(0.62, 0.58, 0.5, 0.8); c.fill_preserve()
                c.set_source_rgba(0.2, 0.16, 0.12, 0.8); c.set_line_width(2); c.stroke()
            for k in range(30):                                         # içeri dökülen toprak
                KG.daire(c, r2.uniform(x0 + 40, x1 - 40), r2.uniform(y0 + 40, y1 - 40), r2.uniform(3, 10))
                c.set_source_rgba(0.2, 0.14, 0.1, 0.9); c.fill()
            for k in range(4):                                          # iç yan duvarda tırnak izleri
                bx = x1 - 52 - k * 10
                c.move_to(bx, y0 + 200); c.line_to(bx - 6, y0 + 320)
                c.set_source_rgba(0.08, 0.05, 0.04, 0.9); c.set_line_width(4); c.stroke()
            # kapak (kayar)
            kx = (x1 - x0 + 120) * ease(kapak)
            ka = 0.35 * ease(kapak)
            c.save(); c.translate((x0 + x1) / 2 + kx, (y0 + y1) / 2); c.rotate(ka)
            hw, hh = (x1 - x0) / 2, (y1 - y0) / 2
            c.move_to(-hw + 50, -hh); c.line_to(hw - 50, -hh); c.line_to(hw, -hh + 160); c.line_to(hw - 40, hh)
            c.line_to(-hw + 40, hh); c.line_to(-hw, -hh + 160); c.close_path()
            han.fill(c, (96, 66, 42), lw=3)
            for j in range(1, 5):                                       # tahta ayrımı
                yy = -hh + j * (2 * hh) / 5
                c.move_to(-hw + 20, yy); c.line_to(hw - 20, yy); c.set_source_rgba(0.2, 0.12, 0.07, 0.9); c.set_line_width(3); c.stroke()
            for j in range(16):
                KG.daire(c, rr.uniform(-hw + 40, hw - 40), rr.uniform(-hh + 20, hh - 20), rr.uniform(3, 9))
                c.set_source_rgba(0.2, 0.14, 0.1, 0.9); c.fill()
            c.restore()
        # ağız kenarı: ot sarkar
        c.rectangle(ust[0], ust[1], ust[2] - ust[0], ust[3] - ust[1])
        c.set_source_rgba(0.02, 0.02, 0.02, 1); c.set_line_width(8); c.stroke()
    cairo(F, f)


def s_kazi(t, n):
    d = derinlik(t)
    seg = int((t - KAZI) / 0.85)
    if seg % 2 == 1:                                                     # yukarıdan: kürek iner, toprak kalkar
        F = np.zeros((H, W, 4), np.float32); F[..., 3] = 1
        kazi_ust(F, t, d)
        faz = ((t - KAZI) % 0.85) / 0.85
        dal = math.sin(faz * math.pi)
        cx, cy = 540, 980
        cairo(F, lambda c: kurek_ciz(c, (760 + 80 * dal, 1900), (600 + 30 * dal, 1300 - 260 * dal - 60 * d), 2.2))
        if faz > 0.5:
            q = (faz - 0.5) / 0.5
            cairo(F, lambda c: [(KG.daire(c, 560 + k * 30 - 80, 1150 - 600 * q + k * 10, 14 + 40 * q),
                                 c.set_source_rgba(0.2, 0.14, 0.1, 1 - q * 0.5), c.fill()) for k in range(6)])
        fener_isik(F, t, 150, 300, 1.0, 700)
        cairo(F, lambda c: fener_ciz(c, 150, 330, 1.2, t))
        im = bitir(F, n, 0.55, 540, 980)
        im = kamera(im, 1.04 + 0.06 * d, 540, 980, *sarsinti(t, KAZI + 0.85 * seg + 0.85 * 0.45, 0.2, 6))
        return ui(im, t)
    # önden: Kayra çukurda (her kazışta biraz daha derin), toprak omzundan savrulur
    F = mezarlik_spr("cukur").copy()
    F = yakin_bg(F, KX_M - 330, 1000, 660, 6)
    mezar_ortam(F, t, 0.25)
    faz = ((t - KAZI) % 0.85) / 0.85
    kaldir = math.sin(faz * math.pi)
    P = K3.poz("egil", govde=30 - 34 * kaldir, f_omuz=10 + 110 * kaldir, f_dirsek=40 - 20 * kaldir,
               b_omuz=0 + 100 * kaldir, b_dirsek=50, el_f="yumruk", el_b="yumruk", kilic=None, dy=80)
    s = 1.3
    zemin_y = 1450
    x = 470
    y = zemin_y - 340 * s + (60 + 300 * d) * s
    kisi(F, t, x, y, s, P, "kararli", "dis" if kaldir > 0.6 else "duz", (0.6, 0.7 - kaldir), False, zemin=False,
         ni=(150, 900, FENER_R, 0.3, 1100), nefes=0.9)
    ef, eb = K3.nokta(x, y, s, P, "el_f", True), K3.nokta(x, y, s, P, "el_b", True)
    dx, dy = ef[0] - eb[0], ef[1] - eb[1]
    cairo(F, lambda c: kurek_ciz(c, (eb[0] - dx * 0.6, eb[1] - dy * 0.6), (ef[0] + dx * 0.8, ef[1] + dy * 0.8), 1.3))
    if kaldir > 0.5:                                                     # savrulan toprak
        q = (faz - 0.25) * 2
        cairo(F, lambda c: [(KG.daire(c, ef[0] + 60 + 300 * q + k * 22, ef[1] - 80 - 200 * q + 500 * q * q + k * 8,
                                      8 + k % 3 * 4), c.set_source_rgba(0.2, 0.14, 0.1, 1), c.fill()) for k in range(9)])

    def on(c):                                                           # çukurun ön kenarı (beli keser)
        c.move_to(0, zemin_y); c.curve_to(300, zemin_y - 20, 700, zemin_y + 10, W, zemin_y - 10); c.line_to(W, H)
        c.line_to(0, H); c.close_path()
        g = KG.cairo.LinearGradient(0, zemin_y, 0, H)
        g.add_color_stop_rgb(0, 0.24, 0.17, 0.12); g.add_color_stop_rgb(0.15, 0.12, 0.08, 0.06)
        g.add_color_stop_rgb(1, 0.03, 0.02, 0.02)
        c.set_source(g); c.fill()
        r = random.Random(1)
        for _ in range(90):
            KG.daire(c, r.uniform(0, W), r.uniform(zemin_y, zemin_y + 300), r.uniform(3, 12))
            c.set_source_rgba(0.09, 0.06, 0.04, 0.9); c.fill()
    cairo(F, on)
    cairo(F, lambda c: fener_ciz(c, 110, 700, 1.1, t))
    fener_isik(F, t, 110, 700, 0.45, 650)
    im = bitir(F, n, 0.55, 480, 900)
    im = kamera(im, 1.03, 500, 950, *sarsinti(t, KAZI + 0.85 * seg + 0.4, 0.2, 5))
    return ui(im, t)


# ---------------------------------------------------------------- 5) tabut: boş
def s_tabut(t, n):
    F = np.zeros((H, W, 4), np.float32); F[..., 3] = 1
    kapak = ramp(t, ACIL0, ACIL1)
    kazi_ust(F, t, 1.0, kapak)
    if t < ACIL0 + 0.2:                                                  # kürek kapağa çarpar / kanırtır
        dal = 1 - ease(ramp(t, TABUT, TOK)) + 0.3 * ease(ramp(t, TOK + 0.1, ACIL0))
        cairo(F, lambda c: kurek_ciz(c, (820, 1900), (700 - 60 * dal, 1260 - 300 * dal), 2.2))
        if 0 <= t - TOK < 0.4:                                           # tahta kıymıkları
            q = (t - TOK) / 0.4
            cairo(F, lambda c: [(KG.daire(c, 680 + math.cos(k) * 260 * q, 1220 + math.sin(k) * 200 * q - 200 * q, 5),
                                 c.set_source_rgba(0.45, 0.32, 0.2, 1 - q), c.fill()) for k in range(12)])
    fl = 1.0 + 0.1 * math.sin(t * 13)
    fener_isik(F, t, 180, 300, fl, 800)
    cairo(F, lambda c: fener_ciz(c, 180, 330, 1.2, t))
    # ışık kapağın açıldığı yere düşer; gerisi zifiri
    yy, xx = np.ogrid[0:H, 0:W]
    m = np.exp(-(((xx - 520) / 560.0) ** 2 + ((yy - 980) / 760.0) ** 2))
    F[..., :3] *= (0.25 + 0.75 * m)[..., None]
    im = bitir(F, n, 0.6, 540, 980)
    z = 1.02 + 0.25 * ease(ramp(t, ACIL1, KAPAK))
    im = kamera(im, z, 540, 1000, *sarsinti(t, TOK, 0.25, 12))
    return ui(im, t)


@functools.lru_cache(None)
def kapak_ic_spr():
    """Kapağın içi yakın plan: tahta damarı, derin tırnak oyukları, kopmuş tırnak, kurumuş kan."""
    def f(c):
        c.rectangle(0, 0, W, H); c.set_source_rgb(0.34, 0.24, 0.16); c.fill()
        r = random.Random(8)
        for j in range(5):                                              # tahtalar
            y0 = j * H / 5
            c.rectangle(0, y0, W, H / 5); c.set_source_rgb(0.32 + r.uniform(-0.03, 0.03), 0.22, 0.14); c.fill()
            c.move_to(0, y0); c.line_to(W, y0); c.set_source_rgb(0.08, 0.05, 0.03); c.set_line_width(6); c.stroke()
            for k in range(24):                                         # damar
                yy = y0 + r.uniform(10, H / 5 - 10)
                c.move_to(0, yy)
                for x in range(0, W + 60, 60):
                    c.line_to(x, yy + 6 * math.sin(x * 0.01 + k))
                c.set_source_rgba(0.18, 0.12, 0.07, 0.35); c.set_line_width(r.uniform(1, 3)); c.stroke()
            KG.elips(c, r.uniform(100, 980), y0 + H / 10, 22, 12); c.set_source_rgba(0.15, 0.09, 0.05, 0.8); c.fill()
        # tırnak oyukları: dörtlü, kavisli, derin (gölge + açık kıymık kenarı)
        for k in range(14):
            x0 = r.uniform(80, 900); y0 = r.uniform(250, 1650); a = r.uniform(-0.5, 0.5); L = r.uniform(160, 380)
            for j in range(4):
                ox = j * 26
                c.move_to(x0 + ox, y0)
                c.curve_to(x0 + ox + 20 * a, y0 + L * 0.3, x0 + ox + 60 * a, y0 + L * 0.7, x0 + ox + 90 * a, y0 + L - j * 18)
                c.set_source_rgba(0.06, 0.03, 0.02, 0.95); c.set_line_width(9 - j); c.stroke()
                c.move_to(x0 + ox + 4, y0)
                c.curve_to(x0 + ox + 4 + 20 * a, y0 + L * 0.3, x0 + ox + 4 + 60 * a, y0 + L * 0.7, x0 + ox + 4 + 90 * a, y0 + L - j * 18)
                c.set_source_rgba(0.75, 0.6, 0.42, 0.45); c.set_line_width(2); c.stroke()
            if r.random() < 0.5:                                        # kurumuş kan
                KG.elips(c, x0 + 40, y0 + L * 0.8, 30, 12); c.set_source_rgba(0.28, 0.04, 0.04, 0.6); c.fill()
        c.save(); c.translate(610, 1010); c.rotate(0.4)                  # kopmuş tırnak, oyuğa saplı
        KG.elips(c, 0, 0, 16, 10); c.set_source_rgb(0.86, 0.76, 0.66); c.fill_preserve()
        c.set_source_rgba(0.3, 0.1, 0.08, 1); c.set_line_width(2); c.stroke()
        c.restore()
    return KG.ciz(f)


def s_kapak(t, n):
    F = kapak_ic_spr().copy()
    u = ramp(t, KAPAK, TIRNAK)
    lx = lerp(900, 380, ease(u)); ly = lerp(400, 1150, ease(u))           # fener ışığı yüzeyde gezinir
    yy, xx = np.ogrid[0:H, 0:W]
    m = np.exp(-(((xx - lx) / 380.0) ** 2 + ((yy - ly) / 420.0) ** 2))
    F[..., :3] *= (0.22 + 0.95 * m)[..., None] * np.array([1.05, 0.9, 0.75], np.float32)
    im = bitir(F, n, 0.6, lx, ly, grade=False)
    im = kamera(im, 1.08 + 0.12 * ease(u), 560, 1000 + 40 * math.sin(t * 0.7))
    return ui(im, t)


# ---------------------------------------------------------------- 6) tırnaklar: "benim"
def el_ciz(c, x, y, s, t, titre=1.0):
    """Büyük, avucu dönük sol el: kırık, topraklı tırnaklar; bilekte Kayra'nın bandajı."""
    tr = titre * 2.5 * math.sin(t * 37)
    ten = (226 / 255, 178 / 255, 142 / 255)
    c.save(); c.translate(x + tr, y); c.scale(s, s)
    # bilek + bandaj
    c.rectangle(-90, 150, 180, 420)
    c.set_source_rgb(*[v * 0.9 for v in ten]); c.fill()
    for k in range(5):
        c.move_to(-95, 220 + k * 50); c.line_to(95, 200 + k * 50); c.line_to(95, 236 + k * 50); c.line_to(-95, 256 + k * 50)
        c.close_path(); c.set_source_rgba(0.88, 0.84, 0.76, 1); c.fill_preserve()
        c.set_source_rgba(0.4, 0.34, 0.28, 0.8); c.set_line_width(2); c.stroke()
    KG.elips(c, 0, 230, 40, 26); c.set_source_rgba(0.45, 0.08, 0.08, 0.6); c.fill()     # kanamış
    # avuç
    c.move_to(-120, 160); c.curve_to(-150, 40, -140, -60, -110, -110); c.line_to(110, -120)
    c.curve_to(150, -40, 140, 80, 100, 160); c.close_path()
    g = KG.cairo.RadialGradient(0, 0, 20, 0, 0, 200)
    g.add_color_stop_rgb(0, *ten); g.add_color_stop_rgb(1, *[v * 0.75 for v in ten])
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(0.3, 0.18, 0.12, 1); c.set_line_width(3); c.stroke()
    for p in ([(-80, 60), (0, 20), (90, 40)], [(-60, 120), (20, 90)]):          # avuç çizgileri
        c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]
        c.set_source_rgba(0.55, 0.35, 0.25, 0.7); c.set_line_width(3); c.stroke()
    # parmaklar (kıvrık, titrek) + tırnaklar
    for k, (fx, L, a) in enumerate(((-90, 190, -0.18), (-30, 230, -0.05), (30, 220, 0.05), (88, 180, 0.16))):
        kiv = 0.15 + 0.08 * math.sin(t * 2 + k)
        c.save(); c.translate(fx, -110); c.rotate(a)
        c.move_to(-26, 0); c.curve_to(-28, -L * 0.6, -18, -L, 0, -L); c.curve_to(18, -L, 28, -L * 0.6, 26, 0); c.close_path()
        c.set_source_rgb(*ten); c.fill_preserve(); c.set_source_rgba(0.3, 0.18, 0.12, 1); c.set_line_width(3); c.stroke()
        for j in (0.35, 0.65):
            c.move_to(-18, -L * j); c.curve_to(-6, -L * j - 6, 6, -L * j - 6, 18, -L * j)
            c.set_source_rgba(0.55, 0.35, 0.25, 0.7); c.set_line_width(2.5); c.stroke()
        # tırnak: kırık uç + altı kara toprak + kurumuş kan
        c.move_to(-17, -L + 54); c.curve_to(-18, -L + 10, -10, -L + 2, 0, -L + 2); c.curve_to(10, -L + 2, 18, -L + 10, 17, -L + 54)
        c.close_path(); c.set_source_rgb(0.86, 0.74, 0.64); c.fill_preserve()
        c.set_source_rgba(0.35, 0.2, 0.15, 1); c.set_line_width(2); c.stroke()
        c.move_to(-16, -L + 14); c.line_to(-6, -L + 22); c.line_to(2, -L + 10); c.line_to(10, -L + 24); c.line_to(16, -L + 14)
        c.line_to(16, -L + 6); c.line_to(-16, -L + 6); c.close_path()
        c.set_source_rgb(0.12, 0.07, 0.05); c.fill()
        if k in (1, 3):
            KG.elips(c, 4, -L + 32, 10, 8); c.set_source_rgba(0.4, 0.05, 0.05, 0.7); c.fill()
        c.restore()
    # başparmak
    c.save(); c.translate(-130, 60); c.rotate(-0.9)
    c.move_to(-26, 0); c.curve_to(-28, -100, -16, -150, 0, -150); c.curve_to(16, -150, 28, -100, 26, 0); c.close_path()
    c.set_source_rgb(*ten); c.fill_preserve(); c.set_source_rgba(0.3, 0.18, 0.12, 1); c.set_line_width(3); c.stroke()
    c.move_to(-16, -110); c.curve_to(-16, -144, 16, -144, 16, -110); c.close_path(); c.set_source_rgb(0.12, 0.07, 0.05); c.fill()
    c.restore()
    c.restore()


def s_tirnak(t, n):
    if EL_CU <= t < EL_SON:
        F = yakin_bg(mezarlik_spr("cukur"), KX_M - 260, 1100, 520, 14)
        F[..., :3] *= 0.6
        u = ease(ramp(t, EL_CU, EL_SON))
        cairo(F, lambda c: el_ciz(c, 540, 1080 - 60 * u, 1.55 + 0.1 * u, t))
        F[..., :3] *= 0.72
        fener_isik(F, t, 60, 600, 0.3, 700)
        im = bitir(F, n, 0.6, 540, 900)
        im = kamera(im, 1.0 + 0.06 * u, 540, 900)
        return ui(im, t)
    F = yakin_bg(mezarlik_spr("cukur"), KX_M - 300, 1050, 560, 10)
    mezar_ortam(F, t, 0.2)
    i = aktif(t, ["K05"])
    bak = t >= EL_SON
    P = K3.poz("sok", govde=4, boyun=-2, bas=-12 if not bak else -4, kilic=None)
    s = 1.75
    x, y = bas_ile(P, (470, 740), s)
    if not bak:
        h0 = el(x, y, s, P)
        P = kol_ik(P, x, y, s, (x + 330, y - 520 * s / 1.75))
        P["el_f"] = "acik_yukari"
    kisi(F, t, x, y, s, P, "korku", konus(i, t, "fisilti", "duz") if i else "titrek", (0.9, 0.5) if not bak else (0.8, -0.2),
         goz_kirp(t, 6), zemin=False, ni=(120, 800, FENER_R, 0.36, 1100), nefes=1.0)
    im = bitir(F, n, 0.6, 480, 800)
    im = kamera(im, 1.03 + 0.07 * ramp(t, TIRNAK, H02_T), 480, 800)
    return ui(im, t)


# ---------------------------------------------------------------- 7) haydut: "sen çıktın" + sistem uyarısı
def s_h02(t, n):
    if t >= S04_T:
        return s_s04(t, n)
    F = yakin_bg(mezarlik_spr("cukur"), KX_M - 100, 1000, 560, 10)
    mezar_ortam(F, t, 0.25)
    i = aktif(t, ["H02"])
    geri = ease(ramp(t, wt("H02", 3) - 0.3, S04_T))
    P = dict(P_BAGLI, govde=-8 - 6 * geri, boyun=-6, bas=-6, dy=20 * geri)
    s = 1.75
    x, y = bas_ile(P, (600 + 70 * geri, 760), s, False)
    kisi(F, t, x, y, s, P, "korku", konus(i, t, "fisilti", "duz") if i else "titrek", (-0.9, 0.3), goz_kirp(t, 4),
         ters=False, hay=0.0, zemin=False, ni=(150, 900, FENER_R, 0.32, 1000), nefes=0.8)
    im = bitir(F, n, 0.6, 600, 800)
    im = kamera(im, 1.0 + 0.08 * ramp(t, H02_T, S04_T), 620, 800, *sarsinti(t, wt("H02", 3), 0.3, 6))
    return ui(im, t)


def s_s04(t, n):
    F = yakin_bg(mezarlik_spr("cukur"), KX_M - 300, 1050, 560, 10)
    mezar_ortam(F, t, 0.2)
    P = K3.poz("sok", govde=0, boyun=-2, bas=-2, kilic=None)
    s = 1.75
    x, y = bas_ile(P, (470, 760), s)
    kisi(F, t, x, y, s, P, "korku", "titrek", (0.3, 0.1), goz_kirp(t, 6), zemin=False,
         ni=(120, 800, FENER_R, 0.36, 1100), nefes=0.9)
    im = bitir(F, n, 0.6, 480, 800)
    im = kamera(im, 1.03 + 0.05 * ramp(t, S04_T, ELT), 480, 820)
    gl = 0.5 * (1 - ramp(t, wt("S04", 3), wt("S04", 3) + 0.4)) if t >= wt("S04", 3) - 0.05 else 0.0
    gl = max(gl, 0.25 if (int(t * 7) % 5 == 0) else 0.0)
    if gl > 0:
        im = glitch(im, int(t * 30), gl)
    T1 = (("Uyarı:", 0, 0),)
    T2 = (("Bu", 1, 1), ("bedende", 2, 2), ("2", 3, 3), ("kayıt", 4, 4), ("var.", 5, 5))
    pl = panel("S04", t, 1300, "⚠  SİSTEM  ⚠", ((T1, 46, (255, 120, 110)), (T2, 50, (255, 255, 255))), KIRMIZI, 230,
               son=ELT - 0.05)
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 8) el kendi kendine kalkar: "Bu beden... benim."
def s_el(t, n):
    F = yakin_bg(mezarlik_spr("cukur"), KX_M - 300, 1050, 560, 11)
    F[..., :3] *= 0.85
    mezar_ortam(F, t, 0.2)
    y01 = t >= Y01_T
    i = aktif(t, ["Y01"])
    P = K3.poz("sok" if not y01 else "dinlen", govde=2, boyun=-4 + 6 * ramp(t, Y01_T, KIZIL), bas=-14 if not y01 else 6,
               kilic=None)
    s = 1.75
    x, y = bas_ile(P, (470, 760), s)
    kalk = ease(ramp(t, ELT + 0.1, Y01_T))                               # el kendiliğinden kalkar
    h0 = el(x, y, s, P)
    hed = (x + 300, y - 380)
    P = kol_ik(P, x, y, s, (lerp(h0[0], hed[0], kalk) + 4 * math.sin(t * 23) * (1 - kalk),
                            lerp(h0[1], hed[1], kalk)))
    P["el_f"] = "acik_yukari" if t < KIZIL + 0.6 else "yumruk"
    ifade = "korku" if not y01 else "kararli"
    agiz = konus(i, t, "o", "duz") if i else ("titrek" if not y01 else "duz")
    bak = (0.7, -0.6) if not y01 else (-0.1, 0.0)
    kisi(F, t, x, y, s, P, ifade, agiz, bak, goz_kirp(t, 7) and not y01, zemin=False,
         ni=(120, 800, FENER_R, 0.36, 1100), nefes=1.4)
    if t >= KIZIL - 0.1:                                                 # gözde kızıl parıltı (eski Kayra)
        gx, gy = K3.nokta(x, y, s, P, "goz", True)
        a = ramp(t, KIZIL - 0.1, KIZIL + 0.3)
        han.isik_parla(F, gx, gy, 10, (255, 40, 30), 1.1 * a)
        han.isik_parla(F, gx, gy, 38, (255, 30, 30), 0.25 * a)
    im = bitir(F, n, 0.65, 480, 800)
    z = 1.03 + 0.06 * ramp(t, ELT, Y01_T) if not y01 else 1.1 + 0.12 * ease(ramp(t, Y01_T, S05_T))
    cy = 820 if not y01 else 760
    im = kamera(im, z, 480 if not y01 else 470, cy)
    if t >= SENK90 - 0.05:
        im = glitch(im, int(t * 30), 0.8 * (1 - ramp(t, SENK90, SENK90 + 0.4)))
        im = vflas(im, t, SENK90, 0.4, 0.25, (190, 120, 255))
    elif y01 and int(t * 9) % 7 == 0:
        im = glitch(im, int(t * 30), 0.3)
    pl = None
    if t >= C["S05"][0] - 0.05:
        T1 = (("Senkronizasyon:", 0, 0),)
        T2 = (("%91", 2, 2) if t < SENK90 else ("%90", 2, 2),)
        pl = panel("S05", t, 1300, "◆  SENKRONİZASYON  ◆", ((T1, 42, (255, 255, 255)), (T2, 60, MOR)), MOR, 230,
                   son=END - 0.05)
    return ui(im, t, 1 - ramp(t, END - 0.4, END), panel=pl)


def s_bitis(t, n):
    return bitis_karti(t, n, END, "Bedenin sahibi kim?", None)


dizi.SAHNE[:] = [
    (0.0, M["once"], s_soguk),
    (FBK, HOOK, s_fb),
    (HOOK, MEZAR, s_demirci),
    (MEZAR, KAZI, s_mezar),
    (KAZI, TABUT, s_kazi),
    (TABUT, KAPAK, s_tabut),
    (KAPAK, TIRNAK, s_kapak),
    (TIRNAK, H02_T, s_tirnak),
    (H02_T, ELT, s_h02),
    (ELT, END, s_el),
    (END, TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
