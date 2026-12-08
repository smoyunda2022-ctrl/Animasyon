"""Tüplü Damat ses motoru: komik altlık müziği (pizzicato + klarnet + tahta blok), efektler, ses işleme, miks."""
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
rng = np.random.default_rng(5)


def lp(x, f, o=2):
    return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)


def bp(x, a, b, o=2):
    return sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x)


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / max(d, 1e-4))


def load(p):
    return np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]),
                         np.float32).astype(np.float64)


class Miks:
    def __init__(self, sure):
        self.n = int(sure * SR) + SR
        self.muz = np.zeros((self.n, 2)); self.sfx = np.zeros((self.n, 2)); self.vox = np.zeros((self.n, 2))
        self.maske = np.zeros(self.n)

    def put(self, buf, sig, t0, g=1.0, pan=0.0):
        i = int(t0 * SR)
        if i >= self.n or len(sig) == 0:
            return
        sig = sig[:self.n - i] * g
        L, R = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
        if i < 0:
            sig = sig[-i:]; i = 0
        buf[i:i + len(sig), 0] += sig * L * 1.41
        buf[i:i + len(sig), 1] += sig * R * 1.41

    def ses(self, sig, t0, g=1.0):
        self.put(self.vox, sig, t0, g)
        i = int(t0 * SR); self.maske[i:i + len(sig)] = 1

    def yaz(self, yol):
        k = np.ones(int(0.25 * SR)) / int(0.25 * SR)
        duck = np.clip(np.convolve(self.maske, k, "same") * 1.6, 0, 1)
        mix = self.vox + self.muz * (1 - 0.55 * duck)[:, None] + self.sfx * (1 - 0.25 * duck)[:, None]
        mix = np.tanh(mix * 1.1) / np.tanh(1.1)
        pk = np.abs(mix).max()
        mix *= 0.89 / max(pk, 1e-6)
        a = (mix * 32767).astype(np.int16)
        import wave
        w = wave.open(yol, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.tobytes()); w.close()


# ---------------------------------------------------------------- enstrümanlar
def pizz(f, d=0.5, parlak=0.5):
    """Karplus-Strong telli çekme."""
    n = int(d * SR); p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = (buf[i % p] + buf[(i + 1) % p]) * 0.5 * (0.994 - 0.004 * (1 - parlak))
    return lp(out, 2500 + 3000 * parlak) * env(n, 0.002, d * 0.5)


def _pizz_hizli(f, d=0.45, parlak=0.5):
    n = int(d * SR); t = np.arange(n) / SR
    s = sum((0.6 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) for k in range(6))
    return lp(s, 1800 + 2500 * parlak) * env(n, 0.002, 0.12 + 0.05 * (200 / f))


def klarnet(f, d, g=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(t / 0.25, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    s = np.sin(ph) + 0.45 * np.sin(3 * ph) + 0.2 * np.sin(5 * ph) + 0.08 * np.sin(7 * ph)
    s = lp(s, 2600)
    e = np.minimum(t / 0.03, 1) * np.minimum((d - t) / 0.06, 1).clip(0, 1)
    return s * e * 0.35 * g


def blok(d=0.08, f=900):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t / 0.018) * 0.6


def shaker(d=0.06):
    n = int(d * SR)
    return hp(rng.standard_normal(n), 5000) * env(n, 0.01, 0.02) * 0.3


def kick(d=0.25):
    n = int(d * SR); t = np.arange(n) / SR
    f = 110 * np.exp(-t / 0.05) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)


def komik_muzik(m, t0, t1, bpm=118, g=0.22, kok=146.83):
    """Hicaz renkli, sıçrayan komik altlık: bas pizzicato (1-5), tahta blok, shaker, klarnet motifi."""
    beat = 60 / bpm
    # hicaz D: D Eb F# G A Bb C
    oran = {0: 1, 1: 16 / 15, 2: 5 / 4, 3: 4 / 3, 4: 3 / 2, 5: 8 / 5, 6: 9 / 5, 7: 2}
    bas = [0, 4, 0, 4, 3, 4, 0, 4]
    motif = [(7, 0.5), (6, 0.25), (5, 0.25), (4, 0.5), (5, 0.25), (4, 0.25), (3, 0.5), (2, 0.5), (1, 0.5), (2, 0.5),
             (4, 1.0), (None, 0.5), (4, 0.25), (5, 0.25), (6, 0.5), (5, 0.25), (4, 0.25), (2, 0.5), (1, 0.5), (0, 1.0), (None, 1.0)]
    t = t0; k = 0
    while t < t1:
        f = kok / 2 * oran[bas[k % 8]]
        m.put(m.muz, _pizz_hizli(f, 0.4, 0.3), t, g * 1.0, -0.1)
        m.put(m.muz, blok(0.06, 1200 if k % 2 else 900), t + beat / 2, g * 0.35, 0.4)
        m.put(m.muz, shaker(), t + beat * 0.25, g * 0.5, 0.3); m.put(m.muz, shaker(), t + beat * 0.75, g * 0.4, 0.3)
        if k % 4 == 0:
            m.put(m.muz, kick(), t, g * 0.5)
        t += beat; k += 1
    t = t0 + beat * 2
    i = 0
    while t < t1:
        nota, d = motif[i % len(motif)]
        if nota is not None:
            m.put(m.muz, klarnet(kok * oran[nota], d * beat * 0.95), t, g * 0.9, 0.15)
            m.put(m.muz, _pizz_hizli(kok * oran[nota] * 2, 0.25, 0.8), t, g * 0.25, -0.3)
        t += d * beat; i += 1


# ---------------------------------------------------------------- efektler
def whoosh(d=0.3):
    n = int(d * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    f = 600 + 3000 * np.sin(np.pi * t / d)
    out = np.zeros(n); y1 = 0
    a = np.exp(-2 * np.pi * f / SR)
    for i in range(n):
        y1 = (1 - a[i]) * x[i] + a[i] * y1; out[i] = y1
    return hp(out, 300) * np.sin(np.pi * t / d) ** 2 * 1.4


def tik(d=0.04):
    n = int(d * SR)
    return bp(rng.standard_normal(n), 1500, 6000) * env(n, 0.001, 0.008)


def cizirti(d=0.4, g=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 800, 9000)
    am = 0.6 + 0.4 * (rng.random(n // 400 + 1).repeat(400)[:n] > 0.3)
    return x * am * np.minimum(t / 0.01, 1) * np.minimum((d - t) / 0.05, 1).clip(0, 1) * 0.5 * g


def tv_acilis():
    """Tüplü TV açılışı: düğme tıkı + yüksek frekans vınlaması + cızırtı patlaması."""
    n = int(0.9 * SR); t = np.arange(n) / SR
    vin = np.sin(2 * np.pi * 15600 * t) * 0.05 * np.exp(-t / 0.6)
    tik_ = np.zeros(n); k = tik(0.05); tik_[:len(k)] = k * 3
    th = np.zeros(n); c = cizirti(0.55); th[int(0.05 * SR):int(0.05 * SR) + len(c)] = c
    hum = np.sin(2 * np.pi * 50 * t) * 0.08 * np.minimum(t / 0.1, 1)
    return tik_ + vin + th + hum


def ding(f=1760, d=1.2):
    n = int(d * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.2) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.08)
    return s * np.exp(-t / 0.45) * 0.4


def parilti_ses(d=0.6):
    out = np.zeros(int(d * SR))
    for k, f in enumerate((1568, 1976, 2349, 3136)):
        s = ding(f, 0.5) * 0.5
        i = int(k * 0.06 * SR); out[i:i + len(s)] += s[:len(out) - i]
    return out


def boing(d=0.5, f0=180, f1=420):
    n = int(d * SR); t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (1 - np.exp(-t / 0.05)) + 40 * np.sin(2 * np.pi * 14 * t) * np.exp(-t / 0.2)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.18) * 0.5


def kayit_cizik(d=0.45):
    """Plak cızırtısı: hızla düşen perde + sürtünme."""
    n = int(d * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t / 0.12) + 120
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 + bp(rng.standard_normal(n), 1000, 5000) * 0.5
    return lp(s, 4000) * np.minimum(t / 0.005, 1) * np.exp(-t / 0.2)


def gulp(d=0.3):
    n = int(d * SR); t = np.arange(n) / SR
    f = 300 - 200 * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) * 0.5


def dum_dum(kok=73.4):
    """Final vurgusu: üç tok bakır + timpani."""
    out = np.zeros(int(2.2 * SR))
    for k, (oran, d0) in enumerate(((1, 0.0), (16 / 15, 0.35), (1 / 1.0 * 0.944, 0.75))):
        n = int(1.4 * SR); t = np.arange(n) / SR
        f = kok * oran
        s = sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 8))
        s = lp(s, 1800) * np.minimum(t / 0.02, 1) * np.exp(-t / (0.25 if k < 2 else 0.9))
        tm = np.sin(2 * np.pi * (f / 2) * t) * np.exp(-t / 0.3)
        i = int(d0 * SR); out[i:i + n] += (s * 0.35 + tm * 0.4)[:len(out) - i]
    return out


def kumanda(d=0.12):
    n = int(d * SR)
    out = bp(rng.standard_normal(n), 2000, 7000) * env(n, 0.001, 0.01) * 1.5
    k = tik(0.04); i = int(0.05 * SR); out[i:i + len(k)] += k[:n - i] * 1.5
    return out


def gulme_ses(d=0.6):
    """Kısa 'pıt' komik tepki (yükselen düdük)."""
    n = int(d * SR); t = np.arange(n) / SR
    f = 600 + 900 * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) * 0.25
