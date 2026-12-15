"""B1 kısa kurgu: B02 (figüran), E05+B05 (idam/story) ve yerdeki telefon çekimi çıkarılır,
sona 'SEN SEÇ' kartı eklenir, hepsi 1.05x hızlandırılır."""
import os, sys, math, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bolum as B
import cairo

SRC = os.path.join(B.RENDER, "1520DE_UYANDIK_B1.mp4")
OUT = os.path.join(B.RENDER, "1520DE_UYANDIK_B1_KISA.mp4")
TMP = os.path.join(B.RENDER, "_kurgu")
os.makedirs(TMP, exist_ok=True)
BS = B.BASLA
KESIT = [(0.0, BS["B02"] - 0.05), (BS["B04"] - 0.05, BS["E05"] - 0.05),
         (B.SEYIR - 0.05, B.TEL), (BS["B03"] - 0.15, B.TOPLAM)]
KART = 2.0
SECENEK = ("A", "TELEFONU KANUNİ'YE GÖSTER"), ("B", "SARAYDAN KAÇ")


def run(a):
    subprocess.run(a, check=True)


def kart_kare(u, arka):
    s = B.M.yuzey(); c = cairo.Context(s)
    c.set_source_surface(arka, 0, 0); c.paint()
    c.rectangle(0, 0, B.W, B.H); c.set_source_rgba(0.08, 0.02, 0.02, 0.62); c.fill()
    p = B.ease(B.ramp(u, 0.0, 0.2)); pop = 1 + 0.25 * math.sin(math.pi * B.ramp(u, 0.0, 0.3))
    c.save(); c.translate(540, 560); c.scale(pop, pop)
    B.yazi(c, "SEN SEÇ!", 0, 0, 130, "#ffd23f", 16, p)
    c.restore()
    B.yazi(c, "Kankalar şimdi ne yapsın?", 540, 680, 52, "#ffffff", 10, p)
    for i, (h, t) in enumerate(SECENEK):
        q = B.ease(B.ramp(u, 0.25 + 0.2 * i, 0.45 + 0.2 * i))
        y = 860 + i * 230
        x0 = 90 - 600 * (1 - q) * (1 if i == 0 else -1)
        c.save(); c.translate(x0, 0)
        B.M.yuv(c, 0, y - 85, 900, 170, 40)
        c.set_source_rgba(*B.M.hx("#b3161f" if i == 0 else "#1d4fa8", 0.95)); c.fill_preserve()
        c.set_source_rgba(1, 0.85, 0.3, 1); c.set_line_width(6); c.stroke()
        B.M.elips(c, 90, y, 58, 58); c.set_source_rgb(1, 0.85, 0.3); c.fill()
        B.yazi(c, h, 90, y + 30, 84, "#3a0a0a", 0)
        B.yazi(c, t, 180, y + 15, 40 if len(t) > 20 else 54, "#ffffff", 8, 1.0, hiza=0)
        c.restore()
    r = B.ease(B.ramp(u, 0.75, 0.95))
    nab = 1 + 0.06 * math.sin(u * 14) * (u > 0.95)
    c.save(); c.translate(540, 1420); c.scale(nab, nab)
    B.yazi(c, "Yorumlara A ya da B yaz", 0, 0, 58, "#ffd23f", 10, r)
    B.yazi(c, "En çok seçilen yarın oluyor!", 0, 80, 46, "#ffffff", 8, r)
    c.restore()
    B.filigran(c)
    return s


def main():
    parts = []
    for i, (a, b) in enumerate(KESIT):
        o = os.path.join(TMP, "p%d.mp4" % i)
        d = b - a
        run(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % a, "-i", SRC, "-t", "%.3f" % d,
             "-af", "afade=t=in:d=0.03,afade=t=out:st=%.3f:d=0.04" % (d - 0.04),
             "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-r", "30",
             "-c:a", "aac", "-b:a", "192k", "-ar", "44100", o])
        parts.append(o)
    # kart: arka plan = kaynağın son karesi
    son = os.path.join(TMP, "son.png")
    run(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % (B.BASLA["Y01"] + 1.0), "-i", SRC, "-frames:v", "1", "-vf", "boxblur=18:2", son])
    arka = cairo.ImageSurface.create_from_png(son)
    kd = os.path.join(TMP, "kart"); os.makedirs(kd, exist_ok=True)
    n = int(KART * 30)
    for f in range(n):
        kart_kare(f / 30, arka).write_to_png(os.path.join(kd, "k%03d.png" % f))
    ses = os.path.join(TMP, "kart.wav")
    import numpy as np, wave
    sr = 44100; x = np.zeros((int(KART * sr), 2), np.float32)
    for nm, t0, g in (("bas_vurus", 0.0, 0.8), ("ikiz_ding", 0.3, 0.6), ("ikiz_ding", 0.5, 0.6), ("takip_bip", 0.85, 0.6)):
        try:
            y = B.fx(nm)
        except Exception:
            continue
        y = np.asarray(y, np.float32)
        if y.ndim == 1:
            y = np.stack([y, y], 1)
        i0 = int(t0 * sr); m = min(len(y), len(x) - i0); x[i0:i0 + m] += y[:m] * g
    x = np.clip(x / max(1e-6, np.abs(x).max()) * 0.5 * 32767, -32767, 32767).astype(np.int16)
    w = wave.open(ses, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.tobytes()); w.close()
    ko = os.path.join(TMP, "p_kart.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(kd, "k%03d.png"), "-i", ses,
         "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", ko])
    parts.append(ko)
    lst = os.path.join(TMP, "liste.txt")
    open(lst, "w").write("".join("file '%s'\n" % p for p in parts))
    birlesik = os.path.join(TMP, "birlesik.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", birlesik])
    run(["ffmpeg", "-v", "error", "-y", "-i", birlesik, "-filter_complex",
         "[0:v]setpts=PTS/1.05[v];[0:a]atempo=1.05,loudnorm=I=-13.8:TP=-1.0:LRA=11[a]", "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-r", "30",
         "-c:a", "aac", "-b:a", "192k", "-ar", "44100", OUT])
    print(OUT)


if __name__ == "__main__":
    main()
