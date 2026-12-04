"""Bölüm {BOLUM} zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = {BOLUM}

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, G = diğer karakter
LINES = {
    "S01": ("S", "Uyarı. Gece etkinliği başladı."),
    "K01": ("K", "Yine mi bu orman..."),
    "K02": ("K", "Bu sefer hazırlıklıyım."),
}
# Aynı kaydın ikinci kez kullanımı: {"S01b": "S01"}
ALIAS = {}
# Önceki bölümde: {"R_K05": "B{ONCEKI}_K05"} -> ../kayra{ONCEKI}/voices/B{ONCEKI}_K05.mp3
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B{BOLUM}_{ALIAS.get(i, i)}.mp3")
    return p if os.path.exists(p) else None


_cache = {}


def dur(i):
    if i not in _cache:
        p = voice_path(i)
        if p is None:   # ses henüz gelmedi: metinden kaba tahmin (taslak render için)
            _cache[i] = 0.4 + 0.075 * len(LINES[ALIAS.get(i, i)][1])
        else:
            _cache[i] = float(subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())
    return _cache[i]


def build():
    t = 0.0
    cues, marks = {}, {}

    def say(i, gap=0.35):
        nonlocal t
        t += gap
        cues[i] = (t, dur(i))
        t += dur(i)

    def wait(x):
        nonlocal t
        t += x

    def mark(n):
        marks[n] = t

    # 1) kanca: ilk 3 saniye aksiyon / tehlike
    mark("hook"); wait(0.2); say("S01", 0.0); wait(0.4)
    # 2) sahne
    mark("forest"); wait(0.5); say("K01", 0.0); wait(0.4)
    say("K02", 0.0); wait(0.6)
    # 3) bitiş kartı
    mark("end"); wait(3.4)
    mark("total")
    return cues, marks


CUES, MARKS = build()
TOTAL = MARKS["total"]

if __name__ == "__main__":
    for k, v in sorted(MARKS.items(), key=lambda x: x[1]):
        print(f"{v:7.2f}  {k}")
    for k, (s, d) in sorted(CUES.items(), key=lambda x: x[1][0]):
        print(f"   {k:6} {s:6.2f}-{s + d:6.2f}")
    print(f"TOPLAM {TOTAL:.1f} sn")
