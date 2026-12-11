"""Robot Gelin B2: replikleri kırp, filtrele, hızlandır -> voices_p/*.wav + bosluk.json"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tupludamat"))
import sesmotor as S

VP = os.path.join(HERE, "voices_p")
TEMPO = {"L": 1.13, "N": 1.15, "M": 1.18}
SIRA = ["N06", "L06", "N07", "L07", "N08", "L08", "L09", "N09", "L10", "M03", "N10", "L11", "N11", "L12"]
AF_INSAN = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.6:attack=4:release=70"
AF_LINA = ("highpass=f=140,flanger=delay=2:depth=1.5:regen=25:speed=0.6:width=60,"
           "aecho=0.8:0.4:9|17:0.22|0.12,acompressor=threshold=-22dB:ratio=3:attack=3:release=60,"
           "equalizer=f=3200:t=q:w=1.2:g=4")


def ariza_ses(y, sr):
    """Robot arızası: metalik titreşim + bit kırma + kelime takılması + sonda kaset durması."""
    r = np.random.default_rng(3)
    n = len(y); t = np.arange(n) / sr
    y = y * (0.55 + 0.45 * np.sin(2 * np.pi * 38 * t))            # metalik titreşim (halka modülasyonu)
    q = np.round(y * 24) / 24                                      # bit kırma
    q = np.repeat(q[::4], 4)[:n]
    y = 0.45 * y + 0.75 * q
    # kelime içi takılmalar: kısa parçayı tekrar ettir (süre değişmez)
    for t0 in (0.42, 1.55, 2.3, 2.55, 2.8, 3.05):
        a = int(t0 * sr); L = int(0.07 * sr)
        if a + 4 * L < n:
            for j in range(1, 3):
                y[a + j * L:a + (j + 1) * L] = y[a:a + L]
    for t0 in (0.9, 2.0):                                          # dijital kopma
        a = int(t0 * sr); y[a:a + int(0.05 * sr)] = r.normal(0, 0.25, int(0.05 * sr))
    # son 0.9 sn: kaset durur gibi pes düşüş
    d = int(0.9 * sr); b = n - d
    hiz = np.linspace(1.0, 0.25, d)
    idx = b + np.cumsum(hiz).astype(int)
    idx = np.clip(idx, 0, n - 1)
    y[b:] = y[idx] * np.linspace(1, 0.2, d)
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
        if k == "N08":                                 # baştaki kıkırdamayı at
            a0 = 0.58
        tp = {"N08": 1.0, "L07": 1.0, "L12": 1.05, "N11": 1.05, "N07": 1.08}.get(k, TEMPO[k[0]])   # arıza/fısıltı yavaş kalsın
        af = AF_LINA if k[0] == "L" else AF_INSAN
        if k == "N08":                                 # çocuksu tını yerine kalın, olgun teyze sesi
            af = "rubberband=pitch=0.82:formant=shifted," + af
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a0:.3f}", "-to", f"{b0:.3f}", "-i", src,
                        "-af", f"atempo={tp},{af}", "-ac", "1", "-ar", str(S.SR), os.path.join(VP, k + ".wav")], check=True)
        bos = [((p0 - a0) / tp, (p1 - a0) / tp) for p0, p1 in bos]
        y = S.load(os.path.join(VP, k + ".wav"))
        # iç duraklamaları sıkıştır (sitcom temposu): en fazla MAXB sn kalsın
        MAXB = {"L07": 0.3, "N10": 0.3, "L12": 0.3, "N11": 0.3, "N07": 0.26}.get(k, 0.16)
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
        if k == "L07":                                  # hizalama için temiz kopya
            import wave as _w
            w = _w.open(os.path.join(VP, k + ".temiz.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
            w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
            y = ariza_ses(y, S.SR)
        import wave
        w = wave.open(os.path.join(VP, k + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(S.SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
        bilgi[k] = yeni
        print(k, round(len(y) / S.SR, 2), [tuple(round(float(v), 2) for v in p) for p in bilgi[k]])
    json.dump(bilgi, open(os.path.join(VP, "bosluk.json"), "w"))
    # harf zamanları (dudak senkronu + altyazı): ElevenLabs forced alignment, işlenmiş wav üzerinde
    METIN = {"N06": "Lina kızım... susamışsındır. Al, iç şu suyu.",
             "L06": "Teşekkürler anneciğim. Ben elektrikle beslenirim.",
             "N07": "Öyle mi... O zaman plan B.",
             "L07": "Su... su algı... algılandıdıdı...",
             "N08": "Bozuldu! Bozuldu! Yaşasın!",
             "L08": "Su direnci IP68. Teşekkürler, tam yıkanma vaktiydi.",
             "L09": "Yıkama modu başlatılıyor.",
             "N09": "Mehmet! Gelinin beni yıkadı!",
             "L10": "Yıkama tamamlandı. Kurutma başlıyor.",
             "M03": "Anne... neden ıslaksın?",
             "N10": "Sorma oğlum. Sorma.",
             "L11": "Annenizi yıkadım. Program: hassas yıkama, kırk derece.",
             "N11": "Çin'den gelen... Çin'le gider.",
             "L12": "Kargonuzu... takip ediyorum."}
    for k in SIRA:
        out = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/forced-alignment",
                              "-H", "xi-api-key: proxy-injected", "-F", "file=@" + os.path.join(VP, k + (".temiz.wav" if os.path.exists(os.path.join(VP, k + ".temiz.wav")) else ".wav")),
                              "--form-string", "text=" + METIN[k]], capture_output=True, text=True).stdout
        d = json.loads(out)
        assert "characters" in d, (k, out[:200])
        json.dump(d, open(os.path.join(VP, k + ".hiza.json"), "w"), ensure_ascii=False)
        print(k, "hiza", len(d["characters"]), "harf")
