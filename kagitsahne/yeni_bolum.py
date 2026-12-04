"""Yeni KAYRA bölümü klasörü açar: python3 yeni_bolum.py 4  -> kayra4/ (sablon/ kopyası)

Sonra: SENARYO.md yaz -> kullanıcı onayı -> timeline.py LINES + akış -> sesler voices/B4_*.mp3 ->
python3 align.py -> sahne.py sahneleri -> ses_bolum.py ipuçları -> still kontrol -> render -> son -> qa.
"""
import os
import shutil
import sys

KOK = os.path.dirname(os.path.abspath(__file__))
n = int(sys.argv[1])
hedef = os.path.join(KOK, f"kayra{n}")
if os.path.exists(hedef):
    sys.exit(f"{hedef} zaten var")
shutil.copytree(os.path.join(KOK, "sablon"), hedef, ignore=shutil.ignore_patterns("__pycache__", "render", "kontrol"))
for ad in os.listdir(hedef):
    p = os.path.join(hedef, ad)
    if ad.endswith((".py", ".md")):
        s = open(p).read().replace("{BOLUM}", str(n)).replace("{ONCEKI}", str(n - 1))
        open(p, "w").write(s)
for d in ("voices", "render", "kontrol"):
    os.makedirs(os.path.join(hedef, d), exist_ok=True)
print("hazır:", hedef)
