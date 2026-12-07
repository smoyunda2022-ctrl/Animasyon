"""Bölüm 12 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 12

# kod: (konuşan, metin)   K = Kayra, S = Sistem, H = Haydut, Y = eski Kayra (Kayra'nın ağzından)
LINES = {
    "K01": ("K", "Elim... beni dinlemiyor!"),
    "K02": ("K", "Bırak... onu!"),
    "K03": ("K", "Üç gün... ne demek bu?"),
    "K04": ("K", "Hayır!"),
    "K05": ("K", "O... beni görüyor."),
    "S01": ("S", "Uyarı: beden kontrolü yabancı."),
    "S02": ("S", "Senkronizasyon: yüzde seksen dokuz."),
    "S03": ("S", "Senkronizasyon sıfıra inerse... beden devredilir."),
    "S04": ("S", "Gizlenme kapandı."),
    "S05": ("S", "Hedef bulundu."),
    "H01": ("H", "Sen... sen o değilsin!"),
    "Y01": ("Y", "Üç gün. Sonra bu beden... yine benim."),
    "Y02": ("Y", "Saklanmak yok artık."),
}
ALIAS = {}
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B12_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: kendi eli kılıcı boğazına dayamış
    mark("cold"); say("K01", 0.1); wait(0.15); mark("once")
    # 1) yeni izleyiciye: öldü / başka bedende uyandı / beden geri istiyor (yazı + hızlı planlar, ses yok)
    mark("intro"); wait(3.3)
    # 2) mezarlık: sağ el kılıcı kapar, haydudu keser
    mark("hook"); say("S01", 0.2); mark("kap"); wait(0.9)
    mark("savur"); wait(0.9); say("K02", 0.1); wait(0.2)
    mark("ip"); wait(0.5); say("H01", 0.1); mark("kac"); wait(0.6)
    mark("senk"); say("S02", 0.2)
    # 3) bıçak boğaza: eski Kayra konuşur, toprağa 3 GÜN yazar
    mark("bogaz"); wait(1.0); say("Y01", 0.1); mark("yazi"); wait(1.2); say("K03", 0.2); say("S03", 0.3)
    # 4) kolye: el koparır
    mark("kolye"); wait(0.9); say("K04", 0.1); mark("kopar"); wait(0.7); say("S04", 0.2)
    mark("y02"); say("Y02", 0.3); wait(0.6)
    # 5) Avcı
    mark("avci"); wait(1.0); say("K05", 0.1); mark("s05"); say("S05", 0.3); mark("atak"); wait(1.2)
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
