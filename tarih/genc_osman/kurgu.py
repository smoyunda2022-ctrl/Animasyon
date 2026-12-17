"""Biraz Tarihten · Genç Osman · kurgu
python3 kurgu.py            -> render/GENC_OSMAN_TASLAK.mp4 (mevcut sahnelerle)
python3 kurgu.py still t    -> tek kare png (scratch)
"""
import os, sys, re, math, json, subprocess
import numpy as np
import cairo
from PIL import Image, ImageFilter

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(KOK, "..", "..", "robotgelin"))
from hizala import hizala
from hizala_dtw import hizala_dtw

W, H, FPS, SR = 1080, 1920, 30, 48000
SFX1 = os.path.join(KOK, "..", "..", "sarayadustuk", "sfx")
SFX2 = os.path.join(KOK, "..", "..", "robotgelin", "sfx")
LOGO = os.path.join(KOK, "..", "marka", "logo_biraztarihten_bordo.png")
SCR = "/tmp/claude-0/s/817311568472/scratchpad"

# ---------------- metin ----------------
METIN = {}
for line in open(os.path.join(KOK, "SESLENDIRME.txt"), encoding="utf-8"):
    m = re.match(r"^(A\d\d) — \[[^\]]*\]\s*(.+)$", line.strip())
    if m:
        METIN[m.group(1)] = m.group(2)

# sahne -> (klip, ses, ekstra)
SAHNE = []
for i in range(1, 14):
    s, a = "S%02d" % i, "A%02d" % i
    if os.path.exists(os.path.join(KOK, "klip", s + ".mp4")) and os.path.exists(os.path.join(KOK, "voices", a + ".mp3")):
        SAHNE.append((s, a))
    else:
        break

LOOP = True   # son kare = ilk kare
YIL = {"A02": ("1618", "TAHTA ÇIKIŞ"), "A04": ("1621", "HOTİN SEFERİ"), "A08": ("1622", "MAYIS · İSYAN")}

# ---------------- ses yardımcıları ----------------
def oku(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def kirp(x, esik=0.02, pay=0.04):
    e = np.abs(x)
    idx = np.where(e > esik * e.max())[0]
    a = max(0, idx[0] - int(pay * SR)); b = min(len(x), idx[-1] + int(pay * SR))
    return x[a:b]

def klip_sure(s):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          os.path.join(KOK, "klip", s + ".mp4")], capture_output=True, text=True).stdout
    return float(out)

# ---------------- zaman planı ----------------
LEAD = 0.35      # video başında sessizlik (ilk boom)
GAP = 0.28       # replikler arası nefes
XF = 0.25        # sahne geçişi (crossfade)
PLAN = []        # dict: s,a,t0,t1,ses,kelimeler,klip_sure,hiz
t = LEAD
for s, a in SAHNE:
    x = kirp(oku(os.path.join(KOK, "voices", a + ".mp3")))
    d = len(x) / SR
    kel = hizala_dtw(x, SR, METIN[a])
    t0 = t if not PLAN else t
    t1 = t0 + d + GAP
    if not PLAN:
        t0 = 0.0
    PLAN.append(dict(s=s, a=a, t0=t0, ses_t=t, t1=t1, ses=x, kel=kel, ks=klip_sure(s)))
    t = t1
TOPLAM = PLAN[-1]["t1"] + 0.6
for p in PLAN:
    gor = p["t1"] - p["t0"] + XF
    p["hiz"] = max(0.85, min(1.0, p["ks"] / gor))   # yetmezse 0.85x'e kadar yavaşlat, kalanı son kare + zoom
    if p["s"] == "S13":                              # loop: S01'in tersi, tamamı oynasın ve ilk kareye dönsün
        p["hiz"] = (p["ks"] - 1 / 24) / (TOPLAM - p["t0"])

# ---------------- kare okuma ----------------
_cache = {}
def kareler(s):
    if s not in _cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(KOK, "klip", s + ".mp4"),
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        n = len(raw) // (720 * 1280 * 3)
        _cache[s] = np.frombuffer(raw, np.uint8).reshape(n, 1280, 720, 3)
        if len(_cache) > 3:
            _cache.pop(next(iter(_cache)))
    return _cache[s]

# renk: hafif kontrast + sıcak orta tonlar + vinyet + grain
yy, xx = np.mgrid[0:H, 0:W]
VIN = (1 - 0.42 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2, 0, 1) ** 1.4)[..., None].astype(np.float32)
LUT = np.clip(255 * (0.5 + (np.arange(256) / 255 - 0.5) * 1.08), 0, 255)
LUT_R = np.clip(LUT * 1.03, 0, 255).astype(np.uint8); LUT_G = LUT.astype(np.uint8); LUT_B = np.clip(LUT * 0.95, 0, 255).astype(np.uint8)
RNG = np.random.default_rng(3)

def sahne_kare(p, tl):
    """p sahnesinin, sahne içi tl zamanındaki karesi (1080x1920 float)."""
    fr = kareler(p["s"])
    ts = tl * p["hiz"]
    i = min(len(fr) - 1, int(ts * 24))
    im = Image.fromarray(fr[i])
    dur = p["t1"] - p["t0"] + XF
    z = 1.0 + 0.06 * min(1, tl / dur)          # yavaş push-in
    if p["s"] == "S13":                        # loop: geri zoom, sonda z=1 (açılış karesi)
        z = 1.0 + 0.06 * max(0, 1 - tl / (TOPLAM - p["t0"]))
    if ts * 24 > len(fr) - 1:                  # klip bitti: son karede ekstra zoom
        z += 0.04 * (ts - (len(fr) - 1) / 24)
    cw, ch = 720 / z, 1280 / z
    im = im.resize((W, H), Image.LANCZOS, box=((720 - cw) / 2, (1280 - ch) / 2, (720 + cw) / 2, (1280 + ch) / 2))
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    a = np.asarray(im)
    a = np.stack([LUT_R[a[..., 0]], LUT_G[a[..., 1]], LUT_B[a[..., 2]]], -1).astype(np.float32)
    return a

# ---------------- overlay (cairo) ----------------
LOGO_IM = None
def logo_surf():
    global LOGO_IM
    if LOGO_IM is None:
        im = Image.open(LOGO).convert("RGBA").resize((130, 130), Image.LANCZOS)
        m = Image.new("L", im.size, 0)
        from PIL import ImageDraw
        ImageDraw.Draw(m).ellipse((0, 0, 129, 129), fill=255)
        im.putalpha(m)
        a = np.asarray(im).astype(np.float32)
        a[..., :3] *= a[..., 3:4] / 255
        bgra = np.ascontiguousarray(a[..., [2, 1, 0, 3]].astype(np.uint8))
        LOGO_IM = cairo.ImageSurface.create_for_data(bytearray(bgra.tobytes()), cairo.FORMAT_ARGB32, 130, 130, 130 * 4)
    return LOGO_IM

def yazi(c, txt, x, y, sz, font="Inter", bold=True, renk=(1, 1, 1), alfa=1.0, kontur=8, hiza="c", golge=True):
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(sz)
    e = c.text_extents(txt)
    xx = x - e.x_advance / 2 if hiza == "c" else x
    if golge:
        c.move_to(xx + 3, y + 5); c.text_path(txt); c.set_source_rgba(0, 0, 0, 0.35 * alfa); c.fill()
    c.move_to(xx, y); c.text_path(txt)
    if kontur:
        c.set_source_rgba(0, 0, 0, 0.85 * alfa); c.set_line_width(kontur); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*renk, alfa); c.fill()
    return e.x_advance

ALTIN = (0.96, 0.80, 0.42)

SAYI = [("bin altı yüz on sekiz", "1618"), ("bin altı yüz yirmi bir", "1621"), ("bin altı yüz yirmi iki", "1622"),
        ("on yedi", "17"), ("on üç", "13")]

def birlestir(kel):
    out, i = [], 0
    low = [re.sub(r"[.,!?…]", "", w["text"]).lower() for w in kel]
    while i < len(kel):
        for ifade, rakam in SAYI:
            n = len(ifade.split())
            if " ".join(low[i:i + n]) == ifade:
                son = kel[i + n - 1]["text"]
                nok = re.findall(r"[.,!?…]+$", son)
                out.append({"text": rakam + (nok[0] if nok else ""), "start": kel[i]["start"], "end": kel[i + n - 1]["end"]})
                i += n; break
        else:
            out.append(kel[i]); i += 1
    return out

def parcalar(kel, n=3):
    """kelimeleri 2-3'lük gruplara böl (noktalamada kes)."""
    kel = birlestir(kel)
    g, cur = [], []
    for w in kel:
        cur.append(w)
        if len(cur) >= n or re.search(r"[.,!?…]$", w["text"]):
            g.append(cur); cur = []
    if cur: g.append(cur)
    return g

def altyazi(c, T):
    for p in PLAN:
        tl = T - p["ses_t"]
        if not (-0.05 <= tl <= (p["t1"] - p["ses_t"])):
            continue
        for grp in parcalar(p["kel"]):
            a0 = grp[0]["start"]; a1 = grp[-1]["end"] + 0.12
            if a0 - 0.05 <= tl < a1 or (grp is parcalar(p["kel"])[-1] and tl >= a0):
                if tl > grp[-1]["end"] + 0.35 and grp is not parcalar(p["kel"])[-1]:
                    continue
                kelimeler = [tr_upper(w["text"]).strip(".,…") for w in grp]
                if p["a"] in YIL and kelimeler == [YIL[p["a"]][0]]:
                    return
                sz = 74
                c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(sz)
                bos = c.text_extents(" ").x_advance
                ws = [c.text_extents(k).x_advance for k in kelimeler]
                top = sum(ws) + bos * (len(ws) - 1)
                if top > W - 120:
                    sz = sz * (W - 120) / top; c.set_font_size(sz)
                    ws = [c.text_extents(k).x_advance for k in kelimeler]; bos = c.text_extents(" ").x_advance
                    top = sum(ws) + bos * (len(ws) - 1)
                x = W / 2 - top / 2
                pop = min(1, (tl - a0 + 0.05) / 0.12)
                y = (640 if p["s"] == "S12" else 1250) + 18 * (1 - pop)
                for k, w, wd in zip(kelimeler, grp, ws):
                    aktif = w["start"] - 0.03 <= tl < w["end"] + 0.05
                    yazi(c, k, x, y, sz, renk=ALTIN if aktif else (1, 1, 1), alfa=pop, kontur=10, hiza="l")
                    x += wd + bos
                return

def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()

def overlay(T):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    # logo %50 + @biraztarihten
    c.set_source_surface(logo_surf(), 56, 262); c.paint_with_alpha(0.5)
    yazi(c, "@biraztarihten", 202, 338, 34, renk=(1, 1, 1), alfa=0.55, kontur=0, hiza="l", golge=True)
    # kanca başlığı
    if T < 2.6:
        a = min(1, T / 0.3) * min(1, (2.6 - T) / 0.3)
        sc = 1 + 0.25 * max(0, 1 - T / 0.35)
        c.save(); c.translate(W / 2, 480); c.scale(sc, sc)
        yazi(c, "OSMANLI'DA BİR İLK", 0, 0, 66, font="Cinzel", renk=ALTIN, alfa=a, kontur=8)
        c.restore()
    # yıl etiketleri
    for p in PLAN:
        if p["a"] in YIL:
            tl = T - p["ses_t"] + 0.1
            if 0 <= tl < 2.6:
                yil, alt = YIL[p["a"]]
                a = min(1, tl / 0.25) * min(1, (2.6 - tl) / 0.4)
                sc = 1.35 - 0.35 * min(1, tl / 0.3)
                c.save(); c.translate(W / 2, 520); c.scale(sc, sc)
                yazi(c, yil, 0, 0, 140, font="Cinzel", renk=ALTIN, alfa=a, kontur=10)
                c.restore()
                c.set_source_rgba(*ALTIN, 0.9 * a); c.rectangle(W / 2 - 120 * a, 556, 240 * a, 4); c.fill()
                yazi(c, alt, W / 2, 610, 40, font="Cinzel", renk=(1, 1, 1), alfa=a, kontur=6)
    altyazi(c, T)
    surf.flush()
    b = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    return b

def kare(T):
    # hangi sahne(ler)
    img = None
    for k, p in enumerate(PLAN):
        bas = p["t0"]; son = p["t1"] + (XF if k < len(PLAN) - 1 else 1.0)
        if bas <= T < son:
            f = sahne_kare(p, T - bas)
            if img is None:
                img = f
            else:
                w = min(1, (T - bas) / XF)
                img = img * (1 - w) + f * w
    if img is None:
        img = sahne_kare(PLAN[-1], T - PLAN[-1]["t0"])
    img = img * VIN
    # açılış: siyahtan
    if T < 0.25 and not LOOP:
        img *= T / 0.25
    # son: kararma
    if T > TOPLAM - 0.5 and not LOOP:
        img *= max(0, (TOPLAM - T) / 0.5)
    img += RNG.normal(0, 4, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
    ov = overlay(T).astype(np.float32)
    a = ov[..., 3:4] / 255
    rgb = ov[..., [2, 1, 0]]
    img = img * (1 - a) + rgb
    return np.clip(img, 0, 255).astype(np.uint8)

# ---------------- müzik (sentez) ----------------
def muzik(n):
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    # akorlar: Dm - Bb - Gm - A (her biri 4 sn)
    akor = [[146.83, 174.61, 220.0], [116.54, 146.83, 174.61], [98.0, 116.54, 146.83], [110.0, 138.59, 164.81]]
    for i in range(int(n / SR / 4) + 1):
        a0 = int(i * 4 * SR); a1 = min(n, int((i + 1) * 4 * SR + 0.6 * SR))
        if a0 >= n: break
        tt = t[a0:a1] - t[a0]
        env = np.minimum(1, tt / 1.2) * np.minimum(1, (tt[-1] - tt + 0.01) / 0.8)
        for f in akor[i % 4]:
            for det in (-0.6, 0.0, 0.7):
                ph = 2 * np.pi * (f + det) * tt
                out[a0:a1] += (0.5 * np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)) * env * 0.03
        out[a0:a1] += 0.06 * np.sin(2 * np.pi * akor[i % 4][0] / 2 * tt) * env
    # savaş davulu: 75 bpm, ilk sahneden sonra
    bpm = 75; aralik = 60 / bpm
    k = PLAN[1]["ses_t"] if len(PLAN) > 1 else 2
    tb = k
    dur_son = next((q["t0"] for q in PLAN if q["s"] == "S11"), n / SR)   # S11'den sonra davul susar
    while tb < min(n / SR - 0.5, dur_son - 0.3):
        for alt, guc in ((0, 1.0), (aralik * 1.5, 0.55)):
            s0 = int((tb + alt) * SR)
            if s0 >= n: continue
            L = min(int(0.9 * SR), n - s0); tt = np.arange(L) / SR
            fr = 48 + 70 * np.exp(-tt * 22)
            ph = 2 * np.pi * np.cumsum(fr) / SR
            out[s0:s0 + L] += guc * 0.22 * np.sin(ph) * np.exp(-tt * 5.5)
        tb += aralik * 2
    return out

def yerlestir(dst, src, t, gain=1.0):
    s0 = int(t * SR)
    if s0 >= len(dst): return
    L = min(len(src), len(dst) - s0)
    dst[s0:s0 + L] += src[:L] * gain

def miks():
    n = int(TOPLAM * SR)
    ses = np.zeros(n, np.float32); bg = np.zeros(n, np.float32)
    for p in PLAN:
        yerlestir(ses, p["ses"], p["ses_t"], 1.0)
    from muzik_sentez import skor
    T0 = {q["s"]: q["t0"] for q in PLAN}
    s11 = T0.get("S11", n / SR)
    isaret = dict(hook_son=PLAN[1]["t0"], s04=T0.get("S04", 99), s07=T0.get("S07", 99), s08=T0.get("S08", 99),
                  s09=T0.get("S09", s11), s11=s11, s11_son=s11 + 4.4 / next((q["hiz"] for q in PLAN if q["s"] == "S11"), 1),
                  s12=T0.get("S12", n / SR))
    m = skor(isaret, n, SR) * 0.42
    # konuşma varken müziği kıs (ducking)
    env = np.convolve(np.abs(ses), np.ones(int(0.2 * SR)) / int(0.2 * SR), "same")
    duck = 1 - 0.45 * np.clip(env / (env.max() * 0.25 + 1e-6), 0, 1)
    bg += m * duck
    # efektler
    yerlestir(bg, oku(os.path.join(SFX1, "davul_vurus.mp3")), 0.0, 0.9)
    yerlestir(bg, oku(os.path.join(SFX2, "korku_sting.mp3")), 0.05, 0.35)
    for k, p in enumerate(PLAN[1:], 1):
        yerlestir(bg, oku(os.path.join(SFX1, "whoosh_gecis.mp3")), p["t0"] - 0.25, 0.45)
        if p["a"] in YIL:
            yerlestir(bg, oku(os.path.join(SFX1, "gerilim_vurus.mp3")), p["ses_t"] - 0.15, 0.5)
        if p["s"] == "S04":
            yerlestir(bg, oku(os.path.join(SFX1, "uzak_davul.mp3")), p["t0"], 0.6)
            yerlestir(bg, oku(os.path.join(SFX1, "kalabalik_gel.mp3")), p["t0"] + 0.3, 0.25)
        if p["s"] == "S05":
            yerlestir(bg, oku(os.path.join(SFX1, "saray_ortam.mp3")), p["t0"], 0.35)
        if p["s"] == "S07":
            yerlestir(bg, oku(os.path.join(SFX2, "tencere_tonk.mp3")), p["t0"] + 0.4, 0.5)
            yerlestir(bg, oku(os.path.join(SFX2, "su_sicrama.mp3")), p["t0"] + 0.7, 0.45)
            yerlestir(bg, oku(os.path.join(SFX1, "kalabalik_gel.mp3")), p["t0"] + 0.2, 0.45)
        if p["s"] == "S08":
            yerlestir(bg, oku(os.path.join(SFX1, "kalabalik_gel.mp3")), p["t0"], 0.55)
            yerlestir(bg, oku(os.path.join(SFX1, "kalabalik_gel.mp3")), p["t0"] + 2.6, 0.45)
            yerlestir(bg, oku(os.path.join(SFX1, "kos_davul.mp3")), p["t0"], 0.4)
        if p["s"] == "S09":
            yerlestir(bg, oku(os.path.join(SFX2, "misafir_ugultu.mp3")), p["t0"], 0.3)
        if p["s"] == "S10":
            yerlestir(bg, oku(os.path.join(SFX1, "uzak_davul.mp3")), p["t0"] + 0.2, 0.35)
        if p["s"] == "S11":
            pass
        if p["s"] == "S13":
            yerlestir(bg, oku(os.path.join(SFX1, "davul_vurus.mp3")), p["ses_t"] - 0.1, 0.6)
        if p["s"] == "S06":
            pass
    mix = ses + bg
    fade = np.ones(n, np.float32); L = int(0.5 * SR); fade[-L:] = np.linspace(1, 0, L) if not LOOP else np.linspace(1, 0.6, L)
    return mix * fade

def render(ad="GENC_OSMAN_B1"):
    os.makedirs(os.path.join(KOK, "render"), exist_ok=True)
    wav = os.path.join(SCR, "go_mix.f32")
    miks().astype(np.float32).tofile(wav)
    out = os.path.join(KOK, "render", ad + ".mp4")
    tmp = os.path.join(SCR, "go_tmp.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", wav,
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", tmp], stdin=subprocess.PIPE)
    N = int(TOPLAM * FPS)
    for f in range(N):
        enc.stdin.write(kare(f / FPS).tobytes())
    enc.stdin.close(); enc.wait()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.2:LRA=11",
                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", out], check=True)
    print(out, round(TOPLAM, 2))

if __name__ == "__main__":
    for p in PLAN:
        print(p["s"], p["a"], "t0=%.2f ses=%.2f t1=%.2f klip=%.2f hiz=%.2f" % (p["t0"], p["ses_t"], p["t1"], p["ks"], p["hiz"]))
    print("TOPLAM", round(TOPLAM, 2))
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        Image.fromarray(kare(float(sys.argv[2]))).save(os.path.join(SCR, "go_still.png"))
    elif len(sys.argv) > 1 and sys.argv[1] == "render":
        render()
