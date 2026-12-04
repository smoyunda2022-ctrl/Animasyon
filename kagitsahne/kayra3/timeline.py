"""Episode 2 timeline ("Kara Orman"): built from the real voice durations."""
import os, subprocess

LINES = {
    "S01": ("S", "Uyarı. Can kritik."),
    "S02": ("S", "Önceki bölümde..."),
    "G01": ("G", "Ağabey... dinle beni. Gece şehir kapıları kapanır."),
    "G02": ("G", "Al bunları. İki kırmızı iksir... Sakın kaybetme."),
    "S03": ("S", "Kırmızı İksir, iki adet... envantere eklendi."),
    "S04": ("S", "Görev bölgesi: Kara Orman. Bölgeden ayrılırsan görev başarısız sayılır."),
    "K01": ("K", "Umay, bekle! Sen kimsin...?"),
    "K02": ("K", "Kara Orman... Oyunda burası kurt bölgesiydi."),
    "K03": ("K", "Kurtlar tek gelmez. Sırtını ağaca ver, Kayra."),
    "K04": ("K", "Tamam... sadece bir kurt. Seksen yedinci seviyedeyken bunları tek vuruşta..."),
    "K05": ("K", "Üç mü?! Sadece üç hasar mı?"),
    "K06": ("K", "Ah! Acıyor... Oyunda acı yoktu!"),
    "K07": ("K", "İksir... Umay'ın iksiri!"),
    "S05": ("S", "Can yenilendi."),
    "K08": ("K", "Saldırmadan önce geri çekiliyor... Şimdi!"),
    "S06": ("S", "Kurt yenildi. Kırk tecrübe puanı."),
    "S07": ("S", "Seviye atladın. Seviye: iki."),
    "S08": ("S", "Eşya düştü: Paslı Kılıç."),
    "K09": ("K", "İşte şimdi... oyun başladı."),
    "S09": ("S", "Gece etkinliği başladı... Kızıl Ay."),
    "S10": ("S", "Canavarların gücü... üç katına çıktı."),
    "K10": ("K", "Bu ses..."),
    "K11": ("K", "Bir değil... onlarca."),
}
# the critical-HP warning is heard twice (hook + in the fight): same recording
ALIAS = {"S01b": "S01"}

def voice_path(i):
    i = ALIAS.get(i, i)
    p = f"voices/B2_{i}.mp3"
    return p if os.path.exists(p) else None

_cache = {}
def dur(i):
    if i in _cache: return _cache[i]
    p = voice_path(i)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())
    _cache[i] = d
    return d

RECAP = 2.0 + 7.05 + 0.3   # title card + four real-speed clips of episode 1

def build():
    t = 0.0
    cues, marks = {}, {}
    def say(i, gap=0.35):
        nonlocal t
        t += gap; cues[i] = (t, dur(i)); t += dur(i)
    def wait(x):
        nonlocal t
        t += x
    def mark(n): marks[n] = t
    # cold open: the critical moment of the fight
    mark("hook"); say("S01", 0.35); wait(0.35); mark("hook_hit"); wait(0.25)
    mark("recap"); say("S02", 0.3); wait(RECAP - 0.3 - dur("S02"))
    # back at the grave
    mark("grave"); wait(0.9)
    say("G01", 0.0); say("G02", 0.45)
    mark("potion"); say("S03", 0.3)
    mark("zone"); say("S04", 0.35); wait(0.3)
    mark("gone"); say("K01", 0.1); wait(1.6)
    mark("vanish"); wait(1.4)
    # into the forest
    mark("forest"); wait(1.2); say("K02", 0.0); wait(0.4)
    mark("eyes"); say("K03", 0.4); wait(1.2)
    mark("wolf_in"); wait(1.4); say("K04", 0.0); wait(0.2)
    mark("hit1"); wait(1.0); say("K05", 0.0); wait(0.3)
    mark("bite1"); wait(1.1); say("K06", 0.1); wait(0.3)
    mark("bite2"); wait(0.9); say("S01b", 0.0); wait(0.4)
    mark("drink"); say("K07", 0.0); wait(0.3); mark("gulp"); wait(0.8); say("S05", 0.0); wait(0.5)
    mark("read"); say("K08", 0.2)
    mark("strike"); wait(1.6)
    mark("win"); say("S06", 0.2); say("S07", 0.35); wait(0.6)
    mark("loot"); say("S08", 0.1); wait(1.0)
    mark("smirk"); say("K09", 0.0); wait(0.8)
    # the red moon
    mark("moon"); wait(1.0); say("S09", 0.0); say("S10", 0.35); wait(0.6)
    mark("howl"); wait(1.6); say("K10", 0.0); wait(1.4)
    mark("pack"); say("K11", 0.2); wait(1.2)
    mark("end"); wait(3.4)
    mark("total")
    return cues, marks

CUES, MARKS = build()
TOTAL = MARKS["total"]

SCENES = [("hook", "hook", "recap"), ("recap", "recap", "grave"), ("grave", "grave", "forest"),
          ("forest", "forest", "hit1"), ("fight", "hit1", "drink"), ("heal", "drink", "win"),
          ("win", "win", "moon"), ("moon", "moon", "end"), ("end", "end", "total")]

if __name__ == "__main__":
    for k, v in sorted(MARKS.items(), key=lambda x: x[1]): print(f"{v:7.2f}  {k}")
    for k, (s, d) in sorted(CUES.items(), key=lambda x: x[1][0]): print(f"   {k} {s:6.2f}-{s + d:6.2f}")
