"""Word-level timing for each voice line.
Turkish: syllables = vowels, so each word's length in syllables is known exactly.
The audio is split into voiced blocks at real pauses; a small dynamic program assigns
consecutive words to blocks so that speaking rate stays even and block breaks fall on
punctuation. Inside a block, words share the time in proportion to their syllables."""
import subprocess, math, re, json, os
import numpy as np

VOW = set("aeıioöuüAEIİOÖUÜ")
SPOKEN = {
    "S01": "Oyuncu Kayra... hayatını kaybetti.",
    "S02": "Bilinç aktarımı tamamlandı.",
    "S03": "Eldoria'ya hoş geldiniz, oyuncu Kayra.",
    "S04": "Otomatik dil entegrasyonu sağlandı. Fiziksel beden senkronizasyonu: yüzde yüz.",
    "S05": "Seviye: bir. Sınıf: tanımsız. Envanter: boş.",
    "S06": "Yeniden doğma noktası aranıyor... aranıyor... Bulunamadı.",
    "S07": "Uyarı. Bu dünyada... ölüm kalıcıdır.",
    "S08": "Senkronizasyon başlatılıyor.",
    "S09": "Yeni görev. Yirmi dört saat hayatta kal.",
    "S10": "Kalan süre: yirmi üç saat, elli dokuz dakika.",
    "K01": "Ha... ha... Neredeyim ben?",
    "K02": "Eldoria...? Bu... oyunun adı.",
    "K03": "Bir mi? Benim karakterim seksen yedinci seviyeydi...",
    "K04": "Bulunamadı ne demek?",
    "K05": "Kalıcı mı...?",
    "K06": "On iki saat önce, her şey sıradandı.",
    "K07": "Okul, otobüs, eve dönüş. Kimsenin beni pek fark etmediği bir gün daha.",
    "K08": "Ama orada... başkaydım.",
    "K09": "Seviye seksen yedi. Sunucunun en iyi on oyuncusundan biri.",
    "K10": "Dört yıl. Binlerce saat. Gece gündüz.",
    "K11": "Saat üçü geçmişti. \"Bir zindan daha\" dedim.",
    "K12": "Sadece... bir tane daha...",
    "N01": "Şuna bak, bir çaylak daha. Yolu kapatma, Seviye Bir!",
    "K13": "Gül bakalım...",
    "K14": "Eldoria. Bu oyunu dört yıldır oynuyorum.",
    "K15": "Her köşesini, her görevi, her canavarın nerede doğduğunu biliyorum.",
    "K16": "Kasabanın çıkışında, sol yolda bir sandık var. İçinde başlangıç kılıcı.",
    "K17": "Sıfırdan başlıyorsam bile... kimse bu dünyayı benden iyi tanımıyor.",
    "K18": "İşte burası... Sandık nerede?",
    "K19": "Bu bir... mezar taşı.",
    "K20": "Üstünde... benim adım yazıyor.",
    "G01": "Ağabey...?",
    "K21": "Ne...?",
    "G02": "Sen... sen ölmüştün. Seni biz gömmüştük!",
    "K22": "Benim... kız kardeşim yok.",
    "K23": "Bu... benim bildiğim oyun değil.",
    "S11": "Kimlik eşleşmesi... tamamlandı.",
}
# lines whose take starts with a non-word sound (gasp, laugh, sigh, yawn, scoff, panting)
LEAD = {"K01", "K03", "K06", "K11", "K13", "N01", "K18", "G02", "G01"}
# word timings verified by hand in the audio (laugh / panting overlap the first words)
MANUAL = {
    "N01": [("Şuna", 1.04, 1.40), ("bak,", 1.42, 1.62), ("bir", 1.81, 2.05), ("çaylak", 2.05, 2.53), ("daha.", 2.53, 3.01),
            ("Yolu", 3.41, 3.75), ("kapatma,", 3.75, 4.25), ("Seviye", 4.25, 4.75), ("Bir!", 4.75, 4.92)],
    "K01": [("Ha...", 0.54, 1.60), ("ha...", 1.70, 2.95), ("Neredeyim", 3.43, 4.15), ("ben?", 4.18, 4.58)],
    # nervous laugh 0.06-0.60, "Bir mi?" right after it, "Benim..." after the pause (s of "seksen" at 2.38)
    "K03": [("Bir", 0.62, 0.90), ("mi?", 0.92, 1.20), ("Benim", 1.68, 2.02), ("karakterim", 2.04, 2.34),
            ("seksen", 2.38, 2.84), ("yedinci", 2.86, 3.40), ("seviyeydi...", 3.42, 4.16)],
}
# first-word starts measured on the fricative onset in the audio
FIRST = {"S05": 0.33, "K17": 0.32}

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
