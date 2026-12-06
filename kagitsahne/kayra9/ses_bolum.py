"""Bölüm 9 "Mahzen" ses. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son)

Dil: soğuk açılışta "Düşman sayısı: on iki" + BRAAM + cıyaklamalar; iniş: damlalar, drone, fener çıtırtısı,
sürü cıyaklaması, tırmalama, kalp; savaş: çello ostinato + taiko + yaylılar, her kesişte savrulma + et kesik +
cıyak, ısırıkta hırıltı + efor; Kral Sıçan: hırlama + BRAAM; POV: düşüş, kalp, kritikte darbe; seviye: arpej,
koro, çan; ödül: sikke; duvar: piyano + kalp; su: damlalar, cam tonu, drone, "sıra sende"de BRAAM, %92 glitch.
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
END = M['end']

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


def gicirti(t0, d=0.9, g=0.12, f=180):
    n = int(SR * d); tt = np.arange(n) / SR
    fm = f * (1 + 0.25 * np.sin(2 * np.pi * 1.3 * tt)) + 40 * np.sin(2 * np.pi * 37 * tt)
    s = bp(np.sign(np.sin(2 * np.pi * np.cumsum(fm) / SR)) + 0.3 * rng.standard_normal(n), 300, 2500)
    put(sfx, s * fade(n, 0.05, 0.3) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7 * tt))), t0, g, 0.1)


def hisirti_sayfa(t0, d=0.5, g=0.08):
    n = int(SR * d)
    s = bp(rng.standard_normal(n), 1500, 7000) * env(n, 0.04, d * 0.5) * (0.5 + 0.5 * np.abs(np.sin(np.arange(n) / SR * 40)))
    put(sfx, s, t0, g)


def tiki_tak(t0, g=0.1, f=2400, pan=0.0):
    n = int(SR * 0.02)
    put(sfx, bp(rng.standard_normal(n), f * 0.7, f * 1.4) * env(n, 0.001, 0.008), t0, g, pan)


def hafif_adim(t0, g=0.1, pan=0.0):
    put(sfx, lp(adim(0.45), 5000), t0, g, pan)




def cam_tonu(t0, t1, g=0.03, fs=(987.8, 1046.5, 1108.7)):
    n = int((t1 - t0) * SR)
    if n <= 0:
        return
    tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * tt + k) for k, f in enumerate(fs)) / len(fs)
    put(music, s * np.minimum(tt / 1.2, 1) * fade(n, 0.2, 0.4), t0, g)


def wt(i, k):
    return WORDS[i][k][1]



def ciyak(t0, g=0.05, pan=0.0, f0=None, d=None):
    """Sıçan cıyaklaması: hızlı FM cıvıltı."""
    f0 = f0 or rng.uniform(2400, 3800); d = d or rng.uniform(0.06, 0.14)
    n = int(SR * d); tt = np.arange(n) / SR
    f = f0 * (1 + 0.25 * np.sin(2 * np.pi * rng.uniform(25, 45) * tt)) * (1 - 0.2 * tt / d)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.004, d * 0.5)
    put(sfx, s + 0.2 * bp(rng.standard_normal(n), 3000, 7000) * env(n, 0.002, d * 0.3), t0, g, pan)


def tirmalama(t0, t1, g=0.03):
    """Taşta koşan pençeler."""
    t = t0
    while t < t1:
        n = int(SR * 0.015)
        put(sfx, bp(rng.standard_normal(n), 2500, 7000) * env(n, 0.001, 0.006), t, g * rng.uniform(0.5, 1), rng.uniform(-0.7, 0.7))
        t += rng.uniform(0.02, 0.06)


def damla_ses(t0, g=0.05, pan=0.0):
    n = int(SR * 0.1); tt = np.arange(n) / SR
    f = 1200 + 1600 * (1 - tt / tt[-1])
    put(sfx, np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.04), t0, g, pan)


def damlalar(t0, t1, g=0.04):
    t = t0 + rng.uniform(0, 0.5)
    while t < t1:
        damla_ses(t, g * rng.uniform(0.5, 1), rng.uniform(-0.7, 0.7)); t += rng.uniform(0.7, 1.8)


def wt(i, k):
    return WORDS[i][k][1]


# ================================================================ 0) soğuk açılış
w = WORDS["S01"]
sistem_parca("S01", w[1][1] - 0.05, w[4][2] + 0.15, 0.05)               # "Düşman sayısı: on iki"
put(music, braam(2.2, 41.2), 0.0, 0.45)
put(music, sub_drop(1.6), 0.05, 0.2)
for k in range(8):
    ciyak(0.2 + k * 0.2, 0.03, rng.uniform(-0.8, 0.8))
tirmalama(0.0, 2.0, 0.02)
put(sfx, rewind_snd(1.0), HOOK - 0.1, 0.22)

# ================================================================ 1) iniş
drone(HOOK, S.SAVAS, 41.2, 0.05, 220)
damlalar(HOOK, S.SAVAS + 0.5, 0.04)
crackle(HOOK, S.SEVIYE, 3, 0.02)                                          # fener
t = HOOK + 0.05
while t < S.CU1 - 0.2:
    put(sfx, adim(0.6), t, 0.12, -0.1); t += 0.7
for k in range(5):
    ciyak(wt("K01", 0) + 0.3 + k * 0.25, 0.02, rng.uniform(-0.8, 0.8))
for k in range(14):                                                       # "Onlarca": sürü
    ciyak(S.GENIS2 + k * 0.09, 0.035, rng.uniform(-0.9, 0.9))
tirmalama(S.GENIS2, S.SAVAS, 0.025)
for k in range(4):
    heartbeat(S.GENIS2 + 0.2 + k * 0.75, 0.35 + 0.05 * k)
put(sfx, blip(900, 0.06), C["S01"][0] - 0.1, 0.1)
put(sfx, alarm(0.6), C["S01"][0], 0.04)
put(sfx, sword(0.5), wt("K02", 2) - 0.1, 0.3)                            # kılıcı çeker
put(sfx, metal_cinlama(1450, 1.8), wt("K02", 2) + 0.1, 0.12)
put(music, riser(2.0), S.SAVAS - 2.0, 0.08)

# ================================================================ 2) savaş müziği + efektler
cello_ostinato(S.SAVAS, S.YAPIS + 0.2, 0.15, [73.4, 73.4, 87.3, 82.4], 0.06)
for k in range(int((S.YAPIS - S.SAVAS) / 0.6)):
    taiko(S.SAVAS + k * 0.6, 0.22 if k % 2 == 0 else 0.14)
yaylilar(S.SAVAS, S.YAPIS, [146.8, 174.6, 220], 0.025, 2200)
tirmalama(S.SAVAS, S.KRAL, 0.03)
for k, v in enumerate(S.TUM_VUR):
    put(sfx, whoosh(0.25), v - 0.14, 0.18, 0.2 if k % 2 == 0 else -0.2)
    put(sfx, et_kesik(0.4), v, 0.22, -0.4 if k % 2 == 0 else 0.4)
    ciyak(v + 0.01, 0.07, -0.4 if k % 2 == 0 else 0.4, rng.uniform(3500, 4500), 0.12)
for a, h in S.CAN_OLAY:                                                   # ısırıklar
    if a < S.YAPIS:
        put(sfx, snarl(0.3), a, 0.08)
        efor(a + 0.05, 0.35)
# Kral Sıçan
put(sfx, growl(1.6, 55), S.KRAL, 0.35)
put(music, braam(2.0, 36.7), S.KRAL, 0.35)
put(sfx, roar(1.4), S.YAPIS - 0.1, 0.3)

# ================================================================ 3) POV: yere yapışma, kritik
put(sfx, thump(55, 0.5), S.YAPIS + 0.15, 0.45)
efor(S.YAPIS + 0.2, 0.4)
growl_x = growl(2.6, 50)
put(sfx, growl_x, S.YAPIS + 0.3, 0.25)
put(sfx, ses.metal_cinlama(900, 1.2), S.YAPIS + 0.3, 0.06)                # kılıç dişe sürtünür
nefesler(S.YAPIS + 0.4, S.KRITIK, 0.35, 0.05)
for k in range(int((S.KRITIK - S.YAPIS) / 0.45)):
    heartbeat(S.YAPIS + 0.3 + k * 0.45, 0.5)
put(sfx, et_kesik(0.6), S.KRITIK, 0.4)
put(sfx, sword(0.4), S.KRITIK - 0.05, 0.25)
put(music, impact(1.8, 60), S.KRITIK, 0.35)
put(sfx, ciyak(S.KRITIK + 0.05, 0.12, 0.0, 2200, 0.5) or np.zeros(1), S.KRITIK, 0.0)
put(sfx, blip(1500, 0.05), C["S02"][0] - 0.1, 0.1)
drone(S.KRITIK + 0.5, S.SEVIYE, 55.0, 0.04, 300)

# ================================================================ 4) seviye 3 + ödül
put(sfx, blip(1500, 0.05), C["S03"][0] - 0.1, 0.1)
arpeggio(S.SEVIYE + 0.05, [523, 659, 784, 1046, 1318], 0.07, 0.1, 1.6)
koro(S.SEVIYE, S.K04_CU + 0.4, [261.6, 329.6, 392], 0.03)
put(sfx, chime([1046, 1318, 1568], 1.4), S.SV_UC, 0.08)
put(sfx, chime([784, 988, 1175], 1.0), S.CAN60, 0.06)
damlalar(S.SEVIYE, S.SU, 0.035)
drone(S.SEVIYE, S.SU, 55.0, 0.03, 260)
nefes_ver(C["K04"][0] - 0.3, 0.25)
put(sfx, blip(1300, 0.05), C["S04"][0] - 0.1, 0.1)
arpeggio(C["S04"][0] + 0.05, [440, 554, 659, 880], 0.08, 0.08, 1.2)
for k in range(5):
    put(sfx, clink(rng.uniform(3000, 4200)), S.ELD_UP + k * 0.05, 0.12)

# ================================================================ 5) duvar
put(sfx, whoosh(0.35), S.DUVAR - 0.2, 0.08)
pad(S.DUVAR, S.SU + 0.3, [110, 130.8, 164.8], 0.025, 800)
for k in range(5):
    heartbeat(S.CENTIK - 0.3 + k * 0.8, 0.3)
put(music, piano_note(110, 3.0), S.CENTIK, 0.07)

# ================================================================ 6) su birikintisi: yansıma
damlalar(S.SU, END, 0.05)
cam_tonu(S.SU, END + 0.3, 0.03, (740, 784, 830.6))
drone(S.SU, END, 41.2, 0.06, 200)
for k in range(int((END - S.SU) / 0.75)):
    heartbeat(S.SU + 0.4 + k * 0.75, 0.32 + 0.02 * k)
put(sfx, glitch_snd(0.3), C["Y01"][0] - 0.1, 0.06)
put(music, braam(2.4, 36.7), wt("Y02", 3) - 0.1, 0.45)                    # "sıra sende"
put(sfx, blip(1500, 0.04), C["S05"][0] - 0.12, 0.1)
put(sfx, glitch_snd(0.35), S.SENK92 + 0.02, 0.10)
put(sfx, veri_cizirti(0.6, 0.8), S.SENK92, 0.06)
put(music, sub_drop(2.0), END - 0.1, 0.3)

# ================================================================ 7) bitiş kartı
for k, f in enumerate([220, 261.6, 246.9, 196]):
    put(music, piano_note(f, 2.6), END + 0.1 + k * 0.9, 0.08)
pad(END, TOTAL, [110, 130.8, 164.8], 0.03, 800)

# ---- miks
ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
