"""KAYRA · 1. Sezon Özeti (Reels).

Önce uret.sh (bölüm sesleri + parca/*.mp4 kesitleri), sonra:
python3 ozet.py still <t>..   -> kontrol/o_<t>.png
python3 ozet.py               -> render/KAYRA_SEZON1_OZET_1x.mp4 + 1,1x KAYRA_SEZON1_OZET.mp4

Akış: KANCA (B13 finali + "1. SEZONDA NE OLDU?") -> geri sarma -> 13 bölüm, her birinden tek an ve
orijinal replik -> bitiş kartı "SEZON 2 YAKINDA".
"""
import functools
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(KOK, "motor"))
import ses as SE  # noqa: E402

W, H, FPS = 1080, 1920, 30
SR = SE.SR
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"
REND = os.path.join(HERE, "render")


def ses_yolu(d):
    return os.path.join(KOK, "kayra", "render", "audio.flac") if d == "kayra" else os.path.join(KOK, d, "render", "audio.wav")


# id, bölüm, klasör, kaynak t0, t1, yazı (üst satır beyaz, alt satır kırmızı)
KLIPLER = [
    ("c01", 1, "kayra", 1.80, 5.50, ("OYUNA DÜŞTÜ.", "ÖLÜM KALICI.")),
    ("c02", 1, "kayra", 148.60, 154.00, ("KENDİ MEZARINI", "BULDU.")),
    ("c03", 2, "kayra2", 56.90, 60.20, ("", "ACI GERÇEKTİ.")),
    ("c04", 3, "kayra3", 73.30, 78.00, ("KIZIL DİŞ.", "SEVİYE 9.")),
    ("c05", 4, "kayra4", 62.40, 66.40, ("", "İLK BOSS.")),
    ("c06", 5, "kayra5", 45.40, 49.50, ("HATA AVCISI", "ONU SİLMEYE GELDİ.")),
    ("c07", 6, "kayra6", 57.60, 62.70, ("", "SİSTEMDE ÖLÜYDÜ.")),
    ("c08", 7, "kayra7", 52.80, 56.90, ("", "BİRİ ONU GÖMMÜŞTÜ.")),
    ("c09", 8, "kayra8", 38.10, 42.20, ("", "AMA O HİÇ GELMEMİŞTİ.")),
    ("c10", 9, "kayra9", 51.00, 55.10, ("", "YANSIMA KONUŞTU.")),
    ("c11", 10, "kayra10", 46.40, 49.80, ("", "")),
    ("c12", 11, "kayra11", 35.80, 39.20, ("", "")),
    ("c13", 11, "kayra11", 46.90, 49.95, ("", "")),
    ("c14", 12, "kayra12", 0.00, 2.60, ("", "3 GÜN.")),
    ("c15", 13, "kayra13", 50.40, 55.50, ("", "BEDEN DEVREDİLDİ.")),
    ("c16", 13, "kayra13", 62.30, 66.30, ("", "")),
]
KANCA = ("c00", 13, "kayra13", 67.30, 70.15)
SAR = 0.9          # geri sarma geçişi
BITIS = 4.6


def sure(k):
    return k[4] - k[3]


# ---------------------------------------------------------------- zaman çizelgesi
def cizelge():
    seg = [("kanca", 0.0, sure(KANCA), KANCA)]
    t = sure(KANCA)
    seg.append(("sar", t, t + SAR, None)); t += SAR
    for k in KLIPLER:
        seg.append(("klip", t, t + sure(k), k)); t += sure(k)
    seg.append(("bitis", t, t + BITIS, None)); t += BITIS
    return seg, t


SEG, TOPLAM = cizelge()


# ---------------------------------------------------------------- kare kaynakları
@functools.lru_cache(maxsize=4)
def klip_kareleri(kid):
    yol = os.path.join(HERE, "parca", kid + ".mp4")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def klip_kare(kid, i):
    k = klip_kareleri(kid)
    return Image.fromarray(k[min(max(i, 0), len(k) - 1)])


@functools.lru_cache(maxsize=None)
def orta_kare(kid):
    k = klip_kareleri(kid)
    return Image.fromarray(k[len(k) // 2])


@functools.lru_cache(maxsize=None)
def fnt(p, s):
    return ImageFont.truetype(p, int(s))


@functools.lru_cache(maxsize=None)
def filigran():
    return Image.open(os.path.join(KOK, "kayra", "assets", "watermark.png")).convert("RGBA")


def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def yazi(im, s, y, boyut, renk, olcek=1.0, a=1.0, font=FB, golge=True):
    if not s or a <= 0:
        return
    f = fnt(font, boyut * olcek)
    d = ImageDraw.Draw(im)
    w = d.textlength(s, font=f)
    if w > 960:
        f = fnt(font, boyut * olcek * 960 / w); w = d.textlength(s, font=f)
    x = (W - w) / 2
    katman = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dk = ImageDraw.Draw(katman)
    kal = max(4, int(f.size * 0.09))
    if golge:
        dk.text((x + 4, y + 6), s, font=f, fill=(0, 0, 0, int(160 * a)), anchor="lm")
    dk.text((x, y), s, font=f, fill=renk + (int(255 * a),), anchor="lm", stroke_width=kal, stroke_fill=(0, 0, 0, int(240 * a)))
    im.alpha_composite(katman)


def rozet(im, n, a=1.0):
    k = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(k)
    d.rounded_rectangle((690, 282, 960, 340), 14, fill=(196, 22, 22, int(235 * a)), outline=(0, 0, 0, int(200 * a)), width=3)
    f = fnt(FB, 34); s = f"BÖLÜM {n}"
    d.text((825, 312), s, font=f, fill=(255, 255, 255, int(255 * a)), anchor="mm")
    im.alpha_composite(k)


def ilerleme(im, n, p):
    """Üstte 13 parçalı sezon çubuğu: geçilen bölümler dolu, şimdiki dolmakta."""
    d = ImageDraw.Draw(im)
    x0, x1, y, h = 65, 1015, 246, 10
    w = (x1 - x0 - 12 * 6) / 13
    for i in range(13):
        a = x0 + i * (w + 6)
        d.rounded_rectangle((a, y, a + w, y + h), 4, fill=(255, 255, 255, 70))
        dol = 1.0 if i + 1 < n else (p if i + 1 == n else 0.0)
        if dol > 0:
            d.rounded_rectangle((a, y, a + w * dol, y + h), 4, fill=(235, 40, 30, 255))


def damga(im):
    im.alpha_composite(filigran(), (65, 282))


def glitch(im, guc, tohum):
    a = np.asarray(im.convert("RGB")).copy()
    r = np.random.default_rng(tohum)
    k = int(18 * guc)
    if k:
        a[:, :, 0] = np.roll(a[:, :, 0], k, axis=1); a[:, :, 2] = np.roll(a[:, :, 2], -k, axis=1)
    for _ in range(int(10 * guc)):
        y = r.integers(0, H - 60); h = r.integers(8, 60)
        a[y:y + h] = np.roll(a[y:y + h], r.integers(-120, 120), axis=1)
    a[::4] = (a[::4] * 0.75).astype(np.uint8)
    return Image.fromarray(a).convert("RGBA")


# ---------------------------------------------------------------- kare
def kare(n):
    t = n / FPS
    for ad, a, b, k in SEG:
        if a <= t < b or ad == "bitis":
            break
    u = t - a
    if ad == "kanca":
        im = klip_kare(KANCA[0], int(u * FPS)).convert("RGBA")
        # ilk kare: yazı tam görünür (Reels önizlemesi); sonra hafif nabız
        sc = 1.0 + 0.04 * math.sin(u * 7)
        bant = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(bant).rectangle((0, 720, W, 1040), fill=(0, 0, 0, 150))
        im.alpha_composite(bant)
        yazi(im, "1. SEZONDA", 810, 112, (255, 255, 255), sc)
        yazi(im, "NE OLDU?", 960, 150, (235, 30, 25), sc)
        yazi(im, "KAYRA · 13 BÖLÜM · 1 DAKİKA", 1290, 40, (255, 214, 80))
        damga(im)
        return im.convert("RGB")
    if ad == "sar":   # sezonu tersten hızla geri sar: 16 kesitten birer kare
        p = u / SAR
        sira = [k_[0] for k_ in KLIPLER][::-1]
        kid = sira[min(int(p * len(sira)), len(sira) - 1)]
        im = orta_kare(kid).convert("RGBA")
        im = glitch(im, 0.7, n)
        k_ = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(k_)
        d.rectangle((0, 0, W, H), fill=(20, 40, 90, 60))
        im.alpha_composite(k_)
        yazi(im, "◄◄  BAŞA SAR", 960, 90, (255, 255, 255))
        damga(im)
        return im.convert("RGB")
    if ad == "klip":
        kid, bolum = k[0], k[1]
        im = klip_kare(kid, int(u * FPS)).convert("RGBA")
        if bolum <= 3:
            damga(im)
        ust, alt = k[5]
        pop = 0.7 + 0.3 * ease(u / 0.18)
        a = ease(u / 0.12) * (1 - ease((u - (sure(k) - 0.15)) / 0.15))
        if ust or alt:
            bant = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(bant).rectangle((0, 1232 if ust else 1262, W, 1340), fill=(0, 0, 0, int(120 * a)))
            im.alpha_composite(bant)
        if ust:
            yazi(im, ust, 1228, 50, (255, 255, 255), pop, a)
        yazi(im, alt, 1310 if ust else 1300, 66, (240, 38, 30), pop, a)
        rozet(im, bolum)
        ilerleme(im, bolum, ease(u / sure(k)) if k == [q for q in KLIPLER if q[1] == bolum][-1] else min(1.0, u / sure(k) * 0.5))
        if u < 0.1:   # beyaz kesme flaşı
            fl = Image.new("RGBA", im.size, (255, 255, 255, int(200 * (1 - u / 0.1))))
            im.alpha_composite(fl)
        return im.convert("RGB")
    # bitiş kartı: son karenin bulanık, karartılmış hali
    son = klip_kare(KLIPLER[-1][0], 10 ** 6).filter(ImageFilter.GaussianBlur(18)).convert("RGBA")
    son.alpha_composite(Image.new("RGBA", son.size, (0, 0, 0, 190)))
    im = son
    a = ease(u / 0.3)
    yazi(im, "KAYRA", 560, 190, (255, 255, 255), 1.0 + 0.06 * (1 - ease(u / 0.4)), a, font=FI)
    yazi(im, "SEZON 2", 760, 120, (240, 38, 30), 1.0, ease((u - 0.4) / 0.3))
    yazi(im, "YAKINDA", 890, 92, (255, 255, 255), 1.0, ease((u - 0.6) / 0.3))
    q = ease((u - 1.3) / 0.4)
    yazi(im, "Kayra bedenini geri alabilecek mi?", 1080, 50, (255, 214, 80), 1.0, q)
    yazi(im, "Yorumlara yaz.", 1150, 44, (255, 255, 255), 1.0, q)
    yazi(im, "@kagitsahne", 1240, 46, (255, 255, 255), 1.0, ease((u - 1.8) / 0.4))
    damga(im)
    return im.convert("RGB")


# ---------------------------------------------------------------- ses
def parca_ses(d, t0, t1):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", ses_yolu(d),
                          "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    n = int((t1 - t0) * SR)
    x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]
    rms = np.sqrt((x ** 2).mean()) + 1e-9
    x *= min(4.0, 0.12 / rms)                      # bölümler arası seviye eşitleme
    f = np.minimum(np.arange(n) / (0.012 * SR), 1) * np.minimum((n - np.arange(n)) / (0.03 * SR), 1)
    return x * f[:, None]


def ses_uret(yol):
    SE.baslat(TOPLAM)
    out = np.zeros((int(TOPLAM * SR) + SR, 2))

    def koy(sig, t0, g=1.0):
        sig = np.asarray(sig, float)
        if sig.ndim == 1:
            sig = np.stack([sig, sig], 1)
        i = int(t0 * SR); j = min(len(out), i + len(sig))
        out[i:j] += sig[: j - i] * g

    for ad, a, b, k in SEG:
        if ad in ("kanca", "klip"):
            koy(parca_ses(k[2], k[3], k[4]), a)
    # alt yatak: düşük, sürekli bir drone (geçişleri birbirine bağlar)
    n = len(out); tt = np.arange(n) / SR
    yatak = sum(np.sin(2 * np.pi * f * tt + j) / (1 + j) for j, f in enumerate((55, 82.4, 110, 164.8)))
    yatak = SE.lp(yatak, 400) * 0.05 * np.minimum(tt / 1.5, 1)
    koy(yatak, 0.0)
    # kanca: ilk karede darbe
    koy(SE.impact(2.0, 60) * 0.55, 0.0)
    # geri sarma
    sa = [s for s in SEG if s[0] == "sar"][0]
    koy(SE.rewind_snd(SAR) * 0.9, sa[1])
    koy(SE.glitch_snd(SAR) * 0.25, sa[1])
    # her kesitte: whoosh + kısa darbe
    for ad, a, b, k in SEG:
        if ad == "klip":
            koy(SE.whoosh(0.35) * 0.35, a - 0.2)
            koy(SE.impact(0.9, 80) * 0.25, a)
    # bitiş: yükselen -> büyük darbe
    bi = [s for s in SEG if s[0] == "bitis"][0][1]
    koy(SE.riser(1.2) * 0.25, bi - 1.2)
    koy(SE.impact(3.5, 48) * 0.8, bi + 0.4)
    koy(SE.chime([523, 659, 784], 2.0) * 0.18, bi + 1.3)
    out *= 0.9 / max(np.abs(out).max(), 1e-6)
    import wave
    w = wave.open(yol, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


# ---------------------------------------------------------------- render
def render():
    os.makedirs(REND, exist_ok=True)
    a = os.path.join(REND, "audio.wav"); v = os.path.join(REND, "video.mp4")
    ses_uret(a)
    nt = int(round(TOPLAM * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", v],
                         stdin=subprocess.PIPE)
    for n in range(nt):
        p.stdin.write(np.asarray(kare(n)).tobytes())
    p.stdin.close(); p.wait()
    an = os.path.join(REND, "audio_n.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "48000", an], check=True)
    ham = os.path.join(REND, "KAYRA_SEZON1_OZET_1x.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-i", an, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", ham], check=True)
    cikti = os.path.join(REND, "KAYRA_SEZON1_OZET.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", ham, "-filter_complex", "[0:v]setpts=PTS/1.1[v];[0:a]atempo=1.1[a]",
                    "-map", "[v]", "-map", "[a]", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", cikti], check=True)
    print("hazır", cikti, f"{TOPLAM / 1.1:.1f} sn")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        os.makedirs(os.path.join(HERE, "kontrol"), exist_ok=True)
        for s in sys.argv[2:]:
            kare(int(round(float(s) * FPS))).save(os.path.join(HERE, "kontrol", f"o_{float(s):06.2f}.png"))
    else:
        render()
