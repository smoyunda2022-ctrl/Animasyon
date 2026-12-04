import sys
from PIL import Image, ImageDraw
import ep2
from qa_mark import mark
ts=[float(x) for x in sys.argv[2:]]
cw,ch=270,480; cols=7
s=Image.new('RGB',(cw*cols,ch*((len(ts)+cols-1)//cols)))
for k,t in enumerate(ts):
    im=mark(Image.fromarray(ep2.frame_at(t))).resize((cw,ch)); ImageDraw.Draw(im).text((4,ch-14),f"{t:.1f} {ep2.shot_at(t)[1]}",fill=(255,255,0))
    s.paste(im,((k%cols)*cw,(k//cols)*ch))
s.save(sys.argv[1])
