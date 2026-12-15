"""Robot Gelin B10: replikleri kırp, filtrele, hızlandır -> voices_p/*.wav + bosluk.json"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S

VP = os.path.join(HERE, "voices_p")
TEMPO = {"L": 1.13, "N": 1.15, "M": 1.18}
SIRA = ["L33", "N42", "L34", "L35", "L36", "M13", "L37", "N43"]
AF_INSAN = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70"
AF_LINA = ("highpass=f=140,flanger=delay=2:depth=1.5:regen=25:speed=0.6:width=60,"
           "aecho=0.8:0.4:9|17:0.22|0.12,acompressor=threshold=-22dB:ratio=3:attack=3:release=60,"
           "equalizer=f=3200:t=q:w=1.2:g=4")


AF_KANAL = {   # kumandayla değişen "kanallar": aynı robot ses, farklı yayın rengi
    "L34": "highpass=f=260,lowpass=f=5200,flanger=delay=1.2:depth=0.8:regen=10:speed=0.4:width=35,"
           "acompressor=threshold=-24dB:ratio=4:attack=3:release=60,equalizer=f=1800:t=q:w=1:g=3",
    "L35": "highpass=f=160,flanger=delay=1:depth=0.6:regen=8:speed=0.5:width=30,"
           "acompressor=threshold=-22dB:ratio=3:attack=3:release=60,equalizer=f=4500:t=q:w=1.2:g=5,equalizer=f=250:t=q:w=1:g=2",
    "L36": "highpass=f=200,lowpass=f=6500,flanger=delay=1.2:depth=0.8:regen=10:speed=0.4:width=35,"
           "aecho=0.8:0.55:70|140:0.28|0.16,acompressor=threshold=-22dB:ratio=3:attack=3:release=60",
}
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


def aralik(x, sr):
    hop = sr // 50
    e = np.array([np.sqrt((x[i:i + hop] ** 2).mean()) for i in range(0, len(x) - hop, hop)])
    on = np.where(e > e.max() * 0.06)[0]
    bos, prev = [], on[0]
    for i in on[1:]:
        if i - prev > 12:
            bos.append(((prev + 1) / 50, i / 50))
        prev = i
    return on[0] / 50, (on[-1] + 1) / 50, bos


if __name__ == "__main__":
    os.makedirs(VP, exist_ok=True)
    bilgi = {}
    for k in SIRA:
        src = os.path.join(HERE, "voices", k + ".mp3")
        x = S.load(src)
        a, b, bos = aralik(x, S.SR)
        a0, b0 = max(0, a - 0.04), b + 0.08
        tp = {"L34": 1.16, "L35": 1.22, "L36": 1.1, "N42": 1.12, "M13": 1.12, "N43": 1.25}.get(k, TEMPO.get(k[0], 1.1))
        af = AF_KANAL.get(k) or (AF_LINA if k[0] == "L" else AF_INSAN)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={tp},{af}", "-ac", "1", "-ar", str(S.SR), os.path.join(VP, k + ".wav")], check=True)
        bos = [((p0 - a0) / tp, (p1 - a0) / tp) for p0, p1 in bos]
        y = S.load(os.path.join(VP, k + ".wav"))
        # iç duraklamaları sıkıştır (sitcom temposu): en fazla MAXB sn kalsın
        MAXB = {"N43": 0.1, "N42": 0.22, "M13": 0.22, "L37": 0.3, "L36": 0.22}.get(k, 0.16)
        parca, yeni, kayma, son = [], [], 0.0, 0
        for p0, p1 in bos:
            if p1 - p0 > MAXB:
                m0, m1 = p0 + MAXB / 2, p1 - MAXB / 2
                parca.append(y[son:int(m0 * S.SR)]); son = int(m1 * S.SR)
                yeni.append((p0 - kayma, p0 - kayma + MAXB)); kayma += m1 - m0
            else:
                yeni.append((p0 - kayma, p1 - kayma))
        parca.append(y[son:])
        y = np.concatenate(parca)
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
    # harf zamanları (dudak senkronu + altyazı): yerel hizalama (ElevenLabs kredisi yok)
    sys.path.insert(0, os.path.join(HERE, ".."))
    import hizala as HZ
    METIN = {"L33": "Bu adam bölüm sonunda ölüyor.",
             "N42": "Sus! Sus! Ağzından başka laf çıkmasın!",
             "L34": "Son dakika: Kaynana dizide ağladı.",
             "L35": "Gözyaşı mı? Yeni Mendilix ile kuru kalın!",
             "L36": "Ve kaynana kumandayı fırlatıyor! Gooool!",
             "M13": "Anne, yine ne oldu?",
             "L37": "Bu arada... gelecek hafta kız da ölüyor.",
             "N43": "Yeter artık! Dizimi mahvettin!"}
    for k in SIRA:
        y = S.load(os.path.join(VP, k + ".wav"))
        d = HZ.hizala(y, S.SR, METIN[k], bilgi[k])
        json.dump(d, open(os.path.join(VP, k + ".hiza.json"), "w"), ensure_ascii=False)
        print(k, [(w["text"], w["start"], w["end"]) for w in d["words"] if w["text"].strip()])
