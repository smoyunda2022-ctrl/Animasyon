"""Kapak ve fragman üretici (her bölüm için; ayarlar dizi.AYAR["tanitim"]).

Kurallar (CLAUDE.md):
- Kapak: "KAYRA" başlığı + kırmızı "BÖLÜM n" etiketi; önemli her şey y 240-1680 içinde (profil ızgarası).
- Fragman: 20-40 sn; ilk kare aydınlık ve aksiyonlu; üstte büyük kanca yazısı; kesim cümle ortasına denk gelmez.
Çıktılar: render/KAYRA_B{n}_kapak.png, render/KAYRA_B{n}_fragman.mp4
"""
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import dizi
from dizi import W, H, FPS, C, fnt, FB, FI, REND

FS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _baslik(img, bolum, alt):
    tf = fnt(FB, 210)
    ttl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ttl).text((W / 2, 380), "KAYRA", font=tf, fill=(255, 120, 90, 255), anchor="mm")
    img.alpha_composite(ttl.filter(ImageFilter.GaussianBlur(26)))
    d = ImageDraw.Draw(img)
    d.text((W / 2 + 8, 388), "KAYRA", font=tf, fill=(0, 0, 0, 170), anchor="mm")
    d.text((W / 2, 380), "KAYRA", font=tf, fill=(250, 238, 214), anchor="mm", stroke_width=7, stroke_fill=(50, 24, 20))
    etiket = f"BÖLÜM {bolum}" + (f" • {alt}" if alt else "")
    f = fnt(FS, 38)
    w = f.getlength(etiket) + 70
    d.rounded_rectangle([W / 2 - w / 2, 500, W / 2 + w / 2, 568], 14, fill=(172, 52, 50), outline=(40, 24, 20), width=4)
    d.text((W / 2, 534), etiket, font=f, fill=(255, 240, 220), anchor="mm")


def _ust_karartma(img, y1=640, guc=0.75):
    o = np.asarray(img).astype(np.float32)
    y = np.arange(H, dtype=np.float32)
    m = (np.clip(1 - y / y1, 0, 1) ** 1.5 * guc)[:, None, None]
    o[..., :3] *= 1 - m
    return Image.fromarray(o.astype(np.uint8))


def kapak():
    A = dizi.AYAR["tanitim"]
    n = int(round(A["kapak_t"] * FPS))
    dizi.TEMIZ = True
    try:
        for k in range(n - 6, n + 1):    # birkaç kare önce başla: yaylı hareket/bulanıklık otursun
            im = dizi.kare(k)
    finally:
        dizi.TEMIZ = False
    img = _ust_karartma(im.convert("RGBA"))
    _baslik(img, dizi.AYAR["bolum"], A["alt_baslik"])
    d = ImageDraw.Draw(img)
    y = 1520
    for ln, col in zip(A["kanca"], [(255, 236, 210), (255, 96, 86)]):
        if not ln:
            continue
        sz = 74
        while fnt(FI, sz).getlength(ln) > 940 and sz > 44:
            sz -= 2
        d.text((W / 2 + 5, y + 5), ln, font=fnt(FI, sz), fill=(0, 0, 0, 200), anchor="mm")
        d.text((W / 2, y), ln, font=fnt(FI, sz), fill=col, anchor="mm", stroke_width=6, stroke_fill=(30, 10, 8))
        y += 92
    out = os.path.join(REND, f"KAYRA_B{dizi.AYAR['bolum']}_kapak.png")
    img.convert("RGB").save(out)
    print(os.path.basename(out), "hazır")
    return out


# ------------------------------------------------------------ fragman
def kesim_noktasi(t, yon):
    """t bir repliğin içindeyse, repliğin başına (yon=-1) ya da sonuna (yon=+1) kaydırır."""
    for s, d in C.values():
        if s - 0.08 < t < s + d + 0.08:
            return s - 0.12 if yon < 0 else s + d + 0.15
    return t


def _yazi_png(satirlar, yol):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # bant filigranın altından başlar (y 352), HUD'u (372-454) tamamen örter, sonra yumuşakça söner
    # (sistem panelleri ~y 460-620 de örtülür: yarım kalan panel dağınık duruyor; kanca yazısı onların yerini alır)
    band = Image.new("RGBA", (W, 400), (10, 3, 4, 0))
    i = np.arange(400)
    a = np.where(i < 300, 250, 250 * np.clip(1 - (i - 300) / 100, 0, 1)).astype(np.uint8)
    band.putalpha(Image.fromarray(np.repeat(a[:, None], W, 1)))
    lay.alpha_composite(band, (0, 352))
    d = ImageDraw.Draw(lay)
    y = 440
    for ln, col, s in zip(satirlar, [(255, 240, 225), (255, 90, 80)], (88, 96)):
        if ln:
            f = fnt(FB, s)
            while f.getlength(ln) > 900 and s > 40:
                s -= 4
                f = fnt(FB, s)
            d.text((W / 2, y), ln, font=f, fill=col, anchor="mm", stroke_width=6, stroke_fill=(20, 6, 6))
            y += s + 34
    lay.save(yol)


KART = 2.0      # bitiş kartı süresi (sn)


def _profil_png(yol):
    """Yanıp sönen çağrı: 'Bölümün tamamı profilde' (altyazı bandının altında, güvenli alanda)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    txt = "Bölümün tamamı profilde"
    f = fnt(FB, 54)
    w = f.getlength(txt) + 80
    y = 1330
    d.rounded_rectangle([W / 2 - w / 2, y - 52, W / 2 + w / 2, y + 52], 26, fill=(170, 20, 30, 235),
                        outline=(255, 220, 200, 255), width=4)
    d.text((W / 2, y), txt, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(60, 0, 0))
    lay.save(yol)


def _son_kart(yol):
    img = Image.new("RGBA", (W, H), (8, 2, 4, 255))
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([140, 560, 940, 1360], fill=(150, 16, 22, 200))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(120)))
    _baslik(img, dizi.AYAR["bolum"], dizi.AYAR["tanitim"]["alt_baslik"])
    d = ImageDraw.Draw(img)
    d.text((W / 2, 1060), "@kagitsahne", font=fnt(FB, 56), fill=(235, 235, 245), anchor="mm",
           stroke_width=4, stroke_fill=(20, 6, 6))
    img.convert("RGB").save(yol)


def fragman():
    A = dizi.AYAR["tanitim"]
    bolum = dizi.AYAR["bolum"]
    kaynak = os.path.join(REND, f"KAYRA_B{bolum}.mp4")
    hiz = dizi.AYAR.get("hiz", 1.0)
    if hiz != 1.0:                       # zaman damgaları 1x kopyaya göre; parçalar hiz kat hızlandırılır
        kaynak = kaynak.replace(".mp4", "_1x.mp4")
    tmp = os.path.join(REND, "fragman_tmp")
    os.makedirs(tmp, exist_ok=True)
    parcalar = []
    for k, seg in enumerate(A["fragman"]):
        a, b = seg[:2]
        if "serbest" not in seg[2:]:   # "serbest": cümle sınırı elle seçildi (ör. iki cümle arası), kaydırma
            a, b = kesim_noktasi(a, -1), kesim_noktasi(b, +1)
        if k == 0:
            a = A["fragman"][0][0]    # ilk parça: aydınlık aksiyon karesinden başlar (ayarda seçilir)
        out = os.path.join(tmp, f"p{k}.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", kaynak,
                        "-vf", f"setpts=PTS/{hiz}",
                        "-af", f"atempo={hiz},afade=t=in:d=0.04,afade=t=out:st={(b - a) / hiz - 0.08:.3f}:d=0.08",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", str(FPS), "-c:a", "aac",
                        "-ar", "48000", "-ac", "2", out], check=True)
        parcalar.append((out, (b - a) / hiz))
    son = os.path.join(tmp, "son.png")
    _son_kart(son)
    sv = os.path.join(tmp, "son.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", f"{KART}", "-i", son, "-f", "lavfi", "-t", f"{KART}",
                    "-i", "anullsrc=r=48000:cl=stereo", "-vf", "fade=t=in:d=0.3", "-c:v", "libx264", "-pix_fmt",
                    "yuv420p", "-r", str(FPS), "-c:a", "aac", "-shortest", sv], check=True)
    parcalar.append((sv, KART))
    lst = os.path.join(tmp, "liste.txt")
    with open(lst, "w") as f:
        for p, _ in parcalar:
            f.write(f"file '{p}'\n")
    birlesik = os.path.join(tmp, "birlesik.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", birlesik],
                   check=True)
    sure = sum(d for _, d in parcalar)
    out = os.path.join(REND, f"KAYRA_B{bolum}_fragman.mp4")
    # "Bölümün tamamı profilde": 10. saniyeden sonra yanıp söner (sona kadar)
    profil = os.path.join(tmp, "profil.png")
    _profil_png(profil)
    pt = A.get("profil_t", 10.0)
    girdi = ["-i", birlesik, "-loop", "1", "-t", f"{sure:.2f}", "-i", profil]
    fz = f"[1:v]format=rgba[p];"
    yanip = f"gte(t,{pt:.2f})*lt(mod(t-{pt:.2f},1.0),0.7)"
    if any(A.get("fragman_yazi") or ()):
        yazi = os.path.join(tmp, "yazi.png")
        _yazi_png(A["fragman_yazi"], yazi)
        # yazi_sure: kanca yazısı yalnız ilk N sn; yoksa kart öncesine dek
        ys = A.get("yazi_sure") or (sure - KART)
        girdi += ["-loop", "1", "-t", f"{ys + 0.4:.2f}", "-i", yazi]
        fz += (f"[2:v]format=rgba,fade=t=out:st={ys - 0.3:.2f}:d=0.3:alpha=1[y];"
               f"[0:v][y]overlay=0:0:eof_action=pass:enable='lt(t,{ys:.2f})'[a];")
    else:
        fz += "[0:v]null[a];"
    fz += f"[a][p]overlay=0:0:eof_action=pass:enable='{yanip}'[v]"
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + girdi + ["-filter_complex", fz, "-map", "[v]", "-map", "0:a",
                    "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-c:v", "libx264", "-crf", "20", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    print(os.path.basename(out), f"hazır ({sure:.1f} sn)")
    lo, hi = A.get("sure_aralik", (15, 18))
    if not lo <= sure <= hi:
        print(f"UYARI: fragman {lo}-{hi} sn dışında")
    return out
