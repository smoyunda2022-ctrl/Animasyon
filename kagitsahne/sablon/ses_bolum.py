"""Bölüm {BOLUM} ses: müzik + efekt ipuçları. Kütüphane: ../motor/ses.py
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


# ---- müzik
drone(0.0, M["forest"], 36.7, 0.12, 300)
pulse_hits(0.0, M["forest"], 0.5, 0.25)
yaylilar(M["forest"] + 0.3, M["end"] + 1.0, [110, 164.8, 220, 261.6], 0.05, 1800, 2.5)
taiko(M["end"], 0.5, 46)

# ---- efektler
put(sfx, alarm(0.8), CUES["S01"][0] - 0.1, 0.07)
yuruyus_pati(0.2, 2.0, 1.2, 0.12, 0.4, 0.9)
put(sfx, growl(1.6, 55), 2.0, 0.5, 0.3)
ruzgar(0.0, M["end"], 0.07)
crickets(M["forest"], M["end"], 0.02)

# ---- miks (orman yankısı her yerde)
ses.miksle(os.path.join("render", "audio.wav"))
duck, GAIN = ses.duck, ses.GAIN
