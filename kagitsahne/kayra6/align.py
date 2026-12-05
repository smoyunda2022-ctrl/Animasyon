"""Word-level timing for each voice line.
Turkish: syllables = vowels, so each word's length in syllables is known exactly.
The audio is split into voiced blocks at real pauses; a small dynamic program assigns
consecutive words to blocks so that speaking rate stays even and block breaks fall on
punctuation. Inside a block, words share the time in proportion to their syllables."""
import subprocess, math, re, json, os
import numpy as np

VOW = set("aeıioöuüAEIİOÖUÜ")
from timeline import LINES
SPOKEN = {k: v[1] for k, v in LINES.items()}
# lines whose take starts with a non-word sound (gasp, sigh, breath)
LEAD = set()
# word timings verified by hand on the profile (profil.py): fricative onsets, voiced blocks
MANUAL = {
    # B6 elle doğrulama (sürtünme/sesli profiline göre)
    "S03": [("Varlık", 0.98, 1.36), ("kayıtlı", 1.60, 1.92), ("değil.", 1.94, 2.32)],
    "S01": [("Kayıt", 0.11, 0.40), ("bulundu.", 0.42, 0.80), ("Oyuncu:", 1.41, 1.90), ("Kayra.", 2.26, 2.70),
            ("Durum:", 3.12, 3.55), ("Silindi.", 3.68, 4.25)],
    "G01": [("Afiyet", 1.30, 1.74), ("olsun,", 1.74, 2.14), ("delikanlı.", 2.27, 2.89)],
    "G02": [("Yine", 0.07, 0.36), ("mi", 0.36, 0.44), ("sen?", 0.44, 0.80), ("Odan", 1.30, 1.62),
            ("hazır,", 1.62, 2.02), ("her", 2.14, 2.30), ("zamanki", 2.30, 2.75), ("gibi.", 2.75, 3.10)],
 # "K03": [("Her",0.22,0.50),("şey...",0.50,0.97)],   # elle doğrulanmış kelime zamanları (sn, satır başına göre)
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
    from timeline import voice_path, RECAP, BOLUM
    os.makedirs("render", exist_ok=True)
    res = build_all(voice_path)
    onceki = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", f"kayra{BOLUM - 1}", "render", "words.json")
    if RECAP and os.path.exists(onceki):
        eski = json.load(open(onceki))
        for r, kayit in RECAP.items():   # "B4_K05" -> "K05"
            res[r] = eski[kayit.split("_", 1)[1]]
    json.dump(res, open("render/words.json", "w"), ensure_ascii=False, indent=0)
    for i, ws in res.items():
        print(i, " ".join(f"{w}@{t0:.2f}" for w, t0, t1 in ws))
