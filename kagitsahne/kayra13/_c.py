import json, numpy as np, align, sys
from timeline import voice_path
W=json.load(open('render/words.json')); HISS=set("sşzçfSŞZÇF")
for i,ws in W.items():
    x = align.load16(voice_path(i)); h, n = 320, 640
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h]
    e = np.sqrt((fr ** 2).mean(1)); S = np.abs(np.fft.rfft((fr - fr.mean(1, keepdims=True)) * np.hanning(n), axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / 16000); hf = S[:, (f > 3000) & (f < 7500)].sum(1) / (S.sum(1) + 1e-12)
    hs=(hf>0.5)&(e>0.006)
    for w,a,b in ws:
        if set(w)&HISS and not hs[max(0,int((a-0.05)/0.02)):int((b+0.05)/0.02)+1].any(): print("FAIL",i,w,a,b)
    if len(sys.argv)>1 and i==sys.argv[1]:
        print(' '.join(f"{k*0.02:.2f}:{e[k]:.3f}/{hf[k]:.2f}" for k in range(len(e))))
