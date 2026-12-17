"""Gerçek zorunlu hizalama (model indirmeden): metni espeak-ng ile Türkçe sentezle,
kelime sınırlarını bilerek; MFCC + DTW ile gerçek sese eşle.
hizala_dtw(x, sr, metin) -> [{"text","start","end"}, ...] (x'in başından itibaren sn)"""
import re, subprocess, tempfile, os
import numpy as np
import librosa

HOP = 0.01

def _sentez(kelime, sr):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        yol = f.name
    subprocess.run(["espeak-ng", "-v", "tr", "-s", "165", "-w", yol, kelime], check=True, capture_output=True)
    y, _ = librosa.load(yol, sr=sr)
    os.unlink(yol)
    y, _ = librosa.effects.trim(y, top_db=35)
    return y

def _ozellik(y, sr):
    hop = int(sr * HOP)
    m = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20, hop_length=hop, n_fft=int(sr * 0.025))[1:]
    m = (m - m.mean(1, keepdims=True)) / (m.std(1, keepdims=True) + 1e-6)
    return m

def hizala_dtw(x, sr, metin):
    kel = re.findall(r"\S+", metin)
    parca, sinir, t = [], [], 0.0
    for w in kel:
        temiz = re.sub(r"[^\wçğıöşüÇĞİÖŞÜâÂ']", "", w)
        y = _sentez(temiz or w, sr)
        parca.append(y)
        sinir.append((t, t + len(y) / sr))
        t += len(y) / sr
        bos = 0.28 if re.search(r"(\.\.\.|…)$", w) else 0.18 if re.search(r"[.,!?;:]$", w) else 0.04
        parca.append(np.zeros(int(bos * sr), np.float32)); t += bos
    syn = np.concatenate(parca)
    A, B = _ozellik(syn, sr), _ozellik(x.astype(np.float32), sr)
    D, wp = librosa.sequence.dtw(X=A, Y=B, metric="cosine")
    wp = wp[::-1]
    # sentez karesi -> gerçek kare (ilk eşleşme)
    harita = np.full(A.shape[1], -1)
    for i, j in wp:
        if harita[i] < 0:
            harita[i] = j
    for i in range(1, len(harita)):
        if harita[i] < 0:
            harita[i] = harita[i - 1]
    def cevir(ts):
        i = min(len(harita) - 1, max(0, int(round(ts / HOP))))
        return harita[i] * HOP
    out = []
    for w, (a, b) in zip(kel, sinir):
        out.append({"text": w, "start": round(cevir(a), 3), "end": round(cevir(b), 3)})
    for k in range(len(out) - 1):          # monotonluk
        out[k + 1]["start"] = max(out[k + 1]["start"], out[k]["start"])
        out[k]["end"] = max(out[k]["start"] + 0.05, min(out[k]["end"], out[k + 1]["start"] if out[k + 1]["start"] > out[k]["start"] else out[k]["end"]))
    return out
