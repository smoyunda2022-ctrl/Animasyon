"""Saraya Düştük B1: replikleri kırp, filtrele, hızlandır -> voices_p/*.wav + bosluk.json + hizalama"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S  # noqa: E402

VP = os.path.join(HERE, "voices_p")
SIRA = ["E01", "B01", "Y01", "E02", "B02", "B04", "Y03", "E05", "B05", "Y02", "E03", "E04", "B03"]
TEMPO = {"E": 1.1, "B": 1.1, "Y": 1.03}
TP = {"B01": 1.16, "E02": 1.12}
AF = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70"
AF_Y = "highpass=f=70,aecho=0.8:0.5:60|110:0.18|0.1,acompressor=threshold=-22dB:ratio=3:attack=4:release=80,equalizer=f=150:t=q:w=1:g=2"
AF_KOS = "highpass=f=80,tremolo=f=7:d=0.18,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70"   # koşarken nefes nefese
METIN = {"E01": "Kanka, burası neresi?",
         "B01": "Topkapı. Müze. Gezi turunda uyuyakalmışız.",
         "Y01": "Kimsiniz siz? Sultan Süleyman Han'ın sarayına nasıl girdiniz?",
         "E02": "Sultan Süleyman mı? Kanka, biz bin beş yüz yirmideyiz!",
         "B02": "Abi rahat ol, biz figüranız. Dizi çekiliyor. Kamera nerede?",
         "Y02": "Tutun şunları!",
         "E03": "Koş kanka koş!",
         "E04": "Dün akşam o çayı içmeyecektik!",
         "B03": "Bence çay bozuktu kanka.",
         "B04": "Abi bir selfie çekilelim, kimse inanmaz!",
         "Y03": "Gözüm! Büyücü bunlar!",
         "E05": "Kanka, şimdi kesin idam edileceğiz.",
         "B05": "Rahat ol kanka, story'de paylaştım."}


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
        af = AF_Y if k[0] == "Y" else (AF_KOS if k in ("E03", "E04") else AF)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={tp},{af}", "-ac", "1", "-ar", str(S.SR), os.path.join(VP, k + ".wav")], check=True)
        bos = [((p0 - a0) / tp, (p1 - a0) / tp) for p0, p1 in bos]
        y = S.load(os.path.join(VP, k + ".wav"))
        MAXB = {"B01": 0.3, "E02": 0.3, "E01": 0.3}.get(k, 0.18)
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
        out = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/forced-alignment",
                              "-H", "xi-api-key: proxy-injected", "-F", "file=@" + os.path.join(VP, k + ".wav"),
                              "--form-string", "text=" + METIN[k]], capture_output=True, text=True).stdout
        d = json.loads(out)
        assert "characters" in d, (k, out[:200])
        if k == "B02":                                  # "Kamera nerede?" çıkarıldı: "Dizi çekiliyor."da biter
            ws = [w for w in d["words"] if w["text"].strip()]
            kes_t = [w for w in ws if w["text"].startswith("Kamera")][0]["start"] - 0.04
            y = S.load(os.path.join(VP, k + ".wav"))[: int(kes_t * S.SR)]
            n = int(0.05 * S.SR); y[-n:] *= np.linspace(1, 0, n)
            w = wave.open(os.path.join(VP, k + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
            w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
            d["words"] = [w for w in d["words"] if w["start"] < kes_t]
            bilgi = json.load(open(os.path.join(VP, "bosluk.json")))
            bilgi[k] = [b for b in bilgi[k] if b[1] < kes_t]
            json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))
        json.dump(d, open(os.path.join(VP, k + ".hiza.json"), "w"), ensure_ascii=False)
        print(k, "hiza", [w_["text"] for w_ in d["words"] if w_["text"].strip()])
