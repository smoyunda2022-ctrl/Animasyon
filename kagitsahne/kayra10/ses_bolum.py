"""Bölüm 10 "Ödül Avı" ses. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son)

Dil: soğuk açılış "Karşı saldırı" + çınlayan çarpışma + BRAAM; demirci: ocak çıtırtısı, diş tezgâha tak, sikkeler;
pano: çarşı uğultusu, mühür; gece yolu: rüzgâr, cırcır, baykuş, yanan kervanın çıtırtısı, gıcırdayan tekerlek;
düello: taiko + çello ostinato + yaylılar, her çarpışmada metal çınlama + kıvılcım cızırtısı, savrulma, et kesik,
efor/nefes; kilitlenmede uzun metal sürtünme; parry'de ağır çekim (alçalan ton) + BRAAM; maske: BRAAM + kalp;
ödül: arpej + sikkeler; avcı: cam tonu, drone, dal çatırtısı, %91 glitch.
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
import koreo as KO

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


def carpisma(t0, g=1.0, pan=0.0, f0=None):
    """Kılıç kılıca: sert vuruş + parlak çınlama + kıvılcım cızırtısı."""
    f0 = f0 or rng.uniform(1250, 1650)
    put(sfx, metal_cinlama(f0, 1.6), t0, 0.22 * g, pan)
    put(sfx, metal_cinlama(f0 * 1.47, 0.9), t0, 0.1 * g, -pan)
    put(sfx, noise_burst(0.06, 2500), t0, 0.25 * g, pan)
    put(sfx, thump(90, 0.12), t0, 0.25 * g)
    n = int(SR * 0.35)
    put(sfx, bp(rng.standard_normal(n), 4000, 9000) * env(n, 0.002, 0.12), t0 + 0.01, 0.05 * g, pan)


def surtunme(t0, d, g=0.1):
    """Kilitlenen bıçaklar: titreyen metal sürtünmesi."""
    n = int(SR * d); tt = np.arange(n) / SR
    s = bp(rng.standard_normal(n), 2200, 6500) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * tt))
    s += 0.4 * np.sin(2 * np.pi * (1900 + 300 * tt / d) * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * tt))
    put(sfx, s * fade(n, 0.03, 0.15), t0, g)


def dal_catirti(t0, g=0.12, pan=-0.5):
    for k in range(3):
        n = int(SR * 0.03)
        put(sfx, bp(rng.standard_normal(n), 900, 4000) * env(n, 0.001, 0.015), t0 + k * 0.04, g, pan)


def yavas_ton(t0, d=0.6, g=0.15):
    """Ağır çekim: alçalan derin süpürme."""
    n = int(SR * d); tt = np.arange(n) / SR
    f = 220 * np.exp(-tt * 2.5) + 40
    put(music, np.sin(2 * np.pi * np.cumsum(f) / SR) * fade(n, 0.02, 0.2), t0, g)


# ================================================================ 0) soğuk açılış (0-2 sn)
w = WORDS["S03"]
sistem_parca("S03", w[0][1] - 0.05, w[1][2] + 0.15, 0.05)               # "Karşı saldırı"
carpisma(0.02, 1.3, 0.0, 1400)
yavas_ton(0.05, 1.0, 0.18)
put(music, braam(2.2, 41.2), 0.0, 0.4)
put(music, sub_drop(1.6), 0.1, 0.2)
put(sfx, rewind_snd(1.0), HOOK - 0.1, 0.22)

# ================================================================ 1) demirci (gün)
crackle(HOOK, S.PANO_T, 4, 0.035)                                        # ocak
put(sfx, whoosh(0.25), S.ATIS0, 0.06)
put(sfx, wood_hit(0.2), S.ATIS1, 0.22)                                   # diş tezgâha
put(sfx, blip(1500, 0.05), C["S01"][0] - 0.1, 0.1)
for k in range(6):
    put(sfx, clink(rng.uniform(3000, 4200)), S.S01_ALT - 0.15 + k * 0.06, 0.12)
put(music, piano_note(220, 2.0), HOOK + 0.1, 0.04)

# ================================================================ 2) pano + Kayra yakın (çarşı)
crowd(S.PANO_T, S.YOL, 0.05)
adimlar(S.PANO_T, S.PANO_T + 1.2, 0.52, 0.12)
put(sfx, blip(1500, 0.05), C["S02"][0] - 0.1, 0.1)
put(sfx, whoosh(0.3), S.POSTER_CU - 0.15, 0.08)
put(music, impact(1.4, 70), wt("S02", 6) - 0.02, 0.18)                   # mühür: "üç yüz"
put(sfx, thump(70, 0.2), wt("S02", 6), 0.3)
pad(S.PANO_T, S.YOL, [146.8, 174.6, 220], 0.02, 900)
put(music, piano_note(146.8, 2.4), S.K01_T + 0.1, 0.06)

# ================================================================ 3) gece yolu
wind(S.YOL, S.DUELLO + 0.5, 0.05)
crickets(S.YOL, S.DAL_CU, 0.02)
crackle(S.YOL, S.ODUL + 3, 5, 0.04)                                       # yanan kervan
for k in range(4):
    gicirti(S.YOL + 0.6 + k * 2.4, 0.9, 0.035, 170, 0.6)                 # dönen tekerlek
baykus(S.YOL + 1.2, 0.05, -0.6)
adimlar(S.YOL, S.YOL + 2.2, 0.55, 0.1, 0.0, 0.7)
drone(S.YOL, S.DUELLO, 41.2, 0.05, 220)
put(sfx, whoosh(0.5), S.DAL_CU - 0.1, 0.08)
put(music, braam(1.8, 43.65), S.DAL_CU, 0.25)                             # dalda haydut
ruzgar(S.DAL_CU, S.K03_CU, 0.05)
put(sfx, sword(0.5), S.KILIC_CEK - 0.1, 0.3)                              # Kayra kılıcı çeker
put(sfx, metal_cinlama(1500, 1.6), S.KILIC_CEK + 0.1, 0.1)
dal_catirti(S.INIS - 0.05, 0.2, 0.5)                                      # haydut atlar
put(sfx, whoosh(0.4), S.INIS, 0.12, 0.3)
put(sfx, thump(60, 0.3), S.INIS + 0.42, 0.45)
rustle(S.INIS + 0.42, 0.4, 0.06)
put(sfx, sword(0.5), wt("H02", 1) - 0.05, 0.28)                           # haydut kılıcı çeker
for k in range(4):
    heartbeat(S.H02_CU + 0.1 + k * 0.6, 0.3)
put(music, riser(1.6), S.DUELLO - 1.6, 0.08)

# ================================================================ 4) düello
D0, D1 = S.DUELLO, KO.DUSUS
cello_ostinato(D0, D1, 0.15, [73.4, 73.4, 87.3, 82.4], 0.06)
for k in range(int((D1 - D0) / 0.6)):
    tt = D0 + k * 0.6
    if not (KO.K04_CU <= tt < KO.K04_SON):
        taiko(tt, 0.2 if k % 2 == 0 else 0.13)
yaylilar(D0, D1, [146.8, 174.6, 220], 0.025, 2200)
for k, tc in enumerate(KO.CARPISMA):
    put(sfx, whoosh(0.22), tc - 0.16, 0.14, 0.2 if k % 2 else -0.2)
    carpisma(tc, 1.0 if tc != KO.KARSI else 1.4, 0.15 if k % 2 else -0.15)
    efor(tc - 0.05, 0.22, 0.3 if k % 2 else -0.3)
surtunme(KO.BIND0, KO.BIND1 - KO.BIND0, 0.08)
nefesler(KO.BIND0, KO.BIND1, 0.3, 0.05)
for tv, kim in KO.KESIK:
    put(sfx, whoosh(0.25), tv - 0.15, 0.18, 0.3 if kim == "haydut" else -0.3)
    put(sfx, et_kesik(0.5), tv, 0.3, 0.3 if kim == "haydut" else -0.3)
    put(sfx, thump(70, 0.2), tv, 0.25)
    efor(tv + 0.04, 0.4 if kim == "kayra" else 0.3, -0.3 if kim == "kayra" else 0.3)
put(music, impact(1.6, 60), KO.YARA, 0.3)
nefesler(KO.YARA + 0.4, KO.K04_SON, 0.45, 0.05, -0.2, 1.4)
for k in range(4):
    heartbeat(KO.YARA + 0.3 + k * 0.7, 0.4)
put(sfx, thump(55, 0.4), KO.YARA + 0.4, 0.35)                            # dizüstü düşer
put(sfx, blip(1500, 0.05), C["S03"][0] - 0.1, 0.1)
yavas_ton(KO.KARSI, 0.8, 0.2)
put(music, braam(2.0, 41.2), KO.KARSI, 0.38)
put(sfx, metal_cinlama(1100, 1.4), KO.DISARM + 0.05, 0.12)               # kılıç havada döner
for k in range(5):
    put(sfx, whoosh(0.12), KO.DISARM + 0.1 + k * 0.12, 0.05, 0.6)
put(sfx, wood_hit(0.25), KO.DISARM + 0.75, 0.18, 0.7)                    # yola saplanır
put(music, impact(2.2, 55), KO.KRIT, 0.4)
put(sfx, thump(50, 0.5), KO.KRIT + 0.75, 0.45)                           # haydut yere
rustle(KO.KRIT + 0.75, 0.5, 0.08)
nefesler(KO.KRIT + 1.0, S.MASKE, 0.5, 0.05, 0.0, 1.2)

# ================================================================ 5) maske
drone(KO.DUSUS, S.ODUL, 36.7, 0.06, 200)
put(sfx, sword(0.3), C["K05"][0] - 0.3, 0.12)
hisirti(S.MASKE_IN, 0.4, 0.1, 0.2)                                       # bez kayar
put(music, braam(2.6, 36.7), S.MASKE_IN + 0.45, 0.45)                    # yara izi
for k in range(int((S.ODUL - S.MASKE_IN) / 0.85)):
    heartbeat(S.MASKE_IN + 0.6 + k * 0.85, 0.32)
pad(S.MASKE, S.ODUL, [110, 130.8, 155.6], 0.025, 700)
put(music, piano_note(110, 3.0), C["K06"][0] + 0.1, 0.07)
put(music, piano_note(98, 3.0), C["H04"][0] + 1.2, 0.07)
wind(S.MASKE, S.AVCI, 0.03)

# ================================================================ 6) ödül
put(sfx, blip(1300, 0.05), C["S04"][0] - 0.1, 0.1)
arpeggio(C["S04"][0] + 0.05, [440, 554, 659, 880], 0.08, 0.08, 1.2)
put(sfx, chime([1046, 1318, 1568], 1.4), S.TAMAM, 0.08)
for k in range(8):
    put(sfx, clink(rng.uniform(3000, 4200)), S.TAMAM + 0.1 + k * 0.05, 0.12)
koro(S.ODUL, S.AVCI, [261.6, 329.6, 392], 0.025)

# ================================================================ 7) avcı
cam_tonu(S.AVCI, END + 0.3, 0.025, (740, 784, 830.6))
drone(S.AVCI, END, 41.2, 0.06, 200)
crickets(S.AVCI, S.AVCI + 1.0, 0.015)
dal_catirti(S.AVCI + 0.15, 0.12, -0.7)                                    # arkada dal kırılır
for k in range(int((END - S.AVCI) / 0.7)):
    heartbeat(S.AVCI + 0.4 + k * 0.7, 0.3 + 0.015 * k)
put(sfx, glitch_snd(0.3), S.AVCI_GENIS + 0.3, 0.08)
put(music, braam(2.4, 36.7), S.AVCI_GENIS + 0.3, 0.4)
put(sfx, blip(1500, 0.04), C["S05"][0] - 0.12, 0.1)
put(sfx, glitch_snd(0.35), S.SENK91 + 0.02, 0.10)
put(sfx, veri_cizirti(0.6, 0.8), S.SENK91, 0.06)
put(music, sub_drop(2.0), END - 0.1, 0.3)

# ================================================================ 8) bitiş kartı
for k, f in enumerate([220, 261.6, 246.9, 196]):
    put(music, piano_note(f, 2.6), END + 0.1 + k * 0.9, 0.08)
pad(END, TOTAL, [110, 130.8, 164.8], 0.03, 800)

# ---- miks
ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
