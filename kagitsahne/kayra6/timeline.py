"""Bölüm 6 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 6

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, G = Han sahibi (Salim)
LINES = {
    "K01": ("K", "Sonunda... şehir."),
    "K02": ("K", "Ben buraya... hiç gelmedim ki."),
    "K03": ("K", "O şey neydi?"),
    "K04": ("K", "Kızıl Diş... nerede?"),
    "K05": ("K", "Bu oyun... normal değil, değil mi?"),
    "K06": ("K", "Silinmiş mi? Ama... Kayra benim."),
    "K07": ("K", "Buyur... on beş Eld."),
    "G01": ("G", "Afiyet olsun, delikanlı."),
    "G02": ("G", "Yine mi sen? Odan hazır, her zamanki gibi."),
    "G03": ("G", "Oda on Eld, yemekle bira beş. Toplam on beş."),
    "S01": ("S", "Kayıt bulundu. Oyuncu: Kayra. Durum: Silindi."),
    "S02": ("S", "Yemek tüketildi. Can ve enerji yenileniyor."),
    "S03": ("S", "Varlık kayıtlı değil."),
    "S04": ("S", "Müttefik konumu bilinmiyor. Bağ: bir bölü üç."),
    "S05": ("S", "Oyuncu kaydı sorgulanıyor..."),
    "S06": ("S", "Uyarı. Bu sorgu kaydedildi."),
}
# Aynı kaydın ikinci kez kullanımı: {"S01b": "S01"}
ALIAS = {}
# Önceki bölümde: {"R_K05": "B5_K05"} -> ../kayra5/voices/B5_K05.mp3
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B6_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: odada kayıt sorgusu sonucu (S01 "Durum: Silindi.") + geri sarma
    mark("cold"); wait(2.0); mark("once"); mark("hook")
    # 1) şehir kapısı: yağmur diner, Kayra arkadan yürür
    wait(0.5); say("K01", 0.0); wait(0.5)
    # 2) han dışı: tabela, kapı açılır
    mark("dis"); wait(1.7)
    # 3) han içi: kalabalık, tezgâha yürür
    mark("han"); wait(2.2)
    mark("tezgah"); say("G03", 0.0)
    mark("envanter"); wait(1.9); say("K07", 0.0)
    mark("odeme"); wait(1.3); say("G02", 0.0); say("K02", 0.3)
    # 4) masa: oturur, hancı tepsiyi getirir, yemek
    mark("masa"); wait(1.6); say("G01", 0.0)
    mark("yemek"); wait(3.2); say("S02", 0.0); wait(0.6)
    # 5) oda: sisteme sorular
    mark("oda"); wait(1.4); say("K03", 0.0); say("S03", 0.3); say("K04", 0.5); say("S04", 0.3)
    say("K05", 0.6); wait(1.3); mark("sorgu"); say("S05", 0.0); wait(0.5); mark("kayit"); say("S01", 0.0)
    say("K06", 0.5); say("S06", 0.4); mark("mum"); wait(0.3)
    # 6) yansıma geç kıpırdar
    mark("yansima"); wait(3.0)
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
