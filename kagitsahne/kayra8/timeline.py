"""Bölüm 8 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 8

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, D = Demirci
LINES = {
    "K01": ("K", "Önce kılıç. Bu paslı şeyle kimseyi koruyamam."),
    "K02": ("K", "Üç yüz mü? ...Demir olsun."),
    "K03": ("K", "Al. Yüz Eld."),
    "K04": ("K", "Bana mı? Ben buraya hiç gelmedim."),
    "K05": ("K", "Altmış Eld... Başlangıç için yeter."),
    "K06": ("K", "Mezarlık için kılıç... Ben neyi öldürmeye çalışıyordum?"),
    "S01": ("S", "Demir Kılıç: yüz Eld. Saldırı: sekiz."),
    "S02": ("S", "Çelik Kılıç: üç yüz Eld."),
    "S03": ("S", "Yüz Eld harcandı. Kalan: seksen beş."),
    "S04": ("S", "Yeni silah kuşanıldı. Saldırı: üçten sekize."),
    "S05": ("S", "Görev panosu: Değirmen mahzeni. Ödül: altmış Eld."),
    "S06": ("S", "Kolyeyi onar: seksen beş bölü beş yüz Eld."),
    "D01": ("D", "Paslı Kılıç mı? Bununla ölürsün, evlat."),
    "D02": ("D", "Bu kabza... bunu ben yapmıştım. Sana."),
    "D03": ("D", "Geçen kış geldin. Mezarlık için kılıç istedin."),
}
# Aynı kaydın ikinci kez kullanımı: {"S01b": "S01"}
ALIAS = {}
# Önceki bölümde: {"R_K05": "B7_K05"} -> ../kayra7/voices/B7_K05.mp3
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B8_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: yeni kılıç, Saldırı 3 -> 8
    mark("cold"); wait(2.0); mark("once"); mark("hook")
    # 1) çarşı: kalabalık, Kayra'nın bildikleri
    wait(0.3); say("K01", 0.0); wait(0.4)
    # 2) demirci
    mark("demirci"); say("D01", 0.2); say("S01", 0.4); say("S02", 0.3); say("K02", 0.3)
    mark("odeme"); say("K03", 0.4); say("S03", 0.3)
    mark("kusan"); say("S04", 0.4)
    # 3) kabza
    mark("kabza"); say("D02", 0.6); say("K04", 0.3); say("D03", 0.4); wait(0.6)
    # 4) görev panosu
    mark("pano"); say("S05", 0.5); say("K05", 0.4); say("S06", 0.3)
    # 5) değirmen mahzeni
    mark("mahzen"); say("K06", 0.6); wait(1.2)
    # 6) bitiş kartı
    mark("end"); wait(4.0)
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
