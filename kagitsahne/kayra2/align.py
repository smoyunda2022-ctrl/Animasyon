"""Word-level timing for each voice line.
Turkish: syllables = vowels, so each word's length in syllables is known exactly.
The audio is split into voiced blocks at real pauses; a small dynamic program assigns
consecutive words to blocks so that speaking rate stays even and block breaks fall on
punctuation. Inside a block, words share the time in proportion to their syllables."""
import subprocess, math, re, json, os
import numpy as np

VOW = set("aeıioöuüAEIİOÖUÜ")
SPOKEN = {
    "S01": "Uyarı. Can kritik.",
    "S02": "Önceki bölümde...",
    "G01": "Ağabey... dinle beni. Gece şehir kapıları kapanır.",
    "G02": "Al bunları. İki kırmızı iksir... Sakın kaybetme.",
    "S03": "Kırmızı İksir, iki adet... envantere eklendi.",
    "S04": "Görev bölgesi: Kara Orman. Bölgeden ayrılırsan görev başarısız sayılır.",
    "K01": "Umay, bekle! Sen kimsin...?",
    "K02": "Kara Orman... Oyunda burası kurt bölgesiydi.",
    "K03": "Kurtlar tek gelmez. Sırtını ağaca ver, Kayra.",
    "K04": "Tamam... sadece bir kurt. Seksen yedinci seviyedeyken bunları tek vuruşta...",
    "K05": "Üç mü?! Sadece üç hasar mı?",
    "K06": "Ah! Acıyor... Oyunda acı yoktu!",
    "K07": "İksir... Umay'ın iksiri!",
    "S05": "Can yenilendi.",
    "K08": "Saldırmadan önce geri çekiliyor... Şimdi!",
    "S06": "Kurt yenildi. Kırk tecrübe puanı.",
    "S07": "Seviye atladın. Seviye: iki.",
    "S08": "Eşya düştü: Paslı Kılıç.",
    "K09": "İşte şimdi... oyun başladı.",
    "S09": "Gece etkinliği başladı... Kızıl Ay.",
    "S10": "Canavarların gücü... üç katına çıktı.",
    "K10": "Bu ses...",
    "K11": "Bir değil... onlarca.",
}
# lines whose take starts with a non-word sound (gasp, laugh, sigh, yawn, scoff, panting)
LEAD = set()
# word timings verified by hand in the audio (laugh / panting overlap the first words)
MANUAL = {
 "S03": [("Kırmızı",0.12,0.58),("İksir,",0.58,1.22),("iki",1.30,1.74),("adet...",1.74,2.22),("envantere",2.40,3.18),("eklendi.",3.18,3.58)],
 "G01": [("Ağabey...",0.50,1.15),("dinle",1.24,1.66),("beni.",2.04,2.56),("Gece",3.08,3.30),("şehir",3.32,3.58),("kapıları",3.60,4.04),("kapanır.",4.06,4.62)],
 "G02": [("Al",0.16,0.32),("bunları.",0.32,0.78),("İki",1.22,1.44),("kırmızı",1.44,1.88),("iksir...",1.88,2.40),("Sakın",2.72,3.08),("kaybetme.",3.08,3.78)],
 "K02": [("Kara",0.24,0.60),("Orman...",0.60,1.08),("Oyunda",1.22,1.96),("burası",1.96,2.55),("kurt",2.56,2.85),("bölgesiydi.",2.86,3.54)],
 "K03": [("Kurtlar",0.12,0.60),("tek",0.60,0.86),("gelmez.",0.86,1.44),("Sırtını",1.76,2.30),("ağaca",2.30,2.72),("ver,",2.72,2.94),("Kayra.",2.94,3.56)],
 "K04": [("Tamam...",0.10,0.40),("sadece",0.90,1.44),("bir",1.44,1.64),("kurt.",1.64,2.06),("Seksen",2.52,2.82),("yedinci",2.82,3.32),("seviyedeyken",3.32,3.88),("bunları",3.90,4.56),("tek",4.58,4.70),("vuruşta...",4.70,5.38)],
 "K09": [("İşte",1.10,1.37),("şimdi...",1.37,2.00),("oyun",2.63,2.99),("başladı.",2.99,3.52)],
 "K06": [("Ah!",0.12,0.66),("Acıyor...",1.45,2.45),("Oyunda",2.76,3.30),("acı",3.30,3.70),("yoktu!",3.72,4.12)],
}
# first-word starts measured on the fricative onset in the audio
FIRST = {}

def syl(w):
    return max(1, sum(c in VOW for c in w))

def load16(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def blocks(x, min_pause=0.12):
    hop = 160  # 10 ms
    n = len(x) // hop
    e = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(e)
    db = np.convolve(db, np.ones(3) / 3, mode="same")
    thr = max(db.max() - 32, np.percentile(db, 20) + 8)
    act = db > thr
    segs, k = [], 0
    while k < n:
        if act[k]:
            j = k
            while j < n and act[j]: j += 1
            segs.append([k * 0.01, j * 0.01]); k = j
        else: k += 1
    # merge across short gaps
    out = []
    for s in segs:
        if out and s[0] - out[-1][1] < min_pause: out[-1][1] = s[1]
        else: out.append(s)
    return [s for s in out if s[1] - s[0] >= 0.06]

def align_words(i, path):
    if i in MANUAL: return [list(w) for w in MANUAL[i]]
    res = _align_words(i, path)
    if i in FIRST and res and res[0]:
        res[0] = (res[0][0], FIRST[i], max(res[0][2], FIRST[i] + 0.1))
    return res

def _align_words(i, path):
    text = SPOKEN[i]
    words = text.split()
    sy = [syl(re.sub(r"[^\wçğıöşüÇĞİÖŞÜ]", "", w) or "a") for w in words]
    punct = [bool(re.search(r"[\.\,\?\!…:]$", w)) for w in words]
    x = load16(path)
    B = blocks(x)
    n, m = len(words), len(B)
    lead = i in LEAD
    total_s = sum(sy)

    def solve(skip):
        Bs = B[skip:]
        mm = len(Bs)
        if mm == 0: return None
        vd = sum(b[1] - b[0] for b in Bs)
        rate = total_s / vd
        INF = 1e9
        f = [[INF] * (n + 1) for _ in range(mm + 1)]
        bk = [[None] * (n + 1) for _ in range(mm + 1)]
        f[0][0] = 0
        cs = np.concatenate([[0], np.cumsum(sy)])
        for a in range(1, mm + 1):
            d = Bs[a - 1][1] - Bs[a - 1][0]
            for j in range(0, n + 1):
                for k in range(0, j + 1):
                    if f[a - 1][k] >= INF: continue
                    if k == j:  # empty block (breath / noise)
                        c = 0.4 + 3.0 * d
                    else:
                        r = (cs[j] - cs[k]) / max(d, 0.05)
                        c = (math.log(r / rate)) ** 2 * 3.0 + (8.0 if r > 10.5 else 0.0)
                        if j < n: c += -0.35 if punct[j - 1] else 0.45  # break should follow punctuation
                    if f[a - 1][k] + c < f[a][j]:
                        f[a][j] = f[a - 1][k] + c; bk[a][j] = k
        if f[mm][n] >= INF: return None
        cost = f[mm][n] + (0.0 if skip == 0 else (0.2 if lead else 3.0) * skip)
        assign, j = [], n
        for a in range(mm, 0, -1):
            k = bk[a][j]; assign.append((k, j)); j = k
        assign.reverse()
        return cost, Bs, assign

    best = None
    for skip in range(0, min(3, m)):
        r = solve(skip)
        if r and (best is None or r[0] < best[0]): best = r
    cost, Bs, assign = best
    times = [None] * n
    for (k, j), b in zip(assign, Bs):
        if j == k: continue
        tot = sum(sy[k:j]); acc = 0
        for w in range(k, j):
            t0 = b[0] + (b[1] - b[0]) * acc / tot
            acc += sy[w]
            t1 = b[0] + (b[1] - b[0]) * acc / tot
            times[w] = (words[w], round(t0, 3), round(t1, 3))
    return times

def build_all(voice_path):
    res = {}
    for i in SPOKEN:
        p = voice_path(i)
        if p: res[i] = align_words(i, p)
    return res

if __name__ == "__main__":
    from timeline import voice_path
    res = build_all(voice_path)
    json.dump(res, open("render/words.json", "w"), ensure_ascii=False, indent=0)
    for i, ws in res.items():
        print(i, " ".join(f"{w}@{t0:.2f}" for w, t0, t1 in ws))
