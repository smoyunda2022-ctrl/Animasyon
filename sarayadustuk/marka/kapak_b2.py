"""1520'de Uyandık – 2. bölüm Reels kapağı (4K: 2160x3840): saray mutfağı, aşçıbaşı ve aşçı kılığındaki kankalar."""
import os, sys, math, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import kapak_b1 as K1
import cairo
from PIL import Image, ImageFilter, ImageEnhance
sp = importlib.util.spec_from_file_location("bolum2", os.path.join(KOK, "b2", "bolum.py"))
B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
O, M = K1.O, K1.M
K, W, H = K1.K, K1.W, K1.H


def arka():
    im = Image.open(os.path.join(KOK, "leonardo", "bg08.jpg")).resize((W * K, H * K), Image.LANCZOS)
    im = ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(3 * K))).enhance(0.85)
    s = K1.yuzey_of(im); c = cairo.Context(s); c.scale(K, K)
    g = cairo.RadialGradient(540, 1150, 60, 540, 1150, 1000)
    g.add_color_stop_rgba(0, 1, 0.75, 0.4, 0.5); g.add_color_stop_rgba(1, 1, 0.5, 0.15, 0)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    for k in range(30):
        a = k * 2 * math.pi / 30
        c.move_to(540, 1150); c.arc(540, 1150, 2200, a, a + 0.06); c.close_path(); c.set_source_rgba(1, 0.9, 0.7, 0.07); c.fill()
    B.buhar(c, 540, 1500, 0.4, 6, 0.4, 1.6)
    vin = cairo.RadialGradient(540, 1050, 500, 540, 1050, 1400)
    vin.add_color_stop_rgba(0, 0, 0, 0, 0); vin.add_color_stop_rgba(1, 0.1, 0.03, 0.02, 0.85)
    c.rectangle(0, 0, W, H); c.set_source(vin); c.fill()
    return s


def karakterler():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * K, H * K); c = cairo.Context(s); c.scale(K, K)
    st = lambda **k: dict({"kirp": False, "bob": 0}, **k)  # noqa: E731
    da = st(ifade="kizgin", bak=(0, 0.2), agiz=0.95, konus=True, vis="A", eller={"sol": (-160, 300), "sag": (190, -60)})
    B.kepceli(da, aci=0.35)
    O.kisi(c, 540, 1360, 1.2, "ascibasi", B.ofke(da, 0.5), 0.5)
    O.kisi(c, 230, 1580, 1.1, "emre_a", st(ifade="panik", bak=(0.5, -0.3), oval=True, agiz=0.9,
                                           eller={"sol": (-150, 60), "sag": (150, 60)}, el_sol="acik", el_sag="acik"), 0.5)
    O.kisi(c, 860, 1590, 1.1, "burak_a", st(ifade="gulumse", bak=(-0.4, -0.2), agiz=0.5,
                                            eller={"sol": (-125, 300), "sag": (150, 120)}, el_sag="acik"), 0.5)

    return s


def yap(yol):
    s = arka(); c = cairo.Context(s)
    kr = karakterler()
    c.set_source_surface(K1.golge(kr), 0, 0); c.paint()
    c.set_source_surface(kr, 0, 0); c.paint()
    c.scale(K, K)
    K1.logo(c); K1.serit(c, "HÜNKÂR'IN MUTFAĞINDA!"); K1.rozet(c, "2")
    K1.pil(s).convert("RGB").save(yol, quality=95)


if __name__ == "__main__":
    yap(os.path.join(HERE, "kapak_B2.png"))
    yap(os.path.join(HERE, "kapak_B2.jpg"))
