"""Gece Bekçisi ortak çizim: Cemil karakteri, mezarlık öğeleri, ışık/karanlık yardımcıları."""
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TD = os.path.join(HERE, "..", "tupludamat")
sys.path.insert(0, TD)
import motor as M  # noqa: E402
from motor import W, H, hx, dol, kont, elips, yuv, koyu, ease, ramp, kisi  # noqa: E402,F401

FILIGRAN = "@gecebekcisimezarda"

M.KARAKTER["cemil"] = dict(ten="#e6b993", sac="#1c1410", sacstil="emre", ust="#4a5a3c", ust_tip="kapsonlu",
                           goz="#3e2a1a", kadin=False, bere="#7a2630", yanak=0.0)
M.KARAKTER["hayri"] = dict(ten="#c9a88a", sac="#bdb6ab", sacstil="riza", ust="#3b3530", ust_tip="hirka",
                           goz="#2a2018", kadin=False, biyik=True, bere="#2e2a26")

_sac_on_eski = M._sac_on


def _sac_on(c, K, t):
    _sac_on_eski(c, K, t)
    b = K.get("bere")
    if b:
        # yün bere: kaşların üstünde biter, kıvrık kenar
        c.move_to(-122, -228); c.curve_to(-132, -360, 132, -360, 122, -228); c.close_path(); dol(c, b)
        for k in range(7):
            x = -84 + k * 28
            c.move_to(x * 0.8, -325 + abs(k - 3) * 5); c.line_to(x * 1.02, -250)
            c.set_source_rgba(*koyu(b, 0.7)); c.set_line_width(4); c.stroke()
        elips(c, 0, -352, 24, 18); dol(c, koyu(b, 0.9))
        yuv(c, -128, -258, 256, 42, 18); dol(c, koyu(b, 0.85))
        for k in range(9):
            x = -108 + k * 27
            c.move_to(x, -252); c.line_to(x, -222); c.set_source_rgba(*koyu(b, 0.6)); c.set_line_width(3); c.stroke()


M._sac_on = _sac_on


# ================================================================ gökyüzü / mezarlık
def gok(c, x0=0, y0=0, w=W, h=H, ufuk=1200):
    g = cairo.LinearGradient(0, y0, 0, ufuk)
    g.add_color_stop_rgb(0, *hx("#05071a")[:3]); g.add_color_stop_rgb(0.6, *hx("#111a3e")[:3]); g.add_color_stop_rgb(1, *hx("#26305c")[:3])
    c.rectangle(x0, y0, w, h); c.set_source(g); c.fill()
    rng = np.random.default_rng(3)
    for _ in range(90):
        x, y = rng.uniform(x0, x0 + w), rng.uniform(y0, ufuk - 200); r = rng.uniform(1, 3)
        elips(c, x, y, r, r); c.set_source_rgba(1, 1, 1, rng.uniform(0.3, 0.8)); c.fill()


def ay(c, x, y, r, t=0.0):
    for k, a in ((4.5, 0.05), (2.8, 0.08), (1.7, 0.14)):
        g = cairo.RadialGradient(x, y, r * 0.8, x, y, r * k)
        g.add_color_stop_rgba(0, 0.8, 0.86, 1, a); g.add_color_stop_rgba(1, 0.8, 0.86, 1, 0)
        c.arc(x, y, r * k, 0, 2 * math.pi); c.set_source(g); c.fill()
    elips(c, x, y, r, r); c.set_source_rgb(*hx("#eef1ff")[:3]); c.fill()
    for dx, dy, rr in ((-0.3, -0.2, 0.18), (0.25, 0.15, 0.24), (-0.1, 0.4, 0.12), (0.35, -0.35, 0.1)):
        elips(c, x + dx * r, y + dy * r, rr * r, rr * r); c.set_source_rgba(0.75, 0.79, 0.92, 0.6); c.fill()


def servi(c, x, y, h, w=None, renk="#070a16"):
    """Selvi ağacı silueti (taban x,y)."""
    w = w or h * 0.16
    c.move_to(x, y - h)
    for k in range(12):
        u = (k + 1) / 12
        ww = w * math.sin(min(1, u * 1.25) * math.pi / 2) * (1 - 0.15 * u)
        c.line_to(x + ww * (1 if k % 2 == 0 else 0.86), y - h + h * u)
    c.line_to(x + w * 0.12, y); c.line_to(x - w * 0.12, y)
    for k in range(12, 0, -1):
        u = k / 12
        ww = w * math.sin(min(1, u * 1.25) * math.pi / 2) * (1 - 0.15 * u)
        c.line_to(x - ww * (1 if k % 2 == 0 else 0.86), y - h + h * u)
    c.close_path(); c.set_source_rgba(*hx(renk)); c.fill()


def mezar_tasi(c, x, y, s, tip=0, renk="#5d6478", yazi=None, isik=0.0):
    """tip 0: oval taş, 1: sarıklı şahide, 2: düz dikdörtgen, 3: eğik eski taş."""
    c.save(); c.translate(x, y); c.scale(s, s)
    if tip == 3:
        c.rotate(0.12)
    if tip == 1:
        c.move_to(-38, 0); c.line_to(-34, -230); c.line_to(34, -230); c.line_to(38, 0); c.close_path(); dol(c, renk, 5)
        elips(c, 0, -250, 50, 34); dol(c, koyu(renk, 1.12) if False else renk, 5)
        for k in range(3):
            c.move_to(-46, -262 + k * 12); c.curve_to(-15, -250 + k * 12, 15, -275 + k * 12, 46, -258 + k * 12)
            c.set_source_rgba(*koyu(renk, 0.7)); c.set_line_width(3); c.stroke()
        elips(c, 0, -290, 20, 16); dol(c, renk, 4)
    elif tip == 2:
        c.rectangle(-70, -200, 140, 200); dol(c, renk, 5)
    else:
        c.move_to(-80, 0); c.line_to(-80, -170); c.curve_to(-80, -260, 80, -260, 80, -170); c.line_to(80, 0); c.close_path()
        dol(c, renk, 5)
    # yaşlanma lekeleri
    rng = np.random.default_rng(int(x * 7 + y) % 999)
    for _ in range(5):
        elips(c, rng.uniform(-50, 50), rng.uniform(-180, -20), rng.uniform(6, 14), rng.uniform(4, 9))
        c.set_source_rgba(0.1, 0.12, 0.18, 0.25); c.fill()
    if yazi:
        c.select_font_face("DejaVu Serif", 0, 1)
        for k, (s_, fs, yy) in enumerate(yazi):
            c.set_font_size(fs); e = c.text_extents(s_)
            c.move_to(-e.x_advance / 2 + 1.5, yy + 1.5); c.set_source_rgba(1, 1, 1, 0.18); c.show_text(s_)
            c.move_to(-e.x_advance / 2, yy); c.set_source_rgba(0.08, 0.08, 0.12, 0.92); c.show_text(s_)
    c.restore()


def toprak_yigini(c, x, y, w, h, renk="#2a2219"):
    c.move_to(x - w / 2, y); c.curve_to(x - w * 0.35, y - h, x + w * 0.35, y - h, x + w / 2, y); c.close_path()
    dol(c, renk, 4)
    rng = np.random.default_rng(int(x) % 77)
    for _ in range(18):
        px, py = rng.uniform(x - w * 0.4, x + w * 0.4), rng.uniform(y - h * 0.7, y - 6)
        elips(c, px, py, rng.uniform(4, 9), rng.uniform(3, 6)); c.set_source_rgba(0.08, 0.06, 0.05, 0.6); c.fill()


def sis(c, y, t, a=0.35, kalin=180):
    for k in range(3):
        off = (t * (14 + k * 6) + k * 300) % 600
        for j in range(-1, 4):
            x = j * 600 - off
            g = cairo.RadialGradient(x + 300, y + k * 40, 10, x + 300, y + k * 40, kalin * 2)
            g.add_color_stop_rgba(0, 0.7, 0.75, 0.9, a * (0.5 - k * 0.12)); g.add_color_stop_rgba(1, 0.7, 0.75, 0.9, 0)
            c.rectangle(x - 200, y - kalin * 2 + k * 40, 1000, kalin * 4); c.set_source(g); c.fill()


# ================================================================ ışık
def karanlik(c, isiklar=(), koniler=(), taban=0.86, renk=(0.01, 0.015, 0.05)):
    """Ekran koordinatında karanlık maske; isiklar: (x,y,r,a); koniler: (x,y,aci,yay,boy,a)."""
    ms = cairo.ImageSurface(cairo.FORMAT_A8, W, H); mc = cairo.Context(ms)
    mc.set_source_rgba(0, 0, 0, taban); mc.paint()
    mc.set_operator(cairo.OPERATOR_DEST_OUT)
    for x, y, r, a in isiklar:
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, 0, 0, 0, min(a, 1)); g.add_color_stop_rgba(0.55, 0, 0, 0, min(a, 1) * 0.6); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        mc.set_source(g); mc.paint()
    for x, y, aci, yay, boy, a in koniler:
        mc.save(); mc.move_to(x, y); mc.arc(x, y, boy, aci - yay, aci + yay); mc.close_path(); mc.clip()
        g = cairo.RadialGradient(x, y, 0, x, y, boy)
        g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(0.7, 0, 0, 0, a * 0.8); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        mc.set_source(g); mc.paint(); mc.restore()
    c.set_source_rgb(*renk); c.mask_surface(ms, 0, 0)


def isik_parla(c, x, y, r, renk=(1, 0.85, 0.5), a=0.3):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *renk, a); g.add_color_stop_rgba(1, *renk, 0)
    c.save(); c.set_operator(cairo.OPERATOR_ADD); c.arc(x, y, r, 0, 2 * math.pi); c.set_source(g); c.fill(); c.restore()


def koni_parla(c, x, y, aci, yay, boy, a=0.22, renk=(1, 0.9, 0.6)):
    c.save(); c.set_operator(cairo.OPERATOR_ADD)
    c.move_to(x, y); c.arc(x, y, boy, aci - yay, aci + yay); c.close_path()
    g = cairo.RadialGradient(x, y, 0, x, y, boy)
    g.add_color_stop_rgba(0, *renk, a); g.add_color_stop_rgba(1, *renk, 0)
    c.set_source(g); c.fill(); c.restore()


def fener(c, x, y, aci, s=1.0):
    """El feneri gövdesi (dünya koordinatı), aci: ışığın yönü."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s, s)
    yuv(c, -70, -17, 90, 34, 10); dol(c, "#2c2f36", 4)
    c.move_to(20, -17); c.line_to(50, -27); c.line_to(50, 27); c.line_to(20, 17); c.close_path(); dol(c, "#3d424c", 4)
    elips(c, 50, 0, 7, 27); dol(c, "#fff6c8", 3)
    c.restore()


def yuz_isik(c, x, y, r, a=0.35):
    """Fenerden alttan vuran sıcak yüz ışığı (ADD)."""
    isik_parla(c, x, y, r, (1, 0.78, 0.45), a)


def hayalet(c, x, y, s, a, t, agiz_acik=0.0):
    """Uzun siyah saçlı, çökük gözlü soluk kadın; y: boyun. Kesik kesik titrer."""
    if a <= 0.01:
        return
    r = np.random.default_rng(int(t * 30) + 11)
    tw = r.uniform(-1, 1, 3) * (1.0 if r.random() < 0.35 else 0.25)
    c.save(); c.translate(x + 6 * tw[0] * s, y + 4 * tw[1] * s); c.rotate(0.06 * tw[2]); c.scale(s, s)
    c.push_group()
    # beyaz kefen/elbise
    c.move_to(-90, 10); c.curve_to(-120, 200, -150, 480, -175, 720); c.line_to(175, 720)
    c.curve_to(150, 480, 120, 200, 90, 10); c.close_path()
    g = cairo.LinearGradient(0, 0, 0, 720); g.add_color_stop_rgba(0, 0.8, 0.83, 0.86, 1); g.add_color_stop_rgba(1, 0.8, 0.83, 0.86, 0)
    c.set_source(g); c.fill()
    # saçın arka kütlesi
    c.move_to(-120, -170); c.curve_to(-140, -330, 140, -330, 120, -170); c.curve_to(150, 60, 160, 260, 130, 420)
    c.line_to(-130, 420); c.curve_to(-160, 260, -150, 60, -120, -170); c.close_path(); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
    # uzun dar yüz
    c.move_to(0, -290); c.curve_to(95, -290, 92, -120, 60, -30); c.curve_to(35, 30, -35, 30, -60, -30)
    c.curve_to(-92, -120, -95, -290, 0, -290); c.close_path()
    gy = cairo.LinearGradient(0, -290, 0, 30); gy.add_color_stop_rgb(0, 0.66, 0.7, 0.68); gy.add_color_stop_rgb(1, 0.45, 0.5, 0.5)
    c.set_source(gy); c.fill()
    # çökük gözler + akıntı
    for sx in (-1, 1):
        elips(c, sx * 34, -175, 24, 30); c.set_source_rgb(0.0, 0.0, 0.0); c.fill()
        c.move_to(sx * 34 - 6, -150); c.curve_to(sx * 34 - 8, -110, sx * 34 + 2, -90, sx * 34 - 3, -40)
        c.set_source_rgba(0, 0, 0, 0.85); c.set_line_width(6); c.stroke()
        elips(c, sx * 34 + 3, -178, 3.5, 3.5); c.set_source_rgba(1, 1, 1, 0.9); c.fill()
    # gerilmiş ağız
    elips(c, 0, -60, 16 + 8 * agiz_acik, 10 + 46 * agiz_acik); c.set_source_rgb(0.02, 0.0, 0.02); c.fill()
    # yüzün kenarlarına düşen saç (yüzün yarısını örter)
    for sx in (-1, 1):
        c.move_to(sx * 20, -292); c.curve_to(sx * 70, -300, sx * 100, -250, sx * 96, -170)
        c.curve_to(sx * 100, -60, sx * 110, 80, sx * 120, 260); c.line_to(sx * 70, 260)
        c.curve_to(sx * 62, 60, sx * 58, -80, sx * 50, -190); c.curve_to(sx * 42, -250, sx * 30, -270, sx * 20, -292)
        c.close_path(); c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
    for k in (-1, 1):
        c.move_to(k * 8, -285); c.curve_to(k * 14, -200, k * 4, -150, k * 12 + 3 * math.sin(t * 4), -95)
        c.set_source_rgba(0.02, 0.02, 0.03, 0.9); c.set_line_width(4); c.stroke()
    c.pop_group_to_source(); c.paint_with_alpha(a)
    c.restore()


def nefes(c, x, y, t, s=1.0, a=0.5, per=1.6):
    """Soğukta ağızdan çıkan buhar bulutu."""
    u = (t % per) / per
    if u > 0.75:
        return
    for k in range(3):
        v = max(0.0, u - k * 0.08)
        if v <= 0:
            continue
        r = (18 + 70 * v) * s
        al = a * (1 - v / 0.75) * 0.55
        g = cairo.RadialGradient(x + 30 * v * s, y - 70 * v * s, 0, x + 30 * v * s, y - 70 * v * s, r)
        g.add_color_stop_rgba(0, 0.9, 0.93, 1, al); g.add_color_stop_rgba(1, 0.9, 0.93, 1, 0)
        c.arc(x + 30 * v * s, y - 70 * v * s, r, 0, 2 * math.pi); c.set_source(g); c.fill()


def parlayan_goz(c, x, y, s, a=1.0, renk=(1, 0.95, 0.75)):
    if a <= 0.01:
        return
    for sx in (-1, 1):
        isik_parla(c, x + sx * 26 * s, y, 60 * s, renk, 0.35 * a)
        elips(c, x + sx * 26 * s, y, 13 * s, 7 * s); c.set_source_rgba(*renk, a); c.fill()


def gren(c, t, a=0.06):
    rng = np.random.default_rng(int(t * 30) % 1000)
    for _ in range(140):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        c.rectangle(x, y, 2, 2); c.set_source_rgba(1, 1, 1, a * rng.uniform(0.3, 1)); c.fill()


def vinyet(c, a=0.7):
    g = cairo.RadialGradient(W / 2, H / 2, 380, W / 2, H / 2, 1250)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, a)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()


# ================================================================ yaratık yüzü (B10 kapağından)
def sahte_yuz(c, x, y, s, bere=((0.42, 0.1, 0.14), (0.32, 0.07, 0.1), (0.2, 0.03, 0.06)), biyik=False, kar=True):
    """Camın hemen ardındaki yüz (balık gözü: yüz şişkin, alın geniş).
    bere: (ana, kenar, çizgi) renkleri; biyik: Hayri kılığı için gür gri bıyık."""
    ten = (0.72, 0.74, 0.72)
    c.save(); c.translate(x, y); c.scale(s, s)
    # boyun / kapşonlu omuz
    c.move_to(-420, 330); c.curve_to(-300, 250, 300, 250, 420, 330); c.line_to(500, 900); c.line_to(-500, 900); c.close_path()
    c.set_source_rgb(0.18, 0.22, 0.15); c.fill()
    # kulaklar
    for sx in (-1, 1):
        elips(c, sx * 250, 0, 40, 62); c.set_source_rgb(*[v * 0.85 for v in ten]); c.fill_preserve(); kont(c, 5, (0.1, 0.1, 0.1))
    # yüz (aşağı uzamış)
    c.save(); c.scale(1, 1.12)
    elips(c, 0, 10, 245, 270)
    g = cairo.RadialGradient(0, 40, 40, 0, 40, 300)
    g.add_color_stop_rgb(0, *ten); g.add_color_stop_rgb(1, 0.45, 0.5, 0.5)
    c.set_source(g); c.fill_preserve(); kont(c, 6, (0.08, 0.08, 0.08))
    c.restore()
    # damarlar
    rng = np.random.default_rng(4)
    for sx in (-1, 1):
        for k in range(3):
            x0, y0 = sx * (150 + 25 * k), -60 + 60 * k
            c.move_to(x0, y0)
            for j in range(4):
                x0 += sx * rng.uniform(8, 25); y0 += rng.uniform(15, 35)
                c.line_to(x0, y0)
            c.set_source_rgba(0.25, 0.3, 0.4, 0.45); c.set_line_width(3); c.stroke()
    # göz çukurları
    for sx in (-1, 1):
        gg = cairo.RadialGradient(sx * 95, -40, 10, sx * 95, -40, 130)
        gg.add_color_stop_rgba(0, 0.12, 0.02, 0.05, 0.85); gg.add_color_stop_rgba(1, 0.12, 0.02, 0.05, 0)
        c.arc(sx * 95, -40, 130, 0, 6.3); c.set_source(gg); c.fill()
    # gözler: simsiyah, kırmızı iğne ucu bebek
    for sx in (-1, 1):
        gx, gy = sx * 95, -40
        elips(c, gx, gy, 62, 48); c.set_source_rgb(0, 0, 0); c.fill()
        r = cairo.RadialGradient(gx + sx * 6, gy, 0, gx + sx * 6, gy, 70)
        r.add_color_stop_rgba(0, 1, 0.12, 0.05, 0.95); r.add_color_stop_rgba(0.2, 1, 0.1, 0.05, 0.4); r.add_color_stop_rgba(1, 1, 0, 0, 0)
        c.arc(gx + sx * 6, gy, 70, 0, 6.3); c.set_source(r); c.fill()
        elips(c, gx + sx * 6, gy, 8, 8); c.set_source_rgb(1, 0.35, 0.25); c.fill()
        # kanlı gözyaşı
        c.move_to(gx - 10, gy + 42); c.curve_to(gx - 16, gy + 110, gx + 4, gy + 140, gx - 6, gy + 210)
        c.set_source_rgba(0.35, 0.0, 0.02, 0.85); c.set_line_width(9); c.stroke()
    # kaşlar: içe çatık
    for sx in (-1, 1):
        c.move_to(sx * 40, -105); c.line_to(sx * 150, -135)
        c.set_source_rgb(0.08, 0.06, 0.05); c.set_line_width(16); c.set_line_cap(1); c.stroke()
    # burun: cama bastırılmış, yassı
    c.move_to(-6, -20); c.curve_to(-14, 20, -22, 50, -26, 70); c.set_source_rgba(0.2, 0.15, 0.15, 0.5); c.set_line_width(5); c.stroke()
    for sx in (-1, 1):  # çökük burun: iki karanlık yarık
        c.move_to(sx * 6, 78); c.curve_to(sx * 14, 60, sx * 26, 66, sx * 24, 84); c.close_path()
        c.set_source_rgb(0.08, 0.02, 0.03); c.fill()
    # kulaklara uzanan sırıtış
    gw, gy, ac = 225, 150, 95
    c.move_to(-gw, gy - 40); c.curve_to(-gw * 0.5, gy + ac, gw * 0.5, gy + ac, gw, gy - 40)
    c.curve_to(gw * 0.5, gy + ac * 0.3, -gw * 0.5, gy + ac * 0.3, -gw, gy - 40); c.close_path()
    c.set_source_rgb(0.1, 0.0, 0.02); c.fill_preserve(); kont(c, 5, (0.05, 0, 0))
    n = 18
    for i in range(n):  # üst dişler
        px = -gw * 0.86 + i * (1.72 * gw / (n - 1))
        yy = gy + ac * 0.3 - 30 * (abs(px) / gw) ** 2 + 4
        c.move_to(px - 9, yy - 4); c.line_to(px + 9, yy - 4); c.line_to(px, yy + 30 - 10 * abs(px) / gw); c.close_path()
        c.set_source_rgb(0.9, 0.86, 0.72); c.fill()
    for i in range(n - 2):  # alt dişler
        px = -gw * 0.75 + i * (1.5 * gw / (n - 3))
        yy = gy + ac * 0.72 - 30 * (abs(px) / gw) ** 2
        c.move_to(px - 8, yy + 4); c.line_to(px + 8, yy + 4); c.line_to(px, yy - 24); c.close_path()
        c.set_source_rgb(0.85, 0.8, 0.66); c.fill()
    for sx in (-1, 1):  # yırtılmış yanak çizgileri
        c.move_to(sx * gw, gy - 40); c.curve_to(sx * (gw + 20), gy - 80, sx * (gw + 15), gy - 120, sx * (gw - 5), gy - 160)
        c.set_source_rgba(0.35, 0.02, 0.05, 0.8); c.set_line_width(6); c.stroke()
    # saç perçemi + kırmızı bere (karla)
    c.move_to(-235, -150); c.curve_to(-200, -230, 200, -230, 235, -150); c.curve_to(120, -185, -120, -185, -235, -150)
    c.set_source_rgb(0.05, 0.04, 0.03); c.fill()
    c.move_to(-255, -175); c.curve_to(-275, -470, 275, -470, 255, -175); c.close_path()
    c.set_source_rgb(*bere[0]); c.fill_preserve(); kont(c, 6, (0.05, 0.02, 0.02))
    for k in range(9):
        xx = -200 + k * 50
        c.move_to(xx * 0.85, -400 + abs(k - 4) * 12); c.line_to(xx * 1.02, -210)
        c.set_source_rgba(*bere[2], 0.7); c.set_line_width(6); c.stroke()
    yuv(c, -265, -225, 530, 70, 30); c.set_source_rgb(*bere[1]); c.fill_preserve(); kont(c, 5, (0.05, 0.02, 0.02))
    elips(c, 0, -440, 48, 38); c.set_source_rgb(*bere[1]); c.fill()
    if kar:
        for dx, dy, rx in ((-150, -330, 50), (60, -380, 60), (180, -270, 40), (-40, -440, 30)):
            elips(c, dx, dy, rx, rx * 0.4); c.set_source_rgba(0.95, 0.97, 1, 0.9); c.fill()
    if biyik:  # gür, kirli gri bıyık (sırıtışın üstünde)
        c.move_to(-170, 120); c.curve_to(-120, 60, -40, 70, 0, 92); c.curve_to(40, 70, 120, 60, 170, 120)
        c.curve_to(110, 104, 50, 112, 0, 112); c.curve_to(-50, 112, -110, 104, -170, 120); c.close_path()
        c.set_source_rgb(0.62, 0.6, 0.56); c.fill_preserve(); kont(c, 5, (0.1, 0.1, 0.1))
        for k in range(14):
            xx = -150 + k * 23
            c.move_to(xx, 92 + abs(xx) * 0.12); c.line_to(xx * 1.05, 118)
            c.set_source_rgba(0.3, 0.3, 0.28, 0.7); c.set_line_width(3); c.stroke()
    c.restore()


def cam_el(c, x, y, s, aci, sx):
    """Cama bastırılmış avuç: soluk, parmak uçları beyazlamış, uzun kara tırnaklar."""
    c.save(); c.translate(x, y); c.rotate(aci); c.scale(s * sx, s)
    elips(c, 0, 0, 80, 95); c.set_source_rgb(0.62, 0.64, 0.62); c.fill_preserve(); kont(c, 5, (0.08, 0.08, 0.08))
    for k, (fx, ln) in enumerate(((-62, 150), (-25, 185), (15, 190), (52, 165))):
        c.save(); c.translate(fx, -60); c.rotate(-0.12 + k * 0.08)
        yuv(c, -17, -ln, 34, ln, 16); c.set_source_rgb(0.62, 0.64, 0.62); c.fill_preserve(); kont(c, 5, (0.08, 0.08, 0.08))
        elips(c, 0, -ln + 22, 14, 18); c.set_source_rgba(0.85, 0.86, 0.85, 0.9); c.fill()  # bastırılmış uç
        c.move_to(-11, -ln + 6); c.line_to(0, -ln - 55); c.line_to(11, -ln + 6); c.close_path()
        c.set_source_rgb(0.06, 0.04, 0.04); c.fill()
        c.restore()
    c.move_to(80, 20); c.curve_to(140, -10, 160, -60, 150, -110)  # başparmak
    c.set_source_rgb(0.62, 0.64, 0.62); c.set_line_width(34); c.set_line_cap(1); c.stroke()
    c.restore()
