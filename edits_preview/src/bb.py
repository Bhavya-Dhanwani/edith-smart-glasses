import subprocess,numpy as np
from scipy.signal import butter,sosfiltfilt
sr=24000; x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','mu/dl/black.mp3','-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout,'<f4')
h=120 # 5 ms
def env(lo,hi):
    y=sosfiltfilt(butter(3,(lo,hi),'band',fs=sr,output='sos'),x); e=np.sqrt((y[:len(y)//h*h].reshape(-1,h)**2).mean(1)); return np.maximum(np.diff(np.log(e+1e-3),prepend=np.log(e[0]+1e-3)),0)
o=env(40,120)+env(1500,8000); db=lambda s:20*np.log10(np.sqrt((s**2).mean())+1e-6)
# local tempo, in 12 s windows
for t in range(0,min(200,int(len(x)/sr)-12),12):
    w=o[t*200:(t+12)*200]; best=max((sum(w[np.round(np.arange(p,len(w)-1,60/b*200)).astype(int)].sum()/len(np.arange(p,len(w)-1,60/b*200)) for _ in (0,)),b,p/200) for b in np.arange(88,100,.25) for p in np.arange(0,60/b*200,2)); print(t,'bpm',best[1],'phase',round(t+best[2],3),'score',round(best[0],2))
print('levels per second:',' '.join(f'{t}:{db(x[t*sr:(t+1)*sr]):.0f}' for t in range(0,100)))
