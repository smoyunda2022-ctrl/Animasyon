"""Bölüm 8 "Demirci" ses. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son)

Dil: soğuk açılışta "Saldırı: üçten sekize" + BRAAM + kılıç çınlaması; çarşı: pazar müziği (keman + davul),
kalabalık uğultusu, uzak satıcı bağırışları, kahkaha, yürüyen insanların adımları, tezgâh tıkırtıları;
demirci: örs vuruşları (animasyonla senkron), ocak uğultusu + çıtırtı, körük, dışarıdan boğuk pazar; ödeme:
sikke şıngırtısı; kuşanma: kılıç sesi, arpej, koro; kabza: müzik düşer, drone, kalp, "Mezarlık"ta BRAAM;
pano: pazar geri döner, görev arpeji; mahzen: rüzgâr, dere, çark gıcırtısı, kalp, kılıç çekilir, BRAAM.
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


def bagiris(t0, g=0.04, pan=0.0, f0=None):
    """Uzak satıcı bağırışı: 'Heeey-ooo' benzeri iki heceli ünlü + perde kayması (formantlı)."""
    f0 = f0 or rng.uniform(170, 260)
    for k, (d, a, b, fl) in enumerate(((0.28, 1.0, 1.15, (700, 1200)), (0.42, 1.15, 0.9, (500, 900)))):
        n = int(SR * d); tt = np.arange(n) / SR
        f = f0 * np.linspace(a, b, n)
        ph = np.cumsum(f) / SR
        s = 2 * (ph % 1) - 1 + 0.15 * rng.standard_normal(n)
        s = bp(s, fl[0] * 0.7, fl[0] * 1.3) + 0.6 * bp(s, fl[1] * 0.8, fl[1] * 1.25)
        s = lp(s, 2200) * env(n, 0.03, d * 0.4)
        put(sfx, s, t0 + k * 0.3, g, pan)


def carsi_ortam(t0, t1, g=1.0):
    """Pazar: kalabalık uğultusu, uzak satıcı bağırışları, kahkaha, adımlar, metal/tahta tıkırtılar."""
    crowd(t0, t1, 0.05 * g)
    crowd(t0, t1, 0.03 * g)
    t = t0 + 0.3
    while t < t1 - 0.6:
        bagiris(t, 0.035 * g, rng.uniform(-0.8, 0.8))
        t += rng.uniform(1.6, 2.8)
    t = t0 + 1.1
    while t < t1 - 0.8:
        kahkaha(t, 0.03 * g, rng.uniform(-0.7, 0.7))
        t += rng.uniform(3.5, 5.5)
    t = t0
    while t < t1:
        put(sfx, lp(adim(0.4), 3500), t, 0.03 * g, rng.uniform(-0.9, 0.9))
        t += rng.uniform(0.18, 0.4)
    t = t0 + 0.5
    while t < t1:
        if rng.random() < 0.5:
            put(sfx, clink(rng.uniform(2500, 3800)) * 0.5, t, 0.025 * g, rng.uniform(-0.8, 0.8))
        else:
            put(sfx, wood_hit(0.15), t, 0.04 * g, rng.uniform(-0.8, 0.8))
        t += rng.uniform(0.8, 1.6)


def pazar_muzik(t0, t1, g=1.0, boguk=None):
    keman(t0, t1, 0.045 * g, -0.3, boguk)
    bas_tutum(t0, t1, 0.05 * g, 0.2, boguk)


def ors(t0, g=0.4, pan=0.15):
    put(sfx, metal_cinlama(rng.uniform(1250, 1450), 1.4) , t0, g * 0.5, pan)
    put(sfx, clink(rng.uniform(2200, 2600)), t0, g * 0.6, pan)
    put(sfx, thump(110, 0.12), t0, g * 0.5, pan)


def koruk(t0, g=0.05, pan=0.4):
    n = int(SR * 0.7)
    s = lp(rng.standard_normal(n), 900) * np.sin(np.linspace(0, np.pi, n)) ** 2
    put(sfx, s, t0, g, pan)


# ================================================================ 0) soğuk açılış
w = WORDS["S04"]
sistem_parca("S04", w[3][1] - 0.05, w[5][2] + 0.15, 0.05)               # "Saldırı: üçten sekize"
put(music, braam(2.2, 41.2), 0.0, 0.45)
put(sfx, metal_cinlama(1500, 2.0), 0.02, 0.18)
put(sfx, sword(0.5), 0.0, 0.2)
put(music, sub_drop(1.6), 0.05, 0.2)
put(sfx, rewind_snd(1.0), HOOK - 0.1, 0.22)

# ================================================================ 1) çarşı
CR0, CR1 = HOOK, M["demirci"]
carsi_ortam(CR0, CR1 + 0.3, 1.0)
pazar_muzik(CR0 + 0.1, CR1 + 0.4, 1.0)
t = CR0 + 0.05
while t < S.CARSI_YAKIN:                                                  # Kayra'nın adımları (döngü 1.05)
    put(sfx, adim(0.7), t, 0.12, -0.2)
    t += 0.525
put(sfx, whoosh(0.5), S.CARSI_YAKIN - 0.05, 0.05)                         # önden geçen yolcu
put(sfx, blip(1200, 0.04), HOOK + 0.15, 0.06)                             # bildikleri paneli
put(sfx, whoosh(0.35), CR1 - 0.2, 0.1)

# ================================================================ 2) demirci
D0, D1 = M["demirci"], M["kusan"]
carsi_ortam(D0, M["pano"], 0.35)                                          # dışarıdan, boğuk pazar
pazar_muzik(D0, S.KABZA_YAKIN - 0.6, 0.4, 1500)
crackle(D0, M["pano"], 7, 0.05)
han_ates = lp(rng.standard_normal(int((M["pano"] - D0) * SR)), 300)
put(sfx, han_ates * 0.6, D0, 0.05, 0.4)                                   # ocak uğultusu
for v in S.VURUSLAR:
    ors(v, 0.45)
koruk(S.VURUSLAR[-1] + 0.8, 0.05)
koruk(C["K02"][0] + 0.5, 0.04)
put(sfx, blip(1400, 0.05), C["S01"][0] - 0.1, 0.1)
put(sfx, chime([784, 988], 0.6), wt("S01", 2), 0.05)                     # 100
put(sfx, blip(1100, 0.05), C["S02"][0] - 0.1, 0.08)
put(sfx, chime([392, 370], 0.6), wt("S02", 2) if len(WORDS["S02"]) > 2 else C["S02"][0] + 0.8, 0.05)
# ödeme
for k in range(5):
    put(sfx, clink(rng.uniform(3000, 4200)), S.ODEME + 0.35 + k * 0.05, 0.18, 0.1)
put(sfx, ses.ters_cash(1.0), S.ELD_DUS - 0.05, 0.1)
put(sfx, blip(1500, 0.04), C["S03"][0] - 0.1, 0.1)

# ================================================================ 3) kuşanma
put(sfx, sword(0.6), S.KUSAN + 0.1, 0.3)
put(sfx, metal_cinlama(1400, 2.2), S.KUSAN + 0.3, 0.14)
put(sfx, blip(1500, 0.04), C["S04"][0] - 0.1, 0.1)
arpeggio(C["S04"][0] + 0.05, [440, 554, 659, 880], 0.08, 0.08, 1.2)
put(sfx, chime([1046, 1318, 1568], 1.2), S.SALDIRI8, 0.07)
koro(S.SALDIRI8, M["kabza"] + 0.2, [293.7, 370, 440], 0.02)

# ================================================================ 4) kabza
K0, K1 = M["kabza"], M["pano"]
put(music, impact(1.4, 60), K0, 0.2)
drone(K0, K1, 46.2, 0.05, 220)
cam_tonu(K0, S.KABZA_YAKIN + 0.3, 0.02, (622.3, 659.3))
for k in range(int((K1 - K0) / 0.8)):
    heartbeat(K0 + 0.4 + k * 0.8, 0.3 + 0.02 * k)
yaylilar(S.D03_YAKIN, K1 + 0.3, [110, 130.8, 164.8], 0.03, 1400)
put(music, braam(2.2, 36.7), wt("D03", 0) - 0.05, 0.35)                   # "Mezarlık"
put(sfx, whoosh(0.4), K1 - 0.2, 0.1)

# ================================================================ 5) görev panosu
P0, P1 = M["pano"], M["mahzen"]
carsi_ortam(P0, P1 + 0.2, 0.8)
pazar_muzik(P0 + 0.2, P1 + 0.3, 0.7)
t = P0 + 0.05
while t < P0 + 1.2:
    put(sfx, adim(0.7), t, 0.12, -0.2)
    t += 0.525
hisirti_sayfa(wt("S05", 2) - 0.1, 0.4, 0.06)
put(sfx, blip(1300, 0.05), C["S05"][0] - 0.1, 0.1)
arpeggio(C["S05"][0] + 0.05, [523, 659, 784], 0.08, 0.06, 1.0)
put(sfx, chime([1046, 1318], 0.7), S.GOREV_BAR, 0.05)
put(sfx, whoosh(0.35), P1 - 0.2, 0.1)

# ================================================================ 6) değirmen mahzeni
Z0 = P1
wind(Z0, END, 0.03)
akarsu(Z0, END, 0.04, -0.6)
for k in range(int((END - Z0) / 1.7)):
    gicirti(Z0 + 0.3 + k * 1.7, 0.6, 0.035, 110)                          # çark gıcırtısı
t = Z0 + 0.05
while t < S.K06_YAKIN:
    put(sfx, adim(0.7), t, 0.12, -0.1)
    t += 0.525
drone(Z0 + 0.3, END, 41.2, 0.05, 200)
pad(Z0 + 0.5, END, [110, 130.8, 155.6], 0.022, 700)
for k in range(int((END - S.K06_YAKIN) / 0.75)):
    heartbeat(S.K06_YAKIN + 0.3 + k * 0.75, 0.32 + 0.04 * k)
put(sfx, sword(0.5), S.CEK, 0.3)                                          # kılıcı çeker
put(sfx, metal_cinlama(1300, 1.6), S.CEK + 0.1, 0.12)
put(music, braam(2.4, 36.7), S.CEK + 0.35, 0.45)                          # karanlıkta gözler
put(music, sub_drop(2.0), END - 0.1, 0.3)

# ================================================================ 7) bitiş kartı
for k, f in enumerate([220, 261.6, 246.9, 196]):
    put(music, piano_note(f, 2.6), END + 0.1 + k * 0.9, 0.08)
pad(END, TOTAL, [110, 130.8, 164.8], 0.03, 800)

# ---- miks
ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
