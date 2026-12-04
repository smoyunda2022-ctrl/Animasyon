"""Bölüm 3 zaman çizelgesi ("Kızıl Diş"): gerçek ses sürelerinden kurulur.

Akış: kanca (yeni grafik) -> önceki bölümde (eski grafik, Bölüm 2 sesleri) ->
seçim (eski grafik donar, Sistem sorar) -> yükseltme geçişi -> yeni grafik.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))

LINES = {
    "S01": ("S", "Uyarı. Düşman sayısı: on iki."),
    "S02": ("S", "Tebrikler. Bir kereye mahsus seçim hakkı kazandınız."),
    "S03": ("S", "Gerçeklik seviyesi yükseltilsin mi?"),
    "K01": ("K", "Yükseltmek mi...? Bu ne demek?"),
    "S04": ("S", "Uyarı. Yükseltme geri alınamaz."),
    "K02": ("K", "...Evet."),
    "S05": ("S", "Gerçeklik seviyesi: yüksek. Dünya yeniden yükleniyor."),
    "K03": ("K", "Her şey... daha gerçek."),
    "K04": ("K", "Kan kokusu... Bu benim kokum."),
    "K05": ("K", "Kurtlar kokuyla avlanır. Kokumu kaybettirmem lazım."),
    "K06": ("K", "Su! Ormanın doğusunda bir dere vardı!"),
    "K07": ("K", "Az kaldı... az kaldı!"),
    "K08": ("K", "Çekil önümden!"),
    "S06": ("S", "Kritik vuruş. On bir hasar."),
    "K09": ("K", "Paslı ama... iş görüyor."),
    "K10": ("K", "Dere!"),
    "S07": ("S", "Koku izi silindi."),
    "S08": ("S", "Sürü lideri: Kızıl Diş. Seviye dokuz."),
    "K11": ("K", "Dokuz mu...? Oyunda burada böyle bir kurt yoktu."),
    "K12": ("K", "Kıpırdama Kayra... nefes bile alma."),
    "S09": ("S", "Eşya bulundu: Umay'ın kolyesi."),
    "S10": ("S", "Sahibi: Kayra."),
    "K13": ("K", "Benim mi...? Bunu ilk kez görüyorum."),
    "K14": ("K", "Gidiyorlar..."),
    "K15": ("K", "Hayır... Bana bakıyor."),
    "S11": ("S", "Kızıl Ay'ın bitmesine: üç saat."),
}
# "Düşman sayısı" uyarısı kancada ve ormanda duyulur: tek kayıt.
ALIAS = {"S01b": "S01"}
# Önceki bölümde: Bölüm 2'nin kendi kayıtları, normal hızda.
RECAP = {"R_S02": "B2_S02", "R_S09": "B2_S09", "R_K11": "B2_K11"}


def voice_path(i):
    if i in RECAP:
        p = os.path.join(HERE, "..", "kayra2", "voices", RECAP[i] + ".mp3")
    else:
        p = os.path.join(HERE, "voices", f"B3_{ALIAS.get(i, i)}.mp3")
    return p if os.path.exists(p) else None


_cache = {}


def dur(i):
    if i not in _cache:
        _cache[i] = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voice_path(i)]).decode())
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

    # 1) kanca: Kızıl Ay, gözler, kurt atılır (yeni grafik)
    mark("hook"); wait(0.15); say("S01", 0.0); wait(0.2); mark("hook_lunge"); wait(0.7)
    # 2) önceki bölümde (eski grafik)
    mark("recap"); say("R_S02", 0.2); wait(0.3)
    mark("recap_moon"); say("R_S09", 0.1); wait(0.3)
    mark("recap_pack"); say("R_K11", 0.1); wait(0.5)
    # 3) seçim: eski grafik donar, panel açılır
    mark("choice"); wait(0.5); say("S02", 0.0); wait(0.3)
    mark("choice_q"); say("S03", 0.0); wait(0.4)
    say("K01", 0.0); wait(0.3)
    say("S04", 0.0); wait(0.5)
    mark("choice_yes"); say("K02", 0.0); wait(0.3)
    mark("upgrade"); say("S05", 0.1); wait(2.6)
    # 4) yeni dünya
    mark("forest"); wait(0.8); say("K03", 0.0); wait(0.5)
    mark("scent"); say("K04", 0.0); wait(0.4)
    mark("pack"); wait(1.0); say("S01b", 0.0); wait(0.5)
    mark("think"); say("K05", 0.0); wait(0.3)
    say("K06", 0.1); wait(0.2)
    mark("run"); wait(0.6); say("K07", 0.0); wait(0.4)
    # 5) dövüş + dere
    mark("lunge"); wait(0.6); say("K08", 0.0)
    mark("slash"); wait(0.5); say("S06", 0.0); wait(0.3)
    say("K09", 0.0); wait(0.3)
    mark("jump"); say("K10", 0.0); wait(1.4)
    mark("water"); wait(0.4); say("S07", 0.0); wait(0.6)
    # 6) Kızıl Diş
    mark("alpha"); wait(1.2); say("S08", 0.0); wait(0.4)
    say("K11", 0.0); wait(0.3)
    mark("hide"); say("K12", 0.0); wait(0.6)
    # 7) kolye
    mark("pendant"); wait(0.8); say("S09", 0.0); wait(0.3)
    say("S10", 0.0); wait(0.4)
    say("K13", 0.0); wait(0.6)
    # 8) final
    mark("leave"); wait(1.6); say("K14", 0.0); wait(0.8)
    mark("look"); wait(0.8); say("K15", 0.0); wait(0.5)
    mark("clock"); say("S11", 0.0); wait(0.6)
    mark("end"); wait(3.4)
    mark("total")
    return cues, marks


CUES, MARKS = build()
TOTAL = MARKS["total"]

SCENES = [("hook", "hook", "recap"), ("recap", "recap", "choice"), ("choice", "choice", "upgrade"),
          ("upgrade", "upgrade", "forest"), ("forest", "forest", "run"), ("run", "run", "jump"),
          ("water", "jump", "alpha"), ("alpha", "alpha", "pendant"), ("pendant", "pendant", "leave"),
          ("final", "leave", "end"), ("end", "end", "total")]

if __name__ == "__main__":
    for k, v in sorted(MARKS.items(), key=lambda x: x[1]):
        print(f"{v:7.2f}  {k}")
    for k, (s, d) in sorted(CUES.items(), key=lambda x: x[1][0]):
        print(f"   {k:6} {s:6.2f}-{s + d:6.2f}")
    print(f"TOPLAM {TOTAL:.1f} sn")
