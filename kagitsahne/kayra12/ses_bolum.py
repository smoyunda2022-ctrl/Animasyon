"""Bölüm 12 "Sağ El" ses. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son)
Dil: soğuk açılış BRAAM + metal; giriş: gök gürültüsü, her yazıda darbe; aksiyon: taiko + çello ostinato +
yaylılar, kılıç kapılır, savrulur (whoosh), hit-stop, metal sürtünme, kıvılcım; boğazda yüksek gerilim teli + kalp;
3 GÜN: kazıma; kolye: zincir kopar, cam çınlaması söner; Avcı: veri cızırtısı, braam, alarm, sub.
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


def wt(i, k):
    return WORDS[i][k][1]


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


def gicirti(t0, d=0.9, g=0.12, f=180, pan=0.5):
    n = int(SR * d); tt = np.arange(n) / SR
    fm = f * (1 + 0.25 * np.sin(2 * np.pi * 1.3 * tt)) + 40 * np.sin(2 * np.pi * 37 * tt)
    s = bp(np.sign(np.sin(2 * np.pi * np.cumsum(fm) / SR)) + 0.3 * rng.standard_normal(n), 300, 2500)
    put(sfx, s * fade(n, 0.05, 0.3) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7 * tt))), t0, g, pan)


def cam_tonu(t0, t1, g=0.03, fs=(987.8, 1046.5, 1108.7)):
    n = int((t1 - t0) * SR)
    if n <= 0:
        return
    tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * tt + k) for k, f in enumerate(fs)) / len(fs)
    put(music, s * np.minimum(tt / 1.2, 1) * fade(n, 0.2, 0.4), t0, g)




def kurek(t0, g=0.3, pan=0.0):
    """Kürek toprağa: metal ağız + ezilen toprak."""
    n = int(SR * 0.25)
    put(sfx, lp(rng.standard_normal(n), 1400) * env(n, 0.003, 0.12), t0, g, pan)
    put(sfx, thump(80, 0.15), t0, g * 0.7, pan)
    put(sfx, metal_cinlama(rng.uniform(900, 1200), 0.25), t0, g * 0.12, pan)


def toprak_dok(t0, g=0.15, pan=0.3):
    n = int(SR * 0.4)
    put(sfx, bp(rng.standard_normal(n), 300, 2500) * env(n, 0.02, 0.25), t0, g, pan)


def tirmala(t0, d=0.5, g=0.08, pan=0.0):
    """Tırnak tahtada: kısa, pürüzlü sürtme darbeleri."""
    for k in range(int(d / 0.12)):
        n = int(SR * 0.09); tt = np.arange(n) / SR
        s = bp(rng.standard_normal(n), 1800, 6000) * (0.5 + 0.5 * np.sin(2 * np.pi * 90 * tt)) * env(n, 0.005, 0.06)
        put(sfx, s, t0 + k * 0.12 + rng.uniform(0, 0.03), g, pan)


def kurek(t0, g=0.3, pan=0.0):
    """Kürek toprağa: metal ağız + ezilen toprak."""
    n = int(SR * 0.25)
    put(sfx, lp(rng.standard_normal(n), 1400) * env(n, 0.003, 0.12), t0, g, pan)
    put(sfx, thump(80, 0.15), t0, g * 0.7, pan)
    put(sfx, metal_cinlama(rng.uniform(900, 1200), 0.25), t0, g * 0.12, pan)


def toprak_dok(t0, g=0.15, pan=0.3):
    n = int(SR * 0.4)
    put(sfx, bp(rng.standard_normal(n), 300, 2500) * env(n, 0.02, 0.25), t0, g, pan)


def tirmala(t0, d=0.5, g=0.08, pan=0.0):
    """Tırnak tahtada: kısa, pürüzlü sürtme darbeleri."""
    for k in range(int(d / 0.12)):
        n = int(SR * 0.09); tt = np.arange(n) / SR
        s = bp(rng.standard_normal(n), 1800, 6000) * (0.5 + 0.5 * np.sin(2 * np.pi * 90 * tt)) * env(n, 0.005, 0.06)
        put(sfx, s, t0 + k * 0.12 + rng.uniform(0, 0.03), g, pan)



from ses import metal_cinlama as _mc


def carpisma(t0, g=1.0, pan=0.0, f0=None):
    f0 = f0 or rng.uniform(1250, 1650)
    put(sfx, metal_cinlama(f0, 1.6), t0, 0.22 * g, pan)
    put(sfx, metal_cinlama(f0 * 1.47, 0.9), t0, 0.1 * g, -pan)
    put(sfx, noise_burst(0.06, 2500), t0, 0.25 * g, pan)
    put(sfx, thump(90, 0.12), t0, 0.25 * g)


def gerilim_teli(t0, t1, g=0.04, f=1480):
    """Yükselen, titreyen yüksek yay teli (bıçak boğazda)."""
    n = int((t1 - t0) * SR)
    if n <= 0:
        return
    tt = np.arange(n) / SR
    fr = f * (1 + 0.06 * tt / (t1 - t0)) * (1 + 0.004 * np.sin(2 * np.pi * 6 * tt))
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) + 0.3 * np.sin(2 * np.pi * np.cumsum(fr * 1.5) / SR)
    put(music, s * np.minimum(tt / 0.6, 1) * fade(n, 0.05, 0.2), t0, g)


def kazima(t0, d, g=0.12):
    for k in range(int(d / 0.09)):
        n = int(SR * 0.08)
        put(sfx, bp(rng.standard_normal(n), 500, 3500) * env(n, 0.005, 0.05), t0 + k * 0.09, g, 0.2)


def zincir(t0, g=0.2):
    for k in range(8):
        put(sfx, clink(rng.uniform(2800, 4500)), t0 + k * 0.03 + rng.uniform(0, 0.02), g * rng.uniform(0.5, 1), rng.uniform(-0.5, 0.5))


# ================================================================ 0) soğuk açılış
put(music, braam(2.4, 41.2), 0.0, 0.45)
put(music, sub_drop(1.6), 0.05, 0.25)
put(sfx, metal_cinlama(1500, 2.0), 0.02, 0.12)
gerilim_teli(0.0, M["once"], 0.03, 1760)
heartbeat(0.6, 0.4); heartbeat(1.4, 0.45)
put(sfx, whoosh(0.4), M["once"] - 0.35, 0.12)
# ================================================================ 1) giriş
rain(S.INTRO, HOOK, 0.06)
for tt in (S.INTRO, S.I2, S.I3):
    put(music, impact(1.2, 70), tt, 0.28)
    put(sfx, thump(55, 0.3), tt, 0.35)
put(sfx, thunder(2.5), S.I2 - 0.02, 0.35)
toprak_dok(S.I2, 0.25, 0.0)
drone(S.INTRO, HOOK + 2, 36.7, 0.08, 240)
put(music, braam(1.6, 43.65), S.I3 + 0.1, 0.3)
put(sfx, rewind_snd(0.9), HOOK - 0.3, 0.2)
# ================================================================ 2) aksiyon
ruzgar(HOOK, M["end"], 0.05)
put(sfx, blip(1500, 0.05), C["S01"][0] - 0.1, 0.1)
put(sfx, veri_cizirti(S.KAP - HOOK, 0.6), HOOK + 0.4, 0.03)
for k in range(5):
    heartbeat(HOOK + 0.4 + k * 0.55, 0.3 + 0.05 * k)
put(music, riser(S.KAP - HOOK), HOOK, 0.07)
put(sfx, whoosh(0.3), S.KAP - 0.5, 0.18)                                   # el atılır
put(sfx, metal_cinlama(1300, 0.8), S.KAP - 0.2, 0.12)                    # kabza kapılır
put(sfx, thump(70, 0.25), S.KAP - 0.2, 0.3)
put(music, braam(1.8, 41.2), S.KAP, 0.32)
A0, A1 = S.KAP, S.SENK
cello_ostinato(A0, A1, 0.13, [73.4, 73.4, 87.3, 82.4], 0.08)
yaylilar(A0, S.YAZI, [146.8, 174.6, 220], 0.03, 2400)
for k in range(int((A1 - A0) / 0.45)):
    tt = A0 + k * 0.45
    if not (S.VURUS - 0.1 <= tt < S.VURUS + 0.3):
        taiko(tt, 0.22 if k % 2 == 0 else 0.14)
put(sfx, sword(0.5), S.KAP + 0.15, 0.3)                                   # kılıç kalkar
put(sfx, whoosh(0.35), S.SAVUR, 0.3, 0.3)                                 # SAVURMA
efor(S.SAVUR + 0.05, 0.35, -0.2)
put(music, impact(1.6, 60), S.VURUS, 0.35)                                # bilek yakalanır, durur
put(sfx, thump(60, 0.4), S.VURUS, 0.45)
carpisma(S.VURUS, 0.6, 0.2, 1700)
nefesler(S.VURUS + 0.2, S.IP, 0.32, 0.06, 0.0, 1.5)
gerilim_teli(S.H_NECK, S.IP, 0.035, 1660)
put(sfx, whoosh(0.3), S.IP + 0.05, 0.28)
carpisma(S.KESIS, 1.4, 0.3, 1400)                                         # taşa: kıvılcım
put(sfx, noise_burst(0.15, 1200), S.KESIS, 0.2)
put(music, braam(1.4, 46.2), S.KESIS, 0.25)
rustle(S.KESIS + 0.1, 0.5, 0.06)
adimlar(S.KAC, S.KAC + 1.2, 0.21, 0.12, 0.5, 0.8)                         # haydut kaçar
put(sfx, blip(1500, 0.05), C["S02"][0] - 0.1, 0.1)
put(sfx, glitch_snd(0.5), S.DOKUZ - 0.05, 0.15)
put(music, impact(1.4, 70), S.DOKUZ, 0.18)
# ================================================================ 3) boğaz + eski Kayra
put(sfx, metal_cinlama(1800, 1.5), S.BOGAZ, 0.12)
put(music, braam(2.2, 38.9), S.BOGAZ, 0.35)
gerilim_teli(S.BOGAZ, S.YAZI, 0.04, 1480)
drone(S.BOGAZ, S.KOLYE, 32.7, 0.1, 200)
for k in range(7):
    heartbeat(S.BOGAZ + 0.2 + k * 0.62, 0.45)
nefesler(S.BOGAZ, S.Y01_T, 0.3, 0.06, 0.0, 1.5)
koro(S.Y01_T, S.YAZI + 1.5, [110, 130.8, 164.8], 0.02)
put(music, sub_drop(2.0), S.Y01_T, 0.22)
put(sfx, glitch_snd(0.3), S.Y01_T, 0.08)
put(sfx, et_kesik(0.3), S.GUN, 0.08)
# ================================================================ 4) 3 GÜN
kazima(S.YAZ0, S.YAZ1 - S.YAZ0, 0.12)
put(music, impact(1.6, 55), S.YAZ1, 0.25)
put(sfx, blip(1500, 0.05), C["S03"][0] - 0.1, 0.1)
put(sfx, veri_cizirti(2.0, 0.8), C["S03"][0], 0.03)
pad(S.YAZ1, S.KOLYE, [98, 116.5, 146.8], 0.03, 900)
# ================================================================ 5) kolye
put(music, riser(S.KOPAR - S.KOLYE), S.KOLYE, 0.09)
heartbeat(S.KOLYE + 0.2, 0.5); heartbeat(S.KOLYE + 0.7, 0.55)
zincir(S.KOPAR, 0.25)
put(sfx, whoosh(0.4), S.KOPAR, 0.25)
put(music, braam(2.0, 41.2), S.KOPAR, 0.4)
cam_tonu(S.KOPAR, S.S04_T + 0.6, 0.03, (1046.5, 1318.5))
put(sfx, wood_hit(0.2), S.S04_T + 0.35, 0.12)                             # çukur dibine düşer
put(sfx, blip(1500, 0.05), C["S04"][0] - 0.1, 0.1)
put(sfx, glitch_snd(0.4), C["S04"][0] + 0.3, 0.1)
drone(S.KOLYE, S.AVCI, 36.7, 0.07, 220)
# ================================================================ 6) Y02 + Avcı
put(sfx, glitch_snd(0.3), S.Y02_T + 0.2, 0.08)
put(music, sub_drop(1.5), S.DONUS, 0.2)
nefesler(S.DONUS, S.AVCI + 0.6, 0.3, 0.06, 0.0, 1.6)
put(sfx, veri_cizirti(S.ATAK - S.AVCI, 1.0), S.AVCI, 0.06)
put(sfx, glitch_snd(0.5), S.AVCI + 0.2, 0.15)
put(music, braam(2.0, 36.7), S.AVCI + 0.2, 0.35)
for k in range(8):
    heartbeat(S.AVCI + 0.6 + k * (0.5 - 0.03 * k), 0.4 + 0.04 * k)
put(sfx, blip(1500, 0.05), C["S05"][0] - 0.1, 0.1)
put(sfx, alarm(0.8), C["S05"][0] + 0.1, 0.06)
put(music, riser(M["end"] - S.ATAK), S.ATAK, 0.12)
put(sfx, glitch_snd(0.8), S.ATAK, 0.2)
put(music, braam(2.6, 32.7), M["end"] - 0.25, 0.5)
put(music, impact(2.0, 50), M["end"] - 0.25, 0.4)
taiko(M["end"] + 0.2, 0.5, 46)

ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
