"""Robot Gelin B1: replikleri kırp, filtrele, hızlandır -> voices_p/*.wav + bosluk.json"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S

VP = os.path.join(HERE, "voices_p")
TEMPO = {"L": 1.13, "N": 1.15, "M": 1.18}
SIRA = ["L01", "N01", "M01", "L02", "N02", "L03", "N03", "N04", "L04", "M02", "N05", "L05"]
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
        tp = {"L02": 1.3}.get(k, TEMPO[k[0]])          # tanışma repliği daha sıkı
        af = AF_LINA if k[0] == "L" else AF_INSAN
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={tp},{af}", "-ac", "1", "-ar", str(S.SR), os.path.join(VP, k + ".wav")], check=True)
        bos = [((p0 - a0) / tp, (p1 - a0) / tp) for p0, p1 in bos]
        y = S.load(os.path.join(VP, k + ".wav"))
        # iç duraklamaları sıkıştır (sitcom temposu): en fazla MAXB sn kalsın
        MAXB = 0.26 if k == "L04" else 0.16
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
    METIN = {"L01": "Terlik algılandı. Bu bir sevgi gösterisi mi?", "N01": "Mehmet! Bu ne biçim gelin?!",
             "M01": "Anne, bak! Geldi! Gelinin geldi!", "L02": "Merhaba Mehmet. Ben Lina. Sana sonsuza kadar hizmet edeceğim.",
             "N02": "Gel bakalım gelin hanım... önce elimi öp.",
             "L03": "Bakteri tespit edildi. Öpme işlemi reddedildi. Dezenfekte ediliyor.",
             "N03": "Aaaa! Gözüm! Mehmet, kadın beni ilaçladı!", "N04": "Bu evde iki kadın olmaz.",
             "L04": "Haklısınız. Ben kadın değilim. Siz de... yakında emekli olacaksınız.",
             "M02": "Anne... Lina... lütfen... ikiniz de sakin.", "N05": "Bu robotu nasıl bozarım... YouTube'a soracağım.",
             "L05": "Ben de sizi nasıl bozarım... araştırıyorum."}
    for k in SIRA:
        out = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/forced-alignment",
                              "-H", "xi-api-key: proxy-injected", "-F", "file=@" + os.path.join(VP, k + ".wav"),
                              "--form-string", "text=" + METIN[k]], capture_output=True, text=True).stdout
        d = json.loads(out)
        assert "characters" in d, (k, out[:200])
        json.dump(d, open(os.path.join(VP, k + ".hiza.json"), "w"), ensure_ascii=False)
        print(k, "hiza", len(d["characters"]), "harf")
