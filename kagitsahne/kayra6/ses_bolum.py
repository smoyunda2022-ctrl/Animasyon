"""Bölüm 6 "Kayıt" ses. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son)

Dil: soğuk açılışta tek sistem sesi ("Durum: Silindi.") + BRAAM; kapıda dinen yağmur, meşale, taş kaldırım
adımları, uzak çan; han dışında boğuk kalabalık + keman, kapı gıcırtısı; içeride canlı han (uğultu, kahkaha,
animasyonla senkron kupa tokuşması, keman ezgisi, ocak çıtırtısı); altın şıngırtısı; yemek: kaşık, yudum,
şifa çanı; oda: boğuk alt kat, gıcırtı, sistem blipleri, sorgu tıkırtısı, "Silindi"de BRAAM + alt düşüş,
mum söner; yansıma: kalp atışı, yükselen gerilim, son vuruş.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "motor"))
os.chdir(HERE)
from timeline import CUES, MARKS as M, TOTAL, voice_path
import ses
os.makedirs("render", exist_ok=True)
ses.baslat(TOTAL)
ses.sesleri_yukle(CUES, voice_path)
from ses import *
from words import WORDS
import han

C = CUES
SR = ses.SR

# sahne.py ile aynı olay anları
HOOK = M["hook"]
GATE_YAKIN = 3.65
GOREV_AN = 4.55
KAPI_AC = M["dis"] + 1.0
SIKKE_UC = M["envanter"] + 0.75
SIKKE_EL = SIKKE_UC + 0.75
UZAT = C["K07"][0] + 0.85
ODEME = M["odeme"]
ISIR0, ISIR1 = ODEME + 0.35, ODEME + 1.05
TEPSI = M["masa"] + 1.35
KOY = C["G01"][0] + 0.15
HANCI_GIT = C["G01"][0] + 2.7
YEMEK = M["yemek"]
ICME0, ICME1 = YEMEK + 2.45, YEMEK + 3.75
SILME = C["S02"][0] + 1.35
CAN_DOL = C["S02"][0] + 1.5
ODA, MUM, YANS, SORGU, END = M["oda"], M["mum"], M["yansima"], M["sorgu"], M["end"]
SILINDI = WORDS["S01"][5][1]


def sistem_parca(i, a, b, t0):
    """Bir sistem kaydının parçasını (a..b sn) sistem sesi işlemiyle t0'a koyar (soğuk açılış için)."""
    x = load(voice_path(i))[int(a * SR):int(b * SR)]
    fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[::512]
    er = np.sqrt((fr ** 2).mean(1))
    act = er[er > er.max() * 0.1]
    x = np.tanh(x * (0.13 / (np.sqrt((act ** 2).mean()) + 1e-9)) * 1.2) / 1.2 * fade(len(x), 0.01, 0.1)
    x = hp(x, 140); dl = int(0.011 * SR); y = x.copy(); y[dl:] += 0.35 * x[:-dl]
    x = reverb(y, 1.2, 0.22, 5000)
    put(vox, x, t0, 1.0)
    ses.voice_mask[int(t0 * SR):int(t0 * SR) + len(x)] = 1.0


def keman(t0, t1, g=0.05, pan=-0.35, boguk=None):
    """Han kemancısı: neşeli halk ezgisi (testere + vibrato + yay hışırtısı)."""
    ezgi = [(587, .3), (659, .3), (740, .6), (659, .3), (587, .3), (494, .6), (587, .3), (659, .3), (740, .3),
            (880, .3), (740, .6), (659, .6), (587, .3), (494, .3), (440, .6), (494, .3), (587, .9)]
    t = t0
    k = 0
    while t < t1:
        f, d = ezgi[k % len(ezgi)]
        n = int(SR * d * 1.02); tt = np.arange(n) / SR
        vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * tt) * np.minimum(tt / 0.12, 1)
        ph = np.cumsum(f * vib) / SR
        s = (2 * (ph % 1) - 1) * 0.6 + 0.4 * np.sin(2 * np.pi * ph * 2)
        s = bp(s, 400, 4200) + bp(rng.standard_normal(n), 2500, 6000) * 0.05
        s *= env(n, 0.04, d * 0.35)
        if boguk:
            s = lp(s, boguk)
        put(music, s, t, g, pan)
        t += d; k += 1


def bas_tutum(t0, t1, g=0.04, pan=0.2, boguk=None):
    """Keman eşliği: bodhran benzeri davul (yerel vuruş)."""
    t = t0
    k = 0
    while t < t1:
        s = thump(70 if k % 2 == 0 else 95, 0.18)
        if boguk:
            s = lp(s, boguk)
        put(music, s, t, g * (1.0 if k % 2 == 0 else 0.6), pan)
        t += 0.3; k += 1


def gicirti(t0, d=0.9, g=0.12, f=180):
    n = int(SR * d); tt = np.arange(n) / SR
    fm = f * (1 + 0.25 * np.sin(2 * np.pi * 1.3 * tt)) + 40 * np.sin(2 * np.pi * 37 * tt)
    s = bp(np.sign(np.sin(2 * np.pi * np.cumsum(fm) / SR)) + 0.3 * rng.standard_normal(n), 300, 2500)
    put(sfx, s * fade(n, 0.05, 0.3) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7 * tt))), t0, g, 0.1)


def kahkaha(t0, g=0.05, pan=0.3, boguk=None):
    """Uzak kahkaha: ritmik 'ha-ha' formant darbeleri."""
    for k in range(int(rng.integers(3, 6))):
        n = int(SR * 0.13); tt = np.arange(n) / SR
        f0 = rng.uniform(150, 230)
        s = bp(rng.standard_normal(n) * 0.6 + np.sign(np.sin(2 * np.pi * f0 * tt)), 500, 1600) * env(n, 0.01, 0.05)
        if boguk:
            s = lp(s, boguk)
        put(sfx, s, t0 + k * 0.17, g * (1 - k * 0.12), pan)


def altin_sesi(t0, g=0.35, pan=0.0):
    put(sfx, clink(rng.uniform(3200, 4200)), t0, g, pan)
    put(sfx, clink(rng.uniform(2600, 3000)) * 0.6, t0 + 0.03, g, pan)


def tokus_anlari(t0, t1, faz):
    out, prev = [], False
    for t in np.arange(t0, t1, 1 / 60):
        a = bool(han.eylem("tokus", t, faz)["tokus_an"])
        if a and not prev:
            out.append(t)
        prev = a
    return out


# ================================================================ 0) soğuk açılış
w = WORDS["S01"]
sistem_parca("S01", w[4][1] - C["S01"][0] - 0.05, w[5][2] - C["S01"][0] + 0.12, 0.05)    # "Durum: Silindi."
put(music, braam(2.2, 43.65), 0.0, 0.55)
put(sfx, veri_cizirti(1.6, 0.7), 0.1, 0.10)
put(music, sub_drop(1.8), 0.05, 0.25)
put(sfx, rewind_snd(1.0), HOOK - 0.1, 0.22)

# ================================================================ 1) şehir kapısı
yagmur_katman(HOOK, GATE_YAKIN + 1.6, 0.16)
rain(HOOK, GATE_YAKIN + 1.4, 0.05)
crackle(HOOK, M["dis"], 18, 0.04)                         # meşaleler
wind(HOOK, M["han"], 0.04)
adimlar(HOOK + 0.25, GATE_YAKIN, 0.575, 0.22, 0.0, 0.8)
put(sfx, bell(196, 4.0), HOOK + 0.9, 0.06, 0.4)          # uzak çan: şehir
put(sfx, bell(196, 4.0), HOOK + 2.6, 0.045, 0.4)
pad(HOOK + 0.3, M["dis"] + 0.6, [146.8, 220, 293.7, 370], 0.03, 1500)          # varış: sıcak, huzurlu
arpeggio(GOREV_AN, [523, 659, 784, 1046], 0.08, 0.10, 1.2)                   # görev tamamlandı

# ================================================================ 2) han dışı
crowd(M["dis"], M["han"] + 0.3, 0.05)
keman(M["dis"], M["han"], 0.035, -0.1, boguk=900)
adimlar(M["dis"] + 0.2, KAPI_AC + 0.3, 0.55, 0.18, 0.0, 0.7)
gicirti(KAPI_AC - 0.05, 0.75, 0.10, 220)
put(sfx, whoosh(0.5), M["han"] - 0.3, 0.12)

# ================================================================ 3-5) han içi (canlı, sürekli)
HAN0, HAN1 = M["han"], ODA
crowd(HAN0, HAN1, 0.075)
crackle(HAN0, HAN1, 9, 0.05)
keman(HAN0, HAN1, 0.05, -0.4)
bas_tutum(HAN0, HAN1, 0.035, -0.2)
for k, t in enumerate(np.arange(HAN0 + 0.6, HAN1 - 0.5, 2.3)):
    kahkaha(t + rng.uniform(-0.4, 0.4), 0.04 if k % 2 else 0.03, rng.uniform(-0.6, 0.6))
for t in np.arange(HAN0 + 0.3, HAN1, 0.9):              # uzak kaşık/tabak şıngırtıları
    put(sfx, clink(rng.uniform(2400, 3600)) * 0.5, t + rng.uniform(0, 0.6), 0.025, rng.uniform(-0.8, 0.8))
# animasyonla senkron kupa tokuşmaları (geniş plan + masa arka planı)
for faz, pan in ((0.0, -0.5), (2.1, 0.4)):
    for t in tokus_anlari(HAN0, M["tezgah"], faz):
        put(sfx, clink(1500) * 0.8 + clink(1900) * 0.5, t, 0.16, pan)
    for t in tokus_anlari(M["masa"], HAN1, faz):
        put(sfx, lp(clink(1500) + clink(1900) * 0.6, 3000), t, 0.05, pan)
adimlar(HAN0 + 0.1, M["tezgah"] + 0.2, 0.525, 0.16, -0.2, 0.6)       # ahşap döşemede

# ---- tezgâh: envanter + altın
put(sfx, blip(1300, 0.04), M["envanter"] + 0.05, 0.12)
put(sfx, chime([880, 1320], 0.5), M["envanter"] + 0.08, 0.06)
for k in range(3):
    put(sfx, chime([1568 + 200 * k, 2093], 0.6), SIKKE_UC + 0.12 * k, 0.06)          # sikke belirir
    altin_sesi(SIKKE_EL + 0.12 * k, 0.22, -0.3)                                       # avuca iner
for k in range(3):
    altin_sesi(ODEME + 0.04 * k, 0.26, 0.15)                                          # hancının eline
put(sfx, chime([1046, 1318], 0.7), ODEME + 0.15, 0.06)                                # Eld düştü
put(sfx, clink(4200) * 0.7, ISIR0 + 0.22, 0.2, 0.2)                                   # dişle kontrol
put(sfx, bp(rng.standard_normal(int(SR * 0.25)), 600, 3000) * env(int(SR * 0.25), 0.02, 0.08),
    ISIR1 + 0.25, 0.08, 0.2)                                                         # cebe
put(sfx, whoosh(0.35), C["G02"][0] - 0.15, 0.06)

# ---- masa
put(sfx, wood_hit(0.3), M["masa"] + 0.25, 0.16)                                        # banka oturur
gicirti(M["masa"] + 0.3, 0.5, 0.05, 160)
adimlar(M["masa"] + 0.3, TEPSI, 0.55, 0.12, 0.4, 0.6)                                  # hancı gelir
put(sfx, wood_hit(0.25), KOY - 0.05, 0.22, 0.2)                                        # kâse
put(sfx, wood_hit(0.25), KOY + 0.12, 0.18, 0.25)                                       # kupa
adimlar(HANCI_GIT, HANCI_GIT + 1.5, 0.55, 0.12, 0.5, 0.6)
t = max(YEMEK - 0.2, KOY + 0.4)
while t < ICME0 - 0.2:                                                                 # kaşık kâseye değer
    put(sfx, clink(rng.uniform(3300, 3800)) * 0.7, t + 0.05, 0.10, -0.2)
    put(sfx, bp(rng.standard_normal(int(SR * 0.2)), 400, 2000) * env(int(SR * 0.2), 0.03, 0.06), t + 0.65, 0.04)
    t += 1.25
put(sfx, wood_hit(0.2), ICME0 + 0.05, 0.1, 0.1)
gulp(ICME0 + 0.55)
put(sfx, wood_hit(0.25), ICME1 + 0.05, 0.16, 0.1)
nefes_ver(ICME1 + 0.2, 0.25)
arpeggio(CAN_DOL, [392, 523, 659, 784, 1046], 0.07, 0.14, 1.4)                         # şifa
put(sfx, chime([1568, 2093], 1.2), CAN_DOL + 0.4, 0.06)

# ================================================================ 6) oda
put(sfx, whoosh(0.5), ODA - 0.25, 0.08)
n = int((END - ODA) * SR)
alt = lp(rng.standard_normal(n), 500) * 0.4
put(sfx, alt * fade(n, 0.8, 0.5), ODA, 0.05)                                           # alt kat uğultusu
keman(ODA, MUM, 0.018, 0.5, boguk=500)
for t in np.arange(ODA + 1.0, MUM, 3.3):
    kahkaha(t + rng.uniform(0, 1), 0.02, 0.5, boguk=600)
gicirti(ODA + 0.4, 0.8, 0.07, 140)                                                     # yatak gıcırtısı
crackle(ODA, MUM, 3, 0.015)                                                            # mum fitili
drone(ODA + 0.5, SORGU, 55.0, 0.05, 260)
for k, f in enumerate([220, 261.6, 246.9, 196, 220, 174.6]):                           # yalnız piyano
    put(music, piano_note(f, 3.2), ODA + 0.8 + k * 2.9, 0.055)
for i in ("S03", "S04", "S05", "S01", "S06"):
    put(sfx, blip(1500, 0.04), C[i][0] - 0.12, 0.1)
put(sfx, chime([660, 880], 0.4), C["S03"][0] - 0.05, 0.04)
# sorgu: tıkırtı hızlanır, cızırtı, yükselen gerilim
saat_tiki(SORGU, M["kayit"] - 0.1, 0.18, 0.07, 3200)
put(sfx, veri_cizirti(M["kayit"] - SORGU, 0.4), SORGU, 0.04)
put(music, riser(M["kayit"] - SORGU + 0.2), SORGU, 0.10)
put(sfx, glitch_snd(0.5), M["kayit"], 0.12)
drone(M["kayit"], MUM, 41.2, 0.08, 220)
put(music, braam(3.0, 41.2), SILINDI - 0.02, 0.6)                                      # "Silindi"
put(music, sub_drop(2.4), SILINDI, 0.35)
put(sfx, glitch_snd(0.4), SILINDI + 0.05, 0.10)
for k in range(5):
    heartbeat(C["K06"][0] + 0.2 + k * 0.85, 0.5)
pad(C["S06"][0] - 0.2, MUM + 0.3, [110, 130.8, 155.6], 0.03, 700)
# mum söner
put(sfx, whoosh(0.25) * 0.8, MUM - 0.05, 0.12)
put(sfx, hp(rng.standard_normal(int(SR * 0.15)), 2500) * env(int(SR * 0.15), 0.005, 0.05), MUM, 0.05)

# ================================================================ 7) yansıma
n = int((END - YANS + 0.6) * SR)
tt = np.arange(n) / SR
ton = sum(np.sin(2 * np.pi * f * tt) for f in (987.8, 1046.5, 1108.7)) / 3                # sürtünen cam tonu
put(music, ton * np.minimum(tt / 1.5, 1) * fade(n, 0.3, 0.3), YANS, 0.03)
for k in range(4):
    heartbeat(YANS + 0.3 + k * 0.7, 0.55 + 0.1 * k)
put(music, riser(1.8), YANS + 0.1, 0.08)
put(music, braam(2.5, 36.7), YANS + 1.9, 0.5)                                           # yansıma bakar
put(sfx, veri_cizirti(0.5, 0.8), YANS + 1.9, 0.06)
put(music, sub_drop(2.0), END - 0.1, 0.3)
put(music, piano_note(110, 3.0), END + 0.2, 0.1)

# ---- miks
ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
