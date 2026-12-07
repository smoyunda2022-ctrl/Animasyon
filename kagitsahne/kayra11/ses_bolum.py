"""Bölüm 11 "Boş Mezar" ses. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son)
Dil: soğuk açılış: BRAAM + sistem; geri dönüş: yağmur, gök gürültüsü, toprak yarılır, el çıkar; demirci: ocak, sikkeler,
kızgın kolye suya değil buhar tıslaması, mavi uyanış çanı; sokak: cam tonu, Avcı cızırtısı kesilir; mezarlık: rüzgâr,
karga, baykuş, gıcırdayan fener, kürek darbeleri (kazı montajıyla senkron), tahtaya "tok", kapak gıcırtısı, tırmalama,
kalp atışı, drone/koro; S04/S05 glitch; Y01 BRAAM + sub.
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


# ================================================================ 0) soğuk açılış
put(music, braam(2.2, 41.2), 0.0, 0.38)
put(music, sub_drop(1.6), 0.1, 0.2)
put(sfx, blip(1500, 0.05), 0.02, 0.08)
put(sfx, rewind_snd(0.6), M["once"] - 0.3, 0.18)
# ================================================================ 1) geri dönüş: O gece
FB = M["fb"]
rain(FB, HOOK, 0.06)
put(sfx, thunder(3.0), FB + 0.05, 0.3)
drone(FB, HOOK, 36.7, 0.08, 250)
heartbeat(FB + 0.6, 0.35); heartbeat(FB + 1.3, 0.4)
put(sfx, thump(45, 0.5), S.ELM - 0.05, 0.4)                               # toprak yarılır
toprak_dok(S.ELM, 0.25, 0.0)
put(music, impact(1.6, 60), S.ELM, 0.25)
put(sfx, thunder(2.5), S.CIKTI - 0.05, 0.4)
put(music, braam(1.8, 43.65), S.CIKTI, 0.3)
put(sfx, rewind_snd(1.0), HOOK - 0.1, 0.22)
# ================================================================ 2) demirci (gece yarısı)
crackle(HOOK, S.D01_CU, 4, 0.035)
put(sfx, blip(1500, 0.05), C["S02"][0] - 0.1, 0.1)
for k in range(6):
    put(sfx, clink(rng.uniform(3000, 4200)), S.ODE - 0.1 + k * 0.06, 0.12)
crackle(S.KOLYE_T, S.D01_CU, 8, 0.05)
put(sfx, whoosh(0.5), S.KOLYE_T - 0.1, 0.06)
hisirti(S.ONAR - 0.1, 0.6, 0.12)                                         # kızgın metal
put(music, chime([880, 1318.5, 1760], 2.0), S.ONAR, 0.08)                # mavi uyanış
put(music, impact(1.2, 80), S.ONAR, 0.12)
crackle(S.D01_CU, S.K01_T, 3, 0.025)
put(music, piano_note(146.8, 2.4), S.D01_CU + 0.1, 0.05)
drone(S.OLU - 0.2, S.GIZ, 41.2, 0.06, 220)                                # "ama ölüleri değil"
put(sfx, blip(1500, 0.05), C["S03"][0] - 0.1, 0.1)
put(music, chime([1046.5, 1568], 1.5), S.GIZ + 0.1, 0.05)
cam_tonu(S.AVCI_T, S.SABIT + 0.4, 0.025)
put(sfx, veri_cizirti(S.SABIT - S.AVCI_T, 0.8), S.AVCI_T, 0.05)
put(sfx, glitch_snd(0.4), S.SABIT - 0.05, 0.12)
put(music, piano_note(220, 2.0), S.K01_T + 0.1, 0.05)
# ================================================================ 3) mezarlık
MZ = S.MEZAR
ruzgar(MZ, END, 0.06)
crickets(MZ, S.KAZI, 0.012)
drone(MZ, S.TABUT, 36.7, 0.07, 240)
koro(MZ + 0.5, S.TABUT, [146.8, 174.6], 0.012)
put(music, braam(1.6, 41.2), MZ, 0.2)
gicirti(MZ + 0.1, 1.4, 0.05, 140, -0.4)                                   # demir kapı
for k in range(5):
    gicirti(MZ + 1.6 + k * 1.3, 0.5, 0.012, 300, -0.5)                    # fener sallanır
put(sfx, noise_burst(0.3, 1200), MZ + 1.3, 0.04, -0.5)  # karga havalanır
baykus(MZ + 3.0, 0.05, 0.6)
adimlar(MZ, S.H01_CU - 0.4, 0.6, 0.08, 0.0, 0.8)
heartbeat(S.H01_CU + 0.3, 0.25); heartbeat(S.H01_CU + 1.2, 0.25)
kurek(S.KAZ, 0.35, 0.1)
# ================================================================ 4) kazı montajı (0.85 sn döngü)
t = S.KAZI
k = 0
while t < S.TABUT - 0.2:
    kurek(t + 0.85 * 0.45 if k % 2 else t + 0.4, 0.3, 0.1 if k % 2 == 0 else -0.1)
    toprak_dok(t + 0.7, 0.12, 0.4)
    efor(t + 0.38, 0.12, 0.0)
    t += 0.85; k += 1
nefesler(S.KAZI, S.TABUT, 0.42, 0.04)
taiko(S.KAZI, 0.15); taiko(S.KAZI + 1.7, 0.15)
put(music, riser(S.TABUT - S.KAZI), S.KAZI, 0.06)
# ================================================================ 5) tabut
put(sfx, wood_hit(0.4), S.TOK, 0.45)                                      # tahtaya "tok"
put(sfx, thump(60, 0.4), S.TOK, 0.4)
gicirti(S.ACIL0, S.ACIL1 - S.ACIL0 + 0.2, 0.08, 110, 0.0)                 # kapak kayar
put(music, braam(2.4, 38.9), S.ACIL1, 0.35)                               # boş
put(music, sub_drop(1.8), S.ACIL1, 0.2)
drone(S.ACIL1, END, 32.7, 0.08, 200)
for k in range(3):
    heartbeat(S.ACIL1 + 0.6 + k * 0.7, 0.35)
# ================================================================ 6) kapak + tırnaklar
tirmala(S.KAPAK + 0.3, 0.6, 0.07, -0.3)
tirmala(S.KAPAK + 1.6, 0.5, 0.06, 0.3)
koro(S.KAPAK, S.H02_T, [130.8, 155.6], 0.015)
put(music, impact(1.4, 70), S.EL_CU, 0.15)
put(sfx, whoosh(0.3), S.EL_CU - 0.1, 0.05)
put(music, piano_note(110, 3.0), S.EL_SON, 0.08)
for k in range(4):
    heartbeat(S.EL_SON + 0.3 + k * 0.55, 0.4)
# ================================================================ 7) haydut + sistem uyarısı
rustle(wt("H02", 3) - 0.3, 0.5, 0.05)
put(sfx, blip(1500, 0.05), C["S04"][0] - 0.1, 0.1)
put(sfx, glitch_snd(0.5), wt("S04", 3) - 0.05, 0.12)
put(sfx, veri_cizirti(1.2, 1.0), C["S04"][0], 0.04)
# ================================================================ 8) el kendi kendine
nefesler(S.ELT, S.Y01_T, 0.3, 0.05, 0.0, 1.3)
put(music, riser(S.Y01_T - S.ELT), S.ELT, 0.08)
cam_tonu(S.ELT, S.Y01_T, 0.02, (622.3, 659.3))
put(music, braam(2.6, 36.7), S.KIZIL, 0.42)
put(music, sub_drop(2.0), S.KIZIL, 0.25)
put(sfx, glitch_snd(0.3), S.KIZIL, 0.08)
put(sfx, blip(1500, 0.05), C["S05"][0] - 0.1, 0.1)
put(sfx, glitch_snd(0.6), S.SENK90 - 0.05, 0.15)
put(music, impact(1.6, 60), S.SENK90, 0.2)
taiko(END, 0.5, 46)

ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
