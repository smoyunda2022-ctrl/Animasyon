"""Bölüm 11 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 11

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, D = Demirci, H = Haydut, Y = eski Kayra (Kayra'nın ağzından)
LINES = {
    "K01": ("K", "Artık beni göremez."),
    "K02": ("K", "Kazıyorum."),
    "K03": ("K", "Boş..."),
    "K04": ("K", "Kapak... içeriden tırmalanmış."),
    "K05": ("K", "Bu tırnak izleri... benim."),
    "S01": ("S", "Kayıt bulunamadı."),
    "S02": ("S", "Beş yüz Eld ödendi. Kolye onarıldı."),
    "S03": ("S", "Gizlenme aktif. Senkronizasyon sabitlendi."),
    "S04": ("S", "Uyarı: bu bedende iki kayıt var."),
    "S05": ("S", "Senkronizasyon: yüzde doksan."),
    "D01": ("D", "Bu tılsım seni gizler... ama ölüleri değil."),
    "H01": ("H", "Burası. O gece toprak... kendi kendine açıldı."),
    "H02": ("H", "O gece mezardan... sen çıktın."),
    "Y01": ("Y", "Bu beden... benim."),
    "R_H04": ("H", "O gece... mezardan bir şey çıktı."),
}
# Aynı kaydın ikinci kez kullanımı: {"S01b": "S01"}
ALIAS = {}
# Önceki bölümde: {"R_K05": "B10_K05"} -> ../kayra10/voices/B10_K05.mp3
RECAP = {"R_H04": "B10_H04"}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B11_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: boş tabut, "Kayıt bulunamadı."
    mark("cold"); say("S01", 0.1); wait(2.0 - 0.1 - dur("S01")); mark("once")
    # 1) geri dönüş: o gece, mezardan çıkan el (B10 H04 sesi)
    mark("fb"); say("R_H04", 0.15); wait(0.5)
    # 2) 1 saat önce: demirci, kolye onarılır
    mark("hook"); say("S02", 0.15); say("D01", 0.3); say("S03", 0.3); mark("k01"); say("K01", 0.3); wait(0.3)
    # 3) mezarlık: haydut yol gösterir, kazı
    mark("mezar"); say("H01", 0.6); say("K02", 0.4)
    mark("kazi"); wait(3.4)
    mark("tabut"); wait(1.1); say("K03", 0.3); wait(0.6)
    mark("kapak"); say("K04", 0.2); mark("tirnak"); say("K05", 0.6)
    mark("h02"); say("H02", 0.4); say("S04", 0.4)
    # 4) el kendi kendine kalkar, eski Kayra konuşur
    mark("el"); wait(1.4); say("Y01", 0.2); say("S05", 0.5); wait(1.0)
    # 5) bitiş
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
