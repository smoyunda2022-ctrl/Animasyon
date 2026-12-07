"""Bölüm 8 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 10

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, H = Haydut
LINES = {
    "K01": ("K", "Bu iş... kolyeyi bitirir."),
    "K02": ("K", "Kervan devrilmiş... Burada bir yerde."),
    "K03": ("K", "İn aşağı. Ödülüm sensin."),
    "K04": ("K", "Ben... daha ölmedim!"),
    "K05": ("K", "Maskeni çıkar."),
    "K06": ("K", "Mezarımı... sen mi kazdın?"),
    "K07": ("K", "Biri... beni izliyor."),
    "S01": ("S", "Kral Sıçan dişi satıldı. Altmış Eld."),
    "S02": ("S", "Yeni görev: Gölge Haydut. Ödül: üç yüz Eld."),
    "S03": ("S", "Karşı saldırı."),
    "S04": ("S", "Görev tamamlandı. Kolye onarılabilir."),
    "S05": ("S", "Senkronizasyon: yüzde doksan bir."),
    "H01": ("H", "Gece yolunda tek başına mı, çocuk?"),
    "H02": ("H", "O kılıç seni kurtarmaz!"),
    "H03": ("H", "Sen... ölmüştün! Mezarını ben kazdım!"),
    "H04": ("H", "O gece... mezardan bir şey çıktı."),
}
# Aynı kaydın ikinci kez kullanımı: {"S01b": "S01"}
ALIAS = {}
# Önceki bölümde: {"R_K05": "B7_K05"} -> ../kayra7/voices/B7_K05.mp3
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B10_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: kılıç çarpışması, KARŞI SALDIRI
    mark("cold"); wait(2.0); mark("once"); mark("hook")
    # 1) tezgâh: diş satılır, pano: ilan, Kayra yakın
    wait(0.15); say("S01", 0.0)
    mark("pano"); say("S02", 0.3)
    mark("k01"); say("K01", 0.3); wait(0.3)
    # 2) orman yolu, gece: devrik kervan, haydut ağaçtan iner
    mark("yol"); say("K02", 0.4); say("H01", 0.5); say("K03", 0.3); say("H02", 0.3)
    # 3) düello (arkadan-üstten kamera): parry, yara, karşı saldırı
    mark("duello"); wait(3.6); mark("yara"); say("K04", 0.2); wait(0.6)
    mark("karsi"); say("S03", 0.1); wait(3.0)
    # 4) haydut düşer, maske
    mark("dusus"); wait(0.6); say("K05", 0.2)
    mark("maske"); say("H03", 0.5); say("K06", 0.3); say("H04", 0.4); wait(0.5)
    # 5) ödül
    mark("odul"); say("S04", 0.3); wait(0.6)
    # 6) Hata Avcısı izliyor
    mark("avci"); say("K07", 0.6); say("S05", 0.4); wait(1.0)
    # 7) bitiş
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
