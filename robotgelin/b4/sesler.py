"""Robot Gelin B4: replikleri kırp, filtrele, hızlandır -> voices_p/*.wav + bosluk.json"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S

VP = os.path.join(HERE, "voices_p")
TEMPO = {"L": 1.13, "N": 1.15, "M": 1.18}
SIRA = ["N18", "N19", "N20", "N21", "L17", "N22", "L18", "M07", "N23"]
AF_INSAN = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70"
AF_LINA = ("highpass=f=140,flanger=delay=2:depth=1.5:regen=25:speed=0.6:width=60,"
           "aecho=0.8:0.4:9|17:0.22|0.12,acompressor=threshold=-22dB:ratio=3:attack=3:release=60,"
           "equalizer=f=3200:t=q:w=1.2:g=4")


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
        tp = {"N22": 1.05, "M07": 1.08}.get(k, TEMPO[k[0]])
        af = AF_LINA if k[0] == "L" else AF_INSAN
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={tp},{af}", "-ac", "1", "-ar", str(S.SR), os.path.join(VP, k + ".wav")], check=True)
        bos = [((p0 - a0) / tp, (p1 - a0) / tp) for p0, p1 in bos]
        y = S.load(os.path.join(VP, k + ".wav"))
        # iç duraklamaları sıkıştır (sitcom temposu): en fazla MAXB sn kalsın
        MAXB = {"N19": 0.22, "N20": 0.22, "L18": 0.22}.get(k, 0.16)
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
        w = wave.open(os.path.join(VP, k + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
        bilgi[k] = yeni
        print(k, round(len(y) / S.SR, 2), [tuple(round(float(v), 2) for v in p) for p in bilgi[k]])
    json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))
    # harf zamanları (dudak senkronu + altyazı): ElevenLabs forced alignment, işlenmiş wav üzerinde
    METIN = {"N18": "Gülümse kızım, ilan fotoğrafı çekiyorum.",
             "N19": "Yok yok, gülme... daha ucuz görünüyorsun.",
             "N20": "Az kullanılmış... konuşuyor... fazla konuşuyor.",
             "N21": "Çamaşır makinesi mi? Anlaştık!",
             "L17": "İlanınızı gördüm anneciğim. Birkaç düzeltme yaptım.",
             "N22": "Ne demek kaynana hediyeli?",
             "L18": "Kampanya anneciğim. Bir alana bir bedava.",
             "M07": "Anne! Gelini satışa mı çıkardın?",
             "N23": "Ben değil oğlum... o beni satıyor!"}
    for k in SIRA:
        out = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/forced-alignment",
                              "-H", "xi-api-key: proxy-injected", "-F", "file=@" + os.path.join(VP, k + (".temiz.wav" if os.path.exists(os.path.join(VP, k + ".temiz.wav")) else ".wav")),
                              "--form-string", "text=" + METIN[k]], capture_output=True, text=True).stdout
        d = json.loads(out)
        assert "characters" in d, (k, out[:200])
        json.dump(d, open(os.path.join(VP, k + ".hiza.json"), "w"), ensure_ascii=False)
        print(k, "hiza", len(d["characters"]), "harf")
