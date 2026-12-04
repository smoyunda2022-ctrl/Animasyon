"""Bölüm 4 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 4

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, G = diğer karakter
LINES = {
    "S01": ("S", "Uyarı. Boss savaşı başladı."),
    "S02": ("S", "Kızıl Diş. Seviye dokuz."),
    "K01": ("K", "Kaçamam... Suda ondan hızlı olamam."),
    "K02": ("K", "O zaman... savaşırım!"),
    "S03": ("S", "Üç hasar."),
    "K03": ("K", "Üç mü...? Kılıç ona işlemiyor bile."),
    "S04": ("S", "Ağır hasar alındı. Durum: Kanama."),
    "K04": ("K", "Ah...! Kalk Kayra... kalk!"),
    "S05": ("S", "Umay'ın kolyesi etkinleşti. Koruma kalkanı."),
    "S06": ("S", "Kalkan kırıldı. Gizleme devre dışı. Kalan can: bir."),
    "K05": ("K", "Bir can... Bir hata daha yaparsam biterim."),
    "K06": ("K", "Düşün... Oyunda sürü liderlerinin hep bir zayıf noktası olurdu."),
    "K07": ("K", "Sol gözündeki yara! Oyunda bu bir zayıf nokta işaretiydi!"),
    "K08": ("K", "Gel buraya! Gel de al beni!"),
    "S07": ("S", "Zayıf nokta! Kritik vuruş, beş kat. Elli beş hasar."),
    "S08": ("S", "Eşya düştü: Kızıl Diş'in kırık dişi."),
    "K09": ("K", "Sadece... elli beş mi?"),
    "K10": ("K", "Kaçıyorlar...? Kızıl Diş bile..."),
    "S09": ("S", "Uyarı. Bölgeye bilinmeyen bir varlık girdi."),
    "S10": ("S", "Seviye: veri yok."),
    "S11": ("S", "Gizli başarım açıldı: Seviye dokuza karşı hayatta kal."),
    "S12": ("S", "Ödül: iki yüz Eld. Unvan: Kurdun Hatırladığı."),
    "K11": ("K", "İki yüz Eld... Hayatta kalırsam yirmi gece handa uyurum."),
    "K12": ("K", "Bu... oyunda yoktu."),
    "S13": ("S", "Kızıl Ay'ın bitmesine: iki saat on iki dakika."),
    # önceki bölümde (Bölüm 3 kayıtları)
    "R_S08": ("R", "Sürü lideri: Kızıl Diş. Seviye dokuz."),
    "R_K15": ("R", "Hayır... Bana bakıyor."),
}
# Aynı kaydın ikinci kez kullanımı: {"S01b": "S01"}
ALIAS = {}
# Önceki bölümde: ../kayra3/voices/B3_*.mp3
RECAP = {"R_S08": "B3_S08", "R_K15": "B3_K15"}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B4_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: bölümün en sert anı (kalkan kırılır, KALAN CAN: 1) + "2 dakika önce" kartı
    mark("cold"); wait(1.5); mark("once"); wait(0.7)
    # 1) kanca: Kızıl Diş kayadan suya iner, boss çubuğu
    mark("hook"); wait(0.3); say("S01", 0.0); wait(0.2); say("S02", 0.0); wait(0.5)
    # 2) önceki bölümde (yalnız en vurucu iki an, ~7 sn)
    mark("recap"); say("R_S08", 0.3); say("R_K15", 0.3); wait(0.5)
    # 3) kapana kısıldı -> ilk saldırı
    mark("trap"); wait(0.4); say("K01", 0.0); say("K02", 0.3)
    mark("hit1"); wait(0.45); say("S03", 0.0); say("K03", 0.3)
    # 4) pençe: savrulur, kanama
    mark("swipe"); wait(0.9); say("S04", 0.0); say("K04", 0.3)
    # 5) ölümcül ısırık -> kolye kalkanı kırılır
    mark("bite"); wait(0.8); say("S05", 0.0); mark("shield_break"); wait(0.5); say("S06", 0.0); say("K05", 0.4)
    # 6) oyun bilgisi: zayıf nokta
    mark("think"); say("K06", 0.3); say("K07", 0.3)
    # 7) tuzak: devrik gövde, kışkırtma, atılış, yaraya vuruş
    mark("taunt"); wait(0.6); say("K08", 0.0); mark("charge"); wait(1.2); mark("strike")
    say("S07", 0.25); say("S08", 0.3); say("K09", 0.3)
    # 8) öfke -> sürü kaçar -> bilinmeyen varlık
    mark("rage"); wait(0.9); mark("flee"); wait(0.5); say("K10", 0.0); say("S09", 0.3); say("S10", 0.2); wait(0.5)
    # 9) ödül
    mark("reward"); say("S11", 0.3); say("S12", 0.3); say("K11", 0.4)
    # 10) siluet + sayaç
    mark("shadow"); wait(0.9); say("K12", 0.0); mark("clock"); wait(0.3); say("S13", 0.0); wait(0.8)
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
