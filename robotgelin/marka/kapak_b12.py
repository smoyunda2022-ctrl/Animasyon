"""12. bölüm Reels kapağı: solda donmuş Mehmet (soğuk mavi), sağda Lina'da ısınan kaynana (sıcak turuncu)."""
import sys, os, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_pro as KP
import kapak_b2 as K2
import cairo
from PIL import ImageFilter
sp = importlib.util.spec_from_file_location("bolum12", os.path.join(os.path.dirname(HERE), "b12", "bolum.py"))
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
    g = cairo.LinearGradient(0, 0, W, 0)                               # sol soğuk, sağ sıcak
    g.add_color_stop_rgba(0, 0.25, 0.55, 1, 0.55); g.add_color_stop_rgba(0.45, 0.4, 0.6, 1, 0.25)
    g.add_color_stop_rgba(0.6, 1, 0.5, 0.15, 0.25); g.add_color_stop_rgba(1, 1, 0.4, 0.1, 0.5)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    B.kirag(c, 1.0)
    vin = cairo.RadialGradient(540, 1100, 450, 540, 1100, 1350)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.05, 0.03, 0.12, 0.8)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


def karakterler():
    s = KP.yuzey(); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0, "agiz": 0.0}, **k)  # noqa: E731
    dl = st(ifade="bos", bak=(-0.5, 0.1), eller={"sol": (-150, 330), "sag": (150, 330)})
    B.isitici_lina(c, 830, 1300, 0.95, dl, 0.4, 1.0)
    dn = st(ifade="gulumse_kapali", bak=(0.9, 0.1), kizar=0.55, eller={"sol": (60, 200), "sag": (-60, 200)})
    KN = M.KARAKTER["nazife"]

    def on(cc):
        B.battaniye(cc, 0, 0, 1.0, 0)
    dn["on_ciz"] = on
    M.kisi(c, 640, 1330, 0.95, "nazife", dn, 0.4)
    dm = st(ifade="panik", oval=True, agiz=0.55, bak=(0.2, -0.1), eller={"sol": (95, 150), "sag": (-95, 150)},
            el_sol="yumruk", el_sag="yumruk")
    dm = B.kol_onde(dm, "mehmet_buz")
    M.kisi(c, 330, 1330, 1.35, "mehmet_buz", dm, 0.4)
    B.buhar_nefes(c, 330 + 80, 1330 - 88 * 1.35, 0.35, 1.0)
    return s


def yap(yol):
    s = arka_plan(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(KP.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    B.kar(c, 0.7, 0.9, 30, 11)
    c.save(); c.translate(300, 1000); c.rotate(-0.06)                    # termometre etiketi
    yuv(c, -130, -46, 260, 92, 46); c.set_source_rgba(*hx("#2a8cff", 0.95)); c.fill()
    B.yazi(c, "12°C", 0, 18, 58, "#ffffff", 0)
    c.restore()
    c.save(); c.translate(840, 930); c.rotate(0.06)
    yuv(c, -170, -46, 340, 92, 46); c.set_source_rgba(*hx("#ff5a14", 0.95)); c.fill()
    B.yazi(c, "ISITMA MODU", 0, 16, 44, "#ffffff", 0)
    c.restore()
    KP.parilti(c)
    KP.logo(c); K2.serit(c, "KOMBİYİ KAPATTI!"); K2.rozet(c, "12")
    KP.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B12.png"))
    yap(os.path.join(HERE, "kapak_B12.jpg"))
