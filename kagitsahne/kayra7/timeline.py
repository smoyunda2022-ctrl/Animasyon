"""Bölüm 7 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 7

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, G = Hancı Salim, U = Umay
LINES = {
    "K01": ("K", "Doksan dört mü? İlk gün yüzdü..."),
    "K02": ("K", "Benim... sandığım mı?"),
    "K03": ("K", "Seksen yedi... Benim eski seviyem."),
    "K04": ("K", "Bunu okuyorsan... ben başaramadım. Mezarlığa git."),
    "K05": ("K", "Bu... benim el yazım."),
    "K06": ("K", "Beş yüz mü? Bende yüz seksen beş var."),
    "K07": ("K", "Umay... mezarlıktaki kim?"),
    "S01": ("S", "Senkronizasyon: yüzde doksan dört."),
    "S02": ("S", "Kilit şifresi gerekli."),
    "S03": ("S", "Kilit açıldı."),
    "S04": ("S", "Yeni görev: Kolyeyi onar. Beş yüz Eld."),
    "S05": ("S", "Senkronizasyon: yüzde doksan üç."),
    "G01": ("G", "Günaydın delikanlı! Bu da geçen sefer bıraktığın sandık."),
    "U01": ("U", "Ağabey! Kolyen... kırılmış!"),
    "U02": ("U", "Tamiri beş yüz Eld. Tamir olmadan o seni yine bulur."),
    "U03": ("U", "Seni... kendi ellerimle gömdüm, ağabey."),
}
# Aynı kaydın ikinci kez kullanımı: {"S01b": "S01"}
ALIAS = {}
# Önceki bölümde: {"R_K05": "B6_K05"} -> ../kayra6/voices/B6_K05.mp3
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B7_{ALIAS.get(i, i)}.mp3")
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
    # 0) soğuk açılış: vitrin camında yansıma durur (S05 %93) + geri sarma
    mark("cold"); wait(2.0); mark("once"); mark("hook")
    # 1) han odası, sabah: lavabo + ayna
    wait(0.3); say("S01", 0.0); say("K01", 0.3); wait(0.6)
    # 2) tezgâh: Salim sandığı getirir, kilit
    mark("tezgah"); say("G01", 0.0); say("K02", 0.3)
    mark("kilit"); say("S02", 0.2); say("K03", 0.3); mark("acil"); say("S03", 0.3); wait(0.8)
    # 3) günlük
    mark("gunluk"); say("K04", 0.4); mark("elyazi"); say("K05", 0.4); wait(0.6)
    # 4) sokak: Umay
    mark("sokak"); say("U01", 0.8); say("U02", 0.3); say("K06", 0.4); say("S04", 0.3)
    mark("harita"); say("K07", 0.6); wait(0.6); say("U03", 0.0); wait(0.8)
    # 5) vitrin: yansıma durur
    mark("vitrin"); wait(1.2); mark("don"); say("S05", 0.6); wait(1.5)
    # 6) gizem kartı
    mark("end"); wait(6.4)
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
