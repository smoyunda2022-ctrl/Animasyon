"""Bölüm 13 "3. Gün" ses (sezon finali). Kütüphane: ../motor/ses.py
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


def piyano(t0, notalar, aralik, g=0.12, d=2.6):
    for k, f in enumerate(notalar):
        if f:
            put(music, piano_note(f, d), t0 + k * aralik, g)


# ================================================================ 0) soğuk açılış: %1
put(music, braam(2.4, 36.7), 0.0, 0.45)
put(music, sub_drop(1.8), 0.05, 0.25)
cam_tonu(0.0, M["once"], 0.035, (1046.5, 1108.7))
water_lap(0.0, M["once"], 0.05)
heartbeat(0.5, 0.45); heartbeat(1.3, 0.5)
put(sfx, glitch_snd(0.4), 1.6, 0.12)
put(sfx, whoosh(0.4), M["once"] - 0.35, 0.12)
# ================================================================ 1) giriş
rain(S.INTRO, HOOK, 0.06)
for tt in (S.INTRO, S.I2, S.I3):
    put(music, impact(1.2, 70), tt, 0.28)
    put(sfx, thump(55, 0.3), tt, 0.35)
zincir(S.INTRO + 0.1, 0.15)
put(sfx, glitch_snd(0.5), S.I2, 0.15)
put(sfx, thunder(2.5), S.I3 - 0.02, 0.3)
drone(S.INTRO, HOOK + 2, 36.7, 0.08, 240)
put(sfx, rewind_snd(0.9), HOOK - 0.3, 0.2)
# ================================================================ 2) Avcı, donan beden, Kızıl Diş
ruzgar(HOOK, S.GUN1, 0.05)
rain(HOOK, S.GUN1, 0.04)
put(music, braam(2.0, 36.7), HOOK, 0.4)
put(sfx, veri_cizirti(S.DON - HOOK + 0.5, 1.0), HOOK, 0.06)
adimlar(HOOK + 0.45, S.DON, 0.19, 0.16, -0.3, 0.8)
nefesler(HOOK + 0.2, S.DON, 0.25, 0.07, -0.2, 1.6)
put(music, riser(S.DON - HOOK), HOOK, 0.08)
put(sfx, glitch_snd(0.6), S.DON, 0.25)                                   # beden donar
put(music, impact(1.8, 55), S.DON, 0.4)
put(sfx, thump(60, 0.4), S.DON, 0.4)
gerilim_teli(S.DON, S.K01_T, 0.035, 1480)
drone(S.DON, S.UZAN, 32.7, 0.12, 220)
koro(S.Y01_T, S.K01_T + 0.3, [110, 130.8, 164.8], 0.025)
put(music, sub_drop(2.0), S.Y01_T, 0.22)
for k in range(9):
    heartbeat(S.DON + 0.3 + k * 0.6, 0.4 + 0.03 * k)
put(music, impact(1.2, 70), S.K01_T, 0.3)
efor(S.K01_T + 0.05, 0.3)
A0, A1 = S.UZAN, S.K02_T
cello_ostinato(S.K01_T, A1, 0.13, [73.4, 73.4, 87.3, 82.4], 0.09)
yaylilar(S.UZAN, S.BAG + 1.0, [146.8, 174.6, 220], 0.035, 2400)
for k in range(int((A1 - S.K01_T) / 0.4)):
    taiko(S.K01_T + k * 0.4, 0.24 if k % 2 == 0 else 0.15)
put(sfx, veri_cizirti(S.ATIL - S.UZAN, 1.0), S.UZAN, 0.08)
put(sfx, snarl(0.5), S.ATIL - 0.25, 0.35, -0.6)                          # sisten hırıltı
put(sfx, whoosh(0.4), S.ATIL, 0.32, -0.4)
put(sfx, roar(1.4), S.ATIL + 0.15, 0.3, -0.2)
put(music, braam(2.0, 41.2), S.ISIR, 0.45)
put(music, impact(2.0, 50), S.ISIR, 0.45)
put(sfx, growl(1.2, 70), S.ISIR, 0.35, 0.3)
put(sfx, glitch_snd(0.8), S.ISIR + 0.05, 0.25, 0.4)
put(sfx, et_kesik(0.4), S.ISIR, 0.12, 0.3)
put(sfx, veri_cizirti(1.2, 1.0), S.ISIR + 0.1, 0.1, 0.5)
put(music, sub_drop(1.5), S.ISIR + 0.3, 0.2)
nefes_ver(S.ISIR + 1.0, 0.35)
pad(S.K02_T, S.GUN1, [146.8, 185, 220], 0.035, 1400)                     # kurtuluş: sıcak akor
put(sfx, blip(1500, 0.05), C["S02"][0] - 0.1, 0.1)
put(sfx, chime([880, 1108.7, 1318.5], 1.4), S.IKI, 0.08)
# ================================================================ 3) gün kartları + 1. gün
saat_tiki(S.GUN1, S.GUN3 + 0.9, 1.0, 0.04)
for g0 in (S.GUN1, S.GUN2, S.GUN3):
    put(music, impact(1.6, 55), g0, 0.3)
    put(sfx, thump(50, 0.35), g0, 0.35)
    kazima(g0 + 0.15, 0.3, 0.12)
put(music, braam(1.8, 36.7), S.GUN3, 0.4)
yagmur_katman(S.GUN1, S.DEMIRCI, 0.04, 0.3)
piyano(S.GUN1 + 0.9, [220, 261.6, 329.6, 293.7, 261.6, 220], 0.62, 0.08)
pad(S.GUN1 + 0.9, S.GUN2, [110, 130.8, 164.8], 0.03, 900)
rustle(S.GUN1 + 1.2, 1.2, 0.06)
put(sfx, blip(1500, 0.05), C["S03"][0] - 0.1, 0.1)
put(sfx, glitch_snd(0.3), S.ALTMIS, 0.1)
crackle(S.DEMIRCI, S.GUN2, 9, 0.04)
for k in range(5):
    put(sfx, clink(rng.uniform(2600, 3600)), C["K03"][0] + 1.3 + k * 0.05, 0.06, 0.1)
# ================================================================ 4) 2. gün: uykusuz gece
yagmur_katman(S.GUN2, S.GUN3, 0.04, 0.2)
crackle(S.GUN2 + 0.9, S.GUN3, 7, 0.035)
put(sfx, blip(1500, 0.05), C["S04"][0] - 0.1, 0.1)
put(sfx, glitch_snd(0.3), S.OTUZ, 0.1)
drone(S.GUN2, S.GUN3 + 1, 32.7, 0.07, 180)
piyano(S.GUN2 + 0.9, [196, 233.1, 293.7, 0, 196, 174.6], 0.8, 0.07)
for k in range(4):
    heartbeat(S.GECE + 0.6 + k * (0.9 + 0.15 * k), 0.3 - 0.05 * k)
put(music, sub_drop(1.5), S.UYKU, 0.15)
# ================================================================ 5) 3. gün: su, yansıma, devir
water_lap(S.GUN3 + 0.9, S.UMAY, 0.06)
yagmur_katman(S.GUN3 + 0.9, S.UMAY, 0.04, 0.3)
cam_tonu(S.SU, S.GULUM, 0.025, (1046.5, 1318.5))
put(sfx, glitch_snd(0.4), S.GULUM, 0.15)
put(music, braam(2.2, 38.9), S.GULUM, 0.4)
gerilim_teli(S.GULUM, S.CEK, 0.035, 1660)
koro(S.GULUM, S.DEVIR, [98, 116.5, 146.8], 0.03)
for k in range(10):
    heartbeat(S.GULUM + 0.4 + k * (0.7 - 0.035 * k), 0.4 + 0.04 * k)
nefesler(S.K05_T, S.CEK, 0.3, 0.07, 0.0, 1.6)
put(music, riser(S.CEK - S.K05_T), S.K05_T, 0.1)
put(sfx, splash(1.2), S.CEK, 0.5, 0.2)
put(music, impact(2.0, 45), S.CEK, 0.45)
put(sfx, whoosh(0.5), S.CEK, 0.3)
put(sfx, blip(1500, 0.05), C["S05"][0] - 0.1, 0.1)
put(sfx, veri_cizirti(S.SIFIR - S.DEVIR, 1.0), S.DEVIR, 0.06)
shepard(S.DEVIR, S.SIFIR, 0.05)
put(sfx, alarm(0.8), S.SIFIR - 0.9, 0.05)
put(music, braam(3.0, 32.7), S.SIFIR, 0.55)                               # DEVİR
put(music, impact(2.4, 40), S.SIFIR, 0.5)
put(sfx, glitch_snd(1.0), S.SIFIR, 0.3)
put(music, sub_drop(2.5), S.SIFIR + 0.1, 0.3)
put(sfx, ters_cash(1.2), S.DEVREDILDI - 1.2, 0.15)
put(music, impact(1.6, 60), S.DEVREDILDI, 0.35)
for k in range(8):                                                       # sudan gelen boğuk vuruşlar
    put(sfx, lp(thump(70, 0.3), 400), S.SIFIR + 0.4 + 0.55 * k, 0.25, -0.2)
koro(S.SIFIR, S.UMAY + 0.5, [82.4, 98, 123.5], 0.035)
nefes_ver(S.KALK + 0.3, 0.3, 1.4)
# ================================================================ 6) şafak: Umay (dokunaklı)
ruzgar(S.UMAY, S.CAM, 0.03)
adimlar(S.UMAY, S.U01_T, 0.2, 0.1, 0.5, 0.5)
pad(S.UMAY, S.CAM + 0.5, [146.8, 185, 220, 293.7], 0.04, 1600)
yaylilar(S.U01_T, S.CAM + 1.0, [293.7, 369.9, 440], 0.03, 2000, 2.5)
piyano(S.U01_T, [587.3, 0, 554.4, 493.9, 0, 440, 0, 493.9, 554.4, 0, 440, 369.9, 0, 0, 293.7, 0, 369.9, 440],
       0.45, 0.07, 3.0)
cam_tonu(S.SARIL, S.CAM + 0.3, 0.02, (1174.7, 1480))
rustle(S.SARIL + 0.1, 0.7, 0.07)
put(music, sub_drop(1.6), S.SARIL + 0.6, 0.12)
# ================================================================ 7) su altı + son
put(music, braam(2.6, 36.7), S.CAM, 0.45)
drone(S.CAM, S.END, 30.9, 0.12, 160)
koro(S.CAM, S.END, [73.4, 87.3, 110, 130.8], 0.04)
for k in range(10):
    put(sfx, lp(thump(80, 0.3), 500), S.CAM + 0.2 + 0.5 * k, 0.3, -0.1)
    put(sfx, lp(noise_burst(0.12, 300), 900), S.CAM + 0.2 + 0.5 * k, 0.05)
for k in range(12):
    put(sfx, lp(blip(rng.uniform(300, 700), 0.04), 1200), S.CAM + rng.uniform(0, 3.4), 0.05)   # kabarcık
heartbeat(S.SON + 0.2, 0.5)
put(music, impact(1.4, 60), S.SON + 0.35, 0.3)                            # kızıl göz
put(sfx, glitch_snd(0.3), S.SON + 0.35, 0.12)
put(sfx, splash(1.4), S.SON + 1.35, 0.55)                                 # ayak suya basar
put(music, braam(3.0, 32.7), S.SON + 1.35, 0.55)
put(music, impact(2.4, 40), S.SON + 1.35, 0.45)
# ================================================================ sezon finali kartı
piyano(S.END + 0.3, [293.7, 0, 349.2, 440, 0, 0, 392, 349.2, 0, 293.7], 0.5, 0.1, 3.5)
pad(S.END, S.TOTAL if hasattr(S, "TOTAL") else S.END + 6, [73.4, 110, 146.8, 174.6], 0.05, 900)
put(music, impact(2.0, 50), S.END + 0.4, 0.3)
put(music, impact(2.4, 45), S.END + 1.8, 0.35)

ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
