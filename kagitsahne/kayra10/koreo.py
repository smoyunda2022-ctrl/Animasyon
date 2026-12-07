"""Bölüm 10 düello zamanlaması: görüntü (sahne.py) ve ses (ses_bolum.py) aynı anları kullanır.

Gerçek zaman (t) -> animasyon zamanı (A): vuruş duraklaması (hit-stop) ve parry ağır çekimi animasyonu yavaşlatır,
ses gerçek zamanda akar. Anahtar kareler animasyon zamanında yazılır: an(gercek_t).
"""
from timeline import CUES as C, MARKS as M
from words import WORDS


def wt(i, k):
    return WORDS[i][k][1]


DUELLO = M["duello"]
KLAS = [DUELLO + 0.55, DUELLO + 1.15, DUELLO + 1.75]        # 3 çarpışma: üst blok, yan blok, Kayra'nın saldırısı
BIND0, BIND1 = DUELLO + 2.05, DUELLO + 2.95                  # kilitlenen kılıçlar (yakın ara plan)
YARA = M["yara"] - 0.28                                      # haydut Kayra'yı keser
K04_CU = C["K04"][0] - 0.12
K04_SON = C["K04"][0] + C["K04"][1]
KARSI = M["karsi"] + 0.12                                    # parry (S03 "Karşı" ile)
V1 = KARSI + 0.72                                            # 1. kesik
V2 = V1 + 0.62                                               # 2. kesik (yükselen)
DISARM = V2 + 0.62                                           # kılıcı elinden uçar
KRIT = DISARM + 0.62                                         # kritik vuruş
DUSUS = M["dusus"]

# (gerçek t0, süre, hız): 0 = donar (hit-stop), 0.3 = ağır çekim
WARP = [(k, 0.07, 0.0) for k in KLAS] + [(YARA, 0.09, 0.0), (KARSI, 0.55, 0.3), (V1, 0.08, 0.0), (V2, 0.08, 0.0),
                                         (DISARM, 0.07, 0.0), (KRIT, 0.14, 0.0)]
CARPISMA = KLAS + [KARSI, DISARM]          # metal-metal (kıvılcım + çınlama)
KESIK = [(YARA, "kayra"), (V1, "haydut"), (V2, "haydut"), (KRIT, "haydut")]   # et (kan)


def an(t):
    """Gerçek zaman -> animasyon zamanı."""
    a = t
    for t0, d, r in WARP:
        a -= (1 - r) * min(max(t - t0, 0.0), d)
    return a
