import numpy as np
import audio_ep2 as A
from timeline import CUES
SR=A.SR
duck = A.lp(np.convolve(A.voice_mask, np.ones(int(0.25*SR))/int(0.25*SR), mode="same"), 5)
bgm = (A.music*(1-0.8*duck)[:,None] + A.sfx*(1-0.7*duck)[:,None]) * A.GAIN[:,None]
worst=99
for i,(s,d) in sorted(CUES.items(), key=lambda x:x[1][0]):
    a,b=int(s*SR),int((s+d)*SR)
    # speech frames only, 50 ms windows: voice vs background in the same window
    diffs=[]
    for k in range(a,b-2205,2205):
        v=np.sqrt((A.vox[k:k+2205]**2).mean()); g=np.sqrt((bgm[k:k+2205]**2).mean())
        if v>0.03: diffs.append(20*np.log10(v/(g+1e-6)))
    m=np.median(diffs); lo=np.percentile(diffs,10); worst=min(worst,lo)
    print(f"{i:5s} ses-arka orta {m:5.1f} dB, en kötü %10 {lo:5.1f} dB, ses {20*np.log10(np.sqrt((A.vox[a:b]**2).mean())):6.1f} dB")
print("EN KÖTÜ", round(worst,1))
