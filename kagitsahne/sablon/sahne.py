"""Bölüm {BOLUM} görüntü: sahneler. Ortak motor: ../motor/dizi.py

python3 sahne.py still <t> ...   -> kontrol/b{n}_<t>.png (render öncesi en kalabalık anları kontrol et)
python3 sahne.py render          -> render/video.mp4 (4 süreç, parça parça)
python3 sahne.py son             -> render/KAYRA_B{n}.mp4 (ses: önce python3 ses_bolum.py)

Bir sahne fonksiyonu (t, n) alır ve hazır kareyi döndürür. Tipik sıra:
  F = arka plan kopyası  ->  ortam(F, t) (huzme + sis)  ->  karakterler (kurt_ciz / kayra_ciz)
  ->  on_ortam(F, t) (ön sis)  ->  post(F, n)  ->  kamera(...)  ->  ui(im, t, panel=...)
Karakter API'si:
  kayra_ciz(F, x, y, ölçek, K3.poz("dur"|"korku"|"kilic"...|K3.kosu(faz)), ifade, agiz, bak, kapali, ter=..., tt=t)
    ifade: sakin | sok | korku | kararli   agiz: konus(id, t, "o"|"bagir"|"fisilti", "duz")
    hiz=-1300: yerinde koşu (arka plan kayarken saç/etek savrulsun)   zemin=False: yer gölgesi yok
  kurt_ciz(F, x, y, ölçek, W3.poz("dur"|"hirla"|"sinsi"|"koklama"|"uluma"|"atil") | W3.yuru(faz) |
           W3.dortnala(faz), ters=..., tt=t)
  Kılıç: K3.poz("kilic_hazir"|"kilic_kaldir"|"kilic"|"kilic_bak") iki elle; karis ile kaldır -> kes.
  Efekt: kan_sicrat(F, t, t0, x, y, yon, adet), P["kilic_kan"]=0..1 bıçakta kan.
Kurallar (CLAUDE.md): güvenli alan x 65-960, y 270-1248; panel açıkken karakter küçük ve yüz panelin
altında; altyazı merkezi y 1150 (otomatik).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "motor"))
sys.path.insert(0, HERE)
import dizi
from dizi import (W, H, FPS, M, C, ramp, ease, lerp, fade_in_out, sw, aktif, goz_kirp, konus, paste, ekle,
                  gozler_spr, kul, post, kan_sicrat, kamera, sarsinti, flas, panel_lay, yaz, tk, ui, kayra_ciz, kurt_ciz,
                  kurt_goz, ortam, on_ortam, orman_pus, odak, bitis_karti, KIRMIZI, MAVI, K3, W3)
from timeline import BOLUM, TOTAL

dizi.AYAR.update(bolum=BOLUM, seviye=2, can=(50, 50), saat=(23, 10, 20), saat_basi=M["forest"],
                 sinema=[(0.0, M["end"])],
                 # python3 sahne.py kapak | fragman  (önce render + son)
                 tanitim=dict(kapak_t=M["forest"] + 1.0, alt_baslik="BÖLÜM ADI",
                              kanca=("Kapak kanca satırı 1", "Kırmızı satır 2"),
                              fragman=[(0.0, M["forest"]), (M["forest"], M["end"])],   # 20-40 sn
                              fragman_yazi=("Fragman üst yazı 1", "satır 2")))


# ---------------------------------------------------------------- 1) kanca
def s_kanca(t, n):
    F = orman_pus().copy()
    ortam(F, t)
    ekle(F, gozler_spr(((180, 1240, 0.8, 1), (880, 1270, 0.9, 0))), 0, 0, ramp(t, 0.0, 0.5))
    x = lerp(1400, 760, ease(ramp(t, 0.2, 2.0)))
    P = W3.yuru(t / 1.2) if t < 2.0 else W3.poz("hirla")
    kurt_ciz(F, x, 1500, 0.8, P, tt=t)
    kurt_goz(F, x, 1500, 0.8, P)
    on_ortam(F, t)
    im = kamera(post(F, n), 1.04, 540, 1100, *sarsinti(t, 2.0, 0.4, 16))
    s, d = C["S01"]
    pa = fade_in_out(t, s, s + d + 0.4, 0.15)
    pl = (panel_lay(600, "⚠  GECE ETKİNLİĞİ  ⚠", ((yaz("S01", t, tk("Uyarı. Gece etkinliği başladı.", 0)), 46,
                                                      (255, 236, 236)),), KIRMIZI, 180), pa) if pa > 0 else None
    return ui(im, t, panel=pl)


# ---------------------------------------------------------------- 2) Kayra konuşur
def s_orman(t, n):
    F = odak(5.0).copy()          # yakın plan: arka plan lens bulanık
    ortam(F, t)
    kul(F, t, 4)
    i = aktif(t, ["K01", "K02"])
    nef = math.sin(t * 2.2)
    P = K3.poz("dinlen", govde=1 + nef, f_omuz=10 + nef * 2, f_dirsek=20)
    agiz = konus(i, t, "o", "duz") if i else "duz"
    bak = sw(t, [(0, (-0.5, 0.1)), (C["K02"][0], (0.4, 0.0))])
    kayra_ciz(F, 560, 1740 + nef * 3, 2.1, P, "kararli", agiz, bak, goz_kirp(t, 1) and agiz == "duz",
              tt=t, zemin=False)
    on_ortam(F, t)
    im = kamera(post(F, n), 1.02 + 0.04 * ramp(t, M["forest"], M["end"]), 560, 760)
    return ui(im, t)


# ---------------------------------------------------------------- bitiş
def s_bitis(t, n):
    return bitis_karti(t, n, M["end"], "Bu gece kim avlanacak?")


dizi.SAHNE[:] = [
    (0.0, M["forest"], s_kanca),
    (M["forest"], M["end"], s_orman),
    (M["end"], TOTAL + 1, s_bitis),
]

if __name__ == "__main__":
    dizi.cli()
