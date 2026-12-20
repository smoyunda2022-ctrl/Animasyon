"""Robot Gelin B16: replikleri kırp, filtrele, hızlandır -> voices_p/*.wav + bosluk.json"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S

VP = os.path.join(HERE, "voices_p")
TEMPO = {"L": 1.15, "N": 1.15, "M": 1.15}
SIRA = ["N62", "L51", "N63", "L52", "M20", "N64", "L53", "N65"]
AF_INSAN = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70"
AF_LINA = ("highpass=f=140,flanger=delay=2:depth=1.5:regen=25:speed=0.6:width=60,"
           "aecho=0.8:0.4:9|17:0.22|0.12,acompressor=threshold=-22dB:ratio=3:attack=3:release=60,"
           "equalizer=f=3200:t=q:w=1.2:g=4")


AF_KANAL = {}
AF_KOPYA = ("highpass=f=110,flanger=delay=1.2:depth=0.8:regen=10:speed=0.4:width=35,"   # kaynananın sesi, Lina'dan: hafif robotik iz
            "aecho=0.8:0.3:8:0.12,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70,equalizer=f=2800:t=q:w=1.2:g=2")
AF_CAKMA = ("highpass=f=380,lowpass=f=5200,asetrate=44100*1.06,aresample=44100,"
            "acrusher=bits=7:mode=log:aa=1:mix=0.55,aecho=0.7:0.35:6:0.25,"
            "acompressor=threshold=-22dB:ratio=3:attack=3:release=60,equalizer=f=2400:t=q:w=1:g=5")


def cakma_ariza(y, sr):
    """Ucuz robot: hoparlör cızırtısı, kelime takılmaları, sonda pil biter gibi yavaşlama."""
    r = np.random.default_rng(8)
    n = len(y); t = np.arange(n) / sr
    y = y * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 9 * t)))      # kesik kesik hoparlör
    for t0 in (0.30, 1.25, 1.95):                                  # takılma: kısa parçayı 3 kez çal
        a = int(t0 * sr); L = int(0.075 * sr)
        if a + 4 * L < n:
            for j in range(1, 3):
                y[a + j * L:a + (j + 1) * L] = y[a:a + L]
    for t0 in (0.75, 1.6):                                         # dijital kopma
        a = int(t0 * sr); y[a:a + int(0.04 * sr)] = r.normal(0, 0.04, int(0.04 * sr))
    d = int(0.7 * sr); b = n - d                                   # sonda pil biter
    hiz = np.linspace(1.0, 0.35, d)
    idx = np.clip(b + np.cumsum(hiz).astype(int), 0, n - 1)
    y[b:] = y[idx] * np.linspace(1, 0.3, d)
    return np.clip(y, -1, 1)


def aralik(x, sr, rel=0.06):
    hop = sr // 50
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)])
    on = np.where(e > e.max() * rel)[0]
    bos, prev = [], on[0]
    for i in on[1:]:
        if i - prev > 12:
            bos.append(((prev + 1) / 50, i / 50))
        prev = i
    return on[0] / 50, (on[-1] + 1) / 50, bos


# elle düzeltilen kelime aralıkları, HAM (mp3) saniyesine göre: kelime sırası -> (başlangıç, bitiş)
# N63: "Etiket mi?" kısık fısıltı; N65: "Bu makine bozuk"tan önce ~1,8 sn iç çekme/nefes var
OVR_HAM = {"N63": {0: (0.66, 1.10), 1: (1.18, 1.44), 2: (1.86, 2.08), 3: (2.14, 2.52), 4: (2.54, 2.84), 5: (2.90, 3.52), 6: (3.56, 3.82)},
           "N65": {0: (1.86, 2.18), 1: (2.26, 2.82), 2: (2.84, 3.06)}}
REL = {"N63": 0.012}
HM = {}


def harita(k, r):
    """Ham ses saniyesi -> işlenmiş ses saniyesi (kırpma + tempo + kısaltılan duraklamalar)."""
    a0, tp, kesik = HM[k]
    p = (r - a0) / tp
    for m0, m1 in kesik:
        if p >= m1:
            p -= (m1 - m0)
        elif p > m0:
            p = m0
    return p


def duzelt(d, ovr):
    if not ovr:
        return d
    import copy
    eski = copy.deepcopy(d)
    ws = [w for w in eski["words"] if w["text"].strip()]
    for i, (ns, ne) in ovr.items():
        os_, oe = ws[i]["start"], ws[i]["end"]
        for ch, ch0 in zip(d["characters"], eski["characters"]):
            if ch0["text"] != " " and ch0["start"] >= os_ - 1e-6 and ch0["end"] <= oe + 1e-6 and oe > os_:
                f = (ne - ns) / (oe - os_)
                ch["start"] = round(ns + (ch0["start"] - os_) * f, 3); ch["end"] = round(ns + (ch0["end"] - os_) * f, 3)
        j = [n for n, w in enumerate(d["words"]) if w["text"].strip()][i]
        d["words"][j]["start"] = ns; d["words"][j]["end"] = ne
    return d


if __name__ == "__main__":
    os.makedirs(VP, exist_ok=True)
    bilgi = {}
    for k in SIRA:
        src = os.path.join(HERE, "voices", k + ".mp3")
        x = S.load(src)
        a, b, bos = aralik(x, S.SR, REL.get(k, 0.06))
        a0, b0 = max(0, a - 0.04), b + 0.08
        tp = {"N65": 1.05, "M20": 1.08}.get(k, TEMPO.get(k[0], 1.1))
        af = AF_KANAL.get(k) or (AF_LINA if k[0] == "L" else AF_INSAN)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={tp},{af}", "-ac", "1", "-ar", str(S.SR), os.path.join(VP, k + ".wav")], check=True)
        bos = [((p0 - a0) / tp, (p1 - a0) / tp) for p0, p1 in bos]
        y = S.load(os.path.join(VP, k + ".wav"))
        # iç duraklamaları sıkıştır (sitcom temposu): en fazla MAXB sn kalsın
        MAXB = {"N63": 0.28, "N65": 0.30, "L52": 0.26, "M20": 0.24}.get(k, 0.16)
        parca, yeni, kayma, son, kesik = [], [], 0.0, 0, []
        for p0, p1 in bos:
            if p1 - p0 > MAXB:
                m0, m1 = p0 + MAXB / 2, p1 - MAXB / 2
                parca.append(y[son:int(m0 * S.SR)]); son = int(m1 * S.SR); kesik.append((m0, m1))
                yeni.append((p0 - kayma, p0 - kayma + MAXB)); kayma += m1 - m0
            else:
                yeni.append((p0 - kayma, p1 - kayma))
        parca.append(y[son:])
        y = np.concatenate(parca)
        HM[k] = (a0, tp, kesik)
        if k == "N63":                                   # "mi?" fısıltısı: yalnızca o kısmı yükselt
            i0, i1 = int(harita(k, 1.12) * S.SR), int(harita(k, 1.50) * S.SR); n = i1 - i0
            f = np.minimum(1, np.minimum(np.arange(n) / (0.02 * S.SR), (n - np.arange(n)) / (0.02 * S.SR)))
            y[i0:i1] = y[i0:i1] * (1 + 2.0 * f)
            y = np.clip(y, -0.98, 0.98)
        import wave
        if k == "C01":                                   # hizalama için temiz kopya, sonra arıza
            w = wave.open(os.path.join(VP, k + ".temiz.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
            w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
            y = cakma_ariza(y, S.SR)
        import wave
        w = wave.open(os.path.join(VP, k + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
        bilgi[k] = yeni
        print(k, round(len(y) / S.SR, 2), [tuple(round(float(v), 2) for v in p) for p in bilgi[k]])
    json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))
    # harf zamanları (dudak senkronu + altyazı): yerel hizalama (espeak yok)
    sys.path.insert(0, os.path.join(HERE, ".."))
    import hizala as HZ
    METIN = {"N62": "Dur! Makineyi yanlış kullanıyorsun!",
             "L51": "Kırk derece. Hassas program. Etikete uygun.",
             "N63": "Etiket mi? Ben otuz yıldır doksanda yıkarım!",
             "L52": "Biliyorum. Mehmet'in kazağı da bilir.",
             "M20": "Anne... bu kazak bebek bedeni.",
             "N64": "Çocuk zayıflamış, kazak değil!",
             "L53": "Pamuk, doksanda yüzde otuz küçülür.",
             "N65": "...Bu makine bozuk."}
    for k in SIRA:
        y = S.load(os.path.join(VP, k + ".wav"))
        d = HZ.hizala(y, S.SR, METIN[k], bilgi[k])
        d = duzelt(d, {i: (round(harita(k, r0), 3), round(harita(k, r1), 3)) for i, (r0, r1) in OVR_HAM.get(k, {}).items()})
        json.dump(d, open(os.path.join(VP, k + ".hiza.json"), "w"), ensure_ascii=False)
        print(k, [(w["text"], w["start"], w["end"]) for w in d["words"] if w["text"].strip()])
