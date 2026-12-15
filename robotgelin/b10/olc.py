"""Replik başına konuşma / arka plan farkı (dB)."""
import numpy as np
import bolum as B
SR = B.SR
orig = B.Miks2.yaz


def yaz(self, yol):
    bed = self.bed()
    for kk, t0 in B.BASLA.items():
        a, b = int(t0 * SR), int((t0 + B.sure(kk)) * SR)
        v = self.vox[a:b, 0]; bb = bed[a:b, 0]
        w = int(0.4 * SR); worst = 99; wt = 0
        for i in range(0, len(v) - w, w // 2):
            rv = np.sqrt((v[i:i + w] ** 2).mean()); rb = np.sqrt((bb[i:i + w] ** 2).mean()) + 1e-9
            if rv > 0.03:
                d_ = 20 * np.log10(rv / rb)
                if d_ < worst: worst, wt = d_, t0 + i / SR
        print(kk, "ort %.1f dB  en kötü %.1f dB @%.2f" % (20 * np.log10(np.sqrt((v ** 2).mean()) / (np.sqrt((bb ** 2).mean()) + 1e-9)), worst, wt if worst < 99 else 0))
    orig(self, yol)


B.Miks2.yaz = yaz
B.miks("/tmp/claude-0/s/817311568472/scratchpad/olc.wav")
