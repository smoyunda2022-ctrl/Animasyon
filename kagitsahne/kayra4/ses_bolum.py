"""Bölüm 4 ses: müzik + efekt ipuçları. Kütüphane: ../motor/ses.py
python3 ses_bolum.py -> render/audio.wav   (sonra python3 sahne.py son: -15 LUFS + video)

Hazır parçalar (hepsi ses.py içinde):
  müzik : drone, pad, piano_note, pulse_hits, yaylilar, koro, taiko, cello_ostinato, arpeggio, riser
  kurt  : growl, snarl, howl, yelp, pati, yuruyus_pati, dortnala_ses
  Kayra : adim, adimlar (koşu döngüsü 0.62 sn -> 0.31 sn'de bir adım)
  dövüş : kesik_suzulme (kılıç savurma), metal_cinlama, impact, whoosh, thump, heartbeat
  ortam : ruzgar, crickets, baykus, rustle, water_lap, splash, rain, thunder
  Sistem: chime, blip, alarm, glitch_snd, tape_stop, tick
Kullanım: put(sfx|music, sinyal, zaman, kazanç, pan)  ya da doğrudan yazan fonksiyonlar (heartbeat, adimlar...).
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


def w0(i, k):   # i repliğinin k. kelimesinin başladığı an
    return WORDS[i][k][1] if i in WORDS else CUES[i][0]


# sahne.py ile aynı olay anları
HIT1, SWIPE_HIT, BITE, BREAK = M["hit1"] + 0.3, M["swipe"] + 0.55, M["bite"] + 0.5, M["shield_break"]
STRIKE, DUS = M["strike"] + 0.15, M["strike"] + 0.6


def sessiz_araliklar(t0, t1, pay=0.2):
    """Kayra'nın konuşmadığı alt aralıklar (nefes sesleri replik üstüne binmesin)."""
    kes = sorted((s - pay, s + d + pay) for i, (s, d) in CUES.items() if i.startswith("K"))
    out, a = [], t0
    for x0, x1 in kes:
        if x1 <= a or x0 >= t1: continue
        if x0 > a: out.append((a, min(x0, t1)))
        a = max(a, x1)
    if a < t1: out.append((a, t1))
    return [(x, y) for x, y in out if y - x > 0.5]


def nefes_bolge(t0, t1, aralik, g, sert=1.0):
    for x, y in sessiz_araliklar(t0, t1): nefesler(x, y, aralik, g, 0.0, sert)


H = M["hook"]

# ---- soğuk açılış: kalkan kırılır, "Kalan can: bir" (S06'nın son kısmı), kalp atışı, cam
put(sfx, impact(1.4, 50), 0.0, 0.5); put(sfx, noise_burst(0.6, 2500), 0.0, 0.35); put(sfx, glitch_snd(0.6), 0.05, 0.22)
heartbeat(0.25, 0.9); heartbeat(1.0, 1.0)
put(sfx, alarm(0.8), 0.1, 0.05)
def sistem_parca(i, a, b, t0):
    """Bir sistem kaydının bir parçasını (a..b sn) sistem sesi işlemiyle t0'a koyar (soğuk açılış için)."""
    x = load(voice_path(i))[int(a * ses.SR):int(b * ses.SR)]
    fr = np.lib.stride_tricks.sliding_window_view(x, 1024)[::512]; er = np.sqrt((fr ** 2).mean(1))
    act = er[er > er.max() * 0.1]
    x = np.tanh(x * (0.13 / (np.sqrt((act ** 2).mean()) + 1e-9)) * 1.2) / 1.2 * fade(len(x), 0.01, 0.1)
    x = hp(x, 140); dl = int(0.011 * ses.SR); y = x.copy(); y[dl:] += 0.35 * x[:-dl]
    x = reverb(y, 1.2, 0.22, 5000)
    put(vox, x, t0, 1.0)
    ses.voice_mask[int(t0 * ses.SR):int((t0 + len(x) / ses.SR) * ses.SR)] = 1


sistem_parca("S06", 2.90, 4.40, 0.3)                  # "Kalan can: bir."
put(sfx, tape_stop(0.6), M["once"] - 0.2, 0.3)
put(sfx, whoosh(0.6), H - 0.45, 0.25)

# ---- müzik
# kanca: boss teması (koro + taiko)
taiko(H, 0.5, 44); koro(H + 0.3, M["recap"], [110, 130.8, 164.8], 0.05)
for k in range(6): taiko(H + 1.2 + k * 0.8, 0.22, 52)
# önceki bölümde: alçak drone
drone(M["recap"], M["trap"], 36.7, 0.08, 260)
put(sfx, tape_stop(0.6), M["recap"] - 0.05, 0.25); put(sfx, whoosh(0.6), M["trap"] - 0.4, 0.2)
# savaş: çello ostinato + taiko, darbelerde vurgu
cello_ostinato(M["trap"] + 0.5, M["think"] - 0.3, 0.2, [110, 110, 130.8, 110, 146.8, 110, 130.8, 164.8], 0.06)
yaylilar(M["trap"], M["think"], [110, 164.8, 220], 0.03, 1800, 2.0)
for t in (HIT1, SWIPE_HIT, BITE, BREAK): taiko(t, 0.55, 44)
# düşünme: nabız + ince yaylı
yaylilar(M["think"], M["taunt"], [220, 261.6, 329.6], 0.03, 2400, 1.5)
for k in range(int((M["taunt"] - M["think"]) / 0.85)): heartbeat(M["think"] + 0.3 + k * 0.85, 0.6)
# tuzak ve kritik vuruş: riser -> sessizlik -> büyük darbe
put(sfx, riser(M["strike"] - M["taunt"]), M["taunt"], 0.25)
for k in range(int((M["charge"] - M["taunt"]) / 0.5)): taiko(M["taunt"] + k * 0.5, 0.2 + 0.03 * k, 56)
taiko(STRIKE, 0.8, 40); taiko(STRIKE + 0.3, 0.4, 48)
koro(STRIKE + 0.2, M["rage"], [146.8, 185, 220], 0.05)         # zafer (majör)
# kaçış + bilinmeyen varlık: uğursuz koro
drone(M["rage"], M["reward"], 41.2, 0.09, 220)
koro(M["flee"] + 1.0, M["reward"], [130.8, 155.6, 185], 0.05)
# ödül: sıcak, sakin (majör pad)
pad(M["reward"], M["shadow"] + 0.5, [146.8, 185, 220, 293.7], 0.03, 1400)
# siluet: kesik drone + koro
drone(M["shadow"], M["end"] + 1.0, 36.7, 0.11, 300)
koro(M["shadow"] + 0.3, M["end"] + 1.5, [130.8, 155.6, 196], 0.06)
taiko(M["end"], 0.5, 44)

# ---- efektler: sistem
put(sfx, alarm(0.8), CUES["S01"][0] - 0.1, 0.07)
for i in ("S03", "S04", "S05", "S07", "S08", "S11", "S12", "S13"): put(sfx, chime([1046.5, 1568], 1.2), CUES[i][0] - 0.1, 0.14)
put(sfx, alarm(0.8), CUES["S04"][0] - 0.1, 0.05)
put(sfx, glitch_snd(0.6), BREAK, 0.25); put(sfx, glitch_snd(0.4), CUES["S06"][0] - 0.05, 0.12)
put(sfx, alarm(0.8), CUES["S09"][0] - 0.1, 0.07)
put(sfx, glitch_snd(0.5), CUES["S09"][0], 0.15); put(sfx, glitch_snd(0.9), CUES["S10"][0] - 0.1, 0.18)
for k in range(10): put(sfx, clink(2400 + 120 * k), CUES["S12"][0] + 0.45 + k * 0.11, 0.05)   # Eld sayacı
put(sfx, glitch_snd(0.4), M["shadow"] + 0.3, 0.12)
tick(M["clock"] + 0.05, M["clock"] + 1.4, 12)                                              # sayaç atlar

# ---- efektler: dövüş
put(sfx, splash(1.4), H + 1.1, 0.9); put(sfx, impact(1.2, 60), H + 1.1, 0.35)                         # kurt suya iner
put(sfx, growl(1.6, 55), H + 2.2, 0.5, 0.3); put(sfx, growl(1.4, 60), M["trap"] + 0.3, 0.4, 0.3)
put(sfx, kesik_suzulme(0.35), HIT1 - 0.15, 0.45)
put(sfx, metal_cinlama(1500, 1.2), HIT1, 0.18); put(sfx, thump(60, 0.3), HIT1, 0.4)           # bıçak postta kayar
put(sfx, snarl(0.6), HIT1 + 0.2, 0.35, 0.3)
put(sfx, growl(0.8, 70), SWIPE_HIT - 0.6, 0.45, 0.3); put(sfx, whoosh(0.4), SWIPE_HIT - 0.3, 0.4)
put(sfx, et_kesik(0.5), SWIPE_HIT, 0.5); put(sfx, impact(1.0, 70), SWIPE_HIT, 0.35)
put(sfx, splash(1.2), SWIPE_HIT + 0.75, 0.8)                                                  # suya düşer
put(sfx, snarl(0.8), BITE - 0.4, 0.5, 0.3)
put(sfx, impact(1.4, 90), BITE, 0.35); put(sfx, metal_cinlama(900, 2.0), BITE, 0.12)          # kalkana çarpar
put(sfx, noise_burst(0.5, 2500), BREAK, 0.3); put(sfx, impact(1.4, 50), BREAK, 0.45)          # kırılır
put(sfx, yelp(0.4), BREAK + 0.1, 0.3, 0.3)
put(sfx, growl(2.0, 58), M["think"] + 0.5, 0.18, 0.4)
put(sfx, growl(1.6, 62), M["taunt"] + 0.3, 0.4, 0.3)
dortnala_ses(M["charge"], STRIKE, 0.44, 0.35)
put(sfx, whoosh(0.5), M["charge"] + 0.2, 0.35); put(sfx, kesik_suzulme(0.35), STRIKE - 0.2, 0.55)
put(sfx, et_kesik(0.6), STRIKE, 0.65); put(sfx, impact(1.6, 55), STRIKE, 0.5)
put(sfx, yelp(0.7), STRIKE + 0.1, 0.55, 0.3)
put(sfx, splash(0.5), STRIKE + 0.05, 0.2, 0.2)                                                # kan
put(sfx, splash(1.0), DUS, 0.6)
put(sfx, clink(3200), CUES["S08"][0] - 0.25, 0.15)                                            # diş suya düşer
put(sfx, howl(2.2), M["rage"] + 0.2, 0.45, 0.3)
for k in range(5): put(sfx, yelp(0.3), M["flee"] + 0.2 + k * 0.25, 0.15, -0.6 + k * 0.3)        # sürü kaçar
put(sfx, whoosh(0.8), M["flee"] + 0.5, 0.15)
put(sfx, growl(0.9, 66), M["flee"] + 0.3, 0.3, 0.3)

# ---- Kayra: nefes, efor
nefes_bolge(H + 0.3, M["recap"], 1.4, 0.12, 1.2)
nefes_bolge(M["trap"], M["think"], 1.3, 0.13, 1.2)
efor(HIT1 - 0.2, 0.45); efor(SWIPE_HIT + 0.05, 0.55); efor(BITE - 0.1, 0.45)
nefes_kes(BREAK + 0.15, 0.5)
nefes_bolge(M["think"], M["taunt"], 1.8, 0.10)
efor(M["charge"] + 0.1, 0.5); efor(STRIKE - 0.05, 0.6)
nefes_bolge(STRIKE + 0.6, M["reward"], 1.2, 0.14, 1.3)
nefes_bolge(M["reward"], M["shadow"], 2.4, 0.10)
nefes_kes(M["shadow"] + 0.5, 0.45)

# ---- ortam
akarsu(H, M["recap"], 0.05); akarsu(M["trap"], M["end"] + 0.5, 0.05)
water_lap(M["trap"], M["end"], 0.08)
ruzgar(H, M["end"], 0.06)

# ---- miks (orman yankısı her yerde)
ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
