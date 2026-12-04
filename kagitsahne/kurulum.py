"""Parçalı zip'ler aynı klasöre açıldıktan sonra bir kez çalıştır: python3 kurulum.py"""
import os, shutil, sys
kok = os.path.dirname(os.path.abspath(__file__))
src, dst = os.path.join(kok, "kayra", "assets"), os.path.join(kok, "kayra2", "assets")
gerekli = ["town.png", "town_hi.png", "town_lo.png", "tomb.png", "bus_strip.png", "room.png", "forest.png", "watermark.png"]
eksik = [f for f in gerekli if not os.path.exists(os.path.join(src, f))]
if not os.path.exists(os.path.join(kok, "kayra", "render5", "video.mp4")): eksik.append("kayra/render5/video.mp4 (Parça 4)")
if not os.path.exists(os.path.join(kok, "kayra", "render", "audio.flac")): eksik.append("kayra/render/audio.flac (Parça 3)")
if eksik: sys.exit("Eksik dosyalar, tüm parçaları aynı klasöre aç: " + ", ".join(eksik))
if os.path.islink(dst) or os.path.exists(dst): shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst)
print("Kurulum tamam: kayra2/assets hazır.")
