import sys,subprocess,numpy as np,cv2; sys.argv=['x']
from edit import *; from scipy.signal import stft
from concurrent.futures import ThreadPoolExecutor
def go(a):
    n,p=a; e=EDL(n); SR=22050; h=64
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,'<f4')
    _,_,Z=stft(x,SR,nperseg=512,noverlap=512-h,padded=False); S=np.log1p(30*np.abs(Z)); o=np.maximum(np.diff(S,axis=1),0).mean(0); o=np.maximum(o-np.convolve(o,np.ones(170)/170,'same'),0); t=(np.arange(len(o))+1)*h/SR
    B=e.beat/24; off=np.arange(-.12,.12,.004); s=[o[np.abs(((t-q+B/2)%B)-B/2)<.01].mean() for q in off]
    c=cv2.VideoCapture(p); L=[]; F=[]; want=[2,e.drop-2,e.drop+3,e.drop+3*e.beat,e.calm-2,e.n-2]; k=0
    while True:
        ok,im=c.read()
        if not ok: break
        sm=cv2.resize(im,(96,40),interpolation=cv2.INTER_AREA).astype(float); L.append(sm)
        if k in want: F.append(cv2.resize(im,(320,133),interpolation=cv2.INTER_AREA))
        k+=1
    d=np.array([np.abs(b-a).mean() for a,b in zip(L,L[1:])])
    return f"{n}: music beat is {off[int(np.argmax(s))]*1000:.0f} ms from the picture's beat; frames {k}; drop at {e.drop/24:.2f}s, picture change there {d[e.drop-1]:.0f} (typical {np.median(d):.0f}); length {len(x)/SR:.3f}s",np.hstack(F)
P='D:/work/clg/edith/edits_preview/web/'
r=list(ThreadPoolExecutor(3).map(go,[('build',P+'build.mp4'),('holo',P+'hologram.mp4'),('edith',P+'edith.mp4')]))
print('\n'.join(a for a,_ in r)); cv2.imwrite('sheets/sync.jpg',np.vstack([b for _,b in r]))
