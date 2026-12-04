"""Kelime zamanlarını elle doğrulamak için ses profili çizer (CLAUDE.md adım 3).
Gri: enerji (dB), mavi: sesli (ünlü) bölge, kırmızı: s/ş/z/ç/f sürtünmesi; renkli çubuklar: kelimeler.
python3 profil.py çıktı.png K01 K02 ...   (kod verilmezse hepsi)"""
import json, sys, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from timeline import voice_path
import ses_kontrol as sk

def profil(ax, kod, ws):
    x = sk.yukle(voice_path(kod)); SR = sk.SR; h = SR // 100; n = len(x) // h
    fr = x[:n * h].reshape(n, h) * np.hanning(h)
    S = np.abs(np.fft.rfft(fr, axis=1)) ** 2; fq = np.fft.rfftfreq(h, 1 / SR)
    tot = S.sum(1) + 1e-12
    db = 10 * np.log10(tot); db -= db.max()
    hi = S[:, (fq > 3500) & (fq < 9000)].sum(1) / tot
    lo = S[:, (fq > 150) & (fq < 1500)].sum(1) / tot
    t = np.arange(n) / 100
    ax.fill_between(t, -60, np.maximum(db, -60), color="0.75")
    loud = db > -35
    ax.fill_between(t, -60, -60 + 60 * (lo * loud), color="tab:blue", alpha=0.45, step="mid")
    ax.fill_between(t, -60, -60 + 60 * (hi * loud), color="tab:red", alpha=0.6, step="mid")
    cols = ["#2ca02c", "#9467bd", "#ff7f0e", "#17becf"]
    for k, (w, a, b) in enumerate(ws):
        ax.axvspan(a, b, ymin=0.9, ymax=1.0, color=cols[k % 4], alpha=0.8)
        ax.text(a, 2, w, fontsize=8, va="bottom")
    ax.set_xlim(0, n / 100); ax.set_ylim(-60, 12)
    ax.set_xticks(np.arange(0, n / 100, 0.25), minor=True); ax.grid(True, which="both", axis="x", alpha=0.3)
    ax.set_title(kod, loc="left", fontsize=9); ax.set_yticks([])

if __name__ == "__main__":
    W = json.load(open("render/words.json"))
    kodlar = sys.argv[2:] or [k for k in W if not k.startswith("R_")]
    fig, axs = plt.subplots(len(kodlar), 1, figsize=(11, 1.55 * len(kodlar)))
    axs = np.atleast_1d(axs)
    for ax, k in zip(axs, kodlar):
        profil(ax, k, W[k])
    fig.tight_layout(); fig.savefig(sys.argv[1], dpi=80)
