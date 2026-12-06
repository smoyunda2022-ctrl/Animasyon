"""Bölüm 8 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 9

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, Y = Yansıma
LINES = {
    "K01": ("K", "Gözler... Bir değil. Onlarca."),
    "K02": ("K", "Gelin bakalım. Bu kılıç paslı değil."),
    "K03": ("K", "Çekil... üstümden!"),
    "K04": ("K", "Yaşıyorum... Hâlâ yaşıyorum."),
    "K05": ("K", "Bir K... ve yüzlerce çentik. Biri burada gün saymış."),
    "K06": ("K", "Kimden saklanıyordun?"),
    "S01": ("S", "Uyarı: Düşman sayısı: on iki."),
    "S02": ("S", "Kritik vuruş. Hasar: on altı."),
    "S03": ("S", "Seviye atladın. Seviye üç. Can: altmış."),
    "S04": ("S", "Görev tamamlandı. Ödül: altmış Eld."),
    "S05": ("S", "Senkronizasyon: yüzde doksan iki."),
    "Y01": ("Y", "Burası... benim saklandığım yerdi."),
    "Y02": ("Y", "Ondan saklanıyordum. Şimdi sıra sende."),
}
# Aynı kaydın ikinci kez kullanımı: {"S01b": "S01"}
ALIAS = {}
# Önceki bölümde: {"R_K05": "B7_K05"} -> ../kayra7/voices/B7_K05.mp3
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B9_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: karanlıkta kızıl gözler, DÜŞMAN: 12
    mark("cold"); wait(2.0); mark("once"); mark("hook")
    # 1) mahzene iniş (fener), gözler
    wait(0.2); say("K01", 0.0); say("S01", 0.3); say("K02", 0.3)
    # 2) savaş: arkadan-üstten kamera, sıçanlar 12 -> 1, can 50 -> 22
    mark("savas"); wait(7.0)
    # 3) Kral Sıçan: boss çubuğu, Kayra yere yapışır, can -> 9
    mark("kral"); wait(1.6); mark("yapis"); say("K03", 0.3); wait(0.3)
    mark("kritik"); say("S02", 0.2); wait(0.5)
    # 4) seviye 3 + ödül
    mark("seviye"); say("S03", 0.3); say("K04", 0.3); say("S04", 0.3); wait(0.3)
    # 5) duvar: K ve çentikler
    mark("duvar"); say("K05", 0.4); wait(0.3)
    # 6) su birikintisi: yansıma
    mark("su"); say("Y01", 0.6); say("K06", 0.4); say("Y02", 0.4); say("S05", 0.4); wait(1.0)
    # 7) bitiş kartı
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
