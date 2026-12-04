"""Bölüm 3 ses miksi: motor/ses.py kütüphanesiyle. Konuşma her an arka plandan >=14 dB yukarıda.
python3 audio_ep3.py  -> render/audio.wav ; sonra dizi/ep son (loudnorm -15 LUFS)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "motor"))
from timeline import CUES, MARKS, TOTAL, voice_path
import ses
ses.baslat(TOTAL)
ses.sesleri_yukle(CUES, voice_path, genis_yanki=("S08", "S11", "R_S09"))
from ses import *
M = MARKS

from words import WORDS
from timeline import CUES as _C
def w0(i, k): return WORDS[i][k][1] if i in WORDS else _C[i][0]
def ce(i): return _C[i][0] + _C[i][1]
S01b_t = _C["S01b"][0]

# ---- müzik
drone(0.0, M["recap"], 36.7, 0.13, 300)                      # kanca: Kızıl Ay
pulse_hits(0.0, M["hook_lunge"], 0.3, 0.26)
drone(M["recap"], M["choice"], 36.7, 0.08, 260)              # önceki bölümde
pad(M["recap_moon"], M["choice"], [207.7, 220, 293.7, 311.1], 0.035, 700)
pad(M["choice"] + 0.6, M["upgrade"] + 1.5, [261.6, 329.6, 392, 523.3], 0.03, 2200)   # Sistem: duraklatılmış, havada
put(music, piano_note(523.3, 3.0), M["choice"] + 0.7, 0.06); put(music, piano_note(659.3, 3.0), M["choice_q"] + 0.1, 0.06)
drone(M["choice"] + 9.5, M["upgrade"] + 2.0, 49, 0.05, 300)  # uyarıyla gelen gerilim
drone(M["forest"], M["run"], 41.2, 0.11, 340)                # yeni dünya: daha dolgun
pad(M["forest"] + 0.3, M["pack"], [220, 277.2, 329.6], 0.03, 1500)
pad(M["pack"], M["run"], [207.7, 220, 311.1], 0.04, 800)
pulse_hits(M["pack"], M["think"], 0.5, 0.25)
pulse_hits(M["run"], M["slash"], 0.22, 0.32)                 # kaçış
drone(M["run"], M["jump"], 55, 0.1, 600)
pad(M["slash"] + 0.4, M["jump"], [220, 277.2, 329.6, 440], 0.035, 1400)
drone(M["water"], M["pendant"], 36.7, 0.12, 260)             # dere: Kızıl Diş
pad(M["alpha"] + 0.4, M["pendant"], [196, 207.7, 293.7], 0.04, 700)
pulse_hits(M["hide"], M["pendant"], 0.9, 0.3)
pad(M["pendant"], M["leave"], [246.9, 293.7, 370, 440], 0.03, 1800)                  # kolye: gizem
put(music, piano_note(587.3, 3.5), M["pendant"] + 0.9, 0.07); put(music, piano_note(554.4, 3.5), w0("S10", 1), 0.08)
drone(M["leave"], M["look"], 41.2, 0.06, 300)
drone(M["look"], M["end"] + 0.5, 32.7, 0.15, 260)            # son: bakış
pad(M["look"] + 0.3, M["end"], [196, 207.7, 277.2, 293.7], 0.05, 600)
pulse_hits(M["look"], M["end"], 0.45, 0.32)

# ---- efektler
heartbeat(0.05, 0.9); heartbeat(0.9, 0.9); heartbeat(1.75, 1.0)
put(sfx, alarm(0.8), 0.15, 0.08)
put(sfx, growl(1.4, 60), 0.3, 0.6, 0.3)
put(sfx, snarl(0.6), M["hook_lunge"] - 0.3, 0.9); put(sfx, whoosh(0.35), M["hook_lunge"], 0.9)
put(sfx, impact(1.4), M["hook_lunge"] + 0.3, 1.0); put(sfx, glitch_snd(0.4), M["recap"] - 0.3, 0.35)
put(sfx, rewind_snd(0.7)[::-1], M["recap"], 0.35)
put(sfx, howl(3.0, 400, 620), M["recap_pack"] - 0.2, 0.25, -0.3)
for k in range(4): put(sfx, howl(2.4, 380 + k * 30, 560 + k * 25), M["recap_pack"] + 0.3 + k * 0.4, 0.09, -0.6 + k * 0.4)
put(sfx, tape_stop(0.9), M["choice"] - 0.05, 0.5); put(sfx, glitch_snd(0.35), M["choice"], 0.3)
put(sfx, chime([1318.5, 1760], 1.2), _C["S02"][0] - 0.1, 0.18)
put(sfx, chime([1046.5, 1568], 1.2), _C["S03"][0] - 0.1, 0.18)
tick(M["choice_q"], M["choice_yes"], 1.0)
put(sfx, alarm(0.6), _C["S04"][0] - 0.05, 0.06); put(sfx, impact(1.6, 50), _C["S04"][0], 0.35)
evet = w0("K02", 0)
put(sfx, blip(1800, 0.04), evet + 0.05, 0.6); put(sfx, chime([880, 1318.5, 1760], 1.4), evet + 0.1, 0.25)
UP0 = M["upgrade"] + 2.6
put(sfx, riser(UP0 + 2.4 - (M["upgrade"] + 1.0)), M["upgrade"] + 1.0, 0.35)
put(sfx, glitch_snd(0.6), UP0 - 0.4, 0.3)
crackle(UP0, UP0 + 2.4, 18, 0.25)                             # kâğıt parçaları
put(sfx, impact(2.6, 55), UP0 + 2.45, 0.9); arpeggio(UP0 + 2.5, [523.3, 659.3, 784, 1046.5], 0.06, 0.3, 2.0)
ruzgar(M["forest"], M["run"], 0.09); ruzgar(M["run"], M["jump"], 0.05); ruzgar(M["water"], M["end"], 0.06)
rustle(M["scent"] + 1.5, 0.5, 0.2)
for k in range(6): put(sfx, growl(1.2 + 0.2 * k, 55 + 5 * k), M["pack"] + 0.15 * k + 0.2, 0.25, -0.8 + 0.3 * k)
put(sfx, alarm(1.0), _C["S01b"][0], 0.07)
for k in range(4): heartbeat(_C["S01b"][0] - 0.4 + k * 0.8, 0.8)
put(sfx, whoosh(0.4), w0("K06", 0) - 0.1, 0.4)
adimlar(M["run"], M["lunge"] + 0.1, 0.31, 0.32)
for k, pn in enumerate((0.45, 0.65)): dortnala_ses(M["run"], M["lunge"], 0.46, 0.16, pn, -k * 0.37)
dortnala_ses(M["lunge"], M["slash"] - 0.55, 0.42, 0.3, -0.6)
put(sfx, growl(2.0, 60), M["run"] + 0.4, 0.5, 0.5); put(sfx, snarl(0.6), M["lunge"] + 0.1, 0.9, -0.4)
put(sfx, whoosh(0.4), M["lunge"] + 0.3, 0.7)
put(sfx, kesik_suzulme(0.32), M["slash"] - 0.2, 0.9); put(sfx, metal_cinlama(1350, 2.4), M["slash"], 0.45)
put(sfx, adim(1.4), M["slash"] - 0.1, 0.4)
t_on = M["run"] + 1.15                                           # yakından geçen kurt (sağdan sola)
put(sfx, snarl(0.6), t_on + 0.25, 0.8, 0.6); put(sfx, whoosh(0.5), t_on + 0.35, 0.6, -0.2)
dortnala_ses(t_on, t_on + 1.3, 0.4, 0.4, 0.2)
put(sfx, whoosh(0.3), M["slash"] - 0.42, 0.35)                   # kılıcı başının üstüne kaldırış
put(sfx, et_kesik(0.5), M["slash"], 0.85, -0.3)                   # bıçak kurda girer
put(sfx, splash(0.5), M["slash"] + 0.05, 0.12, -0.4)              # kan sıçraması
put(sfx, impact(1.5, 85), M["slash"] + 0.02, 1.0); put(sfx, yelp(0.6), M["slash"] + 0.1, 0.8, -0.3)
arpeggio(M["slash"] + 0.2, [784, 1046.5, 1318.5], 0.06, 0.3, 1.2)
adimlar(ce("K09") - 0.2, M["jump"], 0.3, 0.18)
adimlar(M["jump"], M["jump"] + 1.27, 0.3, 0.3, -0.3)
put(sfx, adim(1.6), M["jump"] + 1.27, 0.45, -0.1)
put(sfx, whoosh(0.5), M["jump"] + 1.25, 0.8)
SPL = M["jump"] + 1.85
put(sfx, splash(1.4), SPL, 1.0); put(sfx, impact(1.2, 60), SPL, 0.4)
water_lap(SPL + 0.4, M["end"], 0.12)
put(sfx, chime([698.5, 1046.5], 1.2), _C["S07"][0] - 0.05, 0.15)
put(sfx, impact(2.2, 45), M["alpha"] + 0.2, 0.6); put(sfx, growl(2.6, 48), M["alpha"] + 0.6, 0.5, 0.4)
put(sfx, howl(3.4, 380, 600), M["alpha"] + 0.1, 0.22, 0.4)
for k in range(5): heartbeat(M["hide"] + k * 0.85, 0.7)
put(sfx, growl(1.6, 50), M["hide"] + 1.2, 0.35, 0.5)
put(sfx, bell(392, 3.5), M["pendant"] + 0.4, 0.18)
arpeggio(_C["S09"][0] - 0.05, [523.3, 659.3, 784], 0.09, 0.3)
put(sfx, glitch_snd(0.5), w0("S10", 1) - 0.05, 0.3)
yuruyus_pati(M["leave"] + 0.6, M["leave"] + 3.6, 1.1, 0.1, 0.5, 0.9)
put(sfx, howl(3.0, 380, 560), M["leave"] + 1.0, 0.12, 0.6)
put(sfx, impact(2.4, 40), M["look"] + 0.05, 0.8); put(sfx, growl(3.0, 46), M["look"] + 0.4, 0.45)
put(sfx, bell(130.8, 4.0), _C["S11"][0] - 0.1, 0.35)
put(sfx, impact(3.0, 38), M["end"] - 0.05, 1.0)

# ---- v3 katmanları
# müzik: yaylılar, koro, davul, çello
yaylilar(M["forest"] + 0.5, M["pack"] + 0.5, [110, 164.8, 220, 261.6], 0.05, 1800, 3.0)
yaylilar(M["pack"], M["run"], [103.8, 155.6, 207.7, 246.9], 0.06, 1400, 1.5)
for k in range(int((M["think"] - M["pack"]) / 1.0)): taiko(M["pack"] + 0.5 + k * 1.0, 0.18, 52)
cello_ostinato(M["run"], M["slash"] - 0.2, 0.155, [110, 110, 130.8, 110, 146.8, 110, 130.8, 164.8], 0.07)
k = 0
while M["run"] + k * 0.62 < M["slash"] - 0.3:
    taiko(M["run"] + k * 0.62, 0.32 if k % 2 == 0 else 0.2, 58 if k % 2 == 0 else 72); k += 1
taiko(M["slash"], 0.6, 46); taiko(M["slash"] + 0.31, 0.3, 52)
yaylilar(M["slash"] + 0.4, M["jump"], [110, 138.6, 164.8, 220], 0.04, 2400, 0.8)
taiko(M["alpha"] + 0.2, 0.55, 42)
koro(M["alpha"] + 0.4, M["hide"] + 1.0, [146.8, 174.6, 220], 0.05)
yaylilar(M["hide"], M["pendant"], [73.4, 110, 155.6], 0.05, 900, 1.0)
yaylilar(M["pendant"] + 0.5, M["leave"] + 0.5, [246.9, 293.7, 370, 493.9], 0.03, 3000, 2.5)
koro(M["look"] + 0.2, M["end"] + 2.0, [130.8, 155.6, 196], 0.06)
for k in range(8): taiko(M["look"] + 0.05 + k * 0.45, 0.18 + 0.02 * k, 50)
# ortam: gece orman sesleri
crickets(M["forest"], M["pack"], 0.025); crickets(M["pendant"], M["look"], 0.018)
baykus(M["forest"] + 1.8, 0.05, -0.6); baykus(M["pendant"] + 3.5, 0.035, 0.6)
for k in range(5): rustle(M["forest"] + 1.0 + k * 1.4 + rng.uniform(0, 0.5), 0.4, 0.06)
# kurtlar: sürü girişinde sinsi patiler, Kızıl Diş'in ağır adımları
for k, pn in enumerate((-0.6, 0.6, -0.3, 0.3)): yuruyus_pati(M["pack"] + 0.3 * k, M["pack"] + 2.6, 1.1, 0.05, pn, 0.4)
yuruyus_pati(M["alpha"], M["alpha"] + 2.4, 1.2, 0.14, 0.3, 1.0)
put(sfx, growl(1.8, 52), M["pack"] + 2.8, 0.25, 0.2)


# ---- nefes, efor, foley, akarsu (görüntüdeki nefes buharı ritimleriyle aynı)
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
nefes_bolge(M["forest"] + 0.4, M["scent"], 3.2, 0.10)
nefes_kes(M["scent"] + 0.2, 0.45)
nefes_bolge(M["scent"] + 0.6, M["think"], 1.5, 0.15, 1.2)       # korku: sık soluma
nefes_kes(M["pack"] + 0.3, 0.5)
nefes_bolge(M["think"], M["run"], 3.0, 0.09)
nefes_bolge(M["run"], M["lunge"], 0.93, 0.2, 1.3)               # koşu: nefes nefese
efor(M["slash"] - 0.1, 0.45)
nefes_bolge(M["slash"] + 0.6, M["jump"], 1.3, 0.14, 1.1)
efor(M["jump"] + 1.27, 0.45)                                    # sıçrayış
nefes_kes(SPL + 0.9, 0.55)                                      # sudan çıkınca soluk
nefes_bolge(SPL + 1.3, M["hide"], 2.4, 0.09)
nefes_ver(M["leave"] + 0.8, 0.35, 1.3)                          # rahatlama: "Gidiyorlar..."
nefes_kes(M["look"] + 0.1, 0.5)
# kıyafet hışırtısı: el kaldırma, irkilme, kılıç çekme, koşu adımları
for tt in (38.4, 40.0, M["scent"] + 0.2, M["pack"] + 0.3, M["lunge"], M["lunge"] + 0.4, M["slash"] - 0.15):
    hisirti(tt, 0.35, 0.12)
k = 0
while M["run"] + k * 0.62 < M["lunge"]:
    hisirti(M["run"] + k * 0.62 + 0.05, 0.2, 0.06); k += 1
# dere: akan su sahne boyunca (kolye sahnesi de dere kıyısında)
akarsu(M["jump"] - 0.3, M["end"] + 0.5, 0.05)

# ---------------- miks ----------------
# orman yankısı (send): orman sahnelerinde tam, Sistem/önceki bölümde az
_t = np.arange(N) / SR
ses.miksle("render/audio.wav", yanki=0.35 + 0.65 * np.clip((_t - M["forest"] + 0.5) / 1.0, 0, 1))
duck, GAIN = ses.duck, ses.GAIN
