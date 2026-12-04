import numpy as np, align, sys, json
from timeline import voice_path
W=json.load(open('render/words.json'))
def runs(i):
    x=align.load16(voice_path(i)); sr=16000; h=320
    em=np.sqrt((x**2).mean()) 
    cats=[]
    for k in range(0,len(x)-h*2,h):
        f=x[k:k+h*2]; e=np.sqrt((f**2).mean())
        if e<0.006: cats.append('.'); continue
        g=f-f.mean(); ac=np.correlate(g,g,'full')[len(g)-1:]; ac/=ac[0]+1e-9; v=ac[40:320].max()
        S=np.abs(np.fft.rfft(g*np.hanning(len(g))))**2; fr=np.fft.rfftfreq(len(g),1/sr); hf=S[(fr>3000)&(fr<7500)].sum()/S.sum()
        cats.append('F' if hf>0.5 else ('V' if v>0.55 and e>0.02 else ('v' if v>0.45 else 'u')))
    out=[]; k=0
    while k<len(cats):
        j=k
        while j<len(cats) and cats[j]==cats[k]: j+=1
        if cats[k]!='.' or (j-k)*0.02>=0.1: out.append(f"{cats[k]}{k*0.02:.2f}-{j*0.02:.2f}")
        k=j
    return out
for i in sys.argv[1:]:
    print(i, ' '.join(runs(i)))
    print('   şimdiki:', ' '.join(f"{w}@{a:.2f}" for w,a,_ in W[i]))
