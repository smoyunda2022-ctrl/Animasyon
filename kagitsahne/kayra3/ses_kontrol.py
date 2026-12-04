"""Bölüm 3 ses kontrolü (CLAUDE.md adım 2): sayı, kopya, içerik.

İçerik, konuşma tanıma olmadan sesin profiliyle doğrulanır:
  - hece çekirdekleri (ünlü) sayısı  ~ metindeki ünlü sayısı
  - sürtünmeli (s, ş, z, ç, f, c) bölüm sayısı ~ metindeki sürtünmeli harf grupları
Her kayıt tüm metinlerle karşılaştırılır; en iyi eşleşme kendi metni değilse işaretlenir.
python3 ses_kontrol.py
"""
import hashlib
import json
import os
import re
import subprocess

import numpy as np
from scipy.signal import butter, find_peaks, lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
VOW = set("aeıioöuüAEIİOÖUÜ")
FRIC = set("sşzçfcSŞZÇFC")
SR = 32000

METIN = {
    "S01": "Uyarı. Düşman sayısı: on iki.",
    "S02": "Tebrikler. Bir kereye mahsus seçim hakkı kazandınız.",
    "S03": "Gerçeklik seviyesi yükseltilsin mi?",
    "S04": "Uyarı. Yükseltme geri alınamaz.",
    "S05": "Gerçeklik seviyesi: yüksek. Dünya yeniden yükleniyor.",
    "S06": "Kritik vuruş. On bir hasar.",
    "S07": "Koku izi silindi.",
    "S08": "Sürü lideri: Kızıl Diş. Seviye dokuz.",
    "S09": "Eşya bulundu: Umay'ın kolyesi.",
    "S10": "Sahibi: Kayra.",
    "S11": "Kızıl Ay'ın bitmesine: üç saat.",
    "K01": "Yükseltmek mi...? Bu ne demek?",
    "K02": "...Evet.",
    "K03": "Her şey... daha gerçek.",
    "K04": "Kan kokusu... Bu benim kokum.",
    "K05": "Kurtlar kokuyla avlanır. Kokumu kaybettirmem lazım.",
    "K06": "Su! Ormanın doğusunda bir dere vardı!",
    "K07": "Az kaldı... az kaldı!",
    "K08": "Çekil önümden!",
    "K09": "Paslı ama... iş görüyor.",
    "K10": "Dere!",
    "K11": "Dokuz mu...? Oyunda burada böyle bir kurt yoktu.",
    "K12": "Kıpırdama Kayra... nefes bile alma.",
    "K13": "Benim mi...? Bunu ilk kez görüyorum.",
    "K14": "Gidiyorlar...",
    "K15": "Hayır... Bana bakıyor.",
}


def yukle(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def heceler(x):
    b, a = butter(2, [300 / (SR / 2), 2500 / (SR / 2)], "band")
    y = lfilter(b, a, x)
    h = SR // 100
    n = len(y) // h
    e = np.sqrt((y[:n * h].reshape(n, h) ** 2).mean(1))
    e = np.convolve(e, np.ones(5) / 5, "same")
    v = np.zeros(n)
    for k in range(n):
        f = x[k * h:k * h + 4 * h]
        if len(f) < 4 * h or e[k] < e.max() * 0.04:
            continue
        f = f - f.mean()
        ac = np.correlate(f[::2], f[::2], "full")[len(f[::2]) - 1:]
        ac /= ac[0] + 1e-9
        v[k] = ac[40:320].max()
    p, _ = find_peaks(e, prominence=e.max() * 0.06, distance=7)
    return [k for k in p if v[k] > 0.45 and e[k] > e.max() * 0.08]


def surtunmeli(x):
    h = SR // 100
    n = len(x) // h
    fr = x[:n * h].reshape(n, h) * np.hanning(h)
    S = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    fq = np.fft.rfftfreq(h, 1 / SR)
    hi = S[:, (fq > 3500) & (fq < 9000)].sum(1)
    lo = S[:, (fq > 150) & (fq < 1500)].sum(1)
    tot = S.sum(1) + 1e-12
    loud = tot > tot.max() * 0.004
    m = loud & (hi > lo * 1.2)
    m = np.convolve(m.astype(float), np.ones(3) / 3, "same") > 0.5
    seg, i = [], 0
    while i < n:
        if m[i]:
            j = i
            while j < n and m[j]:
                j += 1
            if j - i >= 3:
                seg.append((i, j))
            i = j
        else:
            i += 1
    return seg


def beklenen(t):
    hece = sum(c in VOW for c in t)
    fr = len(re.findall(r"[sşzçfcSŞZÇFC]+", t))
    return hece, fr


def main():
    vd = os.path.join(HERE, "voices")
    dosyalar = sorted(f for f in os.listdir(vd) if f.startswith("B3_") and f.endswith(".mp3"))
    kodlar = [f[3:-4] for f in dosyalar]
    print(f"Dosya sayısı: {len(dosyalar)} (beklenen {len(METIN)})")
    eksik = sorted(set(METIN) - set(kodlar))
    fazla = sorted(set(kodlar) - set(METIN))
    if eksik or fazla:
        print("  EKSİK:", eksik, " FAZLA:", fazla)
    ozet, hs = {}, {}
    for k in kodlar:
        x = yukle(os.path.join(vd, f"B3_{k}.mp3"))
        hs.setdefault(hashlib.md5((x * 32768).astype(np.int16).tobytes()).hexdigest(), []).append(k)
        ozet[k] = dict(sure=len(x) / SR, hece=len(heceler(x)), fric=len(surtunmeli(x)))
    kopya = [v for v in hs.values() if len(v) > 1]
    print("Kopya kayıt:", kopya if kopya else "yok")

    # her kayıt için en uygun metin
    def skor(o, t):
        bh, bf = beklenen(METIN[t])
        return abs(o["hece"] - bh) / max(bh, 1) + 0.6 * abs(o["fric"] - bf) / max(bf, 1)

    supheli = []
    print(f"\n{'kod':4} {'süre':>5} {'hece':>9} {'sürt.':>7}  en iyi eşleşme")
    for k in kodlar:
        o = ozet[k]
        bh, bf = beklenen(METIN[k])
        ayni_tur = [t for t in METIN if t[0] == k[0]]
        sira = sorted(ayni_tur, key=lambda t: skor(o, t))
        kendi = skor(o, k)
        en = sira[0]
        isaret = ""
        if abs(o["hece"] - bh) > max(2, bh * 0.25):
            isaret += " HECE?"
        if en != k and skor(o, en) + 0.15 < kendi:
            isaret += f" EŞLEŞME?({en})"
        if isaret:
            supheli.append(k)
        print(f"{k:4} {o['sure']:5.2f} {o['hece']:>3}/{bh:<3}   {o['fric']:>2}/{bf:<2}   {en}{isaret}")
    print("\nŞüpheli:", supheli if supheli else "yok")
    json.dump(ozet, open(os.path.join(HERE, "render", "ses_kontrol.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
