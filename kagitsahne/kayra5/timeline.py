"""Bölüm 5 zaman çizelgesi: gerçek ses sürelerinden kurulur.

Yeni bölümde değişecek yerler: BOLUM, LINES (senaryodaki replikler), RECAP (önceki bölümden
"Önceki bölümde" için kullanılacak kayıtlar) ve build() içindeki akış (say / wait / mark).
mark(ad) ile sahne sınırları ve ses ipuçları için zaman işaretleri koyulur.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BOLUM = 5

# kod: (konuşan, metin)   konuşan: K = Kayra, S = Sistem, G = diğer karakter
LINES = {
    "K01": ("K", "Hayır... daha ölemem."),
    "S02": ("S", "Envanter. Umay'ın iksiri. Son adet."),
    "K02": ("K", "Umay... sana borçluyum."),
    "S03": ("S", "Can yenilendi. Elli bölü elli."),
    "K03": ("K", "Can... doldu!"),
    "S04": ("S", "Bilinmeyen varlık yaklaşıyor. Kaç."),
    "K04": ("K", "Ne o şey?!"),
    "S05": ("S", "Sağa dön."),
    "S06": ("S", "Eğil!"),
    "K05": ("K", "Neredeyse... yakalıyordu!"),
    "S07": ("S", "Kuzeye koş. Dereyi geç."),
    "S08": ("S", "Hata. Hata. Arayüz çöküyor."),
    "K06": ("K", "Göremiyorum! Ekran gitti!"),
    "S09": ("S", "Bağlantı... yeniden kuruluyor."),
    "S01": ("S", "Uyarı. Oyuncu siliniyor. Yüzde seksen yedi."),
    "S10": ("S", "Kızıl Diş savaşa katıldı."),
    "K07": ("K", "Kızıl Diş?! Beni... korudu mu?"),
    "S11": ("S", "Ehlileştirme fırsatı. Elini uzat."),
    "K08": ("K", "Sakin... sana zarar vermeyeceğim."),
    "S12": ("S", "Ehlileştirme başarısız. İlerleme: bir bölü üç."),
    "K09": ("K", "Peki... bir dahaki sefere."),
    "S13": ("S", "Hayatta kalma görevi tamamlandı. Yirmi dört saat."),
    "S14": ("S", "Kızıl Ay sona erdi. Yeni görev: Şehre dön."),
    "K10": ("K", "Bitti... gerçekten bitti."),
    "K11": ("K", "Şehre dönme zamanı."),
}
ALIAS = {}
RECAP = {}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", f"kayra{BOLUM - 1}", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B5_{ALIAS.get(i, i)}.mp3")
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

    # 0) soğuk açılış: Avcı'nın eli Kayra'nın yüzünde, OYUNCU SİLİNİYOR %87 + "... önce" kartı
    # (siyah kart yok: soğuk açılış beyaz geri sarma flaşıyla doğrudan kancaya geçer)
    mark("cold"); wait(2.0); mark("once"); mark("hook")
    # 1) kanca: B4'ün son karesi; Avcı bir anda yaklaşır -> son iksir
    say("K01", 0.15); say("S02", 0.2); say("K02", 0.2)
    mark("drink"); wait(0.7); say("S03", 0.0); say("K03", 0.3)
    # 2) Avcı ışınlanır, sistem kaç der
    mark("warn"); wait(0.3); say("S04", 0.0); say("K04", 0.2); wait(0.3)
    # 3) kovalamaca: yağmur başlar, kamera arkadan
    mark("chase"); wait(1.4); say("S05", 0.0); wait(1.2); mark("duck"); say("S06", 0.0); wait(0.9); say("K05", 0.2)
    wait(0.4); say("S07", 0.0); mark("jump"); wait(2.0)
    # 4) Avcı önünü keser: arayüz çöker, kör kalır, silinme
    mark("catch"); wait(0.8); say("S08", 0.0); say("K06", 0.2); say("S09", 0.4)
    mark("erase"); wait(0.2); say("S01", 0.0); wait(0.4)
    # 5) Kızıl Diş fırlar, Avcı dağılır
    mark("wolf"); wait(1.2); say("S10", 0.0); say("K07", 0.3)
    # 6) ehlileştirme denemesi
    mark("tame"); wait(0.5); say("S11", 0.0); say("K08", 0.4); wait(1.2); mark("leave"); say("S12", 0.6); say("K09", 0.4)
    # 7) zaman atlaması: Kızıl Ay biter
    mark("skip"); wait(2.6); say("S13", 0.0); say("S14", 0.4); say("K10", 0.5)
    # 8) şehre dönüş
    mark("city"); wait(0.6); say("K11", 0.0); wait(1.6)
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
