"""Giriş denemeleri: bölümdeki seslerle 3 farklı kanca (3-4 sn)."""
import os, sys, math, subprocess
import cairo
import bolum as B
from bolum import M, S, W, H, ramp, ease, yazi, yuv, hx, fx, vox, BASLA, bosluk

B.skor_tabela = lambda *a, **k: None          # denemede skor tabelası yok
OUT = os.path.join(B.HERE, "render", "kanca_test"); os.makedirs(OUT, exist_ok=True)


def slam(c, t, t1, t2, dy=0):
    for (metin, yy, renk, t0, zemin, boy) in (("OĞLUM ÇİN'DEN", 1440 + dy, "#ffffff", t1, "#111111", 64),
                                             ("ROBOT GELİN ALDI!", 1545 + dy, "#ffe14a", t2, "#d4142a", 72)):
        if t < t0:
            continue
        p = ease(ramp(t, t0, t0 + 0.09))
        sc = 2.6 - 1.6 * p
        for fazs in (0, 1):
            c.save(); c.translate(540, yy); c.rotate(-0.035 if renk != "#ffffff" else 0.02); c.scale(sc, sc)
            if fazs == 0:
                c.select_font_face("DejaVu Sans", 0, 1); c.set_font_size(boy)
                gen = c.text_extents(metin).x_advance + 50
                yuv(c, -gen / 2, -boy * 0.95, gen, boy * 1.35, 14); c.set_source_rgba(*hx(zemin, min(1, p * 1.5))); c.fill()
            else:
                yazi(c, metin, 0, boy * 0.12, boy, renk, 0, min(1, p * 1.5))
            c.restore()
        if t < t0 + 0.1:
            c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.4 * (1 - (t - t0) / 0.1)); c.fill()


def L04_1():
    return bosluk()["L04"][0][0]


# varyant: (ad, süre, [(yerel başlangıç, yerel bitiş, global başlangıç)], slam1, slam2, ses listesi)
def varyantlar():
    n3 = BASLA["N03"]; n1 = BASLA["N01"]; l4 = BASLA["L04"]; n5 = BASLA["N05"]; l5 = BASLA["L05"]
    s5 = bosluk()["N05"][0][0]
    return {
        "A_ciglik": (3.55, [(0, 3.55, n3 - 0.02)], 0.75, 1.5,
                     [("ses", "N03", 0.02, 1.0), ("fx", "sprey", 0.0, 0.5), ("fx", "crash_zoom", 0.0, 0.4),
                      ("fx", "tespih", 0.35, 0.5), ("fx", "gulme_buyuk", 3.0, 0.6)]),
        "B_ne_bicim_gelin": (1.8 + L04_1() + 0.5, [(0, 1.8, n1 - 0.02), (1.8, 9, l4 - 0.02, "duello")], 0.25, 1.9,
                             [("ses", "N01", 0.02, 1.0), ("fx", "crash_zoom", 0.0, 0.5), ("fx", "western", 1.75, 0.5),
                              ("sesp", "L04", 1.82, 1.0), ("fx", "seyirci_ooo", 1.8 + L04_1() + 0.05, 0.6)]),
        "C_kirmizi_goz": (s5 + 0.1 + B.sure("L05") + 0.4, [(0, s5 + 0.1, n5 - 0.02), (s5 + 0.1, 9, l5 - 0.02)], 0.3, 0.6,
                          [("sesp", "N05", 0.02, 1.15), ("fx", "kamera_kayit", 0.0, 0.4),
                           ("ses", "L05", s5 + 0.12, 1.2), ("fx", "korku_sting", s5 + 0.47, 0.55),
                           ("fx", "seyirci_gasp", s5 + 0.7, 0.4)]),
    }


AKTIF = os.environ.get("KANCA_AD", "")


def kare(tl):
        ad = AKTIF
        dur, parcalar, t1, t2, sesler = varyantlar()[ad]
        sahne = None
        for a, b, g, *x in parcalar:
            if a <= tl < b:
                T = g + (tl - a); sahne = x[0] if x else None; t_a = a
        if sahne == "duello":                     # Lina'nın cevabı: bölünmüş ekran düello
            s = M.yuzey(); c = cairo.Context(s)
            c.save(); B.c_duello(c, T); c.restore()
            B.altyazi(c, T); B.filigran(c)
            if tl - t_a < 0.12:
                c.rectangle(0, 0, W, H); c.set_source_rgba(1, 1, 1, 0.5 * (1 - (tl - t_a) / 0.12)); c.fill()
        else:
            s = B.kare(T); c = cairo.Context(s)
        slam(c, tl, t1, t2, 70 if ad.startswith("C") else 0)
        return s


def yap(ad):
    dur, parcalar, t1, t2, sesler = varyantlar()[ad]

    m = B.Miks2(dur)
    for tur, k, t0, g in sesler:
        if tur == "fx":
            m.put(m.sfx, fx(k), t0, g)
        elif tur == "ses":
            m.ses(vox(k), t0, g)
        else:                                       # sesp: yalnız ilk parça
            x = vox(k); n = int((bosluk()[k][0][0] + 0.05) * S.SR)
            m.ses(x[:n], t0, g)
    for tg in (t1, t2):
        m.put(m.sfx, fx("bas_vurus"), tg - 0.01, 0.55)
    ses = os.path.join(OUT, ad + ".wav"); m.yaz(ses)
    ham = os.path.join(OUT, "_" + ad + ".mp4")
    M.render(kare, dur, ham, None, is_say=4)
    cik = os.path.join(OUT, ad + ".mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-i", ses, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", cik], check=True)
    os.remove(ham); os.remove(ses)
    print(cik, round(dur, 2))


if __name__ == "__main__":
    if AKTIF:
        yap(AKTIF)
    else:
        for ad in varyantlar():
            subprocess.run([sys.executable, __file__], env=dict(os.environ, KANCA_AD=ad), check=True)
