import json, numpy as np, align, sys
from scipy.signal import find_peaks, butter, lfilter
from timeline import voice_path
W=json.load(open('render/words.json'))
VOW=set("aeıioöuüAEIİOÖUÜ")
def syl(w): return max(1,sum(c in VOW for c in w))
def nuclei(i):
    x=align.load16(voice_path(i)); sr=16000
    b,a=butter(2,[300/(sr/2),2500/(sr/2)],'band'); y=lfilter(b,a,x)
    h=160; n=len(y)//h; e=np.sqrt((y[:n*h].reshape(n,h)**2).mean(1)); e=np.convolve(e,np.ones(5)/5,'same')
    # voicing
    v=np.zeros(n)
    for k in range(n):
        f=x[k*h:k*h+640]
        if len(f)<640 or e[k]<e.max()*0.04: continue
        f=f-f.mean(); ac=np.correlate(f,f,'full')[639:]; ac/=ac[0]+1e-9; v[k]=ac[40:320].max()
    p,_=find_peaks(e,prominence=e.max()*0.06,distance=7)
    p=[k for k in p if v[k]>0.45 and e[k]>e.max()*0.08]
    return [round(k/100,2) for k in p]
for i in sys.argv[1:]:
    nu=nuclei(i); ws=W[i]
    print(i,'heceler',len(nu),'beklenen',sum(syl(w) for w,_,_ in ws))
    print('   çekirdekler',nu)
    print('   kelimeler  ',[(w,a) for w,a,_ in ws])
