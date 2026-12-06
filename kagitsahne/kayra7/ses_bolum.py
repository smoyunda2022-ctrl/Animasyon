"""Bölüm 7 "Ayna" ses. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son)

Dil: soğuk açılışta tek sistem sesi ("yüzde doksan üç") + BRAAM + cam tonu; sabah odası: kuş cıvıltısı,
leğende su, damlalar, sıcak pad; ayna yakın planında sürtünen cam tonu + alçak drone (yansıma geç kalır),
kalp atışı; tezgâh: sabah hanı (sakin uğultu, ocak), sandık tezgâha "güm"; kilit: teker tıkırtıları,
klik, kapak gıcırtısı, ışık korosu; günlük: sayfa hışırtısı, mürekkep çizikleri, gerilim yaylıları,
"Mezarlığa"da alçak vuruş; sokak: kasaba ortamı, Umay'ın koşu adımları, kolyede çatlak/kızıl nabız,
yeni görev arpeji; harita: drone + nabız; "gömdüm": hüzünlü piyano, BRAAM; vitrin: adımlar animasyonla
senkron, yansıma durunca ortam kesilir, cam tonu, kalp, BRAAM; gizem kartı: piyano motifi + her soruya tık.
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
import sahne as S

C = CUES
SR = ses.SR
HOOK, END = M["hook"], M["end"]


def sistem_parca(i, a, b, t0):
    """Bir sistem kaydının parçasını (mutlak a..b) sistem sesi işlemiyle t0'a koyar (soğuk açılış için)."""
    a, b = a - C[i][0], b - C[i][0]
    x = load(voice_path(i))[int(max(0, a) * SR):int(b * SR)]
    fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[::512]
    er = np.sqrt((fr ** 2).mean(1))
    act = er[er > er.max() * 0.1]
    x = np.tanh(x * (0.13 / (np.sqrt((act ** 2).mean()) + 1e-9)) * 1.2) / 1.2 * fade(len(x), 0.01, 0.1)
    x = hp(x, 140); dl = int(0.011 * SR); y = x.copy(); y[dl:] += 0.35 * x[:-dl]
    x = reverb(y, 1.2, 0.22, 5000)
    put(vox, x, t0, 1.0)
    ses.voice_mask[int(t0 * SR):int(t0 * SR) + len(x)] = 1.0


def kus(t0, g=0.03, pan=0.0):
    """Sabah kuşu: 2-4 hızlı cıvıltı (frekans süpürme)."""
    for k in range(int(rng.integers(2, 5))):
        n = int(SR * rng.uniform(0.05, 0.09)); tt = np.arange(n) / SR
        f = rng.uniform(2800, 3600) + 1600 * tt / tt[-1]
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.005, 0.03)
        put(sfx, s, t0 + k * rng.uniform(0.09, 0.14), g, pan)


def kuslar(t0, t1, g=0.03, sik=0.7):
    t = t0
    while t < t1:
        kus(t, g * rng.uniform(0.6, 1.0), rng.uniform(-0.8, 0.8))
        t += rng.uniform(sik * 0.6, sik * 1.6)


def cam_tonu(t0, t1, g=0.03, fs=(987.8, 1046.5, 1108.7)):
    n = int((t1 - t0) * SR)
    if n <= 0:
        return
    tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * tt + k) for k, f in enumerate(fs)) / len(fs)
    put(music, s * np.minimum(tt / 1.2, 1) * fade(n, 0.2, 0.4), t0, g)


def gicirti(t0, d=0.9, g=0.12, f=180):
    n = int(SR * d); tt = np.arange(n) / SR
    fm = f * (1 + 0.25 * np.sin(2 * np.pi * 1.3 * tt)) + 40 * np.sin(2 * np.pi * 37 * tt)
    s = bp(np.sign(np.sin(2 * np.pi * np.cumsum(fm) / SR)) + 0.3 * rng.standard_normal(n), 300, 2500)
    put(sfx, s * fade(n, 0.05, 0.3) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7 * tt))), t0, g, 0.1)


def damla(t0, g=0.06, pan=0.0):
    n = int(SR * 0.08); tt = np.arange(n) / SR
    f = 1400 + 1800 * (1 - tt / tt[-1])
    put(sfx, np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.03), t0, g, pan)


def hisirti_sayfa(t0, d=0.5, g=0.08):
    n = int(SR * d)
    s = bp(rng.standard_normal(n), 1500, 7000) * env(n, 0.04, d * 0.5) * (0.5 + 0.5 * np.abs(np.sin(np.arange(n) / SR * 40)))
    put(sfx, s, t0, g)


def cizik(t0, d=0.25, g=0.03):
    """Mürekkep / kalem çiziği."""
    n = int(SR * d); tt = np.arange(n) / SR
    s = bp(rng.standard_normal(n), 3000, 8000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 9 * tt))) * env(n, 0.01, 0.08)
    put(sfx, s, t0, g, -0.1)


def tiki_tak(t0, g=0.1, f=2400, pan=0.0):
    n = int(SR * 0.02)
    put(sfx, bp(rng.standard_normal(n), f * 0.7, f * 1.4) * env(n, 0.001, 0.008), t0, g, pan)


def hafif_adim(t0, g=0.1, pan=0.0):
    put(sfx, lp(adim(0.45), 5000), t0, g, pan)


# ================================================================ 0) soğuk açılış
w = WORDS["S05"]
sistem_parca("S05", w[1][1] - 0.05, w[3][2] + 0.15, 0.05)            # "yüzde doksan üç"
put(music, braam(2.2, 41.2), 0.0, 0.5)
put(music, sub_drop(1.8), 0.05, 0.25)
put(sfx, veri_cizirti(1.6, 0.7), 0.1, 0.08)
cam_tonu(0.0, 2.0, 0.035)
put(sfx, rewind_snd(1.0), HOOK - 0.1, 0.22)

# ================================================================ 1) sabah odası + ayna
ODA0, ODA1 = HOOK, M["tezgah"]
kuslar(ODA0 + 0.2, S.AYNA_K01 + 0.3, 0.035, 0.6)
wind(ODA0, ODA1, 0.015)
pad(ODA0 + 0.2, S.AYNA_K01 + 0.4, [196, 246.9, 293.7, 392], 0.025, 1600)          # sıcak sabah
put(sfx, splash(0.9), S.YIKA0 + 0.05, 0.14, 0.1)                                   # yüzüne su
put(sfx, splash(0.6), S.YIKA0 + 0.45, 0.08, 0.1)
for k in range(6):
    damla(S.YIKA1 - 0.1 + k * 0.17 + rng.uniform(0, 0.05), 0.05, 0.15)
nefes_ver(S.YIKA1 + 0.1, 0.18)
put(sfx, blip(1500, 0.04), C["S01"][0] - 0.12, 0.1)
put(sfx, chime([784, 1046], 0.6), S.SENK94 - 0.02, 0.05)                           # %94 belirir
# ayna yakın planı: sürtünen cam tonu + alçak drone, yansıma geç kalır
cam_tonu(S.AYNA_K01, ODA1 + 0.3, 0.028)
drone(S.AYNA_K01, ODA1 + 0.2, 55.0, 0.045, 240)
put(sfx, glitch_snd(0.25), WORDS["K01"][3][1] + 0.3, 0.05)                        # geç kalan dudak
for k in range(3):
    heartbeat(S.AYNA_YANS - 0.3 + k * 0.62, 0.42 + 0.06 * k)
put(music, riser(1.2), S.AYNA_YANS - 0.4, 0.06)
put(sfx, whoosh(0.4), ODA1 - 0.2, 0.12)

# ================================================================ 2) tezgâh: sandık
TZ0, TZ1 = M["tezgah"], M["gunluk"]
crowd(TZ0, TZ1, 0.03)                                                            # sabah: az kişi
crackle(TZ0, TZ1, 5, 0.03)
kuslar(TZ0, TZ1, 0.012, 1.4)                                                     # dışarıdan, boğuk
adimlar(TZ0, S.SANDIK_IN - 0.4, 0.55, 0.10, 0.3, 0.8)                            # Salim yaklaşır
put(sfx, wood_hit(0.35), S.SANDIK_IN, 0.32, 0.25)                                # sandık tezgâha
put(sfx, thump(60, 0.4), S.SANDIK_IN, 0.22, 0.25)
put(sfx, clink(900) * 0.6, S.SANDIK_IN + 0.02, 0.08, 0.25)                       # demir kuşak
pad(S.K02_YAKIN, M["kilit"] + 0.5, [146.8, 174.6, 220], 0.025, 900)               # şüphe
# ---- kilit
put(sfx, blip(1300, 0.05), C["S02"][0] - 0.1, 0.1)
put(sfx, clink(700) * 0.8, C["S02"][0] + 0.05, 0.10)                             # kilit sarsılır
for a, b in ((S.RAKAM8 - 0.25, S.RAKAM8 + 0.25), (S.RAKAM7 - 0.25, S.RAKAM7 + 0.2)):
    for t in np.linspace(a, b, 7):
        tiki_tak(t, 0.13, 2600)
    put(sfx, clink(1800) * 0.6, b, 0.10)
put(sfx, chime([659, 880, 1046], 0.9), WORDS["K03"][3][1] - 0.05, 0.05)          # "Sv 87"
drone(S.KILIT_K03_YAKIN, M["acil"], 46.2, 0.04, 220)
put(sfx, blip(1700, 0.04), C["S03"][0] - 0.1, 0.1)
put(sfx, clink(2200) * 0.9 + clink(1200) * 0.6, S.KLIK, 0.3)                     # klik
put(sfx, thump(90, 0.2), S.KLIK, 0.15)
gicirti(S.KAPAK, 0.9, 0.12, 150)                                                 # kapak gıcırtısı
koro(S.KAPAK + 0.2, TZ1 + 0.4, [293.7, 370, 440], 0.025)                          # içerden ışık
put(sfx, chime([1046, 1318, 1568], 1.2), S.KAPAK + 0.3, 0.06)

# ================================================================ 3) günlük
G0, G1 = M["gunluk"], M["sokak"]
hisirti_sayfa(G0 - 0.05, 0.6, 0.12)
yaylilar(G0 + 0.2, G1 + 0.3, [110, 130.8, 164.8], 0.03, 1600)                     # gerilim yaylıları
for k in range(len(WORDS["K04"])):
    cizik(WORDS["K04"][k][1] - 0.05, 0.22, 0.025)
put(music, impact(1.6, 55), WORDS["K04"][4][1] - 0.05, 0.25)                      # "Mezarlığa"
put(music, sub_drop(1.6), WORDS["K04"][4][1], 0.15)
for k in range(4):
    heartbeat(C["K05"][0] - 0.1 + k * 0.7, 0.45 + 0.05 * k)
cizik(C["K05"][0] + C["K05"][1] + 0.1, 0.3, 0.035)                                # imza
put(sfx, whoosh(0.4), G1 - 0.2, 0.12)

# ================================================================ 4) sokak: Umay
SK0, SK1 = M["sokak"], M["vitrin"]
crowd(SK0, S.U03_YAKIN, 0.025)
kuslar(SK0, S.HARITA_YAKIN, 0.02, 1.0)
wind(SK0, SK1, 0.02)
adimlar(SK0, SK0 + 0.7, 0.525, 0.12, -0.3, 0.8)                                   # Kayra kapıdan çıkar
t = S.UMAY_GEL
while t < S.UMAY_GEL + 1.0:                                                       # Umay koşar (0.42 sn döngü)
    hafif_adim(t, 0.12, 0.5)
    t += 0.21
nefesler(S.UMAY_GEL + 0.9, S.UMAY_GEL + 2.0, 0.45, 0.04, 0.4)
pad(SK0 + 0.5, S.KOLYE_YAKIN, [196, 246.9, 293.7], 0.02, 1400)
# kolye: çatlak, kızıl nabız
put(sfx, glitch_snd(0.3), S.KOLYE_YAKIN, 0.08)
put(sfx, clink(4800) * 0.5, S.KOLYE_YAKIN + 0.05, 0.10)
cam_tonu(S.KOLYE_YAKIN, S.U02_YAKIN + 0.3, 0.03, (740, 784, 830.6))
for k in range(int((S.U02_YAKIN - S.KOLYE_YAKIN) / 0.6) + 1):
    put(music, thump(48, 0.3), S.KOLYE_YAKIN + 0.2 + k * 0.6, 0.18)
drone(S.U02_YAKIN, S.S04_GENIS, 55.0, 0.03, 300)
# yeni görev
put(sfx, blip(1300, 0.05), C["S04"][0] - 0.1, 0.1)
arpeggio(C["S04"][0] + 0.05, [440, 554, 659, 880], 0.08, 0.08, 1.2)
put(sfx, chime([1046, 1318], 0.7), S.GOREV_BAR, 0.05)
for k in range(2):
    put(sfx, clink(rng.uniform(3200, 4000)), S.GOREV_BAR + 0.05 + k * 0.06, 0.08)
# harita: drone + nabız, kuşlar susar
hisirti_sayfa(M["harita"] + 0.1, 0.4, 0.08)
drone(M["harita"], SK1, 41.2, 0.055, 220)
cam_tonu(S.HARITA_YAKIN, S.U03_YAKIN + 0.2, 0.02, (622.3, 659.3))
for k in range(int((S.U03_YAKIN - M["harita"]) / 0.8)):
    heartbeat(M["harita"] + 0.3 + k * 0.8, 0.35)
# "Seni... kendi ellerimle gömdüm"
for k, f in enumerate([220, 196, 174.6, 164.8]):
    put(music, piano_note(f, 3.0), S.U03_YAKIN + 0.2 + k * 0.95, 0.06)
pad(S.U03_YAKIN, S.SOK_K + 0.4, [110, 130.8, 164.8], 0.025, 700)
put(music, braam(2.4, 36.7), S.SOK_K, 0.5)
put(music, sub_drop(2.0), S.SOK_K + 0.05, 0.28)
put(sfx, whoosh(0.4), SK1 - 0.2, 0.1)

# ================================================================ 5) vitrin: yansıma durur
V0 = SK1
crowd(V0, S.DON, 0.025)
kuslar(V0, S.DON, 0.018, 0.9)
t = V0 + 0.05
while t < S.K_DUR:                                                                # adımlar (yürüme döngüsü 1.05)
    put(sfx, adim(0.7), t, 0.16 if t < S.DON else 0.12, -0.3 + 0.5 * (t - V0) / (S.K_DUR - V0))
    t += 0.525
# DON: ortam kesilir (yansımanın adımı yok), cam tonu + kalp
put(sfx, tape_stop(0.6), S.DON - 0.05, 0.06)
cam_tonu(S.DON, END + 0.3, 0.04)
drone(S.DON, END, 41.2, 0.06, 200)
for k in range(int((END - S.DON) / 0.7)):
    heartbeat(S.DON + 0.4 + k * 0.7, 0.45 + 0.04 * k)
put(sfx, blip(1500, 0.04), C["S05"][0] - 0.12, 0.1)
put(music, braam(2.6, 36.7), S.DON + 1.0, 0.5)                                    # yansıma kameraya döner
put(sfx, veri_cizirti(0.5, 0.8), S.DON + 0.95, 0.07)
put(sfx, glitch_snd(0.35), S.SENK93 + 0.02, 0.10)                                 # %93
put(music, riser(1.6), END - 1.6, 0.08)
put(music, sub_drop(2.0), END - 0.1, 0.3)

# ================================================================ 6) gizem kartı
for k, f in enumerate([220, 261.6, 246.9, 196, 220]):
    put(music, piano_note(f, 2.6), END + 0.1 + k * 1.1, 0.08)
pad(END, TOTAL, [110, 130.8, 164.8], 0.03, 800)
for k in range(5):
    put(sfx, blip(900, 0.03), END + 0.6 + k * 0.45, 0.06)
put(sfx, chime([659, 880], 1.0), END + 0.6 + 5 * 0.45 + 0.2, 0.05)

# ---- miks
ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
