"""Harf tabanlı dudak senkronu (Türkçe yazıldığı gibi okunur: harf ≈ ses).

Kelime zamanları (words.json) içinde harfler süreye yayılır (ünlüler daha uzun), her harf bir
ağız şekline (vizem) eşlenir; ses zarfı düşükse ağız kapanır. Ünsüzler bir sonraki ünlünün
şeklini daha kapalı alır (eşsesletim).

vizem(kelimeler, t_rel, seviye, stil) -> ağız adı (kayra3._yuz3 içinde çizilir)
"""
UNLU = {"a": "a", "e": "e", "ı": "i", "i": "i", "o": "o", "ö": "o", "u": "u", "ü": "u", "â": "a", "î": "i", "û": "u"}
DUDAK = {"m": "m", "b": "m", "p": "m", "f": "f", "v": "f"}
KUCUK = {"a": "k", "e": "k", "i": "i", "o": "u", "u": "u"}   # ünsüzde: sonraki ünlünün kısık hali


def _harfler(kelime):
    return [h for h in kelime.lower() if h.isalpha()]


def _harf_an(kelime, t0, t1, t):
    hs = _harfler(kelime)
    if not hs:
        return None, None
    w = [1.6 if h in UNLU else 1.0 for h in hs]
    top = sum(w)
    x = (t - t0) / max(1e-3, t1 - t0) * top
    acc = 0.0
    for k, (h, wi) in enumerate(zip(hs, w)):
        acc += wi
        if x < acc:
            return hs, k
    return hs, len(hs) - 1


def vizem(kelimeler, t, seviye, stil="normal"):
    """kelimeler: [(metin, t0, t1), ...] ve t aynı zaman ekseninde."""
    if seviye < 0.08:
        return "duz"
    for metin, a, b in kelimeler:
        if a - 0.03 <= t < b + 0.03:
            hs, k = _harf_an(metin, a, b, min(max(t, a), b - 1e-4))
            if hs is None:
                return "k"
            h = hs[k]
            if h in DUDAK:
                return DUDAK[h]
            if h in UNLU:
                v = UNLU[h]
            else:   # eşsesletim: sonraki (yoksa önceki) ünlü
                sonra = [UNLU[x] for x in hs[k + 1:] if x in UNLU]
                once = [UNLU[x] for x in hs[:k] if x in UNLU]
                v = KUCUK.get((sonra or once or ["e"])[0], "k")
            break
    else:
        v = "a" if seviye > 0.45 else "k"
    if stil == "bagir":
        return {"a": "bagir", "e": "bagir", "k": "a", "i": "e"}.get(v, v)
    if stil == "fisilti":
        return {"a": "k", "e": "k", "o": "u", "i": "fisilti", "bagir": "k"}.get(v, v)
    if seviye < 0.3 and v in ("a", "e"):
        return "k"
    return v
