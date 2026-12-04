"""Episode 1 timeline: built from the real voice durations (estimates for missing files)."""
import os, subprocess, json

LINES = {
    "S01": ("S", "Oyuncu Kayra... hayatını kaybetti."),
    "K01": ("K", "Ha... ha... Neredeyim ben?"),
    "S02": ("S", "Bilinç aktarımı tamamlandı."),
    "S03": ("S", "Eldoria'ya hoş geldiniz, oyuncu Kayra."),
    "K02": ("K", "Eldoria...? Bu... oyunun adı."),
    "S04": ("S", "Otomatik dil entegrasyonu sağlandı. Fiziksel beden senkronizasyonu: %100"),
    "S05": ("S", "Seviye: 1 · Sınıf: tanımsız · Envanter: boş"),
    "K03": ("K", "Bir mi? Benim karakterim seksen yedinci seviyeydi..."),
    "S06": ("S", "Yeniden doğma noktası aranıyor... aranıyor..."),
    "K04": ("K", "Bulunamadı ne demek?"),
    "S07": ("S", "UYARI"),
    "K05": ("K", "Kalıcı mı...?"),
    "K06": ("K", "On iki saat önce, her şey sıradandı."),
    "K07": ("K", "Okul, otobüs, eve dönüş. Kimsenin beni pek fark etmediği bir gün daha."),
    "K08": ("K", "Ama orada... başkaydım."),
    "K09": ("K", "Seviye seksen yedi. Sunucunun en iyi on oyuncusundan biri."),
    "K10": ("K", "Dört yıl. Binlerce saat. Gece gündüz."),
    "K11": ("K", "Saat üçü geçmişti. \"Bir zindan daha\" dedim."),
    "K12": ("K", "Sadece... bir tane daha..."),
    "S08": ("S", "Senkronizasyon başlatılıyor."),
    "N01": ("N", "Şuna bak, bir çaylak daha. Yolu kapatma, Seviye Bir!"),
    "K13": ("K", "Gül bakalım..."),
    "K14": ("K", "Eldoria. Bu oyunu dört yıldır oynuyorum."),
    "K15": ("K", "Her köşesini, her görevi, her canavarın nerede doğduğunu biliyorum."),
    "K16": ("K", "Kasabanın çıkışında, sol yolda bir sandık var. İçinde başlangıç kılıcı."),
    "K17": ("K", "Sıfırdan başlıyorsam bile... kimse bu dünyayı benden iyi tanımıyor."),
    "K18": ("K", "İşte burası... Sandık nerede?"),
    "K19": ("K", "Bu bir... mezar taşı."),
    "K20": ("K", "Üstünde... benim adım yazıyor."),
    "S09": ("S", "Yeni görev: 24 saat hayatta kal."),
    "S10": ("S", "Kalan süre: 23 saat 59 dakika"),
    "G01": ("G", "Ağabey...?"),
    "K21": ("K", "Ne...?"),
    "G02": ("G", "Sen... sen ölmüştün. Seni biz gömmüştük!"),
    "K22": ("K", "Benim... kız kardeşim yok."),
    "K23": ("K", "Bu... benim bildiğim oyun değil."),
    "S11": ("S", "Kimlik eşleşmesi... tamamlandı."),
}

def voice_path(i):
    p = f"voices/{i}.mp3"
    return p if os.path.exists(p) else None

_cache = {}
def dur(i):
    if i in _cache: return _cache[i]
    p = voice_path(i)
    if p:
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())
    else:
        d = len(LINES[i][1]) / 13.0 + 0.8
    _cache[i] = d
    return d

def build():
    t = 0.0
    cues, marks = {}, {}
    def say(i, gap=0.35):
        nonlocal t
        t += gap; cues[i] = (t, dur(i)); t += dur(i)
    def wait(x):
        nonlocal t
        t += x
    def mark(n):
        marks[n] = t
    mark("ff"); wait(1.3)
    mark("hook"); wait(0.5); mark("flash")
    say("S01", 0.15); wait(0.35); mark("hook_hit"); wait(0.8)
    mark("wake"); say("K01", 0.2); wait(0.5); mark("hud"); wait(0.7)
    mark("panel"); wait(0.45)
    say("S02", 0.0); say("S03"); say("K02"); say("S04"); say("S05"); say("K03")
    say("S06"); mark("red"); say("K04", 0.3); say("S07", 0.3); say("K05", 0.45)
    wait(0.9); mark("panel_close"); wait(0.35)
    mark("rewind"); wait(1.2); mark("card12"); wait(2.0)
    mark("bus"); say("K06", 0.35); say("K07", 0.4); wait(0.5)
    mark("room"); say("K08", 0.4); say("K09", 0.35); say("K10", 0.45); say("K11", 0.4); say("K12", 0.4)
    say("S08", 0.35); wait(0.9); mark("black2"); wait(0.6)
    mark("town2"); wait(0.5); say("N01"); say("K13", 0.25); say("K14", 0.5); say("K15"); say("K16"); say("K17"); wait(0.4)
    mark("run"); wait(1.6)
    mark("tomb"); say("K18", 0.1); say("K19", 0.45); say("K20", 0.35); wait(0.6)
    mark("dragon"); wait(2.0)
    mark("quest"); say("S09", 0.3); say("S10", 0.35); wait(1.0)
    mark("umay"); wait(1.6)
    say("G01", 0.0); say("K21", 0.4); say("G02", 0.4); say("K22", 0.7); say("K23", 0.4); wait(0.6)
    mark("idblack"); say("S11", 0.4); wait(1.0)
    mark("end"); wait(3.2)
    mark("total")
    return cues, marks

CUES, MARKS = build()
TOTAL = MARKS["total"]

# scene list: (name, start mark, end mark)
SCENES = [("ff", "ff", "hook"), ("hook", "hook", "wake"), ("wake", "wake", "panel"), ("system", "panel", "rewind"),
          ("rewind", "rewind", "bus"), ("bus", "bus", "room"), ("room", "room", "town2"),
          ("town2", "town2", "run"), ("run", "run", "tomb"), ("tomb", "tomb", "umay"), ("umay", "umay", "end"), ("end", "end", "total")]

if __name__ == "__main__":
    for k, v in sorted(MARKS.items(), key=lambda x: x[1]):
        print(f"{v:7.2f}  {k}")
    print("missing:", [i for i in LINES if not voice_path(i)])

# ---------------- voice activity (for caption / typing sync) ----------------
import numpy as _np
_act = {}
def activity(i):
    """returns (times, cumulative-active-fraction) over the voice clip, and pause list [(t0,t1)]"""
    if i in _act: return _act[i]
    p = voice_path(i)
    if not p:
        d = dur(i); _act[i] = (_np.array([0, d]), _np.array([0.0, 1.0]), []); return _act[i]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    x = _np.frombuffer(raw, _np.int16).astype(_np.float32) / 32768
    hop = 320  # 20 ms
    n = len(x) // hop
    e = _np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    e = _np.convolve(e, _np.ones(3) / 3, mode="same")
    thr = max(e.max() * 0.08, 0.004)
    a = (e > thr).astype(_np.float32)
    times = _np.arange(n + 1) * 0.02
    cum = _np.concatenate([[0], _np.cumsum(a)]); cum = cum / max(cum[-1], 1)
    # pauses: inactive runs >= 140 ms between active parts
    pauses = []; k = 0
    first = _np.argmax(a > 0); last = n - 1 - _np.argmax(a[::-1] > 0)
    k = first
    while k < last:
        if a[k] == 0:
            j = k
            while j < last and a[j] == 0: j += 1
            if (j - k) * 0.02 >= 0.14: pauses.append((k * 0.02, j * 0.02))
            k = j
        else: k += 1
    _act[i] = (times, cum, pauses, first * 0.02, (last + 1) * 0.02)
    return _act[i]

def spoken_progress(i, t):
    """fraction of the line already spoken at absolute time t (pauses hold)."""
    s, d = CUES[i]
    r = activity(i)
    return float(_np.interp(t - s, r[0], r[1]))

import re as _re
def chunks(i):
    """split caption into phrases at punctuation; time them on the real pauses in the audio.
    returns [(text, t_start_abs, t_end_abs)]"""
    s, d = CUES[i]
    text = LINES[i][1]
    parts = [p.strip() for p in _re.split(r"(?<=[\.\?\!,…])\s+", text) if p.strip()]
    # merge very short parts with the next one
    merged = []
    for p in parts:
        if merged and len(merged[-1]) < 6 and len(merged[-1]) + len(p) < 40:
            merged[-1] = merged[-1] + " " + p
        else: merged.append(p)
    parts = merged
    r = activity(i)
    if len(r) < 4 or len(parts) == 1:
        st = s + (r[3] if len(r) >= 4 else 0)
        return [(" ".join(parts), st - 0.05, s + d)]
    times, cum, pauses, a0, a1 = r
    tot = sum(len(p) for p in parts); acc = 0
    bounds = [a0]; used = set()
    for k, p in enumerate(parts[:-1]):
        acc += len(p)
        exp = float(_np.interp(acc / tot, cum, times))
        best = None
        for j, (p0, p1) in enumerate(pauses):
            m = (p0 + p1) / 2
            if j in used or m <= bounds[-1] + 0.25: continue
            if abs(m - exp) <= 0.9 and (best is None or abs(m - exp) < abs(best[1] - exp)):
                best = (j, m)
        if best: used.add(best[0]); bounds.append(best[1])
        else: bounds.append(max(exp, bounds[-1] + 0.3))
    bounds.append(d)
    return [(p, s + bounds[k] - 0.05, s + bounds[k + 1]) for k, p in enumerate(parts)]

def time_at_progress(i, p):
    s, d = CUES[i]; r = activity(i)
    return s + float(_np.interp(p, r[1], r[0]))
