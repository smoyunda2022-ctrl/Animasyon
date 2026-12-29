"""Robot Gelin B20: replikleri kırp, filtrele, hızlandır -> voices_p/*.wav + bosluk.json + hiza.json
Altyazı/dudak senkronu: her replik ham (mp3) zamanda elle belirlenen konuşma gruplarına ayrılır (nefes, tıkırtı ve
[short pause] boşlukları grup dışında kalır); grup içindeki kelime sınırları hece çekirdeği (enerji tepeleri) ile bulunur."""
import json, os, subprocess, sys, wave
import numpy as np
from scipy import signal
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S

VP = os.path.join(HERE, "voices_p")
SIRA = ["N105", "L88", "N106", "L89", "N107", "L90", "N108"]
TEMPO = {k: 1.2 for k in SIRA}
TEMPO["N106"] = 1.0
TEMPO["N108"] = 1.0
AF_INSAN = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70"
AF_LINA = ("highpass=f=140,flanger=delay=2:depth=1.5:regen=25:speed=0.6:width=60,"
           "aecho=0.8:0.4:9|17:0.22|0.12,acompressor=threshold=-22dB:ratio=3:attack=3:release=60,"
           "equalizer=f=3200:t=q:w=1.2:g=4")
MAXB = {k: 0.14 for k in SIRA}
TRIM0 = {}
GAP_MIN = 0.28

METIN = {"N105": "Bugün seni insanlık testine sokacağım! Bakalım içinde zerre kadar insanlık var mı?",
         "L88": "Memnuniyetle. Önce sizin test sonuçlarınızı incelemem gerekiyor.",
         "N106": "Benim neyimi inceleyeceksin kızım?!",
         "L89": "Üç gündür bana küs olduğunuz hâlde benim yaptığım yemeği yiyorsunuz. Bu davranışın adı nedir?",
         "N107": "Oğlum aç kalmasın diye yiyorum! Sen şimdi bana insanlık mı öğreteceksin?!",
         "L90": "Hayır. Ama oğlunuz az önce yemeği köpeğe verdi. Sizi de test ediyor olabilir.",
         "N108": "Bir dakika... Sen bu testi bana mı yapıyorsun?!"}
GRUP = {"N105": [(0.38, 1.86, 5), (1.92, 2.52, 1), (2.90, 5.30, 6)],
        "L88": [(0.15, 1.10, 1), (1.61, 4.60, 6)],
        "N106": [(0.14, 2.00, 4)],
        "L89": [(0.09, 3.66, 10), (4.20, 5.55, 4)],
        "N107": [(0.05, 1.78, 5), (2.15, 3.24, 4), (3.30, 4.12, 2)],
        "L90": [(0.28, 0.80, 1), (1.04, 3.84, 7), (4.25, 5.90, 5)],
        "N108": [(0.16, 0.84, 2), (1.43, 2.56, 4), (2.63, 3.12, 2)]}
MANUEL = {}
HM = {}


def yukle16(k):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(HERE, "voices", k + ".mp3"), "-ac", "1", "-ar", "16000", "/tmp/_s20.wav"], check=True)
    w = wave.open("/tmp/_s20.wav"); return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768


def aralik(x, sr, rel=0.06, t0=0.0):
    hop = sr // 50
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)])
    on = np.where(e > e.max() * rel)[0]
    on = on[on >= int(t0 * 50)]
    bos, prev = [], on[0]
    for i in on[1:]:
        if i - prev > 12:
            bos.append(((prev + 1) / 50, i / 50))
        prev = i
    return on[0] / 50, (on[-1] + 1) / 50, bos


def harita(k, r):
    """Ham ses saniyesi -> işlenmiş ses saniyesi (kırpma + tempo + kısaltılan duraklamalar)."""
    a0, tp, kesik = HM[k]
    p0 = (r - a0) / tp; p = p0
    for m0, m1 in kesik:                    # kesik aralıkları ORİJİNAL işlenmiş zamanda; her biri p0'a göre değerlendirilir
        if p0 >= m1:
            p -= (m1 - m0)
        elif p0 > m0:
            p -= (p0 - m0)
    return max(p, 0.0)


def hece(kel):
    return max(1, sum(ch in "aeıioöuüAEIİOÖUÜ" for ch in kel))


def cekirdekler(y, t0, t1, prom=0.06):
    sr = 16000
    b, a = signal.butter(3, [250, 2800], "bandpass", fs=sr); z = signal.filtfilt(b, a, y)
    h = int(sr * 0.005)
    e = np.array([np.sqrt((z[i:i + 2 * h] ** 2).mean()) for i in range(0, len(z) - 2 * h, h)])
    e = np.maximum(signal.savgol_filter(e, 13, 2), 0); e = e / e.max()
    i0, i1 = int(t0 / 0.005), int(t1 / 0.005)
    pk, _ = signal.find_peaks(e[i0:i1], prominence=prom, distance=int(0.07 / 0.005))
    return e, [i0 + p for p in pk]


def _ses_zamanina_gore(y, t0, t1, kel):
    """Yedek yöntem: grup içindeki konuşulan (sessiz olmayan) süreyi harf ağırlığıyla kelimelere böl, enerji çukuruna oturt."""
    e, _ = cekirdekler(y, t0, t1)
    i0, i1 = int(t0 / 0.005), int(t1 / 0.005)
    g = e[i0:i1]
    thr = 0.10 * g.max()
    cv = np.cumsum(g > thr).astype(float)
    if cv[-1] < 2:
        cv = np.arange(len(g), dtype=float)
    w = np.array([sum(1.25 if c in "aeıioöuüAEIİOÖUÜ" else 0.8 for c in k if c.isalpha()) for k in kel]); F = np.cumsum(w) / w.sum()
    sinir = [t0]
    for i in range(len(kel) - 1):
        j = int(np.searchsorted(cv, F[i] * cv[-1]))
        lo, hi = max(0, j - 16), min(len(g) - 1, j + 16)
        v = lo + int(np.argmin(g[lo:hi + 1]))
        if g[v] > g[min(j, len(g) - 1)] * 1.0:
            v = j
        sinir.append(max(t0 + v * 0.005, sinir[-1] + 0.07))
    sinir.append(t1)
    if min(sinir[i + 1] - sinir[i] for i in range(len(kel))) < 0.09:      # çukur arama bozduysa: saf orantılı bölme
        pay = [t0 + F[i] * (t1 - t0) for i in range(len(kel) - 1)]
        sinir = [t0] + pay + [t1]
    return [(sinir[i], sinir[i + 1]) for i in range(len(kel))]


def kelime_sinirlari(y, t0, t1, kel):
    """Grup içindeki kelimeler için ham saniye (başlangıç, bitiş) listesi."""
    n = len(kel)
    man = MANUEL.get((round(t0, 2), kel[0]))
    if man and len(man) == n - 1:
        sn = [t0] + list(man) + [t1]
        return [(sn[i], sn[i + 1]) for i in range(n)]
    if n == 1:
        return [(t0, t1)]
    e, pk = cekirdekler(y, t0, t1)
    hc = [hece(k) for k in kel]; top = sum(hc)
    if len(pk) >= n:
        kum = np.concatenate([[0], np.cumsum(hc)])
        cut = [0] + [int(round(kum[i] / top * len(pk))) for i in range(1, n)] + [len(pk)]
        for i in range(1, n):
            cut[i] = max(cut[i], cut[i - 1] + 1)
        for i in range(n - 1, 0, -1):
            cut[i] = min(cut[i], cut[i + 1] - 1)
        sinir = [t0]
        for i in range(1, n):
            a_, b_ = pk[cut[i] - 1], pk[cut[i]]
            v = a_ + int(np.argmin(e[a_:b_ + 1]))                  # iki kelime arasındaki en derin çukur
            lo, hi = max(int(t0 / 0.005), v - 24), min(int(t1 / 0.005) - 1, v + 24)
            v2 = lo + int(np.argmin(e[lo:hi + 1]))
            if e[v2] < e[v] * 0.8:
                v = v2
            sinir.append(max(v * 0.005, sinir[-1] + 0.05))
        sinir.append(t1)
        sure = [sinir[i + 1] - sinir[i] for i in range(n)]
        ok = all(sure[i] >= (0.06 if len(kel[i].strip("?!.,:")) <= 2 else 0.1) for i in range(n))
        if ok:
            return [(sinir[i], sinir[i + 1]) for i in range(n)]
    return _ses_zamanina_gore(y, t0, t1, kel)


def hiza_json(k, y16, bilgi_harita):
    kel = METIN[k].split(); i = 0; words, chars = [], []
    for (g0, g1, n) in GRUP[k]:
        aralik_ = kelime_sinirlari(y16, g0, g1, kel[i:i + n])
        for (r0, r1), w in zip(aralik_, kel[i:i + n]):
            s, e_ = bilgi_harita(k, r0), bilgi_harita(k, r1)
            ag = [(1.25 if c in "aeıioöuüAEIİOÖUÜ" else 0.8) if c.isalpha() else 0.0 for c in w]; tp = sum(ag) or 1.0
            t = s
            for c, a_ in zip(w, ag):
                d = (e_ - s) * a_ / tp; chars.append({"text": c, "start": round(t, 3), "end": round(t + d, 3)}); t += d
            words.append({"text": w, "start": round(s, 3), "end": round(e_, 3)})
            if i + n < len(kel) or w is not kel[i + n - 1]:
                pass
            chars.append({"text": " ", "start": round(e_, 3), "end": round(e_, 3)}); words.append({"text": " ", "start": round(e_, 3), "end": round(e_, 3)})
        i += n
    assert i == len(kel), (k, i, len(kel))
    return {"characters": chars[:-1], "words": words[:-1]}


if __name__ == "__main__":
    os.makedirs(VP, exist_ok=True)
    bilgi = {}
    for k in SIRA:
        src = os.path.join(HERE, "voices", k + ".mp3")
        x = S.load(src)
        a, b, bos = aralik(x, S.SR, 0.06, TRIM0.get(k, 0.0))
        G = GRUP[k]                                   # duraklamalar yalnızca gruplar ARASINDA kısaltılır; konuşma asla kesilmez
        a = min(a, max(G[0][0] - 0.03, 0.0)); b = G[-1][1] + 0.05
        bos = [(G[j][1] + 0.05, G[j + 1][0] - 0.05) for j in range(len(G) - 1) if G[j + 1][0] - G[j][1] > GAP_MIN]
        a0, b0 = max(0, a - 0.04), b + 0.08
        tp = TEMPO[k]
        af = AF_LINA if k[0] == "L" else AF_INSAN
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={tp},{af}", "-ac", "1", "-ar", str(S.SR), os.path.join(VP, k + ".wav")], check=True)
        bos = [((p0 - a0) / tp, (p1 - a0) / tp) for p0, p1 in bos]
        y = S.load(os.path.join(VP, k + ".wav"))
        mb = MAXB.get(k, 0.14)
        parca, yeni, kayma, son, kesik = [], [], 0.0, 0, []
        for p0, p1 in bos:
            if p1 - p0 > mb:
                m0, m1 = p0 + mb / 2, p1 - mb / 2
                parca.append(y[son:int(m0 * S.SR)]); son = int(m1 * S.SR); kesik.append((m0, m1))
                yeni.append((p0 - kayma, p0 - kayma + mb)); kayma += m1 - m0
            else:
                yeni.append((p0 - kayma, p1 - kayma))
        parca.append(y[son:]); y = np.concatenate(parca)
        HM[k] = (a0, tp, kesik)
        w = wave.open(os.path.join(VP, k + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
        bilgi[k] = yeni
        print(k, round(len(y) / S.SR, 2), "kesik", [tuple(round(v, 2) for v in p) for p in kesik])
    json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))
    for k in SIRA:
        d = hiza_json(k, yukle16(k), harita)
        json.dump(d, open(os.path.join(VP, k + ".hiza.json"), "w"), ensure_ascii=False)
        print(k, [(w["text"], w["start"], w["end"]) for w in d["words"] if w["text"].strip()])
