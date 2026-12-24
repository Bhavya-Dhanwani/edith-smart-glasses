import cv2, numpy as np, glob, os
cv2.setNumThreads(1)
F=24000/1001; W,H=1920,800
ROOT=os.path.dirname(os.path.abspath(__file__))
SEG={}
for p in glob.glob(ROOT+'/n/*.mp4')+glob.glob('D:/work/clg/edith_tmp/n/*.mp4'):
    s,b=os.path.basename(p)[:-4].split('_'); SEG.setdefault(s,[]).append((float(b),p))
for s in SEG: SEG[s].sort()
CAP={}
def raw(src,t):
    b,p=[x for x in SEG[src] if x[0]<=t+1e-6][-1]
    if p not in CAP: c=cv2.VideoCapture(p); CAP[p]=[c,int(c.get(7)),-1,{}]
    e=CAP[p]; i=int(min(max(0,round((t-b)*F)),e[1]-1))
    if i in e[3]: return e[3][i]
    if e[2]!=i: e[0].set(cv2.CAP_PROP_POS_FRAMES,i)
    ok,im=e[0].read(); e[2]=i+1
    assert ok,(p,i)
    if len(e[3])>12: e[3].clear()
    e[3][i]=im; return im
# exposure (gain, gamma) that brings the five sources to one level
EXP={'home':(1.45,.86),'element':(1.3,.88),'mark2':(1.12,.95),'vp':(2.0,.74),'edith':(1.0,1.0)}
_x=np.arange(180,dtype='float32')
KEEP=np.interp(_x,[0,66,76,122,132,180],[.16,.16,1.05,1.05,.16,.16]).astype('float32')   # only cyan/blue light keeps its colour
HUE=np.interp(_x,[0,60,76,90,110,122,180],[0,60,90,93,106,110,180]).astype('float32')     # green holograms move to the same cyan
def grade(im,src):
    g,y=EXP[src]; f=np.clip(im.astype('float32')/255*g,0,1.6)**y
    f=f/(1+np.maximum(f-.75,0)*.55)
    f=np.minimum(f,1)
    h=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); hi=np.minimum((h[...,0]/2).astype('int32'),179)
    k=cv2.GaussianBlur(KEEP[hi],(0,0),1.5); L=f@np.float32([.114,.587,.299])
    h[...,0]=HUE[hi]*2; c=cv2.cvtColor(h,cv2.COLOR_HSV2BGR)
    f=L[...,None]+(c-L[...,None])*k[...,None]
    f=np.clip(f,0,1); return f*f*(3-2*f)*.55+f*.45
