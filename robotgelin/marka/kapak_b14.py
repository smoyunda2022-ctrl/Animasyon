"""14. bölüm Reels kapağı: Mehmet'in göbeği patlamak üzere, düğme uçuyor; kaynana tencerelerle. 'OĞLUM ZAYIFLAMIŞ!'"""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum14", os.path.join(os.path.dirname(HERE), "b14", "bolum.py"))
B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
M = B.M
hx, elips, yuv, dol = M.hx, M.elips, M.yuv, M.dol
K, W, H = KP.K, KP.W, KP.H


def arka_plan():
    m = B.mekan_yuzey("salon", False)
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    c.set_source_surface(m, -300, 0); c.paint()
    im = KP.pil(s).filter(ImageFilter.GaussianBlur(6 * K))
    s = KP.cairo_of(im); c = cairo.Context(s); c.scale(K, K)
    vin = cairo.RadialGradient(540, 1050, 420, 540, 1050, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.08, 0.05, 0.02, 0.75)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


MX, MY, MS = 640, 1180, 1.32


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    dn = st(ifade="gulumse", sirit=1.0, bak=(0.7, -0.2), bas_aci=5,
            eller={"sol": (-98, 240), "sag": (98, 240)}, el_sol="acik", el_sag="acik")
    M.kisi(c, 250, 1300, 1.2, "nazife", dn, 0.4)
    B.tencere_yigin(c, 250, 1300 + 1.2 * 330, 0.48, 0.4, 3)
    K_ = M.KARAKTER["mehmet"]; K_["_gobek"] = 1.0; K_["_dugme_yok"] = True
    dm = st(ifade="panik", oval=True, agiz=0.7, kizar=1.0, bak=(0, -0.1),
            eller={"sol": (-190, 320), "sag": (190, 340)}, el_sol="acik", el_sag="acik")
    M.kisi(c, MX, MY, MS, "mehmet", dm, 0.4)
    K_["_gobek"] = 0.0; K_["_dugme_yok"] = False
    B.ter(c, MX + 175, MY - 250, 0.3, 1.0)
    B.ter(c, MX - 215, MY - 220, 0.7, 0.9)
    return s


def dugme(c, x, y, r):
    for k in range(4):                                         # hız çizgileri
        c.move_to(x - r * 0.6 + k * 22, y + r * 1.4); c.line_to(x - r * 1.4 + k * 26, y + r * 3.4)
        c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(7); c.set_line_cap(1); c.stroke()
    c.save(); c.translate(x, y); c.rotate(0.4)
    elips(c, 0, 0, r, r); dol(c, "#e9dcc0", 6)
    for dx, dy in ((-0.3, -0.3), (0.3, 0.3), (-0.3, 0.3), (0.3, -0.3)):
        elips(c, dx * r, dy * r, 0.12 * r, 0.12 * r); c.set_source_rgba(0, 0, 0, 0.6); c.fill()
    c.restore()


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    by = MY + MS * B.dugme_y(1.0)
    dugme(c, 935, 900, 62)
    c.save(); c.translate(860, 1250); c.rotate(-0.06)
    yuv(c, -140, -46, 280, 92, 46); c.set_source_rgba(*hx("#e0262b", 0.95)); c.fill()
    B.yazi(c, "+4 KG", 0, 16, 50, "#ffffff", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "OĞLUM ZAYIFLAMIŞ!"); K2.rozet(c, "14")
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B14.png"))
    yap(os.path.join(HERE, "kapak_B14.jpg"))
