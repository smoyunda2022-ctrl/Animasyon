"""Bölüm 13 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 13

# kod: (konuşan, metin)   K = Kayra, S = Sistem, Y = eski Kayra, D = Demirci, U = Umay
LINES = {
    "K01": ("K", "Bırak beni!"),
    "K02": ("K", "Kızıl Diş...!"),
    "K03": ("K", "Bir kolye daha... lütfen."),
    "K04": ("K", "Uyumayacağım... uyursam o gelir."),
    "K05": ("K", "Hayır... hayır... daha değil!"),
    "K06": ("K", "Umay! O ben değilim!"),
    "S01": ("S", "Senkronizasyon: yüzde bir."),
    "S02": ("S", "Bağ: iki bölü üç."),
    "S03": ("S", "Birinci gün. Senkronizasyon: yüzde altmış."),
    "S04": ("S", "İkinci gün. Yüzde otuz."),
    "S05": ("S", "Üçüncü gün. Senkronizasyon: sıfır. Beden devredildi."),
    "Y01": ("Y", "Kaçma. O seni silecek... ben de bedenimi alacağım."),
    "Y02": ("Y", "Üç gün doldu... yerine geç."),
    "Y03": ("Y", "Umay... ben döndüm."),
    "D01": ("D", "Beş Eld'le kolye olmaz, evlat."),
    "U01": ("U", "Ağabey...?"),
    "U02": ("U", "Geri döndün... gerçekten sensin!"),
}
ALIAS = {}
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B13_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: su birikintisinde yansıma gülümser, %1
    mark("cold"); say("S01", 0.15); wait(0.35); mark("once")
    # 1) giriş: yeni izleyici (yazı + hızlı planlar, ses yok)
    mark("intro"); wait(3.3)
    # 2) Avcı saldırır, beden donar, Kızıl Diş
    mark("hook"); wait(1.1); mark("don"); wait(0.5)
    say("Y01", 0.1); say("K01", 0.25); mark("uzan"); wait(0.7)
    mark("atil"); wait(0.45); mark("isir"); wait(1.3)
    say("K02", 0.1); mark("bag"); say("S02", 0.25); wait(0.5)
    # 3) 1. gün: sağ eli bağlar; demirci
    mark("gun1"); wait(0.9); say("S03", 0.0); wait(0.2)
    mark("demirci"); say("K03", 0.3); say("D01", 0.35); wait(0.5)
    # 4) 2. gün: uykusuz gece
    mark("gun2"); wait(0.9); say("S04", 0.0); mark("gece"); say("K04", 0.5); wait(1.1); mark("uyku"); wait(0.6)
    # 5) 3. gün: çukurdaki su, kolye, yansıma
    mark("gun3"); wait(0.9); mark("su"); wait(1.4); mark("gulum"); wait(0.5)
    say("Y02", 0.1); say("K05", 0.25); mark("cek"); wait(1.0)
    mark("devir"); say("S05", 0.2); wait(0.4)
    # 6) eski Kayra bedende; Umay
    mark("kalk"); wait(1.8)
    mark("umay"); wait(0.5); say("U01", 0.1); say("Y03", 0.35); say("U02", 0.35); mark("saril"); wait(1.0)
    # 7) suyun içinde Kayra
    mark("cam"); wait(0.4); say("K06", 0.1); wait(0.5); mark("son"); wait(2.2)
    mark("end"); wait(6.0)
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
