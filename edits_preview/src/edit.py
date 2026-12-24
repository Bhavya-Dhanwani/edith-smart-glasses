"""python edit.py build|holo|edith [--sheet] ; 120 BPM at 24 fps, so one beat is exactly 12 frames."""
import sys, subprocess, wave, math
from multiprocessing import Pool
from lib import *
CX,CY=W/2,H/2
CURVE={'go':lambda p:p*.62+.38*max(p,0)**3,'rest':lambda p:p*p*(2-p) if p>0 else 0.,'lin':lambda p:p,'in':lambda p:max(p,0)**2.1+min(p,0)*.12,'out':lambda p:1-max(1-p,0)**2.4,'sm':lambda p:(lambda q:q*q*(3-2*q))(min(max(p,0),1))}
class Shot:
    def __init__(s,src,a,b,n,z=(1.03,1.12),at=(.5,.5),to=None,curve='lin',rot=0,cut='cut',ov=0,hit=0,lock=None,R=None,g=1.):
        s.__dict__.update(src=src,a=a,b=b,n=n,z=z,at=at,to=to or at,curve=curve,rot=rot,cut=cut,ov=ov,hit=hit,lock=lock,R=R,g=g); s.trk=None
    def time(s,f): return s.a+(s.b-s.a)*CURVE[s.curve](f/s.n)
    def image(s,f):
        t0,t1=s.time(f),s.time(f+.7); k=int(min(10,max(1,math.ceil(abs(t1-t0)*F))))
        fr=[raw(s.src,t0+(t1-t0)*i/k) for i in range(k)]
        im=fr[0] if k==1 else np.mean(np.stack(fr),0,dtype='float32')
        return grade(im if s.g==1 else im.astype('float32')*s.g,s.src)
    def track(s,f):                      # follow the circle so it stays pinned to the middle of the frame
        x,y,r=s.lock
        if s.trk is None:
            s.trk={}; m=int(r*1.25); sm=lambda t:cv2.resize(cv2.cvtColor(raw(s.src,t),cv2.COLOR_BGR2GRAY),None,fx=.5,fy=.5)
            g=sm(s.a); y0,x0=max(0,int(y-m)//2),max(0,int(x-m)//2); T=g[y0:int(y+m)//2,x0:int(x+m)//2]; pts=[]
            for q in range(s.n+1):
                _,_,_,(px,py)=cv2.minMaxLoc(cv2.matchTemplate(sm(s.time(q)),T,cv2.TM_CCOEFF_NORMED)); pts.append((x+(px-x0)*2,y+(py-y0)*2))
            pts=np.array(pts,float); s.fit=[np.polyfit(np.arange(len(pts)),pts[:,i],2) for i in (0,1)]
        return [np.polyval(c,min(max(f,0),s.n)) for c in s.fit]
    def cam(s,f,hw=CX,hh=CY):
        p=f/s.n
        if s.lock:
            x,y=s.track(f); return x,y,(s.R[0]+(s.R[1]-s.R[0])*p)/s.lock[2],s.rot*p
        z=s.z[0]+(s.z[1]-s.z[0])*p; yb=735 if s.src=='edith' else H; z=max(z,2*hh/yb)
        x=(s.at[0]+(s.to[0]-s.at[0])*p)*W; y=(s.at[1]+(s.to[1]-s.at[1])*p)*H
        return min(max(x,hw/z),W-hw/z),min(max(y,hh/z),yb-hh/z),z,s.rot*(p-.5)
OUT,IN=(4,4) if 'build' in sys.argv else (5,6)      # shorter whips for the fastest song
def move(kind,e,inc):                    # extra camera travel; e runs 0..1 towards the cut
    if kind[:4]=='whip':
        d={'L':(-1,0),'R':(1,0),'U':(0,-1),'D':(0,1)}[kind[4]]; k=e*(-1 if inc else 1); return d[0]*k*W*1.05,d[1]*k*H*1.1,1+.12*e,0
    if kind=='push': return 0,0,(1-.42*e) if inc else 1+2.4*e,0
    if kind=='pull': return 0,0,1+1.6*e if inc else 1-.4*e,0
    if kind=='spin': return 0,0,1+.9*e,(38 if inc else -38)*e
    return 0,0,1,0
def warp(im,x,y,z,rot,dx,dy,scale=1.):
    a=math.radians(rot); c,s=math.cos(a)/z,math.sin(a)/z; M=np.array([[c,s,0],[-s,c,0]]); 
    M[:,2]=[x,y]-M[:,:2]@[CX+dx,CY+dy]
    if scale!=1: M[:,:2]/=scale
    return cv2.warpAffine(im,M,(round(W*scale),round(H*scale)),flags=cv2.WARP_INVERSE_MAP|(cv2.INTER_CUBIC if z>1.02 and scale==1 else cv2.INTER_LINEAR),borderMode=cv2.BORDER_REFLECT)
def shake(ed,F0):
    x=y=0; zz=1; fl=0
    for h,g in ed.hits:
        q=F0-h
        if 0<=q<16: k=g*math.exp(-q/3.5); x+=17*k*math.sin(q*2.3+.6); y+=12*k*math.cos(q*2.9); zz+=.07*k; fl+=.55*g*math.exp(-q/1.6)
    P=ed.pos(F0)
    if any(a<=P<b for a,b in ed.pulse): zz+=.022*math.exp(-(P%1)*ed.beat/2.6)
    return x,y,zz,fl
class Clip:                              # one source shot on the timeline
    def __init__(c,sh,start,prev): c.sh,c.start,c.n,c.prev,c.cut,c.ov=sh,start,sh.n,prev,sh.cut,sh.ov
    def state(c,ed,f):
        x,y,z,r=c.sh.cam(f); dx=dy=0
        if c.cut not in('cut','luma','lens','slice') and f>c.n-OUT: mx,my,mz,mr=move(c.cut,min(1,(f-c.n+OUT)/OUT)**2.6,0); dx+=mx;dy+=my;z*=mz;r+=mr
        if c.prev not in(None,'cut','luma','lens','slice') and f<IN: mx,my,mz,mr=move(c.prev,(1-f/IN)**2.6,1); dx+=mx;dy+=my;z*=mz;r+=mr
        sx,sy,sz,_=shake(ed,c.start+f); return x,y,z*sz,r,dx+sx,dy+sy
    def draw(c,ed,f):
        im=c.sh.image(f); A,B=c.state(ed,f),c.state(ed,f+.55)
        d=math.hypot(B[4]-A[4],B[5]-A[5])+abs(B[2]/A[2]-1)*900+abs(B[3]-A[3])*14
        if d<5: return warp(im,*A)
        k=int(min(26,max(3,d/14))); sc=.5 if d>120 else 1; acc=0
        for i in range(k): acc=acc+warp(im,*c.state(ed,f+.55*i/k),sc)
        acc/=k; bx,by=(int(abs(B[i]-A[i])*sc/k*1.6)|1 for i in (4,5)); acc=cv2.blur(acc,(bx,by)) if bx*by>1 else acc; return acc if sc==1 else cv2.resize(acc,(W,H),interpolation=cv2.INTER_LINEAR)
ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
def fill(poly):                          # anti-aliased polygon mask
    m=np.zeros((H,W),'uint8'); cv2.fillPoly(m,[np.round(np.asarray(poly)*16).astype('int32')],255,cv2.LINE_AA,4); return m.astype('float32')/255
class Panels:                            # three slanted strips, three pairs of hands at once
    cut='cut'; ov=0
    def __init__(p,rows,n,cut='cut'): p.rows,p.n,p.cut=rows,n,cut
    def place(p,start,prev): p.start=start; return p
    def draw(p,ed,f):
        pv=ed.items[ed.items.index(p)-1]; out=pv.draw(ed,pv.n+f) if f<14 else np.zeros((H,W,3),'float32'); sk=130; w=(W+sk)/3; sx,sy,sz,_=shake(ed,p.start+f)
        for i,row in enumerate(p.rows):
            per=p.n//len(row); q=f-i*2
            if q<0: continue
            j=min(len(row)-1,q//per); sh=row[j]; g=q-j*per; e=max(0,1-g/6)**3; out_=ss(p.n-7,p.n,f)**2
            off=H*1.1*e*(1 if (i+j)%2 else -1); x,y,z,r=sh.cam(g,410); cx=(i+.5)*w-sk/2; top=(i*w,(i+1)*w)
            a=0; k=9 if e>.01 else 1; im=sh.image(g)
            for u in range(k):
                e2=max(0,1-(g+.5*u/k)/6)**3; a=a+warp(im,x,y,z*sz,r,cx-CX+sx,H*1.1*e2*(1 if (i+j)%2 else -1)+sy)
            poly=[(top[0]+6,0),(top[1]-6,0),(top[1]-sk-6,H),(top[0]-sk+6,H)]
            m=fill(poly)[...,None]; under=out
            if j and e>.01:              # the last picture is still there while the new one slides over it
                yy=np.arange(H)[:,None]; m=m*((yy<H+off) if off<0 else (yy>off))[...,None]; pv=row[j-1]; x,y,z,r=pv.cam(per+g,410); out=out*(1-fill(poly)[...,None])+warp(pv.image(per+g),x,y,z*sz,r,cx-CX+sx,sy)*fill(poly)[...,None]
            out=out*(1-m)+a/k*m
        return out
LENS=np.array([(-.98,-.80),(-.6,-.96),(.0,-1),(.72,-.98),(.98,-.80),(1,-.42),(.86,.30),(.62,.82),(.28,1),(-.34,1),(-.70,.86),(-.93,.40),(-1,-.35)])
def lens(cx,cy,rx,ry,flip=1):            # rounded aviator outline
    p=np.repeat(LENS,1,0)
    for _ in range(3): q=np.roll(p,-1,0); p=np.stack([.75*p+.25*q,.25*p+.75*q],1).reshape(-1,2)
    return p*[rx*flip,ry]+[cx,cy]
class Glasses:                           # what each lens sees
    ov=0
    def __init__(g,pairs,n,cut='cut'): g.pairs,g.n,g.cut=pairs,n,cut
    def place(g,start,prev): g.start=start; return g
    def geo(g,ed,f):
        z=1+.05*f/g.n+5.6*ss(g.n-11,g.n,f)**2.6+1.5*max(0,1-f/8)**3; sx,sy,sz,_=shake(ed,g.start+f); return z*sz,sx,sy,ss(g.n-11,g.n-2,f)
    def draw(g,ed,f):
        per=g.n//len(g.pairs); j=min(f//per,len(g.pairs)-1); q=f-j*per; z,sx,sy,go=g.geo(ed,f); out=np.zeros((H,W,3),'float32'); px=go*470
        for s,sh in zip((-1,1),g.pairs[j]):
            cx=CX+(s*470-px)*z+sx; cy=CY+sy; rx,ry=425*z,335*z; poly=lens(cx,cy,rx,ry,-s); x,y,zz,r=sh.cam(q,430,338); m=fill(poly)
            slide=(1-ss(0,5,q))*220*s if j else 0
            im=warp(sh.image(q),x,y,zz*(1+.12*(z-1)),r,cx-CX+slide,sy); out=out*(1-m[...,None])+im*m[...,None]
            rim=np.zeros((H,W),'uint8'); cv2.polylines(rim,[np.round(poly*16).astype('int32')],True,255,max(1,int(5*min(z,3))),cv2.LINE_AA,4); rim=rim.astype('float32')/255*(1-go); out=out*(1-rim[...,None])+rim[...,None]*.93
        b=np.array([[CX-(60+px)*z,CY-150*z],[CX-(20+px)*z,CY-178*z],[CX+(20-px)*z,CY-178*z],[CX+(60-px)*z,CY-150*z]])+[sx,sy]; rim=np.zeros((H,W),'uint8'); cv2.polylines(rim,[np.round(b*16).astype('int32')],False,255,max(1,int(5*min(z,3))),cv2.LINE_AA,4)
        return np.maximum(out,rim[...,None].astype('float32')/255*.93*(1-go))
SUIT_BEATS=[float(x) for x in open(f'{ROOT}/sheets/suit.beats').read().split()[1:]]
BEAT={'build':1440/166.01,'holo':1440/93.0,'edith':1440/90.015,'suit':SUIT_BEATS[-1]*24/(len(SUIT_BEATS)-1)}      # frames per beat at 24 fps, from the song itself (cut lists below are written on a 12-unit beat)
FILM_CUTS={k:[float(x) for x in open(f'{ROOT}/sheets/{k}.cuts').read().split()] for k in('home','element','mark2','vp','edith')}
class Edit:
    def __init__(e,items,drop,calm,fade=16,beat=12,pulse=None,beats=None):
        e.pulse=pulse or [(drop/12,calm/12)]
        k=beat/12; grid=None if beats is None else np.array(beats)*24; q=(lambda t:int(round(t*k))) if beats is None else (lambda t:int(round(np.interp(t/12,range(len(grid)),grid)))); e.pos=(lambda f:f/beat) if beats is None else (lambda f:float(np.interp(f,grid,range(len(grid))))); e.beat=beat; e.dropu=drop; drop,calm=q(drop),q(calm); at=0
        for it in items:
            n0=it.n; it.n=q(at+n0)-q(at); at+=n0
            inner=[x for g in (getattr(it,'rows',None) or getattr(it,'pairs',None) or []) for x in g]
            for sh in inner: sh.n=int(round(sh.n*k))
            for sh in inner+([it] if isinstance(it,Shot) else []):      # never slower than real time: use more of the film, up to its next cut
                end=sh.a+sh.n/24
                if sh.a<sh.b<end: sh.b=min([end]+[max(sh.b,c-.1) for c in FILM_CUTS[sh.src] if c>sh.a+.05])
        e.units=at
        e.items=[];e.hits=[];e.cuts=[];t=0;prev=None;e.drop=drop;e.calm=calm;e.fade=fade
        for it in items:
            c=Clip(it,t,prev) if isinstance(it,Shot) else it.place(t,prev)
            if getattr(it,'hit',0): e.hits.append((t+getattr(it,'hitat',0),it.hit))
            e.items.append(c); t+=it.n; prev=it.cut; e.cuts.append((t,it.cut))
        e.n=t; e.starts=[c.start for c in e.items]
    def frame(e,f):
        i=[k for k,s in enumerate(e.starts) if s<=f][-1]; c=e.items[i]; im=c.draw(e,f-c.start); p=e.items[i-1] if i else None
        if p is not None and p.ov and f-c.start<p.ov:
            u=(f-c.start+1)/(p.ov+1); g=f-p.start
            if p.cut=='luma':            # new shot burns through the bright parts of the old one first
                a=p.draw(e,g); L=cv2.GaussianBlur(a.max(2),(0,0),20); m=ss(1-1.35*u,1.3-1.35*u,L)[...,None]; im=a*(1-m)+im*m; edge=(m*(1-m)*4)*.35*(1-u); im=im+edge*np.float32([1,.9,.7])
            elif p.cut=='slice':
                a=p.draw(e,g); im=im.copy(); N=7
                for k in range(N):
                    y0,y1=k*H//N,(k+1)*H//N; v=np.clip(u*1.7-.7*abs(k-3)/3,0,1); v=v*v*(3-2*v); d=int(W*v)*(1 if k%2 else -1); s=np.roll(a[y0:y1],d,1)
                    if d>0: s[:,:d]=im[y0:y1,:d]
                    elif d<0: s[:,d:]=im[y0:y1,d:]
                    im[y0:y1]=cv2.blur(s,(1+int(120*v*(1-v)),1))
            elif p.cut=='lens':          # fly through the lens: it opens onto the next shot
                k=u**2.4; x,y,z,r=p.sh.cam(g); lx,ly=e.lens; zz=z*(1+16*k); q=min(1,u*2.2); cx,cy=x+(lx-x)*q,y+(ly-y)*q
                a=warp(p.sh.image(g),cx,cy,zz,0,0,0); m=fill(lens(CX+(lx-cx)*zz,CY+(ly-cy)*zz,88*zz,72*zz,-1)); m=cv2.GaussianBlur(m,(0,0),1+3*k)[...,None]*ss(.05,.45,u); im=a*(1-m)+im*m
        if e.fade and e.n-f<=e.fade:      # the opening shot is already running under the ending, so frame n is frame 0
            u=(f-(e.n-e.fade)+1)/(e.fade+1); u=u*u*(3-2*u); b=e.items[0].draw(e,f-e.n); L=cv2.GaussianBlur(im.max(2),(0,0),20); m=np.clip(u*1.5-.5*(1-L),0,1)[...,None]; im=im*(1-m)+b*m
        _,_,_,fl=shake(e,f)
        # colour fringe near fast moves and hits
        k=.004*fl+max([.007*math.exp(-abs(f-t+.5)/1.6) for t,cu in e.cuts if cu[:4] in('whip','push','spin','pull')] or [0])
        if k>.0008:
            im=im.copy()
            for ch,s in((0,1+k),(2,1-k)): im[...,ch]=cv2.warpAffine(im[...,ch],np.float32([[s,0,CX*(1-s)],[0,s,CY*(1-s)]]),(W,H),borderMode=cv2.BORDER_REFLECT)
        sm=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA); gl=cv2.resize(cv2.GaussianBlur(np.maximum(sm-.55,0),(0,0),11),(W,H)); im=im+gl*(.55+fl)
        im=im*(1+fl)
        rng=np.random.default_rng(f); n=cv2.resize(rng.standard_normal((H//2,W//2)).astype('float32'),(W,H)); im=im+n[...,None]*.016
        return (np.clip(im,0,1)*255+.5).astype('uint8')
S=Shot
def quick(l,n=6): return [S(s,a,b,n,z=z,at=at,cut=c) for s,a,b,z,at,c in l]
def EDL(name):
    B=BEAT[name]/24
    def A(src,a,n,z0=1.05,z1=1.15,x=.5,y=.5,cut='cut',sp=1.,**k): return S(src,a,a+n*B*sp,n*12,z=(z0,z1),at=(x,y),cut=cut,**k)      # n beats from second a, at sp times real speed
    if name=='build': return Edit([
        # 0: tension
        S('vp',125.05,125.95,24,g=.42,z=(1.2,1.34),at=(.68,.45),cut='whipR'),S('mark2',.2,2.4,24,z=(1.04,1.12),cut='push'),
        S('vp',163.95,164.8,18,z=(1.1,1.2),at=(.4,.6)),S('vp',167.75,168.6,18,z=(1.05,1.3),at=(.7,.45),cut='whipL'),S('home',39.4,40.2,12,z=(1.1,1.2),at=(.6,.4)),
        *quick([('home',56.5,57.1,(1.3,1.36),(.55,.45),'cut'),('vp',171.7,172.1,(1.2,1.3),(.35,.6),'cut'),('mark2',134.4,135.2,(1.15,1.2),(.4,.6),'cut')],12),
        S('vp',173.6,174.15,12,z=(1.05,1.25),at=(.3,.62)),
        # 12: the spark
        S('vp',174.2,174.58,10,z=(1.25,1.3),at=(.3,.62),hit=1,cut='luma',ov=8),S('mark2',37.5,58.6,38,z=(1.04,1.04),curve='out'),
        Panels([[S('vp',167.8,168.7,24,z=(1.1,1.2),at=(.72,.5)),S('vp',172,173,24,z=(1.1,1.2),at=(.38,.6))],[S('mark2',134.3,135.3,24,z=(1.15,1.2),at=(.3,.6)),S('home',57,58,24,z=(1.3,1.35),at=(.6,.4))],[S('home',63.9,64.9,24,z=(1.2,1.3),at=(.6,.4)),S('mark2',138,139,24,z=(1.1,1.2),at=(.45,.62))]],48),
        S('mark2',59,70.5,24,z=(1.04,1.15),at=(.55,.6),curve='sm',cut='whipR'),S('vp',175.65,176.3,12,z=(1.05,1.15),at=(.4,.4)),S('vp',176.4,177.35,18,z=(1.05,1.12),at=(.4,.5),hit=.7,cut='whipL'),
        S('mark2',136.5,138.8,18,z=(1.05,1.15),at=(.5,.6),cut='spin'),S('home',64.7,65.3,12,z=(1.25,1.35),at=(.56,.45)),S('home',66.05,66.85,18,z=(1.35,1.9),at=(.58,.47),cut='push'),S('vp',181.0,181.6,18,z=(1.18,1.08),at=(.45,.45)),
        # 30: careful hands
        A('vp',160.6,2,1.05,1.12,.65,.45),A('vp',165.6,3,1.04,1.14,.55,.4,'whipL'),A('home',59.0,2,1.1,1.2,.4,.6),A('mark2',135.7,2,1.1,1.2,.35,.6),A('vp',166.6,2,1.1,1.3,.6,.35,'push'),
        A('home',61.9,2,1.05,1.15,.45,.6),A('vp',169.0,1,1.1,1.2,.65,.45),A('vp',170.0,1,1.05,1.2,.55,.5),A('element',162.6,2,1.2,1.35,.55,.55,'whipR'),A('vp',182.2,1,1.1,1.16,.45,.45),
        # 48: it works
        A('vp',178.37,1,1.02,1.08,.5,.4,hit=.9),A('vp',179.08,1,1.05,1.12,.45,.5,'push',hit=.7),A('vp',181.9,2,1.12,1.05,.45,.45),
        A('home',40.5,1,1.1,1.2),A('mark2',44.2,1,1.1,1.2,.5,.4),A('vp',172.6,1,1.1,1.2,.45,.5),A('element',167.4,1,1.1,1.25,.45,.4),A('vp',164.9,1,1.2,1.3,.35,.55),A('mark2',62.0,1,1.2,1.3,.45,.5),A('home',65.0,1,1.1,1.2,.45,.6),A('vp',174.9,1,1.05,1.15,.4,.5),
        A('mark2',139.6,1,1.05,1.15,.45,.5),A('home',38.0,1,1.05,1.15,.5,.6),A('mark2',47.5,1,1.1,1.2,.45,.5),A('vp',171.2,1,1.05,1.3,.45,.5,'push'),
        # 64
        S('mark2',60,74,48,z=(1.3,1.05),at=(.5,.55),curve='sm',cut='slice',ov=6),
        A('vp',176.75,3,1.02,1.1,.4,.5,hit=.5),A('vp',183.4,3,1.1,1.04,.45,.45),A('mark2',142.0,2,1.05,1.25,.5,.5,'push'),A('vp',184.2,2,1.04,1.2,.45,.4),A('home',38.6,1,1.1,1.2),A('vp',168.9,1,1.2,1.35,.65,.45),
        # 80: take it outside
        A('vp',185.35,3,1.02,1.08,g=.5,hit=.8,cut='whipR'),A('vp',186.15,3,1.02,1.1,g=.46),A('vp',191.68,4,1.04,1.12,.5,.5,g=.42),A('vp',193.7,4,1.04,1.1,g=.4,sp=1.3),A('vp',203.0,2,1.05,1.12,g=.4,cut='whipU'),
        A('vp',204.6,6,1.02,1.12,.48,.6,g=.4,sp=3.4,curve='sm'),A('vp',214.0,2,1.05,1.15,.4,.5,g=.42,cut='whipD'),A('vp',216.6,4,1.04,1.1,g=.5,sp=1.2,hit=.6),A('vp',218.9,4,1.02,1.08,g=.5,sp=1.2),
        # 112: and fly
        A('vp',220.9,2,1.05,1.12,g=.5,cut='whipU'),A('vp',222.5,4,1.04,1.1,.55,.45,g=.5,hit=.8,cut='whipL'),A('vp',256.0,4,1.04,1.12,.5,.5),A('vp',258.3,4,1.04,1.1,.5,.5,hit=.8),A('vp',260.35,3,1.04,1.1,.5,.5),A('vp',261.9,4,1.04,1.1,cut='whipR'),A('vp',264.0,3,1.04,1.12,cut='whipL'),A('vp',248.4,4,1.04,1.1,.5,.45),
        A('vp',180.9,4,1.18,1.04,.45,.45,hit=.4)],144,336,16,BEAT[name],pulse=[(12,30),(48,78),(80,132)])
    if name=='holo':
        L=[('home',66.35,(1116,375,140)),('home',48.4,(936,414,105)),('home',79.9,(1044,354,183)),('element',75.5,(1041,405,270)),('element',87.2,(1035,390,216)),('element',91.5,(1176,324,172)),('element',98.7,(1188,333,190)),('element',123.3,(1059,363,320))]
        rad=[235,240,248,272,280,288,300,322,336]
        chain=[S(s,t,t+(.45 if t!=66.35 else .3),12,lock=c,R=(rad[i],rad[i+1]),rot=0,hit=.15,g=.62 if 86<t<100 and s=='element' else 1.) for i,(s,t,c) in enumerate(L)]; chain[-1].cut='push'
        return Edit([S('home',3.52,7.7,48,z=(1.3,1.02),at=(.5,.6),curve='go',cut='push'),
        A('mark2',14.7,2,1.1,1.25,.45,.4,'whipL',sp=1.5),A('mark2',17.6,2,1.05,1.15,.55,.45,sp=1.5),A('mark2',25.8,2,1.35,1.5,.52,.45,sp=1.6,curve='sm'),A('mark2',28.9,2,1.1,1.2,.5,.45,'whipR',sp=1.6),
        # 12: he throws them around the room
        A('home',99.0,2,1.04,1.12,.45,.5,sp=1.3),A('home',103.0,2,1.04,1.12,.55,.5,'whipR',sp=1.2),A('home',105.3,2,1.05,1.15,.5,.5,sp=1.3),A('home',107.1,2,1.04,1.15,.45,.5,'push',sp=1.1),A('home',109.0,2,1.05,1.12,.45,.5,sp=1.1),A('home',110.5,2,1.1,1.2,.55,.45,'whipU',sp=1.1),
        # 24: the city lights up
        S('element',41.2,45.6,48,z=(1.02,1.2),at=(.5,.65),curve='in',cut='slice',ov=8),A('element',46.0,4,1.05,1.12,.5,.6,sp=1.9),
        # 32: the song holds its breath
        A('element',52.1,4,1.25,1.04,.5,.42,sp=1.4),A('element',57.4,1,1.1,1.16,.5,.4),A('element',72.7,1,1.05,1.15,.45,.5),S('element',129.4,130.25,12,z=(1.5,1.75),at=(.45,.5)),S('element',130.4,130.75,12,z=(1.25,1.4),at=(.5,.42)),
        # 40: burst
        S('element',130.8,133.6,48,z=(1.12,1.02),at=(.5,.45),hit=1,cut='luma',ov=8),*chain,
        A('element',74.95,2,1.04,1.12,.5,.5,sp=1.8,hit=.6),A('element',79.6,2,1.05,1.15,.45,.5,'whipL',sp=1.4),A('element',85.0,2,1.04,1.14,.55,.5,sp=1.6,g=.85),A('element',94.6,2,1.04,1.1,.55,.45,sp=1.6,g=.8),A('element',110.4,2,1.04,1.12,.45,.45,'whipR',sp=1.3,g=.85),A('element',121.2,2,1.05,1.15,.45,.45,'push',sp=1.2),
        # 64: standing inside it
        A('element',134.75,4,1.04,1.12,.5,.45,hit=.5,sp=1.15),A('element',141.2,4,1.03,1.1,.5,.5,'luma',sp=1.8,ov=10),A('element',150.2,2,1.04,1.1,.5,.5,sp=1.4),A('element',154.2,3,1.05,1.12,.5,.5,'luma',sp=1.15,ov=10),A('element',163.6,3,1.3,1.75,.6,.5)],480,768,18,BEAT[name],pulse=[(4,32),(40,64)])
    if name=='suit':
        M,Hm,El='mark2','home','element'
        return Edit([S(Hm,11,13.3,36,z=(1.35,1.02),at=(.5,.5),curve='go',cut='push'),S(M,122.9,124.4,24,z=(1.1,1.3),at=(.64,.5),cut='whipL'),S(M,128.3,129.2,12,z=(1.2,1.35),at=(.55,.45)),S(M,129.9,131,12,z=(1.05,1.2),at=(.4,.6),cut='push'),S(M,132,133.4,12,z=(1.05,1.25),at=(.35,.6)),
          # 8: the beat arrives
          S(M,83.4,85.6,36,z=(1.5,1.08),at=(.52,.42),hit=1,cut='luma',ov=6),S(Hm,107,108.6,24,z=(1.05,1.15),at=(.45,.5),cut='whipR'),S(Hm,109.2,110,12,z=(1.15,1.25),at=(.4,.5)),S(M,136,137.4,12,z=(1.1,1.2),at=(.4,.6),cut='whipL'),S(M,138.4,139.6,12,z=(1.15,1.3),at=(.5,.6)),
          S(M,141.5,142.85,24,z=(1.05,1.3),at=(.62,.6),cut='spin',hit=.6),
          Panels([[S(M,80.2,81.6,24,z=(1.2,1.25),at=(.3,.5)),S(M,126.4,127.8,24,z=(1.2,1.3),at=(.8,.5))],[S(Hm,12.4,13.7,24,z=(1.1,1.2),at=(.45,.5)),S(M,132.3,133.6,24,z=(1.2,1.3),at=(.4,.6))],[S(M,139.9,141.2,24,z=(1.2,1.25),at=(.65,.5)),S(Hm,79.9,81.2,24,z=(1.2,1.25),at=(.55,.45))]],48),
          S(Hm,116.1,117.5,24,z=(1.05,1.15),at=(.5,.5),cut='whipL'),S(M,88.7,89.7,12,z=(1.05,1.15),at=(.5,.5)),S(M,81.3,82.4,12,z=(1.05,1.15),at=(.5,.6)),S(Hm,110.1,111.5,24,z=(1.05,1.25),at=(.5,.45),cut='push',hit=.7),
          A(Hm,97.7,2,1.04,1.12,.45,.45,'whipR'),A(M,85.8,2,1.1,1.2,.55,.45),
          # 32: long nights
          A(M,8.6,3,1.04,1.14,.45,.5,sp=2.2,hit=.5),A(M,21.2,2,1.04,1.12,.5,.45,'whipL',sp=1.8),A(M,115.2,1,1.05,1.14,.5,.45),A(M,118.6,1,1.05,1.12,.5,.5),A(M,120.9,1,1.1,1.16,.5,.45),
          S(M,37,56,36,z=(1.05,1.12),curve='sm',cut='whipR'),A(Hm,86.2,1,1.04,1.1,.5,.5,sp=1.3),A(Hm,128.0,1,1.05,1.12,.5,.5,sp=1.5),A(M,124.6,1,1.1,1.25,.55,.5,'push'),
          A(M,76.4,2,1.6,1.2,.25,.45,sp=2,hit=.6),A(M,29.6,1,1.3,1.42,.5,.45,sp=1.4),A(Hm,43.0,1,1.05,1.15,.45,.5,'whipR',sp=1.4),
          # 50: what keeps him alive
          A(Hm,79.4,2,1.25,1.05,.52,.45,hit=.4),A(M,129.6,2,1.05,1.15,.45,.5,'luma',ov=8,sp=1.2),A(M,133.9,2,1.05,1.15,.4,.6),A(Hm,72.6,1,1.05,1.12,.55,.45),A(El,162.0,2,1.1,1.3,.6,.5),A(El,166.95,2,1.04,1.14,.45,.45),
          # 61: ready
          Panels([[S(El,163.9,165.2,24,z=(1.2,1.3),at=(.65,.45)),S(M,143.2,144.5,24,z=(1.1,1.2),at=(.3,.6))],[S(M,86.8,88.1,24,z=(1.2,1.25),at=(.55,.45)),S(M,155,156.3,24,z=(1.2,1.3),at=(.62,.5))],[S(M,123.2,124.5,24,z=(1.2,1.3),at=(.64,.5)),S(Hm,120,121.3,24,z=(1.1,1.2),at=(.7,.45))]],48),
          A(M,137.5,1,1.1,1.2,.4,.6),A(M,142.0,1,1.05,1.2,.6,.5),A(M,159.8,2,1.04,1.12,.6,.5,sp=1.3),A(M,163.8,3,1.1,1.45,.62,.5,sp=1.35,curve='in'),
          # 72: blast, as the chorus comes in
          A(M,166.75,2,1.02,1.1,hit=1.3),A(M,168.65,2,1.05,1.12,.55,.45),
          *quick([(M,132.6,133.2,(1.1,1.2),(.4,.6),'cut'),(Hm,108.7,109.2,(1.1,1.2),(.4,.5),'cut'),(M,82.7,83.1,(1.05,1.15),(.5,.5),'cut'),(El,163.0,163.5,(1.2,1.3),(.6,.5),'cut'),(M,126.0,126.5,(1.2,1.3),(.55,.5),'cut'),(Hm,80.8,81.3,(1.2,1.3),(.53,.45),'cut'),(M,140.4,140.9,(1.05,1.15),(.5,.5),'cut'),(Hm,107.8,108.3,(1.05,1.15),(.5,.5),'cut')],6),
          S(M,59,74,48,z=(1.04,1.12),curve='sm',cut='whipR',hit=.5),A(Hm,104.0,2,1.04,1.14,cut='whipL'),A(Hm,111.1,2,1.05,1.15,.55,.45,'push'),
          # 88: the second half of the chorus
          A(M,153.6,2,1.05,1.15,.6,.5,hit=.6,sp=1.4),A(Hm,46.4,2,1.04,1.2,.55,.45,'whipR'),
          Panels([[S(Hm,80.2,81.5,24,z=(1.25,1.3),at=(.53,.45)),S(M,85.4,86.7,24,z=(1.2,1.25),at=(.55,.45))],[S(M,136.2,137.5,24,z=(1.1,1.2),at=(.35,.6)),S(Hm,11.2,12.5,24,z=(1.1,1.2),at=(.75,.5))],[S(M,29.0,30.3,24,z=(1.3,1.35),at=(.52,.45)),S(El,164.4,165.7,24,z=(1.2,1.3),at=(.65,.45))]],48),
          A(M,26.6,2,1.3,1.42,.52,.45,'whipL',sp=1.3),A(Hm,118.7,2,1.04,1.12,.6,.45,'spin'),
          S(M,84.8,88.2,48,z=(1.45,1.15),at=(.52,.42),hit=.5)],96,336,16,BEAT[name],pulse=[(8,50),(61,100)],beats=SUIT_BEATS)
    E='edith'
    def specs(rows): return Glasses([(S(*a[:4],z=a[4],at=a[5]),S(*b[:4],z=b[4],at=b[5])) for a,b in rows],12*len(rows))
    e=Edit([S(E,32.85,34.75,42,z=(1.35,1.12),at=(.5,.5),curve='rest',cut='push'),S(E,37.25,38.9,30,z=(1.14,1.3),at=(.72,.4)),S(E,48.85,49.35,12,z=(1.2,1.6),at=(.42,.33),cut='lens',ov=12),
      S(E,50.0,53.0,60,z=(1.1,1.5),at=(.5,.62),cut='push'),
      Glasses([(S('home',6.6,7.1,12,z=(.9,.94),at=(.5,.6)),S('element',75.3,75.8,12,z=(1.0,1.05),at=(.54,.5))),(S('mark2',128.1,128.6,12,z=(1.2,1.25),at=(.55,.5)),S('home',107.4,107.9,12,z=(.95,1.),at=(.5,.5))),(S('element',123.2,123.7,12,z=(.9,.94),at=(.55,.46)),S('vp',171.9,172.4,12,z=(1.15,1.2),at=(.36,.6))),(S('home',79.9,80.4,12,z=(1.3,1.35),at=(.543,.44)),S('element',91.4,91.9,12,g=.7,z=(.95,1.1),at=(.61,.41)))],48),
      S(E,76.1,76.7,12,z=(1.5,1.6),at=(.5,.6)),S('home',104,104.6,12,z=(1.1,1.2),at=(.7,.4),cut='whipL'),S(E,91,91.6,12,z=(1.12,1.2),at=(.4,.6)),S('element',82.9,83.7,12,z=(1.1,1.4),at=(.33,.35),cut='push'),
      S(E,103.1,103.7,12,z=(1.12,1.18),at=(.6,.4),cut='whipL'),S('element',57,59.4,12,z=(1.04,1.1),at=(.5,.4),cut='spin'),S(E,98.76,99.98,24,z=(1.12,1.35),at=(.62,.4),hit=.6),
      # 24: getting to know it
      A(E,54.3,3,1.12,1.4,.5,.6,cut='whipR'),A(E,57.0,2,1.12,1.2,.45,.4),A('element',74.95,2,1.04,1.14,.5,.5,'push',sp=1.7),A(E,75.4,3,1.12,1.5,.5,.6,hit=.7),A(E,81.6,2,1.12,1.2,.45,.4),A('element',86.2,2,1.05,1.15,.55,.5,'whipU',sp=1.4,g=.85),A(E,93.95,2,1.12,1.2,.5,.55),
      # 40: out over the Alps
      A(E,5.0,4,1.12,1.2,.5,.45,'luma',ov=10,sp=1.9),A(E,14.75,2,1.12,1.25,.5,.45),A(E,70.7,2,1.12,1.2,.55,.5,'push'),
      # 48: everything at once
      A(E,89.95,2,1.12,1.3,.5,.5,hit=.8),A('home',108.6,2,1.05,1.15,.45,.5,'whipR',sp=1.1),A(E,95.3,3,1.12,1.25,.55,.5),A('mark2',125.6,2,1.15,1.3,.55,.5,'whipL',sp=1.2),A(E,100.15,3,1.12,1.3,.5,.45),A(E,102.8,2,1.12,1.2,.6,.45),
      specs([(('home',100.0,100.6,12,(.95,1.),(.45,.5)),('mark2',26.5,27.2,12,(1.2,1.25),(.53,.45))),(('element',141.6,142.4,12,(.95,1.),(.45,.5)),(E,52.0,52.6,12,(1.12,1.16),(.5,.6))),(('vp',178.5,179.2,12,(1.,1.05),(.5,.4)),('element',131.0,131.7,12,(.95,1.),(.5,.45))),((E,91.0,91.6,12,(1.12,1.2),(.35,.55)),('home',11.2,12,12,(1.1,1.15),(.5,.5)))]),
      A(E,106.8,2,1.12,1.2,.45,.5,'whipU'),A('element',133.0,2,1.04,1.1,.5,.45),A(E,108.75,1,1.12,1.2,.6,.45),A(E,87.6,1,1.2,1.3,.45,.4),
      # 72: put them away
      A(E,40.6,2,1.12,1.18,.65,.45),A(E,44.2,2,1.12,1.2,.5,.5),S(E,35.4,32.87,48,z=(1.12,1.35),at=(.5,.5),curve='sm',hit=.4)],96,288,0,BEAT[name],pulse=[(8,40),(48,72)])
    e.hits+=[(round(8*BEAT[name]),1.),(round(12*BEAT[name]),.6)]; e.lens=(915,258); return e
E_=None
def init(n):
    global E_; E_=EDL(n)
def job(f): return E_.frame(f)
if __name__=='__main__':
    name=sys.argv[1]; e=EDL(name); print(name,e.n,'frames',e.n/24,'s')
    with Pool(int(os.environ.get('JOBS',3)),init,(name,)) as p:
        if '--sheet' in sys.argv:
            fs=[round(k*e.beat+q*e.beat/2) for k in range(e.units//12) for q in (0,)]; fs=[min(x+4,e.n-1) for x in fs]; o=[]
            for f,im in zip(fs,p.imap(job,fs,8)): im=cv2.resize(im,(240,100),interpolation=cv2.INTER_AREA); cv2.putText(im,f'{f/e.beat:.0f}',(3,12),0,.4,(0,255,255),1); o.append(im)
            while len(o)%8: o.append(o[0]*0)
            cv2.imwrite(f'sheets/e_{name}.jpg',np.vstack([np.hstack(o[i:i+8]) for i in range(0,len(o),8)]),[1,90]); sys.exit()
        ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-threads','2','-preset','fast','-crf','14','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f'D:/work/clg/edith_tmp/v_{name}.mp4'],stdin=subprocess.PIPE)
        for im in p.imap(job,range(e.n),8): ff.stdin.write(im.tobytes())
        ff.stdin.close(); print('ffmpeg',ff.wait())
