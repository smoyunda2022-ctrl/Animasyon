"""17. bölüm Reels kapağı: kaynana oğlunun maaşını sorguluyor, sorgu lambası Lina'da, pasta %55 kaynananın payı. 'MAAŞ SORGUSU!'"""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cairo
import numpy as np
from PIL import Image, ImageFilter
sp = importlib.util.spec_from_file_location("bolum17", os.path.join(os.path.dirname(HERE), "b17", "bolum.py"))
B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
M = B.M
hx, elips, yuv, dol = M.hx, M.elips, M.yuv, M.dol

K, W, H = 2, 1080, 1920


class KP:
    """kapak_pro / kapak_b2 yardımcılarının B1 ses dosyalarından bağımsız kopyası."""
    K, W, H = K, W, H

    @staticmethod
    def yuzey():
        return cairo.ImageSurface(cairo.FORMAT_ARGB32, W * K, H * K)

    @staticmethod
    def pil(s):
        a = np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1)).copy()
        return Image.fromarray(a[..., [2, 1, 0, 3]], "RGBA")

    @staticmethod
    def cairo_of(im):
        a = np.array(im.convert("RGBA"))[..., [2, 1, 0, 3]].copy()
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, im.width, im.height)
        np.ndarray((im.height, im.width, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))[:] = a
        s.mark_dirty(); return s

    @staticmethod
    def golge(s, dx=0, dy=26, blur=16, a=0.28):
        im = KP.pil(s); al = im.split()[3].filter(ImageFilter.GaussianBlur(blur * K))
        sh = Image.new("RGBA", im.size, (40, 5, 15, 0)); sh.putalpha(al.point(lambda v: int(v * a)))
        out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (dx * K, dy * K))
        return KP.cairo_of(out)

    @staticmethod
    def parilti(c):
        for x, y, r in ((960, 1000, 30), (1010, 1110, 18), (930, 1160, 14), (110, 1060, 20)):
            c.save(); c.translate(x, y)
            c.move_to(0, -r); c.curve_to(r * 0.15, -r * 0.15, r * 0.15, -r * 0.15, r, 0)
            c.curve_to(r * 0.15, r * 0.15, r * 0.15, r * 0.15, 0, r)
            c.curve_to(-r * 0.15, r * 0.15, -r * 0.15, r * 0.15, -r, 0)
            c.curve_to(-r * 0.15, -r * 0.15, -r * 0.15, -r * 0.15, 0, -r)
            c.set_source_rgba(1, 1, 1, 0.95); c.fill(); c.restore()

    @staticmethod
    def logo(c):
        B.logo(c)


class K2:
    @staticmethod
    def serit(c, t):
        c.save(); c.translate(540, 808); c.rotate(-0.045)
        c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(74)
        e = c.text_extents(t); w = e.x_advance + 90
        for dx, dy, renk in ((10, 12, "#0a2f5a"), (0, 0, "#1572e8")):
            c.move_to(-w / 2 + dx - 30, -64 + dy); c.line_to(w / 2 + dx + 30, -64 + dy)
            c.line_to(w / 2 + dx, 30 + dy); c.line_to(-w / 2 + dx, 30 + dy); c.close_path()
            c.set_source_rgba(*hx(renk)); c.fill()
        c.move_to(-e.x_advance / 2, 2); c.text_path(t)
        c.set_source_rgba(*hx("#061a33")); c.set_line_width(10); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*hx("#ffe14a")); c.fill()
        c.restore()

    @staticmethod
    def rozet(c, no):
        c.save(); c.translate(138, 600); c.rotate(-0.2); c.scale(0.8, 0.8)
        n = 16
        for k in range(n * 2):
            r = 112 if k % 2 == 0 else 96
            a = k * math.pi / n
            (c.move_to if k == 0 else c.line_to)(r * math.cos(a), r * math.sin(a))
        c.close_path(); c.set_source_rgba(*hx("#ffe14a")); c.fill_preserve()
        c.set_source_rgba(*hx("#2a0610")); c.set_line_width(8); c.stroke()
        c.select_font_face("DejaVu Sans", 0, 1)
        for t, y, b in (("BÖLÜM", -8, 34), (no, 58, 76)):
            c.set_font_size(b); e = c.text_extents(t); c.move_to(-e.x_advance / 2, y); c.set_source_rgba(*hx("#c0102a")); c.show_text(t)
        c.restore()



def arka_plan():
    m = B.mekan_yuzey("mutfak", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -300, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(6 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    vin = cairo.RadialGradient(540, 1050, 420, 540, 1050, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.02, 0.04, 0.12, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    dn = st(ifade="kizgin", agiz=0.6, bak=(0.9, 0.2), bas_aci=-4,
            eller={"sol": (-98, 240), "sag": (200, 20)}, el_sol="acik", el_sag="acik")
    M.kisi(c, 250, 1260, 1.25, "nazife", dn, 0.4)
    dl = st(ifade="gulumse", bak=(-0.8, 0.1), eller={"sol": (-75, 200), "sag": (75, 200)}, el_sol="acik", el_sag="acik")
    M.kisi(c, 860, 1280, 1.15, "lina", dl, 0.4)
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    B.sorgu_isigi(c, 860, 0.30, 0.4)
    # maaş zarfı ve kaynanaya akan paralar
    B.maas_zarfi(c, 600, 1010, 1.0, 0.1, 1.0, "MAAŞ")
    for i, (px, py, rot) in enumerate(((520, 1090, 0.5), (440, 1160, 1.4), (370, 1240, 2.2))):
        B.para(c, px, py, 0.8 - 0.08 * i, rot, 1.0)
    # pasta: %55 kaynananın payı
    B.pasta(c, 540, 1690, 190, [(30, "#3b82f6"), (15, "#f5b301"), (10, "#ec4899")], "#475569")
    B.yazi(c, "%55", 540, 1725, 110, "#ffffff", 14)
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "MAAŞ SORGUSU!"); K2.rozet(c, "17")
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B17.png"))
    yap(os.path.join(HERE, "kapak_B17.jpg"))
