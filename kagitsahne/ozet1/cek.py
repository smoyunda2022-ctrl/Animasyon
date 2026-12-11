"""Bir bölümün [t0, t1) aralığını o bölümün kendi koduyla çizip mp4'e yazar (ses yok).
python3 cek.py <tur: dizi|ep3|ep2> <bolum_klasoru> <t0> <t1> <cikti.mp4>"""
import contextlib
import io
import multiprocessing as mp
import os
import subprocess
import sys

import numpy as np

tur, d, t0, t1, out = sys.argv[1], os.path.abspath(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), os.path.abspath(sys.argv[5])
os.chdir(d); sys.path.insert(0, d)
FPS = 30
with contextlib.redirect_stdout(io.StringIO()):
    if tur == "dizi":
        sys.argv = [sys.argv[0], "x"]
        import sahne  # noqa: F401
        import dizi
        def ciz(n): return np.asarray(dizi.kare(n).convert("RGB"))
    elif tur == "ep3":
        sys.argv = [sys.argv[0], "x"]
        import ep3
        def ciz(n): return np.asarray(ep3.kare(n).convert("RGB"))
    else:
        sys.argv = [sys.argv[0], "x"]
        import ep2
        def ciz(n):
            a = np.asarray(ep2.frame_at(n / FPS))
            return a[:, :, :3]


def is_(n):
    return np.ascontiguousarray(ciz(n), dtype=np.uint8).tobytes()


if __name__ == "__main__":
    n0, n1 = round(t0 * FPS), round(t1 * FPS)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-pix_fmt", "yuv420p", out],
                         stdin=subprocess.PIPE)
    with mp.get_context("fork").Pool(int(os.environ.get("CEK_IS", "4"))) as pool:
        for b in pool.imap(is_, range(n0, n1), chunksize=2):
            p.stdin.write(b)
    p.stdin.close(); p.wait()
    print("bitti", out, n1 - n0, "kare", flush=True)
