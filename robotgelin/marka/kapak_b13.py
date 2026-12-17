"""13. bölüm Reels kapağı: kaynana kirli eldiven parmağını havaya kaldırıyor, Lina şaşkın. 'PARMAK TESTİ!'"""
import sys, os, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum13", os.path.join(os.path.dirname(HERE), "b13", "bolum.py"))
B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
M = B.M
hx, elips, yuv = M.hx, M.elips, M.yuv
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


EL = (590, 760)


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    dl = st(ifade="saskin", oval=True, agiz=0.45, bak=(-0.6, -0.4), eller={"sol": (-150, 300), "sag": (150, 300)})
    M.kisi(c, 820, 1330, 1.05, "lina", dl, 0.4)
    nx, ny, ns = 360, 1290, 1.4
    dn = st(ifade="gulumse", bak=(0.6, -0.5), bas_aci=6,
            eller={"sol": (-128, 380), "sag": ((EL[0] - nx) / ns, (EL[1] - ny) / ns)}, el_sag="isaret")
    B.ELDIVEN["kir"] = 1.0
    M.kisi(c, nx, ny, ns, "nazife_e", B.kol_onde(dn, "nazife_e"), 0.4)
    B.ELDIVEN["kir"] = 0.0
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    B.toz_bulut(c, 580, 860, 60, 0.5, 1.0)
    elips(c, 580, 880, 62, 62); c.set_source_rgba(1, 0.15, 0.15, 0.95); c.set_line_width(9); c.stroke()
    c.save(); c.translate(800, 990); c.rotate(0.06)
    yuv(c, -175, -46, 350, 92, 46); c.set_source_rgba(*hx("#e0262b", 0.95)); c.fill()
    B.yazi(c, "TOZ VAR MI?", 0, 16, 46, "#ffffff", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "PARMAK TESTİ!"); K2.rozet(c, "13")
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B13.png"))
    yap(os.path.join(HERE, "kapak_B13.jpg"))
