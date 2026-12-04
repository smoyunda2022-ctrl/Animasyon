import numpy as np, align, sys
from timeline import voice_path
i=sys.argv[1]; t0=float(sys.argv[2]); t1=float(sys.argv[3])
x=align.load16(voice_path(i)); sr=16000; h=400
for k in range(int(t0*sr),int(t1*sr),h):
    f=x[k:k+h*2]; e=np.sqrt((f**2).mean())
    if e<0.004: print(f"{k/sr:.3f} ."); continue
    g=f-f.mean(); ac=np.correlate(g,g,'full')[len(g)-1:]; ac/=ac[0]+1e-9; v=ac[40:320].max(); lag=40+np.argmax(ac[40:320])
    S=np.abs(np.fft.rfft(g*np.hanning(len(g))))**2; fr=np.fft.rfftfreq(len(g),1/sr)
    hf=S[(fr>3000)&(fr<7500)].sum()/S.sum(); lo=S[fr<400].sum()/S.sum()
    bar='#'*int(e*150)
    print(f"{k/sr:.3f} e{e:.3f} v{v:.2f} f0~{sr/lag if v>0.5 else 0:4.0f} hf{hf:.2f} lo{lo:.2f} {bar}")
