"""Kelime kelime altyazı (karaoke): kısa parçalar, konuşulan kelime renkli, önceki parça ekranda kalmaz.

Kelime zamanları ElevenLabs forced alignment ile işlenmiş sesten (voices_p/<k>.wav) alınır,
voices_p/hizalama.json'da saklanır.
"""
import json
import math
import os
import re
import subprocess

FONT = "DejaVu Sans"
BOYUT = 74
Y = 1330
MAX_KELIME = 3
MAX_HARF = 20
VURGU = (1.0, 0.55, 0.1)


def tam_metin(parcalar):
    """Eski birikimli parça listesinden tam cümleyi çıkarır."""
    metin = ""
    for p in parcalar:
        if p.startswith(metin.strip()) and metin:
            metin = p
        elif not metin:
            metin = p
        else:
            metin = metin.rstrip() + " " + p
    return metin.replace("♪", "").strip()


def hizala(vp, lines, metinler=None, zorla=False):
    yol = os.path.join(vp, "hizalama.json")
    eski = json.load(open(yol)) if os.path.exists(yol) else {}
    for k, v in lines.items():
        metin = (metinler or {}).get(k) or tam_metin(v[2])
        if not zorla and k in eski and eski[k].get("metin") == metin:
            continue
        out = subprocess.check_output(
            ["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/forced-alignment",
             "-F", f"file=@{os.path.join(vp, k + '.wav')}", "--form-string", f"text={metin}"])
        d = json.loads(out)
        if "words" not in d:
            raise RuntimeError(f"{k}: hizalama hatası {str(d)[:200]}")
        kel = [(w["text"].strip(), w["start"], w["end"]) for w in d["words"] if w["text"].strip()]
        eski[k] = {"metin": metin, "kelimeler": kel}
        print("hizalandı", k, [w[0] for w in kel])
    json.dump(eski, open(yol, "w"), ensure_ascii=False, indent=1)
    return eski


def parcalar(kel):
    """Kelimeleri kısa parçalara böler: en çok 3 kelime / 20 harf, noktalama sonrası yeni parça."""
    out, cur = [], []
    for w in kel:
        if cur and (len(cur) >= MAX_KELIME or len(" ".join(x[0] for x in cur + [w])) > MAX_HARF):
            out.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.!?…]$", w[0]):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def ciz(c, t, bas, kel, vurgu=VURGU, y=Y, boyut=BOYUT, a=1.0, son_pay=0.35, ana=(1, 1, 1), kayma=0.0):
    """bas: satırın başladığı zaman; kel: [(kelime, s, e)]. Parça bitince kaybolur."""
    u = t - bas + kayma
    ps = parcalar(kel)
    aktif = None
    for i, p in enumerate(ps):
        p0 = p[0][1] - 0.06
        p1 = ps[i + 1][0][1] - 0.06 if i + 1 < len(ps) else p[-1][2] + son_pay
        if p0 <= u < p1:
            aktif = (p, p0)
    if not aktif:
        return False
    p, p0 = aktif
    pop = 1 + 0.12 * math.exp(-(u - p0) / 0.07)
    c.save(); c.select_font_face(FONT, 0, 1); c.set_font_size(boyut)
    bosluk = c.text_extents(" ").x_advance * 1.1
    gen = [c.text_extents(w[0]).x_advance for w in p]
    top = sum(gen) + bosluk * (len(p) - 1)
    olcek = min(1.0, 960 / top)
    c.translate(540, y); c.scale(pop * olcek, pop * olcek)
    x = -top / 2
    simdiki = max([i for i, w in enumerate(p) if w[1] - 0.03 <= u] + [0])
    for i, ((w, s, e), g) in enumerate(zip(p, gen)):
        col = vurgu if i == simdiki else ana
        c.move_to(x, boyut * 0.35); c.text_path(w)
        c.set_source_rgba(0, 0, 0, a * 0.95); c.set_line_width(boyut * 0.2); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(*col, a); c.fill()
        x += g + bosluk
    c.restore()
    return True
