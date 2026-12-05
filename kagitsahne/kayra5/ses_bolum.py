"""Bölüm 5 ses: gerilim müziği + sinematik efektler. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son: -15 LUFS + video)

Dil: soğuk açılışta BRAAM + veri cızırtısı; iksirde kalp atışı -> kristal şifa; kovalamacada Shepard tonu
(hiç çözülmeyen yükseliş) + hızlı çello + taiko + yağmur + gök gürültüsü; çöküşte boğuk sinyal kaybı;
silinmede yükselen veri cızırtısı; Kızıl Diş'le BRAAM + koro; zaman atlamasında hızlanan saat + alçak düşüş;
şehirde sıcak, hüzünlü piyano.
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

C = CUES


def w0(i, k):
    return WORDS[i][k][1] if i in WORDS else C[i][0]


# sahne.py ile aynı olay anları
ICME, SIFA = M["drink"] + 0.25, M["drink"] + 0.85
KOS = M["chase"]
DONUS = C["S05"][0] + 0.3
EGIL = C["S06"][0] + 0.25
ATLA0, ATLA1 = M["jump"] + 0.45, M["jump"] + 1.35
YAKALA = M["catch"]
COKUS = C["S08"][0] + 0.9
KOR0, KOR1 = C["K06"][0] - 0.15, C["S09"][0] + 1.6
SIL0 = M["erase"]
YUZDE_AN = C["S01"][0] + 2.67
SALDIR = M["wolf"] + 0.55
GIT = M["leave"]
ATLAMA0, ATLAMA1 = M["skip"] + 0.2, M["skip"] + 2.4
AY1 = M["skip"] + 3.0
YILDIRIM = (KOS - 0.05, KOS + 6.3, M["catch"] + 4.6, M["tame"] + 7.0, M["skip"] + 0.6)
H = M["hook"]


def sistem_parca(i, a, b, t0):
    """Bir sistem kaydının parçasını (a..b sn) sistem sesi işlemiyle t0'a koyar (soğuk açılış için)."""
    x = load(voice_path(i))[int(a * ses.SR):int(b * ses.SR)]
    fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[::512]
    er = np.sqrt((fr ** 2).mean(1))
    act = er[er > er.max() * 0.1]
    x = np.tanh(x * (0.13 / (np.sqrt((act ** 2).mean()) + 1e-9)) * 1.2) / 1.2 * fade(len(x), 0.01, 0.1)
    x = hp(x, 140); dl = int(0.011 * ses.SR); y = x.copy(); y[dl:] += 0.35 * x[:-dl]
    x = reverb(y, 1.2, 0.22, 5000)
    put(vox, x, t0, 1.0)
    ses.voice_mask[int(t0 * ses.SR):int((t0 + len(x) / ses.SR) * ses.SR)] = 1


def sessiz_araliklar(t0, t1, pay=0.2):
    kes = sorted((s - pay, s + d + pay) for i, (s, d) in C.items() if i.startswith("K"))
    out, a = [], t0
    for x0, x1 in kes:
        if x1 <= a or x0 >= t1: continue
        if x0 > a: out.append((a, min(x0, t1)))
        a = max(a, x1)
    if a < t1: out.append((a, t1))
    return [(x, y) for x, y in out if y - x > 0.5]


def nefes_bolge(t0, t1, aralik, g, sert=1.0):
    for x, y in sessiz_araliklar(t0, t1): nefesler(x, y, aralik, g, 0.0, sert)


# ================================================================ 0) soğuk açılış
put(music, braam(2.6, 41.2), 0.0, 0.9)
put(sfx, impact(1.6, 50), 0.0, 0.45)
put(sfx, veri_cizirti(1.4, 1.0), 0.05, 0.12)
put(sfx, glitch_snd(0.6), 0.0, 0.25)
heartbeat(0.2, 1.0); heartbeat(0.95, 1.1)
sistem_parca("S01", WORDS["S01"][1][1] - C["S01"][0] - 0.05, WORDS["S01"][2][2] - C["S01"][0] + 0.12, 0.05)     # "Oyuncu siliniyor."
put(sfx, ters_cash(0.5), M["once"] - 0.5, 0.25)
put(sfx, tape_stop(0.6), M["once"] - 0.15, 0.3)
put(sfx, whoosh(0.6), H - 0.45, 0.25)

# ================================================================ 1) son iksir
drone(H, M["warn"], 36.7, 0.10, 260)
koro(H + 0.2, M["drink"], [110, 130.8, 155.6], 0.035)                  # uğursuz (minör)
put(sfx, glitch_snd(0.4), H + 0.4, 0.22); put(music, braam(1.6, 46.2), H + 0.45, 0.35)   # Avcı yaklaşır
for k in range(int((SIFA - H) / 0.9)): heartbeat(H + 0.3 + k * 0.9, 0.85)                # 1 can: kalp
put(sfx, chime([1318.5, 1760], 1.4), C["S02"][0] - 0.1, 0.12)                           # envanter
put(sfx, kristal((1568, 2093, 2637), 1.6), C["S02"][0] + 0.5, 0.12)                    # iksir ele gelir
put(sfx, clink(3400), M["drink"] + 0.1, 0.12)                                           # tıpa
gulp(ICME + 0.05)
put(sfx, kristal(), SIFA, 0.25); put(sfx, whoosh(0.8), SIFA - 0.1, 0.25)               # şifa
put(music, sub_drop(1.6, 70, 40), SIFA, 0.3)
pad(SIFA, M["warn"] + 0.3, [146.8, 185, 220, 293.7], 0.035, 1600)                      # umut (majör)
put(sfx, chime([1046.5, 1568], 1.2), C["S03"][0] - 0.1, 0.12)
nefes_bolge(H + 0.2, M["drink"], 1.1, 0.13, 1.3)
nefes_ver(SIFA + 0.4, 0.35)

# ================================================================ 2) uyarı
put(sfx, alarm(1.0), C["S04"][0] - 0.1, 0.07)
for t0 in (M["warn"], M["warn"] + 0.9, C["K04"][0] - 0.2, KOS - 0.5):                    # her ışınlanma
    put(sfx, glitch_snd(0.35), t0, 0.22); put(sfx, impact(0.8, 80), t0, 0.18)
put(sfx, riser(KOS - M["warn"]), M["warn"], 0.18)
drone(M["warn"], KOS + 0.5, 41.2, 0.09, 380)
put(sfx, splash(0.8), C["K04"][0] + C["K04"][1] - 0.05, 0.4)                            # sudan fırlar

# ================================================================ 3) kovalamaca (kamera arkada)
put(music, braam(3.0, 43.65), KOS, 0.8)
for t0 in YILDIRIM: gok_gurultusu(t0 + 0.05, 0.45, 0.2)
shepard(KOS, M["catch"] - 0.1, 0.035)
cello_ostinato(KOS + 0.2, M["jump"], 0.155, [73.4, 73.4, 87.3, 73.4, 98, 73.4, 87.3, 110], 0.05)
for k in range(int((M["jump"] - KOS) / 0.62)): taiko(KOS + 0.3 + k * 0.62, 0.18 + 0.004 * k, 54)
yaylilar(KOS, M["catch"], [146.8, 155.6, 220], 0.025, 2600, 0.6)                           # gerilim (yarım ton)
adimlar(KOS + 0.1, M["jump"] + 0.3, 0.31, 0.32, 0.0, 1.1)
for k in range(int((M["jump"] - KOS) / 0.62)): put(sfx, splash(0.25), KOS + 0.15 + k * 0.62, 0.07)   # su birikintileri
nefes_bolge(KOS, M["jump"], 0.62, 0.15, 1.4)
DONUS_AN = C["S05"][0] + C["S05"][1] + 0.25
put(sfx, whoosh(0.7), DONUS_AN - 0.3, 0.42)                                                 # çatalda sağa savruluş
put(sfx, bp(rng.standard_normal(int(0.35 * ses.SR)), 300, 2500) * fade(int(0.35 * ses.SR), 0.02, 0.25) * 0.5, DONUS_AN - 0.1, 0.22)   # çamurda kayma
put(sfx, glitch_snd(0.3), KOS + 2.0, 0.15, 0.5); put(sfx, glitch_snd(0.3), KOS + 8.6, 0.12, -0.4)
put(sfx, chime([1318.5, 1760], 1.0), C["S05"][0] - 0.1, 0.1)
put(sfx, alarm(0.5), C["S06"][0] - 0.1, 0.08)
put(sfx, glitch_snd(0.5), EGIL - 0.6, 0.25, -0.6)
put(sfx, whoosh(0.5), EGIL - 0.2, 0.6, -0.3); put(music, braam(1.2, 49), EGIL, 0.45)    # kol başın üstünden
efor(EGIL - 0.05, 0.5)
put(sfx, chime([1318.5, 1760], 1.0), C["S07"][0] - 0.1, 0.1)
# dere atlaması: riser -> ağır çekimde boğuk dünya -> iniş
put(sfx, riser(0.9), ATLA0 - 0.9, 0.18); efor(ATLA0 - 0.1, 0.5)
put(music, sub_drop(1.4, 60, 30), ATLA0, 0.4)
put(sfx, whoosh(1.0), ATLA0, 0.3)
put(sfx, thump(70, 0.4), ATLA1 + 0.05, 0.6); put(sfx, splash(0.4), ATLA1, 0.15)
adimlar(ATLA1 + 0.2, YAKALA - 0.1, 0.31, 0.3)
akarsu(M["jump"], YAKALA, 0.06)

# ================================================================ 4) yakalanma -> çöküş -> kör -> silinme
put(music, braam(3.2, 38.9), YAKALA, 0.9); put(sfx, glitch_snd(0.6), YAKALA - 0.1, 0.3)
put(sfx, thump(60, 0.3), YAKALA + 0.2, 0.4)                                                # kayarak durur
drone(YAKALA, SALDIR, 32.7, 0.12, 300)
put(sfx, alarm(1.2), C["S08"][0] - 0.1, 0.08)
put(sfx, veri_cizirti(1.8, 0.8), COKUS - 0.2, 0.18)                                       # arayüz dağılır
for k in range(6): put(sfx, blip(400 - 40 * k, 0.05), COKUS + k * 0.12, 0.25)
n_kor = int((KOR1 - KOR0) * SR)                                                            # sinyal kaybı: boğuk kar
kar = lp(rng.standard_normal(n_kor), 3000) * fade(n_kor, 0.2, 0.8) * 0.12
put(sfx, kar, KOR0, 1.0)
for k in range(int((KOR1 - KOR0) / 0.75)): heartbeat(KOR0 + 0.2 + k * 0.75, 1.0)
arpeggio(C["S09"][0] + 1.8, [523.3, 659.3, 784, 1046.5], 0.08, 0.12, 0.6)               # yeniden kurulur
# silinme: yükselen veri cızırtısı + riser, 87'de doruk
put(sfx, riser(YUZDE_AN - SIL0 + 0.3), SIL0, 0.22)
for k in range(int((SALDIR - SIL0) / 0.5)):
    put(sfx, veri_cizirti(0.5, 0.4 + 0.6 * k / 8), SIL0 + k * 0.5, 0.05 + 0.015 * k)
for k in range(int((SALDIR - SIL0) / 0.5)): heartbeat(SIL0 + k * 0.5, 1.1)
put(sfx, glitch_snd(0.6), YUZDE_AN + 0.2, 0.25)

# ================================================================ 5) Kızıl Diş
put(sfx, snarl(0.6), SALDIR - 0.55, 0.6, -0.5); put(sfx, whoosh(0.5), SALDIR - 0.45, 0.4, -0.3)
put(sfx, impact(1.8, 60), SALDIR, 0.6); put(music, braam(3.0, 46.2), SALDIR, 0.8)
put(sfx, noise_burst(0.8, 2500), SALDIR, 0.35); put(sfx, metal_cinlama(1700, 1.6), SALDIR + 0.05, 0.15)   # Avcı camsı dağılır
put(sfx, veri_cizirti(1.0, 1.0), SALDIR + 0.05, 0.12)
put(sfx, growl(1.4, 58), SALDIR + 0.8, 0.45, 0.3)
koro(SALDIR + 0.3, M["tame"] + 0.5, [146.8, 185, 220], 0.05)                                # müttefik: majör koro
taiko(SALDIR, 0.6, 42); taiko(SALDIR + 0.4, 0.35, 50)
put(sfx, chime([1046.5, 1318.5, 1568], 1.6), C["S10"][0] - 0.1, 0.13)
nefes_bolge(SALDIR + 0.5, M["tame"], 1.2, 0.13, 1.2)

# ================================================================ 6) ehlileştirme
pad(M["tame"], GIT + 0.5, [130.8, 164.8, 196, 246.9], 0.03, 1100)
for k, f in enumerate([392, 329.6, 293.7, 329.6, 261.6, 293.7]):                           # yumuşak piyano
    put(music, piano_note(f, 2.8), M["tame"] + 0.6 + k * 1.3, 0.08)
put(sfx, chime([1046.5, 1568], 1.2), C["S11"][0] - 0.1, 0.12)
put(sfx, growl(2.4, 54), M["tame"] + 0.4, 0.22, 0.3)
put(sfx, growl(1.0, 62), GIT - 0.1, 0.35, 0.3); put(sfx, whoosh(0.5), GIT, 0.2, 0.3)
yuruyus_pati(GIT + 0.7, GIT + 4.5, 1.3, 0.12, 0.5, 0.7)
for k, f in enumerate([784, 659.3, 523.3]): put(sfx, chime([f], 0.7), C["S12"][0] - 0.1 + k * 0.14, 0.1)   # başarısız
drone(GIT, M["skip"] + 0.5, 41.2, 0.05, 240)
for k, f in enumerate([220, 261.6, 246.9, 196]): put(music, piano_note(f, 3.0), GIT + 1.0 + k * 1.6, 0.07)
put(sfx, clink(2800), C["S12"][0] + 3.5, 0.12)                                              # 1/3 dolar

# ================================================================ 7) zaman atlaması
put(sfx, rewind_snd(ATLAMA1 - ATLAMA0), ATLAMA0, 0.2)
t, a = ATLAMA0, 0.25                                                                       # hızlanan saat
while t < ATLAMA1:
    saat_tiki(t, t + 0.01, 1, 0.14); t += a; a = max(0.04, a * 0.8)
put(music, sub_drop(2.4, 80, 26), ATLAMA1, 0.55); put(sfx, impact(2.0, 45), ATLAMA1, 0.3)
arpeggio(C["S13"][0] - 0.1, [523.3, 659.3, 784, 1046.5, 1318.5], 0.09, 0.18, 1.4)         # görev tamam
koro(AY1 - 1.0, M["city"] + 1.0, [146.8, 220, 293.7], 0.045)                               # ay beyazlar
yaylilar(AY1 - 0.5, M["end"] + 1.0, [146.8, 185, 220, 293.7], 0.025, 2000, 2.5)
put(sfx, chime([1318.5, 1760], 1.2), C["S14"][0] - 0.1, 0.12)
nefes_ver(C["K10"][0] - 0.8, 0.4)

# ================================================================ 8) şehre dönüş
for k, f in enumerate([293.7, 370, 440, 587.3, 440, 370]):
    put(music, piano_note(f, 3.0), M["city"] + 0.2 + k * 0.9, 0.09)
adimlar(M["city"] + 0.2, M["end"] - 0.3, 0.55, 0.16, 0.0, 0.7)
taiko(M["end"], 0.45, 44); put(music, braam(2.4, 36.7), M["end"] + 0.05, 0.35)

# ================================================================ ortam
akarsu(H, KOS + 0.5, 0.05); water_lap(H, KOS, 0.07)
ruzgar(0.0, M["end"] + 2, 0.05)
yagmur_katman(KOS - 0.2, M["end"] + 1.5, 0.08, 0.7)
crickets(M["city"], M["end"], 0.015)

ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
