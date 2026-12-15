"""Yerel hizalama (ElevenLabs kredisi yokken): harf ve kelime zamanlarını sesin enerjisinden tahmin eder.
Çıktı ElevenLabs forced-alignment ile aynı biçimde: {"characters": [...], "words": [...]}."""
import re
import numpy as np

SESLI = set("aeıioöuüAEIİOÖUÜ")


def _konusma(x, sr, hop_s=0.01):
    hop = int(sr * hop_s)
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, max(1, len(x) - hop), hop)])
    esik = max(e.max() * 0.07, 1e-4)
    return e > esik, hop_s


def _sessizlikler(on, hop_s, en_az=0.07):
    """İç sessizlikler: (başlangıç, bitiş) sn."""
    idx = np.where(on)[0]
    if len(idx) == 0:
        return 0.0, 0.0, []
    a, b = idx[0], idx[-1] + 1
    bos, i = [], a
    while i < b:
        if not on[i]:
            j = i
            while j < b and not on[j]:
                j += 1
            if (j - i) * hop_s >= en_az:
                bos.append((i * hop_s, j * hop_s))
            i = j
        else:
            i += 1
    return a * hop_s, b * hop_s, bos


def hizala(x, sr, metin, bos_bilinen=None):
    on, hop_s = _konusma(x, sr)
    a, b, bos = _sessizlikler(on, hop_s)
    if bos_bilinen is not None:
        bos = [tuple(p) for p in bos_bilinen if p[1] - p[0] >= 0.06]
    kel = [(m.start(), m.end()) for m in re.finditer(r"\S+", metin)]
    # noktalama sonrası kelime sınırlarını en uzun sessizliklere eşle (sırayla)
    durak = [i for i, (s, e) in enumerate(kel[:-1]) if re.search(r"[.,!?…:;]$", metin[s:e])]
    bos_s = sorted(sorted(bos, key=lambda p: p[1] - p[0], reverse=True)[:len(durak)])
    # bölümler: her durak bir sessizliğe denk; aradaki kelimeler konuşma süresine harf ağırlığıyla yayılır
    sinir_kel = [0] + [i + 1 for i in durak[:len(bos_s)]] + [len(kel)]
    sinir_t = [a] + [p for q in bos_s for p in q] + [b]
    words, chars = [], []
    for g in range(len(sinir_kel) - 1):
        k0, k1 = sinir_kel[g], sinir_kel[g + 1]
        t0, t1 = sinir_t[2 * g], sinir_t[2 * g + 1]
        if k1 <= k0:
            continue
        agirlik = []
        for i in range(k0, k1):
            s, e = kel[i]
            agirlik.append([(1.25 if ch in SESLI else 0.8) if ch.isalpha() else 0.0 for ch in metin[s:e]])
        top = sum(sum(w) for w in agirlik) or 1.0
        t = t0
        for i, w in zip(range(k0, k1), agirlik):
            s, e = kel[i]
            ws = t
            for ch, wi in zip(metin[s:e], w):
                d = (t1 - t0) * wi / top
                chars.append({"text": ch, "start": round(t, 3), "end": round(t + d, 3)})
                t += d
            words.append({"text": metin[s:e], "start": round(ws, 3), "end": round(t, 3)})
            if i < k1 - 1:
                chars.append({"text": " ", "start": round(t, 3), "end": round(t, 3)})
                words.append({"text": " ", "start": round(t, 3), "end": round(t, 3)})
    return {"characters": chars, "words": words}
