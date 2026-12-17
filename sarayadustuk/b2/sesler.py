"""1520'de Uyandık B2: replikleri kırp, filtrele, hızlandır -> voices_p/*.wav + bosluk.json + yerel hizalama"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "robotgelin"))
import sesmotor as S  # noqa: E402
import hizala as HZ  # noqa: E402

VP = os.path.join(HERE, "voices_p")
SIRA = ["A01", "B06", "E07", "A02", "B07", "B08", "A03", "B09", "A04", "E06", "A05"]
TEMPO = {"E": 1.15, "B": 1.15, "A": 1.1}
TP = {"B06": 1.25}
AF = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70"
AF_A = "highpass=f=70,acompressor=threshold=-22dB:ratio=3:attack=4:release=80,equalizer=f=140:t=q:w=1:g=2.5"
METIN = {"A01": "Hah! Bolu'dan gelen yeni aşçılar siz misiniz?!",
         "B06": "Evet abi, biziz!",
         "E07": "Aşçı kılığını siz seçtiniz... sağ olun ya!",
         "A02": "Bu akşam Hünkârımızın sofrasına sizin yemeğiniz çıkacak!",
         "B07": "Rahat ol kanka, menemen yaparız.",
         "B08": "Abi, bize domates lazım!",
         "A03": "Domates de ne?!",
         "B09": "Tamam, patates kızartması o zaman.",
         "A04": "Patates... o da ne?",
         "E06": "Kanka... ikisi de daha Osmanlı'ya gelmemiş!",
         "A05": "Sofraya bir saat!"}
MAXB_K = {"E07": 0.3, "A04": 0.3, "E06": 0.28}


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
        tp = TP.get(k, TEMPO[k[0]])
        af = AF_A if k[0] == "A" else AF
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={tp},{af}", "-ac", "1", "-ar", str(S.SR), os.path.join(VP, k + ".wav")], check=True)
        bos = [((p0 - a0) / tp, (p1 - a0) / tp) for p0, p1 in bos]
        y = S.load(os.path.join(VP, k + ".wav"))
        MAXB = MAXB_K.get(k, 0.2)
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
        w = wave.open(os.path.join(VP, k + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
        bilgi[k] = yeni
        print(k, round(len(y) / S.SR, 2), [tuple(round(float(v), 2) for v in p) for p in yeni])
    json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))
    for k in SIRA:
        y = S.load(os.path.join(VP, k + ".wav"))
        d = HZ.hizala(y, S.SR, METIN[k], bilgi[k])
        json.dump(d, open(os.path.join(VP, k + ".hiza.json"), "w"), ensure_ascii=False)
        print(k, [(w["text"], round(w["start"], 2), round(w["end"], 2)) for w in d["words"] if w["text"].strip()])
